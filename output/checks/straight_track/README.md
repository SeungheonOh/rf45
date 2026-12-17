# Straight L-arm vs. the original curved cam

**Cost is the reason to try the straight edge. Keep the curved roller cam for smoothness and repeatability.** The straight layout modestly lowers the peak contact angles. It is not a focusing upgrade. This is a comparison, not a production or order revision.

[Trial STEP · partial finder](straight_trial.step) · [Open mechanism](preview.png) · [Underside contact](contact.png) · [Production cam](../../infinity.png)

![Equal-scale arm comparison at infinity, pressure angles and calculated push forces](comparison.png)

## How far can the pivot move?

All coordinates are finder-local mm, +Y toward the lens. The rod still acts on a Ø2 pin centered at (47.20, 0) at infinity. The mirror shaft stays at (75, 0). Both arms have straight spans; the 3.8 mm web is parallel to the line joining its pivots and offset 0.70 mm toward the lens to miss the fork screw. No dogleg, separate track, eccentric or rolling bearings.

| Layout | Push peak | Spring-return peak | Qualification |
|---|---:|---:|---|
| First straight-track geometry converted to fixed pins | 58.77° | 44.73° | Interferes with the fork boss in the tolerance screen |
| Previous 62 mm fixed-pin span | 61.18° | 39.62° | Comparison only |
| Keep the first mirror pin, move pivot and refit edge | 59.37° | 35.52° | Lowest push angle clearing the 0.35 mm post screen |
| **Move pivot and relocate the fixed mirror pin** | **51.50°** | **51.50°** | Selected for CAD |
| Original curved cam and rollers | 54.91° | 56.62° | Production reference |

- **Pivot alone:** 25 values of pivot Y from −8 to −2 in 0.25 mm steps. Keep the original straight-track mirror pin (16.72, 13.42), solve pivot X and edge orientation to hit 0, 7 and 14 mm extension. The shallowest push setting (58.33°) overlaps the screw boss. These are planar comparisons, not separately built parts.
- **Balanced search:** constrain mirror-pin Y to 14.65, solve pivot XY, mirror-pin X and straight-face normal for the same three optical references and equal peak angles from 48° to 54° in 0.5° steps. Screen for ≥0.35 mm to the fork post, ≥0.50 mm pad reserve and ≥17.50 µm remaining normal-error budget. These are design screens, not guaranteed tolerances or a global optimum. At 50.5°, 15 µm of total normal error produces 50.99 µm blur. At 51° it gives 49.79 µm with practically no margin.
- **Selected:** input pivot (20.802, −3.827), mirror pin (21.955, 14.650), arm span 55.03 mm. The pin is stationary on the mirror arm after setup. The flat cut is integral to the 2.50 mm thick rocker. The lens attachment stays fixed; the 10.20 mm wide nose centers at X 43.35, with its face at Y 1.00 at infinity. Minimum modeled pin-center reserve 0.78 mm. The measured pin radius and **finished** face, not the laser path, set the contact.
- Pressure angle measures the contact normal against the driven body's velocity, not the slope in the picture. On the curved cam, use the actual cam surface for mirror motion and the freely rotating follower's center for rocker motion. On the straight design use the actual sliding point in both directions. The earlier 60.73° for the 62 mm trial used the pin center. The new inter-arm peaks are lower than the curved design by 3.41° and 5.12°. The rod input angle, however, rises from 26.56° to 41.94°.

## What you would feel

| Nominal spring, gravity neutral | Curved cam | Straight pins, μ = 0.20 |
|---|---:|---:|
| Peak rod push | 0.267 N | 0.849 N |
| Minimum spring return over 0–14 mm | 0.031 N | 0.083 N |
| Peak connector and rod deflection | 13.0 µm | 41.2 µm |
| Connector displacement difference when reversing | 4.7 µm | 25.0 µm |
| Equivalent f/4 blur across that full direction split | 1.2 µm | 6.5 µm |

