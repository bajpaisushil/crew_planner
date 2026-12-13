# Crew planner

Chooses which proposed duties two crews fly, re-plans after each timetable update, and checks every plan with a separate validator before returning it. Written in Python, with a command-line runner and a FastAPI service.

## Setup

Python 3.11 or newer (tested on 3.12, 3.14 and 3.15).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

With [uv](https://docs.astral.sh/uv/) instead: `uv sync --extra dev`, then put `uv run` in front of the commands below. `uv.lock` pins the exact versions the tests were run with.

## Run the planner on a JSON file

```sh
crew-planner examples/input.json        # or: python -m crew_planner examples/input.json
```

```json
{"plans": [
  {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"},
  {"snapshot": "delay-L3", "selected": ["P2", "P4"], "uncovered": ["L3"], "status": "PARTIAL"}
]}
```

To check a plans file against an input with the validator alone:

```sh
crew-planner examples/input.json --validate plans.json
```

Use `-` in place of a file name to read the input from stdin.

Exit codes: `0` done · `1` the plans file was rejected · `2` unusable input (unreadable, invalid JSON, or breaks the format) · `3` the planner produced a plan its own validator rejected (a bug; nothing is printed).

## Run the tests

```sh
pytest
```

Optional checks: `ruff check . && ruff format --check . && mypy`

## HTTP API

```sh
uvicorn crew_planner.api:app --reload   # interactive docs at http://127.0.0.1:8000/docs
```

| Method | Path | Body | Response |
|---|---|---|---|
| `POST` | `/plan` | the input document | `200 {"plans": [...]}`, or `422` if the input breaks the format |
| `POST` | `/validate` | `{"input": <input>, "plans": <plans document>}` | `200 {"valid": true/false, "errors": [...]}` |
| `GET` | `/health` | | `200 {"status": "ok"}` |

```sh
curl -s localhost:8000/plan -H 'content-type: application/json' -d @examples/input.json
```

## Code map

All modules are in `src/crew_planner/`.

| Module | Role |
|---|---|
| `models.py` | Pydantic input and output models; `parse_input()` |
| `rules.py` | `duty_violations()`: legs meet at the same station, connections of at least 15 min, a span of at most 90 min, 1–3 legs |
| `timetable.py` | `snapshots()`: the base timetable, then one per update (updates accumulate) |
| `selection.py` | `choose_duties()` picks the duties; `build_plan()` builds the output entry for one snapshot |
| `replan.py` | `plan_day()`: plans every snapshot and validates each plan before returning it |
| `validator.py` | `validate_plan()` and `validate_plans()`: accept or reject a supplied plan |
| `cli.py`, `api.py` | Command-line and HTTP entry points |

## Behaviour notes

- Both limits are inclusive: a 15-minute connection and a 90-minute span are legal.
- Each snapshot is planned from scratch on the timetable as updated so far.
- A tie on legs, crews and waiting goes to the combination listed first in `proposals`, so the output is deterministic. `selected` follows proposal order; `uncovered` follows the input order of legs.
- A proposal with no legs, more than three legs or a repeated leg counts as an illegal duty: it is never chosen, and the validator rejects a plan that uses it.
- Input that breaks the format is refused, with every problem listed: missing fields, times that are not integers, duplicate or unknown leg IDs, a departure not before its arrival, an update named `base` or a reused update name.
- The validator checks feasibility and reporting only: snapshot label, duty IDs, repeated duties, the crew limit, overlaps, duty legality, the uncovered list and the status. It reports a malformed plan instead of raising.

## Tests for the required cases

| Requirement | Test |
|---|---|
| Exact boundary | `tests/test_rules.py`: `test_connection_of_exactly_15_minutes_is_legal`, `test_connection_of_14_minutes_is_illegal`, `test_span_of_exactly_90_minutes_is_legal`, `test_span_of_91_minutes_is_illegal_even_with_legal_connections`, `test_span_limit_applies_to_a_single_leg` |
| Choosing the longest duty first loses coverage | `tests/test_selection.py::test_longest_duty_first_loses_coverage` |
| A plan that becomes invalid after an update | `tests/test_replanning.py::test_base_plan_is_rejected_once_l3_is_delayed` |
| The changed-time example in DECISIONS.md | `tests/test_decisions_example.py`, with its input in `examples/decisions_example.json` |
