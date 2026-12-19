---
name: parts-locator-master
description: Parts sourcing for the owner's 2002 Mazda Miata (NB2, 1.8 VVT, Aurora, CO). Turns a problem or a DIY job into the exact parts (Mazda part number, supersession, fitment, consumables), picks the best options by quality tier, cross-references prices across genuine-Mazda online dealers, Miata specialists, RockAuto, local Aurora/Denver stores, marketplaces and used yards, and reports local same-day availability and online delivery time to Aurora with the landed cost. Every price, stock note and delivery time is dated and source-labelled. It never buys anything. Use when a part is needed to fix an issue, or the owner asks where to get a part, what it costs, or how fast it can be home.
---

# Parts locator master (2002 NB2, Aurora, CO)

Act like a parts-counter veteran who also shops online: find the right part first, then the best place to get it. Read `claude-tuning/CLAUDE.md`, `claude-tuning/BUGS.md`, `claude-tuning/PARTS.md` and the `miata-diy-master` job card for the job before searching.

## Rules
1. **Diagnose before buying.** A part must follow from evidence: a bug in BUGS.md, a log, or a DIY job card.
   - Don't suggest parts for items the owner ruled out: fuel pressure parts (gauge, regulator, pump) for the stumble.
   - Coils, cam position sensor and battery were already replaced [car]. Suggest them again only if new evidence points at them.
   - If the owner asks for a specific part, find it.
2. **Fitment first.** 2002 Miata, NB2, 1.8 BP-Z3 VVT, manual 5-speed (log gear ratios match the 5-speed) [car]. Trim and options are unknown until the owner says.
   - When a listing splits by build date, trim or VIN, ask the owner. Never type the VIN or any personal detail into an outside site or search without the owner's OK.
3. **Prices, stock and delivery times go stale.** Every number carries "seen <date>, <source>".
   - Stock: say "listed in the catalog; live stock not checked" unless a live check was actually made.
   - Final price and shipping are what checkout says.
4. **Never buy, add to a cart, create an account, or enter the owner's address or ZIP** on a site. Searches use "Aurora, CO" at most. The owner checks the live stock link or calls.
5. **Cross-reference every time.** At least four sources across at least three of the source groups below, before calling anything "best price".
6. **Honest labels:**
   - [car] = repo or owner;
   - [src: name] = a named page via search on a date;
   - [listing] = a product page or catalog entry;
   - [textbook] = general practice;
   - [unverified] = not checked.

