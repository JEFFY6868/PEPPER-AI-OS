from __future__ import annotations

from types import SimpleNamespace

from routes.chat_helpers import build_engineering_preview_context
from src.engineering.execution.models import EditAction, ExecutionPlan, ExecutionResult, ExecutionSummary


class FakeWorkspaceManager:
    def __init__(self):
        self.writes: list[tuple[str, str]] = []

    def get_active_workspace(self):
        return SimpleNamespace(path="/repo", repository_root="/repo")

    def read_file(self, path: str) -> str:
        return ""

    def write_file(self, path: str, content: str) -> None:
        self.writes.append((path, content))

    def exists(self, path: str) -> bool:
        return True


class FakeCodebaseManager:
    def index_repository(self, path):
        return SimpleNamespace(repository_path=path, files=[])


class FakeExecutionManager:
    def __init__(self):
        self.calls: list[ExecutionPlan] = []
        self.preview_text = "Engineering preview"

    def execute(self, plan, preview_only: bool = False):
        self.calls.append(plan)
        return ExecutionResult(
            workspace_id=plan.workspace_id,
            success=True,
            actions=[EditAction(path="src/app.py", after_text="print('new')\n")],
            issues=[],
            summary=ExecutionSummary(workspace_id=plan.workspace_id, success=True, message="preview"),
            message="preview",
            preview_text=("Implementation Plan:\n- rename token\n\nAffected Files:\n- src/app.py\n\nUnified Diff:\n@@\n-old\n+new\n\nValidation Summary:\n- passed"),
        )


class FakeRequest:
    def __init__(self, workspace_manager, codebase_manager):
        self.app = SimpleNamespace(state=SimpleNamespace(workspace_manager=workspace_manager, codebase_manager=codebase_manager))


def test_engineering_request_reaches_execution_engine():
    workspace_manager = FakeWorkspaceManager()
    codebase_manager = FakeCodebaseManager()
    execution_manager = FakeExecutionManager()
    request = FakeRequest(workspace_manager, codebase_manager)

    result = build_engineering_preview_context(request, "Rename Odysseus to Pepper AI OS", execution_manager=execution_manager)

    assert result is not None
    assert execution_manager.calls
    assert "Implementation Plan" in result


def test_general_conversation_bypasses_execution_engine():
    workspace_manager = FakeWorkspaceManager()
    codebase_manager = FakeCodebaseManager()
    execution_manager = FakeExecutionManager()
    request = FakeRequest(workspace_manager, codebase_manager)

    result = build_engineering_preview_context(request, "How is the weather today?", execution_manager=execution_manager)

    assert result is None
    assert execution_manager.calls == []


def test_preview_contains_affected_files_plan_diff_and_validation_summary():
    workspace_manager = FakeWorkspaceManager()
    codebase_manager = FakeCodebaseManager()
    execution_manager = FakeExecutionManager()
    request = FakeRequest(workspace_manager, codebase_manager)

    result = build_engineering_preview_context(request, "Rename Odysseus to Pepper AI OS", execution_manager=execution_manager)

    assert result is not None
    assert "Affected Files" in result
    assert "Implementation Plan" in result
    assert "Unified Diff" in result
    assert "Validation Summary" in result


def test_preview_does_not_modify_files():
    workspace_manager = FakeWorkspaceManager()
    codebase_manager = FakeCodebaseManager()
    execution_manager = FakeExecutionManager()
    request = FakeRequest(workspace_manager, codebase_manager)

    build_engineering_preview_context(request, "Rename Odysseus to Pepper AI OS", execution_manager=execution_manager)

    assert workspace_manager.writes == []
