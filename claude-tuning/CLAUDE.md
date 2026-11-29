# NB2 Miata MS3 tuning workspace

Joe's 2002 Mazda Miata (NB2, 1.8 BP-Z3 with VVT) on an AMP EFI MS3 Pro plug-and-play ECU (MSPNP Pro MM0105).
All project files are kept in the private GitHub repository josephdstone/NB2NATune, whose layout mirrors the
TunerStudio project folder. This folder sits inside it, so the project's files are one level up:

```
..\CurrentTune.msq                 the tune TunerStudio saves (what is in the ECU after a burn)
..\projectCfg\mainController.ini   firmware definition: every setting, its range, units and options
..\DataLogs\*.mlg                  datalogs (MLVLG v2)
.\tools\                           analysis, build and test scripts (Python 3, standard library only)
.\tunes\                           source snapshot, the AMP base tune, and the built tune
.\reports\                         test output
```

## The car

- Aurora, CO, about 6,000 ft. The barometer reads about 80.8 kPa, so full throttle is only about 81 kPa of manifold pressure.
- Only modifications are a wideband O2 controller and sensor, and a high-flow fuel pump. Stock injectors (265 cc/min).
- Fuel: 91 octane (Colorado premium).
- Firmware: MS3 1.6.1, signature "MS3 Format 0592.13P". Speed density. Fully sequential injection (`sequential` "Fully Sequential", 2 squirts alternating, the same in the AMP base tune), wasted-spark coils (`spk_mode3`).
- Trigger: "Miata 99-05". `triggerOffset` 10.0, checked with a timing light against fixed 10° (the balancer was replaced earlier).
- New battery. It was at 50-70% charge during the 11-28 tests. Cranking is about 185-200 rpm with about 10.2-10.9 V at the ECU.

## The goal

The car should start, idle and drive like OEM, then make as much power as is safe without hurting longevity.

## Working rules

