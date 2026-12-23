import subprocess
from pathlib import Path

GITIGNORE_CONTENT = """# Python artifacts
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
env/
venv/
.venv/
.pytest_cache/
.coverage
htmlcov/

# Node / JavaScript / Cloudflare Worker
node_modules/
.wrangler/
.dev.vars
dist/
build/

# Test & execution logs / exit codes (phase* artifacts)
*.log
*.exit

# Archives, patches, and large media
*.zip
*.patch
*.gif
*.bin
*.bns
*.bns1
*.recovered.html

# OS & Editor files
.DS_Store
Thumbs.db
.vscode/
.idea/
"""

def init_git_and_gitignore(repo_dir: str = ".") -> None:
    root = Path(repo_dir).resolve()
    gitignore_path = root / ".gitignore"

    gitignore_path.write_text(GITIGNORE_CONTENT.strip() + "\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=root, check=True)
    subprocess.run(["git", "add", ".gitignore"], cwd=root, check=True)
    print(f"Initialized Git repository and created {gitignore_path}")

if __name__ == "__main__":
    init_git_and_gitignore()
