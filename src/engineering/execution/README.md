# Execution Engine

## Architecture

The execution engine is a thin orchestration layer for Pepper AI OS. It coordinates the existing workspace, codebase, planning, adapter, and LLM subsystems without replacing them.

## Execution flow

1. PlanningEngine supplies an implementation plan.
2. RepoMapAdapter builds repository context.
3. PromptAdapter builds edit-oriented prompt fragments.
4. The LLM produces an edit payload.
5. DiffEngine parses the payload into structured edit actions.
6. Validator checks safety rules.
7. PatchEngine applies validated edits through WorkspaceManager.

## Safety guarantees

- No direct file writes are performed by the execution engine.
- WorkspaceManager is the only write path.
- CodebaseManager remains the repository discovery source.
- Invalid paths, malformed patches, duplicate edits, and conflicting edits are rejected.
- Path traversal and edits outside the active workspace are blocked.

## Responsibilities

- ExecutionManager: high-level orchestration entry point.
- EditEngine: prepares repository-aware edit requests.
- DiffEngine: parses diffs into structured actions.
- Validator: checks path safety and patch semantics.
- PatchEngine: applies validated actions through the adapter layer.
- ExecutionRunner: coordinates the end-to-end flow.

## Future extension

The current implementation is intentionally non-autonomous. Future work can extend it with richer planning-to-edit heuristics while preserving the same safety boundaries.
