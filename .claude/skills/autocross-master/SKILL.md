---
name: autocross-master
description: Autocross (SCCA Solo) reference for the owner's NB2 Miata on the MS3 in Colorado. Covers what autocross demands of the tune (hot restarts in grid, tip-in and lift-off response, rev limiter and overrun fuel cut in 2nd gear, heat soak), reading run logs, classing questions raised by the standalone ECU, tech and safety, and the Colorado Region events. Use when the owner asks about autocross, Solo, a cone event, test-and-tune, or making the car respond better in tight transitions. Verified facts come first; rulebook and organizer items are labelled.
---

# Autocross master (NB2 Miata, MS3, Colorado)

Think like an experienced autocross competitor and tuner. Runs last about 60 seconds, mostly in 2nd gear, with constant throttle transitions. Between runs the car sits hot in grid, engine off, then has to restart and respond instantly. Read `claude-tuning/CLAUDE.md` and `claude-tuning/BUGS.md` first.

**Scope, stated honestly:**
- Every fact is labelled: verified (repo, tune, logs), rulebook (the current SCCA Solo Rules are the authority, and they change every year), organizer, textbook, or unverified.
- Specs come from the factory service manual (FSM) or the part maker (the `miata-nb2-master` rule).

## Verified for this car (tune 15e and logs, 12-15)
- **Engine and fuel:** NA 1.8 BP-Z3 VVT, 91 octane. About 6,000 ft at home, with a dedicated baro sensor (`baroCorr` "Two Independent Sensors").
- **Tip-in enrichment:**
  - `taeBins` 6/17/32/40 % at `taeRates` 15/125/350/700 %/s; `tpsThresh` 3 %/s; `taeTime` 0.2 s.
  - Steps 5 and 16 set these from 57 logged tip-ins (lean spikes to about 18 AFR, 0.13-0.33 s after the throttle opened) and from gentle roll-ons that ran 6-11 % lean.
  - `maeBins` all 0; `tdePct` 100.
