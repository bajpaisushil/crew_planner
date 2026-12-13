"""Duty rules: can a proposed duty be flown under a given timetable?"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from itertools import pairwise

from crew_planner.models import Leg

CREWS = 2  # crews available; each flies at most one duty
MAX_DUTY_LEGS = 3  # a duty is one to three legs
MIN_CONNECTION = 15  # minutes from an arrival to the next departure: at least this
MAX_SPAN = 90  # minutes from the first departure to the final arrival, waits included: at most this


def duty_violations(leg_ids: Sequence[str], legs: Mapping[str, Leg]) -> list[str]:
    """Every rule the duty breaks under this timetable. An empty list means the duty is legal.

    Both limits are inclusive: a 15-minute connection and a 90-minute span are allowed.
    """
    if not 1 <= len(leg_ids) <= MAX_DUTY_LEGS:
        return [f"has {len(leg_ids)} legs; a duty has 1 to {MAX_DUTY_LEGS}"]
    if len(set(leg_ids)) != len(leg_ids):
        return ["uses the same leg more than once"]
    unknown = [leg_id for leg_id in leg_ids if leg_id not in legs]
    if unknown:
        return [f"uses legs not in the timetable: {', '.join(unknown)}"]

    flown = [legs[leg_id] for leg_id in leg_ids]
    violations = []
    for prev, nxt in pairwise(flown):
        if prev.destination != nxt.origin:
            violations.append(f"{prev.id} arrives at {prev.destination} but {nxt.id} departs from {nxt.origin}")
        gap = nxt.depart - prev.arrive
        if gap < MIN_CONNECTION:
            violations.append(
                f"{gap} min from {prev.id} arrival to {nxt.id} departure; at least {MIN_CONNECTION} needed"
            )
    span = flown[-1].arrive - flown[0].depart
    if span > MAX_SPAN:
        violations.append(
            f"spans {span} min from {flown[0].id} departure to {flown[-1].id} arrival; at most {MAX_SPAN} allowed"
        )
    return violations


def is_legal_duty(leg_ids: Sequence[str], legs: Mapping[str, Leg]) -> bool:
    return not duty_violations(leg_ids, legs)


def waiting_minutes(leg_ids: Sequence[str], legs: Mapping[str, Leg]) -> int:
    """Minutes spent waiting between consecutive legs of the duty, summed. Zero for a single leg."""
    flown = [legs[leg_id] for leg_id in leg_ids]
    return sum(nxt.depart - prev.arrive for prev, nxt in pairwise(flown))
