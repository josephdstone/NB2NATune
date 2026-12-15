# Bug flow

The owner 12-14: the start problem should have been fixed before the car left the driveway. Bugs are tracked here and worked strictly by priority.
A lower-priority bug is not worked, and no power or comfort tuning step is built, while a higher-priority bug is open.

## Priorities
| P | Meaning | Examples | Rule |
|---|---|---|---|
| P0 | Car will not start, stalls, or can be damaged (knock, lean WOT, overheating) | no-start, stall after fire, lean at load | Stop everything else. Car stays in the driveway until fixed and verified. |
| P1 | Starts or drives, but below the stock ECU's standard in a way the owner feels every time | start hesitation, weak crank, no knock monitoring before more timing | Worked next. No P2/P3 tuning steps until closed. |
| P2 | Annoying, repeatable, not a safety or start issue | idle hang with clutch in, start flare height, 4-7 s lean hump | Worked after P0/P1 are closed. |
| P3 | Power, efficiency, future work | WOT mixture trim, 97-octane tune, supercharger prep | Only when nothing above is open. |

## Flow
1. **Report**: any message or log that shows a symptom becomes a bug here the same turn (ID, priority, symptom, evidence, owner = Claude).
2. **Triage**: assign the priority above. Unsure between two = the higher.
3. **Reproduce from data**: find it in the logs first (`tools/startcheck.py`, `tools/starts.py`). No fix without a measurement of the symptom. Say plainly when the logs cannot show it and what log is needed.
4. **Root cause**: name the mechanism with numbers from the logs, not a guess. The owner's ruled-out items stay ruled out (fuel pressure, coils, vacuum testing).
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
Start feel against the stock ECU stays the owner's call; the gate only catches what the logs can show.

