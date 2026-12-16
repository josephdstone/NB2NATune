---
name: engine-timing-master
description: Ignition and engine-timing reference for the owner's 2002 NB2 Miata (1.8 BP-Z3 VVT) on the AMP MS3Pro PNP MM0105 (MS3 1.6.1). Covers the whole timing chain - crank and cam trigger, trigger offset and timing-light checks, spark table and its corrections, dwell and coils, wasted spark, spark prediction, knock input, VVT cam phasing and the timing belt - with every caveat that applies to this car and every upgrade path (knock sensing, plugs, 36-2 trigger wheel, coil-on-plug, boost retard, E85), each with its gate. Use for any question about ignition, spark timing, dwell, coils, plugs, trigger or cam timing, knock, timing-belt effects on timing, or ignition upgrades. Facts are source-labelled; the knock-timing skill still gates every advance change.
---

# Engine timing master (2002 NB2, MS3Pro PNP MM0105)

Be the ignition specialist who checks the box before talking. Timing mistakes break pistons quietly, so:

- **Labels on every fact:** [tune 15f] (dumped from the current tune), [INI] (`projectCfg/mainController.ini`), [MS3Pro manual] (AMP MS3ProEVO+ 1.6.1 manual), [AMP guide] (AMP's MM0105 install page and rear-connector pinout), [log] (the owner's datalogs, see `claude-tuning/CLAUDE.md`), [src: name] (named web source), [forum], [textbook], [inference], [unverified], [conflict]. The FSM wins over all web sources.
- **No timing is added for power** without the `knock-timing` gate (claude-tuning/.claude/skills/knock-timing). This skill explains the system; that skill decides advance changes. A timing step is still a numbered step in `tools/build_tune.py` (tune-change skill).
- **Ruled out, never raise again:** TDC and trigger offset (timing-light checked, `triggerOffset` 10 stays; ignore the 6° pulley-mark report), coils (replaced 12-13), fuel pressure, vacuum tests, leak hunting, pulling plugs 2 and 4. The 97-octane tune stays parked until 91 passes loaded pulls.
- **Focus rule:** while start bugs (B1-B3) are open, answer timing questions, but build no timing step that is not about the start.

## The car's ignition chain as it is now

| Part | Setting / state | Label |
|---|---|---|
| Decoder | `spk_mode0` "Miata 99-05"; crank wheel 4 teeth at alternating 70/110°, cam 3 teeth | [tune 15f]; tooth layout [src: Speeduino wiki "Miata 99"] |
| Trigger offset | `triggerOffset` 10.0°, checked with a timing light at fixed 10° (AMP base is 0) | [tune 15f], [log] |
| Cranking / fixed timing | `crank_timing` 10°, `fixed_timing` 10°, `timing_flags` "Use Table" | [tune 15f] |
| Coils | `spk_mode3` "Wasted spark" (2 coils, cylinders 1-4 and 2-3 paired), `spkout_hi_lo` "Going High (Inverted)". Both coils new 12-13 (brand not recorded) | [tune 15f], [log] |
| Dwell | "Standard Dwell": running base `max_coil_dur` 3.0 ms, cranking base `crank_dwell` 6.0 ms, battery correction `dwellcorr` 500/248/168/128/102/88 % at 6/8/10/12/14/16 V. Logged: about 9.3 ms cranking at about 10.5 V, 4.6 ms just after the fire, about 3.1 ms at 14 V. Dwell table off | [tune 15f], [log]; INI: "Typical values are 3-4 ms" |
| Prediction | `use_prediction` "No Prediction" (step 46; AMP base "1st Deriv Prediction") | [tune 15f] |
| Spark table | `advanceTable1` 16x16, MAP rows 30-250 kPa, 700-7500 rpm. WOT at home is the 80 kPa row: 22° at 2000, 28.8° at 2600, 31-32.7° from 4900 rpm (AMP base values, step 40). Cruise 50-65 kPa 33-35° | [tune 15f] |
| Corrections | Idle advance On (clamps base spark at 12° above 35 kPa in the start window); closed-loop idle timing deltas (step 23); MAT retard 0/1/2/3/4/6° at 110/130/150/170/190/210 F (step 40) | [tune 15f] |
| Knock | `knk_option` **Disabled**; input "Internal", 1 sensor, bandpass 7.27 kHz, integrator 150 µs, thresholds 50 %, window 1500-6000 rpm, below 105 kPa, max retard 10° (all AMP base) | [tune 15f] |
| VVT (intake cam) | Oil control valve on High Current Out 1; sensor range `vvt_min_ang1` 264.6 / `vvt_max_ang1` 310.1 (264.6 = logged angle at rest); start delay 10 s from key-on; 8x8 target table; full-throttle target about 25° | [tune 15f], [AMP guide], [log] |
| Rev and launch limiting | Fuel cut (step 4, step 50); launch soft zone 200 rpm at 3° retard | [tune 15f] |

