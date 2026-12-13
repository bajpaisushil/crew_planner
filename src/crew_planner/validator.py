"""Plan validator: accept or reject a supplied plan for the timetable snapshot it claims to cover.

It checks feasibility and reporting only, so a legal plan passes even when a better one exists.
It never raises on a malformed plan; it reports what is wrong. It shares the duty rules with the
planner but not the selection code.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from pydantic import ValidationError

from crew_planner.models import COMPLETE, PARTIAL, Plan, PlanDocument, PlanningInput, describe_errors
from crew_planner.rules import CREWS, duty_violations
from crew_planner.timetable import Snapshot, snapshots


def validate_plan(
    plan: Any, snapshot: Snapshot, proposals: Mapping[str, Sequence[str]], crews: int = CREWS
) -> list[str]:
    """Reasons to reject `plan` as the plan for `snapshot`. An empty list means it is accepted.

    `plan` may be a Plan or its JSON form.
    """
    try:
        checked = Plan.model_validate(plan)
    except ValidationError as error:
        return describe_errors(error)

    errors: list[str] = []

    # Snapshot label
    if checked.snapshot != snapshot.name:
        errors.append(f"snapshot is {checked.snapshot!r} but the timetable is {snapshot.name!r}")

    # Duty IDs and crew limit
    for duty_id, times in Counter(checked.selected).items():
        if times > 1:
            errors.append(f"duty {duty_id} is selected {times} times")
        if duty_id not in proposals:
            errors.append(f"duty {duty_id} is not a proposed duty")
    if len(checked.selected) > crews:
        errors.append(f"{len(checked.selected)} duties selected for {crews} crews")

    # Duty legality and overlaps
    covered_by: dict[str, str] = {}
    for duty_id in dict.fromkeys(checked.selected):
        if duty_id not in proposals:
            continue
        for violation in duty_violations(proposals[duty_id], snapshot.legs):
            errors.append(f"duty {duty_id} is not legal: {violation}")
        for leg_id in proposals[duty_id]:
            if leg_id in covered_by:
                errors.append(f"leg {leg_id} is in both {covered_by[leg_id]} and {duty_id}")
            else:
                covered_by[leg_id] = duty_id

    # Uncovered list: every leg the selected duties miss, each exactly once
    for leg_id, times in Counter(checked.uncovered).items():
        if times > 1:
            errors.append(f"leg {leg_id} is listed as uncovered {times} times")
        if leg_id not in snapshot.legs:
            errors.append(f"uncovered leg {leg_id} is not in the timetable")
        elif leg_id in covered_by:
            errors.append(f"leg {leg_id} is listed as uncovered but {covered_by[leg_id]} covers it")
    listed = set(checked.uncovered)
    for leg_id in snapshot.legs:
        if leg_id not in covered_by and leg_id not in listed:
            errors.append(f"leg {leg_id} is neither covered nor listed as uncovered")

    # Status
    expected = COMPLETE if all(leg_id in covered_by for leg_id in snapshot.legs) else PARTIAL
    if checked.status != expected:
        errors.append(f"status is {checked.status!r} but should be {expected!r}")

    return errors


def validate_plans(document: Any, problem: PlanningInput, crews: int = CREWS) -> list[str]:
    """Check a whole output document: the plan for "base", then one per update, in input order.

    `document` may be a PlanDocument or its JSON form. Plans are matched to snapshots by position.
    """
    plans: Sequence[Any]
    if isinstance(document, PlanDocument):
        plans = document.plans
    elif isinstance(document, Mapping) and isinstance(document.get("plans"), list):
        plans = document["plans"]
    else:
        return ['document must be an object with a "plans" list']

    expected = snapshots(problem)
    errors: list[str] = []
    if len(plans) != len(expected):
        errors.append(f"expected {len(expected)} plans (base and one per update), found {len(plans)}")
    for index, (plan, snapshot) in enumerate(zip(plans, expected, strict=False)):
        errors += [f"plans[{index}]: {error}" for error in validate_plan(plan, snapshot, problem.proposals, crews)]
    return errors