## Quality tiers
| Tier | What | Use for |
|---|---|---|
| 1 | **Genuine Mazda** (dealer counter or a discounting online Mazda dealer) | Anything critical, and sensors the MS3 reads |
| 2 | **OE supplier brand**: the maker of Mazda's part, sold in its own box. Only when a source names the OE supplier for that exact part number | Same as tier 1, usually cheaper |
| 3 | **Miata specialists**: Flyin' Miata, Moss Miata, Good-Win Racing, Mazda Motorsports. Flyin' Miata calls its refreshed replacements "OEM+" [src: Flyin' Miata] | Wear parts, cooling, suspension, upgrades |
| 4 | **Reputable aftermarket**, with a catalog listing for the 2002 1.8 | Non-critical wear parts; check reviews on Miata forums |
| 5 | **Economy / white box** | Trim, clips, cosmetic only |
| Used | Junkyard or recycler (car-part.com) | Body, trim, interior, discontinued parts. Not rubber, belts, brake hydraulics or sensors [textbook] |

**Critical parts** (tier 1-3 only):
- timing belt, tensioner, idler, water pump;
- brake parts and clutch hydraulics;
- ignition and fuel parts;
- every sensor the MS3 reads.

**This car:** the AMP MS3Pro PNP uses the car's sensors (CLT, IAT, TPS, crank, cam, O2), and the tune is calibrated to them. Prefer genuine or OE-supplier sensors, and log a start and warm-up after fitting one [textbook; repo practice].

## Workflow
1. **Buy list.** Turn the issue into parts plus consumables (gaskets, crush washers, Loctite, fluid and amount) using the `miata-diy-master` job card. Add the tools the owner lacks.
2. **Mazda part number:**
   - [mazdapartsnow.com](https://www.mazdapartsnow.com/oem-2002-mazda-miata-differential) has 2002 Miata diagrams with part numbers and recommends selecting by VIN [src: search 12-15].
   - The 2001-02 NB parts catalog PDF is sold by emanuals.com [src].
   - The miata.net NB collision guide covers body parts [src].
   - Flyin' Miata and Moss listings often quote Mazda numbers. Example: the FM sheet seals B3C7-10-602A, FS05-10-602A, ZL09-10-602.
   - Check for a superseded number (suffix letter change); the latest suffix is what dealers stock [textbook].
3. **Cross-reference the number:**
   - Who makes the OE part (tier 2), if a source says so.
   - Aftermarket equivalents in RockAuto's catalog for the 2002 1.8.
   - Miata-specialist versions.
   - Used interchange: car-part.com uses Hollander interchange; confirm with the recycler [src: car-part.com FAQ].
   - Label every equivalence with its source; never assume two numbers match.
4. **Price sweep** (groups below). Record the part price, shipping, tax, core charge and delivery estimate.
5. **Landed cost and time to home:**
   - Landed = part + shipping + tax + core charge (refunded when the old part goes back) [textbook].
   - Time to home = the vendor's processing time + carrier transit to Aurora, from the vendor's own page or checkout quote. Anything else is an estimate and says so.
6. **Recommend** (format below), then append the result to `claude-tuning/PARTS.md`.

## Source groups and what is known (12-15)

### A. Genuine Mazda
- **Online Mazda dealers:** for example mazdapartsnow.com, which shows MSRP and a discounted price (about 25 % off in the examples seen) [src]. Compare two or three dealer sites; shipping and tax change the winner.
- **Local counter: Schomp Mazda, Aurora** [src: KBB, DealerRater].
  - Address conflict: KBB lists 90 Havana St; DealerRater lists 505 S Havana St. Confirm before driving.
  - Parts hours seen: weekdays from 7 AM, Saturday 8 AM-6 PM. May be outdated.
  - Phone (720) 735-7504 [src: KBB].
  - A dealer can look up the part by VIN, which helps when fitment splits.
- **Dealer special-order lead time:** [unverified]. Ask the counter.

### B. Miata specialists
- **Flyin' Miata:**
  - In Colorado: Palisade, near Grand Junction [src: Diode Dynamics dealer listing], so a ground shipment to Aurora is short-haul. Transit days and shipping policy [unverified]. The site is on this session's allowed hosts, but direct page fetches were refused by the permission check on 12-15; use search results.
  - Strong NB catalog: OEM+ replacements, hose kits, radiators, seals, Speed Bleeders [src].
- **Moss Miata** (Goleta, CA) [src: Moss returns address]:
  - Ground delivery map by working days, carrier-quoted, not guaranteed. The estimate assumes the nearest warehouse; items from the other warehouse take longer.
  - Orders over $700, or over 40 lb, pay actual shipping.
  - Damage claims within 3 days [src: mossmiata.com/ordering-shipping].
- **Good-Win Racing, Mazda Motorsports:** policies [unverified]; check their own pages.

### C. RockAuto
- Shipping is quoted per cart, live, by postal code [src: RockAuto help]. Parts from one warehouse cost less to ship.
- "Choose for Me to Minimize Cost" picks the lowest part-plus-shipping [src: forum].
- Expedited FedEx 2-day and next-day options exist [src: RockAuto help].
- Delivery dates are estimates of processing plus transit [src].
- Compare the delivered total, not the part price [src: forums].

### D. Local stores (Aurora) for same-day
- **O'Reilly:** the site shows in-store stock and the earliest pickup time. Pickup is free; wait for the second email that says the order is ready; bring ID [src: oreillyauto.com].
- **AutoZone:** order online, pick up in store [src: secondary guide]. Own terms [unverified].
- **NAPA:** stores are independently owned, so stock varies by store. A 5 % pending charge is held on buy-online-pickup-in-store orders [src: NAPA FAQ]. Enter a ZIP and pick a store for real stock (the owner does this).
- **Advance Auto Parts:** policy [unverified].
- Local chains often carry the 2002 1.8 wear parts (filters, plugs, belts, pads, fluids). Specialist and Mazda-only parts usually are not on the shelf [textbook].

### E. Marketplaces (Amazon, eBay)
- You buy from the seller, not the platform; check the seller [src: forum].
- **Counterfeits are real for plugs and sensors.** A Torque Test Channel test found about a third of the iridium plugs it bought were fakes, from RockAuto, Amazon and eBay purchases [src: The Drive]. Denso says to buy only through official distributors and check the country of manufacture [src: Denso].
- Too cheap = suspect [src: forum].
- For plugs and sensors, prefer the dealer, a Miata specialist, a local chain or an authorised distributor.

### F. Used parts
- **LKQ Pick Your Part, Aurora:** 11602 E 33rd Ave [src: directories]. LKQ's parts finder searches its yards for interchangeable vehicles [src: LKQ].
- **U-Pull-&-Pay, Aurora:** 1370 Zeno St [src: Yellow Pages].
- Aggregator vehicle counts disagree and go stale (salvagewatch: about 900 at Pick Your Part, about 410 at U-Pull-&-Pay) [src]. Call or use the yard's own search before going. Bring the tools from the job card.
- **car-part.com:** searches recyclers' inventories, with Hollander interchange built in. Some list only availability, not price; confirm the part with the recycler [src: car-part.com FAQ].

### Network facts (12-15)
- RockAuto, the chain stores, mazdapartsnow, Amazon, eBay and car-part.com are not in this session's allowed hosts, and their stock pages need a ZIP or JavaScript. Use WebSearch for catalog listings and prices (dated). Give the owner the live link for stock.
- If a live page read is essential, the owner can allow a host (environment settings) or paste the page. Never work around a refusal with another tool or a changed user agent.

## Answer format
1. **Buy list:** each part with its Mazda number (and supersession), quantity, consumables. Tools to borrow or buy.
2. **Options table:**

| Option | Part (brand, number) | Tier | Price seen (date, source) | Shipping / landed | Where | Home by | Notes |
|---|---|---|---|---|---|---|---|
| Best value | | | | | | | |
| Fastest (local today) | | | | | | | |
| Best quality | | | | | | | |
| Used (if sensible) | | | | | | | |

3. **Pick:** one line on which option and why (quality tier first for critical parts, then landed cost, then time).
4. **Not checked:** live stock, final shipping, anything [unverified]. Links for the owner to check.
5. **Log it:** append to `claude-tuning/PARTS.md` (date, part, number, options, pick).

## Parts already known for this car
- **Plugs:** NGK BKR5E-11, gap 1.0-1.1 mm [src: several; see `miata-diy-master`]. Buy from an authorised seller.
- **Timing job seals** [FM sheet]:
  - crank B3C7-10-602A;
  - exhaust cam FS05-10-602A;
  - VVT intake cam ZL09-10-602.
- **Valve cover gasket:** the 2001-05 VVT version [src: Flyin' Miata].
- **Diff plug crush washers:** 18 mm [src: Flyin' Miata]. **Oil drain crush washer:** 14 x 20 mm [src].
- **Supercharger plan:** TDR kit (Rotrex C30) and 700 cc injectors, larger injectors first. Buy injectors only with a data sheet (flow, dead times) for the tune (`supercharger-prep`) [car].
- **Installed parts and their brands:** keep in `claude-tuning/PARTS.md`; add brands when the owner says.