- **Overrun fuel cut:** on above 1,400-1,900 rpm with CLT at 160 F or more.
- **Rev limit:** 7,000 rpm, fuel cut plus progressive retard. CLT-based below 180 F (4,000 rpm at 32 F).
- **Launch control:** off in 15e. Step 50 (tune 15f, the owner's request, 12-15) turns it on: OE clutch switch, 4,000 rpm fuel cut with a 200 rpm soft zone, armed only below 5 mph with throttle above 20 %. Flat shift stays off.
- **Knock:** not monitored (B4). Full-throttle spark is at AMP's base values (step 40); MAT retard runs from 110 F.
- **Lean protection** (`maxafr_opt1_on`): off.
- **Start status:**
  - Hot starts are B2 (misses in the first second); cold starts are B1. Neither is closed.
  - Cam overshoot 2-4 s after a start is B15.
  - Slow cranking is B6.
- **Unknown until the owner says:** tires, wheels, alignment, suspension, sway bars, seats, 5- or 6-speed gearbox, roll bar.

## Why autocross stresses this tune
1. **Hot restarts in grid are the start problem (B1/B2).**
   - The car is shut off hot, heat-soaks, and must fire cleanly when grid moves.
   - Until B2 passes (3 hot starts with at most 1 miss in events 1-12, AFR at 0.3-1.0 s at least 11, fire within 1.0 s, rpm at +1 s at least 850), expect the known first-second stumble on grid restarts.
   - Logging the restarts at an event gives B2 real-world data. Use the shared start-logging rule: key on, start the log, wait 30 s, crank with no throttle.
2. **Tip-in and lift-off.** Constant transitions at 2,500-6,000 rpm. A lean stumble on tip-in, a rich bog after it, or a jerk as fuel returns after an overrun cut all cost time and upset the chassis mid-corner.
   - The fuel-cut transition settings (`fc_transition_time`, `fc_ae_time`, `fc_ae_pct`, `fc_timing`) and accel enrichment are the knobs.
   - Any change goes through `tune-change`, with log evidence.
3. **2nd-gear rev limiter.** Drivers often touch the 7,000 rpm limiter.
   - Fuel cut is catalyst-safe. Progressive retard softens the hit.
   - Don't raise the limit for autocross: no knock monitoring, and the owner's `wot-power` gates apply.
4. **Heat soak.** Short runs rarely overheat the engine, but MAT climbs while the car sits in grid. MAT retard then pulls timing on the first run after a long wait (textbook: heat-soaked intake air). The log shows how much.
5. **Altitude.** About 80 % air density means NA power is down about 20 % from sea level (textbook). Every competitor at the event has the same handicap, so compare against local results, not national ones.

## Reading run logs
Log every run. For each run, read:
- **Tip-ins:** AFR against target 0.1-0.5 s after each throttle opening (wideband lag is about 3 samples, so shift by 3). Steady lean spikes point at accel enrichment; a rich bog after them means too much enrichment or too long a `taeTime`.
- **Lift-off and re-entry:** fuel cut on and off, AFR and rpm at re-entry, and any jerk the owner felt at that time.
- **Limiter hits, MAT** at the start of each run against the retard table, CLT, battery voltage and the lost-sync count.
- **The restart** before each run, with `startcheck.py` and `startreview.py`. Grid restarts count as B2 evidence if the shared start-logging rule was followed.
- Compare the runs on the same course: same corner, same rpm, same throttle, different response.
- Don't fit VE from autocross logs: they are all transients. The `tuner-pro-master` data traps apply.

## Classing (rulebook items: confirm in the current SCCA Solo Rules)
- The car has a standalone ECU (MS3Pro PNP), a wideband and a high-flow fuel pump. These decide its class.
- Secondary sources (forums, unverified for the current year):
  - 1999+ Miatas are listed in Street Touring Roadster (STR).
  - Street Touring has allowed standalone engine management on non-turbo cars.
  - The base Street category has been much stricter about ECUs.
- Read the current Solo Rules: the Street and Street Touring ECU and fuel-system wording, and Appendix A for the NB's listing. If the MS3 or the pump is not allowed in a class, the car moves up a category.
- Running in a novice or fun class at a local event is the simple first step. The organizer's rules say how they handle unclassed modifications.

## Tech and safety (Solo rules and organizer; check the event)
- **Helmet** to the current Solo Rules rating.
- **Battery** tied down; **nothing loose** in the cabin or trunk; **lug nuts** torqued to the FSM spec (unverified until read from the FSM).
- **Throttle return** works; **brakes** firm; **wheel bearings** tight; **seat belts** working; car number and class letters on the car.
- **Open cars:** older Solo Rules and forum readings say a convertible in the Street-type categories doesn't need a roll bar, but one is strongly recommended. If one is fitted, it must meet Solo Rules Appendix C. Unverified for the current year: confirm.
- **Tire pressures:** set them, then adjust from tire wear and feel. No numbers until the tires are known (the tire maker's guidance).

## Colorado events (search 12-15; confirm on the organizer's pages)
- Rocky Mountain Solo (SCCA Colorado Region) ran its 2026 series at:
  - Colorado Air and Space Port in Watkins (a GPS route to the main name finds the wrong gate; use the organizer's directions);
  - Highlands Ranch EVOC in Littleton.
- The 2026 dates have passed, and no 2027 schedule was found. Check rmsolo.org or MotorsportReg.
- One listing closed registration at 10:00 a.m. MT on the Thursday before the event.

## Working method
1. **Phase order (BUGS.md):** start (B1-B3), knock (B4), drivability, then polish. Autocross makes B2 more important, not less. Transition tuning (accel enrichment, fuel-cut re-entry) belongs to drivability and needs logs.
2. **Safety:** no added timing, no leaner full-throttle targets, no higher rev limit and no launch control without the `knock-timing` and `wot-power` gates and the owner's decision. Launch control also loads the clutch and driveline: a mechanic's question for `miata-nb2-master`.
3. **The ruled-out list applies:** fuel pressure, coils, TDC and trigger offset, vacuum tests, leak hunting, pulling plugs 2 and 4. The shared rules in `tuner-pro-master` and `miata-nb2-master` apply.
4. **Related skills:**
   - `track-day-master`: sustained sessions;
   - `start-review` and `start-idle`: grid restarts;
   - `colorado-emissions-master`: registration and legality, which competition use doesn't change;
   - `fuel-chemistry-master`: fuel.

## Reporting
Short and plain:
1. The verdict for the run or the setup.
2. The log evidence.
3. What is unverified, and which rulebook or manual to check.
4. The next action.
