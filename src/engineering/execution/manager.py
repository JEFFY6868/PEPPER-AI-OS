from __future__ import annotations

from typing import Any

from .models import ExecutionPlan, ExecutionResult
from .runner import ExecutionRunner


class ExecutionManager:
    """High-level orchestrator for the execution engine."""

    def __init__(self, workspace_manager: Any, codebase_manager: Any, llm_client: Any | None = None) -> None:
        self.runner = ExecutionRunner(workspace_manager=workspace_manager, codebase_manager=codebase_manager, llm_client=llm_client)

    def execute(self, plan: ExecutionPlan | str | dict[str, Any], preview_only: bool = False) -> ExecutionResult:
        return self.runner.run(plan, preview_only=preview_only)

    async def execute_async(self, plan: ExecutionPlan | str | dict[str, Any], preview_only: bool = False) -> ExecutionResult:
        return await self.runner.run_async(plan, preview_only=preview_only)
