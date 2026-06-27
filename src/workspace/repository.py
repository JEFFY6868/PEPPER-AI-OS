"""High-level repository inspection orchestration."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from .git import GitClient
from .models import RepositoryInspection, WorkspaceSummary
from .scanner import WorkspaceScanner


class RepositoryInspector:
    """Combines scanning and git inspection into a single workspace summary."""

    def __init__(self, scanner: Optional[WorkspaceScanner] = None, git_client: Optional[GitClient] = None) -> None:
        self.scanner = scanner or WorkspaceScanner()
        self.git_client = git_client or GitClient()

    def inspect(self, path: Path | str) -> RepositoryInspection:
        resolved = Path(path).resolve()
        if not resolved.exists():
            raise FileNotFoundError(resolved)
        inspection = self.scanner.scan_repository(resolved)
        if self.git_client.is_available():
            try:
                inspection.root = self.git_client.get_repository_root(resolved)
                inspection.is_git_repository = inspection.root is not None
            except Exception:
                inspection.root = None
                inspection.is_git_repository = False
        return inspection

    def build_workspace_summary(self, path: Path | str) -> WorkspaceSummary:
        inspection = self.inspect(path)
        resolved = inspection.path.resolve()
        repository_root = inspection.root or resolved
        repository_name = repository_root.name if repository_root else resolved.name
        package_manager = inspection.package_managers[0] if inspection.package_managers else None
        git_status = self.git_client.get_status(repository_root) if inspection.is_git_repository else None
        current_branch = self.git_client.get_current_branch(repository_root) if inspection.is_git_repository else None
        project_structure_items = list(inspection.source_directories)
        if (resolved / "tests").exists() and "tests" not in project_structure_items:
            project_structure_items.append("tests")
        project_structure = tuple(sorted(project_structure_items))
        readiness_state = self._derive_readiness_state(inspection)
        return WorkspaceSummary(
            workspace_path=resolved,
            repository_name=repository_name,
            languages=inspection.languages,
            frameworks=inspection.frameworks,
            package_manager=package_manager,
            git_status=git_status,
            current_branch=current_branch,
            project_structure=project_structure,
            readiness_state=readiness_state,
        )

    def _derive_readiness_state(self, inspection: RepositoryInspection) -> str:
        if inspection.languages or inspection.package_managers or inspection.build_systems:
            if inspection.readme_files and inspection.is_git_repository:
                return "ready"
            return "partial"
        return "empty"
