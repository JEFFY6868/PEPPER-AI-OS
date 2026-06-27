"""Git integration helpers for workspace inspection."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Optional

from .exceptions import GitUnavailableError


class GitClient:
    """Thin wrapper around git commands used by the workspace manager."""

    def __init__(self, git_executable: Optional[str] = None) -> None:
        self.git_executable = git_executable or shutil.which("git")

    def is_available(self) -> bool:
        return bool(self.git_executable)

    def is_repository(self, path: Path | str) -> bool:
        return self.get_repository_root(path) is not None

    def get_repository_root(self, path: Path | str) -> Optional[Path]:
        if not self.is_available():
            raise GitUnavailableError("git is not available")
        resolved = Path(path).resolve()
        result = self._run_git(resolved, ["rev-parse", "--show-toplevel"])
        if result is None:
            return None
        return Path(result.strip())

    def get_status(self, path: Path | str) -> Optional[str]:
        if not self.is_available():
            return None
        result = self._run_git(Path(path).resolve(), ["status", "--short"])
        return result if result is not None else None

    def get_current_branch(self, path: Path | str) -> Optional[str]:
        if not self.is_available():
            return None
        result = self._run_git(Path(path).resolve(), ["branch", "--show-current"])
        return result.strip() if result else None

    def get_recent_commits(self, path: Path | str, limit: int = 5) -> list[str]:
        if not self.is_available():
            return []
        result = self._run_git(Path(path).resolve(), ["log", "--oneline", f"-n{limit}"])
        if not result:
            return []
        return [line.strip() for line in result.splitlines() if line.strip()]

    def get_changed_files(self, path: Path | str) -> list[str]:
        if not self.is_available():
            return []
        result = self._run_git(Path(path).resolve(), ["diff", "--name-only"])
        if not result:
            return []
        return [line.strip() for line in result.splitlines() if line.strip()]

    def _run_git(self, path: Path, args: list[str]) -> Optional[str]:
        if not self.is_available():
            raise GitUnavailableError("git is not available")
        try:
            completed = subprocess.run(
                [self.git_executable, *args],
                cwd=path,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
        except (subprocess.SubprocessError, OSError):
            return None

        if completed.returncode != 0:
            return None
        return completed.stdout
