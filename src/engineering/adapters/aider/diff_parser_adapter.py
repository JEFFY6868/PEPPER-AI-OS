from __future__ import annotations

from typing import Sequence

from src.engineering.execution.interfaces import EditAction, ValidationIssue


class AiderDiffParserAdapter:
    """Parse unified diffs and patch-style edits into edit actions without applying them."""

    def parse_unified_diff(self, diff: str, workspace_id: str | None = None) -> list[EditAction]:
        actions: list[EditAction] = []
        current_path: str | None = None
        before_lines: list[str] = []
        after_lines: list[str] = []

        for line in diff.splitlines():
            if line.startswith("+++ "):
                if current_path and (before_lines or after_lines):
                    actions.append(
                        EditAction(
                            path=current_path,
                            before_text="\n".join(before_lines),
                            after_text="\n".join(after_lines),
                            kind="update",
                        )
                    )
                current_path = line[4:].removeprefix("b/")
                before_lines = []
                after_lines = []
                continue

            if line.startswith("--- "):
                continue

            if line.startswith("@@"):
                continue

            if current_path is None:
                continue

            if line.startswith("+") and not line.startswith("+++"):
                after_lines.append(line[1:])
            elif line.startswith("-") and not line.startswith("---"):
                before_lines.append(line[1:])
            elif line.startswith(" "):
                before_lines.append(line[1:])
                after_lines.append(line[1:])

        if current_path and (before_lines or after_lines):
            actions.append(
                EditAction(
                    path=current_path,
                    before_text="\n".join(before_lines),
                    after_text="\n".join(after_lines),
                    kind="update",
                )
            )

        return actions

    def parse_patch(self, patch: str, workspace_id: str | None = None) -> list[EditAction]:
        if not patch:
            return []
        if patch.startswith("*** Begin Patch"):
            return self._parse_patch_format(patch, workspace_id)
        return self.parse_unified_diff(patch, workspace_id)

    def validate_actions(self, actions: Sequence[EditAction]) -> list[ValidationIssue]:
        issues: list[ValidationIssue] = []
        for action in actions:
            if not action.path:
                issues.append(ValidationIssue(path="<unknown>", message="Missing target path"))
            if action.after_text is None and action.before_text is None:
                issues.append(ValidationIssue(path=action.path, message="No change payload found"))
        return issues

    def _parse_patch_format(self, patch: str, workspace_id: str | None = None) -> list[EditAction]:
        actions: list[EditAction] = []
        current_path: str | None = None
        before_lines: list[str] = []
        after_lines: list[str] = []

        for line in patch.splitlines():
            if line.startswith("*** Update File:"):
                if current_path and (before_lines or after_lines):
                    actions.append(
                        EditAction(
                            path=current_path,
                            before_text="\n".join(before_lines),
                            after_text="\n".join(after_lines),
                            kind="update",
                        )
                    )
                current_path = line.split(":", 1)[1].strip()
                before_lines = []
                after_lines = []
                continue

            if line.startswith("***") or line.startswith("@@"):
                continue

            if current_path is None:
                continue

            if line.startswith("+") and not line.startswith("+++"):
                after_lines.append(line[1:])
            elif line.startswith("-") and not line.startswith("---"):
                before_lines.append(line[1:])
            elif line.startswith(" "):
                before_lines.append(line[1:])
                after_lines.append(line[1:])

        if current_path and (before_lines or after_lines):
            actions.append(
                EditAction(
                    path=current_path,
                    before_text="\n".join(before_lines),
                    after_text="\n".join(after_lines),
                    kind="update",
                )
            )

        return actions
