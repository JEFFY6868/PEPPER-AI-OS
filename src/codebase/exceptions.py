"""Exceptions for the codebase manager subsystem."""

from __future__ import annotations


class CodebaseError(RuntimeError):
    """Base exception for codebase manager failures."""


class RepositoryNotFoundError(CodebaseError):
    """Raised when a repository cannot be resolved."""


class WorkspaceRequiredError(CodebaseError):
    """Raised when an active workspace is required but none is available."""


class UnsupportedFileError(CodebaseError):
    """Raised when a file type is not supported by the reader."""
