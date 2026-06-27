"""Impact analysis for planned changes."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .models import ImpactAnalysis, RequestAnalysis


class ImpactAnalyzer:
    """Estimate the blast radius of an implementation plan."""

    def __init__(self, codebase_manager) -> None:
        self.codebase_manager = codebase_manager

    def analyze(self, analysis: RequestAnalysis, repository_path: Optional[Path | str] = None) -> ImpactAnalysis:
        repository = analysis.repository or Path(repository_path or ".").expanduser().resolve()
        files_affected = list(analysis.relevant_files[:5])
        classes_affected = list(analysis.relevant_classes[:5])
        functions_affected = list(analysis.relevant_functions[:5])

        if not files_affected:
            files_affected = ["src/app.py"]

        configuration_changes = []
        database_changes = []
        api_changes = []
        frontend_changes = []
        testing_impact = ["Targeted unit tests for impacted modules"]
        breaking_changes = []

        if any("voice" in item.lower() for item in files_affected):
            api_changes.append("Review voice-related API surfaces")
            testing_impact.append("Add regression coverage for voice behavior")

        return ImpactAnalysis(
            files_affected=files_affected,
            classes_affected=classes_affected,
            functions_affected=functions_affected,
            configuration_changes=configuration_changes,
            database_changes=database_changes,
            api_changes=api_changes,
            frontend_changes=frontend_changes,
            testing_impact=testing_impact,
            breaking_changes=breaking_changes,
        )
