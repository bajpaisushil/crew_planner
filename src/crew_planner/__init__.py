"""Plan a day with two crews: choose proposed duties, re-plan after timetable updates, validate every plan."""

from crew_planner.models import (
    BASE,
    COMPLETE,
    PARTIAL,
    InputError,
    Leg,
    Plan,
    PlanDocument,
    PlanningInput,
    TimeUpdate,
    parse_input,
)
from crew_planner.replan import Planner, PlanValidationError, plan_day
from crew_planner.rules import (
    CREWS,
    MAX_DUTY_LEGS,
    MAX_SPAN,
    MIN_CONNECTION,
    duty_violations,
    is_legal_duty,
    waiting_minutes,
)
from crew_planner.selection import build_plan, choose_duties
from crew_planner.timetable import Snapshot, snapshots
from crew_planner.validator import validate_plan, validate_plans

__all__ = [
    "BASE",
    "COMPLETE",
    "CREWS",
    "MAX_DUTY_LEGS",
    "MAX_SPAN",
    "MIN_CONNECTION",
    "PARTIAL",
    "InputError",
    "Leg",
    "Plan",
    "PlanDocument",
    "PlanValidationError",
    "Planner",
    "PlanningInput",
    "Snapshot",
    "TimeUpdate",
    "build_plan",
    "choose_duties",
    "duty_violations",
    "is_legal_duty",
    "parse_input",
    "plan_day",
    "snapshots",
    "validate_plan",
    "validate_plans",
    "waiting_minutes",
]
