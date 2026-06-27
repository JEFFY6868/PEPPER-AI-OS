from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ExtractedEntity:
    """A normalized engineering entity extracted from a prompt."""

    value: str
    kind: str
    source: str = "prompt"


@dataclass(frozen=True, slots=True)
class SearchPlan:
    """A repository-search plan for a single entity."""

    entity: ExtractedEntity
    strategy: str
    target: str
