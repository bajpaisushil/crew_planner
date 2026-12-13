"""HTTP API. Run with: uvicorn crew_planner.api:app (interactive docs at /docs)."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from crew_planner.models import PlanDocument, PlanningInput
from crew_planner.replan import PlanValidationError, plan_day
from crew_planner.validator import validate_plans

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Crew planner",
    version="1.0.0",
    summary="Choose duties for two crews and re-plan after timetable updates.",
)


class ValidationRequest(BaseModel):
    input: PlanningInput
    plans: Any = Field(
        description="A plans document such as POST /plan returns. Left untyped so that the validator, "
        "not request parsing, reports what is wrong with it."
    )


class ValidationResult(BaseModel):
    valid: bool
    errors: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/plan")
def plan(problem: PlanningInput) -> PlanDocument:
    """Plan the base timetable, then re-plan after each update. Every plan is validated before it is returned."""
    return plan_day(problem)


@app.post("/validate")
def validate(body: ValidationRequest) -> ValidationResult:
    """Check a plans document against an input. A legal plan passes even when a better one exists."""
    errors = validate_plans(body.plans, body.input)
    return ValidationResult(valid=not errors, errors=errors)


@app.exception_handler(PlanValidationError)
async def planner_bug(_request: Request, error: Exception) -> JSONResponse:
    logger.error("refusing to return an invalid plan: %s", error)
    return JSONResponse(status_code=500, content={"detail": "the planner produced a plan that failed validation"})
