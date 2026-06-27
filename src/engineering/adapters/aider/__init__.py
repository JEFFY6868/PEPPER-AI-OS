"""Aider-compatible engineering adapters for Pepper AI OS."""

from .diff_parser_adapter import AiderDiffParserAdapter
from .patch_apply_adapter import AiderPatchApplyAdapter
from .prompt_adapter import AiderPromptAdapter
from .repomap_adapter import AiderRepoMapAdapter
from .search_replace_adapter import AiderSearchReplaceAdapter

__all__ = [
    "AiderDiffParserAdapter",
    "AiderPatchApplyAdapter",
    "AiderPromptAdapter",
    "AiderRepoMapAdapter",
    "AiderSearchReplaceAdapter",
]
