"""Example: Integrating the Planning Engine with Workspace and Codebase managers."""

from pathlib import Path

from src.codebase import CodebaseManager
from src.planner import PlanningEngine
from src.workspace import WorkspaceManager


def example_basic_workflow():
    """Basic workflow: analyze request and create plan."""
    print("=" * 80)
    print("Example 1: Basic Planning Workflow")
    print("=" * 80)

    # Initialize subsystems
    workspace_manager = WorkspaceManager()
    codebase_manager = CodebaseManager(workspace_manager)
    planning_engine = PlanningEngine(workspace_manager, codebase_manager)

    # Example assumes a workspace is active
    try:
        request = "Add voice support"
        print(f"\n📋 Request: {request}\n")

        # Step 1: Analyze the request
        analysis = planning_engine.analyze_request(request)
        print(f"✓ Analysis complete")
        print(f"  Goal: {analysis.goal}")
        print(f"  Complexity: {analysis.complexity_hint}")
        print(f"  Relevant files: {len(analysis.relevant_files)}")
        print(f"  Relevant classes: {len(analysis.relevant_classes)}")

        # Step 2: Find dependencies
        dependencies = planning_engine.find_dependencies(request)
        print(f"\n✓ Dependencies identified: {len(dependencies)}")
        for dep in dependencies[:3]:
            print(f"  - [{dep.kind}] {dep.target}")

        # Step 3: Estimate affected files
        affected_files = planning_engine.find_affected_files(request)
        print(f"\n✓ Affected files: {len(affected_files)}")
        for file_path in affected_files[:3]:
            print(f"  - {file_path}")

        # Step 4: Create implementation plan
        plan = planning_engine.create_plan(request)
        print(f"\n✓ Implementation plan created")
        print(f"  Steps: {len(plan.implementation_steps)}")
        for i, step in enumerate(plan.implementation_steps[:3], 1):
            print(f"    {i}. {step}")

        # Step 5: Validate the plan
        issues = planning_engine.validate_plan(plan)
        if issues:
            print(f"\n⚠️  Validation issues ({len(issues)}):")
            for issue in issues[:3]:
                print(f"  - {issue}")
        else:
            print(f"\n✅ Plan is valid")

    except Exception as e:
        print(f"❌ Error: {e}")


def example_plan_export():
    """Export plan in different formats."""
    print("\n" + "=" * 80)
    print("Example 2: Plan Export Formats")
    print("=" * 80)

    workspace_manager = WorkspaceManager()
    codebase_manager = CodebaseManager(workspace_manager)
    planning_engine = PlanningEngine(workspace_manager, codebase_manager)

    try:
        request = "Rename Odysseus to Pepper"
        plan = planning_engine.create_plan(request)

        # Export as JSON
        print("\n📄 JSON Export:")
        json_output = planning_engine.export_plan(plan, format="json")
        lines = json_output.split("\n")[:10]
        for line in lines:
            print(f"  {line}")
        print("  ...")

        # Export as text
        print("\n📝 Text Export:")
        text_output = planning_engine.export_plan(plan, format="text")
        lines = text_output.split("\n")[:12]
        for line in lines:
            print(f"  {line}")
        print("  ...")

    except Exception as e:
        print(f"❌ Error: {e}")


def example_risk_assessment():
    """Focus on risk assessment for a plan."""
    print("\n" + "=" * 80)
    print("Example 3: Risk Assessment")
    print("=" * 80)

    workspace_manager = WorkspaceManager()
    codebase_manager = CodebaseManager(workspace_manager)
    planning_engine = PlanningEngine(workspace_manager, codebase_manager)

    try:
        request = "Refactor database layer"
        plan = planning_engine.create_plan(request)

        print(f"\n📋 Request: {request}\n")
        print(f"Estimated Complexity: {plan.estimated_complexity}")

        if plan.risks:
            print(f"\n🚨 Identified Risks ({len(plan.risks)}):")
            for risk in plan.risks:
                print(f"  • {risk}")

        print(f"\n📊 Impact Analysis:")
        print(f"  Files affected: {len(plan.relevant_files)}")
        print(f"  Classes affected: {len(plan.relevant_classes)}")
        print(f"  Functions affected: {len(plan.relevant_functions)}")

        if plan.dependencies:
            print(f"\n🔗 Critical Dependencies:")
            for dep in plan.dependencies[:3]:
                print(f"  - {dep.target}: {dep.details}")

    except Exception as e:
        print(f"❌ Error: {e}")


def example_multiple_requests():
    """Compare plans for different requests."""
    print("\n" + "=" * 80)
    print("Example 4: Comparing Multiple Requests")
    print("=" * 80)

    workspace_manager = WorkspaceManager()
    codebase_manager = CodebaseManager(workspace_manager)
    planning_engine = PlanningEngine(workspace_manager, codebase_manager)

    requests = [
        "Fix a typo in comments",
        "Add logging to authentication",
        "Refactor database layer",
    ]

    try:
        print("\n📋 Comparing requests by complexity:\n")
        results = []

        for request in requests:
            complexity = planning_engine.estimate_complexity(request)
            affected_files = planning_engine.find_affected_files(request)
            results.append((request, complexity, len(affected_files)))

        for request, complexity, file_count in sorted(results, key=lambda x: ["low", "medium", "high"].index(x[1])):
            print(f"  [{complexity.upper():6}] {request}")
            print(f"            Files affected: {file_count}")

    except Exception as e:
        print(f"❌ Error: {e}")


def example_validation_workflow():
    """Demonstrate plan validation."""
    print("\n" + "=" * 80)
    print("Example 5: Plan Validation Workflow")
    print("=" * 80)

    workspace_manager = WorkspaceManager()
    codebase_manager = CodebaseManager(workspace_manager)
    planning_engine = PlanningEngine(workspace_manager, codebase_manager)

    try:
        request = "Add authentication layer"
        plan = planning_engine.create_plan(request)

        print(f"\n📋 Request: {request}\n")
        print(f"✓ Plan generated")
        print(f"  Goal: {plan.goal}")
        print(f"  Proposed steps: {len(plan.implementation_steps)}")

        # Validate the plan
        issues = planning_engine.validate_plan(plan)

        if issues:
            print(f"\n❌ Validation FAILED ({len(issues)} issues):")
            for issue in issues:
                print(f"  • {issue}")
        else:
            print(f"\n✅ Validation PASSED")
            print(f"  Plan is ready for execution subsystems")
            print(f"  Can be consumed by:")
            print(f"    - Code Editing Engine")
            print(f"    - Test Runner")
            print(f"    - Git Manager")
            print(f"    - Autonomous Agent")

    except Exception as e:
        print(f"❌ Error: {e}")


if __name__ == "__main__":
    # Run examples
    example_basic_workflow()
    example_plan_export()
    example_risk_assessment()
    example_multiple_requests()
    example_validation_workflow()

    print("\n" + "=" * 80)
    print("Examples complete!")
    print("=" * 80)