## Open bugs
| ID | P | Status | Symptom | Evidence | Fix / next step | Exit criteria |
|---|---|---|---|---|---|---|
| B1 | P0 | 12-15 cold start 42 F on 15g: ran, no stall, flare 1979; S1 FAIL 2.00 s from a slow sync (first injection at 0.94 s vs 0.40 s on every earlier cold start), fire after the first injection unchanged (0.40 s; run mode 1.07 vs 1.06 s), 1 miss then clean, AFR 0.90/0.82 (was 0.83/0.77). Fix built (step 36); 5 hot starts since 12-14 10:45 (CLT 144-172 F) with no stall; full gate passed on the last 3 (11:02, 11:12 x2, 11:20, tune 14c); restart within 2 min passed on the 12-14 11:25 log (restarts 3 s and 20 s after shutdown, both PASS); warm start at CLT 85 F on 12-14 14:54 (tune 14d) passed: fire 0.80 s, first-run rpm 479; cold start at 55 F on 12-14 20:57 (Drive log) ran but fired late: 1.13 s (S1 FAIL), 68 F start 0.73 s PASS; cold starts 37/55 F rich after the fire (0.78 of target) and slow from first injection to fire (0.60-0.67 s vs 0.20-0.40 hot): step 49 (15e) cuts cold cranking fuel x 0.80; next: cold start on 15e with the tooth logger; see B14 for a possible root cause | Hot start dies after a weak first fire | 12-13 16:14: two starts switched to run at 388 and 376 rpm, fell to 257 rpm, died, lost sync 31. All starts at 420+ held. | `crankingRPM` 300 -> 400 (AMP value) | 5 consecutive hot starts pass the start gate, incl. a restart within 2 min of shutdown |
| B15 | P2 | Open (found 12-14 VVT review; mechanism unproven). Timing check: the 0.3 s plateau (rpm 440-550 at +0.0 to +0.3 s) happens before the cam has a valid reading (about +0.4 s) and also on the quiet-cam start (11:25 first, 445 -> 510 rpm), so the cam is not its cause (B2 stays open). The cam bump at +0.9-1.4 s may add to the flare after it (rpm 1500-2000 vs 1200 on quiet starts), unproven | 12-15 cold starts (37 F 10:45, 55 F 20:57, both after a 30-37 s wait): the 2000 rpm cold fast idle sits in the 1600-2000 rpm cam ramp, target 16-17 deg at +2.0-2.2 s, cam held at -3 deg with duty 78-86 % (cold oil), then 33-37 deg at +2.6-3.2 s (25-30 deg past a 7 deg target), settled by +4 s; rpm 2028 -> 1900 meanwhile. Step 49 does not touch it. Cam swings 28-42 deg above its target about 1-1.5 s after the fire on 8 of 10 starts logged 12-14, when rpm flares to 1355-1891; the 2 starts logged within 3 s of key-on/shutdown (11:25 first two) show no cam movement (max duty 22-23 %) and rpm +1 s of 1168 / 918 | 10:45 (x3), 11:02, 11:12 (x2), 11:20, 11:25 (#3, CLT 186: 39 deg), 14:54 (37 deg); `vvt_startdelay` is 10 s (AMP 1.0) but the cam is driven within 1 s of the fire when the engine was keyed on 20+ s earlier, i.e. in the logger-armed procedure; at +0.5 s the target is 5-12 deg (1600 rpm column, 100 % row = 13 deg during cranking, then the 1600-2000 rpm ramp as rpm flares) and duty reaches 85-94 % | Test: 3 starts with the key turned straight to start (no wait), compare cam excursion and flare. If the excursion is only in the wait-then-crank procedure it is a test artifact; if not, candidate step: cam target 0 below 2000 rpm for the first seconds | No cam excursion above 5 deg in the first 8 s of a start and flare under 1600 |
| B14 | P2 | Open, downgraded: the 556 s capture (12-14 11:11:52, upload ba7e5156) shows 36 sync drops only in the first 37 s after the start (almost exactly 1.0 s apart, 1.8-27.1 s then 30.1-36.8 s) and 1 drop in the next 519 s; lost sync count 0, idle steady. Warm-up-window effect, not a running fault. (new 12-14; the owner: cam sensor new, nothing near the sensors touched since 12-13; the 11:11 capture has 273 rows/s at idle against 87-90 in the 12-13 captures, so it may be a different logger mode or extra edges, repeat it the same way as 15:22 before drawing a conclusion; the longer 77 s save of the same capture shows the drops stop at 37.3 s after the start and the sync flag stays 1 through 77 s, so it is a warm-up-window effect or capture artifact, not continuous; the mlg shows nothing else changing there except EGO closed loop engaging at about 30 s and settling by about 36 s) | Composite-logger Sync flag drops about once a second (30-50 ms each): 36 drops in 37 s in the 11:11:52 hot-start capture, against 2 in 18 min (12-13 15:22) and 2 in 47 s (12-13 16:36 idle). Each drop follows a tooth that arrives about 11 ms early. ECU lost sync count stays 0 and idle is steady (rpm sd 12), so the effect on running is not visible. Same signature as the 12-01 capture taken before the cam sensor was replaced (drops every ~0.8 s, once per 14-17 revolutions). The failed hot starts at 16:14 ended in lost sync reason 31 (cam not seen) | /root/.claude uploads 2026-12-14_11.11.52.csv; CLAUDE.md 12-01 capture note | Check the cam and crank sensor connectors, wiring and grounds (heat-related at hot restart); repeat a composite capture cold and hot; compare the cam signal. Tune is not a lead | Composite capture of 60 s idle after a hot start with at most 2 sync drops |
| B2 | P1 | Tune 15c (step 46, spark prediction off) on the car 12-14 21:43, 4 hot starts: event 1 after the fire now GAINS rpm on both tooth-logged starts (+10, +15; every earlier tooth-logged start lost rpm there). Start 1: 0 misses in the first 12 events (first clean one); start 2: 2 misses (events 3-4). AFR 0.3-1.0 s 10.1-11.3 (still rich), rpm at +1 s 1466-1675, fire 0.53-0.73 s. Idle before EGO 14.7-15.0 (was 15.2-15.6). The owner: still a stumble. Step 48 (tune 15d): hot cranking fuel a further 10 % (125-225 F). Next: 3 hot starts on 15d, tooth logger armed after key-on, before cranking | Start feels less confident than the stock ECU: rpm sits 440-580 for ~0.3 s after the first fire | Tooth logs 12-13 16:36 and 12-14 11:11 (x2), per 180 deg firing event: 4-6 MISSING fires in the first 12 events after the first fire, on different cylinders each start (follows the order after the fire, not a cylinder or coil pair), then every event fires. 12-13 15:22 (68 F) missed 1 then fired every event. AFR in that window 9.3-10.4 (warm/hot) vs 11.5-12 (clean 68 F start): rich misfire. Cranking PW model (49 cranks, within 2 %): 0.5 x taper x crankPct x reqFuel + dead time, no baro term, so AMP's sea-level crank table is 25 % rich at 6,000 ft. Rejected: ASE cut (undoes step 25). Parked: 14g altcrank, 14h batch off | Step 44: crankPctTable 100-225 F x 0.80 (cold bins unchanged). Steps 35/37 (VE) did not move the window | Tooth logger armed after key-on, before cranking + datalog, 3 hot starts: missing fires in the first 12 events <= 1, AFR 0.3-1.0 s after the fire >= 11, fire within 1.0 s, rpm at +1 s >= 850; the owner confirms it feels like stock |
| B3 | P1 | Open | Cranking only 165-196 rpm at about 10 V; 12-14 10:45 cold start (37 F) cranked 141 rpm at 10.0 V for 1.47 s | every start since 11-29 | Battery/starter cable voltage drop test (The owner) | cranking >= 200 rpm and >= 10.5 V at the ECU |
| B4 | P1 | Open (step 40, tune 14e: 80 kPa row and 70/75 kPa rows above 2600 rpm returned to the AMP base, MAT retard guard from 110 F) | No knock monitoring while spark is 30-33 deg at WOT on 91 | `knk_option` Disabled | Find out whether the AMP PNP wires the stock knock sensor; else det cans. 12-15: AMP's MM0105 rear option connector brings out Knock Sensor 2 (pin B) only, so input 1 is probably on the OE harness to the factory sensor (inference; confirm with AMP or a block-tap test). See `engine-timing-master` | Knock input live and read in a pull |
| B5 | P2 | Step 34 did not fix it. 12-14 14:54: coast valve 43-47 % (n=11,591) vs 24 % at a stop, follows MAT because the idle initial-value table is looked up by MAT (AMP default). Step 41 (tune 14f) uses CLT: experiment | Idle stays high after a roll to stop with the clutch in | 16:44 log: 1300-1450 rpm held until below 4.9 mph | dashpot adder 7.84 | Roll-to-stop log: idle within 100 rpm of target within 3 s, never under 850 |
| B6 | P2 | Fix built (steps 33-34, 38; IACV whistle after start reported 12-14 11:02, valve above 40 % for 6.7 s); 12-14 10:45 hot flares 1759 / 1774 rpm at CLT 160 / 172 F, over the 1600 gate (17:20 on step 34 was 1526 at CLT 174) | Start flare high (1400-1800 rpm) and lean at 4-7 s | 16:44: peaks 1423/1572/1805, hump 1.08-1.10; 17:20: peak 1526, hump 1.05-1.08 | cranking valve lowered at hot bins | Flare under 1600 and 4-7 s mixture within +-5 % |
| B7 | P2 | Open | A/C on at idle not re-checked on the MS3 | stock ECU nearly stalled with A/C | Next log with A/C on and off at idle | No dip under 850 rpm |
| B8 | P3 | Fix built (steps 29-31) | WOT mixture 7-20 % rich | pullcheck 12-13 | VE trims | Pull log: 12.7-12.9 AFR, fuel factor 0.97-1.03 |
| B11 | P2 | Open | VE cells raised from the bad-coil logs (steps 27-28) are rich now: 60-100 kPa rows at 700-2600 rpm, and 70 kPa at 2000-4300 rpm (+19 to +29 % vs source, never re-measured). Steady 12-13 data (veweighted): 40 kPa 2000 rpm 0.76, 35 kPa 2000 0.82, 70 kPa 3100 0.83, 80 kPa 3100 0.83, 25-30 kPa 3100 0.85-0.87 of target after EGO | veweighted on 12-13 15:27, 15:52, 16:14 | Step 37 (12-14, startup work): 45-80 kPa x 1200/1400 rpm x 0.90; rest after B1-B4 close, capped 8-10 % per step. Idle cells (30/35 kPa x 900/1200) stay (step 33) | Steady factor 0.97-1.03 per cell |
| B12 | P3 | Close: the 14:54 pull shows fuel factor 1.000/1.002 at 80 kPa 3100/3700 rpm, the dip is real; 7200/7500 rpm cells are above the 7000 cut | VE table roughness at 80 kPa: 3100 and 3700 rpm lower than the 70 kPa row by 8-14 %; 7000-7500 rpm cells (89.9/89.0/87.6) higher than 6500 (82.9) and never measured | audit 12-14 | Smooth after the next WOT pulls (rich side, no lean risk) | Rows rise or stay level with load |
| B13 | P3 | Open | ASE at 100 F: 270 cycles between 500 (75 F) and 330 (125 F); percent dips 35 -> 38 -> 28 across 100-175 F | audit 12-14; starts at 88-121 F measured 0.93-1.00 of target at 0-7 s, 1.04-1.08 lean at 7-10 s | Raise the 100 F count toward 330 only with evidence of lean at 100 F | 7-10 s within +-5 % |
| B9 | P3 | Parked | 97-octane tune, supercharger prep (700 cc injectors, leak-down) | -- | After B1-B4 closed | -- |

## Owner-requested features
| ID | Status | Feature | Verify | Done when |
|---|---|---|---|---|
| F1 | Parked 12-15 (the owner: remove for now; tune 15g has it Off; rebuild with NB2_LAUNCH=1) - was built as step 50, tune 15f | Launch control on the OE clutch switch (Digital Switched In 1): 4000 rpm fuel-cut limit, 200 rpm soft zone at 3 deg, armed only at a standstill (< 4.92 mph) with throttle > 20 % | Key on: "Launch in" lights only with the clutch down. One logged launch: rpm held 3800-4000 with the clutch in, normal after release | Indicator follows the pedal; logged launch holds the limit; no limiter activity in normal driving logs |

## Closed
- B10 (P1) timing mark 6 deg: The owner did the TDC check 12-14 and says timing is good; `triggerOffset` stays 10 (crank_timing 10). Closed on his word; no mark reading recorded.
- Rough start, weak running, A/C near-stall on the stock ECU: both ignition coils replaced 12-13 (The owner).

## Work plan (agreed 12-14: start problem first, then the next bug in this order)
One bug at a time. A bug moves on only when its exit criteria pass or the owner says to park it. Each phase ends with a commit, a push and BUGS.md updated.

### Phase 1: start problem (B1, then B2, then B3)
1. **B1 verify (tune 14a, step 36).** the owner loads `NB2_tune_2026-12-14a_steps14-36.msq` and logs: 3 hot starts (one restarted within 2 min of shutdown), 1 cold start, 5 consecutive hot starts in total to close. Claude runs `tools/startcheck.py` and `tools/starts.py` on the logs and reports pass/fail per start. Fail = analyse the rpm in the 0.5 s after the switch to run, fix, repeat. Pass = B1 closed.
2. **B2 start hesitation (the 0.3 s plateau after the fire).** Needs one composite/tooth log from the first crank through 2 s of a hot start (TunerStudio tooth logger armed after key-on, before cranking). Claude checks sync, per-tooth rpm and misfires through the handover, then picks the cause (candidates: injection handover after batch-fire cranking, spark held at 12 deg, dwell cut at the switch) and builds one step. The owner judges the feel against the stock ECU. Exit: B2 criteria met and the owner confirms.
3. **B3 cranking speed (165-196 rpm, about 10 V).** the owner does the voltage-drop test on the battery positive and ground cranking paths with a meter (phone video), and a charged-battery crank. Claude logs the result and compares cranking rpm. Exit: >= 200 rpm and >= 10.5 V.

### Phase 2: timing safety (B4; B10 closed 12-14)
4. ~~B10 timing mark~~ closed 12-14 (The owner checked TDC; offset stays 10).
5. **B4 knock monitoring.** Claude looks up AMP MM0105 documentation for the stock knock-sensor input; if it cannot be used, the owner fits detonation cans or a listening setup. Exit: knock input live and read in a pull. No spark increase before this is closed.

### Phase 3: drivability (B11, then B5, B6, B7)
6. **B11 rich VE cells from the bad-coil logs.** Claude replays veweighted and pullcheck on the newest logs, trims the worst cells first (40 kPa 2000 rpm, 35 kPa 2000, 70/80 kPa 3100, 70 kPa 3700-4300), 8 % cap per step, idle cells untouched. The owner supplies steady cruise and the long 3rd-gear pull logs. Exit: steady factor 0.97-1.03.
7. **B5 idle hang with the clutch in.** the owner does 3 roll-to-stops with the clutch in and notes the clutch times. Exit: idle within 100 rpm of target within 3 s, never under 850.
8. **B6 start flare and 4-7 s lean hump.** Judged from the Phase 1 start logs, no extra drive. Exit: flare under 1600 and 4-7 s mixture within +-5 %.
9. **B7 A/C at idle.** One log with A/C on and off at idle. Exit: no dip under 850.

### Phase 4: polish and future (B12, B13, B8, B9)
10. **B12 VE smoothing** after the pulls in step 6 (rows rise or stay level with load; 7000-7500 rpm cells).
11. **B13 ASE at 100 F** only if the logs show lean at 7-10 s there.
12. **B8 WOT mixture** confirmed on the same pulls (12.7-12.9 AFR).
13. **B9 parked work:** 97-octane tune and supercharger prep, only when B1-B4 are closed.

### Rules while the plan runs
- No tuning step for a later phase while an earlier phase has an open bug, unless the owner says so.
- Every new tune file passes `tools/test_tune.py` and the start gate before the car is driven.
- Fuel pressure is ruled out; do not suggest it.
