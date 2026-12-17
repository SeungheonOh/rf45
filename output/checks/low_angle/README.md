# Sliding-pin finder · pressure-angle comparison

**Prototype A first:** put a fixed Ø2 pin on the long mirror arm and a straight, hand-finished edge on the short arm. The angle improves considerably when pushing toward infinity; it gets **worse** when the spring drives toward close focus. Moving both ends of the existing spring restores positive return in the tested friction range, but does not change the angles. This is a separate study, not a replacement for the production roller mechanism or an order pack.

[Open the STEP at infinity](drive_study.step) · [Motion and loads](motion.json) · [Sampled clearances](clearance.json)

![Pin locations, pressure angles and effect of moving the spring](comparison.png)

## How much angle is too much?

Pressure angle here is between the contact normal and the direction the **driven part** moves at the touching point. The useful fraction of normal force, before friction, is its cosine. It is not the visual angle of the edge on screen. Pushing the rod inward drives the mirror; when the rod retreats, the spring drives the short arm back. The two pivots give different angles at the same contact.

| Peak over 0–14 mm | Earlier 62 mm trial | A · mirror pin | B · short-arm pin |
|---|---:|---:|---:|
| Rod pushing toward infinity | 61.18° | **38.50°** | 39.80° |
| Spring returning toward close | 39.62° | **57.25°** | 57.25° |
| Useful push fraction at worst angle | 48% | 78% | 77% |
| Nominal peak on-axis f/4 linkage blur | — | **6.84 µm** | 45.75 µm |

The earlier 60.73° number used the pin **center**. Using the same center convention gives 37.66° for A. This table uses the surface a millimetre away instead. A's push angles at 0 / 7 / 14 mm are 38.50 / 25.74 / 9.54°; return angles are 29.76 / 41.96 / 57.25°. Neither new trial stays under 40° in both directions. With geometry scatter through detached park, A reaches 39.35° on push and 59.89° on return.

B was optimized separately, not just flipped around A's pivot. Sixteen starts, then constrained peak-error refinement, with a 39.8° push ceiling, 57.25° reverse ceiling, 45° input ceiling and a bounded pickup lane. B returns more firmly with A's posts (nominal minimum +0.049 N at μ = 0.40), but already reaches **59.76 µm** after adding just 0.040 mm loaded register and 0.020 mm lens-fit error in the unfavorable direction. Its sliding direction also reverses during travel. B was rejected at the planar stage, not built in STEP. This is a comparison of the geometries found, not proof that every swapped layout fails.

## What's in the STEP?

![Bridge lifted: gold input rocker, copper mirror arm, silver adjustable shoe, spring and mirror](preview.png)

![Underside with the cover and supports hidden: the dark contact pin is at lower left, on the copper arm](contact.png)

Coordinates in mm in the finder frame, +Y toward the lens. The fixed mirror axis is (75, 0).

