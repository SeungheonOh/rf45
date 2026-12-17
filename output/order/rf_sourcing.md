# TOYO / 65 · rangefinder shopping list

One finder for either back · US retail check, 2026-12-17 · dimensions in mm, sleeves listed ID × OD × length. Quantities are installed, not pack sizes. Prices and delivery are snapshots before freight and tax. No order placed. [Hardware](hardware.csv) · [Fabrication files](manifest.csv) · [Partial budget](budget.md)

## What to source first

1. **Measure before committing to the plates.** One [mixed pin kit](https://www.amazon.com/dp/B08MT3QPMB) and four [Oilite sleeves](https://www.amazon.com/dp/B006AWJREC) list for **$26.71** together. Allow six sleeves instead of four for two press tests: **$31.07** with the kit. These are candidate parts, not a certified pair. The four sleeves alone are $8.72. Amazon showed $6.70 delivery for four on Dec 28, with Dec 21–23 advertised as the fastest option on the listing. Verify quantity, shipping and fit before ordering.
2. **Resolve the spring and running fits first.** No confirmed retail [return spring](#return-spring) has both the correct ends and force curve. Confirm the [press tests](#amazon-bronze-fit) and the supplier's cam finish before paying for the precision parts.
3. **Print once, then sort.** One [PA12 tree](PA12/C_spacer_tree.stl) contains six posts and four thrust collars. Select four and two respectively using the [clamped measurements](assembly.md#printed-spacers). Use metal backups only if needed. Keep the three thin thrust shims and two matched pickup shim stacks metal. Exact fine shims still need a source.
4. **Other loose items:** [screws, nuts, washers, optional mirror and bonding supplies](#screws-optics-and-pickup). Reuse the two M2 × 6 adjusters and nuts. Check their tips, driver reach and glass bonding. Reuse owned inserts and optics; do not buy a second set for the other back.

## Faster sleeve options

Four straight **4 ID × 7 OD × 4 long** oil-impregnated bronze sleeves, two per axis. Not thrust bearings. The [four Oilites](https://www.amazon.com/dp/B006AWJREC) are a comparison cost only: $8.72 + $6.70 shipping = $15.42 before tax, Dec 28 at the ordinary rate. No fast, free, verified direct replacement was found on Amazon US for 77494 on Dec 17. Do not buy two different sets.

1. **First choice to check locally:** [Motion 05663743, Isostatic AM-407-4](https://www.motion.com/products/sku/05663743). The listed material is SAE 841, ID 4.000–4.020, OD 7.019–7.040, length 4 ±0.12. [Branch pickup](https://www.motion.com/about-mi/support-center/faq/checking-out) is an option; confirm local stock, price, fees and collection date. Below $3.855 each with no handling fees beats the shipped Oilites. This is a nominal size match, not an approved installed fit. Possible OD interference in the existing H7 bore is **0.004–0.040**; screen against 0.008–0.038 and verify installed clearance under clamp as below. No plate change proposed for this test.
2. [BronzeBushings AM-407-4, 601015](https://www.bronzebushings.com/am-407-4-metric-oil-impregnated-sleeve-4-id-x-7-od-x-4-oal) lists the same nominal size. The live price was $5.02 each, **$20.08 before freight**, more than Amazon shipped. Verify the lot dimensions and [dispatch](https://www.bronzebushings.com/shipping); not a confirmed delivery date.
3. **Fast but not interchangeable:** [uxcell 4 × 6 × 4](https://www.amazon.com/dp/B0FH24YQXG), 50 pieces for $9.19 with free Dec 18 delivery shown at the time of checking. It leaves **1 mm diametral slack** in the Ø7 seats. Do not glue or shim it into the quoted plates. Using it needs two new bore pairs, new press-fit qualification, thrust checks and updated drawings. The nominal annular face shrinks from 25.92 to 15.71 mm² before chamfers; recheck OD6.06 printed collars and Ø7 shims. No shaft tolerance, installed ID or fit is established by the listing. Do not change the submitted RFQs on this basis.

## Amazon bronze fit

**Geometric clearance passed; running fit not established.** [AAM0407-04](https://www.amazon.com/dp/B006AWJREC) is SAE 841 oil-impregnated bronze, **4 × 7 × 4**, $2.18 each. Use four, two per axis, **instead of** the 3 mm Bowman set. The main assemblies keep Bowman as the reference. Both now give the extra millimeter room outward at the saddle, shell pocket and mirror hub. The thrust faces, cam and lens positions stay fixed.

The [manufacturer's data](https://oilite.com/product/AAM0407-04) give free ID 4.000–4.020, OD 7.020–7.040 and length 4 ±0.127. Beemer specifies a 6.98427 ±0.013 housing and a 3.91835 ±0.005 shaft. **Those are not the camera's Ø7 H7 seats and selected 3.988–3.990 shafts.** Do not assume the free ID is the installed ID or switch shafts to 3.918. In our seats the possible interference is 0.005–0.040. Keep the reference 0.008–0.038 limit as a rejection screen, not proof of retention.

- Ask the shop to approve this noncatalog fit **before** buying test stock. Use two scrap seats cut with the final tooling: 2 mm 304 stainless cover and 3 mm 304 bridge, with bore centers 4.75 and 4.50 from the nearest edge respectively. Measure the actual Ø7 H7 holes and sleeve ODs. Support each plate, press square to the [same inner face positions](assembly.md#prepare-the-two-plates-and-shafts) with a supplier-approved tool. Do not assume the Bowman fitting pin applies.
- Check for distortion and movement. Measure each bore after pressing at both ends in two directions. Repeat in the actual plates, with the bridge tightened. Require **0.010–0.012 diametral clearance** to the measured shaft at both supports and **0.08–0.12 axial float**. Reject loose, dragging or misaligned pairs. No sanding, reaming or glue on journals. If approval or either test fails, use the reference Bowman set and verify its installed fit too.
- The extended envelope at OD7.04, length 4.127, 0.02 seating error and 0.06 carrier drop leaves 0.643 to the mirror lock, 0.680 to the hub, 0.453 to the shell and 1.08 to the saddle. This is a CAD clearance check, not a guarantee of printed dimensions. Check the actual fit through travel before installing the glass.

## Pivots and contacts

**One [225-piece assortment](https://www.amazon.com/dp/B08MT3QPMB), $17.99 per pack** covers the four nominal pins. The seller lists 15 each of 4 × 10 (rocker), 4 × 16 (mirror), 2 × 6 (use two: follower and stop). Buy once, not once per pin. Use **Ø4 × 16 only** for the mirror spindle, top **Z85.75**. The raised assembly requires the full lower bearing engagement.

These are candidate blanks. The seller does not guarantee h7, hardness or polish. Inspect Ø4 to 3.988–3.990 and Ø2 to 1.990–2.000 with a micrometer along and across each pin. Require lengths within ±0.20 for the pivots and ±0.10 for the Ø2 pins and end breaks ≤0.30. Inspect for taper, flats and burrs. Reject binding, scoring or changed zero after cycling. If hardness or wear cannot be qualified, use the hardened alternatives below, particularly at the sliding follower. Do not abrade a shaft to size.

| Qty | Where it goes | Source and buying decision |
|---:|---|---|
| 4 | Two in the bridge, two in the cover | **Bowman AM 04 07 03**, straight oil-impregnated sintered bronze, **4 × 7 × 3**. [Search4Parts](https://www.search4parts.co.uk/product/am040703-4x7x3-metric-oilite-plain-bearing) lists £1.02 each, £4.08 for four or £4.60 for five. UK listing; confirm US delivery. [Henderson Bearings](https://www.ebay.com/itm/284309196667) lists the exact AM040703 option but warns it may not ship to the US. Do not use the listing's default size or price. |
| 1 each | Gold rocker; orange mirror arm | Ø4 × 10 rocker and **Ø4 × 16 mirror**. If sourcing separately, require hardened chamfered pins in those lengths. [MISUMI h7 reference](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf). Measure before assembly; h7 alone does not guarantee a fit. |
| 2 | Cam follower and parking stop | [MISUMI MSHHM2-6](https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM2-6), hardened Ø2 × 6. Fixed, not journal shafts. No third pin at the pushrod. Check chamfers and [installation heights](pins.csv). |
| 2 | Above rocker; below cam | Printed **4.04 × 6.06 × 3** collars. Metal fallback: [goBILDA 1502-0006-0030](https://www.gobilda.com/1502-series-4mm-id-spacer-6mm-od-3mm-length-4-pack/), **4 × 6 × 3**, $1.79 for four. Check free sliding, cam clearance and axial float. |
| 3 | Below rocker 0.20; below cam 0.40; above cam 0.20 | **4.1 × 7** thrust shims: exact assortment not verified. Trial substitute: four [WKOOA 4 × 7 × 0.20](https://www.wkooa.com/product/4x7x0-2-shim-washers-stainless-steel-round-metric-din988) ($9/100), two stacked for 0.40. The smaller ID is **not** an exact match; reject burrs or drag. Measure the full stack; adjust thickness to the actual float. |
| 4 | Bridge supports; number 0 carries the spring | Printed **2.09 × 4.10 × 7** posts. Metal fallback: [smooth aluminum spacers](https://www.ebay.com/itm/298254226428), select **2.1 × 4 × 7**, not threaded. Check clamped heights, square ends and eye freedom. No separate spring post. |

**Fit gate.** [Bowman dimensions](https://old.bowman.co.uk/bearing-selector?code=BI%2F4%2F7X3): OD 7.023–7.038 in Ø7 H7 (7.000–7.015); ID **after pressing** 4.000–4.012. Bush length 2.930–3.070. Set inner faces from [the assembly datums](assembly.md#prepare-the-two-plates-and-shafts), not flush by eye. Target **0.010–0.012 diametral** clearance at both ends of each shaft and **0.08–0.12 axial float** with all screws tight.

- For a measured 3.989 shaft, each installed bore must be 3.999–4.001 for the target, i.e. **4.000–4.001** within Bowman's range. Even a selected 3.990 shaft cannot meet that target above 4.002. The CAD pair (4.006 / 3.989) gives 0.017, not the preferred fit.
- The existing load model estimates 5.2 / 7.3 / 10.4 µm equivalent contact error at 12 / 17 / 24 µm diametral gap. **10 µm is the combined budget** including the cam. Neither catalog diameters nor a free-spin test prove f/4 accuracy. Check both directions on ground glass.
- The 4.004–4.009 fitting pilot is **not** the running shaft. [Vermont Gage 141115770](https://www.raptorsupplies.com/pd/vermont-gage/141115770) is a 0.1577 inch [Class X plus reference](https://vermontgage.com/assets/catalogs/2026-VG-Catalog-Update-Carbide/c53bebd4a9/961032025-R8-R110-4-15-26.pdf#page=10) (4.00558–4.00660). This is a diameter reference, not a press tool or a gauge for accepting 4.000–4.002 bores. If accurate metrology is unavailable, ask for measured parts and fitted-bore verification. Never ream at home or glue the running surfaces.

### Alternatives tested, not approved

- [Amazon 4 × 8 × 3](https://www.amazon.com/dp/B006AWJSN2) and [Motion AAM0408-03](https://www.motion.com/products/sku/05830283) are too wide. Ø8 would leave only 0.50 nominal metal at the rocker's top bridge edge. [The US Oilite fit table](https://oilite.com/product/AAM0408-03) also specifies a different shaft. Do not enlarge the seats.
- If US-only sourcing outweighs the bronze preference, [Avid MR74ZZ](https://www.avidrc.com/product/p/14/4x7x25-Metal) lists **4 × 7 × 2.5** at $1 each. These are rolling bearings, **not drop-ins**. Recheck ring retention, thin plate support, shaft fit, inner-race-only spacers, play and drag before any redesign. Do not reuse the bronze press fit.

## Return spring

**One required, not verified at retail.** [Current hook and eye](assembly.md#one-spring-on-the-shared-bridge-screw): ID4.40 eye on the OD4.10 bridge spacer, opposite end turned up 3.875 through the arm. Coil OD3.50, wire 0.40, free pitch 20.50. Nominal working pitch 26.42–30.44, tension 1.90–2.84 N. Verify at least 3.17 N capacity through the full 25.73–31.18 placement envelope and check end retention.

**First substitution to test:** [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) with **two revised attachments**. The [Lee catalog](https://www.leespring.com/sites/default/files/2023-03/lee-spring-catalog-us.pdf#page=247) gives OD3.18, wire 0.36, free length 15.88, initial tension 0.534 N and rate 0.245 N/mm. Its ordinary loops have roughly 2.46 clear diameter, cannot go over the Ø4 spacer and do not provide the upright leg. [Loop orientation is uncontrolled](https://www.leespring.com/sites/default/files/2023-03/lee-spring-catalog-us.pdf#page=7).

Force comparison only: assume the same line of action and moment arms, with [inside-loop length](https://www.leespring.com/sites/default/files/2021-02/extension-springs-lee-spring-us.pdf#page=2) equal to the original working pitch **minus 5.00**. This is a length target, not a hole offset. Using F = 0.534 + 0.245 × (length − 15.88), the existing return calculation at friction 0.20 (192 layouts, 1,450 positions, 16 anchor combinations, ±5% applied load) gives:

| Model | Minimum active return | Park return | Maximum push |
|---|---:|---:|---:|
| Current special ends | 11.56 gf | 10.57 gf | 2.74 N |
| Stock spring, assumed 5.00 reduction | 11.48 gf | 10.49 gf | 2.78 N |

This supports testing stock hardware, **not** buying it as a direct replacement. The mounts, loop orientation, actual force variation, clearance, travel and focus repeatability are unverified. No design change is included.

## Screws, optics and pickup

| Qty | Location | Retail route and check |
|---:|---|---|
| 4 + 4 | Front retainer, service cover | Bolt Depot [M2 × 4 #6809](https://boltdepot.com/Product-Details?product=6809) and [M2 × 5 #6844](https://boltdepot.com/Product-Details?product=6844), $0.06 each. |
| 4 + 4 | Bridge, finder support | Bolt Depot [M2 × 12 #6848](https://boltdepot.com/Product-Details?product=6848) and [M2.5 × 6 #6853](https://boltdepot.com/Product-Details?product=6853), $0.07 each. All four Bolt Depot types are 90° flat heads. The bridge and two right-hand support holes require the existing metal taps. |
| 5 | Housing clamp | McMaster [92010A111](https://www.mcmaster.com/92010A111/), M2 × 25, Ø3.8 countersunk head; check pack size. [Size cross-check](https://www.skdin.com/products/productid-0321FA00075). Use owned inserts: 13 M2 and 2 M2.5 total in the finder. |
| 2 + 2 | Mirror lock and vertical adjustment | **Owned [Kadrick M2 assortment](https://www.amazon.com/dp/B0DRCG3418)**: two 6 mm socket buttons and two M2 nuts. No additional packs. Check 0.40 pitch, flat bearing tips, Ø4 × 1.30 head envelope, 4 AF × 1.60 nuts and straight driver within Ø1.80. [Installation and trim](assembly.md#optics-and-trim). |
| 1 | Mirror, if not owned | [20 × 20 × 2 front-surface listing](https://www.ebay.com/itm/226960858814), select the 10-piece square option. Listing only: coating, thickness and optical flatness unverified. Existing lenses and splitter are not repeat purchases. |
| 2 each | Pushrod foot | The owned M2 × 12 buttons can replace the reference screws after a dry fit: 5.10 nominal projection past the nuts, no lock washer. Reference: Bolt Depot [M2 × 10 #6365](https://boltdepot.com/Product-Details?product=6365), [M2 nut #18057](https://boltdepot.com/Product-Details?product=18057), [washer #7364](https://boltdepot.com/Product-Details?product=7364). Confirm full thread and head clearance; supplier max head Ø3.98 vs CAD Ø3.80. |
| 8 nominal | Two matched pickup stacks | [Yokomo ZC-S350A](https://www.plazajapan.com/0639342218998/) 3.1 × 5 × 0.50, one 10-pack. **Fine trim not verified as a US kit**: [3 × 5 × 0.010 stainless](https://www.tsurugacorp.co.jp/shop/g/gW04001/?s_z=3), W00240010030005000, Japanese catalog only. Need matched stacks 1.10–2.90, in 0.010 steps, not eight identical shims alone. |

**US shim lead:** ask [MISUMI, CIMRS stainless rings](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2346_001.pdf#page=1) for **3 × 5 × 0.01** pickup increments and **4 × 7 × 0.20** thrust rings. Catalog options, not verified inventory. The latter are not nominal 4.1 ID: select for clearance and inspect seating. The catalog thickness tolerance is ±0.003 for 0.01 and ±0.03 for 0.20. Measure the two complete pickup stacks, not just the number of layers. Do not stack four nominal thrust rings without measuring float.

For the fixed metal joints only, [3M DP420 Black](https://www.digikey.com/en/products/detail/3m/DP420-BLACK/8635622) is a test candidate, not qualified for the park slot. [VC-3](https://www.vibra-tite.com/products/threadlockers/vibra-tite-vc-3-threadmate/) is only for adjustment drag; dry off the camera. Verify glass-to-PA12 bonding separately without lifting the mirror. Keep all adhesives off journals and optics. The [0.50 black PET optical spacer](cut_mm/C_aux_shim_low.dxf) and [2.00 soft lens gasket](cut_mm/C_main_gasket.dxf) are cut parts, not standard washers. No extra material goes on the printed shell seam.
