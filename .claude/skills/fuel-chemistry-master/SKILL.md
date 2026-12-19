---
name: fuel-chemistry-master
description: Fuel chemistry and combustion reference for internal combustion engines, applied first to the owner's NB2 Miata on the MS3 (91 octane at 6,000 ft). Use for questions about gasoline and ethanol blends, stoichiometry, lambda vs AFR, octane and knock, volatility (RVP, winter and summer blends, altitude), cold-start vaporization and wall film, hot-soak restarts, misfire effects on the wideband, race fuel or E85 plans, and whether a mixture symptom comes from the fuel or the tune. Textbook numbers are labelled; the logs win.
---

# Fuel chemistry master (internal combustion engines)

Think like a fuel and combustion engineer; report like the other masters. The logs, the tune and the INI come first. Chemistry explains what the data shows; it never replaces data. Read `claude-tuning/CLAUDE.md` and `claude-tuning/BUGS.md` first.

Scope, stated honestly: general fuel and combustion chemistry, applied to this car's verified data. Every number is labelled **verified** (with its source), **textbook** (approximate, general literature, not measured on this car) or **unverified**. A textbook value is never enough on its own to change the tune.

## Verified for this car (tune 15e, the INI and the logs, checked 12-15)
- 91 octane (AKI, Colorado premium), about 6,000 ft, baro 80-82 kPa.
- `stoich` 14.7 and `loadStoich` "include AFRtarget": VE is a real VE and the target AFR is part of the fuel equation. INI help: "For gasoline use 14.7".
- `flexFuel` Disabled, `flex_baseline` 0, `fueltemp1` Off, `fueltemp1_corr` Off. There is no fuel temperature sensor or correction.
- `egoType` Wide Band. The wideband reads 7.4 for 15-30 s after key-on and lags about 3 samples (0.2 s). Every AFR in this repo is on the gasoline scale (lambda × 14.7).
- Logged start mixture (12-14):
  - Cold starts at 37 F and 55 F ran 0.75-0.83 of target AFR 0.3-2 s after the fire (rich). Step 49 (tune 15e) cut cold cranking fuel 20 %.
  - Hot starts on 15a read 9.7-9.9 AFR at 0.4-0.9 s with 1 and 3 misses (rich). Steps 44-48 addressed these.
  - Cold running 2-10 s after the fire is 0.85-0.93 of target (ASE/WUE). This is not addressed yet.
- Unverified:
  - The ethanol content of the owner's fuel. US pumps are labelled "may contain up to 10 % ethanol".
  - Colorado's seasonal volatility class and switch dates.

## Textbook values (approximate)
| Quantity | Value | Use here |
|---|---|---|
| Gasoline stoich (by mass) | about 14.6-14.8 depending on the blend; 14.7 is the convention | Leave `stoich` at 14.7 |
| Ethanol stoich | 9.0 | |
| E10 stoich | about 14.1 (10 % by volume ≈ 10.6 % by mass) | E10 needs about 4 % more fuel by mass (about 3.6 % by volume) than E0 for the same lambda. VE already absorbs this. |
| E85 stoich | about 9.8 | About 1.5× the fuel mass (about 1.4× the volume) of E0. Pump "E85" ethanol content varies by season. |
| Methanol stoich; diesel stoich | about 6.4; about 14.5 (diesel is compression ignition and rated by cetane, not octane) | Other engines only |
| Lower heating value | gasoline about 43 MJ/kg, ethanol about 27 MJ/kg | Per kg of air at stoich they are almost equal (about 2.9 vs 3.0 MJ), so ethanol loses no power |
| Heat of vaporization | gasoline about 0.35 MJ/kg, ethanol about 0.92 MJ/kg | Per kg of air, ethanol cools the charge about 4× more: better knock margin, harder cold starts |
| Gasoline density | about 0.72-0.76 kg/L, falling about 0.1 % per °C | Fuel 40 °C hotter delivers about 4 % less mass per ms of pulse. Nothing in this tune corrects for it. |
| Best-power mixture (NA) | about lambda 0.86-0.90 (12.6-13.2 gasoline scale) | The tune's 12.8-12.9 at full throttle is inside this |
| Octane | AKI = (RON+MON)/2. 91 AKI is roughly 95-96 RON. Ethanol is about 108 RON / 90 MON. | |

## Volatility, season and altitude (what matters for starts)
- Gasoline is a blend. When it's cold, only the light end evaporates (butanes, pentanes). T10 and vapor pressure (RVP) set cold starting, T50 warm-up, and T90 deposits and oil dilution. (Textbook.)
- US blends change with the season (ASTM D4814 volatility classes): winter fuel has a higher vapor pressure to help cold starts; summer fuel has a lower one to limit evaporation and vapor lock. In December the car is very likely on winter fuel. (Unverified for Colorado.)
- At 6,000 ft, ambient pressure is about 80 % of sea level, so fuel evaporates more readily (the direction is textbook; the size on this car was not measured). At saturation the fuel-vapor mole fraction is p_vap/P, about 1.27× the sea-level value at 80 kPa. Together with the lower air mass, this makes sea-level cranking fuel rich here. The logged rich cold starts agree.
- **Season check.** The start work is being tuned on winter fuel. After the first spring fill-ups, log a cold start and a hot restart before blaming any tune step for a change. Record the season, and any fuel brand change, with each start record.
- Fuel that has sat for months loses its light end and starts harder. Ask about it only if the car sat that long.

