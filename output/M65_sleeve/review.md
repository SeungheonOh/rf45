# Ø82 camera review | recessed sleeve

**Hold both builds.** This review covers the two assemblies in this folder, not the older Ø90 purchase pack. The drive passes a nominal focus check. The Toyo corners, the covered flange screws and unmeasured hardware prevent release.

[Corner ray drawing](field.pdf) · [Corner samples](field.csv) · [Register and RF calculations](review.json) · [Movement checks](motion.json) · [Fit, support and seal tests](fit.json) · [Assembly sequence](README.md)

## 1. Taking-lens coverage

The [weighted illumination study](illumination.md) extends the point checks below to the full negative at f/4, f/11 and f/16. [View the simulated frame](illumination.html). Zero corner rays do not mean zero light across the whole gate.

**Toyo: severe predicted mechanical clipping at short distances.** All four sampled corners lose the entire f/16 ray bundle by the 7 mm station. At 14 mm even the four points 90% of the way to the corners return zero. The chamber blocks rays independently of the sleeve; enlarging or removing only the sleeve cannot recover the field.

| Lens extension | Toyo clear rays per corner | Lomo clear rays per corner |
|---:|---:|---:|
| 0 mm | 249–250 | 257 |
| 3 mm | 138–139 | 257 |
| 5 mm | 52–54 | 257 |
| 6 mm | 17–19 | 257 |
| 7 through 14 mm, 1 mm steps | 0 | 257 |

At full travel a line from the (+59.95, +47.45) film point to the pupil centre first hits the chamber at about Y14.4 mm. Extending this line through the solids also crosses the sleeve and fixed spigot. In a separate mesh test each of the first two parts blocks 257 of 257 rays; the spigot alone blocks 172–173. Counts overlap; do not add them. At infinity the local supports clip a few marginal rays even though the circular throat calculation alone looks clear.

The circular check is independent of the mesh. At axial distance Y from the film, let t = Y / (64.4 + extension). The outer radius needed at f/16 is (1 − t) × half gate diagonal + t × 2.075. For the full 120 × 95 gate at 14 mm extension:

| Plane | Full-bundle diameter needed | Modeled diameter before local intrusions |
|---|---:|---:|
| Y42.60, insert face | 72.14 | 62.80 |
| Y47.40, sleeve entrance | 63.03 | 57.00 |
| Y47.80, spigot | 62.27 | 59.00 |

