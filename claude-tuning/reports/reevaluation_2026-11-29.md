# Reevaluation, 11-29 (before any further start)

The owner: "I want this thought through 100% before we even try another start. Look at other people's tunes that got it
right for this exact car. Something needs to be reevaluated."

## What other people's tunes for this exact ECU show

Two vendor base maps for the MSPNP Pro MM0105 (2001-05 Miata) were compared setting by setting with the car:

| | DIYAutoTune MSPNPP-MM0105 (FW 1.3.2, 2014) | AMP 1.6.1 base | Car |
|---|---|---|---|
| Injector size | 265 cc | 306 cc | 306 cc |
| Required fuel | 11.6 ms | 10.1 ms | 10.1 ms |
| Algorithm, Incorporate AFR, Multiply MAP | SD, on, on | same | same |
| Baro correction | Initial MAP reading, curve flat 100 % | Two sensors, flat 100 % | same as AMP |
| Dashpot adder | 3.136 % | 3.136 % | 3.136 % |

306/265 = 1.155 = sqrt(4 bar / 3 bar): AMP rates the stock 265 cc (3 bar) injectors at the NB2's returnless fuel
pressure of about 4 bar (58 psi). No official Mazda pressure figure was found; this is what AMP's map implies.

**At load, both maps command the same injector time** (DIY/AMP 0.91-1.05 across 45-90 kPa, 950-3700 rpm). Both were
tuned on stock cars (DIYAutoTune: "tuned on stock or near-stock cars"), almost certainly near sea level. So the base
maps aren't wrong for a stock car; this car needs more fuel than a stock car on either map.

## Evidence that the car, not the tune, is different

- Idle: the 16:25 tune (11-25) had to raise AMP's idle VE cells by 10-30 %.
- Load: 11-25 16:03 and 11-28 17:12 ran 9-11 % lean on AMP's loaded cells (n = 65 and 25). On 11-29, after long
  stationary idles (MAT 83-94°F), 25 % lean (n = 691).
- Both point to a systematic shortfall in fuel delivered per ms of injector time, or more air per kPa than a
  sea-level map expects. The candidates, in order of how cheaply they can be checked:
  1. **Fuel pressure.** The pump was replaced. On the NB2 the regulator is in the pump hanger. At 43.5 psi instead
     of about 58, the injectors flow about 13 % less everywhere, which would match both the idle and the 11-25/11-28
     load shortfall.
  2. **Altitude.** At 6,000 ft, exhaust back pressure is lower, which raises VE at a given MAP. A sea-level map then
     runs lean, more so where the engine is unthrottled. Forum reports agree on the direction. None measured it.
  3. **Heat soak.** The MAT sensor read 83-94°F after the long idles. Air-density correction then cuts fuel by about
     5-8 % compared with 51°F. That's on top of 1 and 2, and explains why 11-29 was worse than 11-25/11-28.
  4. A vacuum leak (unmetered air) or an injector problem. Less likely, because idle and load are lean by similar
     amounts and a leak mostly affects idle.

**Update (The owner, 11-29): the car has a new fuel pressure regulator** as well as the new pump. That makes candidate 1
the lead. If it's a 3 bar (43.5 psi) or adjustable unit set low, the stock 265 cc injectors flow 265 cc instead of the
306 cc AMP assumes, so fuel is about 13 % short everywhere. Needed: the regulator's make, part number and rated or set
pressure, and a gauge reading at key-on and at idle. The fix is then global: injector size (and required fuel) for the
measured pressure, flow = 265 × sqrt(P / 43.5 psi), on the restart tune. Not cell-by-cell VE changes.

## Starting stalls are a separate problem

Lost sync at the crank-to-run moment: 7 events in 6 logs since 11-22 (reason codes 31/32), at 10.9-13.7 V. No tune
setting fixes this. It needs the code table from the AMP 1.6.1 manual, a composite/tooth-logger capture of a crank,
and a check of the crank and cam sensor connectors and harness routing (the ECU was just relocated).

## Sync codes and fuel hardware, looked up (11-29)

