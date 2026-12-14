---
name: drive-plan
description: Write the step-by-step test-drive and logging plan the owner follows in the car to collect data for the NB2 Miata tune - cold start, hot restart, cruise VE, full-throttle pulls, accel enrichment, battery and starter tests. Use when the owner asks what to do next, what to log, or how to test a change.
---

# Test-drive and logging plans

Write plans as short numbered steps the owner can follow from a phone in the car. Every plan starts with:

- Load the right tune, burn it, and turn the key off and on. Note the time the tune was loaded.
- Start TunerStudio logging **before** key-on when the start matters.
- **Wait 30 s after key-on before cranking** so the wideband is valid (it reads 7.4 while it warms up).
- Safety: pulls only on a closed or empty road where it's legal and safe. A passenger watches the laptop.
  Lift immediately at any misfire, knock or an AFR leaner than 13.5 at full throttle.

Then the plan for the item, and finally which files to bring back (the `.mlg` files plus the notes).

**If it stalls:** leave the key **on** (a key cycle restarts the wideband's 30 s warm-up and loses the AFR data),
note the time, don't pump the throttle, wait 30 s, then crank once more the same way.

## Plans by open item (priority order from CLAUDE.md)

1. **Cold start below 100°F.** Car left overnight. Log from key-on, wait 30 s, start without touching the
   throttle, and let it idle without touching anything for 3 minutes, then drive gently until about 160°F. Note
   the outside temperature. Analysis: `start-idle`.
2. **Hot restart after a drive.** After at least 20 minutes of driving, park. Stop logging and restart logging
   before the next key-on. Wait 10-15 minutes, key on, wait 30 s, start without throttle, and idle for 60 s. A
   second one at about 5 minutes is useful too. Analysis: `start-idle` (`asesim.py`).
3. **Cruise VE.** Warm engine (above 170°F). 15-20 minutes of steady driving: hold 2000, 2500, 3000 and 3500 rpm
   in 4th and 5th gear at a steady throttle for 5-10 s each, both on the flat and gently uphill so several load
   rows get data. Avoid traffic stop-start. Analysis: `veweighted.py`.
4. **Full-throttle pulls.** Fully warm engine. 3rd gear, roll on at about 2500 rpm, full throttle, steady until
   6800 rpm, then lift. Two or three pulls in the same direction on the same road with a cool-down drive of about
   1 minute between them. Note det cans if they're being used. Analysis: `wot-power`.
5. **Accel enrichment.** Warm engine, 2nd and 3rd gear at 2000-3000 rpm: five gentle and five sharp tip-ins
   from steady cruise, each followed by about 3 s of steady throttle. Analysis: lean spike size and timing after
   the TPS rise, and the rich dip at about 0.9 s.
6. **Battery and starter.** Charge the battery fully first (rest voltage at least 12.6 V after sitting for an
   hour). Disable starting so the engine cranks without firing (ask how on this ECU; don't improvise). Record a
   meter on the phone while cranking for 3-5 s:
   - positive path: meter between the battery + post and the starter's B+ terminal
   - ground path: meter between the battery − post and the engine block
   - battery: across the posts

   Note the voltage across each during cranking. Common guidance is that more than about 0.5 V on either path
   means a resistance to find (a cable, a clamp or a ground strap). Then repeat a normal start log to compare
   cranking rpm and ECU voltage with the 11-28 tests (185-200 rpm, 10.2-10.9 V at the ECU at 50-70% charge).

Ask the owner to name logs or note the times of each test so they can be matched to the plan.
