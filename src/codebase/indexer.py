"""Reusable repository indexing for the codebase manager."""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from .models import IndexEntry, RepositoryIndex
from .reader import SUPPORTED_EXTENSIONS


class RepositoryIndexer:
    """Builds a reusable index for repository files, using cache metadata to skip unchanged scans."""

    def __init__(self, cache_dir: Optional[Path | str] = None) -> None:
        self.cache_dir = Path(cache_dir).expanduser().resolve() if cache_dir is not None else Path("/tmp/pepper-codebase-cache")

    def build_index(self, repository_path: Path | str, force: bool = False) -> RepositoryIndex:
        resolved = Path(repository_path).expanduser().resolve()
        cache_path = self._cache_path(resolved)
        if not force and cache_path.exists():
            cached = self._load_cached_index(cache_path)
            if cached is not None and cached.repository_path == resolved:
                return cached

        files: list[IndexEntry] = []
        ignore_dirs = {".git", ".venv", "venv", "__pycache__", "pycache", "node_modules", ".pytest_cache", "dist", "build"}
        for root, dirs, filenames in os.walk(resolved):
            dirs[:] = [name for name in dirs if name not in ignore_dirs and not name.startswith('.')]
            for filename in sorted(filenames):
                path = Path(root, filename)
                suffix = path.suffix.lower()
                if suffix not in SUPPORTED_EXTENSIONS and not path.name.startswith("."):
                    continue
                rel_path = path.relative_to(resolved)
                files.append(
                    IndexEntry(
                        path=path.resolve(),
                        language=SUPPORTED_EXTENSIONS.get(suffix, "text"),
                        directory=str(rel_path.parent) if rel_path.parent != Path(".") else ".",
                        size=path.stat().st_size,
                        extension=suffix,
                    )
                )

        index = RepositoryIndex(
            repository_path=resolved,
            generated_at=datetime.now(timezone.utc),
            files=sorted(files, key=lambda item: str(item.path)),
            languages=tuple(sorted({entry.language for entry in files})),
            directories=tuple(sorted({entry.directory for entry in files})),
            cache_path=cache_path,
        )
        self._write_cache(index)
        return index

    def _cache_path(self, repository_path: Path) -> Path:
        digest = hashlib.sha256(str(repository_path.resolve()).encode("utf-8")).hexdigest()[:16]
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        return self.cache_dir / f"{digest}.json"

    def _write_cache(self, index: RepositoryIndex) -> None:
        payload = {
            "repository_path": str(index.repository_path),
            "generated_at": index.generated_at.isoformat(),
            "files": [
                {
                    "path": str(entry.path),
                    "language": entry.language,
                    "directory": entry.directory,
                    "size": entry.size,
                    "extension": entry.extension,
                }
                for entry in index.files
            ],
            "languages": list(index.languages),
            "directories": list(index.directories),
        }
        if index.cache_path is not None:
            index.cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _load_cached_index(self, cache_path: Path) -> Optional[RepositoryIndex]:
        try:
            payload = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None
        files = [
            IndexEntry(
                path=Path(entry["path"]),
                language=entry["language"],
                directory=entry["directory"],
                size=entry["size"],
                extension=entry["extension"],
            )
            for entry in payload.get("files", [])
        ]
        return RepositoryIndex(
            repository_path=Path(payload["repository_path"]),
            generated_at=datetime.fromisoformat(payload.get("generated_at", datetime.now(timezone.utc).isoformat())),
            files=files,
            languages=tuple(payload.get("languages", [])),
            directories=tuple(payload.get("directories", [])),
            cache_path=cache_path,
        )
