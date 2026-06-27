from __future__ import annotations

from src.engineering.entity_extraction.entity_extractor import EntityExtractor


def test_extracts_literal_strings_and_identifiers():
    extractor = EntityExtractor()

    entities = extractor.extract_entities('Rename every occurrence of "Odysseus" to "Pepper AI OS"')

    assert [entity.value for entity in entities] == ["Odysseus", "Pepper AI OS"]
    assert [entity.kind for entity in entities] == ["literal_string", "literal_string"]


def test_extracts_class_and_function_entities():
    extractor = EntityExtractor()

    entities = extractor.extract_entities('Where is WorkspaceManager implemented? How does build_chat_context work?')

    values = [entity.value for entity in entities]
    kinds = [entity.kind for entity in entities]

    assert "WorkspaceManager" in values
    assert "build_chat_context" in values
    assert "class" in kinds
    assert "function" in kinds


def test_limits_entities_per_request():
    extractor = EntityExtractor()

    entities = extractor.extract_entities('FastAPI Next.js Docker Git OpenAI NVIDIA Ollama Llama', max_entities=5)

    assert len(entities) == 5
