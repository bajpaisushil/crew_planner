"""Reading the input: well-formed documents load, anything else is refused with every problem listed."""

import json
from typing import Any

import pytest

from crew_planner import InputError, parse_input


def leg(leg_id: str, origin: str, destination: str, depart: Any, arrive: Any) -> dict[str, Any]:
    """A leg in its JSON form. Times are untyped so tests can pass malformed values."""
    return {"id": leg_id, "origin": origin, "destination": destination, "depart": depart, "arrive": arrive}


def test_missing_parts_mean_empty():
    problem = parse_input({})
    assert (problem.legs, problem.proposals, problem.updates) == ([], {}, [])


def test_reads_json_text():
    text = json.dumps({"legs": [leg("L1", "A", "B", 0, 20)], "proposals": {"P1": ["L1"]}})
    assert parse_input(text).proposals == {"P1": ["L1"]}


@pytest.mark.parametrize(
    ("data", "problem"),
    [
        pytest.param("{", "Invalid JSON", id="invalid JSON"),
        pytest.param([], "Input should be an object", id="not an object"),
        pytest.param(
            {"legs": [{"id": "L1", "origin": "A", "destination": "B", "depart": 0}]},
            "legs[0].arrive",
            id="missing field",
        ),
        pytest.param({"legs": [leg("L1", "A", "B", 0, 20.5)]}, "legs[0].arrive", id="time not a whole number"),
        pytest.param({"legs": [leg("L1", "A", "B", "0", 20)]}, "legs[0].depart", id="time given as text"),
        pytest.param(
            {"legs": [leg("L1", "A", "B", 0, 20), leg("L1", "B", "C", 40, 60)]},
            "legs[1]: leg L1 is listed twice",
            id="duplicate leg ID",
        ),
        pytest.param(
            {"legs": [leg("L1", "A", "B", 20, 20)]},
            "legs[0]: leg L1 must depart before it arrives",
            id="departure not before arrival",
        ),
        pytest.param({"proposals": {"P1": ["L1"]}}, "proposals.P1: unknown legs L1", id="proposal with an unknown leg"),
        pytest.param(
            {"legs": [leg("L1", "A", "B", 0, 20)], "updates": [{"name": "u", "leg": "L9", "depart": 0, "arrive": 20}]},
            "updates[0]: unknown leg L9",
            id="update for an unknown leg",
        ),
        pytest.param(
            {
                "legs": [leg("L1", "A", "B", 0, 20)],
                "updates": [{"name": "base", "leg": "L1", "depart": 0, "arrive": 25}],
            },
            "updates[0]: name base is 'base' or already used",
            id="update named base",
        ),
    ],
)
def test_refuses_unusable_input(data, problem):
    with pytest.raises(InputError) as caught:
        parse_input(data if isinstance(data, str) else json.dumps(data))
    assert any(problem in line for line in caught.value.problems), caught.value.problems


def test_lists_every_problem_not_just_the_first():
    data = {"proposals": {"P1": ["L1"], "P2": ["L2"]}}
    with pytest.raises(InputError) as caught:
        parse_input(data)
    assert caught.value.problems == ["proposals.P1: unknown legs L1", "proposals.P2: unknown legs L2"]