**Scope.** 257 equal-area spiral samples per field, 0.05 mm inside each gate edge, f/16 at the corners, f/4 on axis. Trace through the reimported holder, chamber, sleeve, female ring and fixed helicoid only, from just in front of the film to the back of the rear cell. Both centres pass at every station. The [Nikon SW 65/4 drawing, page 8](https://galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) gives a 70.8 mm register, 46.3 mm back focus and Ø16.6 exit pupil. The model uses 46.3 + 18.1 mm for pupil position and scales pupil diameter by 4/N. Nikon lists Ø110 mm coverage at f/4, Ø170 at f/16. The 0.05 mm f/4 target is for on-axis focus, not corner coverage.

These are obstruction counts, not light-meter readings. The prescription, off-axis pupil shape, actual gates, tolerances and relative illumination are not modeled. Before cutting metal, hold the real lens at the correct register over ground glass. Compare the bare lens, lens plus helicoid, and then a mask of the proposed throat at 0, 5, 7 and 14 mm extension, f/16. Use the same evenly lit target and compare all four corners. Do not cut into the blind insert supports to reclaim aperture.

## 2. Mount, film and light

- **Four M4 fasteners unresolved.** The Ø82 × 5 flange, Ø72.5 bolt circle, Ø59 bore and 4 mm male reach are estimates. Each old Ø8 × 0.9 head envelope overlaps the barrel by about 20.29 mm³. The 9.20 mm stack from an unrecessed head seat gives M4 × 10 just 0.80 mm reach. M4 × 14 reaches 4.80 only as a headless test gauge. A recessed seat changes reach. No front screw selected. Measure both diagonals, head recess, thread engagement, insert depth, concentricity, and actual runout.
- **Registration.** Loaded emulsion to receiver = 4.82 Toyo / 24.22 Lomo. Receiver to fork = 38.98 / 19.58. Both give Y43.80. Add 1.50 fork + 1.50 grip + 5.00 flange + 17.00 helicoid + 2.00 board = 70.80 at infinity, 84.80 at close focus. The recessed rim consumes none of this distance. Measure the flange rear to shutter shoulder with the actual board: model 24.00 / 38.00. Check that the moving front does not rotate. Measure loaded register on both Toyo faces and the Lomo back.
- **Clearance.** Bare helicoid axial insertion clears before adding unresolved screw heads. The nose enters 4.00 mm into the assumed bore, 0.50 radial air gap, 1.50 to the Ø54 rear cell. Spigot-to-shoulder gap 0.40; changing to a 4 mm flange with unchanged reach predicts 0.60 interference. The trimmed pickup clears the Ø82 envelope by at least 0.51 in the sampled travel. The grip roots sit behind the female flange.
- **Light.** With ideal face contact and test caps directly over both optical openings, the interior air volume is isolated. A 0.10 mm sleeve lift or rear seal notch reconnects it. The test cap bypasses the real threads and lens; this does not prove light-tightness. Check opaque material, sleeve seating, gasket compression and scattered light with dark controls. Illuminate each joint separately, slide withdrawn and lens capped, at both focus stops, under grip load and after reseating.

## 3. Rangefinder and assembly

- Reconstructed from the actual cam boundary, roller centres and mirror normal at 1,401 positions on both variants. For extension e in mm, subject distance from film is 91.5 + e + 65 + 4225/e. Required mirror rotation is half atan(150 / (distance + 10.78)), zero at infinity. The 60.00 / 9.25 mm rocker and profiled cam give a monotonic 0 to 8.62522° over 14 mm; near target 472.29 mm from film. Maximum nominal extension discrepancy is under 0.00008 mm. This measures numerical agreement only.
- The smooth machining flank check uses 14,001 nominal stations. Conditional worst f/4 blur is 0.04660 mm with a matched pickup or 0.04971 mm with ±0.008 mm residual, leaving just 0.00029 mm. **Yaw alone fails 54 of 90 sampled cases.** Use the eccentric to match pickup, set vertical with the single carrier screw, and verify intermediate distances and both approach directions. See the [calibration instructions](../order/stock_drive.md#adjusted-sweep).
- The tolerance budget assumes ≤0.040 mm loaded register error, ≤0.020 mm lens-fit error, ±0.003 mm cam and roller terms and 0.002 mm axis excursions. Test on a loaded camera. The strip estimate alone gives about 0.017 mm shift under gravity; changing orientation can consume the pickup allowance. Check the cam end blends near close and park: nominal adjacent-blend margins of 0.00287 and 0.00049 mm are not production guarantees.
- Minimum spring-to-lower-mirror-bearing gap 0.147 mm over 15 sampled positions and the unloaded park stop. Estimated peak push 0.336 N, minimum return 0.054 N. Verified pin length envelopes, follower overlap, bridge seats, assembly and driver paths. Check actual spring torque, bearing play, pin fit, free rotation, bonded joints and return under gravity. No shop assembly assumed.
- Source finder comparison preserves the 0.25 mm eyepiece and 0.50 mm auxiliary gaps and original curved seat. The source lacks the main glass solid. Verify its real edge, retention and faceplate compression; the model allows 0.25 mm nominal radial insertion clearance.
- 38 installed fastener head and approach checks across the two variants, not counting the four missing M4 heads. 38 insert sites checked, including both chambers with virtual front gauges. Verify real inserts, soldering tip, coupon dimensions and wall opacity before ordering. Each chamber passes the sampled 60,000-ray sub-1 mm wall screen and exports as a closed single mesh. This is not a tolerance or strength certificate.

## 4. Back operation

- **Toyo:** left-entry holder and two 157 mm slide withdrawal sweeps clear. Nominal lifted rib-to-relaxed-seal clearance 0.425 mm. The 1.40 mm rear gasket compresses to 1.10 mm. Measure total gasket force at the hard stops; the model allows 5.97 N against 11.95 N nominal spring force.
- **Lomo:** the upper strip cannot lift straight up past the rod and fork. Leave it installed. [Release only the lower lock](README.md#lomo-bottom-release). The modeled 3.5 mm drop leaves 0.7 mm clearance to the upper keeper. The release checks include both loose spacers, the rib, the compressed rear seal and the rearward withdrawal envelope. The model does not predict gasket friction or real back flex. Confirm with an unloaded back. The downward exit has a 100 mm clear envelope and the external pull has 180 mm to the left.

## Reproduction

Run from the repository root with the project environment. Keep Python assertions enabled. Supply the actual path to the original finder STEP, or omit the source option to skip that comparison.

```sh
.venv/bin/python sleeve_fit.py
.venv/bin/python sleeve_review.py --motion
.venv/bin/python sleeve_review.py --source /path/to/rf.step
.venv/bin/python sleeve_field.py
```

A completed run records the corner loss; it is not a purchase approval.
