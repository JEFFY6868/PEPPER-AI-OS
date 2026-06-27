# Planning Engine Subsystem

The Planning Engine converts software engineering requests into structured implementation plans without modifying any code. It analyzes repository context, identifies dependencies, estimates impact, and produces ordered implementation steps.

## Quick Start

```python
from src.workspace import WorkspaceManager
from src.codebase import CodebaseManager
from src.planner import PlanningEngine

# Initialize
workspace_mgr = WorkspaceManager()
codebase_mgr = CodebaseManager(workspace_mgr)
planner = PlanningEngine(workspace_mgr, codebase_mgr)

# Create plan
plan = planner.create_plan("Add voice support")

# Access plan details
print(f"Goal: {plan.goal}")
print(f"Complexity: {plan.estimated_complexity}")
print(f"Steps: {len(plan.implementation_steps)}")
print(f"Risks: {plan.risks}")
```

## File Structure

```
src/planner/
├── __init__.py          # Public API exports
├── manager.py           # PlanningEngine orchestrator
├── analyzer.py          # RequestAnalyzer - request contextualization
├── dependency.py        # DependencyAnalyzer - import and relationship detection
├── impact.py            # ImpactAnalyzer - blast radius estimation
├── planner.py           # PlanBuilder - plan composition
├── validator.py         # PlanValidator - consistency checking
├── models.py            # Data models for all outputs
├── exceptions.py        # Custom exception hierarchy
└── examples.py          # Integration examples
```

## Architecture

### Core Components

| Component | Purpose |
|-----------|---------|
| **PlanningEngine** | Central orchestrator, public API entry point |
| **RequestAnalyzer** | Understand requests using codebase context |
| **DependencyAnalyzer** | Extract and track dependencies |
| **ImpactAnalyzer** | Estimate affected files, classes, configs |
| **PlanBuilder** | Compose components into actionable plans |
| **PlanValidator** | Verify plan validity before execution |

### Integration Architecture

```
User Request
    ↓
PlanningEngine.create_plan()
    ├─→ RequestAnalyzer.analyze() 
    │    └─→ CodebaseManager.index_repository()
    │    └─→ CodebaseManager.find_class/function()
    │
    ├─→ DependencyAnalyzer.analyze()
    │    └─→ CodebaseManager.read_file()
    │    └─→ Extract imports via AST
    │
    ├─→ ImpactAnalyzer.analyze()
    │    └─→ Estimate from analysis
    │
    └─→ PlanBuilder.build()
         └─→ Compose into PlanningPlan
             └─→ Return to caller
```

## Public API

### Main Class: `PlanningEngine`

#### Methods

**`analyze_request(request: str, repository_path: Optional[Path | str] = None) -> RequestAnalysis`**

Analyze a request and extract repository-aware context.

```python
analysis = planner.analyze_request("Add voice support")
# Returns: RequestAnalysis with goal, files, classes, functions
```

**`find_dependencies(request: str, repository_path: Optional[Path | str] = None) -> list[DependencyInfo]`**

Identify all dependencies for a change.

```python
deps = planner.find_dependencies("Refactor auth")
for dep in deps:
    print(f"{dep.target}: {dep.details}")
```

**`find_affected_files(request: str, repository_path: Optional[Path | str] = None) -> list[str]`**

Get list of files that will be affected.

```python
files = planner.find_affected_files("Add voice support")
# ["src/voice.py", "routes/audio_routes.py", ...]
```

**`estimate_complexity(request: str, repository_path: Optional[Path | str] = None) -> str`**

Estimate complexity: "low", "medium", or "high".

```python
complexity = planner.estimate_complexity("Add logging")
# "low"
```

**`create_plan(request: str, repository_path: Optional[Path | str] = None) -> PlanningPlan`**

Generate complete implementation plan.

```python
plan = planner.create_plan("Rename Odysseus to Pepper")
# Returns: PlanningPlan with all fields populated
```

**`validate_plan(plan: PlanningPlan, repository_path: Optional[Path | str] = None) -> list[str]`**

