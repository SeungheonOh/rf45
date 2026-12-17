# Curved cam · fixed-pin trial

**Prototype only.** This is a separate partial finder assembly at infinity. It does not replace either camera or any order file. All lengths are mm in finder coordinates (+Y toward lens).

[Assembly STEP](curved_pin_trial.step) · [Cam STEP](cam_2mm.step) · [Rocker STEP](rocker_2p5mm.step) · [Reach and spring](selection.json) · [Gaps](clearance.json) · [Focus](accuracy.json)

![Top view with bridge and upper sleeves removed](preview.png)

The silver pickup runs against the **right** Ø2 steel pin on the gold rocker. The **left** Ø2 pin on the same rocker slides on the inside curve of the copper-colored mirror arm. Neither pin rotates in its hole. The only rotary supports are steel shafts in brass plain sleeves. Color distinguishes parts; the two flat arms are modeled as aluminum, not brass or copper.

![Underside without the service cover, showing the spring and both pins](spring.png)

In STEP, hide C_section and C_trial_bridge to inspect the arms, or C_trial_cover to inspect the spring. The STEP spring shows its working envelope; the render illustrates coils. The mounting pad, fastening and shim stacks include simplified envelopes, not production drawings.

## Why this reach

Both versions below use sliding pins. Reach means mirror pivot to follower center at infinity, not the moment arm or overall blank length. The comparison row is a kinematic conversion, not a second released part.

| | Original centers | Longer trial |
|---|---:|---:|
| Reach | 79.50 | 88.02 |
| Minimum effective normal lever | 46.87 | 53.56 |
| Peak mirror error per 10 µm normal error | 44.00″ | 38.51″ |
| Peak push / return pressure angle, 0–14 | 54.29° / 55.26° | 52.91° / 60.37° |
| Normal-error allowance with exact hole locations and zero | 33.13 µm | 35.44 µm |

The longer arm cuts peak angular sensitivity by 12.5%, but increases reverse pressure angle. At close focus, where the optical budget is tightest, the allowance grows by only **2.31 µm**. Nine longer geometries were screened, not globally optimized. The 89 and 90 mm candidates exceed the 62° return screen at detached park; 91 mm also fails the spring and wall screens. Only the chosen geometry was built in 3D.

- Rocker pivot (14.75, 13.75), mirror (75, 0), input (42.75, −0.75), follower (−13, 1.87). The [rectangular pickup](pickup.png) stays 6.20 wide at X 44.00 for 56.08 from the square end. The flat face stays at Y 0.25 at infinity. There is no eccentric. The spring and assembly holes stay in the mirror arm.
- The pin contact sweeps X 42.75–46.28 over the flat X 40.90–47.10 face. Its minimum distance from an edge is 0.82 nominal and 0.58 across the sampled calibrated pin and pivot offsets through park. This is the contact line, not the full pin diameter. Lateral pickup misalignment and any edge break consume that reserve.
- The cam is not the old roller profile. For each extension, rotate the pin center about the rocker shaft, undo the required optical mirror rotation, then offset that path along its normal by the actual 1 mm pin radius. The working curve extends over −0.90 to 14.70 of equivalent extension. Normal lens travel is 0–14; 14.49 is detached park only.
- The 35-solid assembly reimported successfully. Recovering first contact from the STEP edge at 1,401 focus positions gave 8.62522° full mirror travel and less than 0.005 arcsecond discrepancy. That is a numerical check, not build accuracy. At 58 nominal CAD poses both contacts closed without measurable overlap. The smallest screened noncontact gaps are 0.20 at the spring posts and 0.21 between follower and bridge. The stop clears by 0.217 at full focus. These are selected pair checks, not continuous collision certification.

## Spring and friction

Retain [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/). Move the cover post to (51, 3.75), the arm post to (71, 10) at infinity. The old anchors on this linkage predict a stall at high friction. The 216-pair search minimizes peak push at contact friction 0.20 subject to at least 0.010 N modeled return at 0.40. The selected posts were rechecked at 1,450 positions through park.

| Sliding friction at both pins | Peak rod push | Least return | Least return with old posts |
|---|---:|---:|---:|
| 0.20 | 0.766 N | 0.0394 N | 0.0041 N |
| 0.40 | 1.168 N | 0.0101 N | −0.0047 N |

These bounds use journal friction 0.10, 1 N·mm extra mirror drag, adverse gravity allowances 2.25/0.36 N·mm, ±5% spring force and 16 combinations of ±0.20 per post coordinate. Spring working length 20.85–23.46; peak 2.51 N versus rated 4.89 N. They do **not** include contamination, extra thrust friction, side loading, pin misalignment or measured breakaway friction. At high friction roughly 1 gram-force remains; check return with the actual spring and with the camera tilted.

