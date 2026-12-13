"""Input and output models.

Pydantic checks the shape of the input. PlanningInput also checks what the brief promises about it:
unique leg IDs, proposals and updates that name known legs, departure before arrival, and update
names that are unique and not "base".
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, ValidationError, model_validator

BASE: Final = "base"
COMPLETE: Final = "COMPLETE"
PARTIAL: Final = "PARTIAL"
Status = Literal["COMPLETE", "PARTIAL"]


class InputError(ValueError):
    """The input cannot be planned. Carries one message per problem."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


class Leg(BaseModel):
    """One flight. Times are minutes from midnight."""

    model_config = ConfigDict(frozen=True)

    id: StrictStr
    origin: StrictStr
    destination: StrictStr
    depart: StrictInt
    arrive: StrictInt


class TimeUpdate(BaseModel):
    """New departure and arrival times for one leg. Updates apply in order and accumulate."""

    model_config = ConfigDict(frozen=True)

    name: StrictStr
    leg: StrictStr
    depart: StrictInt
    arrive: StrictInt


class PlanningInput(BaseModel):
    """What the planner reads. Each part may be empty or left out."""

    model_config = ConfigDict(frozen=True)

    legs: list[Leg] = Field(default_factory=list)
    proposals: dict[StrictStr, list[StrictStr]] = Field(
        default_factory=dict, description="Duty ID -> leg IDs in flying order."
    )
    updates: list[TimeUpdate] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_references(self) -> PlanningInput:
        problems: list[str] = []
        leg_ids: set[str] = set()
        for i, leg in enumerate(self.legs):
            if leg.id in leg_ids:
                problems.append(f"legs[{i}]: leg {leg.id} is listed twice")
            leg_ids.add(leg.id)
            if leg.depart >= leg.arrive:
                problems.append(f"legs[{i}]: leg {leg.id} must depart before it arrives")
        for duty_id, duty_legs in self.proposals.items():
            unknown = [leg_id for leg_id in duty_legs if leg_id not in leg_ids]
            if unknown:
                problems.append(f"proposals.{duty_id}: unknown legs {', '.join(unknown)}")
        names = {BASE}
        for i, update in enumerate(self.updates):
            if update.name in names:
                problems.append(f"updates[{i}]: name {update.name} is {BASE!r} or already used")
            names.add(update.name)
            if update.leg not in leg_ids:
                problems.append(f"updates[{i}]: unknown leg {update.leg}")
            if update.depart >= update.arrive:
                problems.append(f"updates[{i}]: leg {update.leg} must depart before it arrives")
        if problems:
            raise InputError(problems)
        return self


class Plan(BaseModel):
    """The plan for one snapshot of the timetable."""

    snapshot: StrictStr
    selected: list[StrictStr] = Field(description="Duty IDs, one per crew.")
    uncovered: list[StrictStr] = Field(description="Every leg that no selected duty flies, once each.")
    status: Status


class PlanDocument(BaseModel):
    """The planner's output: the plan for "base", then one per update, in input order."""

    plans: list[Plan]


def parse_input(data: str | bytes | Mapping[str, Any]) -> PlanningInput:
    """Read the input from JSON text or decoded JSON. Raises InputError listing every problem."""
    try:
        if isinstance(data, str | bytes):
            return PlanningInput.model_validate_json(data)
        return PlanningInput.model_validate(data)
    except ValidationError as error:
        raise InputError(describe_errors(error)) from None


def describe_errors(error: ValidationError) -> list[str]:
    """One readable line per problem Pydantic found."""
    lines: list[str] = []
    for detail in error.errors():
        cause = detail.get("ctx", {}).get("error")
        if isinstance(cause, InputError):
            lines.extend(cause.problems)
            continue
        where = _location(detail["loc"])
        lines.append(f"{where}: {detail['msg']}" if where else detail["msg"])
    return lines


def _location(loc: tuple[int | str, ...]) -> str:
    text = ""
    for part in loc:
        if isinstance(part, int):
            text += f"[{part}]"
        else:
            text += f".{part}" if text else part
    return text
