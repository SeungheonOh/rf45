# TOYO / 65 · rangefinder shopping list

One finder for either back · US retail check, 2026-12-17 · dimensions in mm, sleeves listed ID × OD × length. Quantities are installed, not pack sizes. Prices and delivery are snapshots before freight and tax. No order placed. [Hardware](hardware.csv) · [Fabrication files](manifest.csv) · [Partial budget](budget.md)

## What to source first

1. **One pack per type.** One [mixed pin kit](https://www.amazon.com/dp/B08MT3QPMB) ($17.99 earlier listing) and one [uxcell 50-pack](https://www.amazon.com/dp/B0FH24YQXG) ($9.19) total **$27.18** before freight and tax. Select **4 mm bore × 6 mm OD × 4 mm length**. Install four; the rest cover test presses and sorting.
2. **Resolve the spring and running fits first.** No confirmed retail [return spring](#return-spring) has both the correct ends and force curve. Confirm the [press tests](#amazon-bronze-fit) and the supplier's cam finish before paying for the precision parts.
3. **Print once, then sort.** One [PA12 tree](PA12/C_spacer_tree.stl) contains six posts and four thrust collars. Select four and two respectively using the [clamped measurements](assembly.md#printed-spacers). Use metal backups only if needed. Keep the three thin thrust shims and two matched pickup shim stacks metal. Exact fine shims still need a source.
4. **Other loose items:** [screws, nuts, washers, optional mirror and bonding supplies](#screws-optics-and-pickup). Reuse the two M2 × 6 adjusters and nuts. Check their tips, driver reach and glass bonding. Reuse owned inserts and optics; do not buy a second set for the other back.

## Amazon bronze fit

**Rev B6, quote only.** The [uxcell listing](https://www.amazon.com/dp/B0FH24YQXG) specifies nominal dimensions and sintered bronze, not a guaranteed OD oversize or installed clearance. Both cameras now use 4 × 6 × 4. Use the [service cover](step/C_flush_service_cover.pdf) and [bridge](step/C_bearing_bridge.pdf) as a pair. No Ø7 sleeves.

1. The shop finishes two Ø5.50 laser pilots in **each** plate to Ø6 H7 through ([ISO band over 3 through 6](https://manufacturingprocesses.org/charts/iso-286-fits-tolerances), 6.000–6.012). This is a provisional housing size, **not** a guaranteed press fit. Measure actual OD and seat in two directions. A true 6.000 sleeve in those bores has zero interference to 0.012 play. **Do not release** if the lot is not suitably oversize. Have the shop size seats to the lot if necessary; do not shim, glue or hammer loose sleeves.
2. Prove retention and bore contraction using samples in both 2 and 3 mm 304 offcuts finished like the plates. Reproduce the thin edge: 4.75 and 4.50 nominal center-to-edge respectively. Have the shop confirm the interference and press tooling for this 1 mm wall. Do not import the old thick-wall press limits or pilot. Reject rotation, axial migration, cracks, distortion or ovality. Do not enlarge holes by hand.
3. Use a supported vise and approved guided tool with depth stops. Follow [thrust setup](assembly.md#prepare-the-two-plates-and-shafts). Measure installed ID at each end in two directions and recheck with the bridge tightened. A 3.989 shaft needs **3.999–4.001** installed ID at both ends for **0.010–0.012 diametral** clearance. Use suitable comparative gauges; ordinary calipers cannot qualify this. Keep journals clear of adhesive. Reject drag or rocking.
4. CAD screens up to Ø6.04 × 4.10, ±0.02 seat location and 0.06 carrier drop. These are **not** permissible press dimensions. Remaining gaps: shell 0.48, lock 0.67, hub 0.92, saddle 1.58 mm. Measure the actual samples, including chamfers. A flat annulus from Ø4.40 to Ø5.60 gives 9.42 mm² of thrust land. Keep the three metal shims and both printed collars. The Ø7 shims are not sleeves.
5. The loaded model predicts about 4.37 / 5.25 / 7.43 / 10.49 µm equivalent normal error at 10 / 12 / 17 / 24 µm diametral gap. The entire drive including the cam has **10 µm combined** after calibration. Retest free return and focus from both directions under clamp.

## Pivots and contacts

**One [225-piece assortment](https://www.amazon.com/dp/B08MT3QPMB), $17.99 per pack** covers the four nominal pins. The seller lists 15 each of 4 × 10 (rocker), 4 × 16 (mirror), 2 × 6 (use two: follower and stop). Buy once, not once per pin. Use **Ø4 × 16 only** for the mirror spindle, top **Z85.75**. The raised assembly requires the full lower bearing engagement.

These are candidate blanks. The seller does not guarantee h7, hardness or polish. Inspect Ø4 to 3.988–3.990 and Ø2 to 1.990–2.000 with a micrometer along and across each pin. Require lengths within ±0.20 for the pivots and ±0.10 for the Ø2 pins and end breaks ≤0.30. Inspect for taper, flats and burrs. Reject binding, scoring or changed zero after cycling. If hardness or wear cannot be qualified, use the hardened alternatives below, particularly at the sliding follower. Do not abrade a shaft to size.

| Qty | Where it goes | Source and buying decision |
|---:|---|---|
| 4 | Two in each metal plate | [uxcell B0FH24YQXG](https://www.amazon.com/dp/B0FH24YQXG), straight sintered bronze, **4 × 6 × 4**, from the one pack above. Test the lot first. |
| 1 each | Gold rocker; orange mirror arm | Ø4 × 10 rocker and **Ø4 × 16 mirror**. If sourcing separately, require hardened chamfered pins in those lengths. [MISUMI h7 reference](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf). Measure before assembly; h7 alone does not guarantee a fit. |
| 2 | Cam follower and parking stop | [MISUMI MSHHM2-6](https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM2-6), hardened Ø2 × 6. Fixed, not journal shafts. No third pin at the pushrod. Check chamfers and [installation heights](pins.csv). |
| 2 | Above rocker; below cam | Printed **4.04 × 6.06 × 3** collars. Metal fallback: [goBILDA 1502-0006-0030](https://www.gobilda.com/1502-series-4mm-id-spacer-6mm-od-3mm-length-4-pack/), **4 × 6 × 3**, $1.79 for four. Check free sliding, cam clearance and axial float. |
| 3 | Below rocker 0.20; below cam 0.40; above cam 0.20 | **4.1 × 7** thrust shims: exact assortment not verified. Trial substitute: four [WKOOA 4 × 7 × 0.20](https://www.wkooa.com/product/4x7x0-2-shim-washers-stainless-steel-round-metric-din988) ($9/100), two stacked for 0.40. The smaller ID is **not** an exact match; reject burrs or drag. Measure the full stack; adjust thickness to the actual float. |
| 4 | Bridge supports; number 0 carries the spring | Printed **2.09 × 4.10 × 7** posts. Metal fallback: [smooth aluminum spacers](https://www.ebay.com/itm/298254226428), select **2.1 × 4 × 7**, not threaded. Check clamped heights, square ends and eye freedom. No separate spring post. |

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
