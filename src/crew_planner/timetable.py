"""Timetable snapshots: the base timetable, then the timetable after each update."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

from crew_planner.models import BASE, Leg, PlanningInput


@dataclass(frozen=True)
class Snapshot:
    """The timetable at one point in the day: "base", or after the update called `name`."""

    name: str
    legs: Mapping[str, Leg]  # leg ID -> leg, in input order; read-only


def snapshots(problem: PlanningInput) -> list[Snapshot]:
    """The base timetable, then the timetable after each update, in input order.

    Updates accumulate: each applies on top of the ones before it. Every snapshot gets its own
    read-only mapping and legs are immutable, so building a later snapshot never changes an earlier one.
    """
    legs = {leg.id: leg for leg in problem.legs}
    result = [Snapshot(BASE, MappingProxyType(legs))]
    for update in problem.updates:
        moved = legs[update.leg].model_copy(update={"depart": update.depart, "arrive": update.arrive})
        legs = {**legs, update.leg: moved}
        result.append(Snapshot(update.name, MappingProxyType(legs)))
    return result
