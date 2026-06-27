# Planning Engine Subsystem

## Overview

The Planning Engine is a Pepper AI OS subsystem that converts software engineering requests into structured implementation plans before code is written. It acts as a bridge between user intent and code execution, analyzing requests and estimating impact without making any modifications.

**Key Principle**: The Planning Engine never directly inspects repositories. All repository information flows through the existing `CodebaseManager` and `WorkspaceManager` subsystems.

## Architecture

### Module Structure

```
src/planner/
├── __init__.py          # Public API exports
├── manager.py           # PlanningEngine orchestrator
├── analyzer.py          # Request analysis and contextualization
├── dependency.py        # Dependency detection and tracking
├── impact.py            # Impact estimation
├── planner.py           # Plan builder and composition
├── validator.py         # Plan validation
├── models.py            # Data models
└── exceptions.py        # Exception hierarchy
```

### Component Responsibilities

| Component | Responsibility |
|-----------|-----------------|
| `RequestAnalyzer` | Turn user requests into repository-aware analysis |
| `DependencyAnalyzer` | Extract import dependencies and internal relationships |
| `ImpactAnalyzer` | Estimate files, classes, functions, and config changes |
| `PlanBuilder` | Compose analysis into structured implementation plans |
| `PlanValidator` | Verify plan validity and consistency |
| `PlanningEngine` | Central orchestrator and public API |

## Integration Points

### WorkspaceManager Integration

The Planning Engine relies on `WorkspaceManager` to:

1. **Provide workspace context**: Active workspace paths and repository roots
2. **Enable path resolution**: Convert relative paths to absolute paths
3. **Track workspace state**: Maintain knowledge of which workspace is active

**Call Flow**:
```
PlanningEngine
  └─ RequestAnalyzer.analyze()
       └─ workspace_manager.get_active_workspace()
            └─ Returns: WorkspaceRecord
```

### CodebaseManager Integration

The Planning Engine relies on `CodebaseManager` for all repository understanding:

1. **Repository indexing**: `index_repository()` builds symbol index
2. **Symbol lookup**: `find_class()`, `find_function()`, `find_method()`
3. **File search**: `search()` for text and filename matching
4. **File reading**: `read_file()` for dependency extraction
5. **Project summaries**: `project_summary()` for high-level context

**Call Flow**:
```
PlanningEngine
  ├─ RequestAnalyzer.analyze()
  │    └─ codebase_manager.index_repository()
  │    └─ codebase_manager.search()
  │    └─ codebase_manager.find_class()
  │    └─ codebase_manager.find_function()
  │
  ├─ DependencyAnalyzer.analyze()
  │    └─ codebase_manager.read_file()
  │    └─ (Extract imports via AST analysis)
  │
  └─ ImpactAnalyzer.analyze()
       └─ (Estimate from analysis results)
```

## Public API

### `PlanningEngine` Class

#### Methods

##### `analyze_request(request: str, repository_path: Optional[Path | str] = None) -> RequestAnalysis`

Understand and contextualize a software engineering request.

**Example**:
```python
analysis = engine.analyze_request("Add voice support")
print(analysis.goal)                    # "Add voice support"
print(analysis.relevant_files)          # ["src/voice.py", "routes/audio_routes.py", ...]
print(analysis.relevant_classes)        # ["VoiceHandler", "AudioProcessor", ...]
```

##### `find_dependencies(request: str, repository_path: Optional[Path | str] = None) -> list[DependencyInfo]`

Identify all dependencies for a requested change.

**Example**:
```python
deps = engine.find_dependencies("Rename Odysseus to Pepper")
for dep in deps:
    print(f"[{dep.kind}] {dep.target}: {dep.details}")
```

##### `find_affected_files(request: str, repository_path: Optional[Path | str] = None) -> list[str]`

List files that would be affected by the requested change.

**Example**:
```python
files = engine.find_affected_files("Add voice support")
# ["src/voice.py", "routes/chat_routes.py", "tests/test_voice.py", ...]
```

##### `estimate_complexity(request: str, repository_path: Optional[Path | str] = None) -> str`

Estimate implementation complexity: "low", "medium", or "high".

**Example**:
```python
complexity = engine.estimate_complexity("Add voice support")
# "high" (affects multiple systems)
```

##### `create_plan(request: str, repository_path: Optional[Path | str] = None) -> PlanningPlan`

Generate a complete, structured implementation plan.

