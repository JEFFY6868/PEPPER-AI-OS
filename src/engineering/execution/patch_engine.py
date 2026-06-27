from __future__ import annotations

from typing import Any

from src.engineering.adapters.aider.patch_apply_adapter import AiderPatchApplyAdapter

from .models import EditAction, PatchResult
from .validator import Validator


class PatchEngine:
    """Validate and apply parsed edit actions through the workspace manager."""

    def __init__(
        self,
        workspace_manager: Any,
        validator: Validator | None = None,
        patch_adapter: AiderPatchApplyAdapter | None = None,
    ) -> None:
        self.workspace_manager = workspace_manager
        self.validator = validator or Validator(workspace_manager)
        self.patch_adapter = patch_adapter or AiderPatchApplyAdapter(workspace_manager)

    def apply(self, actions: list[EditAction], workspace_id: str | None = None) -> PatchResult:
        validation = self.validator.validate(actions, workspace_id)
        if not validation.valid:
            return PatchResult(success=False, issues=validation.issues, message="Patch validation failed")

        result = self.patch_adapter.apply(actions, workspace_id)
        return PatchResult(
            success=not result.issues,
            applied=result.applied,
            issues=result.issues,
            message=result.message,
        )
