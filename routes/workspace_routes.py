"""Workspace API - browse server directories and manage workspace state.

This module provides two distinct APIs:
1. Filesystem browsing (/browse, /vet) for directory navigation (admin-only)
2. Workspace management (get, open, switch, list, summary) using WorkspaceManager
"""
import os
import logging
from pathlib import Path
from typing import Optional, List

from fastapi import APIRouter, Request, HTTPException, Query
from pydantic import BaseModel

from src.auth_helpers import get_current_user
from src.tool_security import owner_is_admin_or_single_user
from src.workspace import (
    WorkspaceManager,
    WorkspaceNotFoundError,
    WorkspaceNotOpenError,
    RepositoryInspection,
)

logger = logging.getLogger(__name__)

# Cap entries returned per directory (mirrors filesystem_tools._CODENAV_MAX_HITS).
# A huge directory shouldn't dump thousands of rows into the picker; the user can
# type/paste a path to jump straight in instead.
_MAX_BROWSE_DIRS = 500


# ========= Request/Response Models =========
class OpenWorkspaceRequest(BaseModel):
    path: str


class RepositoryInspectionResponse(BaseModel):
    path: str
    root: Optional[str] = None
    is_git_repository: bool = False
    languages: List[str] = []
    frameworks: List[str] = []
    package_managers: List[str] = []
    build_systems: List[str] = []
    test_frameworks: List[str] = []
    readme_files: List[str] = []
    source_directories: List[str] = []
    virtual_environments: List[str] = []

    @classmethod
    def from_inspection(cls, inspection: RepositoryInspection) -> "RepositoryInspectionResponse":
        return cls(
            path=str(inspection.path),
            root=str(inspection.root) if inspection.root else None,
            is_git_repository=inspection.is_git_repository,
            languages=list(inspection.languages),
            frameworks=list(inspection.frameworks),
            package_managers=list(inspection.package_managers),
            build_systems=list(inspection.build_systems),
            test_frameworks=list(inspection.test_frameworks),
            readme_files=list(inspection.readme_files),
            source_directories=list(inspection.source_directories),
            virtual_environments=list(inspection.virtual_environments),
        )


class WorkspaceRecordResponse(BaseModel):
    path: str
    name: str
    repository_name: Optional[str] = None
    repository_root: Optional[str] = None
    active: bool = False
    last_opened: str = ""


class WorkspaceSummaryResponse(BaseModel):
    workspace_path: str
    repository_name: Optional[str]
    languages: List[str] = []
    frameworks: List[str] = []
    package_manager: Optional[str] = None
    git_status: Optional[str] = None
    current_branch: Optional[str] = None
    project_structure: List[str] = []
    readiness_state: str