These are model predictions, not a measurement of focus-ring torque. The stronger preload buys more positive return but makes the straight mechanism push **3.2× harder**. The same spring acts between (58, −10.25) and (70, 10.5), raising infinity torque from 12.34 to 28.84 N·mm. At the original post positions the straight mechanism would instead take 0.381 N at μ = 0.20; that control isolates the preload effect, not a cleared alternative assembly. The straight contact slides about 10.06 mm per stroke.

The roller model uses the existing 1 N·mm mirror drag plus 0.05 N·mm per bearing weighted by spin rate. The sliding model uses the same mirror drag, 0.10 journal friction and 0.10–0.40 friction on both contacts. The straight push spans 0.68–1.45 N. A separate adverse screen with ±5% spring, arm and anchor scatter, and the previous 1.10/0.50 N·mm gravity allowances gives 1.72 N push and only 0.011 N return at μ = 0.40 including detached park. The CAD mass estimates are 1.16/0.18 N·mm; the load file also checks these separately at nominal geometry. They are not folded into every tolerance corner.

The connector model uses the same folded plate sections, thin stock bound and slotted leg, with the changed strip length. Static bow can partly calibrate out; the **change on reversal** cannot be removed by setting infinity once. The split is a sensitivity estimate, not an extra error to add mechanically to the focus table. Actual friction, sleeve play, arm compliance, surface waviness, adhesive movement and wear need measurement.

## Focus, fit and cost

- The curved profile follows the prescribed rotation by construction. The straight design hits infinity, 7 and 14 mm and introduces up to **3.31 µm** of ideal linkage-only blur between them. Its shortest effective lever is 34.74 vs. 46.87 mm. A 10 µm local height error therefore moves the mirror up to **59 vs. 44 arcseconds** to first order. The straight edge is easier to check, not less sensitive.
- The [production tolerance check](../accuracy.json) gives **46.87 µm** maximum on-axis f/4 blur under its own assumptions, including a 3 µm cam error. At 10 µm cam error it gives 50.14 µm. The [pin study](comparison.json) gives **48.38 µm** with 15 µm **combined** normal error after calibration and 51.48 µm at 20 µm. These are different budgets, not proven build accuracies. The higher straight-drive loads make the assumed 35 µm residual input allowance particularly important to verify. The 17.62 µm total normal allowance is not all available for the laser edge.
- The [pin calibration model](../plain_drive.md) uses 2,049 geometries and 1,401 focus positions. Set matched shims, slide the shoe lengthwise on the mirror arm, clamp it, then clock the mirror. Required corrections reach 0.65 mm on the pickup, 0.684 mm pin travel and 0.682° zero. Set the stop last. The [CAD check](clearance.json) samples 53 selected pairs at 58 positions including 14.49 mm park. Both pin contacts remain tangent; the rocker clears the cover by 0.60 mm, the clamp heads by 0.30 mm and the shoe clears the upper bridge by 0.35 mm nominally. Not a complete installation or tolerance check. Sleeve sourcing, running clearance, pin retention and clamp repeatability are still open.
- [Earlier JLC previews](../sheet_drive.md) priced the three production linkage parts at **$90.27** versus **$4.58 for two earlier bare sheet blanks**. The $85.69 difference is not a net saving or a quote for this design. Deduct the sliding shoe, fasteners, sleeves, support changes and any supplier work. Do not count the $99.85 support plates as eliminated. Neither the original cam tolerance nor this laser surface has been accepted by a shop.
- To decide: test the finished edge and sleeves first. Check a target from both focus directions at 0, 7, 11.5 and 14 mm extension and repeat after cycling. Check detached return and camera orientation. Keep the roller cam if the straight prototype sticks or shifts focus with approach direction.

[Loads](loads.json) · [Pivot search and blur](comparison.json) · [Clearance pairs](clearance.json). From the repository root run `python straight_track.py`, `python straight_parts.py`, `python straight_loads.py`, then `python straight_plot.py` (Matplotlib). Production geometry and purchasing files are untouched.
