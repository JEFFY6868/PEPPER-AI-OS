from __future__ import annotations

from src.engineering.adapters.aider.diff_parser_adapter import AiderDiffParserAdapter

from .models import EditAction


class DiffEngine:
    """Parse LLM-produced diffs into structured edit actions."""

    def __init__(self, parser: AiderDiffParserAdapter | None = None) -> None:
        self.parser = parser or AiderDiffParserAdapter()

    def parse(self, diff_text: str, workspace_id: str | None = None) -> list[EditAction]:
        if not diff_text:
            return []
        if "*** Begin Patch" in diff_text:
            return self.parser.parse_patch(diff_text, workspace_id)
        return self.parser.parse_unified_diff(diff_text, workspace_id)
