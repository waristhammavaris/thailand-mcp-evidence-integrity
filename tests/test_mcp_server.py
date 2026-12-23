import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mcp_server


class MCPServerTests(unittest.TestCase):
    def test_initialize_and_tools_list(self):
        initialized = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(initialized["result"]["protocolVersion"], "2024-11-05")
        listed = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}})
        names = {tool["name"] for tool in listed["result"]["tools"]}
        self.assertTrue({"read_local_file", "sha256_local_file", "github_repo", "github_branches"} <= names)

    def test_local_file_hash_and_read(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temp:
            root = Path(temp)
            sample = root / "sample.txt"
            sample.write_text("evidence\n", encoding="utf-8")
            rel = sample.relative_to(mcp_server._workspace()).as_posix()
            read = mcp_server.handle({
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {"name": "read_local_file", "arguments": {"path": rel}},
            })
            payload = json.loads(read["result"]["content"][0]["text"])
            self.assertEqual(payload["text"], "evidence\n")
            self.assertEqual(len(payload["sha256"]), 64)

    def test_path_escape_rejected(self):
        response = mcp_server.handle({
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "read_local_file", "arguments": {"path": "../README.md"}},
        })
        self.assertIn("inside the workspace", response["error"]["message"])

    def test_repository_name_rejected(self):
        response = mcp_server.handle({
            "jsonrpc": "2.0",
            "id": 5,
            "method": "tools/call",
            "params": {"name": "github_repo", "arguments": {"repository": "repo;rm"}},
        })
        self.assertIn("owner/name", response["error"]["message"])

    def test_python_ast_does_not_execute(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as temp:
            source = Path(temp) / "unsafe.py"
            source.write_text('raise RuntimeError("do not execute")\n', encoding="utf-8")
            rel = source.relative_to(mcp_server._workspace()).as_posix()
            response = mcp_server.handle({
                "jsonrpc": "2.0",
                "id": 6,
                "method": "tools/call",
                "params": {"name": "inspect_python_ast", "arguments": {"path": rel}},
            })
            payload = json.loads(response["result"]["content"][0]["text"])
            self.assertEqual(payload["status"], "PARSED")


if __name__ == "__main__":
    unittest.main()
