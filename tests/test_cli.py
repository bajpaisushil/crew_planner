"""Command line: plan a file, validate a plans file, and fail cleanly on unusable input."""

import io
import json
import os
import subprocess
import sys

import pytest

from crew_planner.cli import main
from tests.helpers import EXAMPLE_FILE, ROOT

EXPECTED_OUTPUT = """\
{"plans": [
  {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"},
  {"snapshot": "delay-L3", "selected": ["P2", "P4"], "uncovered": ["L3"], "status": "PARTIAL"}
]}
"""


def test_plans_the_example_file(capsys):
    assert main([str(EXAMPLE_FILE)]) == 0
    assert capsys.readouterr().out == EXPECTED_OUTPUT


def test_reads_the_input_from_stdin(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(EXAMPLE_FILE.read_text(encoding="utf-8")))
    assert main(["-"]) == 0
    assert capsys.readouterr().out == EXPECTED_OUTPUT


def test_validate_accepts_the_planners_own_output(tmp_path, capsys):
    plans = tmp_path / "plans.json"
    plans.write_text(EXPECTED_OUTPUT, encoding="utf-8")
    assert main([str(EXAMPLE_FILE), "--validate", str(plans)]) == 0
    assert capsys.readouterr().out == "valid\n"


def test_validate_rejects_a_plan_that_ignores_the_delay(tmp_path, capsys):
    stale = {"snapshot": "delay-L3", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"}
    base = {"snapshot": "base", "selected": ["P1", "P4"], "uncovered": [], "status": "COMPLETE"}
    plans = tmp_path / "plans.json"
    plans.write_text(json.dumps({"plans": [base, stale]}), encoding="utf-8")
    assert main([str(EXAMPLE_FILE), "--validate", str(plans)]) == 1
    assert capsys.readouterr().err == (
        "plans[1]: duty P1 is not legal: spans 95 min from L1 departure to L3 arrival; at most 90 allowed\n"
    )


@pytest.mark.parametrize(
    "content",
    [
        pytest.param('{"legs": [', id="invalid JSON"),
        pytest.param('{"proposals": {"P1": ["L1"]}}', id="unknown leg"),
    ],
)
def test_unusable_input_exits_with_2(tmp_path, capsys, content):
    path = tmp_path / "input.json"
    path.write_text(content, encoding="utf-8")
    assert main([str(path)]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith("error: the input cannot be planned:")


def test_missing_file_exits_with_2(tmp_path, capsys):
    assert main([str(tmp_path / "missing.json")]) == 2
    assert "No such file" in capsys.readouterr().err


def test_runs_as_a_module():
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    result = subprocess.run(
        [sys.executable, "-m", "crew_planner", str(EXAMPLE_FILE)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert (result.returncode, result.stdout) == (0, EXPECTED_OUTPUT)
