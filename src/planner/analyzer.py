"""Request analysis for the planning engine."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from src.codebase.models import SymbolInfo

from .exceptions import RepositoryContextError, WorkspaceContextError
from .models import RequestAnalysis


class RequestAnalyzer:
    """Turn a user request into a repository-aware analysis object."""

    def __init__(self, workspace_manager, codebase_manager) -> None:
        self.workspace_manager = workspace_manager
        self.codebase_manager = codebase_manager

    def analyze(self, request: str, repository_path: Optional[Path | str] = None) -> RequestAnalysis:
        if not request or not request.strip():
            raise ValueError("Request cannot be empty")

        workspace = self._resolve_workspace()
        repository = self._resolve_repository(repository_path)
        self.codebase_manager.index_repository(repository, force=False)

        # Use entity extraction instead of token-based search (Phase 5 optimization)
        relevant_files = self._collect_relevant_files_via_entity_extraction(request, repository)
        relevant_classes = self._collect_relevant_classes()
        relevant_functions = self._collect_relevant_functions()

        summary = (
            f"Request '{request}' should be planned against the active repository context "
            f"using codebase-aware lookup instead of direct repository inspection."
        )
        complexity_hint = self._estimate_complexity(relevant_files, relevant_classes, relevant_functions)
        return RequestAnalysis(
            request=request.strip(),
            goal=request.strip(),
            summary=summary,
            repository=repository,
            workspace=workspace,
            relevant_files=relevant_files,
            relevant_classes=relevant_classes,
            relevant_functions=relevant_functions,
            complexity_hint=complexity_hint,
        )

    def _resolve_workspace(self) -> Path:
        active_workspace = self.workspace_manager.get_active_workspace()
        if active_workspace is None:
            raise WorkspaceContextError("No active workspace is available for planning")
        workspace_path = Path(getattr(active_workspace, "path", "")).expanduser().resolve()
        if not workspace_path.exists():
            raise WorkspaceContextError(f"Workspace path does not exist: {workspace_path}")
        return workspace_path

    def _resolve_repository(self, repository_path: Optional[Path | str]) -> Path:
        if repository_path is not None:
            resolved = Path(repository_path).expanduser().resolve()
            if not resolved.exists():
                raise RepositoryContextError(f"Repository path does not exist: {resolved}")
            return resolved

        active_workspace = self.workspace_manager.get_active_workspace()
        if active_workspace is None:
            raise WorkspaceContextError("No active workspace is available for planning")
        repository_root = getattr(active_workspace, "repository_root", None) or getattr(active_workspace, "path", None)
        if repository_root is None:
            raise RepositoryContextError("Repository root is not available")
        resolved = Path(repository_root).expanduser().resolve()
        if not resolved.exists():
            raise RepositoryContextError(f"Repository path does not exist: {resolved}")
        return resolved

    def _collect_relevant_files_via_entity_extraction(self, request: str, repository: Path) -> list[str]:
        """Extract engineering entities from request and map to relevant files (Phase 5 replacement)."""
        try:
            from src.engineering.entity_extraction import EntityExtractor
        except ImportError:
            # Fallback to empty list if entity extraction not available
            return []

        extractor = EntityExtractor()
        entities = extractor.extract_entities(request, max_entities=10)
        relevant_files: list[str] = []

        for entity in entities:
            # For each extracted entity, search using appropriate strategy
            search_strategy = entity.search_strategy if hasattr(entity, 'search_strategy') else 'literal_search'
            
            try:
                if search_strategy == 'find_class':
                    result = self.codebase_manager.find_class(entity.value, repository_path=repository)
                    if result and hasattr(result, 'file_path'):
                        relevant_files.append(self._normalize_path(result.file_path, repository))
                elif search_strategy == 'find_function':
                    result = self.codebase_manager.find_function(entity.value, repository_path=repository)
                    if result and hasattr(result, 'file_path'):
                        relevant_files.append(self._normalize_path(result.file_path, repository))
                elif search_strategy == 'find_file':
                    result = self.codebase_manager.find_file(entity.value, repository_path=repository)
                    for item in result.results:
                        relevant_files.append(self._normalize_path(item.path, repository))
                elif search_strategy == 'find_directory':
                    result = self.codebase_manager.find_directory(entity.value, repository_path=repository)
                    for item in result.results:
                        relevant_files.append(self._normalize_path(item.path, repository))
                else:  # literal_search or repo_summary
                    result = self.codebase_manager.search(entity.value, kind="text", repository_path=repository)
                    for item in result.results:
                        relevant_files.append(self._normalize_path(item.path, repository))
            except Exception as e:
                # Skip entities that cannot be found
                import logging
                logging.getLogger(__name__).debug("Entity lookup failed for %s: %s", entity.value, e)

        if not relevant_files:
            for module in self.codebase_manager.list_source_files(repository_path=repository)[:5]:
                relevant_files.append(module)
        return sorted(set(relevant_files))


    def _collect_relevant_classes(self) -> list[str]:
        relevant_classes: list[str] = []
        for name in ("WorkspaceManager", "CodebaseManager"):
            symbol = self.codebase_manager.find_class(name)
            if isinstance(symbol, SymbolInfo):
                relevant_classes.append(name)
        return relevant_classes

    def _collect_relevant_functions(self) -> list[str]:
        relevant_functions: list[str] = []
        for name in ("index_repository", "project_summary", "read_file"):
            symbol = self.codebase_manager.find_function(name)
            if isinstance(symbol, SymbolInfo):
                relevant_functions.append(name)
        return relevant_functions

    def _estimate_complexity(self, relevant_files: list[str], relevant_classes: list[str], relevant_functions: list[str]) -> str:
        score = len(relevant_files) + len(relevant_classes) + len(relevant_functions)
        if score >= 8:
            return "high"
        if score >= 4:
            return "medium"
        return "low"

    @staticmethod
    def _normalize_path(path: Path | str, repository: Path) -> str:
        candidate = Path(path).expanduser().resolve()
        try:
            return str(candidate.relative_to(repository))
        except ValueError:
            return str(candidate)
