from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from src.codebase.models import FileReadResult, SearchItem, SearchResult, SymbolInfo
from src.planner import PlanningEngine


class FakeWorkspaceManager:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.active_workspace = SimpleNamespace(path=str(path), repository_root=str(path))

    def get_active_workspace(self):
        return self.active_workspace


class FakeCodebaseManager:
    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path
        self._symbols = {
            "WorkspaceManager": SymbolInfo(name="WorkspaceManager", kind="class", file_path=repo_path / "src/workspace/manager.py", line_number=16),
            "CodebaseManager": SymbolInfo(name="CodebaseManager", kind="class", file_path=repo_path / "src/codebase/manager.py", line_number=22),
        }

    def index_repository(self, path=None, force=False):
        return SimpleNamespace(repository_path=Path(path or self.repo_path), files=[], languages=("python",), directories=("src",))

    def search(self, query: str, kind: str = "text", repository_path=None):
        if "voice" in query.lower():
            return SearchResult(
                query=query,
                kind=kind,
                total=1,
                results=[SearchItem(path=self.repo_path / "src/voice.py", language="python", line_number=1, line_text="voice support", match_kind="text")],
            )
        if "odysseus" in query.lower():
            return SearchResult(
                query=query,
                kind=kind,
                total=1,
                results=[SearchItem(path=self.repo_path / "src/app.py", language="python", line_number=3, line_text="Odysseus", match_kind="text")],
            )
        return SearchResult(query=query, kind=kind, total=0, results=[])

    def find_class(self, name: str, repository_path=None):
        return self._symbols.get(name)

    def find_function(self, name: str, repository_path=None):
        return SymbolInfo(name=name, kind="function", file_path=self.repo_path / "src/voice.py", line_number=3)

    def read_file(self, path: Path | str, repository_path=None):
        if Path(path).name == "voice.py":
            return FileReadResult(path=Path(path), language="python", size=120, contents="from src.workspace.manager import WorkspaceManager\nfrom src.codebase.manager import CodebaseManager\n\ndef add_voice_support():\n    pass\n")
        return FileReadResult(path=Path(path), language="python", size=80, contents="class App:\n    pass\n")


@pytest.fixture
def planner_engine(tmp_path: Path):
    workspace_manager = FakeWorkspaceManager(tmp_path)
    codebase_manager = FakeCodebaseManager(tmp_path)
    return PlanningEngine(workspace_manager=workspace_manager, codebase_manager=codebase_manager)


def test_request_analysis_identifies_target_modules_and_symbols(planner_engine: PlanningEngine):
    analysis = planner_engine.analyze_request("Add voice support")

    assert analysis.goal == "Add voice support"
    assert analysis.relevant_files
    assert "src/voice.py" in analysis.relevant_files
    assert analysis.relevant_classes
    assert analysis.relevant_functions


def test_dependency_analysis_detects_imports_and_internal_relationships(planner_engine: PlanningEngine):
    dependencies = planner_engine.find_dependencies("Add voice support")

    assert dependencies
    assert any(dep.kind == "import" for dep in dependencies)
    assert any(dep.target == "src.workspace.manager" for dep in dependencies)


def test_impact_analysis_estimates_files_and_changes(planner_engine: PlanningEngine):
    impacted = planner_engine.find_affected_files("Add voice support")

    assert impacted
    assert any("src/voice.py" in item for item in impacted)


def test_plan_generation_includes_required_sections(planner_engine: PlanningEngine):
    plan = planner_engine.create_plan("Rename Odysseus to Pepper")

    assert plan.goal == "Rename Odysseus to Pepper"
    assert plan.summary
    assert plan.repository is not None
    assert plan.workspace is not None
    assert plan.relevant_files
    assert plan.relevant_classes
    assert plan.relevant_functions
    assert plan.dependencies
    assert plan.risks
    assert plan.proposed_changes
    assert plan.suggested_tests
    assert plan.estimated_complexity
    assert plan.implementation_steps


def test_validation_reports_missing_workspace_and_classes(planner_engine: PlanningEngine):
    plan = planner_engine.create_plan("Rename Odysseus to Pepper")
    plan.referenced_classes = ["MissingClass"]

    issues = planner_engine.validate_plan(plan)

    assert issues
    assert any("MissingClass" in issue for issue in issues)
