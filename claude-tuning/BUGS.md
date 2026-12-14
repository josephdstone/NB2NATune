# Bug flow

Joe 12-14: the start problem should have been fixed before the car left the driveway. Bugs are tracked here and worked strictly by priority.
A lower-priority bug is not worked, and no power or comfort tuning step is built, while a higher-priority bug is open.

## Priorities
| P | Meaning | Examples | Rule |
|---|---|---|---|
| P0 | Car will not start, stalls, or can be damaged (knock, lean WOT, overheating) | no-start, stall after fire, lean at load | Stop everything else. Car stays in the driveway until fixed and verified. |
| P1 | Starts or drives, but below the stock ECU's standard in a way Joe feels every time | start hesitation, weak crank, no knock monitoring before more timing | Worked next. No P2/P3 tuning steps until closed. |
| P2 | Annoying, repeatable, not a safety or start issue | idle hang with clutch in, start flare height, 4-7 s lean hump | Worked after P0/P1 are closed. |
| P3 | Power, efficiency, future work | WOT mixture trim, 97-octane tune, supercharger prep | Only when nothing above is open. |

## Flow
1. **Report**: any message or log that shows a symptom becomes a bug here the same turn (ID, priority, symptom, evidence, owner = Claude).
2. **Triage**: assign the priority above. Unsure between two = the higher.
3. **Reproduce from data**: find it in the logs first (`tools/startcheck.py`, `tools/starts.py`). No fix without a measurement of the symptom. Say plainly when the logs cannot show it and what log is needed.
4. **Root cause**: name the mechanism with numbers from the logs, not a guess. Joe's ruled-out items stay ruled out (fuel pressure, coils, vacuum testing).
5. **Fix**: one numbered tune step in `tools/build_tune.py`, a check in `tools/test_tune.py`, notes in `CLAUDE.md`, commit, push, send the .msq. State what the step does NOT cover.
6. **Verify**: status stays `Fix built` until new logs pass the bug's exit criteria. Only then `Closed`. A failed verify reopens it at the same priority.
7. **Gate before the car leaves the driveway**: run the start gate on the new tune's first logs: `python3 tools/startcheck.py LOGS...` (criteria S1-S6 below). Any FAIL = P0/P1 stays open and the car does not go for a drive.

## Start gate (tools/startcheck.py)
Needs at least 3 hot starts and 1 cold start logged. All must pass:
- S1 fires within 1.0 s of cranking
- S2 no stall in the first 3 s after the fire
- S3 rpm never below 400 after the switch to run
- S4 rpm at +1 s is 850 or more
- S5 flare peak under 1600 rpm hot (CLT 150 F+), 2200 cold
- S6 lost sync count does not rise
Start feel against the stock ECU stays Joe's call; the gate only catches what the logs can show.

## Open bugs
| ID | P | Status | Symptom | Evidence | Fix / next step | Exit criteria |
|---|---|---|---|---|---|---|
| B1 | P0 | Fix built (step 36) | Hot start dies after a weak first fire | 12-13 16:14: two starts switched to run at 388 and 376 rpm, fell to 257 rpm, died, lost sync 31. All starts at 420+ held. | `crankingRPM` 300 -> 400 (AMP value) | 5 consecutive hot starts pass the start gate, incl. a restart within 2 min of shutdown |
| B2 | P1 | Open | Start feels less confident than the stock ECU: rpm sits 480-560 for ~0.3 s after the first fire | 8 hot starts, same on step 28/33/34 tunes; cause not found. Spark held at 12 deg until MAP < 35 kPa; mixture 16 % richer than ASE explains 1-1.8 s after fire | Step 35 trims the rich part only (not proven). Needs a composite/tooth log from the first crank through 2 s | rpm at +1 s >= 850 with no plateau under 500 rpm longer than 0.15 s; Joe confirms it feels like stock |
| B3 | P1 | Open | Cranking only 165-196 rpm at about 10 V | every start since 11-29 | Battery/starter cable voltage drop test (Joe) | cranking >= 200 rpm and >= 10.5 V at the ECU |
| B4 | P1 | Open | No knock monitoring while spark is 30-33 deg at WOT on 91 | `knk_option` Disabled | Find out whether the AMP PNP wires the stock knock sensor; else det cans | Knock input live and read in a pull |
| B5 | P2 | Fix built (step 34) | Idle stays high after a roll to stop with the clutch in | 16:44 log: 1300-1450 rpm held until below 4.9 mph | dashpot adder 7.84 | Roll-to-stop log: idle within 100 rpm of target within 3 s, never under 850 |
| B6 | P2 | Fix built (steps 33-34) | Start flare high (1400-1800 rpm) and lean at 4-7 s | 16:44: peaks 1423/1572/1805, hump 1.08-1.10; 17:20: peak 1526, hump 1.05-1.08 | cranking valve lowered at hot bins | Flare under 1600 and 4-7 s mixture within +-5 % |
| B7 | P2 | Open | A/C on at idle not re-checked on the MS3 | stock ECU nearly stalled with A/C | Next log with A/C on and off at idle | No dip under 850 rpm |
| B8 | P3 | Fix built (steps 29-31) | WOT mixture 7-20 % rich | pullcheck 12-13 | VE trims | Pull log: 12.7-12.9 AFR, fuel factor 0.97-1.03 |
| B10 | P1 | Open | Real spark timing may differ from the displayed value by up to 6 deg (pulley mark off 6 deg from true TDC, direction never confirmed by Joe; the timing-light check used the same mark) | CLAUDE.md 12-02 notes; displayed WOT spark 31-33 deg at 80 kPa on 91 octane with knock input disabled | Confirm the direction with a TDC check, then set `triggerOffset` (4 or 16 files exist, parked). Ties to B4 | Real = displayed timing confirmed; knock monitored |
| B11 | P2 | Open | VE cells raised from the bad-coil logs (steps 27-28) are rich now: 60-100 kPa rows at 700-2600 rpm, and 70 kPa at 2000-4300 rpm (+19 to +29 % vs source, never re-measured). Steady 12-13 data (veweighted): 40 kPa 2000 rpm 0.76, 35 kPa 2000 0.82, 70 kPa 3100 0.83, 80 kPa 3100 0.83, 25-30 kPa 3100 0.85-0.87 of target after EGO | veweighted on 12-13 15:27, 15:52, 16:14 | Rich trims, capped 8 % per step, after B1-B4 close. Idle cells (30/35 kPa x 900/1200) stay (step 33) | Steady factor 0.97-1.03 per cell |
| B12 | P3 | Open | VE table roughness at 80 kPa: 3100 and 3700 rpm lower than the 70 kPa row by 8-14 %; 7000-7500 rpm cells (89.9/89.0/87.6) higher than 6500 (82.9) and never measured | audit 12-14 | Smooth after the next WOT pulls (rich side, no lean risk) | Rows rise or stay level with load |
| B13 | P3 | Open | ASE at 100 F: 270 cycles between 500 (75 F) and 330 (125 F); percent dips 35 -> 38 -> 28 across 100-175 F | audit 12-14; starts at 88-121 F measured 0.93-1.00 of target at 0-7 s, 1.04-1.08 lean at 7-10 s | Raise the 100 F count toward 330 only with evidence of lean at 100 F | 7-10 s within +-5 % |
| B9 | P3 | Parked | 97-octane tune, supercharger prep (700 cc injectors, leak-down) | -- | After B1-B4 closed | -- |

