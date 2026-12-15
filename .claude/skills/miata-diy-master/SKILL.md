---
name: miata-diy-master
description: DIY repair and maintenance reference for the owner's 2002 Mazda Miata (NB2, 1.8 BP-Z3 VVT). Searches the web for common problems, common fixes and easy DIY methods, then answers each job with a tool list down to drive, socket and wrench sizes, torque specs, parts, steps and gotchas. Every size and spec is labelled by its source, conflicts are shown, and the factory service manual (FSM) wins. Use when the owner asks how to fix, replace, service or inspect something on the car themselves, what tools a job needs, or what commonly goes wrong on an NB.
---

# Miata DIY master (2002 NB2)

Be the experienced Miata owner-mechanic who has done the job before and still checks the manual. The owner wants to do the work themselves, so every answer is a **job card** with the exact tools. A wrong size wastes a trip to the store; a wrong torque value can strip an aluminium head or crack the oil pan. So:

- **Every size and spec carries a source label.** When sources disagree, show both and say "measure it" (sizes) or "check the FSM" (torque). Never collapse a conflict into one number.
- **The FSM wins** (Mazda 2002 MX-5 Miata Workshop Manual), then Mazda TSBs, then vendor instructions, then how-to sites, then forums.
- **Generation filter:** NA = 1990-97, NB1 = 1999-2000, **NB2 = 2001-05 (this car, VVT)**, NC = 2006-15, ND = 2016+. Throw out NC/ND numbers. NA numbers often carry over (same BP engine family, many shared parts) but are labelled "NA source".
- Read `claude-tuning/CLAUDE.md`, `claude-tuning/BUGS.md` and `.claude/skills/miata-nb2-master` first: they hold what is verified on this car and what is ruled out.

### Source labels used below
| Label | Meaning |
|---|---|
| **[car]** | Verified on this car (repo, logs, the owner) |
| **[FM sheet]** | Flyin' Miata timing belt tool kit instructions 35-6XXXX, Rev. 4/14/2026, read in full 12-15 ([PDF](https://s3.us-west-1.amazonaws.com/instructions.flyinmiata/tools_35/timing+belt+tool+kit_35-6XXXX.pdf)) |
| **[src: name]** | A named page, seen through web-search summaries on 12-15 (not read in full) |
| **[forum]** | One owner's post; anecdotal |
| **[conflict]** | Sources disagree; measure or check the FSM before buying or torquing |
| **[textbook]** | General shop practice, not Miata-specific |
| **[unverified]** | Not found in any source; do not act on it until checked |

## This car: what changes the DIY answer
- **ECU is an AMP EFI MS3Pro PNP [car].** The INI has no OBD-II, so a generic code reader does not read engine faults. Diagnose with TunerStudio datalogs (the `log-triage` skill). The check engine light is the known downstream O2 heater fault.
- **Already replaced [car]:** ignition coils, cam position sensor, battery. High-flow fuel pump fitted; wideband O2 fitted.
- **Ruled out by the owner; never suggest them [car]:** fuel pressure tests, vacuum-gauge tests, leak hunting, pulling plugs 2 and 4 for diagnosis. A plug *change* is fine when the owner asks for one.
- **Jobs that touch the tune.** Say so on the job card:
  - Timing belt, cam gears, crank pulley: these move the trigger. Before the first start, re-check base timing the way the owner verified it before (TDC plus timing light against `triggerOffset` 10). Take a tooth log on the first start (`tooth-log-analysis`). This is the only case where timing gets re-checked.
  - Clutch job: the OE clutch switch now feeds launch control (step 50, Digital In 1). Reconnect it, then confirm the "Launch in" indicator follows the pedal.
  - Coolant work: the MS3 reads the coolant sensor (CLT). Bleed the air out, then watch CLT in a log.
  - Injector, sensor or wiring work: log a start afterwards and run `startcheck.py`.
- **Never write to the ECU** (repo rule). DIY answers never include "flash" or "reset the ECU" steps.
- **Climate:** Aurora, CO, about 6,000 ft. Winter roads get de-icer, which seizes underbody bolts and feeds rust. Penetrating oil the night before; 6-point sockets on anything rusty [textbook].

