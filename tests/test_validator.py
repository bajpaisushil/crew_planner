"""The validator accepts any feasible, correctly reported plan, and says why it rejects the rest."""

from typing import Any

import pytest

from crew_planner import Snapshot, plan_day, snapshots, validate_plan, validate_plans
from tests.helpers import day, example, leg

PROBLEM = example()
BASE, DELAYED = snapshots(PROBLEM)


def plan(selected: Any, uncovered: Any, status: Any, snapshot: Any = "base") -> dict[str, Any]:
    """A plan in its JSON form. Fields are untyped so tests can pass malformed values."""
    return {"snapshot": snapshot, "selected": selected, "uncovered": uncovered, "status": status}


def check(candidate: Any, snapshot: Snapshot = BASE) -> list[str]:
    return validate_plan(candidate, snapshot, PROBLEM.proposals)


@pytest.mark.parametrize(
    "candidate",
    [
        pytest.param(plan(["P1", "P4"], [], "COMPLETE"), id="the best plan"),
        pytest.param(plan(["P2", "P4"], ["L3"], "PARTIAL"), id="a legal plan when a better one exists"),
        pytest.param(plan([], ["L1", "L2", "L3", "L4", "L5"], "PARTIAL"), id="flying nothing"),
        pytest.param(plan(["P4"], ["L3", "L1", "L2"], "PARTIAL"), id="lists in any order"),
    ],
)
def test_accepts(candidate):
    assert check(candidate) == []


def test_accepts_an_empty_plan_for_an_empty_timetable():
    (only,) = snapshots(day())
    assert validate_plan(plan([], [], "COMPLETE"), only, {}) == []


@pytest.mark.parametrize(
    ("candidate", "reason"),
    [
        pytest.param(
            plan(["P1", "P4"], [], "COMPLETE", snapshot="delay-L3"),
            "snapshot is 'delay-L3' but the timetable is 'base'",
            id="wrong snapshot label",
        ),
        pytest.param(plan(["P1", "P9"], ["L4", "L5"], "PARTIAL"), "duty P9 is not a proposed duty", id="unknown duty"),
        pytest.param(
            plan(["P4", "P4"], ["L1", "L2", "L3"], "PARTIAL"), "duty P4 is selected 2 times", id="duty selected twice"
        ),
        pytest.param(
            plan(["P2", "P3"], ["L4", "L5"], "PARTIAL"), "leg L2 is in both P2 and P3", id="overlapping duties"
        ),
        pytest.param(
            plan(["P2", "P4"], [], "PARTIAL"),
            "leg L3 is neither covered nor listed as uncovered",
            id="uncovered leg missing from the list",
        ),
        pytest.param(
            plan(["P1", "P4"], ["L2"], "COMPLETE"),
            "leg L2 is listed as uncovered but P1 covers it",
            id="covered leg listed as uncovered",
        ),
        pytest.param(
            plan(["P2", "P4"], ["L3", "L3"], "PARTIAL"),
            "leg L3 is listed as uncovered 2 times",
            id="uncovered leg listed twice",
        ),
        pytest.param(
            plan(["P2", "P4"], ["L3", "L9"], "PARTIAL"),
            "uncovered leg L9 is not in the timetable",
            id="unknown leg listed as uncovered",
        ),
        pytest.param(
            plan(["P2", "P4"], ["L3"], "COMPLETE"),
            "status is 'COMPLETE' but should be 'PARTIAL'",
            id="COMPLETE with a leg uncovered",
        ),
        pytest.param(
            plan(["P1", "P4"], [], "PARTIAL"),
            "status is 'PARTIAL' but should be 'COMPLETE'",
            id="PARTIAL with every leg covered",
        ),
    ],
)
def test_rejects_with_the_reason(candidate, reason):
    assert check(candidate) == [reason]


def test_rejects_an_illegal_duty():
    assert check(plan(["P1", "P4"], [], "COMPLETE", snapshot="delay-L3"), DELAYED) == [
        "duty P1 is not legal: spans 95 min from L1 departure to L3 arrival; at most 90 allowed"
    ]


def test_rejects_more_duties_than_crews():
    problem = day(
        [leg("L1", "A", "B", 0, 20), leg("L2", "C", "D", 0, 20), leg("L3", "E", "F", 0, 20)],
        {"P": ["L1"], "Q": ["L2"], "R": ["L3"]},
    )
    (only,) = snapshots(problem)
    assert validate_plan(plan(["P", "Q", "R"], [], "COMPLETE"), only, problem.proposals) == [
        "3 duties selected for 2 crews"
    ]


@pytest.mark.parametrize(
    "candidate",
    [
        None,
        [],
        "P1",
        {"snapshot": "base"},
        plan("P1", [], "COMPLETE"),
        plan([1], [], "COMPLETE"),
        plan([["P1"]], [], "COMPLETE"),
        plan(["P1", "P4"], "L3", "COMPLETE"),
        plan(["P1", "P4"], [], "DONE"),
    ],
)
def test_reports_a_malformed_plan_instead_of_raising(candidate):
    assert check(candidate) != []


def test_validate_plans_accepts_the_planners_output():
    assert validate_plans(plan_day(PROBLEM), PROBLEM) == []
    assert validate_plans(plan_day(PROBLEM).model_dump(), PROBLEM) == []


def test_validate_plans_needs_one_plan_per_snapshot():
    document = plan_day(PROBLEM).model_dump()
    document["plans"].pop()
    assert validate_plans(document, PROBLEM) == ["expected 2 plans (base and one per update), found 1"]


def test_validate_plans_matches_plans_to_snapshots_by_position():
    document = plan_day(PROBLEM).model_dump()
    document["plans"].reverse()
    assert "plans[0]: snapshot is 'delay-L3' but the timetable is 'base'" in validate_plans(document, PROBLEM)


def test_validate_plans_rejects_a_document_without_a_plans_list():
    assert validate_plans({"plan": []}, PROBLEM) == ['document must be an object with a "plans" list']
