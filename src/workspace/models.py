"""Dataclasses and value objects for the workspace subsystem."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional


@dataclass(slots=True)
class FileMetadata:
    """Metadata for a workspace file or directory."""

    path: Path
    exists: bool
    is_file: bool
    is_dir: bool
    size: int = 0
    modified_at: Optional[datetime] = None
    extension: str = ""


@dataclass(slots=True)
class RepositoryInspection:
    """Structured metadata gathered from a repository-like workspace."""

    path: Path
    root: Optional[Path] = None
    is_git_repository: bool = False
    languages: tuple[str, ...] = field(default_factory=tuple)
    frameworks: tuple[str, ...] = field(default_factory=tuple)
    package_managers: tuple[str, ...] = field(default_factory=tuple)
    build_systems: tuple[str, ...] = field(default_factory=tuple)
    test_frameworks: tuple[str, ...] = field(default_factory=tuple)
    readme_files: tuple[str, ...] = field(default_factory=tuple)
    source_directories: tuple[str, ...] = field(default_factory=tuple)
    virtual_environments: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "root": str(self.root) if self.root else None,
            "is_git_repository": self.is_git_repository,
            "languages": list(self.languages),
            "frameworks": list(self.frameworks),
            "package_managers": list(self.package_managers),
            "build_systems": list(self.build_systems),
            "test_frameworks": list(self.test_frameworks),
            "readme_files": list(self.readme_files),
            "source_directories": list(self.source_directories),
            "virtual_environments": list(self.virtual_environments),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "RepositoryInspection":
        return cls(
            path=Path(payload["path"]),
            root=Path(payload["root"]) if payload.get("root") else None,
            is_git_repository=bool(payload.get("is_git_repository", False)),
            languages=tuple(payload.get("languages", [])),
            frameworks=tuple(payload.get("frameworks", [])),
            package_managers=tuple(payload.get("package_managers", [])),
            build_systems=tuple(payload.get("build_systems", [])),
            test_frameworks=tuple(payload.get("test_frameworks", [])),
            readme_files=tuple(payload.get("readme_files", [])),
            source_directories=tuple(payload.get("source_directories", [])),
            virtual_environments=tuple(payload.get("virtual_environments", [])),
        )


@dataclass(slots=True)
class WorkspaceRecord:
    """Persisted representation of a workspace the manager knows about."""

    path: Path
    name: str
    repository_name: Optional[str] = None
    repository_root: Optional[Path] = None
    active: bool = False
    inspection: Optional[RepositoryInspection] = None
    last_opened: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "name": self.name,
            "repository_name": self.repository_name,
            "repository_root": str(self.repository_root) if self.repository_root else None,
            "active": self.active,
            "inspection": self.inspection.to_dict() if self.inspection else None,
            "last_opened": self.last_opened.isoformat(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, Any]) -> "WorkspaceRecord":
        inspection = None
        if payload.get("inspection"):
            inspection = RepositoryInspection.from_dict(payload["inspection"])
        return cls(
            path=Path(payload["path"]),
            name=payload.get("name", Path(payload["path"]).name),
            repository_name=payload.get("repository_name"),
            repository_root=Path(payload["repository_root"]) if payload.get("repository_root") else None,
            active=bool(payload.get("active", False)),
            inspection=inspection,
            last_opened=datetime.fromisoformat(payload.get("last_opened", datetime.now(timezone.utc).isoformat())),
        )


@dataclass(slots=True)
class WorkspaceSummary:
    """A concise overview of a workspace that can be surfaced to agents or UIs."""

    workspace_path: Path
    repository_name: Optional[str]
    languages: tuple[str, ...]
    frameworks: tuple[str, ...]
    package_manager: Optional[str]
    git_status: Optional[str]
    current_branch: Optional[str]
    project_structure: tuple[str, ...]
    readiness_state: str