def setup_workspace_routes(workspace_manager: Optional[WorkspaceManager] = None) -> APIRouter:
    """Set up workspace management and filesystem browsing routes.

    Args:
        workspace_manager: Optional WorkspaceManager instance. If None, workspace
                          management endpoints will return 503 (Service Unavailable).
    """
    router = APIRouter(prefix="/api/workspace", tags=["workspace"])
    _workspace_manager = workspace_manager

    @router.get("/browse")
    def browse(request: Request, path: str = Query(default="")):
        """List subdirectories of `path` (default: home) so the UI can navigate
        the server filesystem and pick a workspace folder. Directories only.

        ADMIN-ONLY: this enumerates the server filesystem, so it is gated the
        same way the file/shell tools are (read_file/write_file/bash are in
        NON_ADMIN_BLOCKED_TOOLS). A non-admin who can't use those tools must not
        be able to map the host's directory tree either.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace browsing is admin-only")

        # Resolve symlinks so the reported path is canonical and the UI navigates
        # real directories (defends against symlink games in displayed paths).
        target = os.path.realpath(os.path.expanduser(path.strip() or "~"))
        if not os.path.isdir(target):
            target = os.path.realpath(os.path.expanduser("~"))

        dirs = []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    try:
                        # Don't follow symlinks when classifying - a symlinked
                        # dir is skipped rather than letting the browser wander
                        # off via a link. Hidden entries are omitted.
                        if entry.is_dir(follow_symlinks=False) and not entry.name.startswith("."):
                            # Build the child path server-side with os.path.join
                            # so it's correct on Windows (backslashes) and Linux.
                            dirs.append({"name": entry.name, "path": os.path.join(target, entry.name)})
                    except OSError:
                        continue
        except (PermissionError, OSError):
            dirs = []

        dirs_sorted = sorted(dirs, key=lambda d: d["name"].lower())
        truncated = len(dirs_sorted) > _MAX_BROWSE_DIRS
        parent = os.path.dirname(target)
        from src.tool_execution import vet_workspace
        return {
            "path": target,
            "parent": parent if parent and parent != target else None,
            "dirs": dirs_sorted[:_MAX_BROWSE_DIRS],
            "truncated": truncated,
            # Whether this directory may be bound as a workspace (filesystem
            # roots and sensitive dirs may be browsed through but not chosen).
            "selectable": vet_workspace(target) is not None,
        }

    @router.get("/vet")
    def vet(request: Request, path: str = Query(default="")):
        """Validate a workspace path without binding it.

        The UI calls this before persisting a manually typed path (/workspace
        set) so a typo, file path, deleted folder, sensitive dir, or filesystem
        root is rejected up front with the canonical path returned on success,
        instead of being stored client-side and silently dropped at chat time.
        Admin-gated like /browse: it confirms path existence on the host.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace selection is admin-only")
        from src.tool_execution import vet_workspace
        resolved = vet_workspace(path)
        return {"ok": resolved is not None, "path": resolved}

    # ========= Workspace Manager Routes =========
    # These endpoints expose the WorkspaceManager API for managing
    # and inspecting local software projects.

    def _require_workspace_manager():
        """Ensure workspace manager is available, raise 503 if not."""
        if _workspace_manager is None:
            raise HTTPException(status_code=503, detail="Workspace manager not initialized")
        return _workspace_manager

    @router.get("/active", response_model=Optional[WorkspaceRecordResponse])
    async def get_active_workspace(request: Request):
        """Get the currently active workspace, if any."""
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            active = manager.get_active_workspace()
            if active is None:
                return None
            return WorkspaceRecordResponse(
                path=str(active.path),
                name=active.name,
                repository_name=active.repository_name,
                repository_root=str(active.repository_root) if active.repository_root else None,
                active=active.active,
                last_opened=active.last_opened.isoformat(),
            )
        except Exception as exc:
            logger.exception("Failed to get active workspace: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to get active workspace: {exc}")

    @router.post("/open", response_model=WorkspaceRecordResponse)
    async def open_workspace(request: Request, body: OpenWorkspaceRequest):
        """Open a workspace at the given path.

        Opens the workspace and makes it active. Performs repository inspection
        to detect languages, frameworks, package managers, etc.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            path = Path(body.path).expanduser().resolve()
            if not path.exists():
                raise HTTPException(status_code=404, detail=f"Path does not exist: {path}")

            record = manager.open_workspace(path)
            codebase_manager = getattr(request.app.state, "codebase_manager", None)
            if codebase_manager is not None:
                try:
                    codebase_manager.index_repository(path)
                except Exception as exc:
                    logger.warning("Failed to index repository after opening workspace: %s", exc)
            return WorkspaceRecordResponse(
                path=str(record.path),
                name=record.name,
                repository_name=record.repository_name,
                repository_root=str(record.repository_root) if record.repository_root else None,
                active=record.active,
                last_opened=record.last_opened.isoformat(),
            )
        except WorkspaceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except Exception as exc:
            logger.exception("Failed to open workspace: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to open workspace: {exc}")

    @router.post("/switch", response_model=WorkspaceRecordResponse)
    async def switch_workspace(request: Request, body: OpenWorkspaceRequest):
        """Switch to a different workspace.

        Closes the current workspace (if any) and opens a new one.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            path = Path(body.path).expanduser().resolve()
            if not path.exists():
                raise HTTPException(status_code=404, detail=f"Path does not exist: {path}")

            record = manager.switch_workspace(path)
            codebase_manager = getattr(request.app.state, "codebase_manager", None)
            if codebase_manager is not None:
                try:
                    codebase_manager.index_repository(path)
                except Exception as exc:
                    logger.warning("Failed to index repository after switching workspace: %s", exc)
            return WorkspaceRecordResponse(
                path=str(record.path),
                name=record.name,
                repository_name=record.repository_name,
                repository_root=str(record.repository_root) if record.repository_root else None,
                active=record.active,
                last_opened=record.last_opened.isoformat(),
            )
        except WorkspaceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except Exception as exc:
            logger.exception("Failed to switch workspace: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to switch workspace: {exc}")

    @router.get("/list", response_model=List[WorkspaceRecordResponse])
    async def list_workspaces(request: Request):
        """List all known workspaces, sorted by most recently opened."""
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            records = manager.list_known_workspaces()
            return [
                WorkspaceRecordResponse(
                    path=str(record.path),
                    name=record.name,
                    repository_name=record.repository_name,
                    repository_root=str(record.repository_root) if record.repository_root else None,
                    active=record.active,
                    last_opened=record.last_opened.isoformat(),
                )
                for record in records
            ]
        except Exception as exc:
            logger.exception("Failed to list workspaces: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to list workspaces: {exc}")

    @router.get("/summary", response_model=WorkspaceSummaryResponse)
    async def get_workspace_summary(request: Request, path: Optional[str] = Query(None)):
        """Get a structured summary of a workspace.

        If path is omitted, summarizes the active workspace.
        Returns: project structure, languages, frameworks, package manager,
                 git status, current branch, and readiness state.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            workspace_path = Path(path).expanduser().resolve() if path else None
            summary = manager.get_workspace_summary(workspace_path)
            return WorkspaceSummaryResponse(
                workspace_path=str(summary.workspace_path),
                repository_name=summary.repository_name,
                languages=list(summary.languages),
                frameworks=list(summary.frameworks),
                package_manager=summary.package_manager,
                git_status=summary.git_status,
                current_branch=summary.current_branch,
                project_structure=list(summary.project_structure),
                readiness_state=summary.readiness_state,
            )
        except WorkspaceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except WorkspaceNotOpenError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        except Exception as exc:
            logger.exception("Failed to get workspace summary: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to get workspace summary: {exc}")

    @router.get("/inspect", response_model=RepositoryInspectionResponse)
    async def inspect_repository(request: Request, path: Optional[str] = Query(None)):
        """Inspect a repository without opening it.

        Returns detailed metadata: languages, frameworks, build systems,
        test frameworks, virtual environments, etc.
        If path is omitted, inspects the active workspace.
        """
        owner = get_current_user(request)
        if not owner_is_admin_or_single_user(owner):
            raise HTTPException(status_code=403, detail="Workspace access is admin-only")

        manager = _require_workspace_manager()
        try:
            workspace_path = Path(path).expanduser().resolve() if path else None
            inspector = manager.inspector
            if workspace_path is None:
                active = manager.get_active_workspace()
                if active is None:
                    raise HTTPException(status_code=400, detail="No active workspace")
                workspace_path = active.path
            inspection = inspector.inspect(workspace_path)
            return RepositoryInspectionResponse.from_inspection(inspection)
        except WorkspaceNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc))
        except Exception as exc:
            logger.exception("Failed to inspect repository: %s", exc)
            raise HTTPException(status_code=500, detail=f"Failed to inspect repository: {exc}")

    return router
