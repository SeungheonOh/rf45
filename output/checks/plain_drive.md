# Direct-pin rangefinder · comparison only

**Bench candidate: 62 mm from mirror shaft to sliding contact pin.** Keep the pin rigid in use, with a one-time adjustment along the arm before locking it. No ball bearings, separate track or eccentric in this comparison. The camera CAD, production checks, order files and prices have not changed. This is not a qualified assembly.

![Pin contact and modeled error allowance](plain_drive.png)

## What actually changes

- The two Ø2 pins stay fixed to their arms and slide against the pushrod and the finished straight edge. They replace Ø5 wheels. The input face must extend 1.50 mm closer to its pin center, and the cut edge must reach 1.50 mm farther than the former **working tangent**, not the old blank outline. Removing the add-on rod without adding metal leaves a gap. Neither change moves the lens register.
- At 62 mm span the pin sweeps about 11 mm along a straight edge. The long arm sets mirror angle, but **the effective lever is the perpendicular distance from the mirror shaft to the line of contact force**, not the arm's overall length. A small normal error divided by this lever gives angular error in radians. A shallower force angle can matter more than length.
- Clock the mirror on its shaft for infinity. Match the two pickup shim stacks to set reach, then shift the contact pin **lengthwise** on the mirror arm, not sideways across it as in the ground-rod study. Use all three settings, 0, 7 and 14 mm extension, iteratively. The modeled 62 mm trial needs up to 0.7211 mm pin adjustment from center, 0.65 mm reach change and 0.594° initial mirror adjustment. A clamped metal shoe must keep the Ø2 pin square and rigid after setup. A dowel loose in a laser-cut slot cannot do that. Pin retention, clamp size, driver access and centering are unresolved.
- For each Ø4 shaft, locate two brass sleeves rigidly in the supports. The **shaft needs running clearance** inside them. Dry-fit both together on a common shaft and check after fixing the sleeves. Provide separate axial stops with end clearance; neither the mirror nor rocker can float or scrape the plates. A raw cut hole is not a controlled press fit. No drilling or reaming assumed. See [housing and running-clearance distinction](https://toolbox.igus.com/wp-content/uploads/2023/08/plastic-bearings-tolerance.pdf#page=3); its plastic fits are not specifications for brass.

## Comparison

| Span | Effective lever over focus | Peak pressure angle | Smallest pickup margin, focus / incl. park | Allowed combined normal error | Worst f/4 blur with 15 µm error |
|---|---|---:|---:|---:|---:|
| 59.81 mm | 31.45–45.88 mm | 58.3° | −0.13 / −0.55 mm | 18.08 µm | 47.79 µm* |
| 62 mm | 30.31–44.28 mm | 60.7° | +0.32 / +0.26 mm | 17.66 µm | 48.04 µm |
| 70 mm | 27.08–39.91 mm | 67.2° | +0.33 / +0.33 mm | 14.73 µm | 50.21 µm |

*Optical numbers assume continuous contact. Negative pad margin means the pin center can run beyond the face in the sampled cases. Even positive margins exclude extra error locating the pad itself, chamfers and housing interference. The 62 mm span improves pad coverage, not roughness tolerance. These are three layouts, not a universal result for all longer arms.*

The 62 mm **fixed-hole** pin, setting only reach and mirror zero, gives up to 65.91 µm blur even at zero added edge error. That includes cases needing more than the available shim range. After adding the lengthwise pin adjustment, 10, 15 and 20 µm total error give 44.47, 48.04 and 51.81 µm versus the 50 µm target. The 17.66 µm is **not** all available for laser waviness. Include residual displacement from sleeve play, shaft tilt, pin mounting, flex, clamp slip and wear. For example, reserving 10 µm for everything except the edge leaves 7.66 µm for edge departure. No such shop capability or sleeve repeatability has been demonstrated.

### Check one edge before ordering a camera

1. Ask for a short test piece with the same alloy, stock thickness, cutting direction and pin-contact face. Keep starts, stops and tabs off the active length. [JLC's sheet table](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) gives ±0.10 mm cutting and hole-diameter tolerances. That does **not** mean a straight cut has 0.10 mm local waviness, nor does it guarantee microns of straightness.
2. Check for taper and burrs at the actual pin height. If needed, lap the whole edge lightly against a flat, rigid backing while keeping it square. Avoid rounding the face. A straightedge screens gross errors; it cannot certify the remaining microns. Sweep an indicator with a matching round contact along the working length, or qualify the assembled mechanism optically. Separate overall line position and tilt from local deviations. Do not assume a single surface-roughness reading describes straightness.
3. With sleeves and pins fitted, check smooth spring return and repeated focus **from both directions**, including with the camera turned on its side. Calibrate with a reference at the actual loaded film plane. Check at f/4 between reference settings and especially at 11–14 mm extension. Verify both backs; repeat after cycling. Reject sticking, contact loss or direction-dependent focus beyond the shared limit.

### Spring, cost and stock fit

At the 62 mm geometry with the previously relocated spring eye, the nominal planar sliding model gives +0.024 N minimum return and 0.70 N peak push at assumed pin friction 0.20. At 0.40 this becomes +0.010 N and 1.81 N. The 70 mm trial approaches wedging at 0.40. These are sensitivity cases, **not measured friction**. Local edge slopes, surface damage, stiction, lubricant migration, pin taper and misaligned journals could reverse that small margin.

The [four MR74](https://www.avidrc.com/product/p/367/4x7x2-Open) and [two MR52](https://www.avidrc.com/product/p/669/2x5x2-Open) cost $6 total in the previous estimate. Pins were already counted. Removing $6 from the earlier $434.15 two-back subtotal gives **$428.15 before replacement parts and repricing**, not a new total. No credit for the unpriced ground rod or clamps. The $99.85 machined support plates remain a cost placeholder: removing ball bearings neither fixes the shifted pivot nor proves sheet plates will hold parallel shafts.

No verified stock brass sleeve with the needed installed clearance in the existing 4 × 7 × 2 mm space. The [Oilite AAM0407-04](https://oilite.com/product/AAM0407-04) is bronze, 4 mm long and calls for a different shaft fit. The [4 × 6 × 2 listing](https://www.wkooa.com/product/oil-impregnated-copper-bushing-self-lubricating-sintered-bearing-4x6x2-pack-200) is copper, smaller OD and a bulk pack. Neither is a drop-in brass part. The previous lower-shell, bridge and spring-post conflicts remain open. Do not order this study.

### Reproduce

Run `python plain_check.py` for [data](plain_drive.json), then `python plain_plot.py` with Matplotlib installed. The 62 and 70 mm trials fit 15 stations by least squares with the same nominal 47.2 mm pickup X and mirror location. Bounds for the rocker axis X/Y and pin Y are −20…24, −9…5 and −3…14 mm; the face normal starts between −3.8 and −1.9 radians. These are search limits, not a 3D clearance test.

- Optical check: 1,401 positions, independent signed perturbations on six relative coordinates (±0.20 mm), line position (±0.10 mm), angular bias (±0.05 mm over 14 mm) and three calibration references (±0.010 mm extension). 2,048 corners plus nominal, not probabilities or a continuous tolerance proof. Quantize reach to 0.05 mm, then refit the adjustable pin for endpoint gain and clock the mirror. Fixed-hole cases use the same reach quantization but no pin movement.
- Retain the preceding 0.035 mm input drift, 0.002 mm input axis excursion, 0.040 mm register, 0.020 mm lens-fit, 0.4 arcmin mirror and 1 arcmin observer terms. Solve the two 0.050 mm blur boundaries for allowable displacement normal to the edge using the model's image extension. Local height errors are bounded after calibration; this is not a scanned edge or a model of pin bridging over short scratches.
- Mechanical check: nominal arms through 14.49 mm, quasistatic signed moment balance in both directions. The contact point is one pin radius from its axis. Friction opposes relative sliding on both pins. Include ±5% spring, 1.10/0.50 N·mm gravity allowances and the previous 1 N·mm mirror resistance as an extra reserve. Journal drag uses assumed 0.10 friction × 2 mm radius × the sum of applied force magnitudes per arm. This simplification excludes overhung reaction amplification, thrust, clamp mass changes and dynamic effects. The optical sweep is conditional on sufficient mechanical return and on measured total normal error.
