from __future__ import annotations

import subprocess
from pathlib import Path

from src.workspace import WorkspaceManager


def _write_file(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _create_test_repo(root: Path) -> Path:
    repo = root / "demo"
    _write_file(repo / "README.md", "# Demo Project\n")
    _write_file(repo / "app.py", "print('hello')\n")
    _write_file(repo / "requirements.txt", "pytest\n")
    _write_file(repo / "tests" / "test_app.py", "def test_ok():\n    assert True\n")

    subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
    return repo


def test_workspace_manager_tracks_active_workspace_and_summary(tmp_path: Path) -> None:
    repo = _create_test_repo(tmp_path)
    manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")

    workspace = manager.open_workspace(repo)

    assert workspace.path == repo.resolve()
    assert manager.get_active_workspace() is not None
    assert manager.get_active_workspace().path == repo.resolve()
    assert len(manager.list_known_workspaces()) == 1

    summary = manager.get_workspace_summary(repo)
    assert summary.workspace_path == repo.resolve()
    assert summary.repository_name == "demo"
    assert "python" in summary.languages
    assert summary.package_manager == "pip"
    assert summary.project_structure


def test_workspace_manager_can_switch_and_close(tmp_path: Path) -> None:
    repo_one = _create_test_repo(tmp_path / "one")
    repo_two = _create_test_repo(tmp_path / "two")
    manager = WorkspaceManager(storage_path=tmp_path / "workspace_state.json")

    manager.open_workspace(repo_one)
    manager.switch_workspace(repo_two)

    assert manager.get_active_workspace() is not None
    assert manager.get_active_workspace().path == repo_two.resolve()

    manager.close_workspace(repo_two)
    assert manager.get_active_workspace() is None
