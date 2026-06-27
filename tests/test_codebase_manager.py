from __future__ import annotations

from pathlib import Path

from src.workspace import WorkspaceManager
from src.codebase import CodebaseManager
from src.codebase.exceptions import UnsupportedFileError


def _write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _create_test_repo(root: Path) -> Path:
    repo = root / "demo"
    _write_file(
        repo / "app.py",
        """import os\n\nfrom src.example import Example\n\n\nclass DemoService:\n    def __init__(self) -> None:\n        self.name = \"demo\"\n\n    def run(self) -> str:\n        return self.name\n\n\ndef helper(value: str) -> str:\n    return value.upper()\n\n\n@app.get(\"/health\")\ndef health() -> dict[str, str]:\n    return {\"status\": \"ok\"}\n""",
    )
    _write_file(repo / "src" / "example.py", """class Example:\n    \"\"\"Example class.\"\"\"\n\n    def ping(self) -> str:\n        return \"pong\"\n""")
    _write_file(repo / "README.md", "# Demo\n")
    _write_file(repo / "package.json", '{"name": "demo"}\n')
    (repo / "data.bin").write_bytes(b"\x00\x01\x02\x03binary-data")
    return repo


def test_codebase_manager_indexes_repository_and_reads_files(tmp_path: Path) -> None:
    repo = _create_test_repo(tmp_path)
    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)

    manager = CodebaseManager(workspace_manager=workspace_manager)
    index = manager.index_repository()

    assert index.repository_path == repo.resolve()
    assert any(entry.path.name == "app.py" for entry in index.files)
    assert any(entry.language == "python" for entry in index.files)

    file_result = manager.read_file("app.py")
    assert file_result.path.name == "app.py"
    assert file_result.language == "python"
    assert "class DemoService" in file_result.contents

    source_files = manager.list_source_files()
    assert "app.py" in source_files


def test_codebase_manager_detects_symbols_searches_and_summarizes(tmp_path: Path) -> None:
    repo = _create_test_repo(tmp_path / "second")
    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)

    manager = CodebaseManager(workspace_manager=workspace_manager)
    manager.index_repository()

    class_result = manager.find_class("DemoService")
    assert class_result is not None
    assert class_result.name == "DemoService"

    function_result = manager.find_function("helper")
    assert function_result is not None
    assert function_result.name == "helper"

    import_result = manager.find_import("os")
    assert import_result is not None
    assert import_result.name == "os"

    search_result = manager.search("DemoService")
    assert search_result.total > 0
    assert any(item.path.name == "app.py" for item in search_result.results)

    summary = manager.project_summary()
    assert summary.repository == repo.resolve()
    assert "python" in summary.languages
    assert summary.files > 0
    assert summary.classes >= 1
    assert summary.functions >= 1
    assert summary.imports >= 1
    assert summary.routes >= 1


def test_codebase_manager_search_skips_unsupported_files(tmp_path: Path, monkeypatch) -> None:
    repo = _create_test_repo(tmp_path / "search")
    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)

    manager = CodebaseManager(workspace_manager=workspace_manager)
    manager.index_repository()

    unsupported_path = repo / "app.py"

    def raise_for_unsupported(path, repository_path=None):
        if Path(path) == unsupported_path:
            raise UnsupportedFileError(f"Unsupported file type: {path}")
        return original_read(path, repository_path=repository_path)

    original_read = manager.reader.read
    monkeypatch.setattr(manager.reader, "read", raise_for_unsupported)

    search_result = manager.search("Demo")

    assert search_result.total > 0
    assert any(item.path.name == "README.md" for item in search_result.results)


def test_codebase_manager_caches_project_summary_for_repeated_requests(tmp_path: Path, monkeypatch) -> None:
    repo = _create_test_repo(tmp_path / "cached")
    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)

    manager = CodebaseManager(workspace_manager=workspace_manager)
    manager.index_repository()

    framework_calls = 0

    def counting_frameworks(path):
        nonlocal framework_calls
        framework_calls += 1
        return ("fastapi",)

    monkeypatch.setattr(manager, "_detect_frameworks", counting_frameworks)
    monkeypatch.setattr(manager, "_detect_package_managers", lambda path: ("pip",))
    monkeypatch.setattr(manager, "_detect_entry_points", lambda path: ("app.py",))

    first = manager.project_summary()
    second = manager.project_summary()

    assert first.repository == second.repository
    assert framework_calls == 1
