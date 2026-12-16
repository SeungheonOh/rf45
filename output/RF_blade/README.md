# Tapered two-arm comparison

[Watch the stroke](compare.mp4) · [Contact exposed](compare_contact.png) · [Rod-arm roller](../RF_taper/README.md) · [Mirror-arm roller: Toyo](Toyo.step) · [Lomo](Lomo.step) · [Drive at infinity](cassette.step) · [At close focus](cassette_near.step)

![Roller on rod arm above, on straight mirror arm below](compare_mid.png)

**For the first prototype of these two, use the roller on the rod arm.** It loads the wheel less and has more return force left if the bearings drag. The mirror-mounted roller is the cleaner straight taper. Its longer working edge does not translate into a longer effective lever at infinity. Neither new layout reduces the previous front-pivot version's 0.479 N peak roller load. Predicted pushrod effort is very similar between the two new layouts.

## What changed

The rod arm fulcrum moves from camera (+26.60, +2.22) to (+17.50, +2.47) mm, 9.10 mm left and 0.25 mm toward the lens. The rod stays at X +57 mm. Both studies use the same 40.5 mm input radius, eccentric, 150 mm optical base, 70.80 mm infinity register, fork holes, external pickup and 192 × 35 × 40 mm shell envelope. The shaped part of the mirror blade previously dipped around the eccentric. Raising the underside 1.15 mm lets it pass over the eccentric with a circular tool opening rather than a step. The inner shell, supports and bearing seats change; do not mix in previous order files.

The gold part is the rocker. The bronze part always turns with the mirror. The roller that touches the pushrod does not change sides. Only the **second** roller moves. In the lower video view the blade fades on the way back to reveal that roller under the blade and the working edge on the gold arm. The movie hides the bridge, housing and spring, crops the rod and shows joint motion, not wheel spin. The force readout is a calculation including an adverse gravity bound.

| Same 12 N·mm close preload | Roller on rod arm | Roller on mirror arm |
|---|---:|---:|
| Shaped surface on | Mirror blade | Rod arm |
| Mirror rotation, 0–14 mm | 8.62522° | 8.62522° |
| Active cam length | 11.80 mm | 13.83 mm |
| Effective mirror arm | 24.92–80.83 mm | 16.69–68.94 mm |
| Peak contact force | 0.731 N | 1.084 N |
| Peak roller pressure angle | 42.06° | 77.50° |
| Peak transverse component at roller | 0.490 N | 1.059 N |
| Peak input force | 0.340 N | 0.339 N |
| Minimum return, nominal | 0.0331 N | 0.0328 N |
| Minimum return with 0.05 N·mm extra drag per bearing | 0.0206 N | 0.0158 N |
| Matched / residual setting f/4 blur | 0.0384 / 0.0415 mm | 0.0386 / 0.0418 mm |

Pressure angle here means the angle between the common normal and the velocity of the **roller center**, not the slope in a photograph. The roller moves on a different arm in each layout. For a like-for-like shaft comparison, peak normal-to-motion angles on the rocker side are 42.06° and 41.42°, and on the mirror side 73.94° and 77.50°. These are high, particularly at infinity on the mirror side. A free-running wheel and accurate alignment matter. The load and drag calculations do not establish smoothness or absence of sticking in a built camera.

## Geometry and checks

In finder XY add (+13, −10.78) mm to obtain camera coordinates. Y points toward the lens. For extension e the rocker turns to asin((e − 13.25)/40.5) about (4.5, 13.25). The mirror turns through half the required target convergence about (75, 0). With the roller on the rocker, its center is 22.8 mm out at 230° from the input arm. With the roller on the mirror, its center starts at (−2, 3.25) and rotates with the mirror. Each profile is the envelope of the Ø5 wheel in the opposite arm's rotating coordinates; the same cam cannot just be moved between parts.

