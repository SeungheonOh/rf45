# TOYO / 65 — slim rod-roller drive

[Watch the comparison](compare.mp4) · [Toyo](Toyo.step) · [Lomo](Lomo.step) · [Cassette at infinity](cassette.step) · [Cassette at close focus](cassette_near.step) · [Exposed mechanism](open.png)

![Reference above and slim redesign below at infinity](compare.png)

The **gold rocker** carries both wheels. Its straight sections are 3.80 mm wide with R3.5 transitions into the three pads. The **bronze-colored mirror blade** continues its 4.75 mm web around the [roller end](roller.png). The spring and setup holes at the spindle are unchanged. The input eccentric is accessible beside the web. Stock thickness stays 2.50 mm for the rocker and 2.15 mm for the blade. The two solids together drop from 3,819 to 1,954 mm³ (−48.8%). Colors identify the parts; the calculations assume aluminum alloys, not solid bronze.

The outside edge follows the roller contact curve at a normal offset of 4.75 mm. The exported STEP matches that offset within 0.001 mm at 601 samples. Two tangent pairs of concentric arcs (R3.25/R8 and R9.5/R4.75) carry the same width into the straight stem. The short elliptical end leaves 0.716 mm rear clearance at park. A full semicircle would hit the wall. The working roller face has not changed.

## What changed in the drive

The pivot moved 2.75 mm toward the mirror and 0.25 mm toward the lens. The external pickup remains at camera X +57 mm. The shell envelope, fork, glass spacing, 150 mm optical base, 70.80 mm nominal infinity register and +8.62522° mirror rotation over 14 mm stay the same. The internal pocket, bridge, one spacer location, cover, stop position and both moving arms are a matched set. Do not use older production drawings for them.

| Modeled quantity | [Previous rod roller](../RF_taper/accuracy.json) | [Slim](accuracy.json) |
|---|---:|---:|
| Minimum effective mirror lever | 24.92 mm | 26.98 mm |
| Peak normal load with 12 N·mm close preload | 0.731 N | 0.623 N |
| Selected close preload | 12 N·mm | 10.75 N·mm |
| Peak normal load at selected preload | 0.731 N | 0.577 N |
| Peak roller pressure angle | 42.06° | 34.64° |
| Peak transverse load at roller | 0.490 N | 0.327 N |
| Peak mirror-side normal-to-velocity angle | 73.94° | 71.38° |
| Peak pushrod effort | 0.340 N | 0.291 N |
| Minimum return, extra 0.05 N·mm drag per bearing | 0.0206 N | 0.0225 N |
| Conditional worst f/4 blur, including residual setting | 0.04152 mm | 0.04609 mm |

**Tradeoff:** force falls at every sampled position, but the angle between the common normal and the roller center's velocity improves only up to about 8.25 mm extension. It is not the visible slope of the cam. The mirror-side angle is still large at infinity. These are static predictions, not proof of smooth motion.

| Extension | Roller load, old → slim | Pressure angle, old → slim |
|---:|---:|---:|
| 0 mm | 0.731 → 0.577 N | 42.06 → 34.59° |
| 3.5 mm | 0.460 → 0.375 N | 28.86 → 20.54° |
| 7 mm | 0.306 → 0.261 N | 11.29 → 2.94° |
| 10.5 mm | 0.229 → 0.204 N | 9.70 → 16.57° |
| 14 mm | 0.197 → 0.179 N | 30.12 → 34.64° |

[Old travel table](../RF_taper/motion.csv) · [Slim travel table](motion.csv) · [Midstroke](compare_mid.png) · [Near stop](compare_near.png). The movie hides the bridge, spring and shell. Wheels follow their axles; race spin is not animated.

## Why this pivot and width

In local finder XY, the pivot is (7.25, 13.50), the spindle (75, 0), and the inter-arm roller starts at (−9.50, 1.40). Add (+13, −10.78) mm for camera coordinates. The input radius is 38 mm. For extension e, the rocker angle is asin((e − 13.5)/38). Its second axle is at (−11.35865, −17.26133) relative to the pivot before rotation. The cam is the envelope of the Ø5 wheel transformed into the turning mirror frame, with 0.6 mm extension runout at both ends.