## Focus and calibration

The 50 µm limit is on-axis f/4 defocus blur, not total image quality. The model uses a 65 mm lens, 150 mm RF base, 0.060 register/lens-fit allowance, 0.037 input drift and 0.000423 rad mirror/observer allowance. With nominal gravity-neutral loads at friction 0.20 the connector bends up to 30.3 µm and the blade 10.9 µm; the **difference** on reversing adds up to 4.36 µm equivalent blur (9.61 µm at 0.40). The elastic screen uses the actual blade sections and a linear beam approximation; rocker compliance, wear and brass running play are not independently guaranteed.

| Residual error normal to cam | Two-point / 0.05 shim increments | Three-point / 0.01 effective increments |
|---|---:|---:|
| 5 µm | 48.11 µm | 45.66 µm |
| 10 µm | 50.09 µm | 47.86 µm |
| 15 µm | 52.30 µm | 50.06 µm |
| 20 µm | 54.51 µm | 52.27 µm |
| 50 µm | 67.79 µm | 65.51 µm |

Maximum modeled blur across 192 signed coordinate cases (±0.025, ±0.05, ±0.10 on relative pivot and each pin vector), including an adverse reversal at friction 0.20. These are sampled corners, not a guaranteed bound. Calibration compensates fixed geometry first; residual means the combined **remaining** error from local contour variation, shaft seating, pin diameter, play, etc. It is not an allowance for each part. The calculation assumes the chosen shim and mirror phase can be set precisely and does not re-solve friction or collisions at every perturbed geometry.

1. Confirm actual optical infinity at the film plane before setting the RF. Temporarily fixture shafts and both pins square to the plates. Fit the measured pair of sleeves on each shaft coaxially. Bond only stationary sleeve ODs and fixed shaft/pin joints; keep adhesive off running surfaces. Fit the spring eyes before closing the bridge. Check end float and full bearing land on the contact pins after chamfers.
2. Start with a 2.00 pickup shim stack. Clock the mirror carrier on the spindle to set horizontal infinity; keep the vertical screw for vertical alignment. Check 7 and 14 mm extension against independent ground-glass targets. Change both pickup shim stacks equally, reset infinity and minimize the larger residual expressed in equivalent extension. The fine option requires measured foil or shim pairs in 0.01 increments; it is not part of the production BOM. The model needed up to ±0.58 shim change and 0.355° clocking.
3. Set the park stop last, before bonding it. Check the rocker is clear through 14 and supported at detached park. The fine case needed up to 0.316 adjustment in the ±0.385 slot. Check return and patch alignment at intermediate distances from **both** directions. A constant bias can be calibrated; a local bump or stick-slip cannot.
4. Hold the build if the motion sticks, the patch changes with orientation, or measured defocus exceeds the target. A smooth-looking laser edge is not proof of accuracy. [JLC's sheet guidelines](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) list ±0.10 mm cutting tolerance, not a 10 µm profile guarantee. Deburr without flattening the curve, check the running edge and reject a poor blank rather than trying to calibrate out waviness.

## Loose-part fit targets

- One flat 2.00 cam and one 2.50 rocker. Ø4.15 and Ø2.15 holes allow fixture bonding; they are not precision locating bores. Check actual clearance against the chosen retaining compound. Use the measured shaft and pin diameters for final fitting.
- Steel Ø2 × 6: four (input, follower and both spring posts). Ø2 × 8: one stop. Ø4 × 10 and Ø4 × 15: one rocker shaft and one mirror spindle. These are the existing MSHHM size families in pins.py. STEP uses nominal contact diameters.
- Four brass sleeves, modeled ID 4.02 × OD 7 × 2, with **running** fit on the steel, not an interference fit. Paired thrust packs ID 4.1 × OD 6: rocker 0.45 below / 3.85 above; mirror 4.40 below / 0.40 above. Select measured pack totals to leave roughly 0.10 total axial float per shaft. Exact sleeve stock, assembled fit, thrust stacks and pin retention remain unverified. A change of load direction can consume the full diametral clearance; do not assume it stays below the residual budget.
- The shell relief, cover, bridge, existing mirror stage and pickup are shown for fit. This is not a complete camera BOM or an order-ready laser package.

Run **python pin_cam.py**, **python pin_parts.py**, then **python pin_accuracy.py** from the repository root using the project CAD environment. These write only this study directory.
