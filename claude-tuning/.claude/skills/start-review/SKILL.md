---
name: start-review
description: Review every start in new NB2 Miata MS3 datalogs and tooth/composite logs with tools/startreview.py and the start gate, against the B1/B2 pass criteria and the earlier starts. Use after any start test (cold, hot, quick restart), when the owner says "it still stumbles" or asks how it started, and before building any start-related tune step.
---

# Start review

## Run
1. Know which tune ran (`drive-intake` cdiff). Cross-check from the log: cranking PW = 0.5 x taper x crankPct x reqFuel + about
   1.27 ms (holds on 25 cold and 49 hot cranks, median within 1.5 %).
2. `python3 -I tools/startcheck.py LOGS...` (gate S1-S6) and
   `python3 -I tools/startreview.py LOGS... --tooth CSVs...` (per start: crank, catch, AFR windows, cam, per-event misses).

## Read each start (baselines from 12-14)
- **Crank:** rpm and battery. Hot 172-194 rpm, 55 F 169, 37 F 147 at 10.0 V (key-on 12.3 V). Under about 150 rpm is battery or
  starter (B6): never add fuel to cover it. Sync 0.33-0.40 s from the first crank sample is normal.
- **Catch** (first injection to rpm 300), in seconds and in 180-deg events: hot 0.20-0.40 s (1.2-2.5 events); 68-85 F 0.27-0.33 s;
  37/55 F 0.60-0.67 s (3.3-3.4 events) on AMP's cold cranking fuel (before step 49).
- **AFR/target:** 0.3-1 s is the B2 window (hot 0.68-0.77, cold 0.79-0.83 before steps 48/49; pass needs AFR 11 or more);
  2-5 and 5-10 s are after-start enrichment (hot 4-7 s ran 1.05-1.09 lean on 15c).
- **Cam:** overshoot of +26-42 deg at +1 to +2.5 s on starts cranked 18 s or more after key-on (B15); none within about 7 s of key-on.
- **Tooth log:** change in rpm per 180-deg event after the fire. Misses (< 0) and weak events (0 to +29) in events 1-12.
  Event 1 lost or held rpm on every tooth-logged start before step 46 (-27 to +1) and gained after it (+10, +15).

## Judge
- Compare like with like: same coolant band, same wait after key-on, same battery state. One start is a sample.
- When the stumble happens tells you what it is (shared rule): first second = fuel or spark; 2-4 s = cam; 4-7 s = enrichment fading.
- B2 passes on 3 hot starts with misses in events 1-12 at most 1, AFR 0.3-1.0 s at least 11, fire within 1.0 s, rpm at +1 s
  at least 850, and the owner saying it feels like stock. B1 closes on 5 hot starts, a restart within 2 min and a cold start below 60 F.
- Write the numbers into BUGS.md and CLAUDE.md; build a step only through `tune-change`.

## Tool limits
- A composite file holds several captures; a fire needs two cranking events before it, so glitches while running are skipped.
- The logger can drop or split one event (21:24:58 capture 1: -374 then +578). Ignore a single impossible pair.
- Captures and datalogs share no clock. Match a capture to a datalog start by cranking rpm and how fast rpm climbs; if it does
  not match clearly, say it is unmatched.
