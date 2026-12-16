# Front pivot B · contact between pivot and pushrod

[Watch both move](compare.mp4) · [A: two arms](../RF_front/README.md) · [B: Toyo](Toyo.step) · [B: Lomo](Lomo.step) · [Infinity cassette](cassette.step) · [Close cassette](cassette_near.step) · [Layers](layers.png)

![Direct above, sketch with reversing lever below](compare_mid.png)

**Use A for the first prototype.** B puts a straight gold arm under the pushrod, with the transfer roller between that arm's pivot and rod, like the sketch. It has slightly lower predicted peak input force. But A has fewer bearings, less side load and more focus margin. These are fit studies, not production files.

## Direction and feel

Viewed from above, the lens is at the top. As the lens retracts toward infinity the pushrod moves down in the picture. The gold arm rotates clockwise. A point between the rod and its pivot therefore moves down too. The mirror arm's left end must move **up** for this optical layout. The short teal lever reverses that motion: its left wheel goes down and its right wheel goes up. The spring holds the contacts together on extension. In A the output is already on the other side of the gold pivot, so no reversing lever is necessary.

The movie shows both exported mechanisms at the same scale and extension. The upper supports, spring and shell are hidden, the rod is cropped and the reversing arm is translucent to show the two rollers. Wheel spin is calculated, not animated. The [exploded view](layers.png) separates layers for identification, not assembly travel.

| Same 12 N·mm close preload | A · two arms | B · three arms |
|---|---:|---:|
| Lens travel / total mirror rotation | 14 mm / 8.62522° | 14 mm / 8.62522° |
| Effective mirror arm, min–max | 35.69–68.14 mm | 14.38–47.84 mm |
| Working cam length | 11.51 mm | 7.87 mm |
| Working face slope, infinity → close, measured from cam X | 62.17° → 8.21° | 64.79° → 14.50° |
| Peak pressure angle at cam roller | 48.96° | 46.16° |
| Peak cam roller normal force | 0.479 N | 1.133 N |
| Peak transverse component at cam roller | 0.181 N | 0.686 N |
| Extra transfer roller peak load | — | 0.736 N |
| Peak push / minimum return, nominal geometry | 0.323 / 0.0376 N | 0.312 / 0.0363 N |
| Minimum return with extra 0.05 N·mm drag per bearing | 0.0217 N | 0.0161 N |
| Matched / residual-setting f/4 blur | 0.04035 / 0.04348 mm | 0.04597 / 0.04862 mm |
| Camera solids, Toyo / Lomo | 178 / 165 | 190 / 177 |

Face slope is not pressure angle. The pressure angle measures the direction of the contact normal against the roller center's velocity. The force needed to turn the mirror depends on the perpendicular distance to that normal. This is why A can have a slightly higher peak angle but much lower peak roller load. Both cams are full thickness, without an underside step. The passive shoulder near the mirror is identical in both.

The force screen assumes free rolling, 1 N·mm mirror friction and adverse gravity bounds computed from part volumes. The extra-drag case subtracts an equal resisting torque times absolute relative speed at each of six or nine bearings. It is a sensitivity check, not measured friction. Neither output wheel reverses within a one-way stroke. The **input** bearing reverses relative to its pin once. Check slow reversals, stiction and roller lift on the bench in different orientations, particularly near close focus. These calculations do not predict hand feel with a seized wheel or real helicoid drag.

## Geometry and verification

Camera XY equals local finder XY plus (+13, −10.78) mm. The input arm pivots at (−17.7, 12.6) locally, 7.4 mm behind the front face. Its roller is 62.7 mm out; the straight rod remains at camera X +57. The reverse shaft is at (19, −0.55). For extension e, rotate the rocker by asin((e − 12.6)/62.7). In that rotating frame intersect the 14.05 mm transfer circle with the rear edge offset by the roller radius (−2.70 − 2.50 mm). Use the left intersection. The opposite roller is 11.27 mm from the reversing shaft, at −27.55° at infinity. Rotate its locus into the mirror frame and subtract the 2.50 mm normal offset to form the working edge.