**AMP MS3Pro 1.6.1 manual, section 8.4.1 "Lost sync numbers":** 31 = "Miata 99-00 - 2 cams not seen",
32 = "Miata 99-00 - 0 cams seen" (the "Miata 99-05" spark mode's decoder). All 7 losses are the **cam (CMP) signal**
not matching what the decoder expects as the engine catches.

Ruled out from the logs and tunes:
- Cranking rpm: losses happened with `crankingRPM` 700, 400, 250 and 300 (restore points 11-24).
- Battery: 9.4-13.7 V at losses and at clean starts alike.
- VVT solenoid: duty was 0 % at the 11-29 11:09 loss and up to 94 % at clean starts.
- Trigger settings: `ICIgnCapture` Falling, cam `spk_config_trig2l` Falling, noise filters Off. These are identical in
  AMP's and DIYAutoTune's MM0105 maps. The manual's generic "Rising Edge" for Miata 99-05 applies to a bare MS3Pro;
  the PNP board's inputs evidently differ. Don't change it without a tooth/composite-logger capture.

The manual's checklist (section 8.4.1): loose sensor, loose cabling, sensor wires near plug wires or coils,
timing-belt slop, wrong polarity, fouled or non-resistor plugs, very rich or lean misfire. Then noise filtering
(section 7.3.6). The cam filter time is sized from the cam tooth width: tooth width (crank deg) × 50 / (3 × max rpm),
× 1.2-1.5. Only after a logger capture shows noise. Diagnostic tool: TunerStudio Diagnostics tab, composite logger
("Capture Log to File" first, then Start, then crank).

**Fuel pump:** TDR's NB supercharger kits ship a DeatschWerks 255 lph pump ("the same reliable fuel pumps we include
in our TDR Supercharger kits"; a direct swap, no hardware kit needed at 255 lph). A pump doesn't set pressure. On the
returnless NB2, the regulator does.
**Regulator:** Walker Products 255-1187 (Amazon, bought 11-02), an OE-style in-tank regulator ("OE-matched
performance"). An eBay fitment listing shows 99-00 Miata 1.8; the car is a 2002, but the NB in-tank regulator is
one part for 1999-2005 (Mazda BP4W-13-280B, listed for 1999-2005 Miata 1.8L incl. Mazdaspeed; Moss 916-641, Beck/Arnley
158-1177, Delphi FP10455, SMP PR251 all 1999-2005), so the fitment is right. Walker publishes no pressure figure. NB in-tank spec from
secondhand sources: 53-61 psi (forum.miata.net), "constant 60psi" (5xracing). AMP's 306 cc implies about 58 psi. So the
regulator is probably stock-pressure, which makes low pressure less likely, but not ruled out (a $16 aftermarket copy, possibly weak). **A gauge reading decides:** 55-61 psi -> the shortfall is altitude (+ heat soak),
fix with one global altitude correction (baro curve or VE scale); 40-50 psi -> regulator, replace with genuine Mazda or
set the injector size to the measured pressure.

## Permanent fuel pressure gauge (parts, 11-29; the owner: mechanical gauge under the hood, not wired to the ECU)

- Inline tap: Precision Raceworks "Fuel Line NPT Tap", 5/16" quick disconnect, 1/8" NPT port, between the factory
  feed line and the rail inlet. The NB feed is 5/16" (Flyin' Miata's NB line tool is for 5/16" hose); measure first.
- Gauge: Aeromotive #15633, 0-100 psi, 1.5", liquid-filled, 1/8" NPT male (or DeatschWerks 601GL, AutoMeter 2180).
- 1/8" NPT 90 deg brass street elbow so the back-mount gauge faces up. Fuel-resistant PTFE tape on NPT threads only.
- Install: relieve pressure (pump fuse or relay out, run until it stalls), battery off, extinguisher nearby; support the
  line so the gauge doesn't lever on the quick-connect; prime and check for leaks before starting.
- Read: key-on prime, warm idle, quick blip. Expect steady 53-61 psi.

## Cam sensor (11-30)

Location (corrected; an earlier chat reply said exhaust side): top of the intake-side valve cover at the rear, reading
the rear of the intake cam, one 10 mm bolt, Hall effect (Haltech NB2 knowledge base; MX-5 Miata Forum). The owner ordered
Beck/Arnley 180-0441 (AutoZone, arriving Tuesday), listed for 1999-2005 Miata 1.8L and cross-referenced to Mazda
BP4W-18-230 (retailer and parts-catalog listings, not Mazda's own catalog). Plan: before the swap, inspect the connector,
do the wiggle test and record 1-2 composite-logger cranks on the old sensor (baseline); swap (oil the O-ring, snug the
bolt); record 3 composite-logger cranks; then watch "Lost sync count" over several cold and warm starts (it went up on
6 of about 89 logs before).

**12-01: The owner installed the new cam sensor (Beck/Arnley 180-0441).** Next: 3 composite-logger cranks + datalogs with the
tune unchanged (one variable at a time), wiggle test at idle, then Lost sync count over several days of cold and warm
starts. No tune change and no driving until the sync result is in.

**12-01 sensor test, 3 starts (15:43 CLT 59°F, 15:46 80°F, 15:48 92°F): Lost sync count 0 on all three.** Cranking
0.80-0.93 s at 143-172 rpm. No composite-logger files were saved. Keep watching Lost sync count for a week of starts.
The car's CurrentTune.msq (12-01 15:48) = the build through step 13 (steps 12-13 loaded, step 14 dashpot not loaded),
not the restart tune.

## What went wrong in how we worked

1. We tuned symptoms (idle VE, ASE, dashpot, VE +10 %) before checking the fuel system after the pump swap.
2. Long stationary idles heat-soaked the intake and produced misleading data.
3. A tune was driven before confirming it was loaded (12:26 ran the old VE; the 12:32 dashpot was never confirmed).
4. The test suites prove the file does what was intended, not that the car runs right.

## Plan before the next start (in order, nothing skipped)

1. **Fuel pressure** (no driving). Put a gauge on the fuel feed to the rail (a T-fitting; the NB2 rail has no test
   port). Record key-on prime, idle, and a quick blip. Note the pump model and confirm the hanger kept its regulator.
   Expect about 58 psi if the system is stock-equivalent.
2. **Sync.** Look up codes 31/32 in the AMP 1.6.1 manual. Reseat and inspect the crank and cam sensor connectors.
   Route the sensor wiring away from the coils. Capture 3 cranks with the composite logger.
3. **Leaks.** Smoke test, or a careful spray test, around the intake and anything disturbed during the ECU move.
4. **Load the restart tune** (`tunes/Restart_AMPbase_2026-11-29.msq`). Burn, key off and on, then confirm it took by
   reading two values in TunerStudio: trigger offset 10, dashpot adder 3.1.
5. **One global fuel correction, from the fuel-pressure result:**
   - Pressure low: fix the hardware (preferred), or set the injector size and required fuel for the measured
     pressure, flow = 265 × sqrt(P / 43.5 psi).
   - Pressure correct: an altitude correction, either the baro correction curve at 80-82 kPa or a uniform VE scale,
     sized from a cool-engine steady drive.
6. **Then VE cells** from steady, cool-engine drives (`veweighted.py`, `pullcheck.py`).
7. **Then idle:** set the closed-loop initial-value table to the logged steady duties. DIYAutoTune's MS3Pro idle
   guide: needing more than about 5 % dashpot means the initial-value table needs revisiting.
8. **Test discipline:** no long idles before a drive test. Log from key-on, wait 30 s, and check in each log that the
   intended tune is the one running.

## Sources

- MegaSquirtPNP Pro base map index (MSPNPP-MM0105): https://www.megasquirtpnp.com/mspnpp_maps.php
- DIYAutoTune MS3Pro closed-loop idle (PWM): https://www.diyautotune.com/support/closed-loop-idle-pwm/
- MSEXTRA forum, high-altitude tuning: https://www.msextra.com/forums/viewtopic.php?t=63676
- MSEXTRA forum, tuning at altitude: https://www.msextra.com/forums/viewtopic.php?t=47975
- Radium NB fuel pressure regulator kit (factory regulator in the pump hanger): https://radiumauto.com/products/fpr-kit-99-05-mazda-mx-5
- Forum discussion of exhaust back pressure and VE at altitude: https://forums.hybridz.org/topic/69389-barometric-compensation-strategies
