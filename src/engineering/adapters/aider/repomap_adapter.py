from __future__ import annotations

from dataclasses import dataclass

from src.engineering.execution.interfaces import CodebaseManagerPort, WorkspaceManagerPort


@dataclass(slots=True)
class RepoMapEntry:
    path: str
    score: float
    summary: str


class AiderRepoMapAdapter:
    """Generate a lightweight repository map using workspace and codebase ports."""

    def __init__(self, workspace_manager: WorkspaceManagerPort, codebase_manager: CodebaseManagerPort):
        self.workspace_manager = workspace_manager
        self.codebase_manager = codebase_manager
        self._cache: dict[str, list[RepoMapEntry]] = {}

    def build_repository_map(self, workspace_id: str | None = None) -> list[RepoMapEntry]:
        workspace_key = workspace_id or "default"
        if workspace_key in self._cache:
            return self._cache[workspace_key]

        files = self.codebase_manager.list_repository_files(workspace_key)
        entries: list[RepoMapEntry] = []
        for path in files:
            content = ""
            if self.workspace_manager.exists(path):
                content = self.workspace_manager.read_file(path)
            score = self._score_file(path, content)
            summary = self._summarize_file(path, content)
            entries.append(RepoMapEntry(path=path, score=score, summary=summary))

        entries.sort(key=lambda item: item.score, reverse=True)
        self._cache[workspace_key] = entries
        return entries

    def render_repository_map(self, workspace_id: str | None = None) -> str:
        entries = self.build_repository_map(workspace_id)
        if not entries:
            return "No repository files discovered"
        return "\n".join(f"- {entry.path} ({entry.score:.1f}): {entry.summary}" for entry in entries)

    def _score_file(self, path: str, content: str) -> float:
        score = len(path.split("/"))
        if path.endswith((".py", ".ts", ".js", ".tsx", ".jsx")):
            score += 2.0
        if any(token in path.lower() for token in ("readme", "main", "prompt", "coder", "router")):
            score += 1.0
        score += min(len(content.splitlines()), 10) / 10.0
        return score

    def _summarize_file(self, path: str, content: str) -> str:
        if not content:
            return "empty"
        first_line = content.splitlines()[0].strip()
        if first_line:
            return first_line[:80]
        return "content present"
