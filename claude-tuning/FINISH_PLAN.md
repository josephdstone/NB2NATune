# What is left to finish the tune (review of 12-14 data: 14:54 drive log, autotune exports and screenshots, CurrentTune)

Current best tune: `NB2_tune_2026-12-14d_steps14-39.msq`. Candidates built from it today: **14e** (step 40, timing for 91 octane) and **14f** (14e plus step 41, an idle-hang experiment). Never load an autotune export as is.

## Where the tune stands (evidence)
| Area | Result | Source |
|---|---|---|
| Starts | 4 of 4 pass the start gate on 14c/14d (CLT 85-186 F, fire 0.60-0.80 s, first-run rpm 443-479, lost sync 0); restarts 3 s and 20 s after shutdown pass | 11:25.13, 14:54.05 logs |
| Idle and cruise fuel | closed-throttle running AFR 14.70, EGO 100.1 % (97-100 across the 11:25 log): table is on target | 14:54 log |
| Full-throttle fuel | steady AFR 12.5-12.9 from 2,500 to 6,000 rpm, 12.3 at 6,500; pullcheck factors 0.97-1.00 on the 80 kPa row; rev limit 7,000 fuel cut works | 14:54 log |
| Autotune | later export (121 VE cells) cuts 15-31 % at 35-80 kPa x 2000-3700 rpm and 80 kPa -14.5 to -22.7 %: unsupported (log factors 0.95-1.035), would run full throttle about 15 % lean. Active Filter blank. Rejected | cur.msq vs 14:54 replay |
| Spark at full throttle | 80 kPa row was 0.2-2.0 deg above the AMP base (steps 21/26, ear only), no knock monitoring: step 40 returns it to the AMP base | `advanceTable1` |
| Idle hang | valve about 46 % while coasting above 6 mph vs 24 % at a stop; follows intake air temperature (47.4 % at MAT 40-45 F to 43.1 % at 60-65 F) because the idle initial-value table uses MAT: step 41 uses CLT | 14:54 log, INI |
| Cranking | 169-205 rpm at 10.0-10.6 V (needs >= 200 rpm and >= 10.5 V): B3 open | startcheck |

## To do, in order
1. **Load 14e** (timing for 91). Untick Update Controller in VE Analyze and Warmup Analyze, or set filters (min CLT 160 F, skip first 60 s, reject transients, 3-5 % max change) and review with `autotune_diff.py` before accepting anything.
2. **Idle hang test (14f).** Do 3 roll-to-stops with the clutch in, and 2 hot starts. Pass: idle within 100 rpm of target within 3 s of stopping, never under 850; start gate still passes (watch S2/S3). Fail or worse: revert the option to "Use MAT".
3. **Cold start** below 60 F with the logger armed after key-on, before cranking (datalog plus tooth log): closes B1, shows B3 and the real cold ASE.
4. **B3 cranking:** voltage-drop test on battery positive and ground cranking paths with a meter, then re-log a crank. Exit >= 200 rpm and >= 10.5 V.
5. **B4 knock monitoring:** find out if the AMP MM0105 wires the stock knock sensor, else det cans. Until live: timing stays at the AMP base at full throttle; no timing added; 97 octane parked.
6. **B2 start plateau (about 0.3 s after the first fire):** one hot-start tooth capture aligned with its datalog; optional once starts feel right.
7. **Drivability checks:** A/C on at idle (B7: no dip under 850); tip-in enrichment (188 tip-ins in the 14:54 log read a median minimum AFR of 10.6, range 8.6-14.2; partly wideband lag, so trim `taeBins` only with a clean test); residual rich VE cells (B11) re-measured with the steady `veweighted` pass on the next warm logs.
8. **Close B12:** the 80 kPa 3100/3700 rpm dip is real (fuel factor 1.000/1.002 there), no smoothing. Cells at 7,200/7,500 rpm are above the 7,000 rpm cut and never run.
9. **Hot-weather pass** (spring/summer): MAT retard guard now starts at 110 F; log a hot-day pull set before trusting 91 octane at high air temperature. Re-check start gate and ASE at 100 F (B13).
10. **Finish:** final tune file in the car, a clean log set (cold start, hot restart, cruise, 3 pulls, A/C idle, roll-to-stop) all passing, then the owner does the burn. Only then discuss the 97-octane tune and the supercharger prep.

## Not to do
No new VE from autotune without the diff tool; no timing above the AMP base without knock monitoring; no change to fuel pressure, coils, TDC (ruled out).

## VVT review (12-14, added)
- **Tracking is good:** cam error median 0, steady-target error sd 0.36 deg, p90 under 2.5 deg at 2000-5000 rpm in the 14:54 log; three fast tip-ins overshoot about 5 deg (30-31 vs 25-26). Calibration (`vvt_min_ang1` 264.6, `vvt_max_ang1` 310.1) reads correctly (rest angle 0).
- **Mixture vs cam movement fixed:** steady-throttle mixture factor 0.96-1.00 across cam rates (was 13-14 % lean on 12-01); step 17 (`vvt_opt5_add1` Off) stays.
- **Targets are AMP's** except the 1600 rpm column (step 3b). WOT target 26.6 deg at 2500 rpm falling to 11 at 5500 and 0 at 6000. No evidence here to change it: improving it needs controlled same-gear pull A/B, after knock monitoring (more intake advance raises cylinder pressure at low rpm).
- **New finding B15:** after most starts the cam swings 28-42 deg above target at +1-1.5 s, while rpm flares. Not seen on the two starts made within 3 s of key-on or shutdown. `vvt_startdelay` is 10 s but does not hold the cam off when the key was on 20+ s earlier (the logger-armed procedure). Test with normal key-straight-to-start starts before changing anything.
- Left as is: `vvt_hold_duty` 37.6 (intake hold off, duty median 40-45 % ok), PID 50/10/25 at 40 ms, 383 Hz, `vvt_minclt` -40 (AMP).
