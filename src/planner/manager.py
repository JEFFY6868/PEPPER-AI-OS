"""Central Planning Engine orchestrator and public API."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from .analyzer import RequestAnalyzer
from .dependency import DependencyAnalyzer
from .exceptions import PlanningError, PlanningValidationError
from .impact import ImpactAnalyzer
from .models import DependencyInfo, PlanningPlan, RequestAnalysis
from .planner import PlanBuilder
from .validator import PlanValidator


class PlanningEngine:
    """Central subsystem for converting engineering requests into structured implementation plans."""

    def __init__(self, workspace_manager, codebase_manager) -> None:
        self.workspace_manager = workspace_manager
        self.codebase_manager = codebase_manager

        self.request_analyzer = RequestAnalyzer(workspace_manager, codebase_manager)
        self.dependency_analyzer = DependencyAnalyzer(codebase_manager)
        self.impact_analyzer = ImpactAnalyzer(codebase_manager)
        self.plan_builder = PlanBuilder(self.request_analyzer, self.dependency_analyzer, self.impact_analyzer)
        self.plan_validator = PlanValidator(codebase_manager)
        self._plan_cache: dict[tuple[str, str], PlanningPlan] = {}
        self.last_plan_cache_hit: bool = False

    def analyze_request(self, request: str, repository_path: Optional[Path | str] = None) -> RequestAnalysis:
        """Understand and contextualize a software engineering request."""
        return self.request_analyzer.analyze(request, repository_path=repository_path)

    def find_dependencies(self, request: str, repository_path: Optional[Path | str] = None) -> list[DependencyInfo]:
        """Identify dependencies for a requested change."""
        analysis = self.analyze_request(request, repository_path=repository_path)
        return self.dependency_analyzer.analyze(analysis, repository_path=repository_path)

    def find_affected_files(self, request: str, repository_path: Optional[Path | str] = None) -> list[str]:
        """List files that would be affected by the requested change."""
        analysis = self.analyze_request(request, repository_path=repository_path)
        return analysis.relevant_files

    def estimate_complexity(self, request: str, repository_path: Optional[Path | str] = None) -> str:
        """Estimate implementation complexity for a request."""
        analysis = self.analyze_request(request, repository_path=repository_path)
        return analysis.complexity_hint

    def create_plan(self, request: str, repository_path: Optional[Path | str] = None) -> PlanningPlan:
        """Generate a complete implementation plan for a request."""
        repository_key = repository_path
        if repository_key is None:
            active_workspace = self.workspace_manager.get_active_workspace()
            repository_key = getattr(active_workspace, "repository_root", None) or getattr(active_workspace, "path", None) if active_workspace else None
        repository_key = str(Path(repository_key).resolve()) if repository_key is not None else ""
        cache_key = (request.strip(), repository_key)
        if cache_key in self._plan_cache:
            self.last_plan_cache_hit = True
            return self._plan_cache[cache_key]

        self.last_plan_cache_hit = False
        plan = self.plan_builder.build(request, repository_path=repository_path)
        self._plan_cache[cache_key] = plan
        return plan

    def validate_plan(self, plan: PlanningPlan, repository_path: Optional[Path | str] = None) -> list[str]:
        """Check plan validity before execution."""
        return self.plan_validator.validate(plan, repository_path=repository_path)

    def export_plan(self, plan: PlanningPlan, format: str = "json") -> str:
        """Export a plan in a specified format."""
        if format == "json":
            return self._export_json(plan)
        if format == "text":
            return self._export_text(plan)
        raise ValueError(f"Unsupported export format: {format}")

    @staticmethod
    def _export_json(plan: PlanningPlan) -> str:
        """Export plan as JSON."""
        payload = {
            "goal": plan.goal,
            "summary": plan.summary,
            "repository": str(plan.repository) if plan.repository else None,
            "workspace": str(plan.workspace) if plan.workspace else None,
            "relevant_files": plan.relevant_files,
            "relevant_classes": plan.relevant_classes,
            "relevant_functions": plan.relevant_functions,
            "dependencies": [
                {
                    "kind": d.kind,
                    "name": d.name,
                    "target": d.target,
                    "details": d.details,
                }
                for d in plan.dependencies
            ],
            "risks": plan.risks,
            "proposed_changes": plan.proposed_changes,
            "suggested_tests": plan.suggested_tests,
            "estimated_complexity": plan.estimated_complexity,
            "implementation_steps": plan.implementation_steps,
        }
        return json.dumps(payload, indent=2)

    @staticmethod
    def _export_text(plan: PlanningPlan) -> str:
        """Export plan as human-readable text."""
        lines: list[str] = []

        lines.append(f"Goal: {plan.goal}")
        lines.append(f"Summary: {plan.summary}")
        lines.append("")

        if plan.repository:
            lines.append(f"Repository: {plan.repository}")
        if plan.workspace:
            lines.append(f"Workspace: {plan.workspace}")
        lines.append("")

        if plan.relevant_files:
            lines.append("Relevant Files:")
            for f in plan.relevant_files:
                lines.append(f"  - {f}")
            lines.append("")

        if plan.relevant_classes:
            lines.append("Relevant Classes:")
            for c in plan.relevant_classes:
                lines.append(f"  - {c}")
            lines.append("")

        if plan.relevant_functions:
            lines.append("Relevant Functions:")
            for func in plan.relevant_functions:
                lines.append(f"  - {func}")
            lines.append("")

        if plan.dependencies:
            lines.append("Dependencies:")
            for dep in plan.dependencies:
                lines.append(f"  - [{dep.kind}] {dep.name}: {dep.target}")
                if dep.details:
                    lines.append(f"    Details: {dep.details}")
            lines.append("")

        if plan.risks:
            lines.append("Risks:")
            for risk in plan.risks:
                lines.append(f"  - {risk}")
            lines.append("")

        if plan.proposed_changes:
            lines.append("Proposed Changes:")
            for change in plan.proposed_changes:
                lines.append(f"  - {change}")
            lines.append("")

        if plan.suggested_tests:
            lines.append("Suggested Tests:")
            for test in plan.suggested_tests:
                lines.append(f"  - {test}")
            lines.append("")

        lines.append(f"Estimated Complexity: {plan.estimated_complexity}")
        lines.append("")

        if plan.implementation_steps:
            lines.append("Implementation Steps:")
            for i, step in enumerate(plan.implementation_steps, 1):
                lines.append(f"  {i}. {step}")

        return "\n".join(lines)
