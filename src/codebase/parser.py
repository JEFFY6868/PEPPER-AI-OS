"""Python AST parsing helpers for the codebase manager."""

from __future__ import annotations

import ast
import logging
import os
import time
from pathlib import Path
from typing import Optional

from .models import SymbolInfo


class PythonSymbolParser:
    """Extract Python symbols from repository files using the AST."""

    def parse_file(self, path: Path | str) -> list[SymbolInfo]:
        resolved = Path(path).expanduser().resolve()
        if not resolved.exists() or not resolved.is_file():
            return []
        if resolved.suffix != ".py":
            return []

        logger = logging.getLogger(__name__)
        try:
            tree = ast.parse(resolved.read_text(encoding="utf-8", errors="replace"), filename=str(resolved))
        except SyntaxError as exc:
            logger.warning("Syntax error parsing Python file %s: %s", resolved, exc)
            return []
        except Exception:
            logger.exception("Failed to parse Python file %s", resolved)
            return []

        symbols: list[SymbolInfo] = []
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                symbols.append(self._build_symbol(node, resolved, "class"))
                for child in node.body:
                    if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        symbols.append(self._build_symbol(child, resolved, "method", parent=node.name))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append(self._build_symbol(node, resolved, "function"))
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    symbols.append(self._build_import_symbol(alias.name, resolved, node.lineno))
            elif isinstance(node, ast.ImportFrom):
                module_name = node.module or ""
                for alias in node.names:
                    import_name = alias.name if alias.name != "*" else f"{module_name}.*"
                    symbols.append(self._build_import_symbol(import_name, resolved, node.lineno, module_name=module_name))
        return symbols

    def parse_repository(self, repository_path: Path | str) -> dict[Path, list[SymbolInfo]]:
        resolved = Path(repository_path).expanduser().resolve()
        parsed: dict[Path, list[SymbolInfo]] = {}
        logger = logging.getLogger(__name__)
        ignored_dirs = {".git", ".venv", "venv", "node_modules", "__pycache__", "pycache", ".pytest_cache", "dist", "build"}
        self.last_parsed_python_files = 0
        for root, dirs, files in os.walk(resolved):
            dirs[:] = [name for name in dirs if name not in ignored_dirs and not name.startswith('.')]
            for filename in sorted(files):
                if not filename.endswith(".py"):
                    continue
                path = Path(root) / filename
                if any(part.startswith('.') for part in path.relative_to(resolved).parts):
                    continue
                self.last_parsed_python_files += 1
                logger.info("Parsing Python file %s", path)
                file_start = time.perf_counter()
                try:
                    symbols = self.parse_file(path)
                except Exception:
                    logger.exception("Unexpected error while parsing %s", path)
                    symbols = []
                file_elapsed = time.perf_counter() - file_start
                if file_elapsed > 0.5:
                    logger.warning("Slow AST parse file=%s duration=%.3fs", path, file_elapsed)
                if symbols:
                    parsed[path.resolve()] = symbols
        return parsed

    def _build_symbol(
        self,
        node: ast.AST,
        file_path: Path,
        kind: str,
        parent: Optional[str] = None,
    ) -> SymbolInfo:
        decorators = tuple(self._decorator_names(node))
        docstring = ast.get_docstring(node)
        symbol_kind = kind
        if kind in {"function", "method"} and self._is_route_decorator(decorators):
            symbol_kind = "route"
        return SymbolInfo(
            name=getattr(node, "name", ""),
            kind=symbol_kind,
            file_path=file_path.resolve(),
            line_number=getattr(node, "lineno", 1),
            docstring=docstring,
            decorators=decorators,
            parent=parent,
        )

    def _build_import_symbol(self, name: str, file_path: Path, line_number: int, module_name: Optional[str] = None) -> SymbolInfo:
        return SymbolInfo(
            name=name,
            kind="import",
            file_path=file_path.resolve(),
            line_number=line_number,
            module=module_name,
        )

    def _decorator_names(self, node: ast.AST) -> list[str]:
        names: list[str] = []
        decorators = getattr(node, "decorator_list", [])
        for decorator in decorators:
            if isinstance(decorator, ast.Name):
                names.append(decorator.id)
            elif isinstance(decorator, ast.Attribute):
                names.append(decorator.attr)
            elif isinstance(decorator, ast.Call):
                if isinstance(decorator.func, ast.Name):
                    names.append(decorator.func.id)
                elif isinstance(decorator.func, ast.Attribute):
                    names.append(decorator.func.attr)
            elif isinstance(decorator, ast.Subscript):
                names.extend(self._decorator_names(decorator.value))
        return names

    def _is_route_decorator(self, decorators: tuple[str, ...]) -> bool:
        route_names = {"get", "post", "put", "delete", "patch", "route", "websocket", "head", "options"}
        return any(name in route_names for name in decorators)