## Closed
- Rough start, weak running, A/C near-stall on the stock ECU: both ignition coils replaced 12-13 (Joe).

## Work plan (agreed 12-14: start problem first, then the next bug in this order)
One bug at a time. A bug moves on only when its exit criteria pass or Joe says to park it. Each phase ends with a commit, a push and BUGS.md updated.

### Phase 1: start problem (B1, then B2, then B3)
1. **B1 verify (tune 14a, step 36).** Joe loads `NB2_tune_2026-12-14a_steps14-36.msq` and logs: 3 hot starts (one restarted within 2 min of shutdown), 1 cold start, 5 consecutive hot starts in total to close. Claude runs `tools/startcheck.py` and `tools/starts.py` on the logs and reports pass/fail per start. Fail = analyse the rpm in the 0.5 s after the switch to run, fix, repeat. Pass = B1 closed.
2. **B2 start hesitation (the 0.3 s plateau after the fire).** Needs one composite/tooth log from the first crank through 2 s of a hot start (TunerStudio tooth logger armed before key-on). Claude checks sync, per-tooth rpm and misfires through the handover, then picks the cause (candidates: injection handover after batch-fire cranking, spark held at 12 deg, dwell cut at the switch) and builds one step. Joe judges the feel against the stock ECU. Exit: B2 criteria met and Joe confirms.
3. **B3 cranking speed (165-196 rpm, about 10 V).** Joe does the voltage-drop test on the battery positive and ground cranking paths with a meter (phone video), and a charged-battery crank. Claude logs the result and compares cranking rpm. Exit: >= 200 rpm and >= 10.5 V.

### Phase 2: timing safety (B10, then B4)
4. **B10 timing mark.** Joe re-checks TDC against the pulley mark and says which way the mark is off (dot past or before the zero tick at piston TDC). Claude sets `triggerOffset` from that using the parked files (`tools/build_offset.py`), re-checks idle and WOT spark, and records it. Exit: real timing = displayed timing.
5. **B4 knock monitoring.** Claude looks up AMP MM0105 documentation for the stock knock-sensor input; if it cannot be used, Joe fits detonation cans or a listening setup. Exit: knock input live and read in a pull. No spark increase before this is closed.

### Phase 3: drivability (B11, then B5, B6, B7)
6. **B11 rich VE cells from the bad-coil logs.** Claude replays veweighted and pullcheck on the newest logs, trims the worst cells first (40 kPa 2000 rpm, 35 kPa 2000, 70/80 kPa 3100, 70 kPa 3700-4300), 8 % cap per step, idle cells untouched. Joe supplies steady cruise and the long 3rd-gear pull logs. Exit: steady factor 0.97-1.03.
7. **B5 idle hang with the clutch in.** Joe does 3 roll-to-stops with the clutch in and notes the clutch times. Exit: idle within 100 rpm of target within 3 s, never under 850.
8. **B6 start flare and 4-7 s lean hump.** Judged from the Phase 1 start logs, no extra drive. Exit: flare under 1600 and 4-7 s mixture within +-5 %.
9. **B7 A/C at idle.** One log with A/C on and off at idle. Exit: no dip under 850.

### Phase 4: polish and future (B12, B13, B8, B9)
10. **B12 VE smoothing** after the pulls in step 6 (rows rise or stay level with load; 7000-7500 rpm cells).
11. **B13 ASE at 100 F** only if the logs show lean at 7-10 s there.
12. **B8 WOT mixture** confirmed on the same pulls (12.7-12.9 AFR).
13. **B9 parked work:** 97-octane tune and supercharger prep, only when B1-B4 and B10 are closed.

### Rules while the plan runs
- No tuning step for a later phase while an earlier phase has an open bug, unless Joe says so.
- Every new tune file passes `tools/test_tune.py` and the start gate before the car is driven.
- Fuel pressure is ruled out; do not suggest it.
