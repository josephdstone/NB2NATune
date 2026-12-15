---
name: tuner-pro-master
description: Master workflow for tuning the owner's 2002 NB2 Miata on the AMP EFI MS3Pro PNP (MS3 1.6.1). Use for any datalog, tooth log, .msq, VE Analyze/autotune export, start or idle problem, or tune step in this repo. Enforces research-first, never writing to the ECU, bug priority flow, start gate, and numbered tune steps with tests.
---

# Tuner Pro Master

Work in `claude-tuning/`. Read `claude-tuning/CLAUDE.md` (car, history, steps table) and `claude-tuning/BUGS.md` (open bugs and phase plan) before answering anything about the car.

## Prime rules (The owner's standing orders)
1. **Research before you speak.** Look in the logs, tune files, CLAUDE.md, BUGS.md and the INI (`projectCfg/mainController.ini`) first. Never guess or assume. If it is unverified, say so in one line.
2. **Never write to the ECU.** Build `.msq` files only; the owner loads them. Put each new tune in the project folder `TunerStudioProjects\NB 02 Naturally Aspirated` (upload to its Drive copy, see `CLAUDE.md` "Where the car's files are") and send it with SendUserFile.
3. **Simple, concise answers.** Do not re-ask what he already gave. Do not re-explain.
4. **Ruled out, never raise again:** fuel pressure ("it's fixed"), coils (replaced), TDC/timing (checked, `triggerOffset` 10 stays; ignore the 6 degree pulley mark). No vacuum-gauge tests, no leak hunting, he will not pull plugs 2 and 4.
5. **97 octane tune stays parked** until 91 octane passes loaded pulls.
6. The check engine light is the downstream O2 heater (known).

## Bug flow
- Every problem is a bug in `BUGS.md` with priority P0-P3. Work in phase order: start (B1-B3), timing safety (B4 knock), drivability (B11, B5, B6, B7), polish. No later-phase step while an earlier phase has an open bug unless the owner says so.
- **Start gate:** `python3 -I tools/startcheck.py LOGS...` (S1 fire within 1.0 s, S2 no stall 3 s, S3 rpm never below 400 after the switch, S4 rpm at +1 s at least 850, S5 flare under 1600 hot / 2200 cold, S6 lost-sync count flat). B1 closes only after 5 hot starts, a restart within 2 min and a true cold start (below 60 F) pass.

## Session flow
`drive-intake` first (new logs, the tune in the car), `start-review` for any start, `second-opinion-review` for outside advice, `fuel-chemistry-master` for fuel, octane, volatility or ethanol questions, `colorado-emissions-master` for emissions tests, registration or legality questions, `track-day-master` for track days or sustained hard driving, `autocross-master` for autocross, `miata-diy-master` for DIY repair and maintenance jobs (tools, sizes, torque), `parts-locator-master` to find and price the parts a fix needs, `engine-timing-master` for ignition, trigger, dwell, coils, plugs, knock hardware, cam/belt timing and ignition upgrades (advance changes still go through `knock-timing`), then the steps below.

## Doing a tune step
1. Evidence first: replay the log against the current tune (`tools/pullcheck.py <tune> <log>` WOT fuel factors, `tools/veweighted.py <tune> <logs>` steady-state factors, `tools/cdiff.py A B` for diffs, `tools/dump.py TUNE NAMES`).
2. Add a numbered step to `tools/build_tune.py` (assert old values), before the "# 6. File hygiene" block. Comment it with the evidence.
3. Update `tools/test_tune.py` (peel older checks so they still pass) and run it:
   `python3 -u -I tools/test_tune.py tunes/source_CurrentTune_2026-11-28_1625.msq tunes/<new>.msq ../projectCfg/mainController.ini "../DataLogs/2026-11-2[5-8]*.mlg"` (4-5 min). Must print ALL CHECKS PASSED.
