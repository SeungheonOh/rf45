# TOYO / 65 • Home build and JLC quote guide

**M65 HOLD:** [print the flange check at 100%](M65_fit.pdf). Do not order the chambers, fork, grip straps, pickup, board or flange fasteners from these files. Their reference Ø90 × 2 layout does not match the covered-hole flange. The coupon does not qualify this joint.

**Buy the fit sample first. Do not buy a complete untested set.** This is a prototype, not a released kit. No paid assembly or hourly charge. One common front, fork, grip and rangefinder serve either receiver. `Instax` means LomoGraflok. All sizes in mm.

[Printable order card](order_card.pdf) · [Single-file upload list](upload_list.csv) · [JLC quote lines](jlc_quotes.csv) · [Hardware](hardware.csv) · [Screw order](fasteners.md) · [Bench build](stock_drive.md) · [Inspection sheet](inspection_template.csv)

### Reference estimates before receiver rotation • 15 December 2026

Quantity one each, USD before shipping and tax, no cosmetic upgrades. [JLC3DP](https://jlc3dp.com/3d-printing-quote) gave $3.64 for the sample, $38.31 for both finder halves, $48.19 Toyo and $37.23 Lomo (standard, 3201PA-F SLS nylon, default bead blasting, no threads). [JLCCNC](https://jlccnc.com/cnc-machining-quote) displayed $230.21 standard or $200.12 economy for **six loose RF drive parts**. Each CNC model had its matching drawing attached. No RFQ or order submitted.

| Selection | Actual print lines, no coupon | Plus six economy CNC lines and one coupon |
|---|---:|---:|
| Toyo | $86.50 | $290.26 |
| Lomo | $75.54 | $279.30 |
| Both sharing one finder | $123.73 | $327.49 |

**Partial comparison only.** No front board, rod, sheet parts, wood, holder hardware, bearings, pins, fasteners, springs, seals, adhesives, existing kit or tools included here. No paid assembly. Do not add older totals to this table. Actual fitting requirements may change prices. JLC's tightest selectable boxes in this quote were ±0.02 on aluminium and ±0.05 on stainless. Those do not meet the tightest drawing callouts. Require confirmation of seat limits, profile, taps and material condition; **file accepted by uploader does not mean accepted by a machinist**. See the per-part status in the CSV.

## 1 • Check the inserts and coupon

[Amazon B0D2KB8743](https://www.amazon.com/dp/B0D2KB8743) is [indexed as the 3DZWMAN 380-piece kit](https://pricehistory.app/p/heat-set-insert-tools-kit-brass-nuts-N5UE5xmb). The dimensions are from a [build using that kit](https://joulvo.com/docs/printing), **not** a manufacturer tolerance drawing or a measurement of your box. Check lengths, largest knurl diameters, thread pitches and iron tips before buying parts. Do not substitute a different length because the thread name matches.

| Thread | Brass length × max Ø | Printed pilot Ø | Blind depth | Installed count |
|---|---|---:|---|---|
| M2 × 0.4 | 3 × 3.2 | 2.9 | 4.0 cover / bezel; 5.90 upper clamps; 4.65 guides | 18 RF + 4 Toyo |
| M2.5 × 0.45 | 4 × 4.0 | 3.6 | 5.20 | 4 RF fork |
| M3 × 0.5 | 4 × 4.2 | 4.0 | 5.30 | 4 Lomo |
| M4 × 0.7 | 5 × 5.0 | 4.6 | 6.50 | 4 per chamber |

Use [coupon STL](00_heatset_coupon.stl), 48 × 36 × 9, quantity one, 1:1 mm, same nylon/process as the final pieces. Request the same build orientation where feasible. **No vendor threads**, dye, smoothing or extra finish. The recessed corner goes at upper left, holes facing you. Left to right: M2, M2.5, M3, M4. Top row −0.10 pilot diameter, middle nominal, bottom +0.10. See [hole map](coupon.csv). Allow three additional inserts per size. The coupon tests a process, not the thin local walls or grip loads. Never apply heat-setting instructions to a cured resin print.

1. Clean out powder, measure actual bores and depths. Start with the middle row; use the larger or smaller comparison as needed. With the matching installation tip, support the print on a flat surface, start square, use the insert/tool maker’s procedure for the actual nylon, and stop flush. Do not push through. Let cool before threading. Reject split walls, rocking, spun inserts, blocked tails or raised lips.
2. Check screw tips with representative stack thicknesses. Try repeated removal and a sacrificial pullout test. Choose the bore by measured fit, not appearance. If nominal fails, change only the selected `heatsets.*.pilot` in the project's `design.json`, regenerate, repeat the geometry checks and verify again. Don't scale the whole part. A change in insert **length or knurl OD** needs a fresh depth, wall and screw review.
3. On bare production prints set the threaded inserts before glass, seals, metal hardware or bearings. First the upper clamps at the split, cover seats from the lower rebate, fork from below, two bezel sites per half from the scene side. Do the rear guides or keepers from the back, M4s from the front. Keep datum surfaces clean; check again for distortion. Thread each screw by hand with its correct stack. Require no protrusion, ≤0.10 recession and ≥0.30 actual bottom clearance after setting.

[38-site audit](heatsets.csv) gives assembly coordinates and press directions. STEP insert bodies represent the pilot-sized occupied core after setting, **not** purchasing dimensions. The prints have a short 45° entry, open at brass OD +0.10. Nominal checks: pilot depth at least length + two pitches, 1 mm stock along the straight pilot and at its floor, ≥1.30 radial stock outside the full knurl from 0.30 deep to its end, and 12 mm axial access at brass OD +1 on each unassembled part. Verify actual tip and barrel clearance. The [SPIROL design guide](https://www.spirol.com/assets/files/ins-wp-how-to-design-the-proper-hole-for-heat-ultrasonic-inserts-us.pdf) suggests boss diameters 2–3× insert OD. The M4 chamber sites and M3 Lomo feet have less than 2× in some directions. These compact seats need pullout and distortion checks **on the actual part**. Proof the whole grip stack under a dummy load before carrying glass. Wood uses separate M6 inserts, not this kit.

## 2 • Freeze the stack before buying housings

Use the real back with film seated. Measure **H** from the body-facing flange face to the Copal shoulder at infinity and full extension with the chosen board, **S** compressed fork gauge and **F** loaded setback from the receiver face. In the Ø82 study both grip roots sit behind the flange, between it and the fork. Measure **G** at each clamped root. Required chamber depth = **70.80 − F − H − S − G**; count one root at each bolt. The old 21.00 / 35.00 stack does not establish H. With an assumed H of 24.00 and S and G each 1.50, Toyo F = 4.82 gives 38.98 and Lomo F = 24.22 gives 19.58; these are not order dimensions. Check vignetting. Never add a second 19.40 spacer. Confirm 14.00 translation with no rotating pickup, the actual bolt circle, bore and head seats, shutter clearance and board clocking. These hardware dimensions are estimates, not measurements. Viewed from behind, both Toyo slides and holder withdraw left; the full-height stop is on the right. Fit Lomo with exit down, control side left. Both grooves are at X=−70. Verify both Toyo faces, the actual Lomo rib, slots, registration and ejection before buying either chamber. Keep 100 mm clear below, replace the slide and detach before ejection per the manual. Recalculate before ordering if different.

[HP PA12](https://jlc3dp.com/help/article/pa12-hp-nylon) and [3201PA-F](https://jlc3dp.com/help/article/3201PA-F-Nylon) general tolerances are much wider than the **±0.040 loaded register**. Check at the centre and corners at both stops, both grip orientations and after reseating. A print quote cannot promise this fit. Test opacity with actual film. Do not try to correct bad register with the finder.

## 3 • Order loose parts, not assemblies

Unzip `DIY_JLC.zip` locally. Use `upload_list.csv` inside it. Upload **one listed model at a time**, not this ZIP. Use common rows once plus Toyo and/or Instax. Purchase only those rows whose prerequisites pass. The ZIP has one representation per item, not both a blank and its finished equivalent.

- [JLC3DP](https://jlc3dp.com/3d-printing-quote): two `stl/C_shell` files plus one `alternatives/*_relieved.stl` per back. No stock chamber duplicate. Check powder removal, seats and actual measured glass. The 22 shared brass inserts replace plastic threads. Use only the **138.80 × 32.35** cover and matching shell halves in this set.
- Sheet (**hold the old hole patterns and forming stations**): two copies of the **same** 1.50 annealed stainless grip DXF, raw laser only. Flip one and twist by hand; use [forming stations](grip_stations.csv). One fork flat, four underside countersinks to actual heads before hand forming; [drawing p.3](critical_fits.pdf#page=3). No CNC on the grip arms. Two keeper cuts for Lomo; two pull bars and one pressure frame for Toyo. No duplicate mirrored SKU. Foam and PET are separate soft sheet profiles, not metal or 3D prints.
- [JLCCNC](https://jlccnc.com/): request individual **uncoated** metal parts with the individual drawing listed in the manifest, not a full camera. The board stock STEP needs the [M65 × 1 thread drawing](A_pickup_lensboard_thread.pdf). The owned adapter alone has no indexed pickup. [General CNC defaults](https://jlccnc.com/help/article/cnc-machining-design-guideline) do not cover these RF fits. Get explicit acceptance of the [critical drawing](critical_fits.pdf), especially stepped bearing shoulders, H7 bores, M1.6 and M2 taps, eccentric offset, thin mirror lands and cam profile. Smooth cylinders do not communicate threads. Do not buy a cheaper unthreaded proxy.
- Buy the [pins and bearings](stock_drive.md#shopping-list) loose. Confirm bearing shoulders, loaded runout, slip and return before fixing the joints. The revised spring calls for 7.90 mm installed mean diameter at infinity, at least 0.05 mm actual running clearance to the lower spindle bearing, axial tails, 14.00–16.26 N·mm over the working stroke, and very little axial space. No stock drop-in has been confirmed. A similar OD alone is **not** enough. The [installed geometry](retention.json) is not a free winding drawing.
- Keep the final cam on hold until real lens extension and loaded roller data are known. Request a 0.003 normal profile limit, not a blanket tight tolerance. The other 0.003 is for the loaded output roller. A rough laser profile is not a substitute. Inspect the end blends: no burr or high spot may take over contact through park. The [setup sheet](cam_setup.csv) and project `asbuilt.py` allow refitting before purchase. Do not pay for separate rough stock as well as a finished cam.

## 4 • Assemble and calibrate

Use the [fastener order](fasteners.md), [pin card](pin_card.pdf) and [two-point procedure](stock_drive.md#two-point-calculator). Lock H before setting hub yaw. Never judge the coupling only at infinity. Check independently at middle, near and full travel from both directions with the lid installed. Check vertical drift, binding, play, open-lens focus, dark slide travel and light tightness. Check actual film at f/4. The [smooth machining-file sweep](adjusted_sweep.json) predicts up to 0.04971 mm blur against a 0.050 mm limit with ±0.008 pickup residual. That is too little margin to assume physical acceptance. Verify the actual loaded camera.
