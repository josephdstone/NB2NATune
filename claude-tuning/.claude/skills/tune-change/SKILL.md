---
name: tune-change
description: Make, test and hand over a change to the NB2 Miata MS3 Pro tune. Use whenever a log analysis leads to changing any .msq setting (VE, AFR, ASE, warm-up, cranking, idle, accel enrichment, VVT, rev limit, spark), or when asked to rebuild the tune or run the test suite.
---

# Making a tune change

Every change goes through `tools/build_tune.py` as a numbered step and is proven by `tools/test_tune.py`.
Never edit the built .msq by hand, and never write to the ECU. The owner loads the file in TunerStudio, burns it,
then turns the key off and on.

## 1. Before changing anything

- State the evidence: which logs (file names and times), which samples, the measured error, and the size of the
  proposed change. If you can't point at logged samples, don't make the change. Get the data first (see `drive-plan`).
- Find out which tune was in the ECU when the logs were recorded. Logs recorded on an older tune can't justify a
  change on top of a newer one unless the analysis models the difference.
- Check the setting's definition in `..\projectCfg\mainController.ini`: its range, units, and for bit options the
  exact option text. Also check whether it needs a power cycle to take effect. `afrload` and `pwmidle_freq_scale` do.
- Keep changes small and in one direction per step. Rule of thumb from this tune's history: VE at most ±6-8% per
  cell per pass, corrections capped as the tools cap them (`veweighted.py` ±8%, `pullcheck.py` ±10%).
- Spark timing is frozen. See `knock-timing` before touching `advanceTable1`, `cold_adv_table`, idle advance or
  `crank_timing`.

## 2. Add the step to build_tune.py

- Append a new numbered step after the last one (the current last is 27). Put the step number, the evidence
  (log names, n, measured error) and the reason in the comment above it, in the same style as steps 7-10.
- Use `set_scalar` for single values and `set_array` for tables and curves. `set_array` keeps each number's
  decimal count, whitespace and line endings. Read the old values with `get_array` and change only the cells you
  mean to change, addressed by axis value (`axis.index(value)`), not by hand-counted positions.
- Tables are stored in file order with the lowest load row first: cell = row * columns + column.
  `veTable1` is 16x16 (`fmap_table1` x `frpm_table1`). `afrTable1` is 12x12 (`amap_table1` x `arpm_table1`).
- If a load axis changes units, relabel its axis constants too (see the `%Baro` relabel in step 6).
- The file must stay ISO-8859-1 with CRLF line endings. `build_tune.py` reads and writes latin-1 bytes. Don't
  change that.

## 3. Update the tests

`tools/test_tune.py` fails on any constant that changed but isn't in its `expected` list. When you add a step:
- Add the new constant names to `expected`. Each one then gets an automatic INI range or option check.
- Add at least one check that proves the change does what the evidence says. Replay the logs and show the
  before and after error, as the idle VE, warm-up and ASE checks do. Add a guard that nothing else moved, for
  example "only these cells changed" and "change no bigger than X%".
- If a change makes an older check's assumption stale (for example a replay that assumes the old values),
  update that check and say so. Never loosen a threshold just to make a check pass.

## 4. Rebuild and run everything

From the `claude-tuning` folder:

```
py -3 tools\build_tune.py tunes\source_CurrentTune_2026-11-28_1625.msq tunes\CurrentTune_altitude_2026-11-28.msq
py -3 tools\test_tune.py tunes\source_CurrentTune_2026-11-28_1625.msq tunes\CurrentTune_altitude_2026-11-28.msq ..\projectCfg\mainController.ini "..\DataLogs\2026-11-2[5-8]*.mlg"
py -3 tools\test_pullcheck.py tunes\CurrentTune_altitude_2026-11-28.msq
py -3 tools\cdiff.py tunes\source_CurrentTune_2026-11-28_1625.msq tunes\CurrentTune_altitude_2026-11-28.msq
```

- Expected result: "ALL CHECKS PASSED" from `test_tune.py` and "ALL PASSED" from `test_pullcheck.py`.
  Report the real count. Don't round a failure into a pass.
- If the INI or the evidence logs are missing, say which checks couldn't run. Don't call it passed.
- Read the `cdiff.py` output and confirm that every listed constant is one you meant to change.
- Save the test output to `reports\test_report.txt`.

When a new snapshot of `..\CurrentTune.msq` becomes the base, copy it into `tunes\` with a dated name, run
`cdiff.py` against the previous source, and record why the base changed.

## 5. Record it and hand it over

- Add a row to the "Changes from the 16:25 source tune" table in `CLAUDE.md`. Update "Measured state" and
  "Open items" if they changed.
- Put the .msq in the owner's TunerStudio project folder: upload it to the Drive copy of `NB 02 Naturally Aspirated`
  (how: `CLAUDE.md`, "Where the car's files are"), check the size matches, and send it with SendUserFile.
- Tell the owner, in this order: the file to load; what changed and why, in one line per step; whether a power cycle is
  needed; what to log next to confirm it (see `drive-plan`); and what would mean "revert". Keep the previous
  tune file so a revert is just loading it.
