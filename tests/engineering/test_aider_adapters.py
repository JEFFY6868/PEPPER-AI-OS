from __future__ import annotations

from pathlib import Path

from src.codebase import CodebaseManager
from src.engineering.adapters.aider.diff_parser_adapter import AiderDiffParserAdapter
from src.engineering.adapters.aider.patch_apply_adapter import AiderPatchApplyAdapter
from src.engineering.adapters.aider.prompt_adapter import AiderPromptAdapter
from src.engineering.adapters.aider.repomap_adapter import AiderRepoMapAdapter
from src.engineering.adapters.aider.search_replace_adapter import AiderSearchReplaceAdapter
from src.engineering.execution.interfaces import EditAction
from src.workspace import WorkspaceManager


class FakeWorkspaceManager:
    def __init__(self, files: dict[str, str] | None = None):
        self.files = files or {}

    def read_file(self, path: str) -> str:
        return self.files[path]

    def write_file(self, path: str, content: str) -> None:
        self.files[path] = content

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


class FakePromptBuilder:
    def __init__(self):
        self.fragments: list[tuple[str, str]] = []

    def add_fragment(self, fragment: str, role: str = "system") -> None:
        self.fragments.append((fragment, role))

    def build(self) -> str:
        return "\n\n".join(fragment for fragment, _ in self.fragments)


def test_repo_map_adapter_builds_entries_and_renders():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('hello')\n", "README.md": "# Project\n"})
    codebase_manager = FakeCodebaseManager(["src/app.py", "README.md"])
    adapter = AiderRepoMapAdapter(workspace_manager, codebase_manager)

    entries = adapter.build_repository_map("demo")

    assert len(entries) == 2
    assert entries[0].path == "src/app.py"
    assert "print('hello')" in entries[0].summary
    assert "README.md" in adapter.render_repository_map("demo")


def test_diff_parser_adapter_parses_unified_diff_into_actions():
    parser = AiderDiffParserAdapter()
    diff = "--- a/app.py\n+++ b/app.py\n@@ -1 +1 @@\n-old\n+new\n"

    actions = parser.parse_unified_diff(diff)

    assert len(actions) == 1
    assert actions[0].path == "app.py"
    assert actions[0].before_text == "old"
    assert actions[0].after_text == "new"
    assert parser.validate_actions(actions) == []


def test_patch_parser_adapter_parses_patch_style_input():
    parser = AiderDiffParserAdapter()
    patch = "*** Begin Patch\n*** Update File: src/app.py\n@@\n-old\n+new\n*** End Patch"

    actions = parser.parse_patch(patch)

    assert len(actions) == 1
    assert actions[0].path == "src/app.py"
    assert actions[0].after_text == "new"


def test_patch_apply_adapter_writes_changes_via_workspace_manager():
    workspace_manager = FakeWorkspaceManager({"src/app.py": "print('before')\n"})
    adapter = AiderPatchApplyAdapter(workspace_manager)

    result = adapter.apply([EditAction(path="src/app.py", after_text="print('after')\n")], workspace_id="demo")

    assert result.applied[0].path == "src/app.py"
    assert workspace_manager.read_file("src/app.py") == "print('after')\n"


def test_search_replace_adapter_supports_fuzzy_replacement():
    workspace_manager = FakeWorkspaceManager({"docs/note.txt": "hello   world"})
    adapter = AiderSearchReplaceAdapter(workspace_manager)

    action = adapter.search_and_replace("docs/note.txt", "hello world", "hi there")

    assert action is not None
    assert action.after_text == "hi there"


def test_patch_validation_reports_missing_payloads():
    parser = AiderDiffParserAdapter()
    issues = parser.validate_actions([EditAction(path="src/app.py")])

    assert issues[0].path == "src/app.py"
    assert issues[0].message == "No change payload found"


def test_workspace_manager_write_delegation_preserves_other_files(tmp_path: Path):
    workspace_root = tmp_path / "workspace"
    workspace_root.mkdir()
    (workspace_root / "README.md").write_text("# keep\n", encoding="utf-8")
    (workspace_root / "src").mkdir()
    (workspace_root / "src" / "app.py").write_text("print('before')\n", encoding="utf-8")

    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspaces.json")
    workspace_manager.open_workspace(workspace_root)

    adapter = AiderPatchApplyAdapter(workspace_manager)
    adapter.apply([EditAction(path="src/app.py", after_text="print('after')\n")], workspace_id="demo")

    assert (workspace_root / "src" / "app.py").read_text(encoding="utf-8") == "print('after')\n"
    assert (workspace_root / "README.md").read_text(encoding="utf-8") == "# keep\n"


def test_prompt_adapter_adds_fragments_to_prompt_builder():
    prompt_builder = FakePromptBuilder()
    adapter = AiderPromptAdapter(prompt_builder)

    prompt = adapter.build_edit_prompt("update the file", repo_map="- src/app.py", diff="@@ -1 +1 @@")

    assert "User request: update the file" in prompt
    assert "Repository map" in prompt
    assert prompt_builder.build() == prompt
