from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Protocol, Sequence


@dataclass(slots=True)
class EditAction:
    path: str
    before_text: str | None = None
    after_text: str | None = None
    replacement: str | None = None
    kind: str = "update"


@dataclass(slots=True)
class ValidationIssue:
    path: str
    message: str
    severity: str = "error"


@dataclass(slots=True)
class ExecutionRequest:
    workspace_id: str
    instructions: str
    actions: list[EditAction] = field(default_factory=list)


@dataclass(slots=True)
class ExecutionResult:
    workspace_id: str
    applied: list[EditAction] = field(default_factory=list)
    issues: list[ValidationIssue] = field(default_factory=list)
    message: str = ""


class WorkspaceManagerPort(Protocol):
    def read_file(self, path: str) -> str:
        ...

    def write_file(self, path: str, content: str) -> None:
        ...

    def exists(self, path: str) -> bool:
        ...

    def list_files(self, root: str | None = None) -> list[str]:
        ...


class CodebaseManagerPort(Protocol):
    def list_repository_files(self, workspace_id: str | None = None) -> list[str]:
        ...

    def get_repository_root(self, workspace_id: str | None = None) -> str:
        ...


class PromptBuilderPort(Protocol):
    def add_fragment(self, fragment: str, role: str = "system") -> None:
        ...

    def build(self) -> str:
        ...


class EditEngine(ABC):
    @abstractmethod
    def execute(self, request: ExecutionRequest) -> ExecutionResult:
        ...


class PatchEngine(ABC):
    @abstractmethod
    def apply(self, actions: Sequence[EditAction], workspace_id: str | None = None) -> ExecutionResult:
        ...


class ValidationEngine(ABC):
    @abstractmethod
    def validate(self, actions: Sequence[EditAction]) -> list[ValidationIssue]:
        ...
