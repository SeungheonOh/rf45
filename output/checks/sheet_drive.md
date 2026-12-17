# Can sheet replace the six machined parts?

**Comparison only · 2026-12-16 · one camera · USD before shipping and tax.** The [main parts list](../order/budget.csv) and the production drawings have not changed. JLC prices are web previews for one of each individual trial part, not acceptance of the engineering requirements. No orders, labor, insert purchase or installation fees.

## Where the $521.34 goes

| Both backs | USD | Basis |
|---|---:|---|
| Six machined parts, all shared | 233.32 | $99.85 bearing supports, $90.27 moving linkage, $43.20 light sleeve |
| Black prints | 75.53 | $40.47 for both chambers, $35.06 for all other prints including coupon |
| Existing sheet parts | 31.13 | Includes both grip arms, support, pickup plate and rod, retainers and Toyo pressure frame |
| Catalog prices and one previous price | 44.81 | Not a cart or guaranteed pack quantities |
| Unconfirmed allowances | 136.55 | Includes $32 guide screws, $27 adhesive/supply allowances, $16 springs and $7 bridge spacers |
| **Total** | **521.34** | $339.98 JLC previews + $181.36 loose parts, consumables and templates |

[Full breakdown](../order/budget.md). The $136.55 is not a JLC charge. The $181.36 includes purchases such as a bottle of retaining compound, not the value of the drops used. Deduct consumables only if already owned. The heat-set inserts already count as $0.

## Direct cost comparison

| Function | Current | Trial | Difference before remaining work |
|---|---:|---:|---:|
| Rocker, eccentric and cam | $34.59 + $30.46 + $25.22 | $2.27 rocker + $2.31 mirror blank | $85.69 available for the track, locks, revised pickup, bearing location and calibration |
| Service cover and bearing bridge | $54.44 + $45.41 | $5.86 + $2.85 stainless blanks | $91.14 available for measured seats, stops, threads, countersinks and alignment |
| Dry M65 sleeve | $43.20 | $2.48 aluminum ring + $1.24 printed light shield | $39.48 available for attachment and qualification |

The arm prices are for revised bare 5052, 2.50 and 2.00 mm, 653.10 and 849.39 mm³ respectively. The 304 cover and bridge are **separate feasibility probes** of the old pivot layout with through holes and no precision pockets. The cover first requested manual review; $5.86 is the 304 editor preview only. They cannot be combined with the new arms as drawn. [JLC sheet specifications](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) list ±0.10 mm cutting and hole diameter tolerance. Do not treat a laser hole as an H7 fit or assume that tapping, bearing alignment or an inspection report is included.

- With the $90.27 linkage replaced by just the two blanks, both backs would be **$435.65 plus missing work and hardware**. If the eccentric is retained, add $30.46. The $4.58 price is not for an assembled or finished mechanism.
- With only the split sleeve, the corresponding figure is **$481.86 plus attachment**. The two substitutions together give **$396.17 plus unresolved costs**, including changes to the retained machined supports. Do not use $396.17 as an order total.
- A bare $8.71 pair of support sheets is not an acceptable substitute yet. A Ø7.10 opening at ±0.10 gives up to 0.10 radial play against nominal Ø7 bearings, versus a 0.002 mm loaded-motion allowance. Removing the shoulders also loses the axial stops. A shaft alone does not set correct center distance, squareness and height. A pair of aligned bearing cartridges or an assembly fixture with controlled axial stops is needed. Retain the machined datum parts for the first arm test.

## Let a stock rod set the working surface

![Straight track and follower at both ends](sheet_drive.png)

The input arm carries a straight, ground Ø2 × 14 cylindrical track. The existing Ø5 MR52 follower moves to the mirror arm. The laser-cut edges carry load but never run against the roller. This changes the motion law: the roller moves along a straight line that itself rotates. A longer contact path helps avoid running off the end, but does not average out a local bump. The ground surface avoids transferring laser-edge roughness into the angle.

The trial uses the existing 150 mm base, Ø4 axes, Ø2 follower pin, shutter extension and one vertical mirror adjustment. The roller runs on the side that **opposes** the mirror spring. Signed torque from the contact is −47.21 to −30.75 N·mm per newton on the mirror and positive on the rocker. A reversed track would lose contact. The intermediate stock rod, its end chamfers, straightness and hardness are not yet sourced or qualified. Use the cylindrical middle, not the chamfers.