- [STEP solution and trim](accuracy.json) · [Station data](motion.csv): recover the straight face and pin centers from the cassette, solve the transfer contact and find first contact against the whole cam rim at 1,401 positions. Peak numerical mirror discrepancy is 0.0146 arcsecond. That is not a hardware tolerance. The 5,832 cases vary the eccentric, seat play, pickup residual, cam and transfer errors, and vertical setting. The added ±0.010 mm transfer error can cost 0.02554 mm of equivalent lens travel. Moving the pivot and lengthening the primary arm reduced that sensitivity from 0.0480 mm in the initial 52 mm study.
- The 0.050 mm f/4 on-axis defocus limit leaves B only 0.00138 mm margin in this screen. It assumes the project input error (0.025 mm), loaded register (0.040 mm), lens fit (0.020 mm), observer, alignment and metal fits. Simple beam estimates leave about 0.0104 mm of the pickup allowance after board, rail, lever and transfer pin deflection. They do not certify joint compliance, bond strength, bearing play or any unmeasured fit.
- [Motion](motion.json): 0–14 mm by 1 mm and unloaded park at 14.47. Nominal minimum gaps during focus: 0.413 mm cap to cam, 0.348 mm cam to rear wall, 0.550 mm reversing lever to shell, 0.195 mm stop. The stop touches at park. The 16 solid checks are discrete, not a swept tolerance proof.
- [Assembly](review.json): 40 screw approaches, 36 insert gauges across both backs, tool and board access, 16 insertion heights. Both full assemblies retain the 150 mm base, 70.80 mm register, rear seals, 192 × 35 × 40 mm shell and fork holes. The extra stock shaft extends **1.8 mm below the cover** in the existing gap, not into the fork. Confirm this space on the actual camera.

## Assembly differences from A

Use B's cover, shell, three separate bearing bridges, rocker, reversing arm, cam and stock pin positions together. Do not use the original bridge or an older machining pack. B adds one Ø4 × 15 shaft, two MR74, one Ø2 × 8 transfer pin, one MR52 and two M2 × 14 bridge screws with 9 mm spacers. The output Ø2 × 6 pin moves to the reversing arm. Left and right bridges use the usual 7 mm spacers and M2 × 12 screws. Retain the two M2.5 × 6 screws in the tapped right-hand cover lands. See [stock hardware notes](../order/stock_drive.md) for bearing and dowel fit checks, **not** the old positions.

1. Dry-fit the lower bearings and shafts in the cover. Use a fixture with clearance underneath the reverse shaft. Fit the gold rocker, eccentric, input wheel and park stop; fit the mirror spindle, spring and cam at the temporary infinity pin. Keep the rolling surfaces free of adhesive.
2. Install the two wheels on the reverse arm facing down. The Ø2 × 8 transfer pin runs from Z73.10 to 81.10, wheel Z73.45–75.45. The Ø2 × 6 output pin runs from Z75.30 to 81.30, wheel Z76.25–78.25. Bond only the fixed axle joints and inner races. Minimum modeled full-diameter lands in the lever are 1.70 and 1.90 mm respectively; confirm actual chamfers, placement and retention. Leave wheel outer races free.
3. Lower the reverse arm onto its shaft with the wheels against their respective faces. Seat the shaft at Z68.70–83.70. Fit the three bridge assemblies, release the temporary setup pin under control and check full free travel before enclosing. The narrow upper bearing and optical clearances need a physical check. Verify spring free angle and preload as for A.
4. Install the cassette from below. Fit the mirror carrier and adjust H at infinity through the eccentric and 51° side lock, V with the mirror screw, with the one-piece upper shell removed. Refit the optics and recheck at infinity, middle and near from both directions. Measure flange seating, rotation, both loaded backs and light tightness before ordering production parts.

Rebuild in the project environment: `python relay.py --front`, `python relay_review.py review --front`, `python relay_review.py sweep --front`, `python relay_accuracy.py --front`, `python reverse_preview.py --front --relay`. The last command also reads A's Toyo STEP.
