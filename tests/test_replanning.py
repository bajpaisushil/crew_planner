"""Replanning: one plan per update, updates accumulate, and a plan can stop being valid."""

import pytest

from crew_planner import Plan, PlanningInput, PlanValidationError, build_plan, plan_day, snapshots, validate_plan
from tests.helpers import day, example, leg, update


def selections(problem: PlanningInput) -> list[list[str]]:
    return [plan.selected for plan in plan_day(problem).plans]


def test_worked_example():
    base, delayed = plan_day(example()).plans
    assert base == Plan(snapshot="base", selected=["P1", "P4"], uncovered=[], status="COMPLETE")
    assert (delayed.snapshot, delayed.uncovered, delayed.status) == ("delay-L3", ["L3"], "PARTIAL")
    assert sorted(delayed.selected) in (["P2", "P4"], ["P3", "P4"])  # the brief accepts either


def test_base_plan_is_rejected_once_l3_is_delayed():
    # P1 spans exactly 90 minutes. L3 arriving at 95 stretches it to 95, though both connections stay at 15.
    problem = example()
    base, delayed = snapshots(problem)
    base_plan = build_plan(base, problem.proposals)
    assert base_plan.selected == ["P1", "P4"]
    assert validate_plan(base_plan, base, problem.proposals) == []

    # The same duties, offered for the new timetable.
    kept = base_plan.model_copy(update={"snapshot": "delay-L3"})
    assert validate_plan(kept, delayed, problem.proposals) == [
        "duty P1 is not legal: spans 95 min from L1 departure to L3 arrival; at most 90 allowed"
    ]


def test_one_plan_for_base_then_one_per_update_in_input_order():
    ex = example()
    problem = day(ex.legs, ex.proposals, [update("z-first", "L5", 45, 65), update("a-second", "L4", 8, 30)])
    assert [plan.snapshot for plan in plan_day(problem).plans] == ["base", "z-first", "a-second"]


def test_updates_accumulate():
    # Either change alone keeps WHOLE within 90 minutes; together they stretch it to 91.
    problem = day(
        [leg("L1", "A", "B", 10, 30), leg("L2", "B", "C", 45, 65), leg("L3", "C", "D", 80, 95)],
        {"WHOLE": ["L1", "L2", "L3"], "FIRST_TWO": ["L1", "L2"], "LAST": ["L3"]},
        [update("early-L1", "L1", 5, 25), update("late-L3", "L3", 80, 96)],
    )
    assert selections(problem) == [["WHOLE"], ["WHOLE"], ["FIRST_TWO", "LAST"]]


def test_a_later_update_to_the_same_leg_replaces_the_earlier_one():
    # Undoing the delay makes P1 usable again.
    ex = example()
    problem = day(ex.legs, ex.proposals, [*ex.updates, update("restore-L3", "L3", 70, 90)])
    assert selections(problem) == [["P1", "P4"], ["P2", "P4"], ["P1", "P4"]]


def test_an_update_never_changes_an_earlier_snapshot():
    base, delayed = snapshots(example())
    assert (base.legs["L3"].arrive, delayed.legs["L3"].arrive) == (90, 95)


def test_plan_day_refuses_to_return_a_plan_its_validator_rejects():
    def fly_everything(snapshot, proposals):
        return Plan(snapshot=snapshot.name, selected=list(proposals), uncovered=[], status="COMPLETE")

    with pytest.raises(PlanValidationError) as caught:
        plan_day(example(), planner=fly_everything)
    assert caught.value.snapshot == "base"
    assert "4 duties selected for 2 crews" in caught.value.problems
