"""Workspace manager orchestration and persistence."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from src.runtime_paths import get_default_data_dir

from .exceptions import WorkspaceNotFoundError
from .models import RepositoryInspection, WorkspaceRecord, WorkspaceSummary
from .repository import RepositoryInspector


class WorkspaceManager:
    """Central entry point for opening, switching, and summarizing workspaces."""

    def __init__(self, storage_path: Optional[Path | str] = None, inspector: Optional[RepositoryInspector] = None) -> None:
        self.storage_path = Path(storage_path) if storage_path is not None else Path(get_default_data_dir()) / "workspaces.json"
        self.inspector = inspector or RepositoryInspector()
        self._workspaces: dict[Path, WorkspaceRecord] = {}
        self._active_workspace: Optional[Path] = None
        self._workspace_summary_cache: dict[Path, WorkspaceSummary] = {}
        self._workspace_inspection_cache: dict[Path, RepositoryInspection] = {}
        self.last_workspace_summary_cache_hit: bool = False
        self.last_workspace_inspection_cache_hit: bool = False
        self._load()

    def open_workspace(self, path: Path | str) -> WorkspaceRecord:
        resolved = self._resolve_path(path)
        if not resolved.exists():
            raise WorkspaceNotFoundError(f"Workspace path does not exist: {resolved}")
        if not resolved.is_dir():
            resolved = resolved.parent

        record = self._workspaces.get(resolved)
        if record is None:
            record = WorkspaceRecord(path=resolved, name=resolved.name)
            self._workspaces[resolved] = record

        self._refresh_record(record)
        self._workspace_summary_cache.pop(resolved, None)
        self._workspace_inspection_cache.pop(resolved, None)
        self._active_workspace = resolved
        self._persist()
        return record

    def close_workspace(self, path: Path | str) -> None:
        resolved = self._resolve_path(path)
        self._workspaces.pop(resolved, None)
        if self._active_workspace == resolved:
            self._active_workspace = None
        self._persist()

    def switch_workspace(self, path: Path | str) -> WorkspaceRecord:
        return self.open_workspace(path)

    def remember_active_workspace(self, path: Path | str) -> WorkspaceRecord:
        return self.open_workspace(path)

    def list_known_workspaces(self) -> list[WorkspaceRecord]:
        return sorted(self._workspaces.values(), key=lambda item: item.last_opened, reverse=True)

    def get_active_workspace(self) -> Optional[WorkspaceRecord]:
        if self._active_workspace is None:
            return None
        return self._workspaces.get(self._active_workspace)

    def get_workspace_summary(self, path: Optional[Path | str] = None) -> WorkspaceSummary:
        workspace_path = self._resolve_path(path) if path is not None else self._active_workspace
        if workspace_path is None:
            raise WorkspaceNotFoundError("No active workspace selected")
        if workspace_path in self._workspace_summary_cache:
            self.last_workspace_summary_cache_hit = True
            return self._workspace_summary_cache[workspace_path]

        self.last_workspace_summary_cache_hit = False
        summary = self.inspector.build_workspace_summary(workspace_path)
        self._workspace_summary_cache[workspace_path] = summary
        return summary

    def get_workspace_inspection(self, path: Optional[Path | str] = None) -> RepositoryInspection:
        workspace_path = self._resolve_path(path) if path is not None else self._active_workspace
        if workspace_path is None:
            raise WorkspaceNotFoundError("No active workspace selected")
        if workspace_path in self._workspace_inspection_cache:
            self.last_workspace_inspection_cache_hit = True
            return self._workspace_inspection_cache[workspace_path]

        self.last_workspace_inspection_cache_hit = False
        inspection = self.inspector.inspect(workspace_path)
        self._workspace_inspection_cache[workspace_path] = inspection
        return inspection

    def _refresh_record(self, record: WorkspaceRecord) -> None:
        inspection = self.inspector.inspect(record.path)
        record.inspection = inspection
        record.repository_root = inspection.root
        record.repository_name = inspection.root.name if inspection.root else record.path.name
        record.active = True
        record.last_opened = self._now()

    def _load(self) -> None:
        if not self.storage_path.exists():
            return
        try:
            payload = json.loads(self.storage_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return

        self._active_workspace = Path(payload["active_workspace"]).resolve() if payload.get("active_workspace") else None
        for item in payload.get("workspaces", []):
            record = WorkspaceRecord.from_dict(item)
            self._workspaces[record.path.resolve()] = record

    def _persist(self) -> None:
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "active_workspace": str(self._active_workspace) if self._active_workspace is not None else None,
            "workspaces": [record.to_dict() for record in self._workspaces.values()],
        }
        self.storage_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _resolve_path(self, path: Path | str) -> Path:
        resolved = Path(path).expanduser().resolve()
        return resolved

    @staticmethod
    def _now():
        from datetime import datetime, timezone

        return datetime.now(timezone.utc)
