"""Builders that keep each test down to the times that matter."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

from crew_planner import Leg, Plan, PlanningInput, TimeUpdate, parse_input, plan_day

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
EXAMPLE_FILE = EXAMPLES / "input.json"


def leg(leg_id: str, origin: str, destination: str, depart: int, arrive: int) -> Leg:
    return Leg(id=leg_id, origin=origin, destination=destination, depart=depart, arrive=arrive)


def update(name: str, leg_id: str, depart: int, arrive: int) -> TimeUpdate:
    return TimeUpdate(name=name, leg=leg_id, depart=depart, arrive=arrive)


def day(
    legs: Iterable[Leg] = (),
    proposals: Mapping[str, Sequence[str]] | None = None,
    updates: Iterable[TimeUpdate] = (),
) -> PlanningInput:
    return PlanningInput(
        legs=list(legs),
        proposals={duty_id: list(leg_ids) for duty_id, leg_ids in (proposals or {}).items()},
        updates=list(updates),
    )


def timetable(*legs: Leg) -> dict[str, Leg]:
    return {item.id: item for item in legs}


def example() -> PlanningInput:
    return parse_input(EXAMPLE_FILE.read_text(encoding="utf-8"))


def example_json() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(EXAMPLE_FILE.read_text(encoding="utf-8"))
    return data


def base_plan(problem: PlanningInput) -> Plan:
    return plan_day(problem).plans[0]
