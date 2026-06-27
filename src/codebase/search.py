"""Repository search helpers for the codebase manager."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from .exceptions import UnsupportedFileError
from .models import SearchItem, SearchResult
from .reader import FileReader, SUPPORTED_EXTENSIONS


class RepositorySearcher:
    """Search repository contents by text, filename, extension, or directory."""

    def __init__(self, reader: Optional[FileReader] = None) -> None:
        self.reader = reader or FileReader()

    def search(self, query: str, repository_path: Path | str, kind: str = "text") -> SearchResult:
        resolved = Path(repository_path).expanduser().resolve()
        if kind == "text":
            return self.search_text(query, resolved)
        if kind == "filename":
            return self.search_filename(query, resolved)
        if kind == "extension":
            return self.search_extension(query, resolved)
        if kind == "directory":
            return self.search_directory(query, resolved)
        raise ValueError(f"Unsupported search kind: {kind}")

    def search_text(self, query: str, repository_path: Path | str) -> SearchResult:
        resolved = Path(repository_path).expanduser().resolve()
        results: list[SearchItem] = []
        for path in self._iter_candidate_files(resolved):
            try:
                file_result = self.reader.read(path, resolved)
            except (FileNotFoundError, OSError, UnsupportedFileError):
                continue
            for line_number, line in enumerate(file_result.contents.splitlines(), start=1):
                if query.lower() in line.lower():
                    results.append(
                        SearchItem(
                            path=path,
                            language=file_result.language,
                            line_number=line_number,
                            line_text=line.strip(),
                            match_kind="text",
                        )
                    )
        return SearchResult(query=query, kind="text", total=len(results), results=results)

    def search_filename(self, query: str, repository_path: Path | str) -> SearchResult:
        resolved = Path(repository_path).expanduser().resolve()
        results: list[SearchItem] = []
        needle = query.lower()
        for path in self._iter_candidate_files(resolved):
            if needle in path.name.lower():
                results.append(
                    SearchItem(
                        path=path,
                        language=self.reader.detect_language(path),
                        line_number=1,
                        line_text=path.name,
                        match_kind="filename",
                    )
                )
        return SearchResult(query=query, kind="filename", total=len(results), results=results)

    def search_extension(self, query: str, repository_path: Path | str) -> SearchResult:
        resolved = Path(repository_path).expanduser().resolve()
        results: list[SearchItem] = []
        normalized = query.lower().lstrip(".")
        for path in self._iter_candidate_files(resolved):
            if path.suffix.lower().lstrip(".") == normalized:
                results.append(
                    SearchItem(
                        path=path,
                        language=self.reader.detect_language(path),
                        line_number=1,
                        line_text=path.suffix,
                        match_kind="extension",
                    )
                )
        return SearchResult(query=query, kind="extension", total=len(results), results=results)

    def search_directory(self, query: str, repository_path: Path | str) -> SearchResult:
        resolved = Path(repository_path).expanduser().resolve()
        results: list[SearchItem] = []
        needle = query.lower()
        for path in self._iter_candidate_files(resolved):
            relative_parts = path.relative_to(resolved).parts[:-1]
            for part in relative_parts:
                if needle in part.lower():
                    results.append(
                        SearchItem(
                            path=path,
                            language=self.reader.detect_language(path),
                            line_number=1,
                            line_text="/".join(relative_parts),
                            match_kind="directory",
                        )
                    )
                    break
        return SearchResult(query=query, kind="directory", total=len(results), results=results)

    def _iter_candidate_files(self, repository_path: Path) -> list[Path]:
        candidates: list[Path] = []
        ignore_dirs = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache", "dist", "build"}
        for root, dirs, files in os.walk(repository_path):
            dirs[:] = [name for name in dirs if name not in ignore_dirs]
            for file_name in files:
                path = Path(root, file_name)
                suffix = path.suffix.lower()
                if suffix in SUPPORTED_EXTENSIONS or path.name.startswith("."):
                    candidates.append(path)
        return sorted(candidates)