Validate plan consistency. Returns list of issues (empty if valid).

```python
issues = planner.validate_plan(plan)
if not issues:
    print("✅ Plan is valid")
```

**`export_plan(plan: PlanningPlan, format: str = "json") -> str`**

Export plan as JSON or human-readable text.

```python
json_str = planner.export_plan(plan, format="json")
text_str = planner.export_plan(plan, format="text")
```

## Data Models

### `PlanningPlan`

The complete output plan with all required sections:

```python
@dataclass
class PlanningPlan:
    goal: str                               # What needs to be done
    summary: str                            # Plan overview
    repository: Optional[Path]              # Target repo
    workspace: Optional[Path]               # Target workspace
    relevant_files: list[str]               # Files to modify
    relevant_classes: list[str]             # Classes to update
    relevant_functions: list[str]           # Functions to change
    dependencies: list[DependencyInfo]      # External/internal deps
    risks: list[str]                        # Risk assessment
    proposed_changes: list[str]             # What will change
    suggested_tests: list[str]              # Tests to add
    estimated_complexity: str               # "low" | "medium" | "high"
    implementation_steps: list[str]         # Ordered steps
    referenced_classes: list[str]           # Classes mentioned
```

### `RequestAnalysis`

Result of analyzing a user request:

```python
@dataclass
class RequestAnalysis:
    request: str                    # Original request
    goal: str                       # Extracted goal
    summary: str                    # Analysis summary
    repository: Optional[Path]      # Repository path
    workspace: Optional[Path]       # Workspace path
    relevant_files: list[str]       # Affected files
    relevant_classes: list[str]     # Affected classes
    relevant_functions: list[str]   # Affected functions
    complexity_hint: str            # Complexity estimate
```

### `DependencyInfo`

Detected dependency:

```python
@dataclass
class DependencyInfo:
    kind: str       # "import" | "internal" | "package" | "framework"
    name: str       # Human-readable name
    target: str     # Module/package path
    details: str    # Context
```

### `ImpactAnalysis`

Estimated impact of changes:

```python
@dataclass
class ImpactAnalysis:
    files_affected: list[str]
    classes_affected: list[str]
    functions_affected: list[str]
    configuration_changes: list[str]
    database_changes: list[str]
    api_changes: list[str]
    frontend_changes: list[str]
    testing_impact: list[str]
    breaking_changes: list[str]
```

## Usage Examples

### Complete Workflow

```python
from src.workspace import WorkspaceManager
from src.codebase import CodebaseManager
from src.planner import PlanningEngine

# Setup
workspace_mgr = WorkspaceManager()
codebase_mgr = CodebaseManager(workspace_mgr)
planner = PlanningEngine(workspace_mgr, codebase_mgr)

# Open workspace
workspace_mgr.open_workspace("/path/to/repo")

# Analyze request
request = "Add voice support"
analysis = planner.analyze_request(request)
print(f"Goal: {analysis.goal}")
print(f"Relevant files: {analysis.relevant_files}")
print(f"Relevant classes: {analysis.relevant_classes}")

# Find dependencies
deps = planner.find_dependencies(request)
print(f"Dependencies: {len(deps)}")

# Estimate complexity
complexity = planner.estimate_complexity(request)
print(f"Complexity: {complexity}")

# Create plan
plan = planner.create_plan(request)
print(f"Steps: {plan.implementation_steps}")
print(f"Risks: {plan.risks}")

# Validate
issues = planner.validate_plan(plan)
if not issues:
    print("✅ Plan is ready")

# Export
json_plan = planner.export_plan(plan, format="json")
text_plan = planner.export_plan(plan, format="text")
```

### Risk Assessment

```python
plan = planner.create_plan("Refactor database layer")

print(f"Complexity: {plan.estimated_complexity}")
print(f"\nRisks:")
for risk in plan.risks:
    print(f"  • {risk}")

print(f"\nFiles affected: {len(plan.relevant_files)}")
print(f"Classes affected: {len(plan.relevant_classes)}")
```

