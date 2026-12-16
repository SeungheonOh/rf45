# TOYO / 65 — crossed-arm study

[Comparison video](compare.mp4) · [Toyo STEP](Toyo.step) · [Lomo STEP](Lomo.step) · [Cassette at infinity](cassette.step) · [Cassette at 14 mm](cassette_near.step) · [External pickup](pickup.png)

![Same scale, original above and reversed below](compare.png)

This is the stepped cam alternative, not an order release. X increases to the right viewed from the film side, Y toward the subject. The pickup center moves 46 mm toward the mirror, to X +41. At infinity the roller is at X +42.496; at closest focus it is at +39.406. The rocker pivot moves from +55 to +11.5. The mirror remains at X +88. The video hides the upper bridge, spring and housing and crops the straight pickup to expose both linkages.

| Nominal quantity | Original | Crossed |
|---|---:|---:|
| Active cam length, excluding runout | 5.55 mm | 11.66 mm |
| Effective perpendicular arm | 8.24–24.50 mm | 24.43–81.73 mm |
| Max pressure angle | 20.31° | 16.79° |
| Peak normal load before gravity | 2.095 N | 0.707 N |
| Worst equivalent lens error per 10 µm normal error | 68.4 µm | 23.1 µm |

The effective arm is the distance from the mirror shaft to the normal through the follower center, not the visible arm length. For the same edge error the worst angular error is about one third as large. This does not multiply overall RF accuracy by three.

## Coupling and assembly

In local finder XY (subtract 13, −10.78 from camera XY), the input roller is 31 mm to the right of pivot (−1.5, −7.5) at rocker zero. The output pin is 14 mm from the pivot at 121°. For extension e, rocker angle is asin((e−0.5)/31). Rotate both arms by this angle. In the mirror frame rotate the output roller center about the mirror by minus half the required sight angle. The working edge is 2.5 mm to the right of that pitch path's increasing-extension tangent. The contact normal has the opposite sign to the original. The mirror still turns +8.62522° over 14 mm. The spring drives close focus; the rod pushes toward infinity.

Use the changed board, pickup, eccentric, rocker, cam, bridge, service cover and housing as a set. Retain the original Ø2 and Ø4 pins, MR52 and MR74 bearings, vertical screw, spring and four bridge screws. The rod runs 0.35 above the fork and 0.20 below the rocker. The 2.8 thick cam has a 17 wide open underside relief leaving 1.35 thickness; the lowered cap clears by 0.40. Keep the off-center screwdriver slot clear of the input pin. Assemble the cassette out of the shell and preload with the temporary pin. Install from below and fit the mirror from above with the lid removed. Set H at infinity: loosen the side lock from the front and rotate the bush from above; use a narrow blade in the offset slot. Lock and recheck at both stops and intermediate targets. The separate V screw still bears on the mirror carrier. To remove the board, go to close focus, remove both M2 pickup screws, withdraw the pickup forward, then unthread the M65.

## Verification and holds

- [STEP results](review.json): 1,401 positions per back solving first roller contact and reflected direction from the imported geometry. Peak angular discrepancy 0.014 arcsec or less from numerical sampling, not hardware accuracy. Both assemblies keep the 150 mm base, 70.80 register and original optical seats. Checked 38 insert gauges and 38 screw approaches, cassette insertion and removal paths.
- [Motion](motion.json): solid intersections at 1 mm stations plus unloaded park at 14.35. Minimum working stop gap 0.173; no claim of continuous tolerance clearance. The same hardware and assumed M65 seats, dry trap and rear seals as the nut-fit study require measurement and fog tests.
- [Load and trim](accuracy.json) · [Trace](motion.csv): 2,916 cases × 1,401 positions. Vary offset, cap angle, diametral play, pickup residual, normal and axial error, and vertical adjustment. Re-zero at infinity. With the project allowances, including ±0.008 residual pickup setting, the conditional f/4 defocus diameter peaks at 0.0424 mm. The contact screen estimates 0.369 N max push and 0.045 N minimum return after the gravity bound and assumed friction. Verify free return and reversal under load.
- The 69 GPa cam beam screen integrates bending and axial compliance of varying sections between X −80 and −2 relative to the spindle. It approximates hole sections, ignores local deformation, and adds the 2.3 µm peak to the profile error budget. The simplified 6 mm wide steel tab and 70 mm straight rail leave about 7 µm of the 25 µm pickup allowance for joint motion, elbow and other drift. The 180 N ideal rail buckling estimate is not a rated load. Measure actual stiffness, spring torque, pin fits and pickup repeatability, including head deflection and helicoid rotation. Recheck on film before relying on the model.

Rebuild in the project environment: `python reverse_fit.py`, `python reverse_review.py sweep`, `python reverse_review.py review`, `python reverse_accuracy.py`, `python reverse_preview.py`. Do not mix earlier shop files with this version.
