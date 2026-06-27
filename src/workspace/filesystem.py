"""Filesystem helpers for inspecting workspace contents."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional, Sequence

from .exceptions import WorkspaceNotFoundError
from .models import FileMetadata


class WorkspaceFilesystem:
    """Small filesystem façade that keeps workspace inspection logic centralized."""

    DEFAULT_SKIP_DIRS = frozenset({".git", ".hg", ".svn", "node_modules", "venv", ".venv", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist", "build"})

    def __init__(self, root: Optional[Path | str] = None) -> None:
        self.root = Path(root).resolve() if root is not None else None

    def _resolve(self, path: Path | str) -> Path:
        candidate = Path(path)
        if not candidate.is_absolute():
            if self.root is None:
                candidate = Path.cwd() / candidate
            else:
                candidate = self.root / candidate
        return candidate.resolve()

    def read_file(self, path: Path | str, encoding: str = "utf-8", errors: str = "replace") -> str:
        resolved = self._resolve(path)
        if not resolved.exists():
            raise WorkspaceNotFoundError(f"Path not found: {resolved}")
        if not resolved.is_file():
            raise IsADirectoryError(f"Path is not a file: {resolved}")
        return resolved.read_text(encoding=encoding, errors=errors)

    def list_directory(self, path: Path | str, *, include_hidden: bool = False, skip_dirs: Optional[Iterable[str]] = None) -> list[Path]:
        resolved = self._resolve(path)
        if not resolved.exists():
            raise WorkspaceNotFoundError(f"Path not found: {resolved}")
        if not resolved.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {resolved}")

        skip = set(skip_dirs or self.DEFAULT_SKIP_DIRS)
        entries: list[Path] = []
        for child in sorted(resolved.iterdir(), key=lambda item: item.name.lower()):
            if not include_hidden and child.name.startswith("."):
                continue
            if child.name in skip:
                continue
            entries.append(child)
        return entries

    def search_files(self, path: Path | str, pattern: str = "*", *, recursive: bool = True) -> list[Path]:
        resolved = self._resolve(path)
        if not resolved.exists():
            raise WorkspaceNotFoundError(f"Path not found: {resolved}")
        if not resolved.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {resolved}")

        if recursive:
            matches = [item for item in resolved.rglob(pattern) if item.is_file()]
        else:
            matches = [item for item in resolved.glob(pattern) if item.is_file()]
        return sorted(matches, key=lambda item: str(item))

    def find_files_by_extension(self, path: Path | str, extensions: Sequence[str], *, recursive: bool = True) -> list[Path]:
        normalized = {ext.lower().lstrip(".") for ext in extensions}
        matched: list[Path] = []
        for candidate in self.search_files(path, "**/*" if recursive else "*", recursive=recursive):
            if candidate.suffix.lower().lstrip(".") in normalized:
                matched.append(candidate)
        return matched

    def get_file_metadata(self, path: Path | str) -> FileMetadata:
        resolved = self._resolve(path)
        stat_result = resolved.stat() if resolved.exists() else None
        modified_at = None
        if stat_result is not None:
            modified_at = datetime.fromtimestamp(stat_result.st_mtime, tz=timezone.utc)
        return FileMetadata(
            path=resolved,
            exists=resolved.exists(),
            is_file=resolved.is_file() if resolved.exists() else False,
            is_dir=resolved.is_dir() if resolved.exists() else False,
            size=stat_result.st_size if stat_result else 0,
            modified_at=modified_at,
            extension=resolved.suffix.lower(),
        )
