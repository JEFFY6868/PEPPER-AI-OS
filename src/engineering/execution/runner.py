from __future__ import annotations

import inspect
import logging
import time
from typing import Any

from src.engineering.adapters.aider.prompt_adapter import AiderPromptAdapter
from src.engineering.adapters.aider.repomap_adapter import AiderRepoMapAdapter

from .diff_engine import DiffEngine
from .edit_engine import EditEngine
from .exceptions import ExecutionConfigurationError
from .models import EditAction, ExecutionPlan, ExecutionResult, ExecutionSummary
from .patch_engine import PatchEngine
from .ports import CodebaseManagerPortAdapter, WorkspaceManagerPortAdapter
from .validator import Validator


class ExecutionRunner:
    """Coordinate execution from planning input to validated repository edits."""

    def __init__(
        self,
        workspace_manager: Any,
        codebase_manager: Any,
        llm_client: Any | None = None,
        repo_map_adapter: AiderRepoMapAdapter | None = None,
        prompt_adapter: AiderPromptAdapter | None = None,
        edit_engine: EditEngine | None = None,
        diff_engine: DiffEngine | None = None,
        validator: Validator | None = None,
        patch_engine: PatchEngine | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        self.workspace_manager = workspace_manager
        self.codebase_manager = codebase_manager
        self.workspace_port = WorkspaceManagerPortAdapter(workspace_manager)
        self.codebase_port = CodebaseManagerPortAdapter(codebase_manager)
        self.llm_client = llm_client
        self.repo_map_adapter = repo_map_adapter or AiderRepoMapAdapter(self.workspace_port, self.codebase_port)
        self.prompt_adapter = prompt_adapter or AiderPromptAdapter()
        self.edit_engine = edit_engine or EditEngine(self.repo_map_adapter, self.prompt_adapter)
        self.diff_engine = diff_engine or DiffEngine()
        self.validator = validator or Validator(self.workspace_port)
        self.patch_engine = patch_engine or PatchEngine(self.workspace_port, self.validator)
        self.logger = logger or logging.getLogger(__name__)

    def run(self, plan: ExecutionPlan | str | dict[str, Any], preview_only: bool = False) -> ExecutionResult:
        execution_plan = self._coerce_plan(plan)
        stages: list[tuple[str, float]] = []
        start = time.perf_counter()
        self.logger.info("EXECUTION START workspace_id=%s preview_only=%s", execution_plan.workspace_id, preview_only)

        request = self._build_request(execution_plan, stages)
        diff_text = self._invoke_llm(request, stages)
        actions = self._parse_diff(diff_text, execution_plan.workspace_id, stages)
        validation = self.validator.validate(actions, execution_plan.workspace_id)
        stages.append(("PATCH VALIDATED", time.perf_counter() - start))
        self.logger.info("PATCH VALIDATED workspace_id=%s issues=%s", execution_plan.workspace_id, len(validation.issues))

        if preview_only:
            validation_report = "\n".join(f"- {issue.message}" for issue in validation.issues) if validation.issues else "- no validation issues"
            preview_text = self._build_preview_text(execution_plan, request, diff_text, validation_report)
            summary = ExecutionSummary(
                workspace_id=execution_plan.workspace_id,
                success=not validation.issues,
                stages=stages,
                applied_actions=0,
                validation_issues=len(validation.issues),
                message="Preview generated",
            )
            self.logger.info("PREVIEW GENERATED workspace_id=%s", execution_plan.workspace_id)
            return ExecutionResult(
                workspace_id=execution_plan.workspace_id,
                success=summary.success,
                actions=actions,
                issues=validation.issues,
                summary=summary,
                message=summary.message,
                repo_map=request.repo_map,
                prompt=request.prompt,
                diff_text=diff_text,
                validation_report=validation_report,
                preview_text=preview_text,
                affected_files=list(execution_plan.target_files),
            )

        patch_result = self.patch_engine.apply(actions, execution_plan.workspace_id)
        stages.append(("PATCH APPLIED", time.perf_counter() - start))
        self.logger.info("PATCH APPLIED workspace_id=%s applied=%s", execution_plan.workspace_id, len(patch_result.applied))

        summary = ExecutionSummary(
            workspace_id=execution_plan.workspace_id,
            success=patch_result.success and not validation.issues,
            stages=stages,
            applied_actions=len(patch_result.applied),
            validation_issues=len(validation.issues),
            message=patch_result.message or "Execution completed",
        )
        self.logger.info("EXECUTION COMPLETE workspace_id=%s", execution_plan.workspace_id)
        return ExecutionResult(
            workspace_id=execution_plan.workspace_id,
            success=summary.success,
            actions=actions,
            issues=validation.issues + patch_result.issues,
            summary=summary,
            message=summary.message,
        )

    async def run_async(self, plan: ExecutionPlan | str | dict[str, Any], preview_only: bool = False) -> ExecutionResult:
        execution_plan = self._coerce_plan(plan)
        stages: list[tuple[str, float]] = []
        start = time.perf_counter()
        self.logger.info("EXECUTION START workspace_id=%s preview_only=%s", execution_plan.workspace_id, preview_only)

        request = self._build_request(execution_plan, stages)
        diff_text = await self._invoke_llm_async(request, stages)
        actions = self._parse_diff(diff_text, execution_plan.workspace_id, stages)
        validation = self.validator.validate(actions, execution_plan.workspace_id)
        stages.append(("PATCH VALIDATED", time.perf_counter() - start))
        self.logger.info("PATCH VALIDATED workspace_id=%s issues=%s", execution_plan.workspace_id, len(validation.issues))

        if preview_only:
            validation_report = "\n".join(f"- {issue.message}" for issue in validation.issues) if validation.issues else "- no validation issues"
            preview_text = self._build_preview_text(execution_plan, request, diff_text, validation_report)
            summary = ExecutionSummary(
                workspace_id=execution_plan.workspace_id,
                success=not validation.issues,
                stages=stages,
                applied_actions=0,
                validation_issues=len(validation.issues),
                message="Preview generated",
            )
            self.logger.info("PREVIEW GENERATED workspace_id=%s", execution_plan.workspace_id)
            return ExecutionResult(
                workspace_id=execution_plan.workspace_id,
                success=summary.success,
                actions=actions,
                issues=validation.issues,
                summary=summary,
                message=summary.message,
                repo_map=request.repo_map,
                prompt=request.prompt,
                diff_text=diff_text,
                validation_report=validation_report,
                preview_text=preview_text,
                affected_files=list(execution_plan.target_files),
            )

        patch_result = self.patch_engine.apply(actions, execution_plan.workspace_id)
        stages.append(("PATCH APPLIED", time.perf_counter() - start))
        self.logger.info("PATCH APPLIED workspace_id=%s applied=%s", execution_plan.workspace_id, len(patch_result.applied))
        summary = ExecutionSummary(
            workspace_id=execution_plan.workspace_id,
            success=patch_result.success and not validation.issues,
            stages=stages,
            applied_actions=len(patch_result.applied),
            validation_issues=len(validation.issues),
            message=patch_result.message or "Execution completed",
        )
        self.logger.info("EXECUTION COMPLETE workspace_id=%s", execution_plan.workspace_id)
        return ExecutionResult(
            workspace_id=execution_plan.workspace_id,
            success=summary.success,
            actions=actions,
            issues=validation.issues + patch_result.issues,
            summary=summary,
            message=summary.message,
        )

    def _build_request(self, plan: ExecutionPlan, stages: list[tuple[str, float]]) -> Any:
        stage_start = time.perf_counter()
        request = self.edit_engine.build_request(plan)
        stages.append(("REPOSITORY MAP GENERATED", time.perf_counter() - stage_start))
        self.logger.info("REPOSITORY MAP GENERATED workspace_id=%s", plan.workspace_id)

        stage_start = time.perf_counter()
        self.prompt_adapter.build_edit_prompt(plan.instructions, repo_map=request.repo_map, diff=None)
        stages.append(("PROMPT BUILT", time.perf_counter() - stage_start))
        self.logger.info("PROMPT BUILT workspace_id=%s", plan.workspace_id)
        return request

    def _invoke_llm(self, request: Any, stages: list[tuple[str, float]]) -> str:
        if self.llm_client is None:
            raise ExecutionConfigurationError("LLM client is required")

        stage_start = time.perf_counter()
        if hasattr(self.llm_client, "complete"):
            result = self.llm_client.complete(request.prompt)
        elif hasattr(self.llm_client, "generate"):
            result = self.llm_client.generate(request.prompt)
        elif callable(self.llm_client):
            result = self.llm_client(request.prompt)
        else:
            raise ExecutionConfigurationError("LLM client does not expose a supported interface")
        stages.append(("LLM EDIT RECEIVED", time.perf_counter() - stage_start))
        self.logger.info("LLM EDIT RECEIVED workspace_id=%s", request.workspace_id)
        return result if isinstance(result, str) else str(result)

    async def _invoke_llm_async(self, request: Any, stages: list[tuple[str, float]]) -> str:
        if self.llm_client is None:
            raise ExecutionConfigurationError("LLM client is required")

        stage_start = time.perf_counter()
        if hasattr(self.llm_client, "complete_async"):
            result = await self.llm_client.complete_async(request.prompt)
        elif hasattr(self.llm_client, "generate_async"):
            result = await self.llm_client.generate_async(request.prompt)
        elif hasattr(self.llm_client, "acall"):
            result = await self.llm_client.acall(request.prompt)
        elif hasattr(self.llm_client, "complete"):
            result = self.llm_client.complete(request.prompt)
            if inspect.isawaitable(result):
                result = await result
        elif hasattr(self.llm_client, "generate"):
            result = self.llm_client.generate(request.prompt)
            if inspect.isawaitable(result):
                result = await result
        elif callable(self.llm_client):
            result = self.llm_client(request.prompt)
            if inspect.isawaitable(result):
                result = await result
        else:
            raise ExecutionConfigurationError("LLM client does not expose a supported interface")
        stages.append(("LLM EDIT RECEIVED", time.perf_counter() - stage_start))
        self.logger.info("LLM EDIT RECEIVED workspace_id=%s", request.workspace_id)
        return result if isinstance(result, str) else str(result)

    def _parse_diff(self, diff_text: str, workspace_id: str, stages: list[tuple[str, float]]) -> list[EditAction]:
        stage_start = time.perf_counter()
        actions = self.diff_engine.parse(diff_text, workspace_id)
        stages.append(("DIFF PARSED", time.perf_counter() - stage_start))
        self.logger.info("DIFF PARSED workspace_id=%s actions=%s", workspace_id, len(actions))
        return actions

    def _build_preview_text(self, execution_plan: ExecutionPlan, request: Any, diff_text: str, validation_report: str) -> str:
        affected_files = ", ".join(execution_plan.target_files) if execution_plan.target_files else "none identified"
        plan_summary = execution_plan.metadata.get("summary") if execution_plan.metadata else ""
        return "\n\n".join(
            [
                "Engineering Preview",
                f"Implementation Plan:\n{plan_summary or execution_plan.instructions}",
                f"Affected Files:\n{affected_files}",
                f"Unified Diff:\n{diff_text or 'No unified diff generated'}",
                f"Validation Summary:\n{validation_report}",
                f"Workspace: {execution_plan.workspace_id}",
            ]
        )

    def _coerce_plan(self, plan: ExecutionPlan | str | dict[str, Any]) -> ExecutionPlan:
        if isinstance(plan, ExecutionPlan):
            return plan
        if isinstance(plan, str):
            return ExecutionPlan(workspace_id="default", instructions=plan)
        if isinstance(plan, dict):
            return ExecutionPlan(
                workspace_id=str(plan.get("workspace_id", "default")),
                instructions=str(plan.get("instructions", "")),
                target_files=list(plan.get("target_files", [])),
                dependencies=list(plan.get("dependencies", [])),
                metadata=dict(plan.get("metadata", {})),
                raw_plan=plan,
            )
        raise TypeError("Unsupported execution plan type")
