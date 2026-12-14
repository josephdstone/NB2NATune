---
name: log-triage
description: First pass over new MS3 datalogs (.mlg) from the NB2 Miata. Use whenever the owner adds or uploads logs, asks "how did it run", or before any analysis that changes the tune. Sorts the logs by what they contain, marks where the wideband is invalid, and points each log at the right analysis.
---

# Triage new datalogs

Logs are MLVLG v2 files in `..\DataLogs\`, named `YYYY-MM-DD_HH.MM.SS.mlg`. Read them with `tools\mlglib.py`
(`mlglib.load(path)` gives `names`, `units`, `rows` and `marks`; `mlglib.col(L, "RPM")` gives one channel).

## 1. Make sure you know which tune was running

Compare the log date and time with when each tune was burned. If the owner loaded a new tune, logs from before that
moment ran the old one. Write down which tune each log belongs to before you draw any conclusion.

## 2. Inventory

```
py -3 tools\wb2.py ..\DataLogs 2026-11-29        valid and dead wideband windows per log for that day
py -3 tools\starts.py ..\DataLogs                 every crank: battery rest/min V, cranking rpm, crank time, PW, spark
```

For each log, record its length, the CLT at the start and end, whether it contains a crank, and what kind of
running it shows: warm idle, warm-up, driving, full throttle (TPS > 85 above 2000 rpm), or A/C on.

## 3. Data-validity rules (from CLAUDE.md, which wins if they ever differ)

- AFR 7.4 (±0.06) means no reading. The wideband controller reads 7.4 for 15-30 s after key-on while it warms
  up. Use `SecL` to see how long the ECU had been on.
- AFR 18-19 with the engine off is air in the exhaust, not a lean mixture.
- Accept AFR only in the range 9-19, and only after the wideband is valid.
- The wideband lags about 3 samples (about 0.2 s). Compare `AFR[i+3]` with the conditions at sample i. All the
  tools do this. Do the same in any new analysis.
- Fuel factor needed = measured AFR / `AFR 1 Target` × `EGO cor1` / 100. Above 1 means leaner than target, so it
  needs more fuel. Below 1 means richer than target, so it needs less. VE correction = VE × factor.
- Leave out samples with `Fuel: Accel enrich` ≠ 100, and leave out warm-up (`Fuel: Warmup cor` > 100) unless
  warm-up is what you're studying. ASE shows up inside `Fuel: Warmup cor` as warm-up % plus ASE %.
- `Engine` status bits (INI `[OutputChannels]`): bit 0 (value 1) `ready` = running, bit 1 (2) `crank`,
  bit 2 (4) `startw` = afterstart enrichment (ASE) active, bit 3 (8) `warmup`.
- If knock is ever enabled, the log channels are "Knock in", "SPK: Knock retard", and per cylinder
  "Knock cyl# 1-4" (internal knock module with per-cylinder knock on).

## 4. Route each log

| What the log shows | Analysis |
|---|---|
| A crank below 100°F, or any start | `start-idle` (cold start) and `starts.py` |
| A restart at 160°F or above after a stop | `start-idle` (hot restart, `asesim.py`) |
| Warm steady idle, A/C cycling | `start-idle` (idle and A/C) |
| Steady cruise, warm | `tools\veweighted.py TUNE LOGS` (cruise VE) |
| Full-throttle pulls | `wot-power` (`pullcheck.py`) |
| Tip-ins and stabs | Accel enrichment: lean spike size and timing after the TPS rise, and the rich dip about 0.9 s later |
| Any knock count or knock retard channel | `knock-timing` |

## 5. Always check, whatever the log was for

- Battery voltage: about 13.8-14.7 V running means charging is OK. Report lower or higher values.
- CLT: report over 220°F. Report a warm engine that never reaches about 180°F (a possible thermostat fault).
- Rev limiter hits, an idle that never settles, or EGO sitting on its limit (`egoLimit` is ±5%). An EGO pinned
  at the limit means the table is off by at least that much there.
- At full throttle: AFR leaner than 13.5 for more than 0.3 s, or injector duty above 85%. Report these first,
  before anything else.

Report a short table per log, then the findings in priority order. Make no tune change in this skill. Changes go
through `tune-change`.
