"""Plan builder assembles analysis into actionable implementation plans."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .analyzer import RequestAnalyzer
from .dependency import DependencyAnalyzer
from .impact import ImpactAnalyzer
from .models import DependencyInfo, ImpactAnalysis, PlanningPlan, RequestAnalysis


class PlanBuilder:
    """Compose analysis, dependencies, and impact into a structured plan."""

    def __init__(self, analyzer: RequestAnalyzer, dependency_analyzer: DependencyAnalyzer, impact_analyzer: ImpactAnalyzer) -> None:
        self.analyzer = analyzer
        self.dependency_analyzer = dependency_analyzer
        self.impact_analyzer = impact_analyzer

    def build(self, request: str, repository_path: Optional[Path | str] = None) -> PlanningPlan:
        analysis = self.analyzer.analyze(request, repository_path=repository_path)
        dependencies = self.dependency_analyzer.analyze(analysis, repository_path=repository_path)
        impact = self.impact_analyzer.analyze(analysis, repository_path=repository_path)

        implementation_steps = self._generate_steps(analysis, impact, dependencies)
        risks = self._identify_risks(analysis, impact)
        proposed_changes = self._enumerate_changes(analysis, impact)
        suggested_tests = impact.testing_impact or ["Add comprehensive test coverage for changes"]

        return PlanningPlan(
            goal=analysis.goal,
            summary=analysis.summary,
            repository=analysis.repository,
            workspace=analysis.workspace,
            relevant_files=analysis.relevant_files,
            relevant_classes=analysis.relevant_classes,
            relevant_functions=analysis.relevant_functions,
            dependencies=dependencies,
            risks=risks,
            proposed_changes=proposed_changes,
            suggested_tests=suggested_tests,
            estimated_complexity=analysis.complexity_hint,
            implementation_steps=implementation_steps,
            referenced_classes=analysis.relevant_classes,
        )

    @staticmethod
    def _generate_steps(analysis: RequestAnalysis, impact: ImpactAnalysis, dependencies: list[DependencyInfo]) -> list[str]:
        steps: list[str] = []

        if analysis.relevant_files:
            steps.append(f"Review affected files: {', '.join(analysis.relevant_files[:3])}")

        if analysis.relevant_classes:
            steps.append(f"Update classes: {', '.join(analysis.relevant_classes[:3])}")

        if analysis.relevant_functions:
            steps.append(f"Modify functions: {', '.join(analysis.relevant_functions[:3])}")

        if impact.database_changes:
            steps.append("Plan database schema migrations if required")

        if impact.api_changes:
            steps.append("Review and document API contract changes")

        if impact.frontend_changes:
            steps.append("Coordinate frontend updates with backend changes")

        steps.append("Run full test suite to verify changes")
        steps.append("Document changes in CHANGELOG")

        return steps

    @staticmethod
    def _identify_risks(analysis: RequestAnalysis, impact: ImpactAnalysis) -> list[str]:
        risks: list[str] = []

        if len(analysis.relevant_files) > 5:
            risks.append("High number of affected files increases testing complexity")

        if len(analysis.relevant_classes) > 3:
            risks.append("Multiple class modifications may introduce coupling issues")

        if impact.breaking_changes:
            risks.append(f"Breaking changes detected: {', '.join(impact.breaking_changes)}")

        if impact.database_changes:
            risks.append("Database schema changes require migration strategy")

        if not analysis.relevant_files:
            risks.append("Unable to identify specific affected files - request may be too vague")

        # Always include a base risk assessment
        if not risks:
            risks.append("Verify backward compatibility with existing integrations")

        return risks

    @staticmethod
    def _enumerate_changes(analysis: RequestAnalysis, impact: ImpactAnalysis) -> list[str]:
        changes: list[str] = []

        changes.extend([f"File: {f}" for f in analysis.relevant_files[:5]])
        changes.extend([f"Class: {c}" for c in analysis.relevant_classes[:3]])
        changes.extend([f"Function: {f}" for f in analysis.relevant_functions[:3]])

        if impact.configuration_changes:
            changes.extend([f"Config: {c}" for c in impact.configuration_changes])

        if impact.database_changes:
            changes.extend([f"Database: {d}" for d in impact.database_changes])

        if impact.api_changes:
            changes.extend([f"API: {a}" for a in impact.api_changes])

        return changes
