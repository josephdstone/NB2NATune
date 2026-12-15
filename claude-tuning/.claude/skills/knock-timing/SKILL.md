---
name: knock-timing
description: Gate and procedure for any spark-timing change on the NB2 Miata MS3 - setting up knock monitoring (the MS3 knock input, or det cans) and adding timing in 2-degree steps. Use whenever anyone asks for more timing, more advance, or "more power" after fuelling is done, or when knock is suspected.
---

# Spark timing and knock

**Rule (CLAUDE.md): keep spark timing as it is until there's knock monitoring.** Knock input is disabled in the
tune (`knk_option` = "Disabled"). Add timing only after full-throttle fuel is right (`wot-power`), in 2° steps,
with det cans or a confirmed knock sensor. If someone asks for timing before those conditions are met, explain
the gate and offer the next step towards it instead.

Hardware facts, caveats and upgrade paths for the ignition system (knock input wiring, bandpass, dwell, coils, trigger, VVT and belt) are in `engine-timing-master` (`../.claude/skills/engine-timing-master`). This skill stays the gate.

## Gate checklist (all must be true)

1. Full-throttle AFR is confirmed at target (12.6-13.0) across the rpm range in at least two pulls.
2. Knock monitoring works, in one of these ways:
   - **Det cans** (acoustic headphones on the block), with a second person listening during pulls. This is the
     simplest.
   - **MS3 knock input.** Find out from AMP's MM0105 documentation and the MS3Pro 1.6.1 manual whether the stock
     knock sensor is wired to the ECU on this plug-and-play unit, and what the `knock_gain*` / `knock_sens*`
     tables and thresholds must be. The INI can't tell you about the wiring. Don't assume.
     From the INI: `knk_option_an` is "Internal" (internal knock module; the other choices are external On/Off or
     Analogue). `knk_option` offers only "Disabled", "Safe Mode" and "Aggressive Mode". There is no monitor-only
     mode, so whether "Knock in" logs anything while Disabled must be checked in a log, not assumed. The INI
     describes **Safe Mode** as the safest for a DIY setup: on knock it retards, then sits one small step below the
     knocking advance until TPS or MAP changes. Use Safe Mode, never Aggressive. Set `knk_maxrtd` (now 10°) as the
     most it may pull.
     Then prove it works: show that the knock signal responds (for example, tapping the block near the sensor with
     the engine idling) and that normal running doesn't trigger it falsely across 2000-6500 rpm. The firmware's
     knock window is `knk_lorpm` 1500 to `knk_hirpm` 6000 rpm and `knk_maxmap` 105 kPa. Cover 6000-7000 rpm by
     ear. Logged channels: "Knock in", "SPK: Knock retard", "Knock cyl# 1-4".
3. Fuel is 91 octane (what the tune assumes). Pulls start with CLT at normal temperature and IAT noted.
4. The stock timing reference is right: `triggerOffset` 10.0, checked with a timing light against fixed 10°.
   Re-check it if anything in the trigger setup changes.

## Procedure

- Change only the full-throttle rows of `advanceTable1` that the pulls cover, in one 2° step at a time, for one
  rpm band at a time.
- After each step: back-to-back pulls on the same road. Accept the step only if there's no knock and the
  acceleration (rpm/s) improves measurably. If there's no gain, take the step back out. More timing without more
  torque only adds risk.
- At the first sign of knock: go back to the last knock-free value minus 2° in that band, and stop adding there.
- Never raise idle, cruise or cold timing for power. Leave `cold_adv_table`, idle advance and `crank_timing` alone
  unless a start or idle problem is proven to be timing.
- Altitude gives this engine extra knock margin compared with sea level (lower cylinder pressure). That margin
  disappears if the car is driven at lower altitude. Any added timing must be safe at the lowest altitude the owner
  drives, or be tied to load in % baro and checked there.

All changes go through `tune-change`. Keep the table that was knock-free before the step as the revert file.