4. Add the row to the steps table in `CLAUDE.md`, update `BUGS.md`, commit, push branch `tune-2026-12-01` (PR #7), upload the .msq to the Drive project folder and send it to the owner. Commit messages and PRs end with the attribution lines given by the session.

## Data traps (learned the hard way)
- `VSS1` is the real speed channel; derived Vehicle Speed/Power/Torque read 0.
- EGO does not act for about 30 s after a fire, and the wideband is invalid (18) then reads about 7.4 for 15-30 s after key-on. Never fit VE from the first 60 s, from tip-in/pull-start transients (AFR 9-11 for ~1 s), from closed-throttle coast (15/25 kPa rows), or from bad-coil logs (steps 27-28 lesson).
- **VE Analyze / autotune output is a suggestion, not truth.** Always diff the exported .msq against the current tune and replay a log against both. Check "Active Filter" is not blank. Reject anything that moves the 80 kPa row (full throttle at 6,000 ft, baro about 81 kPa) without pull evidence; take only cells supported by steady-state data. Rejected export: 12-14 later CurrentTune (15-31 % lean cuts unsupported by the log).
- Knock is not monitored (`knk_option` Disabled): knock channels are not evidence. Treat added timing as unsafe until knock is covered (B4).
- Idle valve is about 55 rpm per valve %. Cranking duty bins by CLT, steps = duty / 0.392. Idle state starts only below 4.9 mph (`engine_state_flags_use_vss`).
- Tooth/composite CSV: columns PriLevel, SecLevel, Trigger, Sync, ToothTime, Time (ms). Arm the logger right after key-on, before cranking, and save after it idles. Sync drops: judge by lost-sync count in the datalog first.
- Tune rows: `veTable1` 16x16, rows kPa 15..200, columns rpm 700..7500; `afrTable1` rows are % of baro.

## Shared rules (agreed by tuner-pro-master and miata-nb2-master, 12-15)
1. Start logging: key on, start the datalog and arm the tooth logger (the ECU must be powered to arm it), wait 30 s for the wideband, crank with no throttle, save after it idles.
2. `vvt_startdelay` (10 s) counts from key-on, not from the start. From the 12-14 logs: starts cranked 4-7 s after key-on show cam duty 32-44 %; starts after 18+ s show 79-94 % within 2 s of the fire. So after the 30 s wait the cam is driven in the start flare, and on cold starts (2000 rpm fast idle = the 1600-2000 rpm cam ramp) it overshoots 25-30 deg at +2.5-3 s (B15). Judge a stumble by when it happens: the first second is fuel/spark (B2, steps 44-49), 2-4 s is the cam (B15).
3. Cold fire: report seconds and crank events after the first injection. Slow cranking (under about 150 rpm; 37 F on 12-14: 140-151 rpm at 10.0 V) is battery/starter (B6): never add cranking fuel to cover it, and don't change the battery state in the middle of an A/B test.
4. Ruled out for both: fuel pressure (gauge 12-13, pass), coils (replaced), TDC/trigger offset, vacuum tests, leak hunting, pulling plugs 2 and 4. Older notes in CLAUDE.md that say otherwise are superseded.
5. Build a step only when both views agree: the tune evidence (logs, replay, tests) and the engine view (no mechanical risk, no hardware fault being masked).

## Reporting
Lead with the verdict (pass/fail/what changed), then the numbers that matter, then what you could not verify, then the next action. Link nothing unverified. State when a result is a guess.

## TunerStudio (TunerPro-style tuning software) reference
Scope, stated honestly: this skill covers TunerStudio MS with MegaSquirt firmware (MS3 1.6.1 here) in depth, because that is what is verified in this repo. For any other ECU, make, model, year or trim, do not claim knowledge: follow "Another vehicle" below and say what is unverified.

Features and how they are used here:
- **Project and INI:** the `.ini` (`projectCfg/mainController.ini`) is the authority on every constant, units, limits and table axes. Look constants up there before using them; INI "help" text explains each setting.
- **.msq** is the saved tune (what is in the ECU after Burn). Compare tunes with `tools/cdiff.py`; never edit blind.
- **Datalogs (.mlg, MLVLG v2) and Tooth/Composite loggers (.csv):** the logger must be armed after key-on and before cranking to catch a start. Read logs with `tools/mlglib.py`.
- **VE Analyze Live / Tune Analyze:** reads wideband error against the AFR target and proposes VE cell changes. Check Active Filter (min CLT, first-minute exclusion, throttle/MAP transient rejection, max cell change %). Update Controller writes the ECU's working copy live; that is the owner's action, not mine. Treat its output as a suggestion (see Data traps).
- **Warmup Analyze (WUE), Trim Table Analyze:** same caution; verify against logs before accepting.
- **Table tools:** the toolbar (smooth, interpolate, increase/decrease, fill) and "Save on ECU / Apply / Reset" matter for what the owner is changing live vs stored.
- **Startup/Idle menus:** cranking duty by CLT, dashpot adder, closed-loop idle target/rpm table, idle advance; **Fuel Settings:** VE, AFR targets (afrload % baro), injector data; **Ignition Settings:** spark table, dwell, trigger offset; **Accel Enrich, Boost/VVT, SD logging** per the INI menus.

## Another vehicle (any make, model, year, trim)
Before tuning anything that is not this Miata, do not assume. Collect and record in a new `<car>/CLAUDE.md`: ECU and firmware signature, the INI, engine and trim details (displacement, injector size, fuel and octane, cam/VVT, trigger wheel and offset method), altitude/baro, modifications, and what the stock ECU did. Then verify each setting in that INI and in the ECU maker's documentation, apply the same prime rules, bug flow and start gate, and state plainly anything not verified. A trim or year difference (injectors, trigger pattern, cam sensor, coils) must be confirmed from the car or docs, never from memory.