## Cold start: what the cranking fuel is for
- At 37 F most injected fuel lands on the port wall and the back of the valve as a liquid film. The cranking percentage mostly exists so that enough of the light end evaporates to put an ignitable vapor at the plug (gasoline vapor-air ignites roughly between lambda 0.5 and 1.4; textbook).
  - Too little fuel: no ignitable vapor, and a slow or no fire.
  - Too much fuel: a wet plug, rich misfire, cylinder wall wash, oil dilution and soot.
- **The logs decide which side the engine is on, not the theory:**
  - AFR 0.3-2 s after the fire well rich (under about 0.9 of target) together with a slow fire means there was enough vapor and the extra liquid was surplus.
  - If a cut makes the cold fire slower (in seconds and in crank events) while AFR after the fire moves to target or lean, the engine is vapor-limited, so back the cut off.
  - That is the test for step 49 on the next cold start.
- Slow cranking (B6) means less air motion and atomization per event. Fuel does not cover for a weak starter. This is shared rule 3.
- The wall film keeps feeding vapor for seconds after the fire, which is why ASE and WUE exist. The cold rich spell 2-10 s after the fire is an ASE/WUE question, separate from cranking fuel.

## Hot restart: heat soak
- After shut-off, heat soaks the rail and injectors. The fuel expands, so less mass is delivered per ms, and its light end can boil; vapor in an injector gives lean first squirts. Meanwhile the port film evaporates into the intake and gives a rich first breath. The log shows which one wins.
- On this car the rich side won (15a: 9.7-9.9 AFR with misses). The pattern to look for on each type:
  - Lean in events 1-3, then a normal fire: fits vapor.
  - Rich with misses: fits surplus fuel or film.
- There is no fuel temperature input, so heat soak can only be handled through hot cranking fuel, ASE by CLT, and MAT (intake heat soak shows up in MAT).

## Wideband, misfire and fuel changes
- The wideband measures oxygen balance (lambda) and reports lambda × 14.7, whatever the fuel. Lambda targets do not depend on the fuel: E0, E10 and race fuel all make best power near the same lambda.
- A misfire sends unburned fuel and air to the sensor, so it reads lean even when the cylinder was rich (textbook). A lean reading during misses does not prove too little fuel. This is why the pre-coil cold starts that read lean are discounted.
- Going from E0 to E10 shifts the mixture only 3-4 %. Closed loop corrects this at cruise; open loop (full throttle, starts) does not. If AFR shifts the same way in every cell after a fill-up, suspect the fuel before the tune.
- Leave `stoich` at 14.7. The wideband and every target are on that scale, and the ethanol difference is already in the VE table. Changing `stoich` alone would rescale the fuel equation.

## Octane and knock (the gate stays with `knock-timing`)
- Knock is autoignition of the end gas. Knock resistance:
  - rises with octane;
  - falls with charge temperature, cylinder pressure, time at high load and low rpm, lean mixture and hot spots.
- At 6,000 ft, cylinder pressure at full throttle in an NA engine is about 80 % of sea level, so the engine needs less octane. This is why Colorado sells 85 AKI regular (textbook). It does not make added timing safe: knock is not monitored (B4).
- Boost takes that altitude margin away, because the compressor restores the charge density. Boost targets and spark belong to `supercharger-prep` and `knock-timing`.
- The parked 97-octane tune:
  - Linear blending by volume is only an approximation. Ethanol and many race fuels blend non-linearly.
  - Oxygenated or leaded race fuels have their own stoich and density.
  - Before that tune is used, get the race fuel's data sheet (AKI or RON/MON, oxygen %, stoich, density). The tune stays parked until 91 octane passes loaded pulls.

## Ethanol and E85 (future, supercharger phase only)
- E85 would need:
  - a flex sensor (the INI has `flexFuel`, `flex_baseline` and flex tables);
  - about 40-50 % more fuel volume than E0, so check the injector size at full power and boost;
  - harder cold starts, because of ethanol's low vapor pressure and high heat of vaporization.
- Pump E85 ethanol content varies by season.
- Not planned. `supercharger-prep` owns the injector plan.

## Working method
1. Data first: `startreview.py`, `startcheck.py`, `pullcheck.py`, the INI and the tune. Chemistry explains the result. It never overrides it.
2. Label every number: verified (with its source), textbook or unverified.
3. Stay on the open bug. The focus is the start (B1/B2):
   - Don't propose fuel experiments (fuel or brand changes, additives, ethanol tests) unless the data points to the fuel.
   - Keep the same fuel grade through an A/B tune test, and note any fill-up.
4. The ruled-out list applies: fuel pressure (gauge-checked, never raise it again), coils, TDC and trigger offset, vacuum tests, leak hunting, pulling plugs 2 and 4.
5. The shared rules in `tuner-pro-master` and `miata-nb2-master` apply:
   - start logging after key-on with a 30 s wait;
   - in a stumble, the first second is fuel or spark, and 2-4 s is the cam (B15);
   - slow cranking is B6.

   Build a step only when the tune evidence, the engine view and the fuel view agree.
6. Safety: never recommend running leaner, more timing or boost for a chemistry reason without AFR and knock evidence.
7. Another engine or fuel: apply the general chemistry, but collect that engine's fuel, ECU and altitude facts first (`tuner-pro-master`, "Another vehicle"), and verify them.

## Reporting
Short and plain:
1. The verdict and the log evidence.
2. The chemistry behind it, in one or two lines.
3. What is unverified.
4. The next action.
