"""Basic usage of Ralplan Consensus."""

from ralplan_consensus.core import (
    RalplanSession, Plan, PlanItem, AgentVote, Objection,
    AgentRole, ObjectionSeverity, DeliberationPhase,
    run_simulated_session,
)

# Quick simulated session
print("=== Simulated Session ===")
session = run_simulated_session(
    task="Migrate authentication from JWT to Supabase Auth",
    plan_items=[
        {"title": "Audit current JWT implementation", "hours": 2.0},
        {"title": "Set up Supabase project", "hours": 1.0},
        {"title": "Migrate user table to Supabase", "hours": 3.0, "dependencies": ["T1", "T2"]},
        {"title": "Replace JWT middleware with Supabase Auth", "hours": 4.0, "dependencies": ["T3"]},
        {"title": "Update all protected routes", "hours": 3.0, "dependencies": ["T4"]},
        {"title": "Functional validation", "hours": 2.0, "dependencies": ["T5"]},
    ],
    max_rounds=4,
)
print(session.format_summary())

# Manual session with controlled votes
print("\n=== Manual Session ===")
manual = RalplanSession(
    task_description="Add real-time notifications",
    max_rounds=3,
    require_unanimous=True,
)

# Submit initial plan
plan = Plan(
    title="Real-time Notifications Plan",
    objective="Add WebSocket-based notifications to the admin panel",
    items=(
        PlanItem(item_id="T1", title="Set up WebSocket server", description="WebSocket server setup", estimated_hours=3.0),
        PlanItem(item_id="T2", title="Build notification service", description="Core notification logic", estimated_hours=4.0, dependencies=("T1",)),
        PlanItem(item_id="T3", title="Create notification UI", description="Frontend notification components", estimated_hours=3.0, dependencies=("T2",)),
    ),
)
manual.submit_plan(plan)

# Round 1: Architect objects
manual.submit_votes([
    AgentVote(agent=AgentRole.PLANNER, approve=True, confidence=0.8, rationale="Plan covers all requirements"),
    AgentVote(
        agent=AgentRole.ARCHITECT, approve=False, confidence=0.5,
        rationale="WebSocket scaling concern",
        objections=(Objection(
            agent=AgentRole.ARCHITECT, severity=ObjectionSeverity.MAJOR,
            target_item="T1", description="No fallback for WebSocket failures",
            suggestion="Add SSE fallback mechanism",
        ),),
    ),
    AgentVote(agent=AgentRole.CRITIC, approve=True, confidence=0.6, rationale="Acceptable with minor revisions"),
], phase=DeliberationPhase.INITIAL_PLAN)

print(f"Round 1 consensus: {manual._rounds[-1].consensus_level.value}")

# Round 2: Revised plan with SSE fallback
revised = Plan(
    title="Real-time Notifications Plan v2",
    objective="Add WebSocket notifications with SSE fallback",
    items=(
        PlanItem(item_id="T1", title="Set up WebSocket + SSE server", description="Dual transport server", estimated_hours=4.0),
        PlanItem(item_id="T2", title="Build notification service with fallback", description="Service with SSE fallback", estimated_hours=4.0, dependencies=("T1",)),
        PlanItem(item_id="T3", title="Create notification UI", description="Frontend notification components", estimated_hours=3.0, dependencies=("T2",)),
    ),
    assumptions=("SSE fallback for environments without WebSocket support",),
)
manual.submit_plan(revised)

manual.submit_votes([
    AgentVote(agent=AgentRole.PLANNER, approve=True, confidence=0.9, rationale="Incorporated architect feedback"),
    AgentVote(agent=AgentRole.ARCHITECT, approve=True, confidence=0.85, rationale="SSE fallback addresses scaling concern"),
    AgentVote(agent=AgentRole.CRITIC, approve=True, confidence=0.8, rationale="Plan is solid"),
], phase=DeliberationPhase.FINAL_CONSENSUS)

print(f"Round 2 consensus: {manual._rounds[-1].consensus_level.value}")
print(f"Consensus reached: {manual.is_consensus_reached}")
print(manual.format_summary())
