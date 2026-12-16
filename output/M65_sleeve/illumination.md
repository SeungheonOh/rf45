# Toyo 4×5 | How much of the picture darkens?

[Offline viewer](illumination.html) · [All 180 cases, CSV](illumination.csv) · [Hardware only](illumination_mechanical.png) · [Uniform field with lens estimate](illumination_estimate.png) · [Test scene with lens estimate](illumination_landscape.png)

The black areas in the near-focus simulation occupy only part of the four corners. At **1 m and f/16**, the corner loses 81% (2.36 stops), yet **only 0.83% of the frame** loses at least one stop. At **0.472 m** the same threshold covers **5.26%**. The modeled Ø59 mm bore on its own accounts for only 0.04% of the frame at that threshold. Shadows overlap; hardware losses cannot be added.

Open the HTML in a desktop browser. Choose an aperture and distance, then compare **Full assembly** and **Helicoid only**. With the lens estimate off, **None** is the unshadowed reference. Use the stop map to locate the edge shadows. The test landscape is an illustration with constant framing, not a prediction of depth of field. A local photo is centre-cropped to the gate. Leave the lens estimate off if the photo already includes shading. Compare distances uses the current scene and lens setting.

## Hardware alone, relative to the unobstructed pupil

Each aperture cell is **light lost at the extreme corner / stops lost**. A blocked point has no transmitted samples; it does not mean the whole frame is black. **Area** means the percentage of the whole negative losing at least one stop. **Mean** is the spatial average of local fractional losses, not the integrated power loss. The last three columns are f/16 only. All distances are from the film, not the front rim. Closely spaced rows include both whole millimetres of travel and common focus distances.

| Focus, m | Travel, mm | f/4 | f/11 | f/16 | Area ≥1 stop | Mean | Bore alone, corner |
|---:|---:|---:|---:|---:|---:|---:|---:|
| ∞ | 0.000 | 37.0% / 0.67 | 15.0% / 0.23 | 3.0% / 0.04 | 0.00% | 0.01% | 0.00% |
| 10.000 | 0.429 | 39.2% / 0.72 | 19.3% / 0.31 | 7.4% / 0.11 | 0.00% | 0.02% | 0.00% |
| 5.000 | 0.872 | 41.6% / 0.78 | 24.0% / 0.40 | 13.0% / 0.20 | 0.00% | 0.04% | 0.00% |
| 4.383 | 1.000 | 42.4% / 0.79 | 25.4% / 0.42 | 14.8% / 0.23 | 0.00% | 0.05% | 0.00% |
| 3.000 | 1.487 | 45.2% / 0.87 | 30.8% / 0.53 | 22.0% / 0.36 | 0.00% | 0.08% | 0.00% |
| 2.271 | 2.000 | 48.3% / 0.95 | 36.7% / 0.66 | 30.2% / 0.52 | 0.00% | 0.14% | 0.00% |
| 2.000 | 2.295 | 50.1% / 1.00 | 40.2% / 0.74 | 35.1% / 0.62 | 0.03% | 0.18% | 0.00% |
| 1.568 | 3.000 | 54.4% / 1.13 | 48.5% / 0.96 | 47.1% / 0.92 | 0.17% | 0.31% | 0.00% |
| 1.500 | 3.152 | 55.3% / 1.16 | 50.3% / 1.01 | 49.7% / 0.99 | 0.21% | 0.34% | 0.00% |
| 1.217 | 4.000 | 60.3% / 1.33 | 60.2% / 1.33 | 64.1% / 1.48 | 0.47% | 0.55% | 0.00% |
| 1.200 | 4.065 | 60.7% / 1.35 | 61.0% / 1.36 | 65.1% / 1.52 | 0.50% | 0.57% | 0.00% |
| 1.006 | 5.000 | 66.0% / 1.56 | 71.6% / 1.82 | 79.9% / 2.32 | 0.82% | 0.86% | 0.00% |
| 1.000 | 5.039 | 66.2% / 1.56 | 72.1% / 1.84 | 80.6% / 2.36 | 0.83% | 0.87% | 0.00% |
| 0.900 | 5.727 | 70.0% / 1.74 | 79.6% / 2.29 | 89.9% / 3.31 | 1.09% | 1.12% | 0.00% |
| 0.867 | 6.000 | 71.4% / 1.81 | 82.4% / 2.51 | 93.1% / 3.86 | 1.20% | 1.23% | 0.00% |
| 0.800 | 6.634 | 74.8% / 1.99 | 88.6% / 3.13 | 98.8% / 6.40 | 1.45% | 1.48% | 0.00% |
| 0.767 | 7.000 | 76.6% / 2.10 | 91.8% / 3.60 | 100.0% / blocked | 1.60% | 1.63% | 0.00% |
| 0.750 | 7.206 | 77.6% / 2.16 | 93.4% / 3.93 | 100.0% / blocked | 1.69% | 1.72% | 0.00% |
| 0.700 | 7.888 | 80.9% / 2.38 | 98.0% / 5.66 | 100.0% / blocked | 1.98% | 2.01% | 0.00% |
| 0.693 | 8.000 | 81.4% / 2.42 | 98.6% / 6.16 | 100.0% / blocked | 2.03% | 2.06% | 0.00% |
| 0.650 | 8.715 | 84.6% / 2.70 | 100.0% / blocked | 100.0% / blocked | 2.35% | 2.38% | 0.00% |
| 0.635 | 9.000 | 85.8% / 2.81 | 100.0% / blocked | 100.0% / blocked | 2.49% | 2.51% | 0.00% |
| 0.600 | 9.740 | 88.7% / 3.15 | 100.0% / blocked | 100.0% / blocked | 2.84% | 2.87% | 0.00% |
| 0.589 | 10.000 | 89.7% / 3.28 | 100.0% / blocked | 100.0% / blocked | 2.96% | 2.99% | 0.00% |
| 0.552 | 11.000 | 93.1% / 3.85 | 100.0% / blocked | 100.0% / blocked | 3.49% | 3.51% | 0.00% |
| 0.550 | 11.047 | 93.2% / 3.88 | 100.0% / blocked | 100.0% / blocked | 3.51% | 3.53% | 0.00% |
| 0.521 | 12.000 | 95.9% / 4.61 | 100.0% / blocked | 100.0% / blocked | 4.03% | 4.06% | 11.20% |
| 0.500 | 12.775 | 97.7% / 5.42 | 100.0% / blocked | 100.0% / blocked | 4.49% | 4.52% | 32.03% |
| 0.494 | 13.000 | 98.1% / 5.73 | 100.0% / blocked | 100.0% / blocked | 4.63% | 4.66% | 38.71% |
| 0.472 | 14.000 | 99.6% / 7.83 | 100.0% / blocked | 100.0% / blocked | 5.26% | 5.30% | 68.44% |

