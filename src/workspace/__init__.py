"""Workspace and codebase management for Pepper AI OS."""

from .exceptions import GitRepositoryError, GitUnavailableError, WorkspaceError, WorkspaceNotFoundError, WorkspaceNotOpenError
from .filesystem import WorkspaceFilesystem
from .git import GitClient
from .manager import WorkspaceManager
from .models import FileMetadata, RepositoryInspection, WorkspaceRecord, WorkspaceSummary
from .repository import RepositoryInspector
from .scanner import WorkspaceScanner

__all__ = [
    "FileMetadata",
    "GitClient",
    "GitRepositoryError",
    "GitUnavailableError",
    "RepositoryInspection",
    "RepositoryInspector",
    "WorkspaceError",
    "WorkspaceFilesystem",
    "WorkspaceManager",
    "WorkspaceNotFoundError",
    "WorkspaceNotOpenError",
    "WorkspaceRecord",
    "WorkspaceScanner",
    "WorkspaceSummary",
]
