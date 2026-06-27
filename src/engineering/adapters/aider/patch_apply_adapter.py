from __future__ import annotations

from typing import Sequence

from src.engineering.execution.interfaces import EditAction, ExecutionResult, ValidationIssue, WorkspaceManagerPort
from src.engineering.execution.ports import WorkspaceManagerPortAdapter


class AiderPatchApplyAdapter:
    """Apply structured edit actions to the workspace manager."""

    def __init__(self, workspace_manager: WorkspaceManagerPort):
        self.workspace_manager = workspace_manager
        self._port = workspace_manager if hasattr(workspace_manager, "write_file") else WorkspaceManagerPortAdapter(workspace_manager)

    def apply(self, actions: Sequence[EditAction], workspace_id: str | None = None) -> ExecutionResult:
        applied: list[EditAction] = []
        issues: list[ValidationIssue] = []
        for action in actions:
            if not action.path:
                issues.append(ValidationIssue(path="<unknown>", message="Missing target path"))
                continue
            if action.after_text is None:
                issues.append(ValidationIssue(path=action.path, message="No replacement payload"))
                continue
            content = action.after_text
            if content and not content.endswith("\n"):
                try:
                    existing = self._port.read_file(action.path)
                except Exception:
                    existing = ""
                if existing.endswith("\n"):
                    content = f"{content}\n"
            self._port.write_file(action.path, content)
            applied.append(action)

        return ExecutionResult(
            workspace_id=workspace_id or "default",
            applied=applied,
            issues=issues,
            message=f"Applied {len(applied)} edit action(s)",
        )
