"""Repository scanning heuristics for workspace inspection."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional, Sequence

from .filesystem import WorkspaceFilesystem
from .models import RepositoryInspection


class WorkspaceScanner:
    """Detects languages, frameworks, build tools, and project structure."""

    LANGUAGE_EXTENSIONS = {
        ".py": "python",
        ".js": "javascript",
        ".jsx": "javascript",
        ".ts": "typescript",
        ".tsx": "typescript",
        ".go": "go",
        ".rs": "rust",
        ".java": "java",
        ".cs": "csharp",
        ".rb": "ruby",
        ".php": "php",
    }

    FRAMEWORK_HINTS = {
        "django": "django",
        "flask": "flask",
        "fastapi": "fastapi",
        "starlette": "starlette",
        "next": "nextjs",
        "react": "react",
        "vue": "vue",
        "express": "express",
        "nestjs": "nestjs",
        "svelte": "svelte",
        "vite": "vite",
    }

    def __init__(self, filesystem: Optional[WorkspaceFilesystem] = None) -> None:
        self.filesystem = filesystem or WorkspaceFilesystem()

    def scan_repository(self, path: Path | str) -> RepositoryInspection:
        resolved = Path(path).resolve()
        if not resolved.exists():
            raise FileNotFoundError(resolved)
        if resolved.is_file():
            resolved = resolved.parent

        languages = sorted(self.detect_languages(resolved))
        frameworks = sorted(self.detect_frameworks(resolved))
        package_managers = sorted(self.detect_package_managers(resolved))
        build_systems = sorted(self.detect_build_systems(resolved))
        test_frameworks = sorted(self.detect_test_frameworks(resolved))
        readme_files = tuple(sorted(self.detect_readmes(resolved)))
        source_directories = tuple(sorted(self.detect_source_directories(resolved)))
        virtual_environments = tuple(sorted(self.detect_virtual_environments(resolved)))

        return RepositoryInspection(
            path=resolved,
            languages=languages,
            frameworks=frameworks,
            package_managers=package_managers,
            build_systems=build_systems,
            test_frameworks=test_frameworks,
            readme_files=readme_files,
            source_directories=source_directories,
            virtual_environments=virtual_environments,
        )

    def detect_languages(self, path: Path) -> set[str]:
        languages: set[str] = set()
        for item in self._iter_files(path):
            language = self.LANGUAGE_EXTENSIONS.get(item.suffix.lower())
            if language:
                languages.add(language)
        return languages

    def detect_frameworks(self, path: Path) -> set[str]:
        frameworks: set[str] = set()
        for candidate in self._iter_text_files(path, names={"requirements.txt", "pyproject.toml", "package.json", "Cargo.toml", "go.mod", "Pipfile", "Gemfile"}):
            try:
                content = self.filesystem.read_file(candidate).lower()
            except (FileNotFoundError, IsADirectoryError, OSError):
                continue
            for hint, framework in self.FRAMEWORK_HINTS.items():
                if hint in content:
                    frameworks.add(framework)
        return frameworks

    def detect_package_managers(self, path: Path) -> set[str]:
        manifests = {
            "requirements.txt": "pip",
            "pyproject.toml": "pip",
            "Pipfile": "pipenv",
            "package.json": "npm",
            "pnpm-lock.yaml": "pnpm",
            "yarn.lock": "yarn",
            "Cargo.toml": "cargo",
            "go.mod": "go",
            "Gemfile": "bundler",
        }
        found: set[str] = set()
        for name in manifests:
            if (path / name).exists():
                found.add(manifests[name])
        return found

    def detect_build_systems(self, path: Path) -> set[str]:
        build_files = {
            "Makefile": "make",
            "Dockerfile": "docker",
            "docker-compose.yml": "docker-compose",
            "pyproject.toml": "pyproject",
            "setup.py": "setup.py",
            "package.json": "npm",
            "Cargo.toml": "cargo",
            "build.gradle": "gradle",
            "CMakeLists.txt": "cmake",
            "justfile": "just",
        }
        found: set[str] = set()
        for name in build_files:
            if (path / name).exists():
                found.add(build_files[name])
        return found

    def detect_test_frameworks(self, path: Path) -> set[str]:
        frameworks: set[str] = set()
        if (path / "tests").exists():
            frameworks.add("pytest")
        for name in {"pytest.ini", "tox.ini", "conftest.py", "setup.cfg"}:
            if (path / name).exists():
                frameworks.add("pytest")
        package_json = path / "package.json"
        if package_json.exists():
            try:
                content = self.filesystem.read_file(package_json).lower()
            except (FileNotFoundError, OSError):
                return frameworks
            if '"test"' in content or 'scripts' in content:
                frameworks.add("node")
        return frameworks

    def detect_readmes(self, path: Path) -> list[str]:
        names = []
        for candidate in path.iterdir():
            if candidate.is_file() and candidate.name.lower().startswith("readme"):
                names.append(candidate.name)
        return names

    def detect_source_directories(self, path: Path) -> list[str]:
        source_names: set[str] = set()
        for child in sorted(path.iterdir(), key=lambda item: item.name.lower()):
            if not child.is_dir():
                continue
            if child.name.startswith("."):
                continue
            if child.name in {"tests", "docs", "data", "assets", "static"}:
                continue
            if any((child / filename).is_file() for filename in {"__init__.py", "main.py", "app.py", "package.json", "requirements.txt"}):
                source_names.add(child.name)
        return sorted(source_names)

    def detect_virtual_environments(self, path: Path) -> list[str]:
        environments = []
        for name in {".venv", "venv", "env", ".tox", "conda-meta"}:
            if (path / name).exists():
                environments.append(name)
        return environments

    def _iter_files(self, path: Path) -> list[Path]:
        files: list[Path] = []
        for current_root, dirs, filenames in os.walk(path):
            dirs[:] = [directory for directory in dirs if directory not in self.filesystem.DEFAULT_SKIP_DIRS]
            for filename in filenames:
                if filename.startswith(".") and filename not in {".env", ".gitignore"}:
                    continue
                files.append(Path(current_root) / filename)
        return files

    def _iter_text_files(self, path: Path, names: set[str]) -> list[Path]:
        matches: list[Path] = []
        for candidate in self._iter_files(path):
            if candidate.name in names:
                matches.append(candidate)
        return matches
