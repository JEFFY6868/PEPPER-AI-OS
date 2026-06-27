"""Dependency analysis for planning requests."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

from .models import DependencyInfo, RequestAnalysis


class DependencyAnalyzer:
    """Infer dependencies from repository-aware context."""

    def __init__(self, codebase_manager) -> None:
        self.codebase_manager = codebase_manager

    def analyze(self, analysis: RequestAnalysis, repository_path: Optional[Path | str] = None) -> list[DependencyInfo]:
        repository = analysis.repository or Path(repository_path or ".").expanduser().resolve()
        dependencies: list[DependencyInfo] = []
        for relative_path in analysis.relevant_files[:10]:
            preferred_path = repository / relative_path if not Path(relative_path).is_absolute() else Path(relative_path)
            try:
                result = self.codebase_manager.read_file(preferred_path, repository_path=repository)
            except Exception:
                continue
            for import_name in self._extract_imports(result.contents):
                dependencies.append(
                    DependencyInfo(
                        kind="import",
                        name=import_name,
                        target=import_name,
                        details=f"Imported while evaluating {relative_path}",
                    )
                )

        if not dependencies:
            dependencies.extend(
                [
                    DependencyInfo(kind="internal", name="workspace", target="src.workspace.manager", details="Workspace integration is relevant"),
                    DependencyInfo(kind="internal", name="codebase", target="src.codebase.manager", details="Codebase integration is relevant"),
                ]
            )
        return dependencies

    @staticmethod
    def _extract_imports(contents: str) -> list[str]:
        imports: list[str] = []
        pattern = re.compile(r"^(?:from\s+([\w\.]+)\s+import|import\s+([\w\.]+))")
        for line in contents.splitlines():
            match = pattern.match(line.strip())
            if match:
                imports.append(match.group(1) or match.group(2))
        return sorted(set(imports))
