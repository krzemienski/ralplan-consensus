"""CLI for Ralplan Consensus."""

from __future__ import annotations

import argparse
import json

from .core import run_simulated_session


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="ralplan",
        description="Three-agent consensus planning with Planner, Architect, and Critic",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # simulate
    sp = subparsers.add_parser("simulate", help="Run a simulated consensus session")
    sp.add_argument("task", help="Task description for the planning session")
    sp.add_argument("--max-rounds", type=int, default=3, help="Maximum deliberation rounds")
    sp.add_argument("--format", choices=["text", "json"], default="text")

    args = parser.parse_args()

    if args.command == "simulate":
        plan_items = [
            {"title": "Set up project structure", "hours": 1.0},
            {"title": "Implement core models", "hours": 3.0, "dependencies": ["T1"]},
            {"title": "Build API endpoints", "hours": 4.0, "dependencies": ["T2"]},
            {"title": "Create frontend views", "hours": 5.0, "dependencies": ["T3"]},
            {"title": "Integration testing", "hours": 2.0, "dependencies": ["T3", "T4"]},
        ]

        session = run_simulated_session(args.task, plan_items, max_rounds=args.max_rounds)

        if args.format == "json":
            print(json.dumps(session.get_progress(), indent=2))
        else:
            print(session.format_summary())


if __name__ == "__main__":
    main()
