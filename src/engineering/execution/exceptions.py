from __future__ import annotations


class ExecutionEngineError(RuntimeError):
    """Base class for execution engine failures."""


class ExecutionConfigurationError(ExecutionEngineError):
    """Raised when required execution dependencies are missing."""


class ValidationError(ExecutionEngineError):
    """Raised when requested edits cannot be validated safely."""


class PatchApplicationError(ExecutionEngineError):
    """Raised when patch application fails."""


class UnsafePathError(ValidationError):
    """Raised when a requested path escapes the workspace."""
