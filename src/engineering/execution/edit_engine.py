from __future__ import annotations

from typing import Any

from src.engineering.adapters.aider.prompt_adapter import AiderPromptAdapter
from src.engineering.adapters.aider.repomap_adapter import AiderRepoMapAdapter

from .exceptions import ExecutionConfigurationError
from .models import ExecutionPlan, ExecutionRequest


class EditEngine:
    """Prepare repository-aware edit requests without modifying files."""

    def __init__(
        self,
        repo_map_adapter: AiderRepoMapAdapter | None = None,
        prompt_adapter: AiderPromptAdapter | None = None,
    ) -> None:
        self.repo_map_adapter = repo_map_adapter
        self.prompt_adapter = prompt_adapter or AiderPromptAdapter()

    def build_request(self, plan: ExecutionPlan) -> ExecutionRequest:
        if self.repo_map_adapter is None:
            raise ExecutionConfigurationError("RepoMap adapter is required")

        repo_map = self.repo_map_adapter.render_repository_map(plan.workspace_id)
        prompt = self.prompt_adapter.build_edit_prompt(
            plan.instructions,
            repo_map=repo_map,
            diff=None,
        )

        return ExecutionRequest(
            workspace_id=plan.workspace_id,
            instructions=plan.instructions,
            repo_map=repo_map,
            prompt=prompt,
            llm_request=prompt,
            actions=[],
        )

    def prepare_llm_request(self, request: ExecutionRequest) -> str:
        return request.llm_request or request.prompt
