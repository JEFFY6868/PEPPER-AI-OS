"""Data models for the planning engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(slots=True)
class RequestAnalysis:
    """Structured view of a user request."""

    request: str
    goal: str
    summary: str
    repository: Optional[Path] = None
    workspace: Optional[Path] = None
    relevant_files: list[str] = field(default_factory=list)
    relevant_classes: list[str] = field(default_factory=list)
    relevant_functions: list[str] = field(default_factory=list)
    complexity_hint: str = "medium"


@dataclass(slots=True)
class DependencyInfo:
    """A dependency discovered for the requested change."""

    kind: str
    name: str
    target: str
    details: str = ""


@dataclass(slots=True)
class ImpactAnalysis:
    """Estimated impact for a requested change."""

    files_affected: list[str] = field(default_factory=list)
    classes_affected: list[str] = field(default_factory=list)
    functions_affected: list[str] = field(default_factory=list)
    configuration_changes: list[str] = field(default_factory=list)
    database_changes: list[str] = field(default_factory=list)
    api_changes: list[str] = field(default_factory=list)
    frontend_changes: list[str] = field(default_factory=list)
    testing_impact: list[str] = field(default_factory=list)
    breaking_changes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class PlanningPlan:
    """Structured implementation plan returned to future subsystems."""

    goal: str
    summary: str
    repository: Optional[Path]
    workspace: Optional[Path]
    relevant_files: list[str] = field(default_factory=list)
    relevant_classes: list[str] = field(default_factory=list)
    relevant_functions: list[str] = field(default_factory=list)
    dependencies: list[DependencyInfo] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    proposed_changes: list[str] = field(default_factory=list)
    suggested_tests: list[str] = field(default_factory=list)
    estimated_complexity: str = "medium"
    implementation_steps: list[str] = field(default_factory=list)
    referenced_classes: list[str] = field(default_factory=list)
