"""Command line: plan a day from a JSON file, or check a plans file against it."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from crew_planner.models import InputError, PlanDocument, parse_input
from crew_planner.replan import PlanValidationError, plan_day
from crew_planner.validator import validate_plans

# Exit codes
OK = 0
REJECTED = 1  # --validate: the plans file was rejected
BAD_INPUT = 2  # unreadable file, invalid JSON, or input that breaks the format
PLANNER_BUG = 3  # the planner produced a plan its validator rejects; nothing is printed to stdout


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="crew-planner",
        description="Choose duties for two crews, then re-plan after each timetable update.",
        epilog="Exit codes: 0 done, 1 plans file rejected, 2 unusable input, 3 planner produced an invalid plan.",
    )
    parser.add_argument("input", help="input JSON file (legs, proposals, updates), or - to read stdin")
    parser.add_argument("--validate", metavar="PLANS", help="check a plans JSON file against the input instead")
    args = parser.parse_args(argv)

    try:
        problem = parse_input(_read(args.input))
        if args.validate:
            errors = validate_plans(json.loads(_read(args.validate)), problem)
            for error in errors:
                print(error, file=sys.stderr)
            if errors:
                return REJECTED
            print("valid")
            return OK
        document = plan_day(problem)
    except InputError as error:
        print("error: the input cannot be planned:", *error.problems, sep="\n  ", file=sys.stderr)
        return BAD_INPUT
    except (OSError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return BAD_INPUT
    except PlanValidationError as error:
        print(f"error: {error}", file=sys.stderr)
        return PLANNER_BUG

    print(format_plans(document))
    return OK


def format_plans(document: PlanDocument) -> str:
    """JSON with one plan per line, as in the brief's example."""
    lines = ",\n".join(f"  {json.dumps(plan.model_dump())}" for plan in document.plans)
    return f'{{"plans": [\n{lines}\n]}}'


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as file:
        return file.read()
