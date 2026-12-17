# Toyo / 65 · Compact optical rangefinder

[Infinity STEP](output/framelines/compact/compact.step) · [Near STEP](output/framelines/compact/compact_near.step) · [Dual foil](output/framelines/compact/foil.dxf) · [Mirror vane](output/framelines/compact/vane.dxf) · [Checks](output/framelines/compact/checks.json)

**107 × 35 × 34 mm**, excluding the support and the original moving pickup strip. The case is 85 mm shorter than the original 192 mm bar. Its left end is flush with the Toyo shoulder; the eyepiece is recessed. Both frame patterns are fixed at infinity. Only the focus patch moves. This is a separate experimental head, not a production parts order.

## Inside

Hide the three `C_compact_*` pieces in the STEP. The view is a straight reversed Galilean telescope. One existing splitter admits the original first-surface mirror's image from the side. A small central negative lens matches the patch scale. The fixed foil surrounds the patch aperture in the side arm. A single translucent guide carries ambient light from the middle front window to the foil. There is no zoom, relay, frame drive, removable card, extra folding mirror or battery.

The main view is at camera X −61, Z 87.5. The mirror is directly over the new pickup center X +9. Both axes are at Y −10.78; the scene looks toward +Y. The 70 mm baseline at 11/23 magnification gives **33.48 mm effective baseline**. Shortening the baseline reduces focusing sensitivity. Do not transfer the original 150 mm accuracy results to this head.

The strip, its screws and shims move 48 mm toward the lens centerline. The compact version has a new annular connector with a short upper tab, a shortened saddle with a new mounting pattern, and a Ø1.5 pin through the strip. The pin slides in the vane on the mirror spindle. The old rocker, long cam and spring cassette are absent. This is not a bolt-on swap with the original saddle or connector.

At extension e the spindle turns by half the angle subtended by the baseline at the focus distance measured from the mirror. In vane coordinates the pin follows `(r sin θ, r cos θ)`, with `r = 4.30 + e`. The closed slot drives both directions. The 14 mm stroke turns the mirror 4.123°. The [vane DXF](output/framelines/compact/vane.dxf) is in XY about the spindle, +Y toward the subject; 2 mm stock, Ø4 shaft. The nominal **0.005 mm radial slot play** requires precision finishing. A loose print is not a functional cam. Check reversal error and preload on the bench.

## Fixed frames

The [foil](output/framelines/compact/foil.dxf) is a 22.4 × 18 × 0.05 mm opaque sheet with a Ø3.2 patch hole and 0.15 mm line widths. DXF coordinates are local Y and Z relative to the patch center: +Y toward the subject, +Z up. Keep the artwork facing the splitter and the guide behind it. Aim for a 23 mm reduced distance from the ocular to the artwork. The guide needs a scattering face and light isolation around the central hole.

- **Joined corners:** Toyo 120 × 95, centered. Projected foil extent 20.308 × 16.077 mm between corner centerlines.
- **Split corners:** LomoGraflok 99 × 62, print exits down. The [manual-based estimate](FRAMELINES.md#lomo-offset) places the film 1.90 mm left and 9.85 mm up. Inversion puts the Lomo center 0.322 mm right and 1.667 mm down on the foil. Confirm on the actual spacer before phototooling.

At infinity, both patterns target the corresponding gates. At 1.007 m they show about **20% more width** than the film records. At 0.472 m they show about **60% more**. The image center shifts too. Moving the focus patch never moves either frame. Use the ground glass for precise near framing.

## Glass

The [Surplus Shed negative meniscus list](https://www.surplusshed.com/search_lenses.php?type=NMN&diameter_to=19&diameter_from=30&focal_length_to=-11&focal_length_from=-11&sort=focal_length&sortby=+asc) and [positive list](https://www.surplusshed.com/search_lenses.php?type=PCX&diameter_to=12&diameter_from=16&focal_length_to=23&focal_length_from=23&sort=focal_length&sortby=+asc) list three candidates at $4.50 each. **$13.50 for raw glass**, not a complete finder. The STEP solids are fit envelopes, not measured prescriptions.

| Part | Catalog size | Required check |
|---|---|---|
| [L11482](https://www.surplusshed.com/pages/item/l11482.html) | Ø28.5, −11 mm meniscus | Full uncut diameter; measure the edge profile and principal plane against the 2.85 mm deep gauge. |
| [L14340](https://www.surplusshed.com/pages/item/l14340.html) | Ø13.6, +23 mm PCX | Measure center thickness, power and usable eye relief. Model assumes 4.8 mm thickness and index 1.52. |
| [L11744](https://www.surplusshed.com/pages/item/l11744.html) | Ø20, −11 mm meniscus | **Optician required** to edge a centered Ø3 patch core. Check 1.2 mm gauge thickness, wedge and matching magnification first. |

Reuse the 15.5 × 16 × 15 splitter and 26 × 10 first-surface mirror. Excludes edging, reticle, daylight guide, bushing, mounts and housing. No custom work should be ordered until a lens sample passes a trial on a sliding optical fixture.

## Verification

Run `python compact.py --cameras` with the repository dependencies. This writes the head files and a local `output/framelines/compact/cameras.zip` containing both installed cameras at infinity and close focus. The optional ZIP is ignored by Git. The other finder builds remain independent.

- 1,401 pin positions, five head poses and both installed backs at both stops passed the nominal clearance checks. All six STEP assemblies reimported. No continuous solid-sweep or physical validation is implied.
- 3,456 samples each for the direct and frame-light channels at a centered Ø2 pupil, plus 48 on-axis patch paths per pose. These are first-order centerline and obstruction checks. The taking lens and camera hide some lower-right scene detail: 77/201 Toyo and 74/201 Lomo bottom-edge samples at infinity. The separately illuminated marks can still appear over that region.
- Bench-test seat thickness, alignment, field distortion, corner sharpness, pupil, brightness, mirror leveling, wear and backlash. The housing still needs finalized retention, fasteners, seals and adjustment details. Check actual shutter access and pickup rigidity. Align the patch at infinity, then verify coincidence against ground glass at 1 m and the near stop in both directions.