**Geometry.** Finder coordinates in mm; +Y toward the lens. Mirror shaft (75, 0), input pivot (14.84877, −6.28639), input roller at infinity (47.20, 0), mirror follower at infinity (16.72036, 13.42414). The normal pointing from the follower toward the track is at −2.814173 radians. The centerline sits 3.5 mm from the roller center along that normal. Nominal contact travel is 10.884 mm; the smallest end reserve in the ideal three-point error sweep including park is 1.208 mm **before** chamfer and longitudinal assembly errors.

**Practical adjustment concept.** Use two independently shimmed rail ends for line offset and angle, and a movable follower axle in a short transverse slot for curvature. No adjustment of the two main pivots. Keep positive axial stops and a mechanical clamp on the follower; do not rely on a loose pin sitting in a laser slot. The blanks do not include a finished locking shoe, rail clamp or precision positioning fixture. The drawing shows the necessary stand-off gap, not a floating rod intended to work without supports.

1. Establish shutter-to-film register on the actual back. Use a calibrated reference for the lens, not a tape-measured subject distance.
2. Set infinity with both rail ends together. At 14 mm extension, adjust the difference between ends for gain. At 7 mm, shift the follower in its slot to correct midrange. The adjustments interact: repeat all three until they agree. Vertical coincidence remains independent.
3. Lock, then verify uncalibrated intermediate stations in both directions, several orientations, and after settling. For the ±0.010 mm reference-error sweep the calculated adjustment demands reach 0.954 mm of follower slide, 1.028° of rail rotation and 0.859 mm normal offset. Nominal end gaps span 0.19–1.85 mm before cut-edge errors. Set the actual working surface, not the laser outline. Adjustment hardware must hold these settings without slip. Bench repeatability is not established.

## Does the optics model pass?

![Required mirror angle, straight-track output, residual and f/4 blur](sheet_focus.png)

[Vector graph](sheet_focus.pdf) · Regenerate with `python sheet_focus_plot.py` (Matplotlib). For extension `x` in mm, the model requires a mirror rotation in radians of `0.5 atan2(150 x, 4225 + 167.28 x + x²)`. The angle is half the triangulation angle. The track rotates while the follower swings about a different pivot, so the effective lever arms vary. At 7 mm, a constant ratio gives 4.313° instead of 5.457°. The calibrated straight track follows the nonlinear target; the sampled nominal peak residual is 0.332 arcseconds. The largest on-axis blur attributable to curve mismatch alone is 0.037 µm, not a prediction of physical resolution.

At 14 mm extension the subject is 472.3 mm from the film. With perfect focus, hold the lens fixed and solve `16.6 |u − 14| / (64.4 + u) = 0.050` for the two required image extensions `u`. The corresponding subject distances are `91.5 + 14 + 65 + 4225/u`, or 467.3–477.4 mm. This leaves about 5 mm of subject motion in either direction **only before other errors**. The bottom plot includes those modeled errors, not subject motion. At 35 µm input drift, the 20.73 µm contact-error case first exceeds the target at 9.73 mm of extension; the 15 µm case stays below it. Verify on the intended film plane at f/4 approaching intermediate distances from both directions.

Run `python sheet_check.py` from the repository root for [the numerical results](sheet_drive.json). The check solves the actual angular contact constraint rather than interpolating a focus table. It uses the existing lens and RF model at 1,401 positions over 0–14 mm. The setting solver changes only the three physical adjustments above. No software correction is applied between calibration points.

Relative pivot, follower and input-arm offsets are tested at ±0.20 mm in each coordinate (two opposite 0.10 errors as a stress case, not a guaranteed position tolerance). This gives 64 corners plus nominal, or 513 cases when each calibration point also has an independent signed error. These are sampled combinations, not a proof over all tolerances. The main optical error terms are retained: 0.040 mm register, 0.020 mm lens fit, 0.4 arcmin mirror, 1 arcmin observer and 0.002 mm pivot contribution at the input. This is a planar horizontal test, not a new full 3D optical qualification.

| Setup | Calibration error in lens travel | Input drift | Remaining normal error* | Worst f/4 blur | 0.050 target |
|---|---:|---:|---:|---:|---|
| Infinity + close | ideal | 0.025 | 0 | 0.05434 mm | Fail |
| Infinity + mid + close | ideal | 0.025 | 0.02073 | 0.04779 mm | Conditional pass |
| Three points | ±0.010 | 0.025 | 0.02073 | 0.04987 mm | Essentially no margin |
| Three points | ±0.010 | 0.035 | 0.02073 | 0.05189 mm | Fail |
| Three points | ±0.010 | 0.035 | 0.015 | 0.04774 mm | Conditional pass |
| Three points, rough contact | ±0.010 | 0.025 | 0.100 | 0.10955 mm | Fail |

