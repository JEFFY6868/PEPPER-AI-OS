"""Custom exceptions for the workspace subsystem."""


class WorkspaceError(RuntimeError):
    """Base exception for workspace-related failures."""


class WorkspaceNotFoundError(WorkspaceError):
    """Raised when a requested workspace path does not exist."""


class WorkspaceNotOpenError(WorkspaceError):
    """Raised when a workspace operation requires an active workspace."""


class GitRepositoryError(WorkspaceError):
    """Raised when git operations cannot be completed for a repository."""


class GitUnavailableError(GitRepositoryError):
    """Raised when the git executable is not available in the environment."""
