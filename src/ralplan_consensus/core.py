"""Ralplan Consensus — Three-agent consensus planning with iterative deliberation.

Implements the Planner-Architect-Critic deliberation loop where three agents
iterate on a plan until consensus is reached. Tracks objections, revisions,
consensus scores, and provides convergence detection.
"""

from __future__ import annotations

import json
import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


class AgentRole(Enum):
    PLANNER = "planner"
    ARCHITECT = "architect"
    CRITIC = "critic"


class ConsensusLevel(Enum):
    NONE = "none"
    PARTIAL = "partial"
    MAJORITY = "majority"
    UNANIMOUS = "unanimous"


class ObjectionSeverity(Enum):
    BLOCKER = "blocker"
    MAJOR = "major"
    MINOR = "minor"
    NIT = "nit"


class DeliberationPhase(Enum):
    INITIAL_PLAN = "initial_plan"
    ARCHITECTURE_REVIEW = "architecture_review"
    CRITICAL_CHALLENGE = "critical_challenge"
    REVISION = "revision"
    FINAL_CONSENSUS = "final_consensus"


@dataclass(frozen=True)
class PlanItem:
    item_id: str
    title: str
    description: str
    estimated_hours: float = 0.0
    dependencies: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    risks: tuple[str, ...] = ()

    def to_dict(self) -> dict:
        return {
            "item_id": self.item_id,
            "title": self.title,
            "estimated_hours": self.estimated_hours,
            "dependencies": list(self.dependencies),
            "risks": list(self.risks),
        }


@dataclass(frozen=True)
class Plan:
    title: str
    objective: str
    items: tuple[PlanItem, ...] = ()
    assumptions: tuple[str, ...] = ()
    version: int = 1
    created_by: AgentRole = AgentRole.PLANNER

    @property
    def total_hours(self) -> float:
        return sum(i.estimated_hours for i in self.items)

    @property
    def item_count(self) -> int:
        return len(self.items)

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "objective": self.objective,
            "version": self.version,
            "total_hours": self.total_hours,
            "items": [i.to_dict() for i in self.items],
            "assumptions": list(self.assumptions),
        }


@dataclass(frozen=True)
class Objection:
    agent: AgentRole
    severity: ObjectionSeverity
    target_item: Optional[str]
    description: str
    suggestion: str = ""
    resolved: bool = False

    def to_dict(self) -> dict:
        return {
            "agent": self.agent.value,
            "severity": self.severity.value,
            "target": self.target_item,
            "description": self.description,
            "suggestion": self.suggestion,
            "resolved": self.resolved,
        }


@dataclass(frozen=True)
class AgentVote:
    agent: AgentRole
    approve: bool
    confidence: float
    rationale: str
    objections: tuple[Objection, ...] = ()

    def to_dict(self) -> dict:
        return {
            "agent": self.agent.value,
            "approve": self.approve,
            "confidence": round(self.confidence, 2),
            "rationale": self.rationale,
            "objections": [o.to_dict() for o in self.objections],
        }


@dataclass(frozen=True)
class Round:
    number: int
    phase: DeliberationPhase
    plan_version: int
    votes: tuple[AgentVote, ...] = ()
    objections_raised: tuple[Objection, ...] = ()
    objections_resolved: tuple[str, ...] = ()
    timestamp: str = ""

    @property
    def approval_count(self) -> int:
        return sum(1 for v in self.votes if v.approve)

    @property
    def consensus_level(self) -> ConsensusLevel:
        total = len(self.votes)
        approved = self.approval_count
        if approved == total and total == 3:
            return ConsensusLevel.UNANIMOUS
        if approved >= 2:
            return ConsensusLevel.MAJORITY
        if approved >= 1:
            return ConsensusLevel.PARTIAL
        return ConsensusLevel.NONE

    @property
    def has_blockers(self) -> bool:
        return any(o.severity == ObjectionSeverity.BLOCKER for o in self.objections_raised)

    @property
    def average_confidence(self) -> float:
        if not self.votes:
            return 0.0
        return sum(v.confidence for v in self.votes) / len(self.votes)

    def to_dict(self) -> dict:
        return {
            "round": self.number,
            "phase": self.phase.value,
            "plan_version": self.plan_version,
            "consensus": self.consensus_level.value,
            "approvals": f"{self.approval_count}/{len(self.votes)}",
            "avg_confidence": round(self.average_confidence, 2),
            "blockers": self.has_blockers,
            "objections": len(self.objections_raised),
        }


