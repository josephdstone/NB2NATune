---
name: start-idle
description: Tune the NB2 Miata MS3 so it starts, warms up and idles like OEM - cold starts, hot restarts, afterstart enrichment (ASE), warm-up enrichment, cranking fuel, idle valve and A/C idle-up. Use for any start, stall, idle-dip, warm-up or A/C complaint, or when logs with a crank or idle are being analysed.
---

# Starts and idle like OEM

## The OEM-like targets

| Phase | Target |
|---|---|
| Crank | Fires in about 1 s of cranking at any temperature (at about 185-200 rpm cranking), no second try |
| Flare | A clean flare that settles to the idle target within about 2-3 s, no overshoot over about 1800 rpm warm |
| After start | No dip more than 100 rpm below target, AFR inside about 12.5-15.0 (after the wideband is valid) |
| Warm-up idle | Follows `pwmidle_target_rpms` (1100 at 70°F down to 950 from 160°F), steady within about ±25 rpm |
| Warm idle | 950 ± 10 rpm, fuel factor 0.98-1.02, EGO near 100% |
| A/C | Dip under 75 rpm, steady within 25 rpm of target |

Measured on 11-28 evening: warm idle 950 ± 8 rpm, 0.99 of target fuel; A/C dip 40-65 rpm; hot restarts at
175-182°F clean. Keep what already works. Don't move idle or hot-start settings without new evidence against them.

## Which setting does what (names as in the .msq)

| Setting | Axis | Role |
|---|---|---|
| `crankPctTable` | `temp_table_p5` (0-225°F) | Cranking fuel as % of normal |
| `primePWTable` | `temp_table_p5` | Prime pulse at key-on |
| `asePctTable`, `aseCntTable` | `temp_table_p5` | Afterstart enrichment amount (%) and taper length (engine cycles) |
| `wueBins` | `tempTable` (-40 to 171.6°F) | Warm-up enrichment, must fall with temperature and end at 100% |
| `pwmidle_target_rpms` | `pwmidle_clt_temps` | Idle targets |
| `pwmidle_crank_dutyorsteps_duty`, `pwmidlecranktaper` | | Idle valve during and just after cranking |
| `ac_idleup_adder_duty`, `ac_idleup_delay` | | A/C valve adder and head start |
| Idle VE cells | `veTable1` at 25-60 kPa, 700-1400 rpm | Warm idle fuelling |

Confirm each name and range in `..\projectCfg\mainController.ini` before you change it.

## Cold start (open item 1)

1. The owner waits 30 s after key-on before cranking so the wideband is valid from the start (see `drive-plan`).
2. Run `starts.py` for battery sag, cranking rpm, crank time and PW, and `wb2.py` for wideband validity.
3. Split the start into phases (crank, the first 2 s after firing, 2-15 s, then warm-up) and judge each against
   its own setting. A long crank points to cranking fuel (`crankPctTable`). Lean or rich in the first ~15 s
   points to ASE. Later, during warm-up, it points to `wueBins`.
4. For the warm-up phase, measure the fuel factor per coolant band (as `test_tune.py` does in its replay of
   the 16:51 log)
   and adjust only the `wueBins` points that have data. Keep the curve monotonic and ending at 100.
5. Low cranking voltage (under about 9.6 V at the battery) or slow cranking (under about 150 rpm) is a battery or
   starter problem (B6). Never add cranking fuel to cover it; judge a cold fire in crank events as well as seconds.

## Hot restart (open item 2)

- `asesim.py LOGS` models ASE against the logged `Fuel: Warmup cor` and predicts AFR with candidate ASE values.
- **Edit the tables at the top of `asesim.py` first.** `OLD_PCT`/`OLD_CNT` must be the tune that was in the car
  for those logs, and `NEW_PCT`/`NEW_CNT` the candidate. Right now `NEW_PCT` reads 30/31/33 at 175/200/225°F, but
  the built tune has 28/29/31. Check the model error line ("median |error|") before trusting any prediction.
- Change only the temperature points the restarts covered. Change amounts and taper length together, and never
  aim richer than about 13.0 AFR.

## Warm idle and A/C

- Idle VE: steady warm idle only (CLT > 165°F, no accel enrichment, rpm spread ≤ 120, MAP spread ≤ 4 kPa),
  AFR shifted 3 samples. `veweighted.py` does exactly this. Change only cells whose spread is tight (IQR < 0.08).
  Check that the change adds no new dip in VE against MAP along each rpm column.
- A/C: measure the dip and the steady valve duty with the compressor on and off. The adder is in steps of 0.392%.
- The 306 Hz idle-valve hum is the PWM frequency. The owner chose to keep it.

All changes go through `tune-change`.

## Idle initial-value table lookup (found 12-14)
`pwmidle_cl_opts_initval_clt` chooses whether the idle initial-value table is looked up by MAT (AMP default) or CLT. With MAT in cold weather a hot engine reads the cold-engine rows and the valve sits at 43-47 % while coasting (24 % needed at idle). Check this before blaming the dashpot adder. Step 41 / tune 14f tests "Use CLT".
