"""Small read-only MCP server for local evidence files and GitHub repositories."""
from __future__ import annotations

import hashlib
import ast
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable


PROTOCOL_VERSION = "2024-11-05"
SERVER_VERSION = "1.1.0"
MAX_FILE_BYTES = 4_000_000


class MCPError(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def server_tool_definitions() -> list[dict[str, Any]]:
    return [
        {
            "name": "list_local_files",
            "description": "List files below a relative directory in the workspace.",
            "inputSchema": {
                "type": "object",
                "properties": {"path": {"type": "string", "default": "."}},
            },
        },
        {
            "name": "read_local_file",
            "description": "Read a UTF-8 text file within the workspace.",
            "inputSchema": {
                "type": "object",
                "required": ["path"],
                "properties": {"path": {"type": "string"}},
            },
        },
        {
            "name": "sha256_local_file",
            "description": "Hash a file within the workspace.",
            "inputSchema": {
                "type": "object",
                "required": ["path"],
                "properties": {"path": {"type": "string"}},
            },
        },
        {
            "name": "git_status",
            "description": "Return short Git status and HEAD for the workspace.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "git_diff",
            "description": "Return the read-only Git diff for the workspace.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "inspect_python_ast",
            "description": "Parse a workspace Python file without executing it.",
            "inputSchema": {
                "type": "object",
                "required": ["path"],
                "properties": {"path": {"type": "string"}},
            },
        },
        {
            "name": "github_repo",
            "description": "Read public GitHub repository metadata using gh.",
            "inputSchema": {
                "type": "object",
                "required": ["repository"],
                "properties": {"repository": {"type": "string"}},
            },
        },
        {
            "name": "github_branches",
            "description": "List branches of a public GitHub repository using gh.",
            "inputSchema": {
                "type": "object",
                "required": ["repository"],
                "properties": {"repository": {"type": "string"}},
            },
        },
    ]


def _workspace() -> Path:
    return Path(__file__).resolve().parent


def _safe_path(raw: str) -> Path:
    root = _workspace().resolve()
    candidate = (root / raw).resolve()
    if candidate != root and root not in candidate.parents:
        raise MCPError(-32602, "path must remain inside the workspace")
    return candidate


def _run(argv: list[str], cwd: Path | None = None) -> str:
    result = subprocess.run(
        argv,
        cwd=cwd,
        check=False,
        capture_output=True,
        text=True,
        timeout=30,
        env=os.environ.copy(),
    )
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip() or "command failed"
        raise MCPError(-32000, detail)
    return result.stdout


def list_local_files(arguments: dict[str, Any]) -> dict[str, Any]:
    directory = _safe_path(str(arguments.get("path", ".")))
    if not directory.exists():
        raise MCPError(-32602, "directory does not exist")
    if not directory.is_dir():
        raise MCPError(-32602, "path is not a directory")
    entries = []
    for path in sorted(directory.rglob("*")):
        if any(part in {".git", "__pycache__", ".venv", "node_modules"} for part in path.parts):
            continue
        entries.append({
            "path": str(path.relative_to(_workspace())),
            "type": "directory" if path.is_dir() else "file",
            "size": path.stat().st_size if path.is_file() else None,
        })
        if len(entries) >= 1000:
            break
    return {"root": str(directory.relative_to(_workspace())) if directory != _workspace() else ".", "entries": entries}


def read_local_file(arguments: dict[str, Any]) -> dict[str, Any]:
    path = _safe_path(str(arguments.get("path", "")))
    if not path.is_file():
        raise MCPError(-32602, "file does not exist")
    size = path.stat().st_size
    if size > MAX_FILE_BYTES:
        raise MCPError(-32602, f"file exceeds {MAX_FILE_BYTES} bytes")
    return {
        "path": str(path.relative_to(_workspace())),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "text": path.read_text(encoding="utf-8"),
    }


def sha256_local_file(arguments: dict[str, Any]) -> dict[str, Any]:
    path = _safe_path(str(arguments.get("path", "")))
    if not path.is_file():
        raise MCPError(-32602, "file does not exist")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return {"path": str(path.relative_to(_workspace())), "sha256": digest.hexdigest()}


def git_status(_arguments: dict[str, Any]) -> dict[str, Any]:
    status = _run(["git", "status", "--short", "--branch"], cwd=_workspace()).strip()
    head = _run(["git", "rev-parse", "HEAD"], cwd=_workspace()).strip()
    return {"head": head, "status": status}


def git_diff(_arguments: dict[str, Any]) -> dict[str, Any]:
    diff = _run(["git", "diff", "--stat"], cwd=_workspace()).strip()
    patch = _run(["git", "diff", "--"], cwd=_workspace())
    if len(patch) > MAX_FILE_BYTES:
        patch = patch[:MAX_FILE_BYTES] + "\n[truncated]"
    return {"stat": diff, "patch": patch}


def inspect_python_ast(arguments: dict[str, Any]) -> dict[str, Any]:
    path = _safe_path(str(arguments.get("path", "")))
    if not path.is_file():
        raise MCPError(-32602, "file does not exist")
    if path.suffix != ".py":
        raise MCPError(-32602, "path must be a Python file")
    if path.stat().st_size > MAX_FILE_BYTES:
        raise MCPError(-32602, f"file exceeds {MAX_FILE_BYTES} bytes")
    text = path.read_text(encoding="utf-8")
    try:
        tree = ast.parse(text, filename=str(path))
    except SyntaxError as exc:
        return {
            "path": str(path.relative_to(_workspace())),
            "status": "SYNTAX_ERROR",
            "line": exc.lineno,
            "offset": exc.offset,
            "message": exc.msg,
        }
    functions = []
    classes = []
    imports = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append({"name": node.name, "line": node.lineno})
        elif isinstance(node, ast.ClassDef):
            classes.append({"name": node.name, "line": node.lineno})
        elif isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imports.append(node.module or "")
    return {
        "path": str(path.relative_to(_workspace())),
        "status": "PARSED",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "functions": sorted(functions, key=lambda item: item["line"]),
        "classes": sorted(classes, key=lambda item: item["line"]),
        "imports": sorted(set(imports)),
    }


def _validate_repository(repository: str) -> str:
    parts = repository.strip().split("/")
    if len(parts) != 2 or not all(parts):
        raise MCPError(-32602, "repository must be owner/name")
    if not all(part.replace("-", "").replace("_", "").replace(".", "").isalnum() for part in parts):
        raise MCPError(-32602, "invalid repository name")
    return "/".join(parts)


def github_repo(arguments: dict[str, Any]) -> dict[str, Any]:
    repository = _validate_repository(str(arguments.get("repository", "")))
    fields = "nameWithOwner,visibility,defaultBranchRef,url,description"
    output = _run(["gh", "repo", "view", repository, "--json", fields], cwd=_workspace())
    return json.loads(output)


def github_branches(arguments: dict[str, Any]) -> dict[str, Any]:
    repository = _validate_repository(str(arguments.get("repository", "")))
    output = _run(["gh", "api", f"repos/{repository}/branches", "--paginate", "--jq", ".[].name"], cwd=_workspace())
    return {"repository": repository, "branches": [line for line in output.splitlines() if line]}


TOOLS = {
    "list_local_files": list_local_files,
    "read_local_file": read_local_file,
    "sha256_local_file": sha256_local_file,
    "git_status": git_status,
    "git_diff": git_diff,
    "inspect_python_ast": inspect_python_ast,
    "github_repo": github_repo,
    "github_branches": github_branches,
}


def handle(request: dict[str, Any]) -> dict[str, Any] | None:
    request_id = request.get("id")
    method = request.get("method")

    def result(payload: Any) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "result": payload}

    def error(code: int, message: str) -> dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}

    try:
        if method == "initialize":
            return result({
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "thailand-evidence-mcp", "version": SERVER_VERSION},
            })
        if method in {"notifications/initialized", "notifications/cancelled"}:
            return None
        if method == "ping":
            return result({})
        if method == "tools/list":
            return result({"tools": server_tool_definitions()})
        if method == "tools/call":
            params = request.get("params") or {}
            name = params.get("name")
            tool = TOOLS.get(name)
            if tool is None:
                raise MCPError(-32602, f"unknown tool: {name}")
            payload = tool(params.get("arguments") or {})
            return result({
                "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False, indent=2)}],
                "isError": False,
            })
        raise MCPError(-32601, f"method not found: {method}")
    except MCPError as exc:
        return error(exc.code, exc.message)
    except (OSError, ValueError, TypeError, json.JSONDecodeError, subprocess.TimeoutExpired) as exc:
        return error(-32000, f"{type(exc).__name__}: {exc}")


def read_messages(stream: Iterable[str]) -> Iterable[dict[str, Any]]:
    for line in stream:
        line = line.strip()
        if not line:
            continue
        try:
            value = json.loads(line)
        except json.JSONDecodeError as exc:
            yield {"jsonrpc": "2.0", "error": {"code": -32700, "message": f"parse error: {exc}"}}
            continue
        if isinstance(value, dict):
            yield value


def main() -> int:
    for request in read_messages(sys.stdin):
        response = handle(request)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