**Example**:
```python
plan = engine.create_plan("Add voice support")
print(f"Goal: {plan.goal}")
print(f"Files to modify: {len(plan.relevant_files)}")
print(f"Steps: {len(plan.implementation_steps)}")
for i, step in enumerate(plan.implementation_steps, 1):
    print(f"  {i}. {step}")
```

##### `validate_plan(plan: PlanningPlan, repository_path: Optional[Path | str] = None) -> list[str]`

Check plan validity before execution. Returns list of issues (empty if valid).

**Example**:
```python
issues = engine.validate_plan(plan)
if issues:
    for issue in issues:
        print(f"❌ {issue}")
else:
    print("✅ Plan is valid")
```

##### `export_plan(plan: PlanningPlan, format: str = "json") -> str`

Export a plan in JSON or text format.

**Example**:
```python
# Export as JSON
json_output = engine.export_plan(plan, format="json")

# Export as human-readable text
text_output = engine.export_plan(plan, format="text")
print(text_output)
```

## Data Models

### `RequestAnalysis`

Represents the analyzed user request with repository context.

```python
@dataclass
class RequestAnalysis:
    request: str                    # Original user request
    goal: str                       # Extracted goal
    summary: str                    # Summary of analysis
    repository: Optional[Path]      # Repository path
    workspace: Optional[Path]       # Workspace path
    relevant_files: list[str]       # Files that will be affected
    relevant_classes: list[str]     # Classes that will be modified
    relevant_functions: list[str]   # Functions that will be affected
    complexity_hint: str            # "low" | "medium" | "high"
```

### `DependencyInfo`

Represents a detected dependency.

```python
@dataclass
class DependencyInfo:
    kind: str       # "import" | "internal" | "package" | "framework"
    name: str       # Human-readable name
    target: str     # Module/package path
    details: str    # Additional context
```

### `ImpactAnalysis`

Estimated impact of the proposed change.

```python
@dataclass
class ImpactAnalysis:
    files_affected: list[str]           # Files to modify
    classes_affected: list[str]         # Classes to update
    functions_affected: list[str]       # Functions to change
    configuration_changes: list[str]    # Config updates needed
    database_changes: list[str]         # Schema migrations
    api_changes: list[str]              # API contract changes
    frontend_changes: list[str]         # UI/UX updates
    testing_impact: list[str]           # Test coverage changes
    breaking_changes: list[str]         # Backward compatibility issues
```

### `PlanningPlan`

The complete implementation plan, ready for execution subsystems.

```python
@dataclass
class PlanningPlan:
    goal: str                               # Implementation goal
    summary: str                            # Plan summary
    repository: Optional[Path]              # Target repository
    workspace: Optional[Path]               # Target workspace
    relevant_files: list[str]               # Files to modify
    relevant_classes: list[str]             # Classes to update
    relevant_functions: list[str]           # Functions to change
    dependencies: list[DependencyInfo]      # Required dependencies
    risks: list[str]                        # Risk assessment
    proposed_changes: list[str]             # What will be changed
    suggested_tests: list[str]              # Tests to add
    estimated_complexity: str               # Complexity level
    implementation_steps: list[str]         # Ordered implementation steps
    referenced_classes: list[str]           # Classes referenced in plan
```

## Usage Example

### Complete Workflow

```python
from src.workspace import WorkspaceManager
from src.codebase import CodebaseManager
from src.planner import PlanningEngine

# Initialize subsystems
workspace_manager = WorkspaceManager()
codebase_manager = CodebaseManager(workspace_manager)
planning_engine = PlanningEngine(workspace_manager, codebase_manager)

# Open workspace
workspace = workspace_manager.open_workspace("/path/to/repo")
print(f"Active workspace: {workspace.name}")

# Analyze a request
request = "Add voice support"
analysis = planning_engine.analyze_request(request)
print(f"\nRequest Analysis:")
print(f"  Goal: {analysis.goal}")
print(f"  Complexity: {analysis.complexity_hint}")
print(f"  Affected files: {len(analysis.relevant_files)}")

# Identify dependencies
dependencies = planning_engine.find_dependencies(request)
print(f"\nDependencies ({len(dependencies)}):")
for dep in dependencies:
    print(f"  - [{dep.kind}] {dep.target}")

# Create implementation plan
plan = planning_engine.create_plan(request)
print(f"\nImplementation Plan:")
print(f"  Goal: {plan.goal}")
print(f"  Estimated Complexity: {plan.estimated_complexity}")
print(f"  Files to modify: {len(plan.relevant_files)}")
print(f"  Risks ({len(plan.risks)}):")
for risk in plan.risks:
    print(f"    - {risk}")

# Validate plan
issues = planning_engine.validate_plan(plan)
if issues:
    print(f"\n⚠️ Validation Issues:")
    for issue in issues:
        print(f"  - {issue}")
else:
    print(f"\n✅ Plan is valid")

# Export for downstream systems
json_plan = planning_engine.export_plan(plan, format="json")
text_plan = planning_engine.export_plan(plan, format="text")
```

