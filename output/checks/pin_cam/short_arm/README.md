# Direct pushrod and monotone mirror cam

[Assembly STEP](curved_pin_trial.step) · [Infinity](infinity.png) · [Close](close.png) · [Spring underside](spring.png) · [Geometry and forces](checks.json) · [Tolerance sweep](limits.json)

**Separate fit study, not the production pack.** The worst sampled f/4 defocus blur was **49.27 µm against 50 µm allowed**. This requires calibration, an actual combined residual of at most 10 µm at the cam and sliding friction of 0.20 as modeled. It is not a promise for an as-cut laser edge. The remaining 0.73 µm is film blur margin, not additional part tolerance.

![Direct rocker and mirror cam at infinity](infinity.png)

## Geometry

The left Ø2 × 6 follower moves to (−3.29133, 0.12) at infinity, in finder-local mm. The new point was solved so the pin envelope ends horizontal, rather than trimming away a working contact. The mirror arm rises continuously along its working edge into a **43.07 mm straight span**. Across 15,601 samples of the reimported edge, including overtravel (−0.90 to 14.70 mm), there was no reversal or dip. The outer edge follows at 4.90 mm normal width before the hub blend. The 1.20 mm deep rounded nose is outside the working edge.

| Metric | Longer pin trial | This trial |
|---|---:|---:|
| Mirror axis to pin at infinity | 88.02 mm | 78.29 mm |
| Exit slope | −21.11° | 0° |
| Drop from crest to straight span | 1.143 mm | 0 mm |
| Peak forward / return pressure angle | 52.91° / 60.37° | 57.22° / 52.18° |

The slope where the cam meets the straight span is **not** the pressure angle. The shorter reach increases forward pressure angle but improves return. The rocker pivot (14.75, 13.75), mirror axis (75, 0), input center (42.75, −0.75), adapter, optical layout and finder envelope stay put. The 6.20 mm rectangular pushrod bears directly on the rocker's solid R3.50 end; there is no input pin. The rod holds infinity and the spring returns the linkage toward close focus.

The revised 9 mm return flange extends farther along the connector. Raising the two pickup screw centers from Z 44/52 to 55/65 reduces modeled compliance from 0.05732 to 0.01637 mm/N (3.50× stiffer) without adding hardware. The pickup cleared the modeled shutter and left at least 4.45 mm to the four Ø7.6 mm driver paths.

## Parts and assembly

- [Mirror arm STEP](cam_2mm.step) / [DXF](cam_2mm.dxf): 2.00 mm aluminum. [Rocker STEP](rocker_2p5mm.step) / [DXF](rocker_2p5mm.dxf): 2.50 mm aluminum. Inspect both running edges for waviness, taper and burrs. Do not file the curved face flat.
- [Connector STEP](connector.step) / [blank DXF](connector_blank.dxf) and [pushrod STEP](pushrod.step) / [blank DXF](pushrod_blank.dxf): 1.50 mm stainless, one 90° fold each, inside R1.25, K 0.42, nominal allowance 2.953 mm. Confirm bend deduction and squareness with the shop. DXFs are 1:1 mm cutting references; use formed STEPs and the STEP cam curve for inspection, not polyline facets.
- Hide C_section and C_trial_bridge to see the arms, or C_trial_cover for the spring. The STEP includes a section of the finder, not the entire camera. Introduce the rod through the front window above the [cover](cover.step). Check shaft alignment and end float with the brass sleeves installed. Bond only fixed joints; do not bond moving journals.
- One extension spring, opposite open legs, no posts. Fixed cover hole (38, −11.50); moving arm hole (15.55, 7.35) at infinity. Both Ø2.00. Fit the downturned hook in the cover at park, extend in a fixture, lower the arm onto the upturned hook, then install the bridge. Each leg enters 1.60 mm. The STEP spring is a clearance envelope.
- **Spring sourcing hold:** no stock match or end retention verified. Model: Ø0.40 wire, Ø3.50 outside, 35 turns, free leg spacing 18.70 mm, 0.50 N initial tension and 0.24245 N/mm rate. Required spacing 22.56–28.47 mm, peak estimated load 3.01 N. Confirm legs, load, fatigue and retention with the actual part. The insertion check sampled 11 heights per end, not twisting or shock.

## Bench calibration

1. Confirm true optical infinity at the film plane with the actual adapter and back. Start with two equal 2.00 mm pickup shim stacks. Set mirror horizontal phase at infinity midway between the two approaches. Use the vertical adjustment only for patch height. Do not permanently fix phase or the stop yet.
2. Check ground-glass coincidence at 7 and 14 mm extension. For each point use the larger absolute error on the two approaches in equivalent lens extension, not raw mirror angle. If measuring mirror angle, divide by the local angular slope. Select the equal shim pair minimizing **max(error at 7, 1.20 × error at 14)**. The weighting selects the shim, not a relaxed acceptance limit. Use measured 0.010 mm steps (modeled stack range 1.10–2.90 mm), resetting infinity after each change.
3. Adjust the detached stop last for park at 14.49 mm. The mixed cases required up to 0.359 mm of the ±0.385 mm adjustment and retained at least 0.213 mm clearance at 14 mm. Check actual stop clearance before bonding.
4. Repeat at intermediate positions in both directions, including with the camera tilted. Reject sticking, spring unseating, patch jumps, or on-axis f/4 defocus blur above 0.050 mm. If you cannot resolve the required shim or edge error, verify against the actual film-plane result rather than assuming a pass.

## Verification and limits

- Reimported 47-solid STEP: 8.62522° mirror motion over 0–14 mm, peak nominal angle deviation below 0.005 arcsecond at 1,401 points. This checks the mathematical profile, not fabrication accuracy.
- Both contacts closed without measured overlap at 58 nominal poses including detached park. Minimum selected noncontact gap 0.21 mm from pin to bridge. Sampled angular extremes from 192 calibrated layouts left at least 0.335 mm to the case and 0.373 mm to the thrust washer. Those checks rotate the arm in a nominal housing; they are not a worst-case stack of all manufactured dimensions.
- Placement means independent ±0.10 mm X/Y errors on the relative pivot position, rocker input vector and follower vector. Residual means ±0.010 mm **combined normal error after calibration**, not per part. The model also includes 0.060 mm register allowance, 0.037 mm input drift and 0.000423 rad angular allowance. The focus sweep uses nominal elastic loads, not the force scatter extremes.
- At sliding friction 0.20 the mixed sweep covered 729 three-level layouts plus 3,840 seeded near-boundary layouts at 1,401 extensions each. Worst loaded blur: **49.00 µm push**, **49.00 µm return**. A separate geometric calibration with the full modeled reversal difference gave **49.27 µm** at 14 mm. These estimates are alternatives, not additive. This is a sampled screen, not proof over the entire tolerance domain.
- Force screen: 1,450 stations, 192 signed placement cases, 16 anchor combinations (±0.20 mm), ±5% spring tension, 0.10 journal friction and adverse gravity. At 0.20 sliding friction the minimum return was **11.48 gf** in use and **10.49 gf** at park, against a 10 gf test threshold. Peak push was **2.72 N**. Actual breakaway friction and wear remain unmeasured.
- At 0.40 sliding friction the study **fails**: 6.50 gf return and 64.44 µm reversal blur. Even at 0.20, 15 µm residual instead of 10 µm produced 51.67 µm reversal blur in the signed cases. Raw laser cutting alone does not establish the required residual.

Rebuild from the project root in the CAD environment: `python short_arm.py` then `python short_limits.py`. The first exports the parts and checks the reimported geometry; the second checks calibration and the 50 µm limit.
