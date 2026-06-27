"""Exceptions raised by the planning engine."""

from __future__ import annotations


class PlanningError(Exception):
    """Base exception for planner failures."""


class WorkspaceContextError(PlanningError):
    """Raised when no workspace context is available."""


class RepositoryContextError(PlanningError):
    """Raised when no repository context is available."""


class PlanningValidationError(PlanningError):
    """Raised when a generated plan fails validation."""