## Future Compatibility

The Planning Engine is designed for consumption by future subsystems:

### Code Editing Engine

The `PlanningPlan` data structure provides:
- Exact list of files to modify
- Classes and functions to update
- Proposed changes for guidance
- Implementation steps for ordering

### Test Runner

Integration points:
- `suggested_tests` - what tests to add
- `referenced_classes` - what to test
- `implementation_steps` - verify each step

### Git Manager

Integration points:
- `repository` path for git operations
- `proposed_changes` for commit messages
- `relevant_files` for staging

### Autonomous Agent

The complete `PlanningPlan` provides:
- Structured task breakdown
- Dependency ordering
- Risk assessment
- Complexity estimation

## Extension Points

### Custom Analyzers

Extend request analysis by subclassing `RequestAnalyzer`:

```python
class CustomAnalyzer(RequestAnalyzer):
    def analyze(self, request: str, repository_path: Optional[Path | str] = None) -> RequestAnalysis:
        analysis = super().analyze(request, repository_path)
        # Custom logic here
        return analysis
```

### Custom Validators

Extend validation by subclassing `PlanValidator`:

```python
class StrictValidator(PlanValidator):
    def validate(self, plan: PlanningPlan, repository_path: Optional[Path | str] = None) -> list[str]:
        issues = super().validate(plan, repository_path)
        # Additional validation rules
        return issues
```

### Custom Plan Builders

Extend plan composition by subclassing `PlanBuilder`:

```python
class DetailedPlanBuilder(PlanBuilder):
    def build(self, request: str, repository_path: Optional[Path | str] = None) -> PlanningPlan:
        plan = super().build(request, repository_path)
        # Add more detailed steps
        return plan
```

## Testing

The Planning Engine includes comprehensive test coverage:

- `test_request_analysis_identifies_target_modules_and_symbols`
- `test_dependency_analysis_detects_imports_and_internal_relationships`
- `test_impact_analysis_estimates_files_and_changes`
- `test_plan_generation_includes_required_sections`
- `test_validation_reports_missing_workspace_and_classes`

Run tests:
```bash
pytest tests/test_planner.py -v
```

## Design Principles

1. **No Direct Repository Inspection**: Always use `CodebaseManager`
2. **Workspace-Aware**: Operates within active workspace context
3. **Non-Destructive**: Planning only, no file modifications
4. **Structured Output**: All plans follow consistent schema
5. **Modular Components**: Each component has a single responsibility
6. **Type-Safe**: Full type hints on all public APIs
7. **Testable**: Designed for unit testing with fake dependencies

## Error Handling

The Planning Engine defines custom exceptions:

- `PlanningError`: Base exception
- `WorkspaceContextError`: No active workspace
- `RepositoryContextError`: Repository not available
- `PlanningValidationError`: Plan validation failed

Example:
```python
from src.planner import PlanningEngine, WorkspaceContextError

try:
    plan = engine.create_plan("Add feature")
except WorkspaceContextError as e:
    print(f"No workspace: {e}")
except Exception as e:
    print(f"Planning failed: {e}")
```

## Performance Considerations

- Repository indexing is cached by `CodebaseManager`
- Symbol lookup is O(1) via index
- File searches use efficient filtering
- Plans are generated on-demand (no background indexing)

## Consistency with Pepper Architecture

The Planning Engine follows Pepper's established patterns:

- **Manager Pattern**: Central `PlanningEngine` orchestrates subsystems
- **Dependency Injection**: Requires `WorkspaceManager` and `CodebaseManager`
- **Data Models**: Structured dataclasses for all outputs
- **Exception Hierarchy**: Custom exceptions for error handling
- **Type Hints**: Full type annotations on public APIs
- **Modular Structure**: Separate files for each responsibility
- **No Side Effects**: Planning is read-only, non-destructive
