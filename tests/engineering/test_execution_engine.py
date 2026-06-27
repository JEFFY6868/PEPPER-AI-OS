from __future__ import annotations

from pathlib import Path

from src.engineering.execution.diff_engine import DiffEngine
from src.engineering.execution.manager import ExecutionManager
from src.engineering.execution.models import ExecutionPlan, EditAction
from src.engineering.execution.patch_engine import PatchEngine
from src.engineering.execution.validator import Validator


class FakeWorkspaceManager:
    def __init__(self, files: dict[str, str] | None = None):
        self.files = files or {}
        self.writes: list[tuple[str, str]] = []

    def read_file(self, path: str) -> str:
        return self.files[path]

    def write_file(self, path: str, content: str) -> None:
        self.files[path] = content
        self.writes.append((path, content))

    def exists(self, path: str) -> bool:
        return path in self.files

    def list_files(self, root: str | None = None) -> list[str]:
        return list(self.files)


class FakeCodebaseManager:
    def __init__(self, paths: list[str]):
        self.paths = paths

    def list_repository_files(self, workspace_id: str | None = None) -> list[str]:
        return list(self.paths)

    def get_repository_root(self, workspace_id: str | None = None) -> str:
        return "/workspace"


def test_successful_execution_flow_updates_file_via_workspace_manager():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    codebase_manager = FakeCodebaseManager(["src/app.py"])
    manager = ExecutionManager(workspace_manager, codebase_manager, llm_client=lambda _: "--- a/src/app.py\n+++ b/src/app.py\n@@ -1 +1 @@\n-print('before')\n+print('after')\n")

    result = manager.execute(ExecutionPlan(workspace_id="demo", instructions="update the app"))

    assert result.success is True
    assert workspace_manager.files["src/app.py"] == "print('after')\n"
    assert result.summary is not None
    assert result.summary.applied_actions == 1


def test_diff_engine_parses_unified_diff_into_actions():
    engine = DiffEngine()

    actions = engine.parse("--- a/src/app.py\n+++ b/src/app.py\n@@ -1 +1 @@\n-old\n+new\n")

    assert len(actions) == 1
    assert actions[0].path == "src/app.py"
    assert actions[0].after_text == "new"


def test_validator_rejects_invalid_paths_and_conflicts():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    validator = Validator(workspace_manager)

    actions = [
        EditAction(path="../secret.py", before_text="print('before')\n", after_text="print('after')\n"),
        EditAction(path="src/app.py", before_text="print('before')\n", after_text="print('after')\n"),
        EditAction(path="src/app.py", before_text="print('before')\n", after_text="print('after')\n"),
    ]

    validation = validator.validate(actions)

    assert validation.valid is False
    assert len(validation.issues) >= 2


def test_patch_engine_reports_failure_for_invalid_patch():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    patch_engine = PatchEngine(workspace_manager)

    result = patch_engine.apply([EditAction(path="src/app.py", before_text="different", after_text="print('after')\n")])

    assert result.success is False
    assert result.applied == []


def test_patch_engine_delegates_writes_to_workspace_manager():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    patch_engine = PatchEngine(workspace_manager)

    patch_engine.apply([EditAction(path="src/app.py", before_text="print('before')\n", after_text="print('after')\n")])

    assert workspace_manager.writes[-1][0] == "src/app.py"
    assert workspace_manager.writes[-1][1] == "print('after')\n"


def test_execution_summary_contains_stage_counts():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    codebase_manager = FakeCodebaseManager(["src/app.py"])
    manager = ExecutionManager(workspace_manager, codebase_manager, llm_client=lambda _: "--- a/src/app.py\n+++ b/src/app.py\n@@ -1 +1 @@\n-print('before')\n+print('after')\n")

    result = manager.execute(ExecutionPlan(workspace_id="demo", instructions="update the app"))

    assert result.summary is not None
    assert result.summary.applied_actions == 1
    assert result.summary.validation_issues == 0
    assert result.summary.success is True
