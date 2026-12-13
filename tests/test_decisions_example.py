"""The changed-time example from DECISIONS.md, question (b). Input: examples/decisions_example.json.

Before: D1 (L1 -> L2) and D2 (L1 -> L3) both connect legally, and both pairings fly all three legs with
two crews. D1 + D3 wins on waiting: 15 minutes at N against 20.
After L1's arrival moves from 40 to 45: D1's connection drops to 10 minutes, below the 15-minute minimum,
so D1 is unusable. D2's connection is now exactly 15, still legal, so D2 + D4 flies all three legs.
"""

from crew_planner import Plan, parse_input, plan_day, snapshots, validate_plan
from tests.helpers import EXAMPLES

EXAMPLE = EXAMPLES / "decisions_example.json"


def test_changing_one_flight_time_changes_the_best_plan():
    problem = parse_input(EXAMPLE.read_text(encoding="utf-8"))
    assert len(problem.updates) == 1, "the example changes exactly one flight"

    before, after = plan_day(problem).plans
    assert before == Plan(snapshot="base", selected=["D1", "D3"], uncovered=[], status="COMPLETE")
    assert after == Plan(snapshot="late-L1", selected=["D2", "D4"], uncovered=[], status="COMPLETE")


def test_the_connection_rule_forces_the_switch():
    problem = parse_input(EXAMPLE.read_text(encoding="utf-8"))
    _, late = snapshots(problem)
    kept = Plan(snapshot="late-L1", selected=["D1", "D3"], uncovered=[], status="COMPLETE")
    assert validate_plan(kept, late, problem.proposals) == [
        "duty D1 is not legal: 10 min from L1 arrival to L2 departure; at least 15 needed"
    ]
