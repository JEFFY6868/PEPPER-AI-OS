"""Data models for the codebase manager subsystem."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class FileReadResult:
    """The result of reading a repository file."""

    path: Path
    language: str
    size: int
    contents: str


@dataclass(slots=True)
class SearchItem:
    """A single match returned by a repository search."""

    path: Path
    language: str
    line_number: int
    line_text: str
    match_kind: str = "text"
    score: float = 0.0


@dataclass(slots=True)
class SearchResult:
    """Structured search output for repository content."""

    query: str
    kind: str
    total: int
    results: list[SearchItem] = field(default_factory=list)


@dataclass(slots=True)
class IndexEntry:
    """Information about one indexed source file."""

    path: Path
    language: str
    directory: str
    size: int
    extension: str


@dataclass(slots=True)
class RepositoryIndex:
    """A reusable repository index for codebase navigation."""

    repository_path: Path
    generated_at: datetime
    files: list[IndexEntry]
    languages: tuple[str, ...]
    directories: tuple[str, ...]
    cache_path: Optional[Path] = None


@dataclass(slots=True)
class SymbolInfo:
    """A parsed Python symbol associated with a repository file."""

    name: str
    kind: str
    file_path: Path
    line_number: int
    docstring: Optional[str] = None
    decorators: tuple[str, ...] = field(default_factory=tuple)
    parent: Optional[str] = None
    module: Optional[str] = None


@dataclass(slots=True)
class ProjectSummary:
    """A high-level overview of the repository."""

    repository: Path
    workspace_path: Path
    languages: tuple[str, ...]
    directories: tuple[str, ...]
    files: int
    classes: int
    functions: int
    routes: int
    entry_points: tuple[str, ...]
    imports: int
    frameworks: tuple[str, ...]
    package_managers: tuple[str, ...]
    git_branch: Optional[str]
