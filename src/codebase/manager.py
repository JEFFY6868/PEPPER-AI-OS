"""Public manager API for repository understanding and code navigation."""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Optional

from src.workspace import WorkspaceManager
from src.workspace.exceptions import WorkspaceNotOpenError

from .exceptions import RepositoryNotFoundError, WorkspaceRequiredError
from .indexer import RepositoryIndexer
from .models import FileReadResult, ProjectSummary, RepositoryIndex, SearchResult, SymbolInfo
from .parser import PythonSymbolParser
from .reader import FileReader
from .search import RepositorySearcher
from .symbols import SymbolIndex


class CodebaseManager:
    """Backend-facing repository understanding subsystem for Pepper AI OS."""

    def __init__(
        self,
        workspace_manager: WorkspaceManager,
        indexer: Optional[RepositoryIndexer] = None,
        reader: Optional[FileReader] = None,
        searcher: Optional[RepositorySearcher] = None,
        parser: Optional[PythonSymbolParser] = None,
    ) -> None:
        self.workspace_manager = workspace_manager
        self.indexer = indexer or RepositoryIndexer()
        self.reader = reader or FileReader()
        self.searcher = searcher or RepositorySearcher(self.reader)
        self.parser = parser or PythonSymbolParser()
        self._repository_index: Optional[RepositoryIndex] = None
        self._symbol_index: Optional[SymbolIndex] = None
        self._repository_path: Optional[Path] = None
        self._project_summary_cache: dict[Path, ProjectSummary] = {}
        self.last_index_cache_hit: bool = False
        self.last_symbol_index_cache_hit: bool = False
        self.last_project_summary_cache_hit: bool = False

    def index_repository(self, path: Optional[Path | str] = None, force: bool = False) -> RepositoryIndex:
        repository_path = self._resolve_repository_path(path)
        logger = logging.getLogger(__name__)
        logger.info("START index_repository repository=%s force=%s", repository_path, force)
        if self._repository_index is not None and self._repository_path == repository_path and not force:
            self.last_index_cache_hit = True
            logger.info("Repository index cached repository=%s", repository_path)
            logger.info("END index_repository repository=%s cached=True", repository_path)
            return self._repository_index

        self.last_index_cache_hit = False
        start = time.perf_counter()
        self._repository_path = repository_path
        self._repository_index = self.indexer.build_index(repository_path, force=force)
        logger.info("Repository scan complete repository=%s total_files_scanned=%s", repository_path, len(self._repository_index.files))
        self._symbol_index = self._build_symbol_index(repository_path)
        if force:
            self._project_summary_cache.pop(repository_path, None)

        elapsed_ms = (time.perf_counter() - start) * 1000
        all_symbols = self._symbol_index.all()
        python_files_parsed = getattr(self.parser, "last_parsed_python_files", 0)
        class_count = sum(1 for symbol in all_symbols if symbol.kind == "class")
        function_count = sum(1 for symbol in all_symbols if symbol.kind == "function")
        logger.info(
            "END index_repository total_files_scanned=%s python_files_parsed=%s classes=%s functions=%s elapsed_ms=%.3f",
            len(self._repository_index.files),
            python_files_parsed,
            class_count,
            function_count,
            elapsed_ms,
        )
        logger.info(
            "CODEBASE_TIMING index_repository=%.3fms repository=%s cached=%s",
            elapsed_ms,
            repository_path,
            str(not force),
        )
        return self._repository_index

    def read_file(self, path: Path | str, repository_path: Optional[Path | str] = None) -> FileReadResult:
        resolved_repository = self._resolve_repository_path(repository_path)
        return self.reader.read(path, resolved_repository)

    def search(self, query: str, kind: str = "text", repository_path: Optional[Path | str] = None) -> SearchResult:
        resolved_repository = self._resolve_repository_path(repository_path)
        logger = logging.getLogger(__name__)
        start = time.perf_counter()
        result = self.searcher.search(query, resolved_repository, kind=kind)
        logger.info(
            "CODEBASE_TIMING codebase_search=%.3fms query=%s kind=%s repository=%s results=%s",
            (time.perf_counter() - start) * 1000,
            query,
            kind,
            resolved_repository,
            getattr(result, "total", None),
        )
        return result

    def find_class(self, name: str, repository_path: Optional[Path | str] = None) -> Optional[SymbolInfo]:
        return self._symbol_index_for(repository_path).find(name, kind="class")

    def find_function(self, name: str, repository_path: Optional[Path | str] = None) -> Optional[SymbolInfo]:
        return self._symbol_index_for(repository_path).find(name, kind="function")

    def find_method(self, name: str, repository_path: Optional[Path | str] = None) -> Optional[SymbolInfo]:
        return self._symbol_index_for(repository_path).find(name, kind="method")

    def find_import(self, name: str, repository_path: Optional[Path | str] = None) -> Optional[SymbolInfo]:
        return self._symbol_index_for(repository_path).find(name, kind="import")

    def find_reference(self, name: str, repository_path: Optional[Path | str] = None) -> SearchResult:
        return self.search(name, kind="text", repository_path=repository_path)

    def find_file(self, name: str, repository_path: Optional[Path | str] = None) -> SearchResult:
        return self.search(name, kind="filename", repository_path=repository_path)

    def find_directory(self, name: str, repository_path: Optional[Path | str] = None) -> SearchResult:
        return self.search(name, kind="directory", repository_path=repository_path)

    def find_route(self, name: str, repository_path: Optional[Path | str] = None) -> Optional[SymbolInfo]:
        return self._symbol_index_for(repository_path).find(name, kind="route")

    def project_summary(self, repository_path: Optional[Path | str] = None) -> ProjectSummary:
        resolved_repository = self._resolve_repository_path(repository_path)
        if resolved_repository in self._project_summary_cache:
            self.last_project_summary_cache_hit = True
            return self._project_summary_cache[resolved_repository]

        self.last_project_summary_cache_hit = False
        logger = logging.getLogger(__name__)
        start = time.perf_counter()
        index = self.index_repository(resolved_repository)
        symbols = self._symbol_index_for(resolved_repository).all()

        active_workspace = self.workspace_manager.get_active_workspace()
        workspace_path = Path(active_workspace.path).resolve() if active_workspace is not None else resolved_repository

        frameworks = self._detect_frameworks(resolved_repository)
        package_managers = self._detect_package_managers(resolved_repository)
        git_branch = None
        if active_workspace is not None and getattr(active_workspace, "inspection", None) is not None:
            git_branch = None
        try:
            git_branch = self.workspace_manager.inspector.git_client.get_current_branch(resolved_repository)
        except Exception:
            git_branch = None

        summary = ProjectSummary(
            repository=resolved_repository,
            workspace_path=workspace_path,
            languages=index.languages,
            directories=index.directories,
            files=len(index.files),
            classes=sum(1 for symbol in symbols if symbol.kind == "class"),
            functions=sum(1 for symbol in symbols if symbol.kind == "function"),
            routes=sum(1 for symbol in symbols if symbol.kind == "route"),
            entry_points=self._detect_entry_points(resolved_repository),
            imports=sum(1 for symbol in symbols if symbol.kind == "import"),
            frameworks=frameworks,
            package_managers=package_managers,
            git_branch=git_branch,
        )
        self._project_summary_cache[resolved_repository] = summary
        logger.info(
            "CODEBASE_TIMING project_summary=%.3fms repository=%s",
            (time.perf_counter() - start) * 1000,
            resolved_repository,
        )
        return summary

    def list_source_files(self, repository_path: Optional[Path | str] = None) -> list[str]:
        index = self.index_repository(repository_path)
        return [str(entry.path.relative_to(index.repository_path)) for entry in index.files]

    def list_python_modules(self, repository_path: Optional[Path | str] = None) -> list[str]:
        resolved_repository = self._resolve_repository_path(repository_path)
        modules: list[str] = []
        for path in sorted(resolved_repository.rglob("*.py")):
            if not path.is_file():
                continue
            relative = path.relative_to(resolved_repository)
            module = ".".join(relative.with_suffix("").parts)
            if module.endswith(".__init__"):
                module = module[:-9]
            modules.append(module)
        return sorted(modules)

    def _resolve_repository_path(self, path: Optional[Path | str]) -> Path:
        if path is not None:
            resolved = Path(path).expanduser().resolve()
            if not resolved.exists():
                raise RepositoryNotFoundError(f"Repository path does not exist: {resolved}")
            return resolved

        active_workspace = self.workspace_manager.get_active_workspace()
        if active_workspace is None:
            raise WorkspaceRequiredError("No active workspace available")

        repository_root = active_workspace.repository_root or active_workspace.path
        resolved = Path(repository_root).expanduser().resolve()
        if not resolved.exists():
            raise RepositoryNotFoundError(f"Active workspace path does not exist: {resolved}")
        return resolved

    def _build_symbol_index(self, repository_path: Path) -> SymbolIndex:
        logger = logging.getLogger(__name__)
        logger.info("AST parsing start repository=%s", repository_path)
        parsed = self.parser.parse_repository(repository_path)
        logger.info("AST parsing complete repository=%s python_files=%s files_with_symbols=%s", repository_path, getattr(self.parser, "last_parsed_python_files", 0), len(parsed))
        symbols: list[SymbolInfo] = []
        for file_path, parsed_symbols in parsed.items():
            symbols.extend(parsed_symbols)
        logger.info("Symbol extraction complete repository=%s symbols=%s", repository_path, len(symbols))
        symbol_index = SymbolIndex(symbols)
        logger.info("Symbol index built repository=%s symbols=%s", repository_path, len(symbol_index.all()))
        return symbol_index

    def _symbol_index_for(self, repository_path: Optional[Path | str] = None) -> SymbolIndex:
        if repository_path is None:
            repository_path = self._repository_path
        if repository_path is None:
            repository_path = self._resolve_repository_path(None)
        resolved_repository = Path(repository_path).resolve()
        if self._symbol_index is None or self._repository_path != resolved_repository:
            self.last_symbol_index_cache_hit = False
            self._repository_path = resolved_repository
            self._symbol_index = self._build_symbol_index(self._repository_path)
        else:
            self.last_symbol_index_cache_hit = True
        return self._symbol_index

    def _detect_frameworks(self, repository_path: Path) -> tuple[str, ...]:
        frameworks: set[str] = set()
        for path in [repository_path / "requirements.txt", repository_path / "pyproject.toml", repository_path / "package.json"]:
            if path.exists():
                content = path.read_text(encoding="utf-8", errors="replace").lower()
                if "fastapi" in content:
                    frameworks.add("fastapi")
                if "flask" in content:
                    frameworks.add("flask")
                if "django" in content:
                    frameworks.add("django")
                if "react" in content or "next" in content:
                    frameworks.add("react")
        return tuple(sorted(frameworks))

    def _detect_package_managers(self, repository_path: Path) -> tuple[str, ...]:
        managers: set[str] = set()
        if (repository_path / "package.json").exists():
            managers.add("npm")
        if (repository_path / "pyproject.toml").exists():
            managers.add("poetry")
        if (repository_path / "requirements.txt").exists() or (repository_path / "Pipfile").exists():
            managers.add("pip")
        if (repository_path / "pnpm-lock.yaml").exists():
            managers.add("pnpm")
        return tuple(sorted(managers))

    def _detect_entry_points(self, repository_path: Path) -> tuple[str, ...]:
        names = {"app.py", "main.py", "server.py", "index.js", "main.ts", "cli.py"}
        matches = [path.name for path in repository_path.iterdir() if path.is_file() and path.name in names]
        return tuple(sorted(matches))

