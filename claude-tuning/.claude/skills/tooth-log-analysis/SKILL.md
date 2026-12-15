---
name: tooth-log-analysis
description: Read MS3 tooth/composite logger CSVs (PriLevel, SecLevel, Trigger, Sync, ToothTime, Time) for the NB2 Miata - cranking, sync loss, cam/crank signal quality and the first second after the fire. Use when the owner sends a tooth or composite log, reports a hesitation at start, or lost-sync reason codes appear.
---

# Tooth / composite log analysis

## Capture rules
- Arm the logger **right after key-on, before cranking** (the ECU must be powered); save the CSV right after the engine is idling so the start is not cut off. Capture the matching datalog (.mlg) from the same run and line them up.
- A capture is a buffer: trailing rows with Time frozen and all flags 0 are the buffer running out, not an engine stop.
- File header lines start with `#`; columns: PriLevel, SecLevel, Trigger, Sync (0/1), ToothTime (ms), Time (ms, cumulative).

## What to check
1. **Sync flag drops** (1 -> 0). Judge by the datalog's `Lost sync count` first: if it stays 0 and idle is steady, a drop pattern is not a running fault. 12-14 finding: drops about 1.0 s apart only in the first 37 s after a hot start, one drop in the next 519 s; a warm-up-window effect, B14 (P2).
2. **First fire** and cranking speed: time of the first tooth, first sync, and the switch from cranking to run.
3. **Early or irregular teeth**: a tooth arriving far earlier than neighbours (about 11 ms early was seen before each drop) points at signal edges, not fuel.
4. **Hesitation just after the fire** (B2): `python3 -I tools/startreview.py --tooth CSV` gives rpm per 180-deg firing event (8 crank teeth per 720 deg, counted from the crank tooth after the single cam tooth; one event = 2 crank teeth, rpm = 30000 / ms) and the misses after the fire. Its event rpm agrees with the datalog (cranking 170-190, idle 950-1000). See `start-review`.
5. **Lost sync reason codes** in the datalog (`Lost sync reason`): 31 = cam not seen (seen after the 12-13 weak first fire).

## Reporting
Say what the capture covers (start included or not), count drops by window (start, warm-up, steady), tie them to the lost-sync counter, and state what is unverified.

Related: start-idle, bug-flow, log-triage.
