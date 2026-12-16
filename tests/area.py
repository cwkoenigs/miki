"""A place to test in: the fixture projects copied into a temporary folder as git repos, and a wiki
next to them. Shared by the fast tests and the end-to-end test."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TESTS = Path(__file__).resolve().parent
MIKI = TESTS.parent / "miki"
GIT = ["git", "-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false"]


class Area:
    def __init__(self, agent: str) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.root = Path(self.folder.name)
        self.main = self.root / "wiki"
        self.calls_file = self.root / "calls.txt"
        self.env = {**os.environ, "MIKI_AGENT": agent, "MIKI_TEST_CALLS": str(self.calls_file), "MIKI_JUDGE": ""}  # no judge, unless a test names one
        self.env.pop("FAKE_MISTAKE", None)
        for fixture in sorted((TESTS / "fixtures").iterdir()):
            project = self.root / fixture.name
            shutil.copytree(fixture, project)
            self.git(project, "init", "-q", "-b", "main")
            self.commit(project, "Start")

    def close(self) -> None:
        self.folder.cleanup()

    def git(self, repo: Path, *args: str) -> str:
        return subprocess.run([*GIT, "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout

    def commit(self, repo: Path, message: str) -> None:
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", message)

    def miki(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(MIKI), *args], capture_output=True, text=True,
                              env={**self.env, **env})  # fmt: skip

    def start(self) -> None:
        """Make the wiki and connect every project, as a user would."""
        assert self.miki("init", str(self.main)).returncode == 0
        for project in self.projects():
            assert self.miki("add", str(self.main), str(project)).returncode == 0

    def projects(self) -> list:
        return sorted(p for p in self.root.iterdir() if p.is_dir() and p != self.main and (p / ".git").exists())

    def calls(self) -> list:
        return self.calls_file.read_text(encoding="utf-8").splitlines() if self.calls_file.is_file() else []

    def head(self, repo: Path) -> str:
        return self.git(repo, "rev-parse", "HEAD").strip()

    def state(self) -> dict:
        """Every repo's last commit and uncommitted changes, to see that a command changed nothing."""
        return {repo.name: (self.head(repo), self.git(repo, "status", "--porcelain"))
                for repo in [self.main, *self.projects()]}  # fmt: skip

    def wiki_text(self) -> str:
        return "\n".join(p.read_text(encoding="utf-8") for p in sorted((self.main / "wiki").rglob("*.md")))

    def log(self) -> list:
        path = self.main / "findings.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.is_file() else []
