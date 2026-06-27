from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .interfaces import EditAction as InterfaceEditAction


EditAction = InterfaceEditAction


@dataclass(slots=True)
class ExecutionPlan:
    workspace_id: str
    instructions: str
    target_files: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    raw_plan: Any | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ExecutionRequest:
    workspace_id: str
    instructions: str
    repo_map: str = ""
    prompt: str = ""
    llm_request: str = ""
    actions: list[EditAction] = field(default_factory=list)


@dataclass(slots=True)
class ValidationResult:
    valid: bool
    issues: list[Any] = field(default_factory=list)
    actions: list[EditAction] = field(default_factory=list)


@dataclass(slots=True)
class PatchResult:
    success: bool
    applied: list[EditAction] = field(default_factory=list)
    issues: list[Any] = field(default_factory=list)
    message: str = ""


@dataclass(slots=True)
class ExecutionSummary:
    workspace_id: str
    success: bool
    stages: list[tuple[str, float]] = field(default_factory=list)
    applied_actions: int = 0
    validation_issues: int = 0
    message: str = ""


@dataclass(slots=True)
class ExecutionResult:
    workspace_id: str
    success: bool
    actions: list[EditAction] = field(default_factory=list)
    issues: list[Any] = field(default_factory=list)
    summary: ExecutionSummary | None = None
    message: str = ""
    repo_map: str = ""
    prompt: str = ""
    diff_text: str = ""
    validation_report: str = ""
    preview_text: str = ""
    affected_files: list[str] = field(default_factory=list)
