"""Engineering adapters and execution interfaces for Pepper AI OS."""

from .adapters.aider import (
    AiderDiffParserAdapter,
    AiderPatchApplyAdapter,
    AiderPromptAdapter,
    AiderRepoMapAdapter,
    AiderSearchReplaceAdapter,
)
from .execution.interfaces import (
    CodebaseManagerPort,
    EditAction,
    EditEngine,
    ExecutionRequest,
    ExecutionResult,
    PatchEngine,
    PromptBuilderPort,
    ValidationEngine,
    ValidationIssue,
    WorkspaceManagerPort,
)
from .execution.manager import ExecutionManager
from .execution.models import EditAction as ExecutionEditAction, ExecutionPlan, ExecutionRequest as ExecutionEngineRequest, ExecutionResult as ExecutionEngineResult, ExecutionSummary, PatchResult, ValidationResult
from .execution.runner import ExecutionRunner
from .execution.validator import Validator

__all__ = [
    "AiderDiffParserAdapter",
    "AiderPatchApplyAdapter",
    "AiderPromptAdapter",
    "AiderRepoMapAdapter",
    "AiderSearchReplaceAdapter",
    "CodebaseManagerPort",
    "ExecutionManager",
    "ExecutionPlan",
    "ExecutionRunner",
    "ExecutionSummary",
    "ExecutionEditAction",
    "ExecutionEngineRequest",
    "ExecutionEngineResult",
    "PatchResult",
    "ValidationResult",
    "Validator",
    "EditAction",
    "EditEngine",
    "ExecutionRequest",
    "ExecutionResult",
    "PatchEngine",
    "PromptBuilderPort",
    "ValidationEngine",
    "ValidationIssue",
    "WorkspaceManagerPort",
]