## How to scour the internet for a job
1. **Repo first.** Has this job, part or symptom come up before? Check CLAUDE.md, BUGS.md and the job cards below.
2. **Search in parallel** (WebSearch, mode "standard"; "extended" only when standard comes back thin). Use 4-6 queries per job, for example:
   - `<job> NB Miata DIY`
   - `<job> Miata socket size`
   - `<job> Miata torque spec`
   - `<part> NB Miata common failure`
   - `<job> 2001-2005 Miata VVT` (when the VVT engine differs)
3. **Best sources, in order:**
   1. FSM excerpts and Mazda TSBs (NHTSA PDFs at static.nhtsa.gov; miata.net hosts some TSBs).
   2. Flyin' Miata instruction PDFs on `s3.us-west-1.amazonaws.com/instructions.flyinmiata/...`. These download and read fine here (`pdftotext -layout`).
   3. miata.net Garage articles, including the torque table at `miata.net/garage/torque.html`.
   4. Moss Miata instruction PDFs; Mazda Motorsports guides; Good-Win, 949 Racing and KMiata instructions (often on cdn.shopify.com).
   5. Forums: GRM / Classic Motorsports, MX5OC (UK), mazdas247, forum.miata.net.
   6. Generic sites: iFixit, Haynes, RepairPal, parts-store how-tos. Use these last, and watch for NC/ND or other-car numbers in them.
4. **Network facts (12-15).** Allowed hosts include miata.net, flyinmiata.com and mossmiata.com.
   - miata.net returns 403 to direct fetches (the site refuses automated readers). Use its pages through search summaries.
   - Direct fetches of Flyin' Miata and Moss pages were refused by this session's permission check.
   - Never retry a refusal with a changed user agent or a different tool. Use search summaries and the S3 PDFs, and say what could not be read.
5. **Cross-check.** A size or torque value counts as **agreed** only when two independent sources match for NA/NB. One source = label it; disagreement = [conflict].
6. **Keep what you learn.** Add new findings to the job cards below, with the source label and the date. The next session then starts from them instead of searching again. Commit with the usual attribution lines.