class RalplanSession:
    """Manages a full Ralplan consensus deliberation session."""

    def __init__(
        self,
        task_description: str,
        max_rounds: int = 5,
        require_unanimous: bool = False,
        deliberate_mode: bool = False,
    ):
        self._task = task_description
        self._max_rounds = max_rounds
        self._require_unanimous = require_unanimous
        self._deliberate = deliberate_mode
        self._plans: list[Plan] = []
        self._rounds: list[Round] = []
        self._all_objections: list[Objection] = []
        self._started_at = datetime.now(timezone.utc).isoformat()

    @property
    def current_plan(self) -> Optional[Plan]:
        return self._plans[-1] if self._plans else None

    @property
    def round_count(self) -> int:
        return len(self._rounds)

    @property
    def is_consensus_reached(self) -> bool:
        if not self._rounds:
            return False
        last = self._rounds[-1]
        if self._require_unanimous:
            return last.consensus_level == ConsensusLevel.UNANIMOUS and not last.has_blockers
        return last.consensus_level in (ConsensusLevel.UNANIMOUS, ConsensusLevel.MAJORITY) and not last.has_blockers

    @property
    def is_complete(self) -> bool:
        return self.is_consensus_reached or self.round_count >= self._max_rounds

    @property
    def unresolved_blockers(self) -> list[Objection]:
        return [o for o in self._all_objections if o.severity == ObjectionSeverity.BLOCKER and not o.resolved]

    def submit_plan(self, plan: Plan) -> Plan:
        """Submit a new or revised plan."""
        versioned = Plan(
            title=plan.title,
            objective=plan.objective,
            items=plan.items,
            assumptions=plan.assumptions,
            version=len(self._plans) + 1,
            created_by=plan.created_by,
        )
        self._plans.append(versioned)
        return versioned

    def submit_votes(self, votes: list[AgentVote], phase: DeliberationPhase = DeliberationPhase.REVISION) -> Round:
        """Submit votes from all three agents for the current plan."""
        all_objections = []
        for vote in votes:
            all_objections.extend(vote.objections)

        self._all_objections.extend(all_objections)

        plan_version = self.current_plan.version if self.current_plan else 0
        rnd = Round(
            number=self.round_count + 1,
            phase=phase,
            plan_version=plan_version,
            votes=tuple(votes),
            objections_raised=tuple(all_objections),
            timestamp=datetime.now(timezone.utc).isoformat(),
        )
        self._rounds.append(rnd)
        return rnd

    def resolve_objection(self, objection_index: int) -> None:
        """Mark an objection as resolved."""
        if 0 <= objection_index < len(self._all_objections):
            obj = self._all_objections[objection_index]
            self._all_objections[objection_index] = Objection(
                agent=obj.agent, severity=obj.severity, target_item=obj.target_item,
                description=obj.description, suggestion=obj.suggestion, resolved=True,
            )

    def get_progress(self) -> dict[str, Any]:
        """Return current session progress."""
        return {
            "task": self._task,
            "rounds": self.round_count,
            "max_rounds": self._max_rounds,
            "consensus_reached": self.is_consensus_reached,
            "current_plan_version": self.current_plan.version if self.current_plan else 0,
            "total_objections": len(self._all_objections),
            "unresolved_blockers": len(self.unresolved_blockers),
            "deliberate_mode": self._deliberate,
            "rounds_detail": [r.to_dict() for r in self._rounds],
        }

    def format_summary(self) -> str:
        """Generate a human-readable session summary."""
        lines = []
        lines.append("=" * 60)
        lines.append("  RALPLAN CONSENSUS SESSION")
        lines.append(f"  Task: {self._task}")
        mode = "DELIBERATE" if self._deliberate else "STANDARD"
        lines.append(f"  Mode: {mode}")
        lines.append("=" * 60)
        lines.append("")

        status = "CONSENSUS" if self.is_consensus_reached else "NO CONSENSUS" if self.is_complete else "IN PROGRESS"
        lines.append(f"  Status: {status}")
        lines.append(f"  Rounds: {self.round_count}/{self._max_rounds}")
        if self.current_plan:
            lines.append(f"  Plan v{self.current_plan.version}: {self.current_plan.item_count} items, {self.current_plan.total_hours:.1f}h")
        lines.append("")

        for rnd in self._rounds:
            lines.append(f"  Round {rnd.number} [{rnd.phase.value}]")
            lines.append(f"    Consensus: {rnd.consensus_level.value} | Confidence: {rnd.average_confidence:.0%}")
            for vote in rnd.votes:
                icon = "+" if vote.approve else "-"
                lines.append(f"    [{icon}] {vote.agent.value}: {vote.rationale[:60]}")
                for obj in vote.objections:
                    sev = obj.severity.value.upper()
                    resolved = " (resolved)" if obj.resolved else ""
                    lines.append(f"        [{sev}] {obj.description[:50]}{resolved}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)


def run_simulated_session(
    task: str,
    plan_items: list[dict[str, Any]],
    max_rounds: int = 3,
) -> RalplanSession:
    """Run a simulated Ralplan session for demonstration."""
    import random

    session = RalplanSession(task, max_rounds=max_rounds)

    items = tuple(
        PlanItem(
            item_id=f"T{i+1}",
            title=item.get("title", f"Task {i+1}"),
            description=item.get("description", ""),
            estimated_hours=item.get("hours", 2.0),
            dependencies=tuple(item.get("dependencies", [])),
        )
        for i, item in enumerate(plan_items)
    )
    plan = Plan(title=f"Plan for: {task}", objective=task, items=items)
    session.submit_plan(plan)

    for round_num in range(max_rounds):
        if session.is_consensus_reached:
            break

        votes = []
        declining_objection_rate = max(0.1, 0.7 - round_num * 0.25)

        for role in (AgentRole.PLANNER, AgentRole.ARCHITECT, AgentRole.CRITIC):
            objections = []
            if random.random() < declining_objection_rate:
                sev = random.choice([ObjectionSeverity.MAJOR, ObjectionSeverity.MINOR])
                if round_num == 0 and role == AgentRole.CRITIC:
                    sev = ObjectionSeverity.BLOCKER
                objections.append(Objection(
                    agent=role, severity=sev,
                    target_item=f"T{random.randint(1, len(items))}",
                    description=f"Concern from {role.value} about feasibility",
                    suggestion=f"Consider alternative approach for this item",
                ))

            approve = len(objections) == 0 or all(o.severity in (ObjectionSeverity.MINOR, ObjectionSeverity.NIT) for o in objections)
            confidence = 0.5 + round_num * 0.15 + (0.1 if approve else -0.1)
            confidence = max(0.1, min(1.0, confidence))

            votes.append(AgentVote(
                agent=role, approve=approve, confidence=confidence,
                rationale=f"{role.value} {'approves' if approve else 'requests changes'} (round {round_num+1})",
                objections=tuple(objections),
            ))

        phase = DeliberationPhase.INITIAL_PLAN if round_num == 0 else DeliberationPhase.REVISION
        session.submit_votes(votes, phase)

        if not session.is_consensus_reached and round_num < max_rounds - 1:
            revised = Plan(
                title=plan.title, objective=plan.objective,
                items=plan.items, assumptions=plan.assumptions + (f"Addressed round {round_num+1} feedback",),
            )
            session.submit_plan(revised)

    return session