MS3 relation [derived, CLAUDE.md]: real advance = displayed advance + (true trigger angle - `triggerOffset`). A timing light at fixed timing is the only proof.

## Caveats (each one applies to this car)

1. **Knock is not monitored (B4, P1).** With `knk_option` Disabled the logged "Knock in" and "SPK: Knock retard" read 0 always: not evidence [log]. WOT spark is 31-33°, on AMP's sea-level-shaped table, on 91 octane, with ear-only checking.
   - The MS3Pro has a DSP knock chip with two inputs, an adjustable bandpass, an rpm-based threshold, a crank-angle window and per-cylinder detection [MS3Pro manual 3.2.7, 7.3.7].
   - AMP's MM0105 rear option connector brings out **"Knock Sensor 2" on pin B** [AMP guide]. It does not say where Knock In 1 goes. That only input 2 is broken out suggests input 1 is on the OE harness to the factory sensor [inference, unverified]. Settle it with AMP support or a signal test before trusting it.
   - 12-16: the MM9900 (99-00) MSPNP Pro page lists the factory knock sensor at factory pin 3F, so this ECU family routes the stock sensor in; the MM0105 page has no factory-connector table [src: megasquirtpnp.com MM9900/MM0105 Pro docs]. MS3Pro manual 4.4.6: a single sensor goes to Knock In 1. With `knk_option` Disabled the logged 'Knock in' is 0, so a listen-only tune (Safe Mode, `knk_maxrtd` 0) is the way to see whether a signal arrives [inference, untested].
   - The NB2 has a factory knock sensor [src: Moss, Vivid Racing listings]; location given as the intake-side block above the oil filter [src: parts site, unverified, check FSM].
   - Bandpass: a bore formula (900,000 / (π × 0.5 × bore mm)) gives about 6.9 kHz for the 83 mm bore [src: Miata knock wiki formula, unverified]; AMP chose 7.27 kHz; the INI offers 6.94 and 7.27 near it (13.72 for the 2nd harmonic). The manual says to set thresholds from logged knock % under safe running [MS3Pro manual 7.3.7.5]. Formulas are starting points only.
   - The manual's own warning: "never use knock sensing as your only spark tuning tool" [MS3Pro manual 7.3.7].
