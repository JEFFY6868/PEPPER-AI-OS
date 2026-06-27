from __future__ import annotations

from src.engineering.execution.interfaces import PromptBuilderPort


class AiderPromptAdapter:
    """Adapt Aider-style edit guidance into Pepper prompt fragments."""

    def __init__(self, prompt_builder: PromptBuilderPort | None = None):
        self.prompt_builder = prompt_builder

    def build_edit_prompt(self, request: str, repo_map: str | None = None, diff: str | None = None) -> str:
        fragments = [f"User request: {request}"]
        if repo_map:
            fragments.append(f"Repository map:\n{repo_map}")
        if diff:
            fragments.append(f"Proposed diff:\n{diff}")
        prompt = "\n\n".join(fragments)
        if self.prompt_builder is not None:
            self.prompt_builder.add_fragment(prompt, role="system")
        return prompt
