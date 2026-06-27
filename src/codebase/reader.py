"""File reading helpers for the codebase manager."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .exceptions import UnsupportedFileError
from .models import FileReadResult

SUPPORTED_EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".html": "html",
    ".css": "css",
    ".json": "json",
    ".md": "markdown",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
}


class FileReader:
    """Read repository files while preserving semantic metadata."""

    def read(self, path: Path | str, repository_path: Optional[Path | str] = None) -> FileReadResult:
        resolved = self._resolve_path(path, repository_path)
        if not resolved.exists():
            raise FileNotFoundError(resolved)
        if not resolved.is_file():
            raise UnsupportedFileError(f"Path is not a file: {resolved}")

        suffix = resolved.suffix.lower()
        if suffix not in SUPPORTED_EXTENSIONS and not resolved.name.startswith("."):
            raise UnsupportedFileError(f"Unsupported file type: {resolved}")

        contents = resolved.read_text(encoding="utf-8", errors="replace")
        return FileReadResult(
            path=resolved,
            language=SUPPORTED_EXTENSIONS.get(suffix, "text"),
            size=resolved.stat().st_size,
            contents=contents,
        )

    def detect_language(self, path: Path | str) -> str:
        suffix = Path(path).suffix.lower()
        return SUPPORTED_EXTENSIONS.get(suffix, "text")

    def _resolve_path(self, path: Path | str, repository_path: Optional[Path | str]) -> Path:
        candidate = Path(path).expanduser()
        if not candidate.is_absolute():
            base_path = Path(repository_path).expanduser().resolve() if repository_path is not None else Path.cwd()
            candidate = base_path / candidate
        return candidate.resolve()