*Normal error is perpendicular to the track after calibration and includes track straightness, bearings, pivots, mount movement, elastic deformation and hysteresis. It is a **tested allowance**, not a measured capability. The 0.02073 value is borrowed from the previous mechanism, not evidence the new one meets it. The ideal three-point sweep reduced the maximum static image-plane miss from 0.10626 mm to 0.00499 mm; this is different from the blur diameter in the table.

### Mechanical holds

- A nominal two-blank CAD sweep over 41 poses through 14.49 mm park showed no arm-to-arm overlap, with 1.45 mm vertical separation, at least 3.00 mm wheel-to-rocker-body clearance and continuous rail contact. The current lower shell **hits the new pivot** in the separate static-obstacle test. The upper bridge misses the new axis. Relocate the seats, spring post and stop and repeat all tool, optical and assembly checks before ordering. These are not drop-in replacements.
- Peak mirror-side pressure angle is 59.14°, so this design does not improve every force. With the same LE 014A 03 M spring the original fixed post gives −0.0191 N worst modeled return. Moving just the fixed end to (52.60, −3.35) gives +0.01245 N. Spring length 20.94–22.24 mm, nominal pull 1.78–2.09 N. The nominal coil-to-arm gap screened at 0.69 mm. The calculation assumes ±5% spring, 1 N·mm friction, provisional gravity moments of 1.10 and 0.50 N·mm, and an additional 0.05 N·mm per modeled rotating contact. Confirm actual clamp mass, friction, load and wear.
- Peak roller and push forces are 0.681 and 0.388 N. A uniform 5.5 × 2 mm aluminum cantilever estimate reaches 0.0087 mm normal flex before slot, joint and rocker compliance. This consumes much of the 0.015 mm goal. The old pickup stiffness model at the higher force plus the trial input arm exceeds the 0.025 mm budget by **0.00235 mm**. Its 6.20 mm contact face is also too narrow for X39.76–47.68 through park. Try a locally widened 10.5–11 mm shoe with a stiffer upright, retaining the slim span. Recheck the fork screws and shell opening. A remaining normal error near 0.015 mm is a design goal, not a result.

## Other savings

- **M65:** the independent 1.2 mm 5052 load ring and [JLC black resin](https://jlc3dp.com/help/article/jlc-black-resin) shade passed nominal capped-volume screens on both backs assuming a continuous interface. The narrower Ø56.2 nose has 1.10 radial clearance to the nominal rear cell, and 0.40 axial clearance to the spigot shoulder. Keep metal under the nuts. Need a positive retainer or bonded subassembly with no joint leak; neither is priced. The trial also reduces the rear opening from Ø65.4 to Ø62.4. At f/16 infinity the simple full-pupil radius limit from the sleeve alone falls from 77.07 to 73.39 mm vs 76.53 mm to a Toyo corner. Do not silently accept this extra clipping.
- **Toyo guides:** check four M2 × 18 socket screws, Ø5 × 0.30 washers and Ø3 OD / 2.1 ID × 14 metal spacers instead of the $32 shoulder-screw allowance. Nominal engagement 3.70 mm, 0.95 mm before pilot floor, 0.20 radial frame clearance, 0.35 radial spring clearance. Confirm stock lengths, actual sleeve and head concentricity, washer support and loaded return. Not verified as a purchasable JLC set. The $32 is an allowance, not a confirmed saving. Lomo does not use these.
- **Chambers:** keep full-density zones only at the eight inserts per back. A second 0.20 mm raster estimate retained a cylinder of knurl radius +2 mm to pilot depth +1.2 mm at each insert, four 0.40 mm perimeters and six 0.20 mm skins each side. With ordinary 50% core elsewhere: Toyo 124.03 cm³, Lomo 103.14 cm³, compared to 136.25 / 116.11 when masking all seats and rails. With 20% core: 109.22 / 91.37 cm³. Same external faces. [JLC's default](https://jlc3dp.com/help/article/pla-plastic) is 50%; local modifiers and any price reduction require confirmation. No dollar saving booked. Test flatness, guide stiffness, opacity and fogging before adopting.
