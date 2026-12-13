"""Plan selection: most legs first, then fewest crews, then least waiting."""

from collections.abc import Mapping, Sequence

from crew_planner import COMPLETE, PARTIAL, Plan, PlanDocument, Snapshot, is_legal_duty, plan_day
from tests.helpers import base_plan, day, leg


def longest_duty_first(snapshot: Snapshot, proposals: Mapping[str, Sequence[str]]) -> Plan:
    """The tempting shortcut: keep taking the longest legal duty that shares no leg with those taken."""
    legal = [(duty_id, leg_ids) for duty_id, leg_ids in proposals.items() if is_legal_duty(leg_ids, snapshot.legs)]
    taken: list[str] = []
    used: set[str] = set()
    for duty_id, leg_ids in sorted(legal, key=lambda item: len(item[1]), reverse=True):
        if len(taken) < 2 and used.isdisjoint(leg_ids):
            taken.append(duty_id)
            used.update(leg_ids)
    uncovered = [leg_id for leg_id in snapshot.legs if leg_id not in used]
    return Plan(snapshot=snapshot.name, selected=taken, uncovered=uncovered, status=PARTIAL if uncovered else COMPLETE)


def test_longest_duty_first_loses_coverage():
    # LONG has the most legs but shares one with each 2-leg duty, so taking it first strands L1.
    problem = day(
        [
            leg("L1", "A", "B", 0, 20),
            leg("L2", "B", "C", 35, 55),
            leg("L3", "C", "D", 70, 90),
            leg("L4", "D", "E", 105, 125),
        ],
        {"LONG": ["L2", "L3", "L4"], "EARLY": ["L1", "L2"], "LATE": ["L3", "L4"]},
    )

    greedy = plan_day(problem, planner=longest_duty_first).plans[0]  # legal, so it passes validation...
    assert (greedy.selected, greedy.uncovered) == (["LONG"], ["L1"])  # ...but flies only 3 of the 4 legs

    assert base_plan(problem) == Plan(snapshot="base", selected=["EARLY", "LATE"], uncovered=[], status="COMPLETE")


def test_fewer_crews_win_when_coverage_ties():
    problem = day(
        [leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55), leg("L3", "C", "D", 70, 90)],
        # The two-crew split is listed first, so proposal order cannot explain the result.
        {"FIRST_TWO": ["L1", "L2"], "LAST_ONE": ["L3"], "ALL_THREE": ["L1", "L2", "L3"]},
    )
    assert base_plan(problem).selected == ["ALL_THREE"]


def test_less_waiting_wins_when_coverage_and_crews_tie():
    problem = day(
        [leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 60, 80), leg("L3", "B", "D", 35, 55)],
        # Both pairs fly all three legs with two crews. SLOW waits 40 minutes at B, FAST waits 15.
        {"SLOW": ["L1", "L2"], "ONLY_L3": ["L3"], "FAST": ["L1", "L3"], "ONLY_L2": ["L2"]},
    )
    assert base_plan(problem).selected == ["FAST", "ONLY_L2"]


def test_a_full_tie_goes_to_the_first_in_proposal_order():
    legs = [leg("L1", "A", "B", 0, 20)]
    assert base_plan(day(legs, {"X": ["L1"], "Y": ["L1"]})).selected == ["X"]
    assert base_plan(day(legs, {"Y": ["L1"], "X": ["L1"]})).selected == ["Y"]


def test_a_leg_is_never_flown_twice():
    problem = day(
        [leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55), leg("L3", "C", "D", 70, 90)],
        {"P": ["L1", "L2"], "Q": ["L2", "L3"]},  # P and Q share L2
    )
    plan = base_plan(problem)
    assert (plan.selected, plan.uncovered, plan.status) == (["P"], ["L3"], "PARTIAL")


def test_at_most_two_crews_fly():
    problem = day(
        [leg("L1", "A", "B", 0, 20), leg("L2", "C", "D", 0, 20), leg("L3", "E", "F", 0, 20)],
        {"P": ["L1"], "Q": ["L2"], "R": ["L3"]},
    )
    plan = base_plan(problem)
    assert (plan.selected, plan.uncovered, plan.status) == (["P", "Q"], ["L3"], "PARTIAL")


def test_an_illegal_duty_is_never_chosen():
    problem = day([leg("L1", "A", "B", 0, 91), leg("L2", "C", "D", 0, 20)], {"TOO_LONG": ["L1"], "SHORT": ["L2"]})
    plan = base_plan(problem)
    assert (plan.selected, plan.uncovered) == (["SHORT"], ["L1"])


def test_an_empty_timetable_is_complete():
    assert plan_day(day()) == PlanDocument(plans=[Plan(snapshot="base", selected=[], uncovered=[], status="COMPLETE")])


def test_every_leg_is_uncovered_when_nothing_is_proposed():
    problem = day([leg("L2", "B", "C", 35, 55), leg("L1", "A", "B", 0, 20)])
    assert base_plan(problem) == Plan(snapshot="base", selected=[], uncovered=["L2", "L1"], status="PARTIAL")
