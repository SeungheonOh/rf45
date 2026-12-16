# TOYO / 65 — split-pattern RF bracket

**Clearance study only.** The original camera is saved at `998178d`. The new fork carries two independent four-hole patterns. This moves the chamber inserts away from the corner rays without moving the finder, lens, film, grip or dry sleeve. There is **no retention specified for the four inner holes**. Do not order from these assemblies.

[Toyo STEP](Toyo.step) · [Lomo STEP](Lomo.step) · [Toyo preview](Toyo.png) · [Lomo preview](Lomo.png) · [Bare bracket](patterns.png) · [Exploded stack](stack.png) · [Original version](../M65_sleeve/README.md)

![Mount with the helicoid removed. The four open holes belong to the flange; the four gold gauges are on the outer pattern.](mount.png)

## Two patterns, one sheet

- **Inside:** existing Ø82 × 5 M65 flange, one layer of grip straps, 1.5 mm RF web and recessed sleeve. All four Ø4.5 passages remain at 45° on the estimated Ø72.5 circle. No tap, countersink or head has been added to the flange. Flush head space is assumed, not measured.
- **Outside:** four Ø4.5 web holes on Ø92 at X = ±20.000, Z = ±41.425 mm, referenced to the taking axis. This is a **rectangle**, not a square pattern. The upper and lower pairs clear the straps. The web's bottom arc is 6 mm lower; its width, bends and RF pads are unchanged. Both printed front lands grow from nominal Ø93 to Ø102. The four heat sets move to the outer face at Y43.8, leaving the full 7.8 mm supports and 1.3 mm pilot floors in the chamber wall.
- **Clearance gauges:** the gold shapes use the Ø7.6 × 2.2 head envelope of an [M4 × 6 button](https://www.accu.co.uk/socket-button-screws/8127-SSB-M4-6-A2). Each has 4.5 mm nominal reach into the assumed 5 mm insert and 2 mm to the pilot floor. The closest head is 0.83 mm from the grip; all have 1.2 mm radial clearance to the Ø82 barrel envelope. A Ø7.6 × 100 straight approach clears at each site. These are CAD checks, not approved hardware or a clamp-load test.
- **Critical limit:** from the unrecessed front face to the sleeve floor is 9.2 mm. The four inner passages end against solid PA12; space behind the sleeve is **zero**. Neither a plain through-bolt nor an added rear nut is supported by this model. Keep the inner attachment within the stack to preserve the best optical result. Measure the real seats, hole circle, useful thread length, flange and spigot before choosing retention. There is no thread in the sleeve in this study.

## What changes on film

[Interactive comparison](illumination.html) · [30 positions × 3 apertures](illumination.csv) · [Rear-space sensitivity](reserve.csv) · [Axial section](field.pdf) · [Independent point checks](field.csv)

Use **Split mount** and **Original** at the same distance. The viewer's **Helicoid only** is the fixed barrel by itself. Mechanical loss excludes the optional lens estimate. The table is for Toyo f/16; the first two columns of percentages are **light lost at the corner**, the last two are **fraction of the entire negative losing at least one stop**.

| Focus from film | Original corner | Split corner | Original area | Split area |
|---|---:|---:|---:|---:|
| Infinity | 3.0% | 0% | 0% | 0% |
| 1.50 m | 49.7% | 0% | 0.21% | 0% |
| 1.00 m | 80.6% | 0% | 0.83% | 0% |
| 0.80 m | 98.8% | 12.7% | 1.45% | 0% |
| 0.70 m | 100% | 51.2% | 1.98% | <0.01% |
| 0.60 m | 100% | 99.1% | 2.84% | 0.28% |
| 0.472 m | 100% | 100% | 5.26% | 2.27% |

![Cropped simulated upper-right corners at f/16](corners.png)

**Why the rear hardware matters.** The right-hand column simulates four hypothetical Ø7 × 3 recesses with 1.3 mm of wall and floor, treated as opaque Ø9.6 × 4.3 cylinders behind the sleeve floor. They are not part of either STEP. They bring the modeled 1 m, f/16 corner loss back up to 62.9%. For this diameter, the first contact with the ideal full-gate bundle is only **1.91 mm** behind the floor at f/16 and **1.21 mm** at f/11 at 1 m. These distances include no tolerance. The limit compares the distance from each bolt axis to the scaled film rectangle with the sum of the hardware radius and projected pupil radius. Zero means the envelope already meets the unrestricted bundle at the floor, not that the whole corner goes black.

At 1 m the nominal f/11 corner loss falls from 72.1% to 0%; at f/4 it falls from 66.2% to 33.1%. The remaining close-focus shadows come from the chamber throat, sleeve and fixed bore. They overlap. The model integrates weighted straight rays from the gate to a uniform apparent exit pupil and checks the external solids as far as the rear lens cell. It does **not** trace refraction through the glass or predict the real lens's shading or resolution. Zero means no blocked samples. The original and split maps use the [same assumptions](../M65_sleeve/illumination.md); the split run also tests the web, strap roots, gap shields, insert and button envelopes. The point check found no clipping at the sampled Lomo f/16 corners.

## Checks and limits

[Mount, seats and seals](fit.json) · [Rangefinder and register](review.json) · [Movement](motion.json) · [Ray checks](optics.json)

- Both STEP assemblies retain 70.80–84.80 mm shutter-to-film register. At 1,401 positions the nominal cam increases monotonically to 8.6252° and the maximum equivalent extension error is below 0.00008 mm. This is numerical agreement, not assembled accuracy. The open inner joint cannot establish stiffness, preload or repeatability.
- Both printed shells passed the closed-mesh and sampled thin-wall screens. The capped CAD cavity is isolated at perfect contact; lifting the rim or opening the rear seal by 0.10 mm connects it to outside air. Check real contact, PA12 opacity, grip loading, film flatness and fogging. The Toyo slides still pull left; Lomo still ejects downward with the [lower keeper release](../M65_sleeve/README.md#lomo-bottom-release).
- These are independent study files, not replacements for the order drawings. Retain the original viewer for comparison. With the project environment and `requirements-optics.txt` installed, run `python split_fit.py` and then `python split_light.py --jobs 4` from the repository root with assertions enabled.