Numbers are model estimates, not manufacturing tolerances or calibrated meter readings. The worst point can lie several millimetres **along** the top or bottom edge because of the insert supports. A nonzero corner reading does not rule out a black spot next to it. Gate and alignment errors matter especially near a sharp cutoff.

## How the estimate works

- **Geometry.** The 120 × 95 mm gate is sampled on a 0.125 mm grid. Use the reimported [Toyo STEP](Toyo.step) with slide out. Test the frame, chamber, sleeve, flange and fixed helicoid bore together, then the fixed helicoid alone. Rays stop at the nominal back of the lens cell. The 59 mm bore, male reach, loaded register and actual gate are unmeasured. See [diagonal section](field.pdf).
- **Photometry.** Integrate a uniform apparent exit pupil. For pupil plane distance D and transverse ray displacement s, the weight is proportional to D²/(D²+s²)², including incidence and projected solid angle. Sum visible weights and divide by the sum for a clear pupil at that field point. Loss = 100 × (1 − transmission); stops = −log₂(transmission). The stop map clips at 5 stops for display. CSV calculations use unquantized ratios; the browser compresses its maps in square-root light.
- **Lens option.** The [Nikon SW 65/4 drawing, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) gives a 70.8 mm register and Ø16.6 mm pupil. Use D = 46.3 + 18.1 + travel in mm and scale pupil diameter by 4/N. The optional estimate normalizes the ideal disk integral to the on-axis value; for a small pupil this approaches [cosine-fourth falloff](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/sensor-relative-illumination-roll-off-and-vignetting/). This is **not a measured Nikon illumination curve**. Real off-axis pupil shape, internal barrel clipping, prescription, scatter and film response are unknown. In particular, the rated Ø110 mm f/4 circle at infinity is smaller than the 153 mm gate diagonal. The Ø170 mm f/16 rating does not promise even illumination. No hard mask was applied at either rating.
- **Coverage of the calculation.** Mirror one quadrant of the symmetric optical opening. Use equal-area spiral samples in three nested bands, cumulatively 512, 1,024 and 1,536 pupil rays per grid point for f/16, f/11 and f/4. Point probes use 16,384 rays per band. The corner is 0.05 mm inside both edges. The diagonal probes are scaled to 90% and 95% of that point; upper_diagonal is at (47.45, 47.45) mm. CSV rows distinguish the installed assembly and isolated helicoid; unprefixed losses are mechanical. The combined columns include ideal lens roll-off versus the centre. Uniform-scene flux loss weights the integrated mechanical deficit by the ideal lens illumination.
- **Checks.** At infinity, 1 m and full travel, a second grid with 0.5 mm pitch and half the rays changed mean transmission by less than 0.01 percentage point. The sampled quadrant spread stayed below 1.3 percentage points. The 120 earlier f/16 probes agree within 1.7 points despite different weighting and density. Independent integration over the isolated circular bore agreed within 0.10 point at the sampled corners. These tests check numerics, not the real hardware.

## Reproduction

Use the repository environment plus `requirements-optics.txt`. Run `.venv/bin/python illumination.py --jobs 4` after the current sleeve and field exports. This rebuilds the interactive file and CSV. In the viewer, choose **Compare distances → Save comparison** to export the sheet for the selected mode.

Before treating the prediction as a camera limit, compare a uniform target with the lens alone, the helicoid and then the complete mount at the same aperture and extension. Use linear data, centre-normalize each frame, disable automatic shading corrections and compare ratios only where the bare reading is well above noise.