The pivot sweep balanced the two peaks rather than minimizing just one. At the same modeled mirror torque, pivot Y = 13.50 and input radius = 45.25 − pivot X, a pivot at X 6 and roller starting at (−8, 1.5) gave 31.54° but 0.648 N. Pivot X 8 with roller (−11, 1.5) gave 0.534 N but 38.48°. Those two alternatives are kinematic comparisons only, not checked assemblies.

- The working edge is reconstructed from the STEP. First contact stays monotonic at 1,401 stations and agrees with the target within 0.001 arcsecond numerically. The full perimeter is checked at 3,001 positions including runout. This measures numerical agreement, not manufacturing accuracy.
- The 69 GPa section model estimates 0.01084 mm combined blade, output arm and pin deflection. With 50% more deflection, the 4.75 mm blade predicts 0.04852 mm blur versus 0.04962 mm for 4.50 mm. That extra margin is why the web is not narrower. The input beam estimate consumes 0.00680 mm of the existing 0.025 mm pickup budget, leaving about 0.01071 mm after board and rod estimates. Joint slip, edge wear, localized deformation and shell flexibility require physical checks.
- The [adjustment screen](accuracy.json) includes 2,916 optical combinations and 972 drive combinations across the stroke. Eccentric variation, play, residual setting and normal offsets raise the calculated peaks to 0.584 N and 34.87° rounded up. Return stays above 0.022 N with the extra bearing drag. The screen assumes 1 N·mm mirror friction, adverse gravity moments, smooth offset errors and the earlier fit and observer allowances. It does not cover arbitrary profile waviness or bearing seizure.

## Assembly and bench checks

1. Use the matching metal cover and 2.5 mm bridge. The relocated spacer is at (−14, 15.8), the park pin at (21.170, 16.761) in finder XY. Keep the four 7 mm spacers, M2 × 12 screws, MR74 supports, Ø4 × 10 rocker shaft, Ø4 × 15 spindle and Ø2 × 8 stop. The stop is at 14.49 mm equivalent extension, not a preload control.
2. Both MR52 wheels use Ø2 × 6 pins. The output pin ends at Z79.29 with the wheel at Z77.10–79.10. Verify actual chamfers and axial position against the 2 mm nominal contact overlap. Bond only fixed joints. Keep the eccentric OD, outer races and cam surface free.
3. Hold infinity with a temporary Ø2 × 10 setup pin. The installed spring geometry retains the raised upper tang ending at Z78.65. For 15 N·mm/rad, target 10.75 N·mm at close and 13.01 at infinity: **4.77° less winding** than the 12 N·mm reference, set by the free leg angle. Measure torque; the STEP depicts the loaded shape, not a specification for an unloaded spring. Remove the gauge under control before cycling.
4. Install the cassette from below before fitting the mirror carrier. With the upper shell removed, loosen the 51° lock, set the eccentric at infinity and relock. Adjust vertical coincidence with the single mirror screw. Recheck with the optics seated. For lens removal, focus close, undo both M2 pickup screws and withdraw the rod forward before unscrewing the board.
5. [Assembly checks](review.json) cover 38 screw approaches, 36 insert gauges and 16 insertion heights. [Motion checks](motion.json) cover both cameras at 1 mm intervals through 14 mm, plus park. The minimum working gaps are 0.37 mm from eccentric to blade, 0.30 mm from blade to bridge, and 0.18 mm at the park stop. The park pin's tolerance envelope clears the fork by 0.55 mm. These are sampled checks, not guaranteed clearances after machining.
6. Confirm free return and repeatability in all orientations, loaded-film focus at both ends and midrange, the actual M65 stack, inserts and light seals before ordering a complete camera. **Fit study only.**

## Rebuild

From the project root in the project Python environment:

    python taper.py --front --slim
    python taper_accuracy.py --front --slim
    python relay_review.py review --front --taper --slim
    python relay_review.py sweep --front --taper --slim
    python reverse_preview.py --front --taper --slim

The comparison reads the unchanged RF_taper assembly and accuracy data.
