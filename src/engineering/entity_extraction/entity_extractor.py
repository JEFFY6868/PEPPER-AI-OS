from __future__ import annotations

import re
from typing import Any

from .models import ExtractedEntity, SearchPlan
from .patterns import (
    CAMEL_PATTERN,
    CLASS_PATTERN,
    DIRECTORY_PATTERN,
    FILE_PATTERN,
    FUNCTION_PATTERN,
    KNOWN_CLASS_NAMES,
    KNOWN_DIRECTORIES,
    KNOWN_FILES,
    KNOWN_FRAMEWORKS,
    PASCAL_PATTERN,
    QUOTED_STRING_PATTERN,
    SNAKE_PATTERN,
    UPPER_PATTERN,
    WORD_PATTERN,
)
from .stopwords import STOPWORDS


class EntityExtractor:
    """Extract engineering entities from a prompt using regex and heuristics."""

    def __init__(self) -> None:
        self._entity_cache: dict[tuple[str, int], tuple[ExtractedEntity, ...]] = {}
        self._search_cache: dict[tuple[str, str], SearchPlan] = {}

    def extract_entities(self, text: str, max_entities: int = 5) -> list[ExtractedEntity]:
        entities, _ = self.extract_entities_with_metadata(text, max_entities=max_entities)
        return entities

    def extract_entities_with_metadata(self, text: str, max_entities: int = 5) -> tuple[list[ExtractedEntity], list[str]]:
        if not text:
            return [], []

        key = (text.strip().lower(), max_entities)
        if key in self._entity_cache:
            cached_entities = self._entity_cache[key]
            return list(cached_entities), []

        entities: list[ExtractedEntity] = []
        skipped_tokens: list[str] = []
        seen: set[tuple[str, str]] = set()
        quoted_spans: list[tuple[int, int]] = []

        for match in QUOTED_STRING_PATTERN.finditer(text):
            value = match.group(1).strip()
            quoted_spans.append((match.start(), match.end()))
            if not value:
                continue
            entity = ExtractedEntity(value=value, kind="literal_string", source="quoted")
            self._add_entity(entity, entities, seen)
            if len(entities) >= max_entities:
                break

        if len(entities) < max_entities:
            for match in WORD_PATTERN.finditer(text):
                token = match.group(0)
                candidate = token.strip().strip("'\".,;:()[]{}")
                if not candidate:
                    continue
                if any(start <= match.start() < end for start, end in quoted_spans):
                    continue
                lowered = candidate.lower()
                if lowered in STOPWORDS:
                    skipped_tokens.append(candidate)
                    continue
                if re.fullmatch(r"\d+", candidate):
                    skipped_tokens.append(candidate)
                    continue

                kind = self._classify_token(candidate)
                if kind is None:
                    skipped_tokens.append(candidate)
                    continue

                entity = ExtractedEntity(value=candidate, kind=kind, source="prompt")
                self._add_entity(entity, entities, seen)
                if len(entities) >= max_entities:
                    break

        if len(entities) < max_entities:
            for match in FUNCTION_PATTERN.finditer(text):
                candidate = match.group(1).strip()
                if not candidate:
                    continue
                lowered = candidate.lower()
                if lowered in STOPWORDS:
                    skipped_tokens.append(candidate)
                    continue
                entity = ExtractedEntity(value=candidate, kind="function", source="prompt")
                self._add_entity(entity, entities, seen)
                if len(entities) >= max_entities:
                    break

        self._entity_cache[key] = tuple(entities)
        return list(entities), skipped_tokens

    def search_plan(self, entity: ExtractedEntity) -> SearchPlan:
        cache_key = (entity.kind, entity.value.lower())
        if cache_key in self._search_cache:
            return self._search_cache[cache_key]

        strategy = self._strategy_for(entity)
        plan = SearchPlan(entity=entity, strategy=strategy, target=entity.value)
        self._search_cache[cache_key] = plan
        return plan

    def _classify_token(self, token: str) -> str | None:
        normalized = token.strip()
        if not normalized:
            return None

        lowered = normalized.lower()
        if lowered in KNOWN_FRAMEWORKS or lowered in {"fastapi", "next.js", "pytest", "docker", "git", "openai", "nvidia", "ollama", "llama"}:
            return "framework"

        if normalized in KNOWN_CLASS_NAMES:
            return "class"

        if normalized in KNOWN_FILES:
            return "file"

        if normalized in KNOWN_DIRECTORIES or normalized.startswith("src/") or normalized.startswith("routes") or normalized.startswith("engineering"):
            return "directory"

        if FILE_PATTERN.search(normalized):
            return "file"

        if DIRECTORY_PATTERN.search(normalized):
            return "directory"

        if QUOTED_STRING_PATTERN.search(normalized):
            return "literal_string"

        if FUNCTION_PATTERN.search(f"{normalized}("):
            return "function"

        if CLASS_PATTERN.fullmatch(normalized):
            return "class"

        if PASCAL_PATTERN.fullmatch(normalized) or CAMEL_PATTERN.fullmatch(normalized):
            return "class"

        if SNAKE_PATTERN.fullmatch(normalized):
            return "identifier"

        if UPPER_PATTERN.fullmatch(normalized):
            return "constant"

        if normalized.endswith(".py") or normalized.endswith(".md"):
            return "file"

        if "/" in normalized:
            return "directory"

        return None

    def _strategy_for(self, entity: ExtractedEntity) -> str:
        mapping = {
            "class": "find_class",
            "function": "find_function",
            "file": "find_file",
            "directory": "find_directory",
            "literal_string": "literal_search",
            "framework": "repo_summary",
            "api_name": "repo_summary",
            "identifier": "find_reference",
            "constant": "find_reference",
        }
        return mapping.get(entity.kind, "find_reference")

    def _add_entity(self, entity: ExtractedEntity, entities: list[ExtractedEntity], seen: set[tuple[str, str]]) -> None:
        key = (entity.kind, entity.value.lower())
        if key in seen:
            return
        seen.add(key)
        entities.append(entity)
