"""Duty rules: legs meet at the same station, connections of at least 15 minutes, a span of at most 90."""

from crew_planner import Leg, duty_violations, is_legal_duty, waiting_minutes
from tests.helpers import leg, timetable


def three_legs(last_arrival: int) -> dict[str, Leg]:
    """The worked example's P1 legs: 0 -> 90 with two 15-minute connections, unless L3 arrives later."""
    return timetable(leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55), leg("L3", "C", "D", 70, last_arrival))


def test_connection_of_exactly_15_minutes_is_legal():
    legs = timetable(leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 35, 55))
    assert duty_violations(["L1", "L2"], legs) == []


def test_connection_of_14_minutes_is_illegal():
    legs = timetable(leg("L1", "A", "B", 0, 20), leg("L2", "B", "C", 34, 54))
    assert duty_violations(["L1", "L2"], legs) == ["14 min from L1 arrival to L2 departure; at least 15 needed"]


def test_consecutive_legs_must_meet_at_the_same_station():
    legs = timetable(leg("L1", "A", "B", 0, 20), leg("L2", "C", "D", 40, 60))
    assert duty_violations(["L1", "L2"], legs) == ["L1 arrives at B but L2 departs from C"]


def test_legs_are_flown_in_the_order_the_duty_lists_them():
    legs = timetable(leg("L1", "A", "B", 0, 20), leg("L2", "B", "A", 40, 60))
    assert is_legal_duty(["L1", "L2"], legs)
    assert not is_legal_duty(["L2", "L1"], legs)


def test_span_of_exactly_90_minutes_is_legal():
    assert duty_violations(["L1", "L2", "L3"], three_legs(90)) == []


def test_span_of_91_minutes_is_illegal_even_with_legal_connections():
    assert duty_violations(["L1", "L2", "L3"], three_legs(91)) == [
        "spans 91 min from L1 departure to L3 arrival; at most 90 allowed"
    ]


def test_waiting_counts_towards_the_span():
    # 60 minutes in the air, but a 40-minute wait makes the duty 100 minutes long.
    legs = timetable(leg("L1", "A", "B", 0, 30), leg("L2", "B", "C", 70, 100))
    assert not is_legal_duty(["L1", "L2"], legs)


def test_span_limit_applies_to_a_single_leg():
    assert is_legal_duty(["L1"], timetable(leg("L1", "A", "B", 100, 190)))
    assert not is_legal_duty(["L1"], timetable(leg("L1", "A", "B", 100, 191)))


def test_a_duty_has_one_to_three_legs():
    legs = timetable(
        leg("L1", "S1", "S2", 0, 5),
        leg("L2", "S2", "S3", 20, 25),
        leg("L3", "S3", "S4", 40, 45),
        leg("L4", "S4", "S5", 60, 65),
    )
    assert is_legal_duty(["L1", "L2", "L3"], legs)
    assert duty_violations(["L1", "L2", "L3", "L4"], legs) == ["has 4 legs; a duty has 1 to 3"]
    assert not is_legal_duty([], legs)


def test_a_duty_cannot_repeat_a_leg():
    assert not is_legal_duty(["L1", "L1"], timetable(leg("L1", "A", "A", 0, 10)))


def test_waiting_is_the_sum_of_the_gaps_between_consecutive_legs():
    legs = timetable(leg("L1", "A", "B", 0, 10), leg("L2", "B", "C", 25, 35), leg("L3", "C", "D", 60, 70))
    assert waiting_minutes(["L1", "L2", "L3"], legs) == 15 + 25
    assert waiting_minutes(["L1"], legs) == 0
