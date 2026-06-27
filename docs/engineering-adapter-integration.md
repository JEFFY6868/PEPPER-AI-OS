# Engineering adapter integration

## Summary

Pepper AI OS now includes a lightweight engineering adapter layer under src/engineering that reuses selected Aider-inspired capabilities without replacing Pepper's existing orchestration components.

## Key design points

- Pepper remains the orchestrator.
- WorkspaceManager remains the write path for file changes.
- CodebaseManager remains the repository discovery source.
- PlanningEngine remains responsible for planning and request analysis.
- The adapter layer is isolated under src/engineering and does not modify the existing workspace, codebase, planner, or route subsystems directly.

## Adapter components

- AiderRepoMapAdapter: builds repository maps from Pepper-managed repository information and caches them per workspace.
- AiderDiffParserAdapter: parses unified diffs and patch-style edits into structured edit actions.
- AiderPatchApplyAdapter: applies validated edit actions through WorkspaceManager write delegation.
- AiderSearchReplaceAdapter: provides fallback matching for simple search-and-replace patterns using Pepper-managed content.
- AiderPromptAdapter: converts edit-oriented requests into Pepper-compatible prompt fragments.

## Execution interfaces

The execution layer defines abstract interfaces for:

- EditEngine
- PatchEngine
- ValidationEngine

These interfaces are intentionally non-autonomous and only describe the execution contract for future integration work.

## Validation

The adapter layer is covered by tests under tests/engineering/test_aider_adapters.py.
