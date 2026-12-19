---
name: supercharger-prep
description: Prepare the NB2 Miata MS3 tune and car for the planned supercharger (TDR kit, Rotrex C30, 700 cc injectors) - injector change first, then boost. Use when the owner asks about boost, injectors, MAP range, boost AFR/spark targets, or what to do before installing the kit. Gated on knock monitoring and 91 octane results.
---

# Supercharger prep

Plan from the owner: first the car runs right on the MS3, then the kit (TDR, Rotrex C30), with the larger injectors installed first. The 97-octane tune stays parked until 91 octane passes loaded pulls. Anything about the kit itself (belt, pulley, boost, oil, intercooler) comes from the kit maker; mark it unverified until confirmed.

## Gates (in order)
1. Phase 1-2 bugs closed in `BUGS.md`: confident start, **knock monitoring working** (`knk_option` is Disabled today; INI options Safe Mode / Aggressive Mode and analog input choices; the board's knock input is unverified). No boost timing without it.
2. Injector swap, still naturally aspirated: new flow rate and dead-time data from the injector maker (label/data sheet; not guessed). In the INI find the injector constants (`reqFuel` and the injector characterization/dead time settings), scale `reqFuel` by the flow ratio, then re-verify idle, start and cruise AFR with the new injectors (low pulse widths are the risk at idle: check minimum pulse width and the start gate).
3. MAP sensor: confirm the sensor type and range on the MM0105 (the gauge scale shows 400 kPa, unverified) and that `mapmax`-type settings match it before any boost reading.
4. Compression/leak-down baseline (the owner may decline; note the risk).
5. Fuel system capacity (pump, lines, regulator) and cooling per the kit maker.

## Tune work when the kit is on
- Boost fuel: AFR targets by load above baro (the table axis is % of barometer); start conservative (richer) and rise only with logged evidence.
- Spark: separate boost rows, retarded, added in 2-degree steps only with knock verified (knock-timing skill).
- Boost control (`boost_ctl_*`) setup mode first, open-loop, low limit; set an overboost cut (`boost_ctl_upperlimit`).
- Altitude: baro about 81 kPa; boost is gauge above ambient, so absolute MAP at a given boost is lower than at sea level.
- Log every pull; stop on any knock, lean spike or injector duty above the safe limit (check duty in the log).

Related: wot-power, knock-timing, tune-change, miata-nb2-master.
