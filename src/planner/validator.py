"""Plan validation to prevent execution of invalid plans."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .exceptions import PlanningValidationError
from .models import PlanningPlan, RequestAnalysis


class PlanValidator:
    """Verify that a plan is executable and internally consistent."""

    def __init__(self, codebase_manager) -> None:
        self.codebase_manager = codebase_manager

    def validate(self, plan: PlanningPlan, repository_path: Optional[Path | str] = None) -> list[str]:
        issues: list[str] = []

        if not plan.repository or not plan.repository.exists():
            issues.append(f"Repository path does not exist: {plan.repository}")

        if not plan.workspace or not plan.workspace.exists():
            issues.append(f"Workspace path does not exist: {plan.workspace}")

        for class_name in plan.referenced_classes:
            symbol = self.codebase_manager.find_class(class_name, repository_path=plan.repository)
            if symbol is None:
                issues.append(f"Referenced class '{class_name}' not found in repository")

        for file_path in plan.relevant_files:
            resolved = (plan.repository / file_path) if not Path(file_path).is_absolute() else Path(file_path)
            if not resolved.exists():
                issues.append(f"Referenced file '{file_path}' does not exist")

        if not plan.goal or not plan.goal.strip():
            issues.append("Plan goal cannot be empty")

        if not plan.implementation_steps:
            issues.append("Plan must include at least one implementation step")

        return issues
