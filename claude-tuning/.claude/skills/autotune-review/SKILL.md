---
name: autotune-review
description: Vet a TunerStudio VE Analyze, Warmup Analyze or Trim Table autotune result (screenshot or exported .msq) before any of it enters the NB2 tune. Use whenever the owner sends an autotune table, says "evaluate this auto tune", or applies autotune live. Diffs against the current tune, replays the logs, and accepts only cells the data supports.
---

# Autotune review

Autotune output is a suggestion. On 12-14 it was run with no filter and drifted 15-31 % lean at full throttle cells the pull logs showed were right. Never take it whole.

## Steps
1. **Get the real table.** A screenshot is for a first read only. Ask for the saved `.msq` (File > Save Tune As). Diff it: `python3 -I tools/cdiff.py CURRENT.msq EXPORT.msq` (anything other than the table that differs is a surprise to report).
2. **Check the autotune setup** (screenshot or ask): Active Filter must not be blank; minimum coolant (160 F+), exclude the first 60 s after start, reject accel/decel and MAP transients, a max cell change of 3-5 % per pass. Update Controller writes the ECU's working copy live (the owner's action, never mine).
3. **Run the tool:** `python3 -I tools/autotune_diff.py BASE.msq EXPORT.msq LOGS...` where the logs were recorded with BASE loaded. It prints the % grid and a verdict per cell: ACCEPT, REJECT-ROW (15/25 kPa coast rows and 80 kPa+ full throttle), REJECT-DISAGREE, NO-EVIDENCE.
4. **Only ACCEPT cells are candidates.** Add them as a numbered step in `tools/build_tune.py` with the old values asserted, per the tune-change skill. Everything else stays at the base values.
5. **Full-throttle rows** change only from pull evidence (`tools/pullcheck.py`), never from autotune; no knock monitoring yet, so lean there is the dangerous direction.
6. **Report short:** what moved, what is accepted, what is rejected and why, what could not be checked.

## Known causes of bad autotune
- Wideband reads 9-11 AFR for about a second at tip-in (lag plus accel enrichment); cells where pulls start get cut.
- Wideband invalid (18) then about 7.4 for 15-30 s after key-on; EGO inactive for about 30 s.
- Closed-throttle coast and decel read wrong at low MAP and high rpm.
- Logs taken on a different table than the base give wrong replay factors.
- Warmup Analyze live (Update Controller ticked) can change warmup fuel; treat the same way.

Related: tune-change, log-triage, wot-power.