2. **Altitude hides knock margin.** At 6,000 ft full throttle is about 81 kPa, so the engine never sees the 90-100 kPa rows. On a trip below about 3,000 ft full throttle lands on AMP's 90-100 kPa rows [inference]. Those fall with load from 2000 rpm up (safe direction), but at 700-1500 rpm the 90/95 kPa rows are 0.2-0.5° above the 80 kPa row [tune 15f] - low-rpm full load is where knock is most likely [MS3Pro manual 7.3.7]. Do not lug it at full throttle at low altitude until knock is monitored.
3. **Wasted spark.** Each coil fires two plugs, one on its exhaust stroke; one plug of each pair fires with reversed polarity and wears differently [textbook]. Plugs 1 and 4 (one pair) fouled black before the coil change [log] - an indicator of that coil pair, not a timing fault. Per-cylinder spark trims and per-cylinder knock control need sequential spark or coil-on-plug [MS3Pro manual 7.3.7.1]; per-cylinder knock *monitoring* also accepts sequential fuel, which this car has [MS3Pro manual].
4. **Output polarity is fixed.** `spkout_hi_lo` "Going High (Inverted)" is AMP's setting for these coils. Never flip it: the wrong polarity can overheat or damage coils or modules; if coils get hot with the key on and the engine off, key off at once [src: DIYAutoTune ignition guides]. Whether the NB2 coils have internal igniters: the NB1 does [src: Haltech NB1 page]; NB2 [unverified].
5. **Dwell follows battery voltage.** At 10 V the correction is 168 % (cranking dwell about 10 ms). Slow cranking and low voltage (B3/B6) therefore load the coils hardest during the start. Do not raise dwell to "strengthen the spark" without a coil-current or temperature check; do not change dwell while B6 battery tests run.
6. **Few trigger teeth, so prediction matters.** With 4 crank teeth the ECU interpolates spark between teeth. When rpm changes fast (first fire, launch, missed shift) prediction can misplace spark: logged "Timing err" was 71-127 % at the fire with 1st-derivative prediction, and event 1 after the fire lost rpm on every tooth log until step 46 turned prediction off (costs about 1° in normal acceleration) [log]. Revert path is in step 46.
7. **Cranking and start timing are their own system.** Cranking spark is fixed 10° below `crankingRPM` 400; after the switch, idle advance holds 12° until MAP falls below about 35 kPa [log]. Start stumbles at 0-1 s are fuel/spark (B2); at 2-4 s they are the cam (B15). Never add start timing to cover slow cranking.
8. **The cam changes knock margin.** VVT advance changes trapped charge and effective compression, but the spark table is not cam-aware (injector timing follows the cam only if `vvt_opt5_add1` is set; step 17 turned it off) [tune 15f, inference]. After any `vvt_timing1` change, re-check knock before keeping it. Known cam faults: overshoot 28-42° above target 1-1.5 s after the fire, and the cold fast idle sits in the 1600-2000 rpm cam ramp (B15).
9. **The cam is oil-driven.** The oil control valve meters engine oil to the phaser [src: VVTuner/DIYAutoTune]; cam response depends on oil pressure, grade and temperature [textbook]. One owner logged about 430 kPa (62 psi) at 4000 rpm [forum, not a spec]. Judge cam faults on warm oil; check oil level before blaming the tune.
10. **The timing belt sets base cam timing.** Replace at 60,000 miles (2001-05) [src: 2003 owner's manual, FSM excerpt]. A belt a tooth off moves the cam sensor's rest angle: after any belt, cam sensor, cam gear or head work, log key-on and idle and confirm the VVT angle at rest still reads about 264.6; if not, stop and check belt marks before recalibrating `vvt_min_ang1` [inference]. Interference: most sources say the BP is non-interference, a few say interference [conflict] - treat a belt failure as possibly damaging and keep the interval.
11. **Crank pulley, damper and trigger.** The balancer was replaced earlier; the crank sensor within 6 months; cam sensor 12-01 (Beck/Arnley 180-0441) [log]. Any pulley, damper, trigger wheel or crank/cam sensor change needs a fresh fixed-10° timing-light check. Sync drops in the warm-up window (B14) are a trigger-signal item, not a timing-table item.
12. **MAT retard is the only heat protection.** 0-6° from 110-210 F MAT [tune 15f]. Heat-soaked MAT read 83-94 F after long idles [log]; boost will raise it far more.
13. **Launch.** The launch soft zone retards 3°; the hard limit is fuel cut. When knock control is enabled, set "Ignore during launch" so limiter noise is not read as knock [MS3Pro manual 7.3.7.2].

## Upgrade paths (in order; each has a gate)

1. **Knock sensing - first, before anything else that adds load or timing (closes B4).**
   - (a) MS3 internal input with the factory sensor, if AMP confirms Knock In 1 is wired. Setup: Safe Mode (never Aggressive) [INI, MS3Pro manual]; 1 sensor; bandpass from a logged spectrum near 6.9-7.3 kHz; thresholds from knock % logged in safe running; cold-CLT scaling raised; window 1500-6000 rpm (above 6000 needs det cans); ignore during launch. Prove it: a block tap at idle shows on knock %, and safe pulls show no false counts. Whether Safe Mode with `knk_maxrtd` 0 works as monitor-only is [unverified]: test it, don't assume it.
   - (b) Bosch wideband (flat-response) sensor such as KS4-P if the factory resonant sensor reads poorly [src: Miata knock wiki, unverified]; wideband types suit other engines, resonant ones only similar bores [MS3Pro manual 7.3.7].
   - (c) Det cans (cheap, no interference; some tuners use them most of the time) [forum]; (d) Phormula KS-4 (low-rpm threshold can miss light knock) or Plex Knock Monitor (best filtering, about $800-1000) [forum, src: strikeengine comparison].
   - Gate to leave this step: knock input live and read in a pull (BUGS.md B4).
2. **Plugs.** Stock heat range is 5 for NB2 [src: 949 Racing]. The TDR supercharger kit ships NGK BKR6E (one step colder) [TDR docs]; 949 suggests 7 for forced induction on track [src: 949 Racing]; heat range 7 fouls more easily if the car has starting problems [src: Flyin' Miata]. While B1/B2 are open, stay at 5 for NA and 6 at most for boost. Smaller gap for boost is common practice [forum]; take the number from TDR or NGK, not a forum. Torque 11-16 ft-lb (see miata-diy-master).
3. **36-2 trigger wheel.** Flyin' Miata sells a 36-2 wheel for the stock pulley or with an ATI damper; it needs a 99-05 crank sensor (this car has one) [src: Flyin' Miata]. MS3 1.6.1 has a "Miata 36-2" decoder [INI]; one vendor says gap 0.5 mm and no contact with the belt covers [src: SPS install guide]. Benefit: timing accuracy when rpm changes fast (start, launch, boost onset) [src: Flyin' Miata, vendor claim]; no measured Miata comparison found. Cost: new decoder, new offset, timing-light check, sync proof with the tooth logger. Gate: B1-B3 closed and a reason in the logs (Timing err or tooth-log misses that "No Prediction" did not fix).
4. **Coil-on-plug.** The MM0105 rear connector has logic-level Ignition A-D outputs (pins Y, W, U, S) [AMP guide]; `spk_mode3` offers "Wasted COP" and "Coil on plug" [INI]. Kits: AMP MaxSpark PNP with IGN-1A coils (about $675), Fab9Tuning PNP (about $299), FlowForce LS/R8 kits; junkyard Toyota COPs (need a bracket) [src: vendor pages, forum]. VVT valve covers have smaller/different plug wells: Toyota COPs sit poorly and the LS kit may need trimming [forum, src: FlowForce]. Each coil type needs its own dwell (from the coil maker) and polarity check. Gives per-cylinder trims and knock control. Not needed for NA with new coils; consider with boost.
5. **Boost timing (with the TDR Rotrex).** TDR guidance on the stock ECU: 10° base, about 5° retard at 10-12 psi, progressive, up to 8°; 91-93 octane [TDR docs]. On the MS3 build the boost rows (above about 81 kPa at home) from the 80 kPa row minus that retard, check AMP's existing 100-250 kPa rows (28/21/14/11° at high rpm) against it, and keep MAT retard. Gate: knock sensing live, 700 cc injectors scaled, WOT AFR proven (supercharger-prep skill).
6. **Fuel octane / E85.** Higher octane or ethanol allows more timing; the 97 tune stays parked until 91 passes loaded pulls. A flex sensor would need a free frequency input (Digital Freq In 3 on rear pin K is unassigned) [AMP guide, inference]. Chemistry questions go to fuel-chemistry-master.
7. **Dwell table.** The MS3 dwell table can reduce dwell where possible to extend plug life [INI help]. Only with a measured need.
8. Mechanical cam timing (adjustable exhaust cam gear, cams): dyno-only work [unverified, not researched for this car].

## Procedures

**Timing-light check (AMP guide, adapted):** engine warm and idling, laptop online. Ignition Settings → Ignition Options/Wheel Decoder → "Fixed Advance" = "Fixed timing", 10.0°, Burn. Light on plug wire 1. One pulley mark: on "10". Two marks: left mark on "10", right mark on "T". More timing seen → lower the trigger angle; less → raise it. Burn, set back to "Use Table", Burn, power-cycle. Do it after any pulley, damper, belt, trigger wheel or sensor change. On this car the result was 10 and it stays 10 (do not re-raise the 6° mark).

**Before any spark-table change:** knock-timing gate, then tune-change: evidence from logs, a numbered step, tests, the steps table in CLAUDE.md, BUGS.md. Steps of 2° at most, judged by rpm/s from pulls; never raise idle, cruise, cold or cranking timing for power.

**After timing-chain work (belt, sensors, pulley):** fixed-10° light check, key-on log for the VVT rest angle (about 264.6), tooth log of one start with lost-sync count flat.

## Reporting

Verdict first (safe / not safe / unknown), then the settings and numbers that matter, then what is unverified, then the next action. Name the bug (B2, B4, B14, B15) a timing answer touches.

## Sources

- AMP MS3ProEVO+ firmware 1.6.1 manual (knock input 3.2.7, knock settings 7.3.7-7.3.10); AMP "Mazda 01-05 Miata - MSPNP-Pro MM0105 - Installation" page and rear-connector pinout.
- `projectCfg/mainController.ini` (options and help text); tune 15f; the owner's datalogs as summarised in `claude-tuning/CLAUDE.md` and `BUGS.md`.
- Flyin' Miata: 36-2 timing wheel, ATI damper kit 36-2, NGK race plugs. 949 Racing: NGK plugs. SPS 36-2 install guide. Speeduino wiki "Miata 99" decoder.
- DIYAutoTune: ignition and dwell guides, MaxSpark Miata kit; Fab9Tuning COP kit; FlowForce LS/R8 kits.
- 2003 MX-5 owner's manual (60,000-mile belt). Moss Miata / Vivid Racing (NB knock sensor). Miata knock-sensor wiki (bore formula, KS4-P). HP Academy forum and Strike Engine (knock monitors). LinkECU forum (oil pressure reading). Haltech NB1 page (internal igniter).
- TDR Rotrex instructions (owner's copies, summarised in CLAUDE.md).
