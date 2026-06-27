from types import SimpleNamespace

from routes.chat_helpers import build_workspace_context_messages


class DummyWorkspaceManager:
    def __init__(self, active=None, summary=None, inspection=None):
        self._active = active
        self._summary = summary
        self._inspection = inspection
        self.inspector = SimpleNamespace(inspect=lambda path: inspection)

    def get_active_workspace(self):
        return self._active

    def get_workspace_summary(self, path=None):
        return self._summary


def test_build_workspace_context_messages_includes_active_workspace_summary():
    summary = SimpleNamespace(
        workspace_path="/tmp/demo",
        repository_name="demo",
        languages=("python",),
        frameworks=("fastapi",),
        package_manager="pip",
        git_status="clean",
        current_branch="main",
        project_structure=("src", "tests"),
        readiness_state="ready",
    )
    inspection = SimpleNamespace(
        root="/tmp/demo",
        package_managers=("pip",),
        build_systems=("setuptools",),
        test_frameworks=("pytest",),
        source_directories=("src",),
        languages=("python",),
        frameworks=("fastapi",),
    )
    active = SimpleNamespace(path="/tmp/demo", repository_root="/tmp/demo")
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(workspace_manager=DummyWorkspaceManager(active=active, summary=summary, inspection=inspection)))
    )

    messages = build_workspace_context_messages(request, "Can you explain the architecture of this repo?")

    assert messages
    assert messages[0]["role"] == "system"
    assert "Repository Name: demo" in messages[0]["content"]
    assert "Workspace Path: /tmp/demo" in messages[0]["content"]
    assert "Current Branch: main" in messages[0]["content"]
    assert "Build Systems: setuptools" in messages[0]["content"]
    assert "Important Source Directories: src" in messages[0]["content"]
    assert "Use only the supplied repository information" in messages[0]["content"]


def test_build_workspace_context_messages_requests_workspace_when_none_is_active():
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(workspace_manager=DummyWorkspaceManager(active=None, summary=None)))
    )

    messages = build_workspace_context_messages(request, "Please debug this error in the codebase")

    assert messages
    assert messages[0]["role"] == "system"
    assert "No workspace is currently active" in messages[0]["content"]
    assert "open a workspace" in messages[0]["content"]
