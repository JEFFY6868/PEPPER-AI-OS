from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from src.codebase import CodebaseManager
from src.workspace import WorkspaceManager
from routes.chat_helpers import build_workspace_context_messages


def _write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_build_workspace_context_messages_uses_codebase_manager_for_class_queries(tmp_path: Path) -> None:
    repo = tmp_path / "demo"
    _write_file(
        repo / "src" / "workspace" / "manager.py",
        """class WorkspaceManager:\n    \"\"\"Workspace manager.\"\"\"\n\n    def __init__(self) -> None:\n        self.ready = True\n""",
    )
    _write_file(repo / "app.py", "print('hello')\n")
    _write_file(repo / "README.md", "# Demo\n")

    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)
    codebase_manager = CodebaseManager(workspace_manager=workspace_manager)
    codebase_manager.index_repository()

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                workspace_manager=workspace_manager,
                codebase_manager=codebase_manager,
            )
        )
    )

    messages = build_workspace_context_messages(request, "Where is WorkspaceManager implemented?")
    assert messages
    content = "\n".join(message["content"] for message in messages)
    assert "WorkspaceManager" in content
    assert "src/workspace/manager.py" in content


def test_build_workspace_context_messages_uses_codebase_manager_for_architecture_queries(tmp_path: Path) -> None:
    repo = tmp_path / "arch"
    _write_file(repo / "app.py", "print('hello')\n")
    _write_file(repo / "README.md", "# Demo\n")

    workspace_manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")
    workspace_manager.open_workspace(repo)
    codebase_manager = CodebaseManager(workspace_manager=workspace_manager)
    codebase_manager.index_repository()

    request = SimpleNamespace(
        app=SimpleNamespace(
            state=SimpleNamespace(
                workspace_manager=workspace_manager,
                codebase_manager=codebase_manager,
            )
        )
    )

    messages = build_workspace_context_messages(request, "Describe the repository architecture.")
    assert messages
    content = "\n".join(message["content"] for message in messages)
    assert "Repository Summary" in content
    assert "app.py" in content
