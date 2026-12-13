"""Replanning: plan the base timetable, then plan again after each update."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from crew_planner.models import Plan, PlanDocument, PlanningInput
from crew_planner.selection import build_plan
from crew_planner.timetable import Snapshot, snapshots
from crew_planner.validator import validate_plan

Planner = Callable[[Snapshot, Mapping[str, Sequence[str]]], Plan]
"""Chooses the plan for one snapshot. build_plan is the real one; tests swap in others."""


class PlanValidationError(RuntimeError):
    """The planner produced a plan its own validator rejects. This is a bug, never bad input."""

    def __init__(self, snapshot: str, problems: list[str]) -> None:
        super().__init__(f"plan for {snapshot!r} failed validation: {'; '.join(problems)}")
        self.snapshot = snapshot
        self.problems = problems


def plan_day(problem: PlanningInput, planner: Planner = build_plan) -> PlanDocument:
    """The plan for the base timetable, then one per update, in input order.

    Each snapshot is planned from scratch, so an update can make a duty unusable (or usable again)
    without any bookkeeping. Every plan goes through validate_plan before it is returned.
    """
    plans = []
    for snapshot in snapshots(problem):
        plan = planner(snapshot, problem.proposals)
        problems = validate_plan(plan, snapshot, problem.proposals)
        if problems:
            raise PlanValidationError(snapshot.name, problems)
        plans.append(plan)
    return PlanDocument(plans=plans)
