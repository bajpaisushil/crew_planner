"""Plan selection: which proposed duties the crews should fly."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations

from crew_planner.models import COMPLETE, PARTIAL, Leg, Plan
from crew_planner.rules import CREWS, is_legal_duty, waiting_minutes
from crew_planner.timetable import Snapshot


@dataclass(frozen=True)
class UsableDuty:
    """A proposed duty that is legal under the current timetable."""

    id: str
    legs: frozenset[str]
    wait: int  # minutes waiting between its consecutive legs


def plan_score(duties: Sequence[UsableDuty]) -> tuple[int, int, int]:
    """Rank a set of duties that share no leg. Smaller is better.

    Most legs covered first, then fewest crews, then least total waiting.
    """
    return (-sum(len(duty.legs) for duty in duties), len(duties), sum(duty.wait for duty in duties))


def choose_duties(legs: Mapping[str, Leg], proposals: Mapping[str, Sequence[str]], crews: int = CREWS) -> list[str]:
    """The best set of duties for this timetable, as duty IDs in proposal order.

    Scores every combination of up to `crews` legal duties that share no leg and keeps the best.
    With 12 proposals and two crews that is at most 12 + 66 = 78 combinations. Combinations are
    tried in proposal order and only a strictly better score replaces the best so far, so a full
    tie goes to the combination listed first.
    """
    usable = [
        UsableDuty(duty_id, frozenset(leg_ids), waiting_minutes(leg_ids, legs))
        for duty_id, leg_ids in proposals.items()
        if is_legal_duty(leg_ids, legs)
    ]
    best: tuple[UsableDuty, ...] = ()  # flying nothing is always allowed
    best_score = plan_score(best)
    for size in range(1, crews + 1):
        for combo in combinations(usable, size):
            if not _share_no_leg(combo):
                continue
            score = plan_score(combo)
            if score < best_score:
                best, best_score = combo, score
    return [duty.id for duty in best]


def build_plan(snapshot: Snapshot, proposals: Mapping[str, Sequence[str]], crews: int = CREWS) -> Plan:
    """The plan for one snapshot: the chosen duties, the legs they leave uncovered, and the status."""
    selected = choose_duties(snapshot.legs, proposals, crews)
    covered = {leg_id for duty_id in selected for leg_id in proposals[duty_id]}
    uncovered = [leg_id for leg_id in snapshot.legs if leg_id not in covered]
    return Plan(
        snapshot=snapshot.name,
        selected=selected,
        uncovered=uncovered,
        status=PARTIAL if uncovered else COMPLETE,
    )


def _share_no_leg(duties: Sequence[UsableDuty]) -> bool:
    seen: set[str] = set()
    for duty in duties:
        if not seen.isdisjoint(duty.legs):
            return False
        seen |= duty.legs
    return True
