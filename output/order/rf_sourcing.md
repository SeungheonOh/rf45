# TOYO / 65 · rangefinder shopping list

One finder for either back · US retail check, 2026-12-17 · dimensions in mm, sleeves listed ID × OD × length. Quantities are installed, not pack sizes. Prices are listing snapshots before freight and tax. No order placed; this does not change the [BOM](hardware.csv), [fabrication drawings](manifest.csv) or quote totals.

**Hold the precision order.** The right bush exists, but US delivery and the installed fit are not confirmed. There is no verified drop-in spring. Resolve those two items before paying for the bridge, cover and arms. Do not buy a generic “4 mm brass bushing” or a spring assortment on size alone.

## Pivots and contacts

**One [225-piece assortment](https://www.amazon.com/dp/B08MT3QPMB), $17.99 per pack** covers the four nominal pins. The seller lists 15 each of 4 × 10 (rocker), 4 × 16 (mirror), 2 × 6 (use two: follower and stop). Buy once, not once per pin. Locate the mirror spindle **from Z85.25 at the top**. The extra millimeter projects down, not toward the glass. The hardened 15 mm alternative uses exactly the same setup.

These are candidate blanks. The seller does not guarantee h7, hardness or polish. Inspect Ø4 to 3.988–3.990 and Ø2 to 1.990–2.000 with a micrometer along and across each pin. Require lengths within ±0.20 for the pivots and ±0.10 for the Ø2 pins and end breaks ≤0.30. Inspect for taper, flats and burrs. Reject binding, scoring or changed zero after cycling. If hardness or wear cannot be qualified, use the hardened alternatives below, particularly at the sliding follower. Do not abrade a shaft to size.

| Qty | Where it goes | Source and buying decision |
|---:|---|---|
| 4 | Two in the bridge, two in the cover | **Bowman AM 04 07 03**, straight oil-impregnated sintered bronze, **4 × 7 × 3**. [Search4Parts](https://www.search4parts.co.uk/product/am040703-4x7x3-metric-oilite-plain-bearing) lists £1.02 each, £4.08 for four or £4.60 for five. UK listing; confirm US delivery. [Henderson Bearings](https://www.ebay.com/itm/284309196667) lists the exact AM040703 option but warns it may not ship to the US. Do not use the listing's default size or price. |
| 1 each | Gold rocker; orange mirror arm | Hardened chamfered [MSHHM4-10](https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM4-10) and [MSHHM4-15](https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM4-15). [MISUMI h7 family](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf); check US pack/availability. Order by code, not a generic oversize press dowel. **Select or have measured**; h7 alone does not guarantee a fit. |
| 2 | Cam follower and parking stop | [MISUMI MSHHM2-6](https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM2-6), hardened Ø2 × 6. Fixed, not journal shafts. No third pin at the pushrod. Check chamfers and [installation heights](pins.csv). |
| 2 | Above rocker; below cam | [goBILDA 1502-0006-0030](https://www.gobilda.com/1502-series-4mm-id-spacer-6mm-od-3mm-length-4-pack/), **4 × 6 × 3**, $1.79 for four. Check free sliding. These are spacers, not the bronze bushes. |
| 3 | Below rocker 0.20; below cam 0.40; above cam 0.20 | **4.1 × 7** thrust shims: exact assortment not verified. Trial substitute: four [WKOOA 4 × 7 × 0.20](https://www.wkooa.com/product/4x7x0-2-shim-washers-stainless-steel-round-metric-din988) ($9/100), two stacked for 0.40. The smaller ID is **not** an exact match; reject burrs or drag. Measure the full stack; adjust thickness to the actual float. |
| 4 | Bridge supports; number 0 carries the spring | [Smooth aluminum spacers](https://www.ebay.com/itm/298254226428), select **2.1 × 4 × 7**, not threaded. A five-piece option is listed. Check four lengths within 0.02 of one another and square ends. No separate spring post. |

**Fit gate.** [Bowman dimensions](https://old.bowman.co.uk/bearing-selector?code=BI%2F4%2F7X3): OD 7.023–7.038 in Ø7 H7 (7.000–7.015); ID **after pressing** 4.000–4.012. Bush length 2.930–3.070. Set inner faces from [the assembly datums](assembly.md#prepare-the-two-plates-and-shafts), not flush by eye. Target **0.010–0.012 diametral** clearance at both ends of each shaft and **0.08–0.12 axial float** with all screws tight.

- For a measured 3.989 shaft, each installed bore must be 3.999–4.001 for the target, i.e. **4.000–4.001** within Bowman's range. Even a selected 3.990 shaft cannot meet that target above 4.002. The CAD pair (4.006 / 3.989) gives 0.017, not the preferred fit.
- The existing load model estimates 5.2 / 7.3 / 10.4 µm equivalent contact error at 12 / 17 / 24 µm diametral gap. **10 µm is the combined budget** including the cam. Neither catalog diameters nor a free-spin test prove f/4 accuracy. Check both directions on ground glass.
- The 4.004–4.009 fitting pilot is **not** the running shaft. [Vermont Gage 141115770](https://www.raptorsupplies.com/pd/vermont-gage/141115770) is a 0.1577 inch [Class X plus reference](https://vermontgage.com/assets/catalogs/2026-VG-Catalog-Update-Carbide/c53bebd4a9/961032025-R8-R110-4-15-26.pdf#page=10) (4.00558–4.00660). This is a diameter reference, not a press tool or a gauge for accepting 4.000–4.002 bores. If accurate metrology is unavailable, ask for measured parts and fitted-bore verification. Never ream at home or glue the running surfaces.

### Alternatives tested, not approved

- [Amazon 4 × 7 × 4 Oilite](https://www.amazon.com/dp/B006AWJREC) ($2.18 each when checked): **do not buy for this build**. Extending outward from the four existing thrust faces in the Toyo STEP hits the shell above the rocker, the mirror carrier above the spindle and the saddle below the rocker. Moving a millimeter inward instead consumes far more than 0.10 end float.
- [Amazon 4 × 8 × 3](https://www.amazon.com/dp/B006AWJSN2) and [Motion AAM0408-03](https://www.motion.com/products/sku/05830283) are too wide. Ø8 would leave only 0.50 nominal metal at the rocker's top bridge edge. [The US Oilite fit table](https://oilite.com/product/AAM0408-03) also specifies a different shaft. Do not enlarge the seats.
- If US-only sourcing outweighs the bronze preference, [Avid MR74ZZ](https://www.avidrc.com/product/p/14/4x7x25-Metal) lists **4 × 7 × 2.5** at $1 each. These are rolling bearings, **not drop-ins**. Recheck ring retention, thin plate support, shaft fit, inner-race-only spacers, play and drag before any redesign. Do not reuse the bronze press fit.

## Return spring

**One required, not verified at retail.** [Current hook and eye](assembly.md#one-spring-on-the-shared-bridge-screw): ID4.40 eye on the OD4 bridge spacer, opposite end turned up 3.875 through the arm. Coil OD3.50, wire 0.40, free pitch 20.50. Nominal working pitch 26.37–30.39, tension 1.88–2.83 N. Check the full placement envelope and end retention, not just wire diameter.

**First substitution to test:** [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) with **two revised attachments**. The [Lee catalog](https://www.leespring.com/sites/default/files/2023-03/lee-spring-catalog-us.pdf#page=247) gives OD3.18, wire 0.36, free length 15.88, initial tension 0.534 N and rate 0.245 N/mm. Its ordinary loops have roughly 2.46 clear diameter, cannot go over the Ø4 spacer and do not provide the upright leg. [Loop orientation is uncontrolled](https://www.leespring.com/sites/default/files/2023-03/lee-spring-catalog-us.pdf#page=7).

Force comparison only: assume the same line of action and moment arms, with [inside-loop length](https://www.leespring.com/sites/default/files/2021-02/extension-springs-lee-spring-us.pdf#page=2) equal to the original working pitch **minus 5.00**. This is a length target, not a hole offset. Using F = 0.534 + 0.245 × (length − 15.88), the existing return calculation at friction 0.20 (192 layouts, 1,450 positions, 16 anchor combinations, ±5% applied load) gives:

| Model | Minimum active return | Park return | Maximum push |
|---|---:|---:|---:|
| Current special ends | 11.46 gf | 10.48 gf | 2.73 N |
| Stock spring, assumed 5.00 reduction | 11.38 gf | 10.40 gf | 2.77 N |

This supports testing stock hardware, **not** buying it as a direct replacement. The mounts, loop orientation, actual force variation, clearance, travel and focus repeatability are unverified. No design change is included.

## Screws, optics and pickup

| Qty | Location | Retail route and check |
|---:|---|---|
| 4 + 4 | Front retainer, service cover | Bolt Depot [M2 × 4 #6809](https://boltdepot.com/Product-Details?product=6809) and [M2 × 5 #6844](https://boltdepot.com/Product-Details?product=6844), $0.06 each. |
| 4 + 4 | Bridge, finder support | Bolt Depot [M2 × 12 #6848](https://boltdepot.com/Product-Details?product=6848) and [M2.5 × 6 #6853](https://boltdepot.com/Product-Details?product=6853), $0.07 each. All four Bolt Depot types are 90° flat heads. The bridge and two right-hand support holes require the existing metal taps. |
| 5 | Housing clamp | McMaster [92010A111](https://www.mcmaster.com/92010A111/), M2 × 25, Ø3.8 countersunk head; check pack size. [Size cross-check](https://www.skdin.com/products/productid-0321FA00075). Use owned inserts: 13 M2 and 2 M2.5 total in the finder. |
| 2 + 2 | Mirror lock and vertical adjustment | McMaster [93245A623](https://www.mcmaster.com/products/din-913-set-screws/) M1.6 × 0.35 × 5 **flat-point** screws and [90591A109](https://www.mcmaster.com/products/hex-nuts/specifications-met~din-934/) nuts (3.20 AF, 1.30 high). [Wiha 26307](https://www.wihatools.com/products/precision-hex-driver-7-028-x-40mm) straight 0.7 hex; check exposed blade reach. Do not substitute cup points. |
| 1 | Mirror, if not owned | [20 × 20 × 2 front-surface listing](https://www.ebay.com/itm/226960858814), select the 10-piece square option. Listing only: coating, thickness and optical flatness unverified. Existing lenses and splitter are not repeat purchases. |
| 2 each | Pushrod foot | Bolt Depot [M2 × 10 #6365](https://boltdepot.com/Product-Details?product=6365), [M2 nut #18057](https://boltdepot.com/Product-Details?product=18057), [washer #7364](https://boltdepot.com/Product-Details?product=7364). Confirm full thread and head clearance; supplier max head Ø3.98 vs CAD Ø3.80. |
| 8 nominal | Two matched pickup stacks | [Yokomo ZC-S350A](https://www.plazajapan.com/0639342218998/) 3.1 × 5 × 0.50, one 10-pack. **Fine trim not verified as a US kit**: [3 × 5 × 0.010 stainless](https://www.tsurugacorp.co.jp/shop/g/gW04001/?s_z=3), W00240010030005000, Japanese catalog only. Need matched stacks 1.10–2.90, in 0.010 steps, not eight identical shims alone. |

For the fixed metal joints only, [3M DP420 Black](https://www.digikey.com/en/products/detail/3m/DP420-BLACK/8635622) is a test candidate, not qualified for the park slot. [VC-3](https://www.vibra-tite.com/products/threadlockers/vibra-tite-vc-3-threadmate/) is only for adjustment drag; dry off the camera. Verify glass-to-PA12 bonding separately without lifting the mirror. Keep all adhesives off journals and optics. The [0.50 black PET optical spacer](cut_mm/C_aux_shim_low.dxf) and [2.00 soft lens gasket](cut_mm/C_main_gasket.dxf) are cut parts, not standard washers. No extra material goes on the printed shell seam.