- [Contact, fits and tolerance results](accuracy.json) · [Station table](motion.csv). The solver reads the exported axes, wheel and complete cam perimeter, solves first contact at 1,401 positions and checks 3,001 positions including ±0.6 mm runout. Maximum first-contact discrepancy below 0.002 arcsecond is agreement with the numerical target, not actual production accuracy.
- The 2,916 cases per design include eccentric offsets, settings, diametral play, residual pickup setting up to ±0.008 mm, normal error, alignment and vertical screw travel. Each case uses 1,401 extension points. Both stay under the 0.050 mm on-axis f/4 defocus target **if** the assumed fits, register, lens and observer budgets hold. Section estimates use 69 GPa for the arms and 195 GPa for the steel axle, including the service hole in the section calculation. The beam estimate does not resolve local contact stresses, bonds, torsion, shell or bearing compliance.
- Load uses a 15 N·mm/rad spring rate, 1 N·mm assumed mirror friction and adverse gravity moments from part volumes. The drag trial subtracts added torque times relative angular rate at all six bearings. Neither inter-arm roller reverses in a single focus stroke. Confirm free return, repeatability and slow reversals on the bench, not just unloaded wheel spin.
- [Motion](motion.json) · [Assembly](review.json). Toyo and Lomo checked at 0–14 mm in 1 mm steps plus detached park at 14.49 mm, 16 insertion heights, 38 fastener approaches and 36 insert gauges per combined back study. Minimum nominal eccentric-to-blade gap 0.370 mm, blade-to-bridge and upper mirror bearing 0.300 mm. The straight blade clears the rear wall by 0.516 mm in use and 0.293 mm at park; the rod-roller version by 0.836 and 0.568 mm. Checks are discrete, not a continuous tolerance guarantee.

## Assembly changes

1. Use the matching cover, internal pockets and 2.5 mm bridge with the existing four M2 × 12 screws and 7 mm spacers. Nominal screw projection is 0.55 mm. Only the mirror upper MR74 rises 0.50 mm. Its lower face is Z79.50, the rocker upper MR74 remains at Z79.00. The spring's upper tang now ends at Z78.65, **1.15 mm longer**. Check actual spring free angle, tang reach and torque before assembly.
2. Dry-fit the stock Ø4 × 10 rocker shaft, Ø4 × 15 mirror shaft, Ø2 × 8 park pin and both Ø2 × 6 wheel pins. Use the specified MR52 2 × 5 × 2 wheels. On the straight mirror blade the second pin ends at Z79.12; place the wheel underneath at Z73.40–75.40. The alternative upward-facing wheel has [different heights](../RF_taper/README.md). Minimum full-diameter pin engagement in its carrying arm is 1.72 mm on the straight blade or 1.86 mm on the rocker. Verify pin chamfers, axial placement and fixed-joint retention physically.
3. Retain only fixed metal joints and bearing seats. Leave the wheel outer races, adjustment bush OD and contacting surfaces free. Set up the cassette outside the shell at infinity with a temporary Ø2 × 10 alignment gauge from below; the shorter gauge from the previous study does not reach the raised plate. Fit the loaded spring and bridge, remove the gauge under control and verify return before installing from below.
4. With the top shell removed, loosen the 51° side lock at infinity and use the Ø5.9 through-hole to turn the input eccentric. The modeled Ø5.6 tool envelope has only 0.15 mm radial clearance. Relock, set V at the carrier screw and repeat after seating the optics. Check focus on loaded backs at infinity, middle and close from both directions. Verify purchased flange dimensions, helicoid rotation, actual inserts and light sealing before ordering. **Fit study only.**

## Rebuild

From the project root in the project Python environment, run the following for the rod-mounted roller. Repeat with `--swap` appended to each command for the mirror-mounted roller.

    python taper.py --front
    python relay_review.py review --front --taper
    python relay_review.py sweep --front --taper
    python taper_accuracy.py --front

After both runs, generate the comparison with `python reverse_preview.py --front --taper --swap`.
