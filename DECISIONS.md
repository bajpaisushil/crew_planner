# Decisions

## a. How the code chooses between competing duties

The choice is made in `choose_duties()` in `src/crew_planner/selection.py`.

- It drops every duty that breaks a rule under the current timetable.
- It tries every combination of one or two of the remaining duties, and skips any combination where two duties share a leg.
- It ranks each combination with `plan_score()`: most legs covered first, then fewest crews, then least total waiting.
- It keeps the best one. A full tie goes to the duties listed first.

It always finds the best combination because it checks every valid plan. With 12 duties and two crews that is at most 78 combinations, so checking them all is fast.

## b. Example: one changed time changes the plan

Input: `examples/decisions_example.json`

| Leg | From → To | Depart | Arrive |
|---|---|---|---|
| L1 | M → N | 10 | 40 |
| L2 | N → P | 55 | 80 |
| L3 | N → Q | 60 | 85 |

Duties: D1 = L1 → L2, D2 = L1 → L3, D3 = L3, D4 = L2.

- **Before: D1 + D3.** Both D1 + D3 and D2 + D4 cover all three legs with two crews. D1 waits 15 minutes at N (40 → 55). D2 waits 20 (40 → 60). Less waiting wins.
- **Change:** L1's arrival moves from 40 to 45.
- **After: D2 + D4.** D1's connection is now 10 minutes (45 → 55), below the 15-minute minimum, so D1 can't be used. D2's connection is exactly 15 minutes (45 → 60), which is still allowed.
- **Rule that forces the switch:** at least 15 minutes between an arrival and the next departure.

Tested in `tests/test_decisions_example.py`.

## c. A design choice and the alternative

- **Chosen:** try every combination of duties.
- **Set aside:** taking the longest duty first (greedy). It is simple, but a long duty can block two shorter duties that together cover more legs. A solver such as OR-Tools would also work, but it is extra setup for a problem this small.
- **Test that catches a mistake:** `test_longest_duty_first_loses_coverage` in `tests/test_selection.py`. There, a 3-leg duty shares a leg with each of two 2-leg duties. Greedy picks the 3-leg duty and covers 3 legs. The right answer is the two 2-leg duties, which cover all 4. If the selection skipped combinations or went greedy, this test would fail.
