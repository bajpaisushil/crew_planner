"""HTTP API: POST /plan, POST /validate, GET /health."""

from fastapi.testclient import TestClient

from crew_planner import PlanValidationError
from crew_planner import api as api_module
from tests.helpers import example_json

client = TestClient(api_module.app)

EXAMPLE_PLANS = {
    "plans": [
        {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"},
        {"snapshot": "delay-L3", "selected": ["P2", "P4"], "uncovered": ["L3"], "status": "PARTIAL"},
    ]
}


def test_plan_returns_one_plan_per_snapshot():
    response = client.post("/plan", json=example_json())
    assert response.status_code == 200
    assert response.json() == EXAMPLE_PLANS


def test_plan_refuses_unusable_input_with_422():
    response = client.post("/plan", json={"legs": [], "proposals": {"P1": ["L1"]}})
    assert response.status_code == 422
    assert "proposals.P1: unknown legs L1" in response.text


def test_validate_accepts_the_planners_own_output():
    response = client.post("/validate", json={"input": example_json(), "plans": EXAMPLE_PLANS})
    assert response.status_code == 200
    assert response.json() == {"valid": True, "errors": []}


def test_validate_explains_a_rejection():
    stale = {"snapshot": "delay-L3", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"}
    plans = {"plans": [EXAMPLE_PLANS["plans"][0], stale]}
    response = client.post("/validate", json={"input": example_json(), "plans": plans})
    assert response.status_code == 200
    assert response.json() == {
        "valid": False,
        "errors": ["plans[1]: duty P1 is not legal: spans 95 min from L1 departure to L3 arrival; at most 90 allowed"],
    }


def test_validate_reports_a_malformed_plans_document_instead_of_refusing_it():
    response = client.post("/validate", json={"input": example_json(), "plans": "not plans"})
    assert response.json() == {"valid": False, "errors": ['document must be an object with a "plans" list']}


def test_validate_needs_both_input_and_plans():
    assert client.post("/validate", json={"input": example_json()}).status_code == 422


def test_a_planner_bug_is_a_500_not_a_bad_plan(monkeypatch):
    def broken(_problem):
        raise PlanValidationError("base", ["4 duties selected for 2 crews"])

    monkeypatch.setattr(api_module, "plan_day", broken)
    response = client.post("/plan", json=example_json())
    assert response.status_code == 500
    assert response.json() == {"detail": "the planner produced a plan that failed validation"}


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_openapi_schema_builds():
    assert client.get("/openapi.json").status_code == 200