- Gold short arm: pivot (25.292, −5.695). The input pin starts at (47, −9). Keep the bent strip and lens fastening; extend only its nose by 10.5 mm to Y −8, centered at X 45.6 with a 6.8 mm face. The tip offsets 1.6 mm from the old strip center. Minimum sampled contact-center reserve through park is 1.13 mm before extra pad placement and corner errors.
- Copper arm: pin starts at (23.606, 13.900), 53.24 mm from the shaft. Its effective moment arm increases from 42.15 to 52.66 mm during focus. The straight face spans stations 4.0–18.5 mm; the pin uses 5.57–16.84 mm including sampled deviations and park. The nominal face contact has 1.4 mm vertical overlap before chamfers.
- Silver shoe: the pin is fixed to the shoe, not a roller. Three slots in the arm allow ±0.85 mm along the arm before clamping. Two [M2 × 5 button-head envelopes](https://www.accu.co.uk/socket-button-screws/155031-SSB-M2-5-A2-BL) underneath with [M2 hex nuts](https://www.rcfastener.com/documents/RC_Specs/Metric_Hex_Nut_DIN934.pdf) above. Assumed Ø3.5 × 1.3 heads and 4 AF × 1.6 nuts. This requires two-sided access **off the deck**. Check actual hardware, grip on the slots, locking, pin retention in the 1 mm shoe and adjustment repeatability. No adjustment while the camera is closed.
- Four plain brass sleeve **envelopes** (Ø4.02 × 7 × 2), steel shafts, no rolling bearings. Fix the sleeves in the support plates and shafts to the arms, not shafts to sleeves. The drawn running fit is illustrative, not a verified stock pairing. The mirror, release and shaft hardware are simplified; the STEP includes a partial housing with revised local clearance cuts and bridge, not a drop-in for the production shell. The spring cylinder is its clearance envelope; the turns in the pictures are illustrative.

## What moved on the spring?

Fixed post **(58, −10.75)**, moving post at infinity **(70, 12)**, same [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) model. Of 192 pairs, 46 passed the endpoint screen. Minimize worst push at μ = 0.20 subject to at least +0.010 N return at μ = 0.40, 16 combinations of ±0.20 mm in both post coordinates and the spring limits. Recheck the selected pair over 1,450 positions, 0–14.49 mm. Modeled length 25.44–28.39 mm including pin diameters, peak load 3.78 N against 33.655 mm / 4.893 N model limits. The 0.010 N screen is a comparison criterion, not an assembly safety factor.

| A · with arm and post scatter | Max rod push | Max pin normal on push | Min return at 14 mm | Min return incl. 14.49 mm park |
|---|---:|---:|---:|---:|
| μ 0.10 | 0.915 N | 1.079 N | 0.094 N | 0.088 N |
| μ 0.20 | 1.069 N | 1.185 N | 0.065 N | 0.058 N |
| μ 0.30 | 1.258 N | 1.315 N | 0.039 N | 0.033 N |
| μ 0.40 | 1.497 N | 1.477 N | **0.016 N** | **0.010 N** |

At μ = 0.40 with nominal arms, changing only the posts takes minimum return from **−0.0052 to +0.0176 N**. Compared with the earlier 62 mm layout the nominal peak push rises from 0.70 to 1.01 N at μ = 0.20, but falls from 1.81 to 1.40 N at μ = 0.40. So the new one is not universally lighter. With scattered dimensions the endpoint model loses return at about μ = 0.48 at full focus and 0.45 at park. Do not count on dry, unfinished edges sliding smoothly.

Model: signed torque balance, friction opposing local slip on each contact, common assumed sliding coefficient μ, ±5% spring load, 0.10 journal friction at 2 mm radius applied to a sum of force magnitudes, 1.10 / 0.50 N·mm gravity allowances plus 1 N·mm mirror resistance. Quasistatic, not measured. Doesn't resolve bearing reaction amplification from overhang, shaft skew, thrust, stiction, local edge slope, wear or dynamic shake.

## Focus and clearance gates

1. The mirror target comes from the camera's 150 mm base, 65 mm lens and principal-plane model. For A the rotating straight edge stays tangent to the moving pin. Solve the pivot, contact and initial face direction for exact nominal coincidence at 0, 7 and 14 mm plus the two angle targets. Check intermediate points rather than assuming a linear ratio. Peak linkage-only error is 6.84 µm on film, not the full tolerance result.
2. [Previous tolerance assumptions](../plain_drive.md) retained: 2,048 signed corners plus nominal; 1,401 focus stations. Adjust pickup reach in 0.05 mm shims, radial slide and mirror zero. Largest modeled corrections: 0.70 mm reach, 0.702 mm slide and 0.73° clocking. The solver assumes continuous pin setting and a repeatable clamp. With **15 µm combined residual normal displacement**, simulated peak f/4 blur is **48.75 µm**. At 20 µm it is **51.50 µm**, beyond the 50 µm target. Only 17.28 µm total is available for local edge errors, play, pin lean, flex, clamp shift and wear together. A straight nominal cut does not establish this.
3. The fixed park stop could foul by 0.13 mm at full focus in the planar tolerance samples. Set the Ø2 stop in its ±1.1 mm slot **after** calibrating, then secure it with the cassette off the camera. Required shift −0.705 to +0.669 mm with ±0.20 mm extra relative elbow/stop error. Sampled residual at 14 mm ≥0.238 mm. Confirm retention and unloaded stopping before relying on it.
4. STEP reimport and selected solid-distance checks at 57 nominal focus positions plus park: the two intended contacts touch without material overlap. Rod-to-cover 0.52 mm, rocker-to-cover including screw bosses 0.60 mm, rocker-to-clamp heads and arm-to-bridge 0.30 mm, spring-to-cover 0.69 mm. These are selected nominal pairs, **not** all tolerance, fastener, assembly or tool-access checks. The stop and focus computations include scatter separately. Full support details, axial retention, stock sleeve fits and actual pivot alignment remain open.
5. Before ordering the camera: bench-test a coupon and the assembled linkage, measuring both directions at infinity, 7, 11–12 and 14 mm, in several orientations, then detached return. Use the actual film datum and confirm the 50 µm limit on both backs. A 0.010 N margin is roughly one gram-force. Reject sticking or lost contact even when static focus passes.

Reproduce from the repository root: `python angle_study.py`, `python angle_parts.py`, `python angle_plot.py` (Matplotlib for the plot). All generated files stay here.
