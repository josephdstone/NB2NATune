---
name: wot-power
description: Make full-throttle power on the NB2 Miata MS3 safely - full-throttle VE from pull logs, AFR targets, cam (VVT) targets, injector duty and rev-limit checks. Use when the owner records 3rd-gear pulls, asks for more power, or any full-throttle data needs analysing. Spark timing is out of scope here (see knock-timing).
---

# Full-throttle power, safely

Order of work, and each step needs the one before it to be finished: fuel first, then the cam target if the data
supports it, then timing (in `knock-timing`, gated on knock monitoring). Power at 6,000 ft is limited by air
(full throttle is about 81 kPa = 100% baro), so correct fuelling and cam phasing are the safe gains.

## Safety gates: check these in every pull log before anything else

| Check | Limit | Action if exceeded |
|---|---|---|
| AFR at TPS > 85, rpm > 2500 (lag-shifted, valid wideband) | Leaner than 13.5 for > 0.3 s | Stop pulls. Add fuel in those cells before any more full-throttle running |
| Injector duty | > 85% | Stop. Stock 265 cc injectors; review before going higher |
| CLT | > 220°F | Pulls only with the engine at normal temperature (about 180-200°F) |
| Battery V running | < 13.0 V | Check charging; low voltage changes injector opening time |
| Knock (once monitored) | Any count or retard | Go to `knock-timing` |

Injector duty: use the logged "Duty Cycle1" channel if the log has it. Otherwise use the INI's own formula:
`dutyCycle1 = 100 × dcfactor1 × PW / cycleTime1`, with `cycleTime1 = 120000 / rpm` ms (four-stroke). With
`sequential` = "Fully Sequential" (this tune), `dcfactor1` = 1, so **duty % = PW (ms) × rpm / 1200**. For example,
8.4 ms at 7000 rpm is 49%, which matches the existing prediction. The INI's duty gauge warns at 85% and goes red
at 90%.

## Full-throttle VE from pulls (open item 4)

```
py -3 tools\pullcheck.py tunes\CurrentTune_altitude_2026-11-28.msq "..\DataLogs\2026-12-*.mlg"
```

- It uses TPS > 85 and rpm ≥ 2000, skips the first 0.5 s after the tip-in, leaves out accel enrichment and
  warm-up, shifts AFR by 3 samples, divides out EGO, weights each sample bilinearly over the 4 nearest cells,
  needs a weight of at least 3, and caps each correction at 10%.
- Use at least 2 pulls. Report a cell only if the pulls agree within about 2%. Average across pulls, and weight
  repeated pulls equally rather than letting one long pull dominate.
- Apply only cells from the full-throttle rows the pulls covered (at home that's the 80 and 90 kPa rows of
  `fmap_table1`). Check the neighbouring rows don't create a step of more than about 10% against them.
- After a VE change, the confirmation is new pulls showing measured AFR within ±0.2 of target (12.6-13.0).
- Run `test_pullcheck.py` whenever `pullcheck.py` changes.

## AFR targets

`afrTable1` (`amap_table1` in % baro x `arpm_table1`, whose top column is 6000 rpm, so 6000+ uses that column).
The 100% baro row is 13.0 at 2000-2600 rpm, 12.9 at 3100, 12.8 at 3700-4900, and 12.6 from 5400. That's already
near the best-power range for a naturally aspirated pump-gas engine. Don't lean it further for power. Any change
stays within 12.4-13.0 (`test_tune.py` checks "full-load AFR targets from 2000 rpm up are between 12.4 and 13.0"),
and only with pull evidence.

## Cam target (VVT)

`vvt_timing1` (`vvt_timing_load` x `vvt_timing_rpm`, load in % baro). The full-throttle target is now 25°. Any
change at full throttle needs repeated back-to-back pulls on the same road, with the same gear, CLT and
direction, comparing rpm/s acceleration as a stand-in for torque. Change in steps of 2-3°, only where the cam
actually reaches its target in the logs. Keep the 1600 rpm column (idle) as it is (`test_tune.py` checks "VVT
table unchanged outside the 1600 rpm column" and the idle cam target; update those checks deliberately if a
step changes the table).

## Rev limit

The hard limit is 7000 rpm (`RevLimNormal2`) and CLT-based below operating temperature. Don't raise it. Pulls end
at about 6800.

All changes go through `tune-change`.