- Keep every file for this project in the repository: new datalogs in `..\DataLogs\`, tune snapshots in
  `tunes\`, analysis output in `reports\`, new tools in `tools\`. Commit each change on its own branch for Joe to
  merge.
- Never write to the ECU. Build a new .msq. Joe loads it in TunerStudio, burns it, then turns the key off and on.
  The power cycle is required for `afrload` and `pwmidle_freq_scale`.
- Base every change on log evidence, and replay logs to test it before handing it over. Run the full test suite after every change.
- Keep spark timing as it is until there's knock monitoring. Knock input is disabled (`knk_option`). Add timing only after full-throttle fuel is right, in 2° steps, with det cans or a confirmed knock sensor.
- Preserve the file format. .msq is XML declared ISO-8859-1, with CRLF line endings.
  TunerStudio sometimes writes the degree sign as UTF-8 (C2 B0), which makes it warn "MSQ Units Mismatch ... Â°F". `build_tune.py` converts it back to the single byte B0.
- When a load axis changes units, relabel the axis constants too. For example, `amap_table1`, `amap_table2` and `ego_auth_loads` become `units="%Baro"` when `afrload` is "% baro".

## Logging conventions

- The wideband reads 7.4 AFR (0 V) for 15-30 s after key-on while the controller warms up. That's normal, not a fault. Joe should wait 30 s after key-on before cranking whenever the start mixture matters.
- Treat AFR 7.4 as "no reading", and 18-19 at engine-off as air in the exhaust.
- `SecL` is the ECU's seconds since power-up. Use it to tell how long the ECU had been on when an event happened.
- Post-start enrichment (ASE) shows up in "Fuel: Warmup cor" as warm-up % plus ASE %.
- The wideband lags about 3 log samples (about 0.2 s). The analysis tools shift AFR by 3 samples.

## Changes from the 16:25 source tune

They are applied in order by `tools/build_tune.py`. Each step's comment there gives its evidence.

| # | Setting | Before -> after | Why |
|---|---|---|---|
| 1 | `baro_lower`, `baro_default` | 80 -> 60 kPa, 100 -> 81 kPa | The barometer sat 0.8 kPa above the clamp, and mountain drives go lower |
| 2 | `afrload` | primary load (MAP) -> "% baro" | At altitude, full throttle landed on the 80 kPa row at 13.9 AFR. Now full throttle is the 100% row |
| 2b | `afrTable1` | 100%+ rows: 13.0/13.0/12.9/12.8/12.8/12.8/12.6/12.6 from 2000 rpm. Cells at 1400 rpm and below, 70%+ load: set to what the old MAP-based table gave at home | Power with margin. Idle and the start flare stay unchanged (replayed: at most 0.2 AFR) |
| 3 | `vvt_opt7_yaxis` | Fuelload -> "% baro" | Full-throttle cam target goes from 22° to 25° |
| 3b | `vvt_timing1` 1600 rpm column | rows 80% and below = 0; 90% = 11.5; 100% = 13.0 | Keeps the cam parked at idle (the ECU uses this column below 1600 rpm) |
| 4 | rev limiter | spark cut -> fuel cut; coolant-based hard limit 4000/4500/5000/5500/6000/6500/7000/7000 rpm at 32-200°F; TPS bypass 90 -> 101 | Catalyst-safe limiting and protection for a cold engine. The 7000 rpm hard limit is unchanged |
| 5 | `taeBins`, `taeTime` | 6/15/27/33 -> 6/17/32/40 %, 0.20 -> 0.25 s | 57 tip-ins with the wideband reading showed a lean spike to about 18 AFR, 0.13-0.33 s after the throttle opened |
| 7 | `veTable1` idle cells | 45/900 70.0->67.8, 45/1200 74.1->71.7, 50/900 73.8->70.5, 50/1200 77.4->73.4 | Warm idle was 3-5% rich. After the change it measured 0.986 of target fuel in the 17:17 log |
| 8 | `wueBins` | 100.5°F 111->109, 136°F 108->105 | The 16:51 warm-up ran about 3% rich from 110 to 140°F |
| 9 | `asePctTable`, `aseCntTable` at 175/200/225°F | 35/37/40% -> 28/29/31%; 210/180/150 -> 330/330/300 cycles | Hot restarts went lean (16.2) 6-8 s after firing when ASE ran out. Grid-searched; RMS error 0.76 -> 0.45 AFR. Confirmed in the 17:22, 17:29 and 17:32 logs |
| 10 | `ac_idleup_adder_duty`, `ac_idleup_delay` | 7.84 -> 9.408 % (24 steps of 0.392), 250 -> 500 ms | The A/C dip measured 155 rpm. The valve needed +9.4%. Afterwards the dip measured 40-65 rpm |

## Measured state after the changes (11-28 evening)

- **Warm idle:** 950 ± 8 rpm, 0.99 of target fuel, closed-loop correction at about 99%.
- **Hot restarts at 175-182°F:** no dip in the last two (17:29, 17:32). 30-minute soak in a cold garage (cooled to 141°F): clean.
- **A/C:** dip of 40-65 rpm, steady 1010-1015 rpm against a 1000 target.
- **Full-throttle targets:** 12.9-13.0 AFR and a 25° cam target confirmed in logs.
- **Injector duty predicted at 7000 rpm full throttle:** about 49%. The fuel equation was validated: the logged/predicted pulse width has a median of 1.000.
- **Idle valve hum at 306 Hz:** that's the PWM drive frequency, which is normal. Joe chose to leave it alone.

## The tune in the car differs from the built tune

`..\CurrentTune.msq` (written 11-28 21:26 MST, between the two night starts) matches
`tunes\CurrentTune_altitude_2026-11-28.msq` except for three settings:

| Setting | Built (steps 5, 9, 10) | In the car |
|---|---|---|
| `taeTime` | 0.25 s | 0.2 s (the 16:25 value) |
| `ac_idleup_adder_duty` | 9.408 % | 7.84 % (the 16:25 value) |
| `aseCntTable` at 0/25/50/75°F | 350/330/310/290 cycles | 520/520/520/500 cycles (new, changed in TunerStudio) |

The 18:58 restore point already had `taeTime` 0.2 and the 7.84 % adder, so those two built changes were never
in the car (or were reverted). The cold ASE counts changed between the 21:13 and 21:43 starts. The logs agree:
ASE lasted 6.9 s at 69°F (about 295 cycles, the old count) and 9.7 s at 84°F (about 417, the new count).
**Open decision for Joe:** make `build_tune.py` match the car (a step for the cold ASE counts, and keep or drop
the step 5 `taeTime` and step 10 adder changes), or load the built values. Until then, any analysis must use
`..\CurrentTune.msq` as the tune that ran, not the built file.

## 11-28 night starts (21:13 at 69°F CLT, 21:43 at 84°F; MAT 44 and 56°F)

21:13 ran the 18:58 state (old cold ASE counts). 21:43 ran `..\CurrentTune.msq` (cold ASE counts 520/500).

- **Crank and flare are OEM-like:** cranking 0.67-0.73 s at about 180 rpm, 10.6-10.8 V minimum. Flare peaks at
  1490-1540 rpm 1.1-1.3 s after firing, then follows the idle target.
- **69°F start only: lean straight after firing and as ASE ends.** In the first 2 s after firing the median was
  16.5 AFR (1.13 × target), and within ±1.5 s of ASE ending (6.9 s after firing) also 16.5. Between them it was
  about on target. No rpm dip. The 84°F start, on the longer cold ASE counts, was on target throughout (0.95-1.02), which supports the
  longer counts. Still only one start each, so it needs a colder start to confirm.
- **Warm-up idle after ASE runs rich**, the same in both logs and at both MATs (tight spread, IQR 0.014):
  needed factor 0.966 at 70-79°F, 0.959 at 80-99°F, 0.938 at 100-109°F (n about 3,400). The cause could be
  `wueBins` (the 60 and 100.5°F points) or the idle VE 1200 rpm column, because warm-up idle runs at
  1050-1100 rpm. Rich is the safe side and doesn't affect drivability. No change until a true cold morning start
  and warm idle near 1100 rpm can separate the two.
- Stationary free revs in neutral (CLT 91-104°F, up to 4150 rpm) lean-spiked to 15.6-18.0 AFR within 0.5 s.
  Unloaded free revs aren't representative of driving. Use loaded tip-ins (open item 5).
- Batt V read 15-16 V with the engine off from about 9 s after key-on in both logs (alternator duty 0). Joe
  confirmed a battery charger was connected, so these readings are expected, not an ECU fault. Running voltage
  was 14.6 V, on target. The cranking voltages (10.6-10.8 V minimum) were charger-assisted, so they don't count as
  the battery-only cranking test in open item 6.

## Open items, in priority order

1. Cold-morning start below 100°F. Warm-up and cranking at the cold end haven't been checked since the 11-25 changes.
2. A hot restart in warm weather after a drive, such as a 10-15 minute stop. This checks the 175°F+ ASE cells under real heat soak.
3. 15-20 minutes of normal driving, waiting 30 s after key-on first, to tune the cruise VE cells (light load, 2000-3500 rpm).
4. Full-throttle pulls in 3rd gear from about 2500 to 6800 rpm. Run `tools/pullcheck.py` on them to correct the full-throttle VE cells. After that, tune timing with knock monitoring.
5. Acceleration enrichment. Lean spikes are smaller now. There's a mild rich dip (12.5-13) about 0.9 s after a stab. Driving data will show whether it needs trimming.
6. Battery and starter. Do voltage-drop tests on the positive and ground cranking paths using a meter recorded on the phone. Repeat the cranking test with a fully charged battery.

## Tools

Run them from this folder with `py -3` (Windows) or `python3`. Arguments with wildcards are expanded by the scripts themselves, so quote them in PowerShell.

| Script | What it does |
|---|---|
| `tools\build_tune.py SRC DST` | Applies changes 1-10 to the source snapshot. Add new changes here as new numbered steps, with their evidence in the comment |
| `tools\test_tune.py SRC DST INI LOGS...` | 54 checks: file structure, encoding, INI ranges and options, only intended changes, and log replays (AFR and VVT target models, idle, start flare, VE and warm-up, ASE, A/C) |
| `tools\test_pullcheck.py TUNE` | Synthetic-pull test of the pull analyser |
| `tools\pullcheck.py TUNE LOGS...` | Full-throttle VE corrections from pull logs (skips the first 0.5 s, divides out EGO, caps at 10%) |
| `tools\veweighted.py TUNE LOGS...` | Weighted steady-state VE error per cell (warm, steady, wideband lag-shifted) |
| `tools\asesim.py LOGS...` | Models post-start enrichment against logged values; predicts AFR with new ASE settings |
| `tools\starts.py FOLDER` | Every crank in the logs: battery sag, cranking rpm, crank time |
| `tools\wb2.py FOLDER YYYY-MM-DD` | Wideband valid and dead windows per log |
| `tools\coldstart.py LOGS...` | Per start: crank and flare, AFR in each ASE phase, warm-up idle fuel factor per CLT band, tip-ins, battery. Its WUE curve must match the tune that ran |
| `tools\dump.py TUNE name ... @table,xbins,ybins` | Prints settings and tables |
| `tools\cdiff.py A.msq B.msq` | Every constant that differs between two tunes |
| `tools\mlglib.py` | MLVLG v2 log reader used by the others |

Rebuild and test (expected result: "ALL CHECKS PASSED", 54 PASS):

```
py -3 tools\build_tune.py tunes\source_CurrentTune_2026-11-28_1625.msq tunes\CurrentTune_altitude_2026-11-28.msq
py -3 tools\test_tune.py tunes\source_CurrentTune_2026-11-28_1625.msq tunes\CurrentTune_altitude_2026-11-28.msq ..\projectCfg\mainController.ini "..\DataLogs\2026-11-2[5-8]*.mlg"
py -3 tools\test_pullcheck.py tunes\CurrentTune_altitude_2026-11-28.msq
```

Some tests look for evidence logs by name (16:51:28 warm-up; 17:12:31 and 17:17:01 hot restarts; logs from 11-25 16:47 on for idle VE), so they expect those logs in `..\DataLogs`.

## Skills

Project skills live in `.claude\skills\`. Claude Code loads them when the task matches. Where a skill and this
file disagree, this file wins.

| Skill | Use it for |
|---|---|
| `tune-change` | Any change to the tune: evidence, the numbered step in `build_tune.py`, test updates, rebuild, hand-over |
| `log-triage` | First pass over new logs: which tune they ran, wideband validity, and which analysis each log needs |
| `start-idle` | Cold starts, hot restarts, ASE, warm-up, cranking, idle and A/C, against OEM-like targets |
| `wot-power` | Full-throttle pulls: safety gates, VE from `pullcheck.py`, AFR and cam targets, injector duty |
| `knock-timing` | The gate before any timing change, setting up knock monitoring, and 2° steps |
| `drive-plan` | Step-by-step in-car test and logging plans for each open item |

Known issue: `tools\asesim.py` hard-codes its OLD/NEW ASE tables, and `NEW_PCT` (30/31/33 at 175/200/225°F)
doesn't match the built tune (28/29/31). Set both tables to the tunes being compared before using it.

## Reference files

- `tunes\AMP_base_MSPNPPro_MM0105_1.6.1.msq`: AMP's base tune for this ECU. The 16:25 source differs from it only in about 20 deliberate settings: trigger offset and crank timing 10°, ASE lowered, cold warm-up raised, idle VE (+10-30% at altitude idle) and alternator and VVT start delays.
- `tunes\source_CurrentTune_2026-11-28_1625.msq`: the tune the build starts from.
- `tunes\CurrentTune_altitude_2026-11-28.msq`: the current built tune. It is not exactly what is in the car;
  see "The tune in the car differs from the built tune". `..\CurrentTune.msq` is what the ECU has.
- `..\restorePoints\`: TunerStudio's automatic snapshots, 11-24 to 11-28 18:58.
- `reports\test_report.txt`: the last full test run.
- Spreadsheet of the hot-restart results: "Miata Hot Restart Results" in Joe's Claude artifacts.