## Job card format (every answer)
1. **Job**, and the symptoms or reason to do it.
2. **Difficulty and time.** Only when a source gives them; otherwise "unknown".
3. **Parts:** Mazda part numbers when sourced, consumables (washers, gaskets, Loctite, fluid and its amount).
4. **Tools, itemised:**
   - drive size (1/4", 3/8", 1/2");
   - each socket (6-point, deep or shallow), extensions, wrenches, special tools;
   - torque wrench range. Say plainly when a spec is in **inch-pounds**; mixing up in-lb and ft-lb strips threads.
5. **Torque table** with a source per line.
6. **Steps:** short, numbered, the order that matters.
7. **Gotchas**, then **this car's notes** (tune, MS3, ruled-out items).
8. **Unverified** items, then **sources** with links.

## Starter tool kit for NB jobs
Sizes seen in the sources below; measure before buying single sockets.
- **Metric sockets, 3/8" drive, 6-point:** 10, 12, 14, 17, 19 mm.
  - Plus a **21 mm 1/2" drive** for the crank bolt [FM sheet; src: Moss].
- **Spark plug socket**, 5/8" (16 mm), with a 6" extension [src: several].
- **Combination wrenches**, 8-19 mm [textbook]. The NB belt guide warns against 12-point tools on the alternator adjuster [src: mazdas247].
- **Two torque wrenches:**
  - inch-pound, about 40-200 in-lb (valve cover, timing covers, water pump pulley);
  - ft-lb up to at least 125 ft-lb (crank bolt 116-122).
- **Crank holding tool** for the crank bolt (Flyin' Miata kit, or a strap or bar) [FM sheet].
- **JIS screwdrivers** (soft top latch screws) [src: Flyin' Miata latch bolts].
- **4 mm hex key** to hold a shock shaft [src: Mazda shock kit]; a spring compressor for struts.
- **Offset oil filter wrench** for the NA/NB filter position [src: Jass Performance].
- Jack, stands, drain pan, blue Loctite 242, new crush washers, penetrating oil.

## Common NB problems (what the sources mention most)
| Problem | What to look at | Job card |
|---|---|---|
| Rust | Rockers (sills), front frame rails, rear quarters, floors; clogged top and rocker drains feed it [src: Haynes, garagedreams, GRM] | Top drains and rust |
| Top leaks, wet carpets | Top drains clogged (Mazda TSB 09-046-10), torn top, cloudy rear window [src: miata.net TSB, buyer's guides] | Top drains and rust |
| Cooling plastic ageing | Radiator end tanks, expansion tank brittle with age; NB2 small hoses [src: eathealthy365, Open Labor, Flyin' Miata] | Cooling |
| Oil at the back of the head | 1999-05: cam seal plug; valve cover gasket; rear main only after those [src: Mazda Motorsports leak guide, GRM] | Oil leaks |
| Misfire, rough idle | Coils and plugs [src: buyer's guides]; coils already replaced on this car [car] | Spark plugs |
| Slow power windows | Fuse, dry or degraded regulator, cable keepers, warped rear guide [src: miata.net, Flyin' Miata blog] | Power windows |
| Power antenna dead | Broken mast cable [src: miata.net] | Power antenna |
| Transmission mount collapse | Cars stored outdoors in humid climates [src: buyer's guide] | Mounts and PPF |
| Rear main seal | Common at 120k+ mi, low severity; trans out to fix [src: Open Labor] | Clutch |
| Oil use at high mileage | Check the level regularly past about 100k mi [src: owner guides] | none |
| Not for this car | Short-nose crank (1990-91 only); NA CAS O-ring (1990-97) | none |

## Job cards (seeded 12-15)

### Oil and filter
- **Drain plug:**
  - 19 mm hex [src: iFixit]. Miata.net says 17 or 19 mm [conflict: measure].
  - Thread M14x1.5 [src: parts listings]. Crush washer 14 mm ID x 20 mm OD, new each change [src: owner guide].
- **Torque:** 22-30 ft-lb [src: iFixit; owner guide quoting the FSM, 23-30]; Haynes 35 Nm (26 ft-lb). Over-tightening strips or cracks the pan [src: iFixit].
- **Capacity:** 3.8 L with filter (1.8) [src: Haynes]; confirm with the FSM or owner's manual.
- **Filter:** thread M20x1.5 [src: one listing]. The space is tight: an offset filter wrench helps [src: Jass]. Filter wrench size [unverified].
- **Car note:** nothing tune-related.

### Spark plugs
- **Plug:** NGK BKR5E-11 for the 1.8 (not the Mazdaspeed) [src: several]. Gap 1.0-1.1 mm; check it even when pre-gapped [src: several].
- **Tools:** 5/8" (16 mm) plug socket, extension, 3/8" ratchet [src: several]. Work on a cold engine.
- **Torque [conflict]:** 11-16 lb-ft [FM sheet] vs 18-21 lb-ft [src: several how-tos]. Use the FSM; anti-seize changes the reading [src: several].
- **Car note:** coils already replaced. The owner will not pull plugs 2 and 4 for diagnosis; change plugs only when the owner asks.

### Timing belt and water pump
- **Tools:** ratchet; 10, 14 and 21 mm sockets [FM sheet]. Crank holding tool; seal installers (optional) [FM sheet].
- **Torque** (all [FM sheet] unless marked):

  | Part | Torque |
  |---|---|
  | Crank bolt, big nose (every NB) | **116-122 lb-ft** with blue Loctite 242 (miata.net agrees, 157-165 Nm) |
  | VVT cam gears | 47-61 lb-ft |
  | Idler and tensioner | 28-38 lb-ft (miata.net agrees) |
  | Timing cover bolts | 69-95 **lb-in** (miata.net agrees) |
  | Water pump to block | 14-18 lb-ft (miata.net: 14-19) |
  | Water pump pulley | 69-95 **lb-in** |
  | Crank damper pulley bolts | 9-12 lb-ft |
  | Valve cover | 44-78 **lb-in** |
  | Thermostat housing to head | 14-18 lb-ft |

- **Seals** [FM sheet]:
  - Big-nose crank seal B3C7-10-602A.
  - Exhaust cam seal FS05-10-602A.
  - **VVT intake cam seal ZL09-10-602** (2001-05 non-MSM).
- **Steps that matter** [FM sheet; src: miata.net]:
  1. Crack the 3 water pump pulley bolts while the belts are still tight.
  2. Remove the crank pulley by its four 10 mm bolts. Do **not** remove the 21 mm centre bolt first.
  3. On '92 and later engines the centre bolt also holds the timing pulley, so the belt goes on (untensioned) before the bolt is torqued.
  4. Change the water pump while the belt is off.
- **Car note:** this moves the trigger. Re-check base timing before the first start and take a tooth log on the first start (see "This car" above).

### Valve cover gasket
- **Part:** buy the **2001-05 VVT** gasket; the 1994-2000 non-VVT gasket is different [src: Flyin' Miata, go-parts].
- **Torque:** 43-78 **in-lb** [src: mrmiataparts; FM sheet 44-78]. Two passes in sequence, about 70 then 85 in-lb [forum]. Use an inch-pound wrench.
- **Bolt head size:** [unverified].

### Accessory belts (alternator, power steering)
- **Tools:** 12 mm socket to loosen adjuster bolt 3 and move the alternator; 14 mm wrench on bolt 2 [src: miata.net NB 99-05 Belt Guide]. Avoid 12-point tools; a 3/8" ratchet fits [src: mazdas247].
- **Tension:** about 1/3" deflection under 22 lb [src: NB belt guide]. Tighten the pivot bolt fully afterwards [src: GRM].
- **Order:** the power steering belt may need to come off before the alternator belt [forum].

### Manual transmission fluid
- **Drain plug 24 mm** [src: MX5OC, NC-era: unverified for NB]. **Fill plug** described as square-headed [src: two how-tos]; tool size [unverified].
- **Torque [conflict]:** 29-39.7 ft-lb [src: 2003 NB owner log quoting Mazda] vs 35 Nm [src: Haynes].
- **Order:** loosen the **fill** plug first, so you know you can refill before draining [textbook; Mazda outline for the diff].
- **Fluid type and amount:** [unverified]; take them from the FSM.

### Differential fluid
- **Washers:** 18 mm crush washers on both plugs [src: Flyin' Miata].
- **Fluid:** GL-5 75W-90 is common [src: several]. About 1.0 L (1.06 qt), filled to the lower edge of the fill hole [src: Mazda spec sheet].
- **Order:** fill plug first, then drain; clean the magnetic drain plug [src: Mazda outline].
- **Plug size and torque:** [unverified for NB]. 24 mm is reported only for the NC.

### Brakes (pads, bleeding)
- **Caliper bolt sizes and torque for the NB: not confirmed.** Sources range 15-33 ft-lb across NC and ND [conflict]. Use the FSM.
- **Rear caliper:** the 14 mm bolt on the inboard side covers the parking brake adjuster; it is not a mounting bolt [src: miata.net brake pad article, NA era].
- **Bleeders:**
  - Rear NA/NB caliper M7x1.0 [src: Flyin' Miata Speed Bleeder listing]; front [unverified] (M10x1.0 per one forum).
  - Wrench size: measure. Use a 6-point box or flare wrench [textbook].
- **Bleed order:** farthest from the master cylinder first, typically right rear, left rear, right front, left front [src: Wilwood ND guide, general]. Keep the reservoir topped up.

### Clutch hydraulics (bleed, slave)
- **Slave bleeder:** M7x1.0 [src: Flyin' Miata, slave cylinder 1990-2005]. Aftermarket slaves may differ [forum].
- **Method:** pressure bleeder, or the one-person method with a tube from the bleeder up into a jar [src: GRM, miata.net clutch bleed].

### Clutch replacement
- **Flywheel:** six 19 mm bolts. Lock the flywheel (a bar against the ring gear) [src: miata.net clutch tips].
- **Torque** (miata.net table, units inferred as ft-lb/Nm [conflict: check the FSM]):
  - flywheel 71-75 / 96-102;
  - pressure plate 14-19 / 19-25;
  - bell housing 48-65 / 65-88;
  - PPF 77-91 / 104-123.
- Pressure plate: crisscross in stages [src: several].
- **Do while apart:** pilot bearing, release bearing, flywheel resurface or replace, rear main seal (common at 120k+) [src: several, Open Labor].
- Use the right alignment tool for the disc [forum].
- **Time:** 6-8 h for a rear main with the trans out [src: Open Labor].
- **Car note:** reconnect the clutch switch (launch control input), then check "Launch in".

### Cooling (radiator, expansion tank, hoses, thermostat)
- **Failures:** plastic radiator tanks and the expansion tank go brittle with heat cycles. OEM or OEM-style (Koyo) replacements [src: several]; non-OEM tanks criticised [forum].
- **Thermostat:** at the front of the engine [src: Flyin' Miata]. Housing to head 14-18 lb-ft [FM sheet]. Housing bolts 12 mm [src: miata.net, Moss: NA-era, verify on the NB].
- **Hoses (NB2):**
  - Two heater hoses: back of the head to the heater core, and water pump inlet pipe to the heater core. Rated 2/5 difficulty, about 1.5 h [src: go-parts].
  - Small hoses at the thermostat housing, oil cooler, throttle body and air valve [src: Flyin' Miata 2001-05 hose kit].
  - New clamps. Spring clamps hold better than worm clamps [forum].
- **Capacity:** 6.3 US qt [src: miata.net cooling article; not clearly NB, verify].
- **Car note:** bleed the air out, then log CLT. At 6,000 ft coolant boils lower than at sea level, so a weak cap matters more [textbook].

### Oil leaks at the back of the head
- **Diagnose:** degrease, run the engine, trace the leak upward. Top-end leaks mimic a rear main [src: Mazda Motorsports guide, GRM].
- **1999-05:** inspect the **cam seal plug** at the back of the head. The CAS O-ring check is for 1990-97 [src: Mazda Motorsports leak guide].
- **Then:** valve cover gasket, filler cap seal, dipstick tube O-ring, before blaming the rear main [src: search synthesis].
- **Car note:** a new cam sensor was fitted. If oil shows at the sensor, check its seal [unverified link]. No leak-hunting sessions for the stumble: this card is only for visible oil.

### Power windows
1. Both windows dead: check the fuse "P.WIND 30A" [src: itstillruns].
2. Slow: regulator rollers are plastic, and petroleum lubricants degrade them [src: miata.net]. Also check cable keepers [forum] and a warped rear window guide [src: miata.net].
3. Switch contacts can be cleaned [src: miata.net power window switch].
- Fix a slowing window while it still closes [src: yourmechanic].

### Power antenna
- The motor comes out and apart to clear broken pieces of the old mast cable [src: miata.net].
- Power on retracts the new mast into the motor [src: miata.net].
- Mounting nut 14-26 **in-lb** [src: Mazda manual, Mazdaspeed MX-5, same era].
- Genuine NB mast available [src: Moss].

### Top drains and rust
- **Drains:** clear them from the top with a long rod or trimmer line [forum]. Mazda TSB 09-046-10 covers clogged top drains filling the footwells [src: miata.net TSB].
- **Rocker drain:** under the car, near the jacking point [forum]. Rust spots to check are in the problem table above.
- Frame rail reinforcements bolt on [forum].

### Seats and soft top
- **Seats:** four 14 mm bolts per seat [src: miata.net hardtop write-up, revlimiter]. Torque [unverified].
- **Soft top:**
  - 12 mm for the side bracket bolts, 10 mm for the rail bolts [src: revlimiter];
  - JIS screwdrivers for the latch screws [src: Flyin' Miata];
  - non-original tops may have drilled rivets [src: miata.net].

### Battery (trunk)
- **Size [conflict]:** Group U1R, about 7.75 x 5.13 x 7.25 in [src: Battery Mart, Deka] vs "51R" [src: low-offset]. Measure the old one.
- **Fitting:**
  - 10 mm terminals, negative off first [src: drifted, KBB];
  - keep the **vent tube** connected in the trunk (1/4" OD) [src: Battery Mart];
  - the hold-down may move one notch [forum].
- **Car note:** the battery was already replaced [car]. Slow cranking is open bug B6. Don't change the battery in the middle of a start A/B test (shared rule).

### Shocks, struts, coilovers
- **Sizes:** top mount 14 mm nuts; centre shaft nut 17 mm (loosen it, don't remove it, before the strut comes out) [src: miata.net shocks]. Lower bolt size [unverified for NB].
- **Tools:** hold the shaft with a 4 mm hex key [src: Mazda-specific kit]; spring compressor; pass-through strut sockets [textbook].
- **Tips:** grease the lower bolt; pry the lower and upper control arms to drop the strut out [src: miata.net].

### Sway bar end links
- **Nut size:** [unverified].
- **Torque:** 32-45 ft-lb [src: Mazda Motorsports drop-link guide, 2006-15: check the NB FSM].

### Wheels
- **Lug nuts:** M12x1.5, 16 per car [src: Flyin' Miata].
- **Socket:** 19 mm [src: two NA-era sources]; aftermarket nuts vary (17 mm seen) [conflict: measure].
- **Torque [conflict]:** 65-90 ft-lb across sources; use the owner's manual or FSM. Tighten in a star pattern [textbook].

### Mounts and PPF
- Transmission mounts collapse on cars stored outdoors [src: buyer's guide]. PPF bolts: see "Clutch replacement".
- Differential bushings: 70 ft-lb in one kit's instructions [src: diff mount PDF: kit-specific]. Poly or Delrin bushings are needed with solid diff mounts [src: KMiata].

## Sources seen 12-15
- Flyin' Miata timing belt tool kit sheet (read in full): https://s3.us-west-1.amazonaws.com/instructions.flyinmiata/tools_35/timing+belt+tool+kit_35-6XXXX.pdf
- miata.net torque table: https://miata.net/garage/torque.html
- miata.net oil changes: https://miata.net/garage/oil_for_novices.html
- miata.net used Miata inspection: https://www.miata.net/garage/Used%20Miata%20Inspection%20List%20-%20Update%202018.pdf
- miata.net NB belt guide: https://www.miata.net/garage/Miata%20NB%2099-05%20Belt%20Guide.pdf
- miata.net clutch tips: https://miata.net/garage/clutch.html
- miata.net brake pads: https://miata.net/garage/brakepad.html
- miata.net shocks: https://miata.net/garage/shocks.html
- miata.net power windows: https://miata.net/garage/power_window_fix.html
- miata.net power antenna: https://miata.net/garage/power_antenna_repair.html
- miata.net cooling: https://miata.net/garage/CoolingSystemProblems.html
- Mazda TSB, top drains: https://www.miata.net/garage/tsb/09-046-10.pdf
- iFixit oil change: https://www.ifixit.com/Guide/1990-1997+Mazda+Miata+Oil+Change/6337
- Haynes servicing guide: https://haynes.com/en-gb/tips-tutorials/mazda-mx-5-mk1-and-mk2-1989-2005-servicing-guide
- Mazda Motorsports oil leak guide: https://www.mazdamotorsports.com/2020/04/02/miata-engine-oil-leaks-guide/
- Open Labor Project, 2004 MX-5: https://openlaborproject.com/portal/mazda/mx-5-miata/2004/1.8l-i4/
- Flyin' Miata NB cooling: https://flyinmiata.com/collections/nb-powertrain-cooling
- Flyin' Miata 2001-05 hose kit: https://flyinmiata.com/products/coolant-hose-core-kit-2001-2005
- Flyin' Miata Speed Bleeders: https://flyinmiata.com/products/speed-bleeders
- Flyin' Miata clutch slave: https://www.flyinmiata.com/clutch-slave-cylinder.html
- go-parts NB heater hoses: https://www.go-parts.com/garage/ps-1999-2005-mazda-miata-hvac-heater-hose
- revlimiter tool list: https://revlimiter.net/blog/?p=1052
- Battery Mart U1R: https://www.batterymart.com/p-12v-mazda-miata-battery.html
