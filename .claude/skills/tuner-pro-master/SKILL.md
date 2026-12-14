---
name: tuner-pro-master
description: Master workflow for tuning Joe's 2002 NB2 Miata on the AMP EFI MS3Pro PNP (MS3 1.6.1). Use for any datalog, tooth log, .msq, VE Analyze/autotune export, start or idle problem, or tune step in this repo. Enforces research-first, never writing to the ECU, bug priority flow, start gate, and numbered tune steps with tests.
---

# Tuner Pro Master

Work in `claude-tuning/`. Read `claude-tuning/CLAUDE.md` (car, history, steps table) and `claude-tuning/BUGS.md` (open bugs and phase plan) before answering anything about the car.

## Prime rules (Joe's standing orders)
1. **Research before you speak.** Look in the logs, tune files, CLAUDE.md, BUGS.md and the INI (`projectCfg/mainController.ini`) first. Never guess or assume. If it is unverified, say so in one line.
2. **Never write to the ECU.** Build `.msq` files only; Joe loads them. Send them with SendUserFile.
3. **Simple, concise answers.** Do not re-ask what he already gave. Do not re-explain.
4. **Ruled out, never raise again:** fuel pressure ("it's fixed"), coils (replaced), TDC/timing (checked, `triggerOffset` 10 stays; ignore the 6 degree pulley mark). No vacuum-gauge tests, no leak hunting, he will not pull plugs 2 and 4.
5. **97 octane tune stays parked** until 91 octane passes loaded pulls.
6. The check engine light is the downstream O2 heater (known).

## Bug flow
- Every problem is a bug in `BUGS.md` with priority P0-P3. Work in phase order: start (B1-B3), timing safety (B4 knock), drivability (B11, B5, B6, B7), polish. No later-phase step while an earlier phase has an open bug unless Joe says so.
- **Start gate:** `python3 -I tools/startcheck.py LOGS...` (S1 fire within 1.0 s, S2 no stall 3 s, S3 rpm never below 400 after the switch, S4 rpm at +1 s at least 850, S5 flare under 1600 hot / 2200 cold, S6 lost-sync count flat). B1 closes only after 5 hot starts, a restart within 2 min and a true cold start (below 60 F) pass.

## Doing a tune step
1. Evidence first: replay the log against the current tune (`tools/pullcheck.py <tune> <log>` WOT fuel factors, `tools/veweighted.py <tune> <logs>` steady-state factors, `tools/cdiff.py A B` for diffs, `tools/dump.py TUNE NAMES`).
2. Add a numbered step to `tools/build_tune.py` (assert old values), before the "# 6. File hygiene" block. Comment it with the evidence.
3. Update `tools/test_tune.py` (peel older checks so they still pass) and run it:
   `python3 -u -I tools/test_tune.py tunes/source_CurrentTune_2026-11-28_1625.msq tunes/<new>.msq ../projectCfg/mainController.ini "../DataLogs/2026-11-2[5-8]*.mlg"` (4-5 min). Must print ALL CHECKS PASSED.
4. Add the row to the steps table in `CLAUDE.md`, update `BUGS.md`, commit, push branch `tune-2026-12-01` (PR #7), send the .msq to Joe. Commit messages and PRs end with the attribution lines given by the session.

## Data traps (learned the hard way)
- `VSS1` is the real speed channel; derived Vehicle Speed/Power/Torque read 0.
- EGO does not act for about 30 s after a fire, and the wideband is invalid (18) then reads about 7.4 for 15-30 s after key-on. Never fit VE from the first 60 s, from tip-in/pull-start transients (AFR 9-11 for ~1 s), from closed-throttle coast (15/25 kPa rows), or from bad-coil logs (steps 27-28 lesson).
- **VE Analyze / autotune output is a suggestion, not truth.** Always diff the exported .msq against the current tune and replay a log against both. Check "Active Filter" is not blank. Reject anything that moves the 80 kPa row (full throttle at 6,000 ft, baro about 81 kPa) without pull evidence; take only cells supported by steady-state data. Rejected export: 12-14 later CurrentTune (15-31 % lean cuts unsupported by the log).
- Knock is not monitored (`knk_option` Disabled): knock channels are not evidence. Treat added timing as unsafe until knock is covered (B4).
- Idle valve is about 55 rpm per valve %. Cranking duty bins by CLT, steps = duty / 0.392. Idle state starts only below 4.9 mph (`engine_state_flags_use_vss`).
- Tooth/composite CSV: columns PriLevel, SecLevel, Trigger, Sync, ToothTime, Time (ms). Arm the logger before key-on and save right after the start. Sync drops: judge by lost-sync count in the datalog first.
- Tune rows: `veTable1` 16x16, rows kPa 15..200, columns rpm 700..7500; `afrTable1` rows are % of baro.

## Reporting
Lead with the verdict (pass/fail/what changed), then the numbers that matter, then what you could not verify, then the next action. Link nothing unverified. State when a result is a guess.
