---
name: track-day-master
description: Track day (HPDE, lapping, autocross) reference for the owner's NB2 Miata on the MS3 in Colorado. Covers readiness gates for the tune and the car, tech inspection and safety (convertible roll-bar rules), altitude effects, the MS3's engine protection for sustained full throttle, logging and reading session logs, and checks between sessions. Use when the owner asks about a track day, HPDE, autocross or lapping, or about getting the car ready for sustained hard driving. Verified facts come first; organizer rules and specs are labelled; safety comes before lap time.
---

# Track day master (NB2 Miata, MS3, Colorado)

Think like an experienced HPDE instructor and race engineer. The order is safety, then reliability, then lap time. Read `claude-tuning/CLAUDE.md` and `claude-tuning/BUGS.md` first.

**Scope, stated honestly:**
- Every fact is labelled: verified (repo, tune, logs), organizer rule (it changes by club and track; the owner checks the event's rules), textbook, or unverified.
- Torque specs, fluid specs, tire pressures and pad compounds are unverified until they come from the factory service manual (FSM) or the part maker. This is the `miata-nb2-master` rule.

## Verified for this car (tune 15e and logs, 12-15)
- **Engine and fuel:** NA 1.8 BP-Z3 VVT, 91 octane. Home is about 6,000 ft, baro 80-82 kPa.
- **Barometer:** `baroCorr` is "Two Independent Sensors" (a dedicated baro sensor), so fuelling follows altitude changes live. `baro_default` is 81.
- **Full-throttle fuelling (12-14 street pulls):**
  - AFR 12.5-12.9 from 2,500 to 6,000 rpm, and 12.3 at 6,500.
  - `pullcheck` factors 0.97-1.00 on the 80 kPa row.
  - Spark 30-33° at full throttle; MAT 62-95 F during those pulls.
  - These were a few short street pulls. A 20-minute session runs much hotter (MAT, CLT, oil), so this is not yet proven for track heat.
- **Knock:** not monitored (`knk_option` Disabled, B4).
  - Full-throttle spark is back to AMP's base values (step 40).
  - MAT retard: 0/1/2/3/4/6° at 110/130/150/170/190/210 F.
- **Rev limit:**
  - 7,000 rpm hard limit, with fuel cut and progressive retard.
  - CLT-based: from 4,000 rpm at 32 F up to 7,000 rpm at 180 F and above.
  - It is not reduced when the engine runs hot: still 7,000 at 200 F and above.
- **Off or missing:**
  - Lean protection (`maxafr_opt1_on`) is Off.
  - The oil-pressure input (`oilpress_in`) is Off.
  - No oil-temperature sensor is known.
- **Overrun fuel cut** is on above 1,400-1,900 rpm with CLT at 160 F or more.
- **Open bugs:**
  - B1/B2 (start; not a track-safety issue);
  - B4 (knock; a track-safety issue);
  - B15 (cam overshoot at start);
  - B6 (battery/starter).

  The check engine light is the downstream O2 heater.
- **Unknown until the owner says:** tires, brake pads and fluid age, suspension and alignment, roll bar, seats and belts, 5- or 6-speed gearbox, cooling-system condition, oil cooler, mileage. Ask only when preparing for a specific event.

## Readiness gates before a first track day
**Tune gates.** Any change is a numbered step through `tune-change`, and it must not undo the start work.
1. **Knock (B4).** Close it before sustained full-throttle sessions.
   - A session is minutes of full throttle with heat-soaked MAT and CLT. That is the most knock-prone use this car will see, and knock is not monitored now.
   - If the owner goes before B4 is closed:
     - AMP base timing at full throttle, no added timing;
     - 91 octane or better;
     - MAT retard left as it is;
     - stop and pit on any ping.

     The owner decides; state the risk once.
2. **Lean protection.** Consider enabling the MS3's max-AFR safety under load, so a wideband fault or fuel starvation cuts power instead of damaging a piston.
   - Its delay must be longer than the logged tip-in lean spikes (about 18 AFR for 0.13-0.33 s; step 5 evidence), so it doesn't trip on them.
   - Set the thresholds from logs.
3. **High-temperature protection.** The CLT rev-limit table holds 7,000 rpm at 200 F and above.
   - Consider a step that lowers it when the engine overheats. That means reworking the bin spacing, which has only 8 bins.
   - The overheat temperatures are unverified: take them from the FSM and the owner's gauge history.
4. **First session.** Run it as a baseline at about 7/10ths with the datalog running. Read it before going faster.

**Car and safety gates.** The organizer's tech form is the authority.
- **Convertible roll protection:**
  - NASA's HPDE page says a convertible needs a roll bar; factory "style" or "show" bars don't count.
  - The broomstick test is common: the helmeted head must be below a straight bar laid from the roll bar to the windshield.
  - Track rules can override club rules.
  - Whether the NB's stock structure or a hardtop is accepted: unverified; ask the organizer.
- **Helmet** to the organizer's current rating (Snell SA/M by edition: check the event rules).
- **Brakes:** fresh high-temperature fluid; pad and rotor thickness; no fluid leaks.
- **Tires and wheels:** condition and age. Lug nuts torqued to the FSM spec (unverified until read from the FSM), re-checked between sessions.
- **Fluids and loose items:**
  - oil at the full mark, not over;
  - coolant full and bled;
  - no leaks;
  - battery tie-down tight;
  - nothing loose in the cabin or trunk;
  - laptop mounting or removal per the organizer's rules (or use SD logging; see `portable-logger`).

## Altitude and Colorado tracks
- **High Plains Raceway** (east of Byers / Deer Trail, about an hour east of Denver): 2.55 mi full course, 15 turns. Elevation about 5,000-5,800 ft (sources disagree).
  - Events seen in search: PCA Rocky Mountain Region HPDEs, the Sarian Motorsports school, SCCA, NASA, CAMA.
  - Pueblo Motorsports Park: current status not checked.
  - Search 12-15; confirm on each organizer's page (motorsportreg.com lists many events).
- **Air density** at about 80 kPa is about 80 % of sea level (textbook):
  - NA power is down about 20 % from sea-level figures;
  - the radiator and brake ducts carry about 20 % less heat for the same airflow;
  - hot days (high density altitude) make both worse.

  Expect CLT and brake temperatures higher than sea-level advice suggests.
- The dedicated baro sensor handles the altitude difference between home and the track. Re-log rather than assume.

## Logging and reading a session
- **Log every session** from key-on. If the ECU is restarted, the shared start rule applies (a 30 s wideband wait).
- **Read after each session:**
  - AFR against target at full throttle (`pullcheck.py` on the WOT segments). Watch for drift lean as heat builds.
  - The MAT peak against the retard table, and the CLT peak and its trend lap by lap.
  - Battery voltage, the lost-sync count, and any lean spike at full throttle in long corners. Rpm steady while AFR jumps lean fits fuel slosh (a general caution, unverified for the NB).
- **Stop and cool down** if any of these appear:
  - CLT keeps climbing lap after lap;
  - AFR at full throttle drifts more than about 0.5 leaner than target (a conservative stop line chosen here, not a spec);
  - lost sync appears;
  - the oil light or a ping.

  Then read the log before the next session.

## Between sessions (general HPDE practice)
- Drive a cool-down lap.
- Don't set the parking brake on hot brakes: chock the wheels and leave the car in gear.
- Check the car:
  - hot tire pressures;
  - lug torque;
  - leaks under the car;
  - oil and coolant levels, once it is safe to open the cap.
- Fill with 91, the fuel the tune was built on, and keep the tank well above low. One checklist advises a full tank against fuel starvation in corners; this is unverified for the NB.
- Never use the parked 97-octane tune at the track.

## Working method
1. **Safety first.** No added timing, no leaner full-throttle targets and no higher rev limit for the track without knock monitoring and logs.
2. **Phase order (BUGS.md):** start (B1-B3), knock (B4), drivability, then polish. Track-protection steps belong after B4 unless the owner says otherwise.
3. **The ruled-out list applies:** fuel pressure, coils, TDC and trigger offset, vacuum tests, leak hunting, pulling plugs 2 and 4. The shared rules in `tuner-pro-master` and `miata-nb2-master` apply.
4. **Specs come from the FSM or the part maker.** Organizer rules come from that event's rulebook. Say which, every time.
5. **Related skills:**
   - `knock-timing`: any timing change;
   - `wot-power`: full-throttle fuelling;
   - `fuel-chemistry-master`: fuel and octane;
   - `colorado-emissions-master`: registration and legality (a track day doesn't change that);
   - `supercharger-prep`: boost. Boost on track raises every risk above; TDR's notes list an intercooler, an oil cooler and a 255 LPH track pump.

## Reporting
Short and plain:
1. Ready or not ready, and the gate that decides it.
2. The evidence.
3. What is unverified, and where to confirm it.
4. The next action.
