from __future__ import annotations

import re

from src.engineering.execution.interfaces import EditAction, WorkspaceManagerPort


class AiderSearchReplaceAdapter:
    """Perform a resilient search-and-replace with a simple fuzzy fallback."""

    def __init__(self, workspace_manager: WorkspaceManagerPort):
        self.workspace_manager = workspace_manager

    def search_and_replace(self, path: str, search_text: str, replace_text: str, workspace_id: str | None = None) -> EditAction | None:
        if not self.workspace_manager.exists(path):
            return None

        content = self.workspace_manager.read_file(path)
        if search_text in content:
            updated = content.replace(search_text, replace_text)
            return EditAction(path=path, before_text=content, after_text=updated, replacement=replace_text, kind="update")

        tokens = [re.escape(token) for token in re.split(r"\s+", search_text.strip()) if token]
        pattern = re.compile(r"\s+".join(tokens), re.IGNORECASE)
        match = pattern.search(content)
        if match is None:
            return None

        updated = content[: match.start()] + replace_text + content[match.end() :]
        return EditAction(path=path, before_text=content, after_text=updated, replacement=replace_text, kind="update")
