---
name: bug-flow
description: Run the NB2 tune bug process - log a problem as a prioritized bug in claude-tuning/BUGS.md, work them in phase order, and close them only against their pass criteria. Use for any new complaint (hard start, stumble, idle hang, flare, whistle, lean/rich), when asked what to work on next, or when updating status after a log.
---

# Bug flow

The owner's rule: the base of the tune (a confident start, like the stock ECU) comes before everything else. Bugs are tracked and worked by priority. Source of truth: `claude-tuning/BUGS.md`.

## Priorities
- **P0** car will not start/run or can be damaged (stalls, lean at load, no sync).
- **P1** a start/idle/safety quality issue that blocks further tuning (start hesitation, cranking speed, knock monitoring).
- **P2** drivability (idle hang, flare, A/C idle, rich cells).
- **P3** polish.
Work order: Phase 1 start (B1-B3) -> Phase 2 timing safety (B4) -> Phase 3 drivability -> Phase 4 polish. No later-phase tune step while an earlier phase has an open bug unless the owner says so.

## Handling a new problem
1. **Reproduce in data**: the log/start gate (`tools/startcheck.py`), not a story. Name the mechanism with numbers; if unproven, write "unproven".
2. **Respect the ruled-out list** (fuel pressure, coils, TDC/timing, vacuum/leak tests, plug pulls).
3. **One bug, one change**: a numbered step with a test (tune-change skill). Do not stack unrelated changes.
4. **Pass criteria first**: write the measurable check before the fix (e.g. start gate S1-S6; roll-to-stop within 100 rpm of target in 3 s, never under 850).
5. **Verify on the next log**, update BUGS.md (count, result), commit, push.
6. **Close** only when the criteria pass on fresh data; otherwise keep it open and say what is missing.

## Start gate (S1-S6)
Fire within 1.0 s; no stall 3 s after the fire; rpm never below 400 after the switch to run; rpm at +1 s at least 850; flare under 1600 hot (CLT 150 F+) / 2200 cold; lost-sync count flat. B1 closes after 5 hot starts, a restart within 2 min and a true cold start (below 60 F) pass.

Related: start-idle, log-triage, tune-change.
