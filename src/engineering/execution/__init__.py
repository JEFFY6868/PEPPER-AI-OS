"""Execution interfaces for engineering operations."""

from .exceptions import ExecutionConfigurationError, ExecutionEngineError, PatchApplicationError, UnsafePathError, ValidationError
from .interfaces import (
    CodebaseManagerPort,
    EditEngine,
    ExecutionRequest as InterfaceExecutionRequest,
    ExecutionResult as InterfaceExecutionResult,
    PatchEngine,
    PromptBuilderPort,
    ValidationEngine,
    ValidationIssue,
    WorkspaceManagerPort,
)

__all__ = [
    "CodebaseManagerPort",
    "DiffEngine",
    "EditAction",
    "EditEngine",
    "EditRequestEngine",
    "ExecutionConfigurationError",
    "ExecutionEngineError",
    "ExecutionManager",
    "ExecutionPlan",
    "ExecutionRequest",
    "ExecutionResult",
    "ExecutionRunner",
    "ExecutionSummary",
    "ExecutionPatchEngine",
    "InterfaceExecutionRequest",
    "InterfaceExecutionResult",
    "PatchApplicationError",
    "PatchEngine",
    "PatchResult",
    "PromptBuilderPort",
    "UnsafePathError",
    "ValidationEngine",
    "ValidationError",
    "ValidationIssue",
    "ValidationResult",
    "Validator",
    "WorkspaceManagerPort",
]


def __getattr__(name: str):
    if name == "DiffEngine":
        from .diff_engine import DiffEngine
        return DiffEngine
    if name == "EditRequestEngine":
        from .edit_engine import EditEngine as EditRequestEngine
        return EditRequestEngine
    if name == "ExecutionManager":
        from .manager import ExecutionManager
        return ExecutionManager
    if name in {"EditAction", "ExecutionPlan", "ExecutionRequest", "ExecutionResult", "ExecutionSummary", "PatchResult", "ValidationResult"}:
        from .models import EditAction, ExecutionPlan, ExecutionRequest, ExecutionResult, ExecutionSummary, PatchResult, ValidationResult
        return {
            "EditAction": EditAction,
            "ExecutionPlan": ExecutionPlan,
            "ExecutionRequest": ExecutionRequest,
            "ExecutionResult": ExecutionResult,
            "ExecutionSummary": ExecutionSummary,
            "PatchResult": PatchResult,
            "ValidationResult": ValidationResult,
        }[name]
    if name == "ExecutionPatchEngine":
        from .patch_engine import PatchEngine as ExecutionPatchEngine
        return ExecutionPatchEngine
    if name == "ExecutionRunner":
        from .runner import ExecutionRunner
        return ExecutionRunner
    if name == "Validator":
        from .validator import Validator
        return Validator
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