### Comparing Requests

```python
requests = [
    "Fix typo",
    "Add feature",
    "Refactor module"
]

results = []
for req in requests:
    complexity = planner.estimate_complexity(req)
    files = len(planner.find_affected_files(req))
    results.append((req, complexity, files))

for req, complexity, file_count in sorted(results, key=lambda x: x[2]):
    print(f"[{complexity}] {req} ({file_count} files)")
```

## Integration with Workspace/Codebase Managers

### Why This Design?

The Planning Engine **never directly inspects the repository**. Instead:

1. **WorkspaceManager** provides workspace context (paths, active workspace)
2. **CodebaseManager** handles all repository operations
3. **PlanningEngine** orchestrates analysis using these two managers

This ensures:
- ✅ No duplicated repository scanning
- ✅ Centralized codebase knowledge
- ✅ Consistent symbol resolution
- ✅ Clean separation of concerns

### Integration Points

**WorkspaceManager Usage**:
- `get_active_workspace()` - get current workspace
- Workspace path resolution for context

**CodebaseManager Usage**:
- `index_repository()` - build symbol index
- `find_class()`, `find_function()` - symbol lookup
- `search()` - text and filename search
- `read_file()` - extract dependencies
- `list_source_files()` - enumerate files

## Testing

Run tests:
```bash
pytest tests/test_planner.py -v
```

Test coverage:
- Request analysis
- Dependency detection
- Impact estimation
- Plan generation
- Validation

All tests use fake managers to avoid repository dependencies.

## Future Subsystems

The Planning Engine is designed for consumption by:

### 1. Code Editing Engine
- Uses `relevant_files` for targeting
- Uses `proposed_changes` for guidance
- Uses `implementation_steps` for ordering

### 2. Test Runner
- Uses `suggested_tests` for coverage
- Uses `referenced_classes` for test targets
- Validates against `implementation_steps`

### 3. Git Manager
- Uses `repository` for git operations
- Uses `proposed_changes` for commit messages
- Uses `relevant_files` for staging

### 4. Autonomous Agent
- Consumes entire `PlanningPlan`
- Uses `implementation_steps` for task breakdown
- Uses `dependencies` for sequencing
- Uses `risks` for caution

## Extension Points

### Custom Validators

```python
from src.planner import PlanValidator

class StrictValidator(PlanValidator):
    def validate(self, plan, repository_path=None):
        issues = super().validate(plan, repository_path)
        # Add custom validation
        if len(plan.implementation_steps) > 100:
            issues.append("Too many steps")
        return issues
```

### Custom Analyzers

```python
from src.planner import RequestAnalyzer

class DetailedAnalyzer(RequestAnalyzer):
    def analyze(self, request, repository_path=None):
        analysis = super().analyze(request, repository_path)
        # Add more detail
        return analysis
```

## Error Handling

```python
from src.planner import (
    PlanningEngine,
    WorkspaceContextError,
    RepositoryContextError,
    PlanningValidationError
)

try:
    plan = planner.create_plan("Add feature")
except WorkspaceContextError as e:
    print(f"No active workspace: {e}")
except RepositoryContextError as e:
    print(f"Repository not available: {e}")
except PlanningValidationError as e:
    print(f"Plan is invalid: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

## Design Principles

1. **No Repository Inspection** - Always use CodebaseManager
2. **Workspace-Aware** - Operates within active workspace
3. **Non-Destructive** - Planning only, read-only
4. **Structured Output** - Consistent schema for all plans
5. **Modular** - Each component has single responsibility
6. **Type-Safe** - Full type hints
7. **Testable** - Designed for unit testing
8. **Extensible** - Clear extension points

## Performance

- Repository indexing is cached by CodebaseManager
- Symbol lookup is O(1) via index
- Plans generated on-demand (no background work)
- No expensive file operations

## Documentation

- See [docs/planning-engine.md](../docs/planning-engine.md) for detailed documentation
- See [examples.py](./examples.py) for usage examples
- See [models.py](./models.py) for data model definitions
