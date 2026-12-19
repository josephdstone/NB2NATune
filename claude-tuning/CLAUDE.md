# NB2 Miata MS3 tuning workspace

The owner's 2002 Mazda Miata (NB2, 1.8 BP-Z3 with VVT) on an AMP EFI MS3 Pro plug-and-play ECU (MSPNP Pro MM0105).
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

## Where the car's files are (Google Drive, from 12-15)
The owner syncs the TunerStudio project folder to Google Drive. Check there for new files; don't ask him to upload them.
- `TunerStudioProjects/NB 02 Naturally Aspirated/` (folder id 1UHiSccivl0wkfTA4Ih3-uC3fA5wFYhx5): `CurrentTune.msq` = what the ECU has (id 1O5RCScky3Cw3QZKqXJV1sdb8pfTnPTO2).
- `DataLogs/` (folder id 1CVlRiHRS1vp91mMG2B-gCs-KK4WvXkrc): .mlg datalogs and the composite/tooth-logger .csv files. List with `parentId = '<id>'`, newest first.
- `projectCfg/mainController.ini` (id 1Rj4DhKV7F0uoN1srwYmXHnbE6CRK-vwH): same as `..\projectCfg\mainController.ini` on 12-15.
- Each session: list DataLogs for anything newer than the repo's `..\DataLogs`, download it, copy it into `..\DataLogs\`, and `cdiff.py` Drive's CurrentTune.msq against the last tune sent. Existing Drive files are read-only (never edit, move, rename or trash them); logs that stop early can be header-only (0 rows), skip those.
- **New tunes go into the project folder** (the owner's request, 12-15): the laptop's `OneDrive\Documents\TunerStudioProjects\NB 02 Naturally Aspirated`. No computer is attached to cloud sessions, so upload each new .msq to the Drive copy of that folder (id 1UHiSccivl0wkfTA4Ih3-uC3fA5wFYhx5, a Drive-for-desktop sync folder) with `create_file`: same name as in `tunes\`, `contentMimeType` application/octet-stream, `disableConversionToGoogleType` true, the content as a sha256 file reference. Check the size matches. Never overwrite `CurrentTune.msq`. Also send it with SendUserFile. First done: 15f (Drive id 1-DfltwTXeO0pjhpNtQtnZNj4tYYQxFuN); the owner confirmed it synced down to the laptop folder (12-15).

**Read `reports\reevaluation_2026-11-29.md` first.** Before any start: fuel pressure, sync, leaks, then the restart tune. (Superseded 12-13/12-14: fuel pressure checked with a gauge and ruled out by the owner, no leak hunting; see the shared rules in `.claude/skills/tuner-pro-master`.)

## Restart from AMP's base tune (11-29)

The owner: "This has gone nowhere. Start over from base tune." `tools\build_base.py` builds
`tunes\Restart_AMPbase_2026-11-29.msq` from `tunes\AMP_base_MSPNPPro_MM0105_1.6.1.msq`, keeping only the engine-specific
calibrations: `triggerOffset` 10 (timing light, replaced balancer; AMP's 0 would be 10° off), `crank_timing` 10, and the
cam sensor range `vvt_min_ang1` 264.6 / `vvt_max_ang1` 310.1 (the logged VVT angle at rest is 264.6). Everything else is
AMP's, byte for byte. `tools\test_base.py`: 12 checks, all pass. From here, changes are numbered steps on top of this file.
`build_tune.py` (steps 1-14 on the 16:25 source) stays for history and reference.

What the restart does not change: AMP's loaded VE cells (60-90 kPa, 1400-4300 rpm) are the same values that ran 1.25 lean
on 11-29, AMP's full-load AFR target is 14.0 (not 13.0), and its dashpot is the same 3.136 %. So expect the same lean
under load (leaner, by the target difference) and the same dips on return to idle until they're corrected on this base.
Lost sync at start (open item 0) is wiring or sensor, not tune.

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
  `tunes\`, analysis output in `reports\`, new tools in `tools\`. Commit each change on its own branch for the owner to
  merge.
- **No test runs (the owner 12-17: "this is enough. Stop sending me on runs").** Do not write drive plans, pull sessions or start-test procedures. Build only from logs already taken or from logs of the owner's normal driving that turn up on Drive.
- Never write to the ECU. Build a new .msq. The owner loads it in TunerStudio, burns it, then turns the key off and on.
  The power cycle is required for `afrload` and `pwmidle_freq_scale`.
- Base every change on log evidence, and replay logs to test it before handing it over. Run the full test suite after every change.
- (Lifted by the owner 12-01: timing may now be changed, in small steps; he listens for pinging. Original rule: keep spark timing as it is until there's knock monitoring.)
- Spark timing: knock retard has been ON since step 59 (Safe Mode, max 10 deg, thresholds measured from logs); the 12-18 knock event is on watch (B4 in BUGS.md, step 67). Add timing only after full-throttle fuel is right, in 2° steps, and read the knock channels against the threshold after each step.
- Preserve the file format. .msq is XML declared ISO-8859-1, with CRLF line endings.
  TunerStudio sometimes writes the degree sign as UTF-8 (C2 B0), which makes it warn "MSQ Units Mismatch ... Â°F". `build_tune.py` converts it back to the single byte B0.
- When a load axis changes units, relabel the axis constants too. For example, `amap_table1`, `amap_table2` and `ego_auth_loads` become `units="%Baro"` when `afrload` is "% baro".

## Logging conventions

- The wideband reads 7.4 AFR (0 V) for 15-30 s after key-on while the controller warms up. That's normal, not a fault. The owner should wait 30 s after key-on before cranking whenever the start mixture matters.
- Treat AFR 7.4 as "no reading", and 18-19 at engine-off as air in the exhaust.
- `SecL` is the ECU's seconds since power-up. Use it to tell how long the ECU had been on when an event happened.
- Post-start enrichment (ASE) shows up in "Fuel: Warmup cor" as warm-up % plus ASE %.
- The wideband lags about 3 log samples (about 0.2 s). The analysis tools shift AFR by 3 samples.
- **The ECU's own SD card logs every key-on (checked 12-17).** In every laptop log 12-14 to 12-17, 'SDcard status' has the "SD Log" bit (8) set 92-100 % of the time, 'SDcard error' 0, and 'SDcard file number' runs 286 -> 365 (a new file each key-on and every 10 min; 290, 292, 305, 329-330, 338 and 351-352 have no laptop log). Tune settings: `log_style_on2` "Always", 50 Hz, 10-min files. The owner downloads them with TunerStudio Data Logging -> Browse / Import SD Card (AMP MS3Pro 1.6.1 manual 8.2.3). The SD field list (`logFieldOffset`, 39 of 55 bytes) is AMP's: time, PW1, rpm, spark, baro, MAP, MAT, CLT, TPS, battery, air cor, warm-up, total cor, VE1, idle valve, TPSdot, sync count, AFR1, VVT angle/target/duty. It had no AFR target, EGO cor, VSS1, knock or accel enrichment; step 61 (tune 17b) adds them.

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
| 5 | `taeBins` | 6/15/27/33 -> 6/17/32/40 % (`taeTime` stays 0.2 s, as in the car) | 57 tip-ins with the wideband reading showed a lean spike to about 18 AFR, 0.13-0.33 s after the throttle opened |
| 7 | `veTable1` idle cells | 45/900 70.0->67.8, 45/1200 74.1->71.7, 50/900 73.8->70.5, 50/1200 77.4->73.4 | Warm idle was 3-5% rich. After the change it measured 0.986 of target fuel in the 17:17 log |
| 8 | `wueBins` | 100.5°F 111->109, 136°F 108->105 | The 16:51 warm-up ran about 3% rich from 110 to 140°F |
| 9 | `asePctTable`, `aseCntTable` at 175/200/225°F | 35/37/40% -> 28/29/31%; 210/180/150 -> 330/330/300 cycles | Hot restarts went lean (16.2) 6-8 s after firing when ASE ran out. Grid-searched; RMS error 0.76 -> 0.45 AFR. Confirmed in the 17:22, 17:29 and 17:32 logs |
| 10 | `ac_idleup_delay` | 250 -> 500 ms (the adder stays 7.84 %, as in the car) | The A/C dip measured 155 rpm. With the 500 ms head start and the 7.84 % adder it measured 40-65 rpm |
| 11 | `aseCntTable` at 0/25/50/75°F | 350/330/310/290 -> 520/520/520/500 cycles | Set by the owner in TunerStudio 11-28 21:26. 21:13 start (69°F, old lengths) went to 16.5 AFR as ASE ended; 21:43 (84°F, new lengths) stayed on target. One start each |
| 12 | `veTable1` 60-100 kPa × 1400-4300 rpm | +10 % (60 kPa/1400: +9 %), rounded down | 11-29 drive: loaded part throttle ran 15.9 AFR against 13.1, factor 1.25 (n=691). First pass, capped. Replay predicts 1.14 afterwards, so still lean: needs a second pass from a new drive |
| 13 | `engine_state_flags_use_vss` | Off -> "Use VSS" (threshold 4.9 mph) | 11-29 drive: the idle PID engaged at 17 mph coasting with the clutch in, closed the valve to 21 % and the engine stalled at 950 rpm crossing |
| 14 | `pwmidle_dp_adder` | 3.136 -> 7.84 % (20 steps of 0.392) | 11-29 12:11 drive and 12:26 warm blips: every return to idle undershot the 950 target (as low as 448-477 rpm), going lean. On lift the valve went to 33.3 % while steady idle needed 38.0 % |
| 15 | `veTable1` 20 loaded cells (70-100 kPa, 1400-4300 rpm) | up to +8 % each (+0.4 to +8.0 %), VE kept rising with MAP | Second pass after step 12. Per-cell residual lean from the 11-29 drive (80 kPa 1.08-1.18, 70 kPa 1.04-1.13) x 0.96, capped at 1.08. Blips logged with step 12 loaded read 1.09 lean (predicted 1.13). Replay predicts 1.03 for those blips and 1.07 for the drive afterwards, so still slightly lean, not rich |
| 16 | `tpsThresh` | 15 -> 3 %/s (accel-enrichment trigger) | 12-01 16:07 log + 11-29 drive: gentle roll-ons (TPSdot 3-15 %/s) ran 6-11 % lean (n=171) and got no enrichment. The owner felt it below 2100 rpm. Closed-throttle idle noise would fire the new trigger on 0.03 % of 95,789 samples |
| 17 | `vvt_opt5_add1` (injector timing follows the cam) | "Cam 1" -> "Off" (EXPERIMENT) | 12-01 logs: mixture on target while the VVT cam is still (1.007, n=3,261) and 13-14 % lean while it advances (n=309); the ECU shifts injection timing 20-40 deg with the cam during a roll-on. Test: re-run `tools\camlean.py` on the next logs; the advancing-cam figure should fall toward 1.00. Revert to "Cam 1" if not |
| 18 | `advanceTable1` 1500 and 2000 rpm columns, 40-65 kPa rows | +3.5 / +4.0 deg (65 kPa row +1.8 / +2.0), capped at each row's 2600 rpm value | The owner: idle to 2k rpm is the problem; spark ramp at 50 kPa was 16.5/19.5/26.0/33.7 at 1200/1500/2000/2600 rpm, now 16.5/23.0/30.0/33.7. The owner lifted the no-timing rule 12-01 and will listen for pinging |
| 19 | `advanceTable1` 950 and 1200 rpm columns, 45-65 kPa rows | +3 / +4 deg, capped at each row's 1500 rpm value | The owner 12-01 16:40: main problem still 1000-2000 rpm. Neutral acceleration weakest at 1000-1250 rpm (230-260 rpm/s vs about 1000 above 1250); table gave 14-17 deg there. 50 kPa row now 18.5 / 20.5 / 23.0 / 30.0 / 33.7 at 950 / 1200 / 1500 / 2000 / 2600 |
| 20 | `veTable1` 5 cells at 1200/1400 rpm, 60-80 kPa (+ rows above for monotonicity) | +1.0 to +6.0 % | 12-01 16:45: after steps 16-19 off-idle runs 4-5 % lean (n=92); per cell 1.05-1.12. Replay predicts 1.03 after |
| 21 | `advanceTable1` 70 and 75 kPa rows, 950-2000 rpm | +1.5 deg at 950, +2.0 at 1200/1500/2000, each at least 0.5 deg below the 65 kPa row; 80 kPa row (full throttle at 6,000 ft) untouched | 12-01 16:51: roll-ons from idle reach 76-81 kPa within 0.3 s, so they run in rows 70-80 which steps 18-19 did not touch (12-17 deg at 950-1500 rpm). The owner: still needs work down low |
| 22 | `pwmidle_dp_adder` | 7.84 -> 12.54 % (32 steps of 0.392) | 12-01 16:40 -> 16:57: valve at release 40.0/38.8/37.2/36.1 % vs steady need 38-41 %; rpm sag after release +76/-7/-18/-187 (worst 609). Warm engine, lower initial value. Back to about 40.8 % at release |
| 23 | `cl_idle_timing_advance_deltas` | 10/4/2/1/-1/-2/-4/-5 -> 10/3/1.5/0.5/-0.5/-1.5/-3/-5 deg | 12-01 17:03, the owner: shaky at idle and steady 1250-1700. Idle-correction advance swings a median 3.4 deg per second at idle (rpm sd 23); at 1250-1700 it is off and rpm sd is 17. Stumble rate per cycle is the same in all bands (3-4 %), so not fuel or spark. Halved the small/medium steps; stall (+10) and overshoot (-5) ends unchanged. 82 PASS |
| 24 | `pwmidle_dp_adder_steps` | 8 -> 32 steps (= 12.544 %, the same byte as `pwmidle_dp_adder`) | 12-01 17:25 CurrentTune.msq from the car: dashpot 3.136 % and the stock idle initial-value table, though the build had 12.544. **The INI puts each duty/steps pair at one byte (dashpot byte 375, initial values byte 940); TunerStudio writes the _steps twin last, so changing only the % constant never reaches the ECU. Steps 14 and 22 were never loaded.** The post-release valve duty (42.3 -> 34.1 % as MAT 60 -> 81) was the stock table, and releases below steady idle (37-41 %) dipped to 730-917 rpm. Always change duty and steps together. Replay: warm releases -1.6..-3.9 -> +5.5..+7.8 vs steady idle. 87 PASS |
| 25 | `asePctTable`, `aseCntTable` at 125/150 F | 34 % over 250/230 cycles -> 38 % over 330 | 12-01 six warm restarts (CLT 136-149 F): 0-2 s 0.90-0.94 of target (rich, cranking fuel), 4-7 s 1.01-1.12 (median 1.05) as ASE fades, same pattern as step 9. Replay: 4-7 s 1.05 -> 1.00, first 2 s worst 0.88 |
| 26 | `advanceTable1` 70/75/80 kPa rows | +1.0/+1.5/+2.0 deg from 2600 rpm up (+1.0 at 80 kPa 1200-2000 rpm), capped 0.3-0.5 deg below the row above; max 33.9 deg | The owner 12-01: advance where possible. Full throttle at 6,000 ft is about 80 kPa; the row was 28.8 deg at 2600 rpm vs 33.7 at 50 kPa. Real gain is small because the caps keep the shape (80 kPa: +2.0 at 2600, +0.2-0.6 above 5400 rpm). Knock input disabled: listen by ear. 90 PASS | The owner 12-01 17:41: no pinging heard (neutral blips only, so little real load; not a validation).
| 27 | `veTable1` 60-80 kPa, 1400-7500 rpm (53 cells) | up 3-21 %: 80 kPa row 1.05/1.08/1.06/1.07/1.10/1.115/1.175/1.21 at 1400-5400 rpm, 70 kPa 1.03-1.11, 60 kPa 2000/3700 +4/+7 %; extrapolated +15 % at 80 kPa 6000-7500, +10-12 % at 70 kPa 4900+; 90/100 kPa kept >= 80 | **First road drive 12-02 11:25** (CLT 53-187 F, MAT 52-55 F, baro 80, 10 min, rpm to 5515; the owner: bad power across the board). Loaded mixture 1.08 lean (WOT AFR 13.4-14.8 vs 12.8-12.9), growing with rpm; warm 1.074 vs cold 1.116. Part throttle 45-60 kPa on target. Growth with rpm may also be fuel pressure sagging at flow (no gauge yet). Replay: median 1.079 -> 1.004, 5-95 pct 0.99-1.17 -> 0.94-1.06 (n=1466). Tools: `tools/vedrive.py`. 93 PASS |
| 28 | `veTable1` 17 cells at 700/900/1200 rpm, 45-100 kPa | 60 kPa row +12/+9/+10 %, 70 kPa row +12/+15/+10 % (then kept rising with load), 80-100 kPa rows lifted to just above 70; 45/50 kPa only at 700 rpm (+8 %); steady-idle cells (45/50 kPa, 900/1200 rpm) untouched | 12-02 14:39 and 16:34 stationary logs + 12-01 17:03 on (13 logs, warm, ASE over, closed throttle): mixture 1.08-1.24 lean at 55-65 kPa and 850-1150 rpm (n up to 956), 1.13-1.19 at 700 rpm, 0.98-0.99 at the steady idle cells. The table was flat or falling with load there, so every MAP rebound after a start or lift-off leaned to 16-18 AFR. Replay: 1000/60 kPa 1.08 -> 0.99, 1150/60 1.10 -> 1.015, 850/65 1.24 -> 1.06, steady idle unchanged. Moderate on purpose: the 70 kPa row also serves roll-ons. 97 PASS |
| 29 | `veTable1` 80 kPa row at 3100/3700/4300/4900 rpm | each x 0.90 (the 10 % cap) | 12-13 drive logs 15:27 and 15:52 (91 octane, MAT 44-72 F, knock retard 0, spark 30-31 deg at full throttle): wideband 8.6-11.6 AFR against 12.8-12.9, pullcheck fuel factor 0.79-0.84 (17-20 % rich) in both logs. 3 short pulls per log, rpm to 4,845 under load. Not a fresh full-load check above 4,900 rpm. 103 PASS (test_tune.py, with steps 29 and 30) |
| 30 | `veTable1` light-load cells (25 kPa 2000-3700 rpm; 30 kPa 900/1200/2000/2600/3100; 35 kPa 900/1200/2000; 40 kPa 2000) | each x 0.92 (x 0.919 at 30 kPa 2600, x 0.928 at 25 kPa 2000): the veweighted 8 % cap | same logs, warm, steady, EGO divided out: mixture / target 0.904 at the idle cell (30 kPa 900 rpm, weight 3039), 0.75-0.93 across the rest. Since the coil change idle MAP is 31-34 kPa (was 43-57) so the old idle cells are 8-25 % rich. WUE untouched. |
| 31 | `veTable1` 80 kPa row 2600-6500 rpm (x 0.90 at 2600/3100/3700/6000/6500, x 0.902 at 4300 and 5400, x 0.929 at 4900) and 70 kPa row 4900/5400/6000 rpm (x 0.928/0.901/0.90) | max(0.90, pullcheck factor) | 12-13 16:14 drive log (step-30 tune running; 10 pulls, rpm to 6,499, spark 31-33 deg, knock retard 0): fuel factor still 0.83-0.93 (80 kPa 2600 0.830, 3100 0.852, 3700 0.879, 4300 0.902, 4900 0.929, 5400 0.902, 6000 0.894). 2600-3700 were 0.79-0.83 before step 29, so 0.9 x 0.9 lands there. |
| 32 | `pwmidle_dp_adder` and its twin `pwmidle_dp_adder_steps` | 12.544 -> 10.192 % and 32 -> 26 steps (26 x 0.392; step 22 had raised it from 7.84) | 12-13 16:14 log: clutch in, rolling, throttle shut, valve held at 43 % (the idle state only starts below 4.9 mph) and rpm hangs at 1450-1650, then 2.5-3.5 s to 1000-1050. Steady warm idle needs only 34-36 % (it needed 38-41 % on 12-01 with bad coils). Half of the +4.7 % step 22 added, because on 12-01 a release position under the steady need sagged to -187 rpm. Check the next log: release undershoot (878-899 now) must stay above 850. |
| 33 | `veTable1` 30/35 kPa x 900/1200 rpm (the four idle cells of step 30) | back to the 12-02h values (46.5 / 50.0 / 51.3 / 54.6): step 30 undone there only | 12-13 16:36 log (two hot starts, both fired within 0.6 s; the owner: still stumbling): AFR/target after the fire 0.66-0.74 (first 2 s), 0.97-1.04 (2-4 s), **1.13 lean at 4-7 s** (AFR 16.5, rpm 1391 -> 1009). Same 1.12 hump in the 16:14 hot start on the step-30 tune; the 15:52 hot start on 12-02h was 0.96, no hump. EGO does not act until about 30 s after the fire, so the EGO-divided numbers behind step 30 were wrong for the start. The other nine step-30 cells stay. |
| 34 | `pwmidle_crank_dutyorsteps_duty` / `_steps` (170 and 220 F bins) and `pwmidle_dp_adder` / `_steps` | cranking valve 47.824 -> 43.904 % (122 -> 112 steps) at 170 F and 41.944 -> 38.024 % (107 -> 97) at 220 F; dashpot adder 10.192 -> 7.84 % (26 -> 20 steps), the pre-step-22 value | 12-13 16:44 log (step-33 tune): three hot starts peak 1423 / 1572 / 1805 rpm (12-02h hot start 1373), valve 49-50 % at the fire falling to 36-37 %, steady idle needs 33-34 %; the roll-to-stop onsets still show 40-44 % valve and 1300-1450 rpm held until the idle state starts below 4.9 mph. About 55 rpm per valve %. Step 22's evidence was from the bad-coil 12-01 logs, so its test and the step 24 replay now use 12.544 explicitly. Check the next log: release undershoot (below 850 rpm is too far) and the flare. |
| 35 | `veTable1` 700 rpm column at 60, 70 and 80 kPa | each x 0.85 (73.9->62.8, 75.4->64.1, 76.9->65.4) | The owner 12-13 17:20: "cranking from started is still not as confident as the stock ecu". Eight hot starts (12-13 logs): fire 0.53-0.73 s into cranking, then ECU leaves cranking (dwell 9.3 -> 4.6 ms, spark 10 -> 12, PW 10.3 -> 9) and rpm sits at 480-560 for ~0.3 s before building. AFR/target 0.79 in the first 1 s (the 27-29 % ASE explains it) and 0.66 at 1.0-1.8 s (rpm 600-1200, MAP 70-50), ~16 % richer than ASE explains. Only the 700 column (start/stall-only region); 900/1200 columns untouched because roll-ons from idle run there. NOT proven to fix the feel: the 0.3 s plateau itself is not explained by the tune data. 113 PASS |
| 36 | `crankingRPM` | 300 -> 400 (AMP base value) | The owner 12-14: treat the start as a bug. All cranks 11-22..12-13: the ECU leaves cranking mode on the first fire. The two post-coil-fix deaths (16:14, 388 and 376 rpm at the switch) dropped to ASE fuel/dwell on one weak fire and stalled; every hot start that switched at 420+ held. Earlier deaths at <400: 354, 368. With 400 the ECU keeps cranking fuel, dwell and spark until the engine truly passes 400. 115 PASS |
| 37 | `veTable1` 45/50/60/70/80 kPa x 1200 and 1400 rpm | each x 0.90 (10 cells) | The owner 12-14 "we are working on startup, fix it". 12-14 10:45 hot starts: AFR 9.3-10.1 vs 14.2-14.7 target from 1.3 to 1.9 s after the fire (13 % richer than the 28 % ASE explains), flare 1759/1774. Same cells measured 20-28 % rich in warm steady/blip data (n 8-71 per cell, with and without accel enrichment); steps 27-28 had raised them 9-28 % on bad-coil logs. Does NOT address the 0.3 s rpm plateau after the first fire (needs the tooth log). 117 PASS |
| 38 | `pwmidle_crank_dutyorsteps_duty` / `_steps` (170 and 220 F bins) | 43.904 -> 38.808 % (112 -> 99 steps) and 38.024 -> 32.928 % (97 -> 84 steps) | The owner 12-14 11:02: IACV high-pitched sound for a few seconds after startup. 11:02 log (CLT 157 F): valve 50 % at the fire, above 40 % for 6.7 s, above 33 % for 8.7 s, steady idle needs 22-30 % (not the 33-36 % step 34 assumed); rpm 640 over target at 2.6 s; hot flares 1759/1774 at 10:45. Sound was also on the stock ECU (12-05), so it follows the open valve. Risk: handover stall; check S2/S3. 117 PASS |
| 39 | `veTable1` rows 30-70 kPa (42 cells) | 0.2-15 % lower, mostly 30-35 kPa x 900-3100 rpm | The owner's VE Analyze run 12-14 11:25 (msq saved 11:37:56, only veTable1 differs from 14c, 68 cells). Took 30-70 kPa rows; left out 15/25 kPa (coast), 80 and 90 kPa rows (WOT, no knock monitoring). Matches my steady-state rich finding and EGO 97-100 % in the 11:25 log. 11:25 log: 3 starts PASS incl. restarts 3 s and 20 s after shutdown. 14d file. |
| 40 | `advanceTable1` 23 cells (80 kPa row all rpm; 70/75 kPa rows 2600 rpm up), `matTemps`, `matRetard` | those cells back to the AMP base value (never raised); MAT retard 0/1/2/3/4/6 deg at 110/130/150/170/190/210 F (was 0/0/2/4/6/8 at 160-260 F) | The owner 12-14: ensure timing is set for 91 octane. Steps 21/26 put the full-throttle row 0.2-2.0 deg above AMP with ear-only checking; knock input off. 14e. |
| 41 | `pwmidle_cl_opts_initval_clt` | "Use MAT" -> "Use CLT" | EXPERIMENT for B5: coast valve 43-47 % vs 24 % at a stop, tracking MAT 40-65 F (hot engine reading cold-air rows). 14f. Revert to "Use MAT" if starts get worse. |
| 42 | `altcrank` | "Alternate events" -> "Every event" (PARKED 12-15: only with env NB2_ALTCRANK=1) | Start test A (B2), tune `14g`. Not in the default build. `crankingRPM` stays 400 (step 36; lowering it caused the B1 deaths) |
| 43 | `feature7_batchcrank` | On -> Off (PARKED 12-15: only with env NB2_BATCH_OFF=1; 14h = NB2_ALTCRANK=1 NB2_BATCH_OFF=1, built before step 44) | Start test B (B2): sequential injection from the first crank. Next test only if step 44 does not remove the misses. Revert: On |
| 44 | `crankPctTable` 100-225 F | 235/201/177/154/135/125 -> 188/161/142/123/108/100 % (x 0.80); 0-75 F unchanged | B2. Tooth logs: the stumble is 4-6 missing fires in the first 12 events after the fire (rotating cylinders), AFR 9.3-10.4 then (rich); clean 68 F start read 11.5-12. Logged cranking PW = 0.5 x taper x crankPct x reqFuel + ~1.3 ms (49 cranks, within 2 %), no baro term, so AMP's sea-level table is 25 % rich at baro 80. Expect hot crank PW ~8.2 ms (was ~10). Tune `15a` (steps 14-41 + 44). Revert: old values |
| 45 | `veTable1` 50/60/70/80 kPa x 900 and 1200 rpm (8 cells) | each x 0.90 (the 10 % cap): 69.7/62.1/71.0/67.1/75.1/72.1/80.1/73.4 -> 62.7/58.4/63.9/60.4/67.6/64.9/72.1/66.1 | B2. 8 logs from 12-14 (CLT > 140 F, VE1 x AFR/target x total cor, wideband shifted 3 samples): the needed VE is 58-62 across these cells, in the start window (<= 1.5 s) and in steady running (> 5 s) alike; current 62-80 (12-23 % rich). 21:14 starts on 15a still read AFR 9.7-9.9 at 0.4-0.9 s with 1 and 3 misses. The 700 rpm column (step 35) and the 1400 column untouched. VE x MAP still rises with MAP. Tune `15b`. Revert: old values |
| 46 | `use_prediction` | "1st Deriv Prediction" -> "No Prediction" (EXPERIMENT) | B2, event 1 after the fire loses rpm on every tooth-logged start, before and after steps 44/45. The logged 'Timing err' (accuracy of timing prediction) is 33-40 % through cranking, 71-127 % at the fire on 16 of 19 starts on 12-14, 0 at idle: the first fire takes rpm 234 -> 441 in one event and the predictor carries it forward (expects about 830, gets 430). No prediction uses the last interval, within 3 % for event 1; costs about 1 deg at most in normal acceleration. Tune `15c`. Revert: "1st Deriv Prediction" |
| 47 | `veTable1` 30/35 kPa x 900/1200 (idle) and 50 kPa x 1200 | idle cells +3 % (44.5/45.0/45.4/46.4 -> 45.8/46.4/46.8/47.8); 50/1200 58.4 -> 62.1 (step 45 undone there) | The owner 12-14 21:24: AFR a bit lean at idle. 10-30 s after the starts 15.2-15.6 vs 14.5, then EGO +3.6-4.2 %. Needed idle VE per log (VE1 x AFR/target x warm-up x EGO, 9 logs 12-14): median 47.1 vs 45 now (2-6 % lean since step 39); the step-33 values before step 39 were 3-9 % rich, so +3 %. Step 45's needed-VE used 'Fuel: Total cor', which includes the always-on air-density and fuel-pressure corrections (0.87 at idle, ~0.95 at 50-80 kPa): 3-5 % low. Redone: 60-80 kPa x 1200 need 59-60 (kept), 50 kPa x 1200 needs 62.0. Tune `15c` |
| 48 | `crankPctTable` 125-225 F | 161/142/123/108/100 -> 145/128/111/97/90 % (x 0.90); 0-100 F unchanged | B2, the owner 12-14 21:43 on 15c: still a stumble. Event 1 fixed by step 46, but start 2 missed events 3-4 and AFR 0.3-1.0 s is still 10.1-11.3 (target ~14). Step 44's cut is the only change that moved both the misses and that AFR. Model: hot crank PW 9.7 -> 8.8 ms at 150 F, 8.6 -> 7.9 at 175 F (model holds on 15a-15c cranks, median 1.010). Tune `15d`. Risk: slower hot fire. Revert: old values |
| 49 | `crankPctTable` 0-75 F | 386/361/325/280 -> 309/289/260/224 % (x 0.80); 100-225 F unchanged | B1/B2 cold start, the owner 12-15: "It stumbles too". The cold bins were still AMP sea-level values; the cranking pulse has no baro term, so at baro 80 they are 25 % rich (step 44 fixed the hot bins). 12-14 cold starts 37 F and 55 F: AFR 0.78 of target 0.3-2 s after the fire, first injection to fire 0.67/0.60 s (hot 0.20-0.40, 68-85 F 0.27-0.33); the hot cut did not slow the hot fire. Also removes the 75 -> 100 F kink step 44 left. Model: 37 F 21.9 -> 17.5 ms, 55 F 20.2 -> 16.2. Tune `15e`. Risk: slower cold fire. Revert: old values |
| 50 | (Parked 12-15 for tunes 15g-17c (the owner: "remove the launch control for now in a new tune"); **ON again 12-17 in tune `17d`** (the owner: "Also. Set launch control."): the default build now includes it, `NB2_LAUNCH=0` rebuilds 15g-17c without it. Same values as 15f; re-checked on the 12-14, 12-16 and 12-17 drives: the clutch signal marks 128/149, 156/164 and 79/86 of the short moving gaps where the gear changes, and the 4000 rpm limiter would never have acted in normal driving (armed samples peaked at 3293 rpm). 235 PASS) launch control: `launch_opt_on`, `launchlimopt`, `launch_opt_bank`, `launch_opt_retard`, `launch_hrd_lim`, `launch_maxvss`, `launch_debounce` | Off -> "Launch" (no flat shift); limiter spark cut -> fuel cut; launch fuel add (+1.5 ms) off; timed retard off; hard limit 5000 -> 4000 rpm (soft zone 200 rpm at 3 deg kept); VSS1 lock-out 25 -> 4.92 mph; debounce 0.001 -> 0.010 s. Input stays Digital Switched In 1, TPS arm 20 % | The owner 12-15: "implement into the current tune, launch control with valid values" (P3 feature by his request; no start, idle or fuel setting touched). AMP MM0105 guide: Digital In 1 = clutch signal (OE switch internal, jumper J6). 12-14 14:54 drive: porteh bit 2 drops at 128 of 149 moving gaps where the gear changes (176 low periods; low 66 % at standstill, 5 % on throttle; never moves in stationary logs); gear ratios 211/124/85/64/52 rpm per mph fit the 5-speed. Replay: the new launch would never have acted in that drive (AMP's 25 mph / 5000 rpm once). Fuel cut like step 4 (catalyst). 4000 rpm is a starting point: adjust 250 rpm from launch logs. Tune `15f`. Check on the car: key on, "Launch in" lights with the clutch down. Power cycle needed. Revert: `launch_opt_on` Off. 171 PASS |
| 51 | `vvt_timing1` 5 cells | 1600 rpm 90/100 % rows 11.5/13.0 -> 0; 2000 rpm 50/60/70 % rows 15.7/17.8/19.5 -> 0 | B15 (P1), the owner 12-15 on 15g at 42 F: "Stumble about 2 s in". The cam overshoots its target 16-42 deg at +0.7-2.1 s on every start where the target is above 5 deg in the first 1 s (21 starts 12-14/12-15); the controller winds up before oil pressure. Replay of 26 starts: max target in the first 2.5 s 12.4-17.8 -> 0-3.1 deg. Driving cost (12-14 14:54): 5.4 % of throttle-open moving samples, median -5.4 deg, ~2000 rpm; full throttle and everything from 2500 rpm up unchanged. Tune `15h` = 15g + step 51, 162 PASS; untested on the car |
| 52 | `tpsThresh` | 3.0 -> 10.0 %/s | B16, the owner 12-15 on 15h: "brief rich blips 'Accel Enr: increases past 100 percent'". Accel enrichment fired with the throttle shut, 8.5-8.7 per minute on 12-15 (TPS ADC flicker 102/103; each blip +1.2-1.6 ms for 0.1-0.2 s, AFR 13.3 -> 11.6). Step 16 lowered the trigger 15 -> 3 on logged TPSdot, but the ECU samples TPSdot faster than the log. Old 15 %/s: 0 blips in 8,936 s closed throttle; 3 %/s: 243 in 3,777 s. Steady-idle logged TPSdot 99.99 % under 4.1 %/s. Cost: none measured (roll-ons at 3-10 %/s run 0.934/0.942 of target with/without AE on the 12-14 drive). Tune `15i` = 15h + step 52, 166 PASS; untested on the car |
| 53 | `crankPctTable` 125-225 F | 145/128/111/97/90 -> 131/115/100/87/81 % (x 0.90); 0-100 F unchanged | B2, the owner 12-15 on 15i: "Starts were almost perfect ... dial that last imperfection out". 15h/15i, 8 starts: every 110 F+ start stalls once at 500-650 rpm at +0.15-0.25 s (172 F: 567 -> 545 -> 594), no 70-100 F start does; min AFR 0.3-1 s 9.4-9.7 at 115-172 F vs 10.4-10.8 warm (110 F: 10.4, the exception). Step 48 moved it the right way (141-178 F rpm +0.5 s median ~990 -> 1067-1249). Cam kick ruled out (hot starts with the controller off caught no better). 225 F = 81 % = manual's near-100 % hot x baro 0.80. Risk: slower hot fire (first injection -> fire now 0.40-0.51 s hot). Tune `15j` = 15i + step 53, 170 PASS; untested on the car |
| 54 | `aseCntTable` 150-225 F | 330/330/330/300 -> 412/412/412/375 events (x 1.25); ASE amounts and 0-125 F unchanged | B2, the owner 12-15 on 15j: "Done with hot start data". 15j fixed the hot catch, but 3-7 s after every 141-172 F start the mixture goes lean while ASE fades: median lambda by second 2-3 s 1.014, 3-4 1.024, 4-5 1.051, 5-6 1.082, 6-7 1.055, 7-8 1.021 (4 starts, 12:53 + 13:11 logs; AFR up to 15.3-16.5). Replay of the ECU's straight-line fade in ignition events ends ASE within 0.3 s of the logged end on all 6 starts at 110-172 F. Sweep of length factors: x 1.25 cuts the worst 2-12 s error from 8.2 % to 3.6 % (3-7 s worst 1.036, 7-12 s worst 0.971); first 2 s change under 2 % | tune 15k |
| 55 | `crankingRPM` | 400 -> 490 (EXPERIMENT) -> REVERTED to 400 (15l worse, 12-15 17:01 log) | B2, the owner 12-15 on 15k: "very slight hickup", "right at the catch", chose the experiment. 13 tooth-logged starts since 12-14: event 1 after the catch gains -27..+15 rpm (catch +195..+220, event 2 +101..+136), through every fuel change, so not fuel. There the ECU leaves cranking (spark 10 -> 12, dwell 9.1-9.6 -> 4.5-4.8 ms) and logs Timing err -19..-25 % on 5 of 6 15k starts. Catch and event 1 run at 400-466 rpm, event 2 at 517-640, so 490 keeps both on cranking spark and dwell. Cost: one more event on cranking fuel (richer early, most on warm/cold starts). Pass: tooth log event 1 +50 rpm or more. Revert: 400. 178 PASS | tune 15l |
| 56 | `maxafr_opt1_on`, `maxafr_en_load`, `maxafr_spkcut_time`, `maxafr_ret_rpm` | AFR safety Off -> On; enable load 100 -> 70 kPa (rpm 2500 and wait 0.5 s kept); kill spark 0.5 -> 0.0 s; resume rpm 2000 -> 7500 (TPS 20 %, MAP 95 kept) | The owner 12-16: "100% drivable after one drive tomorrow. redline pulls and everything". Knock is not monitored (B4), so a lean failure at full throttle would go unseen. MS3 Setting Up 1.5, 4.9: spark cut then fuel cut once the wideband is leaner than target + the difference table for the wait time; resumes only when TPS, MAP and rpm are all below their limits; 0.0 s spark cut with a catalyst. 100 kPa was never reached at baro 80-82. Difference table unchanged: its 85 kPa row (used for all unboosted MAP) is 1.0 AFR, so it trips at 13.8 against a 12.8 target. Resume above the 7000 limiter, so the engine comes back when the throttle is lifted. Replay: longest run past target + 1.0 on logs since 12-14 (380 s above 70 kPa/2500 rpm, incl. the 14:54 pulls) 0.07 s (a neutral free-rev snap); the 11-29 12:11 lean-tune drive would have tripped. 15k pullcheck replay of the 14:54 pulls: 80 kPa row 0.968-1.002 from 2000 to 7000 rpm. Starts and idle untouched. Revert: Off and the old values. 186 PASS | tune 16a |
| 57 | `knk_option`, `knk_maxrtd`, `knk_lorpm`, `knk_hirpm`, `knk_pin_out` | knock input Disabled -> "Safe Mode" with max retard 10.0 -> 0.0 deg (listen only: it cannot change spark); window 1500-6000 -> 700-7000 rpm; window output "Tach Out" -> "Off" | B4, the owner 12-16: knock setup before tomorrow's redline pulls. Wiring of MM0105 Knock In 1 to the factory sensor is unverified (MM9900 sister routes it at 3F); 'Knock in' reads 0 while Disabled, so the logs cannot show it. MS3Pro EVO 1.6.1 manual: one sensor on Knock In 1, thresholds set from knock% logged in safe running. 0.0 is the INI minimum. The window output is only for analogue knock modules and AMP set it to the Tach Out pin the tachometer uses (`tacho_opt3f`), so Off. Read 'Knock in' against rpm: a floor that rises with rpm means the sensor is wired; flat 0 means not. Unverified that the level logs with 0 retard. Other knock settings (Internal, input 1, bandpass 7.27 kHz, thresholds) unchanged. Power cycle needed. Revert: Disabled, 10.0, 1500, 6000, "Tach Out". 195 PASS | tune 16b |
| 58 | `veTable1` 17 cells (35-70 kPa x 2000-3700 rpm; 30/35 kPa x 1200) | cruise cells -4.6 to -8 % (the veweighted 8 % cap); 30/35 kPa x 1200 +2.6 % (46.4/47.8 -> 47.6/49.1) | B11, the owner 12-16: "Build 16c". 12-16 15:26 drive on 16b: cruise AFR 13.4 vs 14.6 target, EGO median 93.9 and at its 92.5 limit for 334 s; veweighted (EGO divided out) 0.84-0.96 at 35-70 kPa x 2000-3700 rpm, 1.027 lean at the two warm-up idle cells. Left out: 15/25 kPa coast, 30 kPa x 2600 (noisy), the 80 kPa row (pullcheck 0.978-1.014 on the same drive). Replay of the drive's cruise (n=7686): open-loop mixture/target 0.876 -> 0.943 (5-95 % 0.870-1.051), still rich: a second pass is expected. Revert: old values in the build comment | tune 16c |
| 59 | `knk_maxrtd`, `knk_lorpm`, `knk_hirpm`, `knock_thresholds` | max retard 0.0 -> 10.0 deg (knock retard ON, Safe Mode); window 700-7000 -> 1500-6000 rpm (AMP's); thresholds flat 50 -> 26/26/26/26/36/41/61/65/73/100 at 500-7000 rpm | B4. 12-16 drive (listen-only): sensor live, full-throttle levels equal fuel-cut coasting (no knock) in 10 pulls to 6631 rpm; AMP's flat 50 would have been crossed by noise at 5200-6600. Curve = ceil(1.15 x the knock-free maximum of 'Knock in' and the 4 cylinder channels) per rpm point (CLT >= 160 F, starts excluded); 1500 rpm raised to 26 because a 190 F hot-restart flare read 23.2 at 1509 rpm. Replay of the whole drive: 0 samples over, closest 92 %. The 1.15 margin is my choice, not sourced; no tap test, so catching real knock is not proven. Revert: 0.0, 700, 7000, 50. 197 PASS | tune 16c |
| 60 | `vvt_startdelay` | 10.0 -> 25.5 s (the INI maximum) | B15 (P1), the owner 12-17: "Fix cam swing". The delay counts from ECU power-up (SecL), not from the start. In 5 logs (12-14 to 12-17): the 5 starts cranked within 10 s of key-on had no swing (the cam reading only decays to -3 deg) and the controller came on at SecL 9-10 holding -2.7..+0.6 deg at 33-44 % duty; all 13 starts cranked later (SecL 18-32) had the controller on at the fire and swung to 30.6-42.5 deg (12-17 47 F: 37 deg at +3 s, rpm 1906 -> 1657). Cause in the logs: the reading starts at the 264.6 register and halves each cam event, the PID chases it to 70-94 % duty. 25.5 s covers starts cranked within about 24 s of key-on (9 of the 13); later cranks still swing (no other start hold in 1.6.1). Cost: cam parked until 25.5 s after key-on. Revert: 10.0. 201 PASS | tune 17a |
| 61 | `logFieldOffset`, `logFieldLength` (SD card log fields) | AMP's 21 fields (39 of 55 bytes) -> 30 fields (53 bytes): added engine status bits, AFR 1 target, Knock in, accel enrichment, knock retard, lost-sync reason, EGO cor1, VSS1, closed-loop idle target | The owner 12-17: wants a log of every drive; "Yes" to adding channels. The ECU's SD card already logs every key-on (status "SD Log" 92-100 % of every laptop log 12-14..12-17, error 0, files 286 -> 365), but its field list had no AFR target, EGO, speed, knock or AE, which the analysis tools need. Logging only: no fuel, spark, idle or cam setting changes. Each field is a whole outpc scalar (INI [OutputChannels]), in offset order, inside the 64-byte block. Not verified: whether TunerStudio decodes card files recorded before the change with the new list, so import those first. Revert: the 21-entry lists in the build comment. `cdiff.py` skips array constants, so the diff against 17a was checked by comparing every constant: only these two differ. Test change: the INI-limit reader now skips the trailing `noSizeMutation` flag these two arrays carry. 209 PASS | tune 17b |
| 62 | `pwmidle_cl_initialvalues_duties` / `_steps` (idle initial-value table, 5 CLT rows x 5 rpm columns) | rows 20 and 50 F lowered 26 steps (10.2 %), rows 80 and 110 F lowered 11 steps (4.3 %), row 140 F untouched, every rpm column alike (50 F row 32.1 -> 21.9 % at 800 rpm, 47.8 -> 37.6 % at 1100) | B5, the owner 12-17 on 17a: "when the car was still warming up. At stop the revs were still higher than normal" ... "until it gets to 0 mph". AMP 1.6.1 manual 7.4: on throttle lift the valve opens to the initial-value table (X target rpm, Y CLT since step 41) + the dashpot adder, and idle control only starts below 4.9 mph. 12-16/12-17 logs: the table at the target rpm exceeds the measured steady idle valve need by +13.2 / +10.1 / +7.3 / +6.9 % at 40-60 / 60-80 / 80-100 / 100-120 F (n 519-940) against +2.9 % hot (n 2258), the roll-to-stop that is fine. The valve held while coasting is 17 / 15 / 13 / 10 % over the need warm-up vs 9 % hot (about 55 rpm per %; 12-17 at 97 F rolled in clutch-in at 1900 rpm, 1574 at the stop, on target 6 s later). After: +3.7 / +3.8 / +2.9 / +2.6 % (the hot relation, never below the need, so no undershoot at idle entry). The AMP rows are too high for this engine with the new idle valve. Duty and steps twins changed together (same byte 940). Not seen on the car; 20 F row has no idle data (coldest 47 F), lowered like 50 F. Revert: the old values in the build comment. 217 PASS | tune 17c |
| 63 | `spk_mode0`, `timing_flags` (OPT-IN: built only with env `NB2_WHEEL36=1`; tune 18a is the commissioning file for the Flyin' Miata 36-2 crank wheel; the default build and 17a-17d are unchanged) | decoder "Miata 99-05" -> "Miata 36-2"; "Use Table" -> "Fixed timing" (`fixed_timing` 10.0 as before) | F3, the owner 12-18: the Flyin' Miata wheel for the 02 Miata arrives ("32 teeth", then "36 teeth", then "the fm one"). AMP MS3Pro 1.6.1 manual 5.3: "Miata 36-2" is "specifically written for '99-'05 Mazda Miatas running the Flyin' Miata crank trigger and the stock '99-'05 cam sensor", with full sequential ignition and VVT; "HD32-2" is a Harley decoder with no cam sensor. Flyin' Miata's page: factory sensors, a 99-05 crank sensor is required (this car has one). The INI has no other field for the mode. Fixed 10 deg until a timing light confirms the offset, because the real spark angle on the new wheel is unknown. NOT set, because no source gives a value: `triggerOffset` stays 10.0 (the 4-tooth wheel's number) and `ICIgnCapture` stays "Falling Edge" (AMP's base tune for the 99-05 mode; the manual says Rising Edge for both modes, which AMP's own base does not follow), so both are PLACEHOLDERS to be found at the car (a wrong edge drifts the timing with rpm; INI help). `vvt_min_ang1` 264.6 was measured with the old decoder: re-read the cam angle at rest after the swap. Against 17d only these two constants differ (checked). Never run 18a on the 4-tooth wheel, and never run 17d on the 36-2 wheel. Revert: the old values. 245 PASS | tune 18a |
| 64 | `veTable1` 8 cells (45 kPa x 3100 rpm; 50, 60 and 70 kPa x 2600/3100 rpm; 70 kPa x 3700 rpm) | 45/3100 69.9 -> 64.4, 50/2600 69.4 -> 65.5, 50/3100 66.1 -> 61.9, 60/2600 71.7 -> 68.0, 60/3100 71.6 -> 67.2, 70/2600 80.4 -> 75.8, 70/3100 76.7 -> 71.6, 70/3700 84.0 -> 78.5 (each -5 to -8 %) | B11 second pass, the owner 12-18: "Build cruise trim". 12-18 16:04 drive on the tune in the car (17d plus a 6500 rpm limit and 1-2 deg less high-load spark: none of that touches fuel, so the VE table was 17d's): cruise 50-70 kPa x 2600-3700 rpm read 0.934-0.949 of target, as step 58's replay predicted (0.943). `veweighted.py` (warm, steady, EGO divided out): 50 kPa 0.944/0.937 (weights 95/83), 60 kPa 0.949/0.939 (229/182), 70 kPa x 3100 0.934 (127); 70 kPa x 2600/3700 0.943/0.934 (weights 51/38, under the 60 bar, taken so the row has no dip at 3100). 45 kPa x 3100 (weight 39, 0.882) is added because the 50 kPa cut put it above 50 kPa in fuel (VE x MAP 3146 vs 3095): the first test run failed that check, the cell fixes it. Left out: the 80 kPa row (pullcheck 0.975-1.005, the band step 58 accepted), other 40/45 kPa cells (weights 13-29), 15/25 kPa, idle cells (0.98-0.99). Replay of the drive's cruise (n=3323): 0.937 -> 0.981; the changed region (n=1403) 0.937 -> 0.996 (5-95 % 0.929-1.024), no lean overshoot. Two files: `18b_steps14-41+44-62+64` (default build, 17d + step 64) and `18b_car+cruise64`, the same 8 cells on the car's own tune (`tools/build_on_car.py`). Revert: the old values. | tune 18b |
| 65 | `RevLimNormal2`; `RevLimRpm1` last two cells | 7000 -> 6500 rpm; coolant curve 4000/4500/5000/5500/6000/6500/7000/7000 -> 4000/4500/5000/5500/6000/6500/6500/6500 | The owner 12-18: "prevent ping, keep limit and launch control". The 6500 rpm limit is the owner's own change in the car's 12-18 16:05 tune (made outside this repo); kept. 12-18 16:04 log with it: peak 6495 rpm, the retard ramp starts about 6400 (2-11 deg), fuel cut once, no runaway. Fuel-cut type, progressive retard and hysteresis unchanged; the 4000 rpm launch limit is under every curve point. Revert: 7000 / 7000, 7000. 276 PASS (steps 65-68) | tune 18c |
| 66 | `advanceTable1` rows 65-250 kPa x 2000-7500 rpm (120 cells; the spark table's own axes `smap_table1` / `srpm_table1`, not the fuel table's) | -1.0 deg at 2000 rpm, -2.0 deg from 2600 rpm up (80 kPa row 28.8 -> 26.8 at 2600, 32.6 -> 30.6 at 6000) | Same request. The car's own change (12-18 16:05 tune), kept; its table reproduces the logged spark to within 0.07 deg on 99.9 % of 2,838 loaded samples. Replay of the drive: full-throttle pulls 3500-6000 rpm read a median 0.65 of the knock threshold, max 0.89, so it only adds margin. Power cost not measured. Revert: add the degrees back | tune 18c |
| 67 | `advanceTable1` rows 75/80/90/95 kPa x 1500 and 2000 rpm (8 cells; plus 100 kPa x 2000 rpm capped 15.7 -> 15.6 so spark never rises with load) | -2.0 deg each (on top of step 66: -2.0 at 1500 rpm, -3.0 at 2000 vs 17d). 80 kPa row now 14.5 / 19.1 deg at 1500 / 2000 rpm (was 16.5 / 22.1) | Same request, my own step. The 12-18 drive's one knock retard event (400.06-402.23 s: rpm 1601-3002, 75-81 kPa, table spark 18.5-21 deg, cylinder 2 25.2-30.0 against the 26 threshold = up to 1.15x; ECU pulled 3 then 1 deg and recovered): the thin margin is exactly 1500-2500 rpm at 75+ kPa (p95 1.00, n=89); everywhere else the level is a median 0.5-0.7 and under 0.95. Not proven to be real knock (a stationary rev, one cylinder). Replay: the 7 event samples get 2.0 deg less; 5.7 % of warm loaded samples change (1219-2560 rpm, 70-81 kPa), mean 1.4 deg; full throttle from 2600 rpm up is untouched. Costs some low-rpm full-load torque (not measured). Revert: add 2.0 back (and 0.1 at 100 kPa x 2000) | tune 18c |
| 68 | header `tuneComment` (documentation only) | "Best attempt: launch off, ..." -> "18c: 6500 rpm limit, launch control ON ..., knock retard ON ..., spark ..." | The car's comment said launch off; launch is on (step 50). The ECU never reads it | tune 18c |
| 69 | `wueBins` (warm-up enrichment) at 60, 100.5 and 136 F | 130 / 109 / 105 -> 118 / 105 / 104 % (-9.2 / -3.7 / -1.0 %); the other seven points and the temperature axis unchanged, curve still falls and ends at 100 % | The owner 12-19: "new warmup idle logs avail", then "Build trim" after the review. Steady closed-throttle idle after ASE, EGO divided out (`coldstart.py`), pooled over five cold-soaked starts (CLT 37-52 F at the crank: 12-14 10:45, 12-15 12:13, 12-16, 12-18, 12-19): open-loop mixture/target 0.814 / 0.821 / 0.828 / 0.869 / 0.897 at 50-99 F (n 1416-1817 per band; AFR 11.6-12.9 against 14.5), 0.903-0.925 at 100-129 F; EGO is inactive until about 100 F. The curve (130 % at 60 F) implies the engine needed about 104 %: too rich for this engine, or the wideband reads rich in a cold exhaust (unverified). Counter-evidence: five engines cranked warm (CLT 55-106 F after a recent run) read 0.90-0.99 at the same coolant temperatures, and the curve has no input for how cold-soaked the engine is, so about half of the cold excess is taken out. Replay with the same samples: cold 0.814-0.897 -> 0.883-0.941 at 50-99 F (still rich), warm-engine 0.897-0.993 -> 0.974-1.023 (worst 1.023 lean at 100-109 F, EGO active there); first 20 s after the fire: cold starts worst median 0.973 -> 1.003, warm-engine starts worst 1.036 (the 99 F start of 12-15 12:53, 2-5 s; the hump the B2 steps fought was 1.10-1.13). Cranking fuel and ASE untouched. Not seen on the car. Revert: 130 / 109 / 105. 290 PASS (steps 69-70) | tune 19a |
| 70 | header `tuneComment` (documentation only) | "18c: ..." -> "19a: ... warm-up fuel 1-9 % lower at 60-136 F" | Names the file and the trim. The ECU never reads it | tune 19a |

## Measured state after the changes (11-28 evening)

- **Warm idle:** 950 ± 8 rpm, 0.99 of target fuel, closed-loop correction at about 99%.
- **Hot restarts at 175-182°F:** no dip in the last two (17:29, 17:32). 30-minute soak in a cold garage (cooled to 141°F): clean.
- **A/C:** dip of 40-65 rpm, steady 1010-1015 rpm against a 1000 target.
- **Full-throttle targets:** 12.9-13.0 AFR and a 25° cam target confirmed in logs.
- **Injector duty predicted at 7000 rpm full throttle:** about 49%. The fuel equation was validated: the logged/predicted pulse width has a median of 1.000.
- **Idle valve noise:** the MS3 drives the valve at 306 Hz (`pwmidle_freq_scale`). This note once called the hum normal; the owner says the high-frequency sound from the IACV is NEW (never heard before the standalone work) and it is also there on the stock ECU. Treat it as a real change, not normal: old valve (the previous owner cleaned it, so it had problems before) or an air leak at its gasket or hoses. See the 12-05 notes.

## The built tune = the car (12-01) plus steps 14-17 (16 loaded 12-01; 17 is the next test)

`..\CurrentTune.msq` (12-01 15:48) = the build through step 13 (cdiff). Steps 14 (dashpot) and 15 (loaded VE, second pass)
are built but not loaded. The 11-29 history: the 12:26 log shows steps 12-13 loaded at 42 s and the valve at lift-off
still 33.3 % (dashpot 3.136), so step 14 wasn't in it.

12-01 composite-logger capture (`..\DataLogs\composite\2026-12-01_14.29.29.csv`, four captures): the first has the ECU
dropping and regaining sync every ~0.8 s for 18 s at idle (22 losses of 28-44 ms each, i.e. a missed spark about
once per 14 revolutions); the other three, at the same idle, hold sync 100 % after the catch (one loss each at the
moment of catching, none after). If the first was recorded on the old cam sensor, it is the before and the other
three the after. Lost sync count was 0 in all the 12-01 datalogs. NEUTRAL TESTS DIFFER FROM DRIVING (12-01 16:57): with `engine_state_flags_use_vss` On (step 13) and VSS = 0 in neutral, the ECU treats closed
throttle as idle at ANY rpm, so on lift-off from 2400 rpm it switches to idle-advance spark (7 deg) and engages the idle PID, flipping
spark between 7-10 and 19-23 deg as rpm falls. With the car moving above 4.9 mph it uses the table spark and leaves the idle valve
alone until the speed drops. Judge lift-off spark behaviour from a drive, not from neutral.
CORRECTION 12-01: `knk_option` is Disabled, so the logged 'Knock in' and 'SPK: Knock retard' channels always read 0; they are NOT evidence of no knock. Only listening is. Earlier notes that cite them mean 'nothing observed', not 'checked'.
12-01 16:51 (step 20 loaded, VE1 matches the table to 0.05; knock 0, sync 0, 9 composite captures hold sync 94-100 %): neutral acceleration 868 / 886 / 1302 / 1316 / 1148 rpm/s at 1000 / 1250 / 1500 / 1750 / 2000 rpm; mixture 0.98 at 1000-1500, 1.00 roll-ons at 1500-2000, small mixed samples elsewhere. No change made; next: a loaded drive.
12-01 16:45 (step 19 loaded, spark matches the table to 0.03; knock 0, sync 0): acceleration at 1000-1250 rpm 228 -> 704 rpm/s; 1750-2000 543-712. Off-idle mixture 1.05 (n=79) -> step 20. Idle after blips runs +37..+56 rpm above target (dashpot, by design), no hunting. The owner: better and better, not there yet.
12-01 16:40 (step 18 loaded; logged spark matches the step-18 table to 0.03; Knock in 0, knock retard 0, sync count 0): open-throttle mixture 0.99-1.00 at 1500-2500 rpm, 1.035 at 1000-1500 (n=21), cam-advancing 1.045 (n=16). The owner listened for pinging.
12-01 16:30 RESULT of step 17 (injector timing off): with the cam advancing at 5-20 deg/s the mixture is 0.993 of target (n=19), 20-60 deg/s 1.027 (n=9), cam still 1.000 (n=105); before it was 1.13-1.16 lean on the same measure. Step 17 stays. Composite captures 2-6 hold sync 98-100 %.
12-01 cam finding (all 11-29 and 12-01 logs, `tools\camlean.py`): at steady throttle, 1000-2800 rpm, mixture is on target while the cam is
still (1.007, n=3,261) and 13-14 % lean while it advances at 5-60 deg/s (n=309); with rpm held steady and the cam moving it is
17-25 % lean, with the cam still and rpm rising only 0-9 %. Where the feel changes (about 2100 rpm) is where the cam schedule
steps: the car's `vvt_timing1` is 0 deg at 1600 rpm and 15.7-21.2 deg at 2000 rpm for 50-80 % load (step 3b parked the 1600 column
at 0 for idle; AMP's own ramps 6.7-12.9 -> 15.7-21.2, about half the step). Step 17 tests the injector-timing link. If it
doesn't remove the lean-while-moving, next candidates: soften the 1600-2000 rpm cam step (my step 3b), and `vvt_slew`.
12-01 16:18 log (neutral revs, step 16 loaded; the owner: "a bit better"): accel enrichment now active on 67-80 % of the
gentle roll-ons (was 29-38 %), their median mixture 0.97-1.00 of target (was 1.02), 90th percentile 1.04-1.10 (was
1.08-1.16); small samples (n=8-14 per band). The composite file grew to five captures: captures 1-4 hold sync 98-100 % after the
catch, capture 0 is the one that dropped sync every 0.8 s. No driving yet (speed 0), so steps 14-15 are still untested.
12-01 16:07 log (neutral revs, steps 14-15 loaded
-- logged VE1 matches the table to 0.06): steady-state mixture on target either side of 2100 rpm (14.4-14.8 at 1700 and
at 2200 rpm), but lean roll-ons below the AE trigger (step 16), and the VVT cam target ramps 0 -> 18 deg between
about 1700 and 2000 rpm with spark 16-21 -> 27 deg, which is where the feel changed; not touched (no evidence yet).

12-01 cam sensor swap (Beck/Arnley 180-0441): three stationary starts at 59, 80 and 92°F, Lost sync count 0, idle within 10 rpm
of target, cranking 0.80-0.93 s. First-start wideband was invalid for the first 14 s (cranking sag at 9.0 V). ASE end
still reads 3-13 % lean on every start from 43 to 92°F, but a fit over six starts shows lengthening the counts only improves
mean error from 3.5 % to 3.1 %, so ASE is unchanged. No driving in these logs, so nothing new about load or the idle lift.

11-29 heat soak: after the long idle sessions, MAT read 83-94°F (51°F on 11-28). Air-density correction then cuts fuel,
which likely adds to the lean-under-load (1.09-1.11 on 11-25/11-28, 1.25 on 11-29), and the idle initial value (looked up
by MAT) is lower. Both point at the MAT reading when heat-soaked. Avoid long idles before driving tests.

`tunes\CurrentTune_altitude_2026-11-28.msq` matches `..\CurrentTune.msq` (written 11-28 21:26 MST) in every
setting (`cdiff.py` shows no differences either way). Before 11-29 they differed in three settings, and the owner chose
to make the build match the car: `taeTime` stays 0.2 s and the A/C adder stays 7.84 % (steps 5 and 10 trimmed),
and the owner's cold ASE lengths are step 11. Whenever the car's tune changes in TunerStudio, run `cdiff.py` against
`..\CurrentTune.msq` and bring the change into `build_tune.py` as a step.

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
- Batt V read 15-16 V with the engine off from about 9 s after key-on in both logs (alternator duty 0). The owner
  confirmed a battery charger was connected, so these readings are expected, not an ECU fault. Running voltage
  was 14.6 V, on target. The cranking voltages (10.6-10.8 V minimum) were charger-assisted, so they don't count as
  the battery-only cranking test in open item 6.

## 11-29 cold-morning start (`..\DataLogs\2026-11-29_11.09.25.mlg`, CLT 43°F, MAT 45°F, battery only)

Tune: the matched build. Stationary test, because the ECU isn't mounted yet. It idled about 34 minutes to 185°F,
then a hot restart.

- **First attempt stalled as it caught: lost sync, reason 31.** It cranked 1.20 s at 155-161 rpm, fired (354 rpm),
  then the ECU lost crank/cam sync and stopped. The owner then cycled the key (`SecL` restarted). The second attempt
  cranked 1.07 s at 158 rpm and started cleanly. Minimum cranking voltage was 9.7-9.8 V, and key-on voltage 12.6 V.
- **Lost sync at the crank-to-run moment is recurring:** 7 events in 6 of about 89 logs since 11-22, all at
  230-370 rpm, codes 31 and 32 (one 0), at 10.9-13.7 V, so voltage isn't the pattern. The INI doesn't define the
  codes. Look them up in the AMP MS3Pro 1.6.1 manual. Capture a crank with TunerStudio's composite/tooth logger.
- **Cold ASE at 43°F lasted 14.1 s (520 cycles) but ran lean late:** factor 1.11 at 12-14 s after firing and
  1.09 for 5 s after ASE ended, then 1.04 and 1.00 by 15-30 s. The first 12 s have no wideband data, because the
  key cycle restarted the wideband's warm-up.
- **The warm-up curve is right; the richness is an idle baseline.** Steady idle needed 0.95-0.99 at every band from
  40 to 199°F, flat with temperature, including fully warm (WUE 100) at 0.94-0.95 with EGO pulling 4-6% (limit 5%).
  Warm idle by log: 16:51 (long stationary warm-up) 0.954; 17:12 0.960; 17:17 and 17:22 (short idles after drives)
  0.986-0.987; today (34 min stationary) 0.952. Long stationary idle reads about 4% richer than short idles. Don't
  change `wueBins`. Don't cut idle VE from stationary logs alone, because that would make normal idles lean.
- **Idle control is OEM-like:** across 30,574 samples the idle was never more than 100 rpm from target. Minimum
  926 rpm. Running 14.6 V.
- Procedure lesson: after a stall, leave the key **on** and wait 30 s before cranking again. A key cycle restarts
  the wideband's warm-up and loses the start's AFR data. The hot restart at 2245 s lost its first 12 s the same way.

## 11-29 hot restart (`..\DataLogs\2026-11-29_11.51.20.mlg`, CLT 179°F, MAT 91°F)

About 4 minutes after the 34-minute idle ended. Procedure followed (cranked 64 s after key-on, wideband valid).
Cranked 0.74 s at 187 rpm, minimum 10.1 V, no sync loss. Flare peaked at 1150 rpm. AFR 12.8 for the first 2 s
(0.89 × target), then on target through ASE (27 %, 9.8 s): 0.99 during, 0.99 as it ended, 0.99 after. **Step 9
confirmed on a real heat soak:** there's no lean dip at the end of ASE. Before step 9 it went to 16.2. Warm idle
afterwards 0.97-0.99.

## 11-29 first drive after relocating the ECU (`..\DataLogs\2026-11-29_12.11.55.mlg`) - ran badly, stalled

- **Lean under load.** Part-throttle pulling away at 1400-3900 rpm puts MAP at 76-81 kPa (full load at this
  altitude) even at 20-60 % TPS. AFR was 15.9 against a 13.1 target, with EGO adding 5-10 %. The fuel factor was
  1.25 (n=691), worst at 80-90 kPa from 2000 to 3700 rpm (1.26-1.30). `loadStoich` is "include AFRtarget", so the
  AFR table is in the fuel calculation. Earlier logs with load data were already lean there (11-25 16:03 1.11,
  n=65; 11-28 17:12 1.09, n=25), so the VE cells are low. But today is much worse, right after the ECU move. Warm
  idle MAP is also 47.6 kPa against 43.7-44.3 before. Check the MAP hose to the relocated ECU (MS3Pro internal MAP
  sensor), vacuum leaks and fuel pressure before correcting VE. **No sustained load until fixed.**
- **Stall on return to idle.** Coasting down with the clutch in from about 2000 rpm, the idle valve had drifted to
  21 % (warm idle needs about 37 %) by the time rpm crossed the 950 target. Rpm fell to 343, then lost sync (reason
  32) and stalled at 144 s. The same undershoot happened at 39 s (693 rpm), 45 s (830), 92 s (865) and 119 s (850).
  Settings involved: `pwmidle_dp_adder` 3.136 %, `pwmidle_cl_initialvalues_duties` (looked up by MAT, which was
  82-94°F), `pwmidle_close_delay`, PID gains. Stationary tests can't show this.

## Open items, in priority order

00. **Lean under load and stall on return to idle (11-29 drive, above).** MAP hose checked (connected); MAP reads
   82 kPa engine-off as before. Steps 12 (VE +10 %) and 13 (VSS for idle state) built. Next: load them, gentle drive,
   second VE pass. Vacuum leaks and fuel pressure are still unchecked. (Superseded: fuel pressure checked 12-13, pass; the owner: do not raise again; no leak hunting.)
0. **Lost sync as the engine catches (7 events since 11-22, codes 31/32).** Look up the codes in the AMP 1.6.1
   manual, log a crank with the composite/tooth logger, and check the cam and crank sensor connectors and wiring
   routing, especially while the ECU is being relocated. Fix this before any further start tuning.
1. Cold-morning start below 100°F. Done once at 43°F on 11-29 (above). Cold ASE runs about 10% lean at its end.
   Repeat with the key left on after any stall, to get the first 12 s, before changing `asePctTable` cold points.
2. A hot restart in warm weather after a drive, such as a 10-15 minute stop. Partly done 11-29 (after a long idle, 4 min soak, clean). Still to do after a real drive once the ECU is mounted.
3. 15-20 minutes of normal driving, waiting 30 s after key-on first, to tune the cruise VE cells (light load, 2000-3500 rpm).
4. Full-throttle pulls in 3rd gear from about 2500 to 6800 rpm. Run `tools/pullcheck.py` on them to correct the full-throttle VE cells. After that, tune timing with knock monitoring.
5. Acceleration enrichment. Lean spikes are smaller now. There's a mild rich dip (12.5-13) about 0.9 s after a stab. Driving data will show whether it needs trimming.
6. Battery and starter. Do voltage-drop tests on the positive and ground cranking paths using a meter recorded on the phone. Repeat the cranking test with a fully charged battery.

## Tools

Run them from this folder with `py -3` (Windows) or `python3`. Arguments with wildcards are expanded by the scripts themselves, so quote them in PowerShell.

| Script | What it does |
|---|---|
| `tools\build_tune.py SRC DST` | Applies changes 1-28 (duty and steps twins together!) to the source snapshot. Add new changes here as new numbered steps, with their evidence in the comment |
| `tools\test_tune.py SRC DST INI LOGS...` | 78 checks: file structure, encoding, INI ranges and options, only intended changes, and log replays (AFR and VVT target models, idle, start flare, VE and warm-up, ASE, A/C) |
| `tools\test_pullcheck.py TUNE` | Synthetic-pull test of the pull analyser |
| `tools\pullcheck.py TUNE LOGS...` | Full-throttle VE corrections from pull logs (skips the first 0.5 s, divides out EGO, caps at 10%) |
| `tools\veweighted.py TUNE LOGS...` | Weighted steady-state VE error per cell (warm, steady, wideband lag-shifted) |
| `tools\asesim.py LOGS...` | Models post-start enrichment against logged values; predicts AFR with new ASE settings |
| `tools\starts.py FOLDER` | Every crank in the logs: battery sag, cranking rpm, crank time |
| `tools\wb2.py FOLDER YYYY-MM-DD` | Wideband valid and dead windows per log |
| `tools\coldstart.py LOGS...` | Per start: crank and flare, AFR in each ASE phase, warm-up idle fuel factor per CLT band, tip-ins, battery. Its WUE curve must match the tune that ran |
| `tools\dump.py TUNE name ... @table,xbins,ybins` | Prints settings and tables |
| `tools\cdiff.py A.msq B.msq` | Every constant that differs between two tunes |
| `tools\startcheck.py LOGS...` | Start gate S1-S6 for every crank |
| `tools\startreview.py LOGS... --tooth CSVs...` | Per start: crank, catch (s and events), AFR windows, cam overshoot; per-event misses from tooth logs |
| `tools\mlglib.py` | MLVLG v2 log reader used by the others |
| `tools\build_camsweep.py SRC PLUS MINUS`, `tools\test_camsweep.py` | Full-throttle cam sweep test files: the 90/100 % baro cam rows +3 / -3 deg (2000-6000 rpm), nothing else |
| `tools\camsweep.py BASE.msq LOGS...` | Per full-throttle pull: cam offset vs BASE (from the logged target), knock retard; per 500-rpm band and offset: airflow (wideband/target x EGO) and rpm/s by gear; best offset per band |

Rebuild and test (expected result: "ALL CHECKS PASSED", 78 PASS):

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
| `drive-intake` | Start of every session: pull new logs and CurrentTune.msq from Google Drive, cdiff against the last tune sent |
| `start-review` | Every start in new logs: `tools/startreview.py` + start gate, against the B1/B2 criteria and earlier starts |
| `second-opinion-review` | Check advice from other AIs, forums or tuners (and their .msq files) against the evidence before acting |
| `tooth-log-analysis`, `bug-flow`, `autotune-review`, `supercharger-prep`, `portable-logger` | Tooth logs; the bug list; vetting autotune output; boost prep; laptop-free logging |
| `..\.claude\skills\tuner-pro-master`, `miata-nb2-master` | Master tuner and mechanic views; they share one set of start rules |
| `..\.claude\skills\fuel-chemistry-master` | Fuel and combustion chemistry: E10/E85 and stoich, lambda vs AFR, octane and altitude, volatility and season, cold-start film, hot-soak restarts, misfire effect on the wideband. Uses the same shared rules |
| `..\.claude\skills\colorado-emissions-master` | Colorado emissions (Aurora, Air Care Colorado): test type (IM240 expected for a 2002), what fails a car, reading a failed report against logs, running clean, waiver and RapidScreen, the 2024 tampering law and CARB EO status of the MS3 and supercharger. Source-labelled; no ways around a test |
| `..\.claude\skills\track-day-master` | Track days / HPDE: tune and car readiness gates (B4 knock, lean and overheat protection), tech and convertible roll-bar rules, altitude, session logging and checks. Organizer rules and specs labelled |
| `..\.claude\skills\miata-diy-master` | DIY repair and maintenance: searches the web for common NB problems and fixes, and answers each job with tools down to drive and socket sizes, torque specs (in-lb vs ft-lb), parts and gotchas. Every size and spec is source-labelled; conflicts shown; FSM wins |
| `..\.claude\skills\parts-locator-master` | Parts sourcing: exact part and Mazda number from the issue, quality tiers, price cross-reference (genuine-Mazda online dealers, Miata specialists, RockAuto, Aurora stores, marketplaces, used yards), local same-day vs online delivery to Aurora, landed cost. Prices and stock dated; never buys. Logs results in `PARTS.md` |
| `..\.claude\skills\engine-timing-master` | Ignition and engine timing: trigger and offset (timing-light check), spark table and corrections, dwell and coils, wasted spark, prediction, knock input (MM0105 rear pin B = Knock Sensor 2; input 1 unverified), VVT and timing-belt effects, altitude knock margin; upgrade paths with gates (knock sensing first, plugs, 36-2 wheel, COP, boost retard, E85). Source-labelled; advance changes still go through `knock-timing` |
| `..\.claude\skills\autocross-master` | Autocross / SCCA Solo: grid hot restarts (B2), tip-in and fuel-cut re-entry, 2nd-gear limiter, heat soak, reading run logs, classing with the standalone ECU, tech, Rocky Mountain Solo venues. Rulebook items labelled |

`tools\asesim.py` hard-codes its OLD/NEW ASE tables (OLD = the 16:25 source, NEW = the built tune as of 11-29).
Set both to the tunes being compared before using it on other tunes.

## Reference files

- `tunes\AMP_base_MSPNPPro_MM0105_1.6.1.msq`: AMP's base tune for this ECU. The 16:25 source differs from it only in about 20 deliberate settings: trigger offset and crank timing 10°, ASE lowered, cold warm-up raised, idle VE (+10-30% at altitude idle) and alternator and VVT start delays.
- `tunes\source_CurrentTune_2026-11-28_1625.msq`: the tune the build starts from.
- `tunes\CurrentTune_altitude_2026-11-28.msq`: the current built tune. It is not exactly what is in the car;
  see "The tune in the car differs from the built tune". `..\CurrentTune.msq` is what the ECU has.
- `..\restorePoints\`: TunerStudio's automatic snapshots, 11-24 to 11-28 18:58.
- `reports\test_report.txt`: the last full test run.
- `PARTS.md`: parts installed on the car and dated part quotes (kept by `parts-locator-master`).
- Spreadsheet of the hot-restart results: "Miata Hot Restart Results" in the owner's Claude artifacts.

## 91 vs 97 octane tunes (12-02, the owner's request: max power with no pinging; run about 97 octane)

- **91 tune** = `NB2_tune_2026-12-02e_steps14-26.msq` (the current build). Safe default; Colorado premium.
- **97 tune** = `NB2_tune_2026-12-02e_97octane.msq`, made by `tools/build_97.py` from the 91 file and checked by `tools/test_97.py` (5 checks):
  advanceTable1 only, 48 cells raised, rows 60-80 kPa at 2000 rpm and up, max +1.8 deg (80 kPa row +1.5..1.8 at 2600-4900 rpm, +0.7 above),
  none above 34.0, advance still falls with load. **Never run it on 91.** Keep the one in the car matched to what is in the tank.
- Not validated: no loaded pulls yet, knock input disabled, only ear. Expected gain is small (the table is already near 33-34 deg at cruise;
  most of the full-throttle gain left is VVT cam and AFR, see `wot-power`). Next: loaded 3rd-gear pulls A/B, rpm/s from the logs, and only keep a step that gains.
- Blend maths (pump AKI, assuming the race gas is an AKI/(R+M)/2 figure): 91 x + 100 (1-x) = 97 gives 1/3 pump premium : 2/3 100-octane unleaded race fuel. Octane boosters rarely add more than 1-3 points.
- **the owner 12-02: get the 91 tune running right first, then modify it for higher octane.** The 97 file is parked: do not send it or build on it until the 91 tune has passed loaded pulls (mixture, no ping, rpm/s) on the car.

## 12-02 first road drive: the car is far weaker than the engine's air and fuel say it should be
- `2026-12-02_11.25.57.mlg` (10 min, 1st/2nd/3rd gear, rpm to 5515). Gear ratio from rpm/VSS is constant within each gear (1st 205, 2nd 122 rpm per mph, vs 211 and 127 expected), so VSS is right and the clutch is not slipping.
- Full-throttle acceleration: 1st gear 300 rpm/s at 2000-4000 rpm (about 1.5 mph/s, 0-20 mph in about 10 s), 2nd gear 165-176 rpm/s at 4000-5500, 3rd gear 22 rpm/s at 4000. A healthy NB2 is several times that.
- Wheel power estimate from speed gain: roughly 15-25 hp at 4000-5500 rpm, with grade and mass unknown. The engine's logged air and fuel (VE 84 %, MAP 79 kPa, PW 9.4 ms, duty 43 % at 5400 rpm) imply about 80 hp. The mismatch points at drag in the car (brakes, drivetrain), a very steep grade, or heavy ignition/cam error, not at the mixture alone.
- Idle MAP has been 43-50 kPa (baro 80-82) in every log since 11-25, so the engine's idle vacuum did not change with any tune step.
- Not yet done: neutral free-rev test, level-road coast-down in neutral, hot-wheel/brake-drag check, timing light at 3000 rpm against the logged 31-32 deg, compression test, fuel pressure gauge.

## 12-02 evening: timing mark vs true TDC (The owner)
- The owner checked cylinder 1 TDC against the crank pulley and says the pulley mark is **off by 6 degrees** from true TDC. Direction not yet confirmed by him: his words ("needs to come back a few degrees") imply the dot is PAST the zero tick at piston TDC (real timing 6 deg MORE advanced than displayed, offset 16); the engine evidence implies real timing LESS advanced than displayed (offset 4): weak power, rpm/s jumped 228 -> 868 at 1000-1250 rpm as steps 18-19 added 3-4 deg, 31 deg displayed at WOT.
- MS3 relation (derived, to be confirmed by timing light): real advance = displayed + (true trigger angle - triggerOffset). So the offset must change by 6 in the direction that makes real = displayed.
- Files built from step 27 by `tools/build_offset.py`: `NB2_tune_2026-12-02g_trigger04.msq` (offset 4, if real was LESS advanced than displayed) and `..._trigger16.msq` (offset 16, if MORE advanced). Only triggerOffset differs. Do not run either under load until the timing light confirms.
- All spark steps (18-21, 26) were tuned by feel and rpm/s with the old offset; with the correct offset the real timing at each cell changes by 6 deg, so re-check idle, off-idle and WOT afterwards.

## 12-02 ~14:25-14:35 no-start after the trigger-offset files (`DataLogs/2026-12-02_12.08.12.mlg`, composite `2026-12-02_14.32.29.csv`)
- The log shows burns (marks) at 14:25-14:33. After a burn at ~8516 s the car started (fixed 10 deg for the timing-light check, crank 180 rpm, caught and idled ~1000 rpm, table spark 11.6 afterwards, ran fine to 8668 s).
- After the burn at 8668 s it would not start: 4 attempts at 184-189 rpm, 10.2-10.4 V. Attempts 1 and 3 caught (peak 474 / 369 rpm, table spark 12.0), rpm fell back to 235 within 0.4 s, then lost sync (count 1; reason 31 = "2 cams not seen" on Miata 99-00 per MS3 manual). Attempts 2 and 4 cranked 4.5 s / 6.1 s without catching (possibly flooded after the earlier ones).
- Crank fuel and cranking spark (10 deg) were the same in the good and bad starts; the only change was the burned tune. Composite log shows a steady 187 rpm crank with sync held 1.1 s, so crank/cam signals themselves are fine at cranking.
- The log cannot show which offset (4 or 16) was in which burn. Every earlier tune had offset 10 and started. Safe file: `NB2_tune_2026-12-02f_steps14-27.msq`.
- Lost sync at the crank-to-run moment was already recurring before today (codes 31/32, 11-22 onward), so offset is not the only suspect; it is now the one that made it fail 4 times in a row.

## 12-02 14:39 log (stationary, step-27 file, the owner: "timing is on point")
- The owner confirmed timing on the timing light. Assumed loaded file: `..f_steps14-27` (offset 10); if an offset 4/16 file was loaded instead, say so. The trigger offset stays 10 in the build; the 4/16 files are parked.
- Start: held WOT while cranking (my flood-clear advice) -> flare to 2439 rpm for 1 s, expected. Idle 991 rpm sd 10 (fixed 10 deg) / 972 sd 12; mixture 0.98; 10 rev-and-release events: lowest rpm 915-1029 (one 833 at CLT 116 F, 5 s after the start).
- Post-start sag: warm start (CLT 109 F) rpm 1100 -> 783 at 44 s as ASE ended (42.4 s), mixture 1.00 -> 1.25 (AFR 17.9), MAP 47 -> 66 kPa, back to normal by 45.3 s. Replayed ASE changes at the 100 F bin: lengthening makes 3-7 s richer (0.94 -> 0.86-0.88) and barely helps the tail (1.15 -> 1.14), so the ASE change was dropped. The sag and the lift-off lean spikes come from the idle-region VE falling with load: see step 28 (VE), built after the 16:34 log.
- Still no loaded data on the current build: next is a drive with 3rd-gear pulls, fuel pressure first.

## 12-02 16:44 log (20 s idle, step 28 loaded: logged VE1 matches the h28 table to 0.09, f27 table to 3.1)
- Start at CLT 98 F: fuel factor 0.94-1.03 until ASE ended (9.9 s), then 1.07-1.17 for about 4 s (MAP 46 -> 61 kPa, rpm 1150 -> 974), 1.02-1.05 by 13 s. Same shape as 14:39 (1.25 at 109 F) and 16:34 (1.23 at 95 F): lean for 3-5 s after ASE ends in the 95-110 F bins (100 F ASE bin is the short one: 35 % over 270 cycles vs 500 at 75 F and 330 at 125 F). No stall; lowest rpm 974. Step 28 did not remove it, so it is a post-ASE transient and not the steady VE relation.
- The owner's "still bad" has not said what is bad; the logs are all stationary. The power problem is untested: needs fuel pressure and a drive log.

## 12-03 the owner: "start felt weak, idle weak, rev weak, all bad. The car was running fine before the ECU and O2 sensor change"
- Checks from existing data, none explains the weakness: (1) crank-speed balance from the 66 running idle captures in `composite/2026-12-02_14.32.29.csv`: the four 180 deg segments of each 720 deg cycle differ by 0.0-0.2 % between the two revolutions, so all four cylinders fire evenly at idle (no dead cylinder, coil or plug wire); (2) VVT angle follows its target within 1-3 deg in the 11:25 drive; (3) timing light confirmed 10 deg at fixed 10; (4) VE1 and AFR agree with the table, so fuel follows air.
- Remaining candidates, all of which hit every rpm: base cam/valve timing or belt, compression, exhaust restriction (catalyst), spark energy/dwell, fuel pressure (kit not yet used), drag. Idle MAP 43-57 kPa vs baro 81 means only about 10 in Hg of vacuum at 1000 rpm.
- Decisive test proposed to the owner: plug the stock ECU back in (PNP) and see whether the weakness stays. If it stays, it is mechanical; if it goes, the AMP setup is the cause. Then vacuum gauge at idle, compression test, fuel pressure.

## 12-05 the owner: stock ECU and O2 sensor put back, car ran horribly; so the tune is not the cause
- Diagnosis by the owner: idle air control valve. New one bought and fitted; once at normal idle the revs behave normally. The high-frequency sound from the IACV is there on the stock ECU too and was never heard before the standalone work (see the correction in the 12-02 list above).
- History he gave: the previous owner cleaned the IACV, so it was a known problem before. Crank angle sensor replaced within the last 6 months; cam angle sensor replaced within the last week (12-01, Beck/Arnley 180-0441).
- Ruled out by the owner, do not suggest again: ignition coils, boots and plug wires; vacuum gauge test; stock-ECU swap-back is done. Cat: he put it back on (nut size unknown, 14 mm is not it). Fuel pressure kit adapter and compression test remain optional.
- Tune unchanged; no new steps until a log with the new IACV is taken.

## 12-06 to 12-13 stock-ECU diagnosis: both ignition coils replaced, car "starts like new, runs like new" (The owner, 12-13)
- Symptoms on the stock ECU and stock O2 sensor (OEM IACV fitted): rough and weak for about 2 s at startup, then fine (also present on the MS3, which is why the stock ECU went back in); stumble coming down from a rev; sounds off below about 2k rpm; small pop on lift-off; with A/C on, idle drops from about 1000 to 550-600 rpm and nearly stalls, throttle blip with A/C on makes the stumble worse. CEL is on for the downstream O2 heater (known, not an idle lead).
- Plugs: #1 and #4 (the 1-4 waste-spark pair) black and sooty, #2 and #3 clean; a fresh plug in #1 fouled again within days, so plugs are an indicator, not the cause.
- Fuel: GlowShift GS-FA-EFI-516 adapter and gauge. Running pressure constant with rpm (about 52-62 psi by the angled photos; the 99-05 is non-return with no vacuum-referenced regulator). Key-off hold: about 52 psi at 2 min, 50-52 at 10 min, about 5 psi after about 4 h. Pass. This car does not prime the pump at key-on; it runs only while cranking (The owner).
- Compression (TEC gauge, engine barely warm, injector fuse out, coils unplugged, about 6000 ft): #1 110-115, #2 110, #3 105, #4 115-118 psi. Spread about 13 psi (about 11 %), even. Absolute level low-normal and uncertain (cool engine, altitude); no BP-Z3 spec found. Leak-down test advised before boost.
- Coils: both measured about 9 kOhm secondary (matched). Swapping coils 3 and 4 with their wires made no difference. **Replacing both coils (12-13) fixed the start and the run.** Lesson: a matched resistance reading and a swap do not clear a coil pair when both are weak. This reverses the 12-05 "ruled out: ignition coils" line above; coils were the cause.
- Idle spec found (hedged): factory warm idle about 850 rpm in neutral, about 1000 with A/C on. Car idled about 850 warm before the coils were replaced.
- Vacuum lines: Mazda sticker NC72-69-044 shows the vacuum chamber with check valve, actuator on the chamber, two three-way solenoid valves, purge control valve and canister line, PCV, boost sensor and switch. The vacuum pinch test was not run; it is parked unless the A/C idle drop or the decel stumble returns. miata.net, grassrootsmotorsports.com and workshop-manuals.com are not reachable from the session network.
- Still to check after the coil fix: A/C-on idle, rev-and-release stumble and pop, whether plugs #1 and #4 stay clean over the next week or two. Open items from before still stand: crank and cam connectors, cranking voltage drop, a composite log of a crank once the MS3 is back.
- No tune files changed. 97-octane tune stays parked.

## 12-13 stock-ECU car running right: MS3 back in with the h tune, logs `2026-12-13_15.22.21`, `15.27.18`, `15.52.37` (+ composite `15.22.29.csv`)
- The owner: "ran great! was eager to rev". Start: cranked 0.87 s, fired, flared to 1901 rpm, idle on target (950 warm, +-10 rpm, 1100 cold target). Lost sync 0 in all three logs; the composite capture of the start shows one short sync-flag drop 3.15 s into cranking (recovered within about 9 teeth) and none in the next 18 minutes. Cranking battery sag to 9.9-10.0 V at about 165 rpm, running 14.6 V: the open item 6 (battery or starter cable) is still open. Knock retard 0 and spark 30-31 deg at full throttle with 80 kPa.
- Two speed channels: raw `VSS1` is right (to 58.8); the derived `Vehicle Speed`, `Odometer`, `Power` and `Torque` channels read 0 all the time. I wrongly called the 15:27 drive "stationary" because I read `Vehicle Speed`; use `VSS1`.
- Idle MAP is now 31-34 kPa (before the coils 43-57). Warm idle AFR 13.9-14.0 against 14.5 (EGO already pulling 4-8 %); open-loop idle cells are 8-10 % rich. Full-throttle 80 kPa 17-20 % rich. Cold start (68-85 F) measured/target 0.78-0.84 through ASE and +8 s after it (WUE 126-163 % at that CLT).
- Idle hang the owner reported, "idle stayed high when the clutch is in at idle then normalizes": the end of the 15:27 drive (t 1166-1172 s) shows how the ECU behaves. With `engine_state_flags_use_vss` On (step 13) the idle state only starts below 4.9 mph; above that the valve is held (PWM about 51 %) and rpm hangs at 1700-3200. At 4.0 mph the idle state engages, target 1850 then 950 within 0.6 s, rpm falls 2744 to 1082 in 3.6 s and undershoots to 878 (72 below target) before settling at 948. Clutch input is not logged, so the exact moment he means is not marked. NO idle setting changed: the hang above 4.9 mph is the designed trade-off from 11-29 (idle PID at 17 mph coasting stalled the engine). To check next: log a stop with the clutch in and the clutch-in and release moments called out.
- Steps 29 and 30 built (table above) as `tunes/NB2_tune_2026-12-13a_steps14-30.msq`; test_tune.py gained step 29 and 30 checks and its step 28 check now excludes the later cells. Next log wanted: one full-throttle pull in 3rd gear from 2,500 to 6,000 rpm on 91 octane (nothing above 4,845 rpm under load yet), a steady cruise, A/C on and off at idle, a cold start. The 97-octane tune stays parked.

## 12-13 16:14 drive (`2026-12-13_16.14.07.mlg`, step-30 tune: VE1 86.9 at 3555 rpm / 78 kPa = step 29's 87.1) and two failed hot starts
- Pulls: 10 full-throttle runs, rpm to 6,499 under load, 91 octane, MAT 62-95 F, spark 31-33 deg, knock retard 0, no pinging heard. Still 7-17 % rich after step 29 (step 31 above). Lift-off from 4,400 rpm shows 18 AFR for about 0.3 s (fuel cut on overrun, not lean running).
- **Start problem: two failed hot starts at the beginning of the log (CLT 185 F).** Crank 1 at 40.8 s (wideband heated at 38 s): 169 rpm, 0.67 s, PW 10.1 ms, the ECU went to afterstart at 388 rpm then rpm fell to 263 and the engine died at 42.1 s with lost sync reason 31 (the stall itself). Crank 2 at 48.3 s (V min 10.2): same, died at 49.8 s, reason 31. Crank 3 at about 54.2 s caught (485 rpm, 953 rpm at 54.9 s). The next two hot starts in the log (CLT 175 and 177 F at 67.7 s and 103.2 s) fired at 190-194 rpm cranking and ran at 912-928 rpm within 1.5 s. The 15:52 hot start (CLT 182 F, same tune family) also fired first time. Cranking PW hot is 10.0-10.5 ms in all of them, cranking rpm 169-196 in all, so neither the crank fuel nor the starter speed separates the failures. `crankingRPM` is 300, `floodClear` 60, `primePWTable` 4.0-2.3 ms. The owner: the car does not prime the pump at key-on. NOT diagnosed. The tune is not the cause: ECU commands at the failed start (cranking PW, spark, idle valve, VE1) match the good 15:52 hot start, and steps 29-32 touch no cell or setting a start uses. The owner 12-13: fuel pressure is fine, ruled out, do not suggest it again. Open candidates: crank/cam sensor connectors and wiring (lost sync reason 31 at each stall), battery and starter (cranking 10.0-10.2 V), spark path at hot restart. The pasted tooth log (4 s at 507-511 s, idle, Sync 1 throughout) is the steady idle and shows nothing about starts.
- Idle (step 32): see the table row. Hot idle onsets 1439-1639 rpm, then 2.5-3.5 s to 1000-1050, one undershoot 899 rpm at 15:27.
- Steps 31 and 32 built as `tunes/NB2_tune_2026-12-13b_steps14-32.msq`; the 12-13a file (steps 14-30) is kept because test_tune.py reads it to check the later steps.

## 12-13 16:36 two hot starts (`2026-12-13_16.36.51.mlg`, composite `16.36.45.csv`): The owner "still stumbling start; the stock ECU started great"
- Both starts fired within 0.6 s (cranking 181-189 rpm, V min 10.2) and ran; no stall, no lost sync in the log. The tooth log has one sync-flag drop at 24.45 s (the first crank, then it recovered). The stumble is the mixture after the fire: AFR 9.3-9.9 for 2 s (0.66-0.74 of target), then 16.5 at 4-7 s (1.13), rpm sagging from 1391 to 1009, then 15.5-16 AFR through the rest of the 25 s idle (EGO still 100, normal this early).
- Cause found in the tune: my step 30 cut the idle cells 8 % on EGO-divided numbers; the EGO is not active for the first 30 s, which is when the stumble happens. Step 33 puts those four cells back (file `NB2_tune_2026-12-13c_steps14-33.msq`, 109 checks pass). The warm idle AFR on 12-02h was 14.0 (EGO 93.7 trimming); the step-30 tune read 14.6 (EGO 96) and the 16:36 log 15.7-15.8 with EGO off.
- Hot-start failures of 16:14 (two cranks that did not catch) did NOT repeat here (two good hot starts).

## 12-13 16:44 (`2026-12-13_16.44.44.mlg`, step-33 tune; VE1 51.4 at idle) the owner: "start was still a bit off and idle after stop is still high"
- Step 33 worked on the idle mixture: warm idle AFR 14.5 against 14.5 (EGO 96.7) and no stall. Hot starts (3): AFR/target 0.67-0.78 for 2 s, 1.0-1.08 at 2-4 s, **1.08-1.10 at 4-7 s**, 1.01-1.02 after. The 4-7 s hump is smaller than the 1.13 on step 30, still there; the 12-02h hot start was 0.96 (one sample).
- Start flare: peaks 1423 / 1572 / 1805 rpm, 1420-1528 at 2 s, 1177-1257 at 4 s, 1075-1080 at 8 s, 987-1001 at 12 s. The valve is 49-50 % at the fire and 36-37 % at 8 s; steady idle needs 33-34 %. MAP falls to 25-27 kPa in the flare.
- Idle after a stop: roll-to-stop onsets (v 4.5-4.7 mph, clutch in): valve 40-44 %, rpm 1500-1930 at onset, 1300-1400 at +1 to +2 s, 1048-1165 at +3-4 s, about 1007 at +6 s; stationary releases 2583 -> 1253 at 3 s -> 1009 at 6 s.
- Step 34 (table above) lowers the hot-bin cranking valve about 4 points and the dashpot adder to 7.84 %. `NB2_tune_2026-12-13d_steps14-34.msq`, 112 checks pass. If the next log shows release undershoot below 850 rpm, back the adder up to 10.192 (26 steps).

## Supercharger plan (The owner, 12-05): IACV check -> standalone install and tune -> TDR Rotrex install, bigger injectors first
Source: The owner's Track Dog Racing (TDR) Rotrex 99-05 instruction set (intro, pump, fuel/timing install, injector install, fuel/timing programming, component checklist, 12-05 uploads).
- Kit: Rotrex C30-84 (street: 10-13 psi on stock internals) and C30-94 (14-16 psi, forged internals recommended); intercooler, oil cooler, catch can, NGK BKR6E plugs, 255 LPH pump (track setup; 190 LPH is the street pump, needed from about 8 psi), TDR header heat shield, hood struts (fit first: the prop rod will not fold).
- Fuel management package R10 lists: F/T cards (the TDR "fuel card" and timing card, for the stock ECU: NOT needed with the MS3), vacuum/boost sensor, **INJ-335 (99-00), INJ-350 (01-05), INJ-1000 ("90-05 model 1000 cc, Mega Squirt setup")**. Which injector the owner has: not yet known (needs the box label: flow rate, test pressure, dead-time table, impedance).
- TDR fuel facts: 99-05 is non-return, about 56 psi (52 on a stock pump, 56 on 190 LPH). Stock 01-05 injectors are 260 cc at 43 psi = about 290 cc at 56 psi. TDR 335 cc = about 375 cc at 56 psi. The regulator is NOT changed by TDR: they cover boost with injector size, so rail pressure does not rise with boost (differential pressure falls by the boost psi; the VE table absorbs it when tuned on the wideband).
- TDR timing guidance (stock ECU): 10 deg base, Rotrex 10-12 psi default retard 5 deg, progressive with boost (TC2), up to 8 deg; knock sounds like marbles in a can from about 4000 rpm; 91-93 octane only. Use as the starting point for the MS3 boost spark map, with 91 octane at 6000 ft (boost gauge psi at altitude is a lower pressure ratio than at sea level).
- Install order from TDR: hood struts, fuel pump, fuel/timing install, injectors (45 min), header heat shield, supercharger (12-14 h), programming. With the MS3 skip the F/T wiring and the TDR programming; use the MS3 for fuel and spark. Injector install (99-05) means taking off the top half of the intake manifold, the throttle cable, the ground strap, the L-mount and the lower M8 bolts (01-05: throttle body off for the inside bolt), the harness bracket, then the rail (12 mm); glue the plastic standoffs with silicone; new head-side O-rings; grease the rail O-rings; loosen the fuel cap first.
- Before boost: confirm the MS3 MAP sensor range, injector dead-time and req_fuel for the new injectors, base pressure setting, and a boost spark retard table; keep the 97-octane tune parked.



## 12-14 start confidence (The owner: "cranking from started is still not as confident as the stock ecu"; "base of the tune, we do not go further until the start is confident")
- Facts from the 12-13 logs (16 cranks): fire at 0.53-0.73 s, cranking 165-196 rpm at about 10 V, lost sync 0. At the fire the ECU leaves cranking: dwell 9.3 -> 4.6 ms, base spark 10 -> 12, PW 10.3 -> 9 -> 8. rpm then sits at 480-560 for about 0.3 s (0.6-0.95 s into the start) before building to the 1400-1800 flare. Identical on 15:52 (step 28 tune) and on the step 33 and 34 tunes, so not caused by the recent steps.
- Base spark is held at 12 deg from the fire until MAP falls below about 35 kPa (1.5-1.7 s), because idle advance is On and `idleadvance_curve` (30/20/14/12 deg at 20/25/30/35 load) clamps at 12 above 35 kPa; the spark table asks 11.5-21 deg in that window. Same in the AMP base. Not changed (curve has no point above 35 kPa; moving it moves steady idle advance).
- AFR in the first 2 s is 0.66-0.79 of target in every hot start; the wideband reads 18 (invalid) until about 0.9 s.
- Open: the 0.3 s plateau is unexplained. Candidate not tested: sequential-injection handover after batch-fire cranking (`feature7_batchcrank` On, AMP default), and `crankingRPM` 300 (AMP base 400). No stock-ECU log exists to compare. Needed: a composite/tooth log captured from the first crank through 2 s of a start.
- **12-14 root-cause lead (step 36):** `crankingRPM` 300 (AMP 400; the owner's 11-28 source had 300, `backUp.msq` 250) switches the ECU to run mode on the first fire. Failed hot starts (16:14) switched at 388 and 376 rpm, then the rpm fell to 257-263 and the engine died. Check the next logs: first-run rpm, any DIED start, and the time from the first fire to 1000 rpm. If a start still stalls, look at rpm in the 0.5 s after the switch.

## Bug flow (The owner 12-14)
Bugs are tracked in `claude-tuning/BUGS.md` and worked strictly by priority (P0 stalls/no-start/damage, P1, P2, P3). No P2/P3 tuning step while a P0/P1 is open. Every new tune must pass `python3 tools/startcheck.py LOGS...` (3 hot starts + 1 cold) before the car is driven; update BUGS.md every turn a symptom is reported or a log is analysed.

- 12-14 the owner: TDC checked, timing is good, ignore the 6 deg pulley-mark report. `triggerOffset` 10 stays; the 4/16 offset files are obsolete.

- **12-14 11:02 log (tune 14b, step 37):** CLT 157 F hot start, fire 0.80 s, start gate PASS. The rpm plateau after the fire is still there (454 -> 518 -> 663 rpm over 0.8-1.33 s) and AFR is still 9.6-9.8 at 1.3-1.9 s, so step 37's cells did not move that window. Steady warm idle valve duty is 22-30 %, not 33-36 %. Valve above 40 % for 6.7 s after the fire (the IACV sound). Step 38 lowers the hot cranking valve 5 points.
- **12-14 11:11 composite capture + 11:12 datalog (tune 14c, step 38):** two hot starts at CLT 144 and 165 F: fire 0.60 s, first-run rpm 446/448, flares 1490/1521 (under 1600), no stall, start gate PASS. A small rpm plateau remains at 0.65-0.95 s (550-578 and 470-494 rpm) and AFR is still 9.2-9.5 at 1.2-1.5 s. The csv (start at 11:11:52) is a different start from the mlg (opens 11:12:08). The csv shows the Sync flag dropping once per ~1 s for 30-50 ms (36 in 37 s) while Lost sync count stays 0 and idle rpm sd is 12; the 12-13 captures had 2 in 18 min and 2 in 47 s. Logged as B14.

### 12-14 14:54.05 drive log (tune 14d, 2325 s)
Start at CLT 85 F passes the start gate (fire 0.80 s, first 479). Lost sync 0 all log, rpm max 7035 (rev limit hit once, spark 22 at 549 s). WOT (TPS>90, 80 kPa): steady AFR 12.5-12.9 across 2500-6000 rpm, 12.3 at 6500; pullcheck factors 0.97-1.00 for the 80 kPa row (so the unchanged 80 kPa row, incl. the 76.3 dip at 3100, is right). Spark 30-33 deg at WOT. Knock still unmonitored (B4). The owner's WOT pulls ran on 91 octane with no knock monitoring.

### 12-14 later autotune export (CurrentTune.msq, 121 VE cells differ from 14d): REJECTED
Only veTable1 differs. 35-80 kPa x 2000-3700 rpm are 15-31 % lower, 80 kPa row -22.7 % at 2000 and -14.5 % at 2600 (would run WOT about 15 % lean), 25 kPa x 4900 -27.9 %. The 14:54 log replayed against 14d gives steady-state factors 0.95-1.035 (35x2000 0.990, 80x2600 1.000, 80x3100 1.001), so 14d is already right there. Likely cause: VE Analyze reading tip-in/pull-start transients (wideband 9-11 AFR for ~1 s) as rich. Do not build a step from it; tell the owner to reload 14d and tighten or stop the live autotune.

### 12-14 21:00.46 log (tune 15a, step 44 confirmed: cranking PW 12.15 ms at 106 F, 8.67 at 174 F = 0.80 of the old pulse) + composite 20:57:09
- Two starts, MAT 37 F, stationary: both fire 0.60 s, lost sync 0. Start gate: 106 F PASS; 174 F FAIL S5 only (flare 1696, earlier hot flares 1490-1774).
- vs the nine 12-14 hot starts on 14a-14d (CLT 144-186): time from the switch to 700 rpm 0.40 s (was 0.46-0.73, median 0.53); rpm fall after the first climb 15 (was 14-123, median 57); rpm at +0.5 s 999 (was 533-872). Warm 106 F: 700 rpm at 0.20 s, 1451 at +0.5 s (85 F start on 14d: 0.40 s, 1054). Best of every logged start, one sample each.
- AFR 0.4-0.9 s after the fire still 10.2 hot / 11.0 warm (was 9.4-10.1): leaner but still rich; rpm climbs through it, so not the felt stumble.
- The composite capture has no start: it opens with the engine running at 1713 rpm (armed just after the crank), so the per-event misfire count could not be checked. Next: 2 more hot starts, tooth logger armed after key-on, before cranking.

### 12-14 20:57.06 log (from Drive 12-15; tune not identified: crank fuel at 55-68 F is the same in 14d and 15a)
- Two starts, stationary: CLT 55 F fired at 1.13 s (start gate FAIL S1; crank 169 rpm, 10.5 V min, crank PW 20.2 ms), rpm 2071 at +1 s; CLT 68 F fired at 0.73 s, PASS. First start below 60 F logged since 11-29 (B1). Two other Drive logs that evening (21.13.42, 21.24.12) are header-only.

### 12-15 15e review: tuner and mechanic skills agree
- 15e = 15d + step 49 only (4 cold cranking values). File, INI limits and 157 tests pass; the cranking model holds on 25 cold cranks (median 1.014). No mechanical risk: cranking spark is fixed 10 deg with no load, so less fuel can only lengthen the crank; it also washes less oil off the bores.
- Agreed test: cold start on 15e with the usual 30 s wait (same as the 37/55 F baselines, so the AFR comparison is fair); report fire in seconds and crank events; the owner notes whether the stumble is at the catch (fuel, step 49) or 2-3 s later (cam, B15).
- Not changed in 15e and agreed to wait for that start: the VVT start delay/cam ramp at cold fast idle (B15), the battery state (B6), the steeper 100 -> 125 F cranking slope from step 48.

- 12-15 `startreview.py` on all 12-14 composite files: 20:57:09 does contain two starts (earlier note said none; not matched to a datalog start, cranking 172-185 rpm, 1 miss each, event 1 lost rpm: before step 46). 21:24:58 has a third start (3 misses) and 21:43:21 a third (2 misses), so 15c tooth-logged starts were 0 / 2 / 2 misses.

### 12-14 21:14.36 log + composite 21:14:40 (tune 15a, "two starts"; crank PW 9.36 ms at 161 F, 9.08 at 165 F)
- startcheck: both FAIL S5 only (flares 1656, 1683); fire 0.60 / 0.73 s; lost sync 0.
- Start A: 700 rpm 0.27 s after the switch, 1100 rpm at +0.5 s, dip 20, AFR 9.7. Start B: 0.47 s, 915, dip 36, AFR 9.9.
- Tooth log, rpm change per 180 deg event after the first fire: A +195, -22, +119, +71, +17, +98, +6, +87, +20, +61, +39, +63 (1 miss, 3 weak); B +212, -4, +107, -18, -33, +29, +75, +82, +13, +84, +69, +64 (3 misses, 2 weak). Was 4-6 misses before step 44.
- Event 1 after the fire misses on every logged start, before and after step 44. Spark at that moment is not in the composite log, so the cause is unproven; parked.
- Mixture is still rich there, and the same cells measure 12-23 % rich in steady warm running: step 45 (tune 15b). Next: 3 hot starts on 15b, tooth logger armed after key-on, before cranking.

### 12-14 21:24.53 log + composite 21:24:58 (tune 15b loaded: VE1 matches 15b to 0.05; the owner: still a stumble, AFR a bit lean at idle)
- 4 hot starts (CLT 150-178 F), fire 0.47-0.67 s, lost sync 0; startcheck: 3 FAIL S5 only (flares 1636/1696/1672), 1 PASS.
- Tooth log (starts 1 and 2): event deltas +208, -16, +111, +62, +47, +37, +3, +87, +23 ... and +215, -4, +108, -11, -27, +53, +31 (then a logger glitch): misses 2 and 3, same as 15a. AFR 0.1-0.5 s 9.4-10.5, same as 15a: step 45 did not reach the first second (rpm < 900 there, the 700 column).
- 'Timing err' found: large at every fast fire (see step 46). Idle 10-30 s 4.8-7.6 % lean before EGO (step 47).
- Correction: step 45's needed-VE numbers were 3-5 % low (Total cor includes always-on corrections). Use VE1 x AFR/target x Warmup cor x EGO for needed VE.

### 12-14 21:43.17 log + composite 21:43:21 (tune 15c loaded: idle VE1 46.2; Timing err now 17-25 % cranking, -42 to -91 at the fire, 2-8 next, 0 idle)
- 4 hot starts (CLT 146-178 F): fire 0.53-0.73 s, lost sync 0, startcheck 2 PASS, 2 FAIL S5 only (flares 1693/1678). t700 0.27-0.47 s, rpm at +0.5 s 919-1182, at +1 s 1466-1675.
- Tooth log: start 1 +202, +10, +136, +24, +52, +41, +15, +90, +33, +68, +54, +64 (no misses); start 2 +211, +15, +130, -32, -31, +35, +48, +55, +18, +76, +60, +58 (2 misses). Event 1 positive on both: the first time on any tooth-logged start.
- AFR 0.3-1.0 s 10.1/10.8/11.3 (15b 10.6-11.3): still rich. Idle 10-30 s 14.7-15.0 before EGO, EGO +1.6-2.8 % after (15b: 15.2-15.6, +3.6-4.2 %). 4-7 s after hot starts 1.055-1.089 lean (ASE fading), rpm above target, no sag.

### 12-15 12:13:47 cold start on 15g (= 15e: step 49 cold cranking x 0.80; launch off) + composite 12:13:51
- CLT 42 F, MAT 50 F, 32 s after key-on, crank 140-142 rpm, 9.8-10.0 V. startcheck: FAIL S1 only (2.00 s); flare 1979, lost sync 0, no stall.
- The 2.00 s is the sync: no injection until 0.94 s into cranking (every earlier cold start 0.40 s). From the first injection: first rpm rise 0.40 s later (37 F on 12-14: 0.47 s), run mode (~440 rpm) at 1.07 s (12-14: 1.06 s). So step 49 did not slow the cold fire. startreview's "catch 1.00 vs 0.67 s" is its 300 rpm threshold: the 12-14 start touched 319 before its miss, this one peaked at 271.
- Catch: one miss on the 2nd event after the fire (271 -> 220 rpm; 12-14: 319 -> 244), then every event fires with no plateau (12-14 had 342/336 and 599/632). Composite: no sync drops in 22 s. startreview did not find the start in the csv (no +120 rpm jump in one event); read by hand.
- AFR/target 0.3-1 s 0.90, 1-2 s 0.82, 2-5 s 0.97, 5-10 s 0.91 (12-14 37 F: 0.83/0.77/0.86/0.85). Still rich, on the safe side.
- Cam: +16 deg over target at +1.5 s (12-14: +32 at +2.5 s); rpm 1966 at +1 s sags to 1634 at +2.5 s while the cam is over target, then holds ~1690 (B15).
- Why the sync took 0.94 s is not known (one sample; engine stop position relative to the cam teeth is the likely reason, unproven). Watch it on the next starts.


### 12-15 12:27:53 log on 15h (4 warm starts, idle)
- The car's CurrentTune.msq = 15h (cdiff empty, written 12:37). No tooth log this time.
- Sync 0.33-0.40 s on all 4 (the 0.94 s on the 12:13 cold start did not repeat).
- 4 starts at CLT 70/86/100/110 F: all pass the gate. Fire 0.53-0.80 s, flare 1770-1910, rpm +1 s 1724-1910, no dip after the flare (15g at 42 F dipped 1977 -> 1634 at +2.5 s). The owner: "Start was much better almost there. Very little to get it perfect."
- Cam target 0 for the first 2.5 s on all 4 (step 51 works), but the cam still kicks 34-42 deg at +0.5-1.1 s: the controller drives 50-94 % duty while the cam reading settles from its pre-sync value (131 -> 64 -> 31). Starts with the controller off (start delay, duty 0) never kicked. Open in B15; not changed.
- After-start mixture rich at +0.3-1 s: 0.75-0.82 of target (AFR 11.1-12.1).
- Accel enrichment fired 21 times with the throttle shut (B16), fixed by step 52 (tune 15i).

### 12-15 12:53:07 log on 15i (4 starts, 99-172 F, idle)
- The car's CurrentTune.msq = 15i (cdiff empty, written 13:00). No tooth log.
- Accel enrichment: 0 blips in 368 s of closed throttle (B16 closed). Idle AFR/target median 1.000 (10-90 % 0.972-1.007). The owner: "afr looked great the entire idle".
- Starts: 99/115/141 F pass the gate; 172 F fails S5 only (flare 1667 > 1600). Fire 0.67-0.80 s, sync 0.26-0.40 s. 115 F and up: first injection -> fire 0.40-0.51 s (2.4-3.1 events) vs 0.20 s at 70-100 F, one rpm stall/dip at 500-650 rpm, richest AFR 9.4-9.7. 2-7 s after a 172 F start AFR 15.0-15.8 (1.02-1.08 lean) while ASE decays.
- Cam kick 42 deg at +0.9-1.1 s on all; not the cause of the hot-start stall (12-14 hot starts with duty 0 caught no better). Step 53 (tune 15j) cuts hot cranking fuel 10 %.

### 12-15 13:11:07 log on 15j (2 hot starts, 150/172 F)
- The car's CurrentTune.msq = 15j (cdiff empty, written 13:14). No tooth log.
- Step 53 worked: no stall at 500-650 rpm on either start. First injection -> catch 0.20 s (1.1-1.3 events; was 0.40-0.51 s, 2.4-3.1 events on 15i). Fire 0.60/0.47 s, AFR 0.3-1 s 11.1-11.2 (was 9.4-9.7), rpm at +1 s 1592/1661.
- Gate: 150 F PASS; 172 F fails S5 only (flare 1669). The flare equals the ECU's own after-start closed-loop idle target (~1636), so it is left alone.
- Left: 3-7 s lean hump while ASE fades (lambda up to 1.04-1.13). Step 54 (tune 15k) lengthens hot ASE x 1.25. Cam kick 34-42 deg still present (B15), not the cause.

### 12-15 16:34:47 log on 15k (3 warm starts 71-87 F, 3 hot restarts 171-175 F)
- The car's CurrentTune.msq = 15k (cdiff empty, written 16:44). Tooth log 16:34:51 covers the 71 F start only.
- Hot restarts (46-48 s apart): fire 0.53-0.73 s, catch 0.13-0.33 s after the first injection (0.9-2.1 events), no stall, rpm rises without a dip, AFR 0.3-1 s 11.0-11.1. Gate: S5 fails on all 3 (flare 1684-1752 > 1600), everything else passes.
- Step 54 worked: worst lambda 2-8 s 1.055-1.062 (AFR 15.3-15.5), was 1.116-1.137 (AFR 16.3-16.6) on 15j. Per second 2-5 s 0.99-1.02. ASE now ends at 8.9-9.3 s.
- Left: 1.03-1.06 at 5.5-7.5 s while ASE is still on (WU 105-110) and rpm falls 1300 -> 1100 at MAP 32-36 kPa; 0.97-0.99 at 8-8.5 s. Not the ASE end, so no further ASE step. Within 6 % of target.
- Warm starts 71/79/87 F all pass: fire 0.45-0.71 s, flare 1855-2005, AFR 0.3-1 s 10.7-12.0 (0.72-0.82 of target). 79 F was cranked 2 s after key-on (VVT held, no cam kick, catch 3.0 events). Tooth log 71 F: event deltas +195, -11, +131, +78, +117, +90, +67, +91, +82, +69, +59, +69: 1 miss (event 1), 0 weak.
- Cam kick 35-43 deg at +0.8-1.7 s still on every start where the delay had expired (B15), not tied to a stumble.
- The owner on 15k: "start was almost perfect, very slight hickup". After the flare, rpm now falls smoothly: 15j had 2 rpm wobbles (30-36 rpm) per hot start at 5-7 s, 15k has none on 2 starts and one at 7.6 s on the third. The only irregularity left is right after the catch: rpm stops climbing for 1-3 samples (0.07-0.27 s, at 400-650 rpm) on all 6 starts, worst on the 174 F restart (575 -> 621 rpm over 0.2 s). On the tooth-logged 71 F start that is event 1 after the fire (-11 rpm). Hot AFR reads 9.4-9.9 just after it (0.4-0.55 s), but the 71 F start had the same event-1 loss at AFR 11.4, and step 53 fixed the catch without moving that minimum (9.4-9.7 before), so the cause is not shown. No step. Needed: hot restarts with the tooth logger re-armed before each crank.
- The owner: the hiccup is "right at the catch". Every tooth log in DataLogs/composite (12-01 to 12-15, every tune, 30+ starts): event 1 after the fire gains -27 to +15 rpm, event 0 +129 to +241, event 2 +88 to +136. It does not follow fuel: crank fuel -20 % (step 44) and -10 % (step 53), AFR 9.3-12 at the time, 71 F and 175 F all show it. Step 46 (no prediction) moved it from about -14 to about +7 on average (15c: +10, +15, +15; 15k 71 F: -11). At that event the ECU leaves cranking (spark 10 -> 12 deg from the idle-advance clamp, dwell 9.1-9.6 -> 4.5-4.8 ms) and logs Timing err -19 to -25 % on 5 of 6 starts on 15k (2-7 % one sample earlier, 11 % or less after). Likely spark placement on the 4-tooth wheel during the fastest acceleration; not proven. MS3 1.6.1 has no on-tooth cranking-spark option for "Miata 99-05" in the INI (the kick-start delay is only for Basic trigger/Trigger return). AMP base: crank_timing 0, idle-advance curve 30/20/14/12 (same as now). No step.

### 12-15 17:01:14 log on 15l (5 hot starts 146-178 F; step 55 experiment)
- The car's CurrentTune.msq = 15l (cdiff empty, written 17:06). No tooth log came through.
- Step 55 did what it set out to do: on 4 of 5 starts the catch and the next sample stayed in cranking (spark 10, dwell 9.1-9.2 ms) and the ECU left cranking at 585-778 rpm with Timing err 2 % or less.
- Worse start: rpm 0.5 s after the fire 748-999 (15k 1116-1160, 15j 974-1163); rpm dips of 50-69 rpm at 0.15-0.5 s on 3 of 5 (none on 15k/15j); richest AFR 9.2-9.8 (15k 9.4-9.9). The extra cranking fuel event, the old rich-misfire pattern.
- The sample after the catch, still on cranking spark and dwell, gained only +7..+16 rpm (15k 0..+13). So leaving cranking (spark 10 -> 12, dwell 9 -> 4.5 ms) is not why the first firing after the catch is flat. Not shown: whether cranking spark is also timed from an earlier tooth (then the 4-tooth wheel would still misplace it); MS3 1.6.1 offers no setting that changes this for "Miata 99-05".
- Step 55 reverted: build = 15k again (byte-identical). Gate on 15l: S5 fails on 4 (flare 1645-1704), S1 0.67-0.87 s.

### 12-16 redline-pull readiness on 16a (= 15k + step 56)
- Fuel at full throttle: 15k replays the 12-14 14:54 pulls at fuel factor 0.968-1.002 on the 80 kPa row from 2000 to 7000 rpm (few samples above 6500: weight 22.7 at 6500, 7.4 at 7000). Injector duty about 49 % at 7000.
- Spark at full throttle: AMP base (step 40 only lowered it), 30-33 deg; MAT retard from 110 F. Knock not monitored (B4): listen, abort a pull on any ping.
- Rev limit: fuel cut, 7000 rpm only at CLT 180 F and up (6500 at 160 F, 6000 at 140 F). The 14:54 drive ran CLT median 189 F (pulls at 185-193 F).
- Gear ratios from the 14:54 log (rpm per mph 211/124/85/64/52): 7000 rpm is about 56 mph in 2nd and 82 mph in 3rd.

### 12-16 15:26:32 drive on 16b (44 min, tooth logger on throughout; zip from Drive because the files are over the connector's 10 MB limit)
- The car's CurrentTune.msq = 16b (cdiff: only `maxafr_spkcut_time` written 0.00 vs 0.0). Log gaps: 150 s at 2095 s, 11 s at 2578 s.
- Starts: cold 47 F, fire 0.93 s, flare 2031, 1 miss (event 1); hot restarts at 199 and 190 F (25-42 s soak) fire 0.97/0.53 s. startcheck: all 3 PASS. Hot restarts: rich 0.69 at 0.3-1 s, lean 1.06-1.10 at 3.5-8 s; tooth log 1-2 misses and 4 weak in events 1-12 with rpm flat at 565-634. Cold start: cam +34 deg at +2.5 s, rpm 2021 -> 1760 (B15).
- Pulls: 10 runs (1st/2nd/3rd), rpm to 6631 (shifted before the 7000 limiter). AFR/target 0.99-1.01, pullcheck 80 kPa row 0.978-1.014 at 3700-6500 rpm, spark 29-33 deg, MAT 40-51 F (no MAT retard), injector duty max 47 %, cam within -1.6/+3.6 deg, no fuel cut. AFR safety replay: longest past target + 1.0 was 0.14 s (no trip). Lost sync 0, Timing err under 5 % running.
- Knock (step 57 listen-only): sensor live; floor rises with rpm and full throttle matches fuel-cut coasting at the same rpm, so no knock seen. Per-cylinder: cyl 2/3 louder than 1/4 in every condition. The only readings above a curve set just over this drive's noise are the first 0.6 s after the two hot restarts (700-1480 rpm, 26-51).
- Cruise: AFR 13.4 vs 14.6 target, EGO median 93.9 and at its 92.5 limit for 334 s; veweighted 0.84-0.88 at 40-70 kPa x 2000-3700 rpm (B11). Idle cells 30/35 kPa x 1200 1.027 lean. Roll-ons 1200-2600 rpm median 0.92 (rich, same cells); re-entry from fuel cut at about 2400 rpm reads 1.16-1.24 lean for about 1 s (AE fired).
- Idle warm: 950-990 rpm, sd 15-19, AFR/target 1.000. Roll to stop: valve 32.1 %, about 1000 rpm by +4 s, minimum 955-982 (B5 improved). No A/C test seen (B7).

### 12-16 full-throttle cam (VVT) evaluation (the owner: "evaluate vvt settings, ensure all power is extracted as possible")
- Cam control is right: in the 12-16 pulls the cam follows its target within -0.5/+0.9 deg at 3000-5000 rpm (+0.7 at 5500, -1.1 at 6000 where the target is 0 and the cam sits on its stop), duty 34-40 %. PID 50/10/25, slew 1.0, 383 Hz are AMP's. Injector timing no longer follows the cam (step 17).
- The target curve was never tuned on this car: the WOT row is AMP's sea-level 100 kPa row (step 3 put full throttle on it), 0/24.6/26.6/25.3/22.8/17.6/11.0/0 deg at 1600/2000/2500/3000/4000/4750/5500/6000 rpm, 0 above 6000. The cam travels about 43 deg (start kicks to 42.6), FOME's NB2 guide sweeps to 44. rusEFI's default NB2 table (2017, source not stated) holds 28-30 deg to 4500 and 11 at 5500; AMP drops to 19 at 4500. Neither is proven for this engine.
- The 1600 rpm WOT column is 0 since step 51 (AMP 16.4) for the start cam kick (B15); WOT below 2000 rpm gives up some cam there. Left alone while B15 is open.
- Fuel at WOT is right (airflow factor 0.99-1.01 at 2000-5500 rpm on 12-14 and 12-16), AFR targets 12.6-13.0 (wot-power: no leaner). 6000-6500 rpm reads 0.96-0.985 (VE 2-4 % high there, a little rich): a small VE trim for later.
- Method: sweep files at +3 / -3 deg (wot-power: 2-3 deg steps). With the VE table unchanged, more air reads leaner on the wideband, so the per-band airflow factor compares cam settings within about 1 % (12-16 pull-to-pull sd 0.4-1.7 % per band). rpm/s by gear is the check. `camsweep.py` labels each pull's offset from the logged target, so all files can be in one log. Feature F2 in BUGS.md.
- Order: 16c drive first (knock retard must stay 0 in normal driving), then the sweep session; spark (`knock-timing`) comes after the cam.

### 12-17 15:14:13 cam-sweep session (19.5 min, one log; uploaded by the owner and on Drive)
- Tunes in order (log marks and TunerStudio restore points 15:26:12 / 15:29:11): 16c for the cold start and warm-up, then camsweep_minus3, camsweep_plus3, and 16c again. The car's CurrentTune.msq = 16c (written 15:29:26; cdiff: only `maxafr_spkcut_time` 0.00 vs 0.0).
- Starts: cold 47 F at 27.8 s (fire 1.00 s, PASS); the ECU went offline about 10 s later (key cycle, inferred), restart at 59.8 s PASS. Hot restarts after each tune load (184-192 F, about 24 s after key-on): 538 s flare 1716 with no throttle (S5, the known after-start target), 726 s fire 1.01 s (S1, marginal) and 905 s flare 2450 from throttle (TPS 9-10 at +2.3 s). The cam swings 30-38 deg on every start with the target held at 0 (B15).
- Pulls: 16 (-3: 5, +3: 7, 16c: 4) as 1st -> 2nd -> 3rd sequences, rpm to 6467, CLT 182-192 F, MAT 50-62 F (no MAT retard), spark 29-33 deg, knock retard 0. Knock in / threshold peaked at 0.90 near 5700 rpm (on fuel-cut coasting too, so noise). B4 closed.
- `camsweep.py`: +3 read the most air in every band from 3500 to 5500 rpm (about +1 % at 4500-5500, +2-5 % at 3500-4000 on 1-3 pulls each); at 4500 (the only band with 2+ pulls on all three) -3 1.014, 16c 1.018, +3 1.028. The tool's verdict at 4500: keep (gain 0.6 %, under 1 %). The order was -3, +3, 16c with MAT rising, and 16c read lowest, so time or MAT drift does not explain +3 being ahead.
- rpm/s cannot decide here: 2nd gear 4500-6000 rpm +3 626/584, -3 600/578, 16c 508/505 rpm/s. 16c being 15 % slower than both sweep files is more than 3 deg of cam can do, so its pulls were probably on a different grade or road. 1st-gear pulls of the same file differ by up to 30 %.
- No step built. Next: 16c and +3 alternated (A-B-A-B-A-B) on one road in one direction, 2nd gear from 2500 to 6500 rpm, to give each band 3 pulls per file; then +6 only if +3 gains over 1 %.
- The owner 12-17 after this session: "Stop sending me on runs". The repeat 16c vs +3 session is dropped: F2 stops here and the full-throttle cam curve stays as in 16c (+3 may be about 1 % better at 3500-5500 rpm; not proven, not built).
- Step 60 (tune 17a): `vvt_startdelay` 10 -> 25.5 s for the B15 start-up cam swing, from the logs already taken (table row above).
- Launch control back on (step 50, tune 17d = 17c + launch, the owner 12-17: "Also. Set launch control."). Clutch polarity (low = pressed) is still inferred from the logs, not read from the "Launch in" bit, which stays 0 while launch is Off.
- Step 63 (tune 18a, opt-in `NB2_WHEEL36=1`): Flyin' Miata 36-2 crank wheel, commissioning file (decoder "Miata 36-2", fixed timing 10 deg; offset and capture edge are placeholders until the timing light). The owner 12-18. After the install the owner reports the measured offset and I build 18b ("Use Table", measured offset, cam rest angle checked). No log exists for the new wheel yet.
- Step 64 (tune 18b, default build; the owner 12-18: "Build cruise trim"): B11 second pass, 8 cruise VE cells, evidence in the table row. **The car does not run 17d**: its CurrentTune.msq (12-18 16:05, saved as `tunes/car_CurrentTune_2026-12-18_1605_best-attempt.msq`) is 17d plus a 6500 rpm limit and 1-2 deg less spark at 65 kPa and up from 2000 rpm, made outside this repo (its comment says launch off, but launch is on). The file for the car is `NB2_tune_2026-12-18b_car+cruise64.msq`, the car's tune with only the 8 cells changed. The chain build `18b_steps14-41+44-62+64` stays for reference. **12-18, the owner: "prevent ping, keep limit and launch control. Adjust what needs to be adjusted otherwise"** -> steps 65-68, tune **18c** (`NB2_tune_2026-12-18c_steps14-41+44-62+64-68.msq`, the file to load): the 6500 rpm limit and the car's lower spark are folded into the chain (steps 65-66), plus a 2 deg cut in the 1500-2000 rpm, 75-95 kPa cells where the 12-18 knock event happened (step 67); launch control and knock retard stay on unchanged. 18c differs from the tune in the car in settings only by the 8 cruise VE cells and 9 spark cells, and by step 61's 30-field SD log list, which the car's file does not have (loading 18c changes the SD card log format: import the old card files first). The wheel's final tune ("Use Table", measured offset) is now the next letter, 18d. **12-19, the owner: "Build trim"** (after the 12-19 09:01 warm-up idle log; the car runs 18c) -> steps 69-70, tune **19a** (`NB2_tune_2026-12-19a_steps14-41+44-62+64-70.msq`, the file to load): `wueBins` 130/109/105 -> 118/105/104 % at 60/100.5/136 F (the warm-up mixture ran 10-20 % rich on every cold start); against 18c only those three values differ. Everything in 18c stays (6500 rpm limit, launch ON, knock retard ON, cruise VE, spark). The wheel's final tune is still the owner's 18d (naming kept; build it on the 19a chain).
- Step 62 (tune 17c): idle initial-value table lowered in the warm-up rows (B5: revs high while rolling to a stop during warm-up), from the 12-16/12-17 logs; includes step 61.
- Step 61 (tune 17b): 9 more channels in the ECU's SD card log so every drive is logged with what the tools need (the owner wants every drive logged; the card already records every key-on).
