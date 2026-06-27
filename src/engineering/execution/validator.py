from __future__ import annotations

from pathlib import Path
from typing import Any

from src.engineering.execution.interfaces import ValidationIssue

from .exceptions import UnsafePathError
from .models import EditAction, ValidationResult


class Validator:
    """Validate edit actions before they are applied to the workspace."""

    def __init__(self, workspace_manager: Any) -> None:
        self.workspace_manager = workspace_manager

    def validate(self, actions: list[EditAction], workspace_id: str | None = None) -> ValidationResult:
        issues: list[ValidationIssue] = []
        seen_paths: set[str] = set()
        for action in actions:
            if not action.path:
                issues.append(ValidationIssue(path="<unknown>", message="Missing target path"))
                continue

            normalized = self._normalize_path(action.path)
            if normalized is None:
                issues.append(ValidationIssue(path=action.path, message="Invalid path"))
                continue

            if normalized in seen_paths:
                issues.append(ValidationIssue(path=normalized, message="Duplicate edit for path"))
                continue
            seen_paths.add(normalized)

            if self._is_path_traversal(action.path):
                issues.append(ValidationIssue(path=action.path, message="Path traversal is not allowed"))
                continue

            if action.after_text is None and action.before_text is None:
                issues.append(ValidationIssue(path=normalized, message="No change payload found"))
                continue

            exists = self.workspace_manager.exists(normalized)
            if action.before_text is not None and exists:
                current = self.workspace_manager.read_file(normalized)
                if current != action.before_text and action.before_text not in current:
                    issues.append(ValidationIssue(path=normalized, message="Current file content does not match expected hunk"))
                    continue

            if exists and action.after_text is not None:
                current = self.workspace_manager.read_file(normalized)
                if current == action.after_text:
                    issues.append(ValidationIssue(path=normalized, message="Patch would not change the file"))

        return ValidationResult(valid=not issues, issues=issues, actions=actions)

    def _normalize_path(self, path: str) -> str | None:
        candidate = path.strip()
        if not candidate:
            return None
        if candidate.startswith("/"):
            return None
        if ".." in Path(candidate).parts:
            return None
        return candidate.replace("\\", "/")

    def _is_path_traversal(self, path: str) -> bool:
        return ".." in Path(path).parts or path.startswith("/")
