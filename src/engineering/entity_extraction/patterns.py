import re

CLASS_PATTERN = re.compile(r"\b([A-Z][A-Za-z0-9_]+)\b")
FUNCTION_PATTERN = re.compile(r"\b([a-z_][a-zA-Z0-9_]*)\s*\(")
SNAKE_PATTERN = re.compile(r"^[a-z][a-z0-9_]*$")
CAMEL_PATTERN = re.compile(r"^[a-z]+(?:[A-Z][a-z0-9]+)+$")
PASCAL_PATTERN = re.compile(r"^[A-Z][A-Za-z0-9]+$")
UPPER_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]+$")
FILE_PATTERN = re.compile(r"(^|[./\\-])[A-Za-z0-9_.-]+\.(py|js|ts|md|json|html|txt|yml|yaml|toml|ini|cfg)$")
DIRECTORY_PATTERN = re.compile(r"(^|[./\\-])[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)+")
QUOTED_STRING_PATTERN = re.compile(r'"([^"]+)"')
WORD_PATTERN = re.compile(r"[A-Za-z0-9_.:/\\-]+")

KNOWN_CLASS_NAMES = {
    "WorkspaceManager",
    "CodebaseManager",
    "PlanningEngine",
    "ExecutionEngine",
    "ChatHelper",
    "RepositoryInspector",
}
KNOWN_FILES = {"chat_helpers.py", "manager.py", "README.md"}
KNOWN_DIRECTORIES = {"src/workspace", "routes", "engineering", "src"}
KNOWN_FRAMEWORKS = {
    "fastapi",
    "next",
    "next.js",
    "pytest",
    "docker",
    "git",
    "openai",
    "nvidia",
    "ollama",
    "llama",
}
