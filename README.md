# Ralplan Consensus

Three-agent consensus planning with Planner, Architect, and Critic deliberation loops. Agents iterate on plans until consensus is reached, tracking objections, revisions, and confidence scores.

## Quick Start

```bash
pip install -e .
ralplan simulate "Migrate auth to Supabase" --max-rounds 4
ralplan simulate "Build notification system" --format json
```

## Architecture

```mermaid
graph TD
    A[Task] --> B[Planner: Initial Plan]
    B --> C[Architect: Technical Review]
    C --> D[Critic: Challenge Assumptions]
    D --> E{Consensus?}
    E -->|No - Blockers| F[Planner: Revise]
    F --> C
    E -->|Majority/Unanimous| G[Approved Plan]
```

## Usage

```python
from ralplan_consensus.core import RalplanSession, Plan, PlanItem, AgentVote, AgentRole

session = RalplanSession("Build notifications", max_rounds=5)
plan = Plan(title="Notifications", objective="WebSocket notifications", items=(...))
session.submit_plan(plan)

session.submit_votes([
    AgentVote(agent=AgentRole.PLANNER, approve=True, confidence=0.9, rationale="..."),
    AgentVote(agent=AgentRole.ARCHITECT, approve=True, confidence=0.85, rationale="..."),
    AgentVote(agent=AgentRole.CRITIC, approve=True, confidence=0.8, rationale="..."),
])

print(f"Consensus: {session.is_consensus_reached}")
```

## Consensus Levels

| Level | Meaning |
|-------|---------|
| UNANIMOUS | All 3 agents approve, no blockers |
| MAJORITY | 2+ agents approve, no blockers |
| PARTIAL | 1 agent approves |
| NONE | No agents approve |

## Part of Agentic Development Series

Post 60 of "Agentic Development: 21 Lessons from 8,481 AI Coding Sessions" by Nick Krzemienski.
