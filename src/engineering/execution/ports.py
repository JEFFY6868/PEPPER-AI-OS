from __future__ import annotations

from pathlib import Path
from typing import Any

from src.workspace.exceptions import WorkspaceNotOpenError


class WorkspaceManagerPortAdapter:
    """Adapt Pepper's WorkspaceManager to the execution engine port interface."""

    def __init__(self, workspace_manager: Any) -> None:
        self.workspace_manager = workspace_manager

    def read_file(self, path: str) -> str:
        if hasattr(self.workspace_manager, "read_file") and callable(self.workspace_manager.read_file):
            return self.workspace_manager.read_file(path)
        resolved = self._resolve_path(path)
        return resolved.read_text(encoding="utf-8")

    def write_file(self, path: str, content: str) -> None:
        if hasattr(self.workspace_manager, "write_file") and callable(self.workspace_manager.write_file):
            self.workspace_manager.write_file(path, content)
            return
        resolved = self._resolve_path(path)
        resolved.parent.mkdir(parents=True, exist_ok=True)
        resolved.write_text(content, encoding="utf-8")

    def exists(self, path: str) -> bool:
        if hasattr(self.workspace_manager, "exists") and callable(self.workspace_manager.exists):
            return self.workspace_manager.exists(path)
        return self._resolve_path(path).exists()

    def list_files(self, root: str | None = None) -> list[str]:
        if hasattr(self.workspace_manager, "list_files") and callable(self.workspace_manager.list_files):
            return self.workspace_manager.list_files(root)
        base_path = self._resolve_path(root or ".")
        if base_path.is_file():
            return [str(base_path.relative_to(self._workspace_root())).replace("\\", "/")]
        return [str(path.relative_to(self._workspace_root())).replace("\\", "/") for path in sorted(base_path.rglob("*")) if path.is_file()]

    def _resolve_path(self, path: str) -> Path:
        active_workspace = None
        get_active = getattr(self.workspace_manager, "get_active_workspace", None)
        if callable(get_active):
            active_workspace = get_active()
        if active_workspace is not None:
            repository_root = Path(getattr(active_workspace, "repository_root", None) or getattr(active_workspace, "path", None)).expanduser().resolve()
        else:
            repository_root = Path.cwd().resolve()

        resolved = Path(path).expanduser()
        if not resolved.is_absolute():
            resolved = repository_root / resolved
        return resolved.resolve()

    def _workspace_root(self) -> Path:
        active_workspace = None
        get_active = getattr(self.workspace_manager, "get_active_workspace", None)
        if callable(get_active):
            active_workspace = get_active()
        if active_workspace is not None:
            repository_root = getattr(active_workspace, "repository_root", None) or getattr(active_workspace, "path", None)
            return Path(repository_root).expanduser().resolve()
        return Path.cwd().resolve()


class CodebaseManagerPortAdapter:
    """Adapt Pepper's CodebaseManager to the execution engine port interface."""

    def __init__(self, codebase_manager: Any) -> None:
        self.codebase_manager = codebase_manager

    def list_repository_files(self, workspace_id: str | None = None) -> list[str]:
        if hasattr(self.codebase_manager, "list_repository_files") and callable(self.codebase_manager.list_repository_files):
            return self.codebase_manager.list_repository_files(workspace_id)
        repository_path = self._resolve_repository_path(workspace_id)
        index = self.codebase_manager.index_repository(repository_path)
        return [str(entry.path.relative_to(index.repository_path)) for entry in index.files]

    def get_repository_root(self, workspace_id: str | None = None) -> str:
        if hasattr(self.codebase_manager, "get_repository_root") and callable(self.codebase_manager.get_repository_root):
            return self.codebase_manager.get_repository_root(workspace_id)
        return str(self._resolve_repository_path(workspace_id))

    def _resolve_repository_path(self, workspace_id: str | None) -> Path:
        resolve_method = getattr(self.codebase_manager, "_resolve_repository_path", None)
        if workspace_id is None and callable(resolve_method):
            return resolve_method(None)
        resolved = Path(workspace_id).expanduser().resolve() if workspace_id is not None else Path.cwd().resolve()
        if resolved.exists():
            return resolved
        return resolved
