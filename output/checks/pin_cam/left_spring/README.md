# Swept cam · direct-hook trial

[Assembly STEP](curved_pin_trial.step) · [2 mm cam STEP](cam_2mm.step) · [Service cover STEP](cover.step) · [Clearances](clearance.json) · [Force and focus](comparison.json)

![Bare cam showing the longer transitions, hook hole and round hub](profile.png)

**Fit study only.** The arm has two holes: the Ø4.15 shaft bore and the Ø2.00 spring hole. The matching Ø2.00 hole in the cover takes the other spring leg. Neither spring post remains. Both temporary setup holes and the large wing by the mirror are gone. Use an external stop or fixture for initial clocking, not the old setup pin. The actual two Ø2 sliding contact pins remain on the rocker.

The free edge starts its gradual transition at the crest. The lower edge stays on the original pin-contact curve through the 14.70 mm profile limit, including detached park, then blends into the web. Both blends end at finder X 30 with horizontal tangents. The round hub is R4.60. Comparison of the two reimported STEP working edges gave zero difference at 1,561 samples. Nominal rotation is 8.62522° at 14 mm. This checks rigid geometry, not manufactured accuracy.

![Top, with the bridge removed](arm.png)

[Spring at infinity](infinity.png) · [Spring at close focus](close.png). The underside renders omit the cover to show the fixed hook. The STEP uses a solid coil envelope, not a spring manufacturing model.

## Direct-hook fit

**No matching stock SKU verified. Do not order the previous loop spring for these holes.** The [previous LE 014A 03 M listing](https://www.lily-bearing.com/products/le-014a-03-m/) describes standard loops at random orientation. These seats instead require opposite open 90° legs. The following is a candidate specification to check with a supplier, not a catalog guarantee.

- Fixed cover hole (38, −11.50); moving arm hole at infinity (14.25, 6.25). Dimensions in finder-local mm. Hole faces are at Z 72.50 and 77.05. Each straight leg enters 1.60 into a 2.00 plate, ending 0.40 short of the far face. No projecting tips.
- Proposed Ø0.40 wire, Ø3.50 coil OD, 35 active turns, 2.35 axial length from each leg center to coil, R0.85 centerline bends, 3.875 from coil centerline to each tip. Free leg-center pitch 18.70. The tube extensions are schematic; confirm end clocking, leg reach, hook strength and free pitch on the real part.
- Estimated 0.24245 N/mm using a 79 GPa shear modulus; initial tension assumed 0.50 N. The estimated leg spacing is **23.16–28.80** under coordinate offsets; peak demand **3.10 N** with the assumed force tolerance. No proof of fatigue life or load rating.
- With the bridge removed, locate the mechanism at detached park. Seat the downturned leg in the cover first. Hold the spring extended in a fixture and lower the arm onto the upturned leg, then fit the bridge and clock the mirror. Each axial insertion was sampled at 11 heights with the spring held extended. This does not test tool access or retention against twisting and shock.
- Check that both legs remain seated when reversing and tilting, that the coil does not rub, and that the rocker returns from close focus. Nominal coil-to-plate space is 0.525 per side. The 33-solid assembly passed the selected contact and interference checks at 58 poses. Hook retention, end geometry and spring strength require physical verification.

## Performance limits

The `existing` entry in the JSON uses the [earlier pinned pivot spring](../README.md) as a reference. The following figures are for the **direct-hook trial**. Return and push use the combined post and linkage scatter model; the active range is 0–14 mm. The detached stop is at 14.49 mm. Contact geometry is unchanged, so peak return pressure angle remains 60.37°.

| Sliding friction at both contacts | Minimum return (gf) | Maximum push (N) | Reversal blur (µm) | Loaded midpoint blur (µm) |
|---|---:|---:|---:|---:|
| 0.10 | 14.02 | 2.10 | 48.28 | 50.92 |
| 0.20 | 10.96 | 2.47 | 49.14 | 52.16 |
| 0.40 | 4.20 | 3.83 | 66.03 | 57.16 |

The return passes the proposed 10 gf threshold at moderate friction, **not** at high friction. The 50 µm f/4 limit is not assured. The reversal estimate adds the full direction difference after geometric calibration; the loaded midpoint estimate includes common bending from the spring and follower, clocking between approach directions and selecting 0.01 mm shims at 7 and 14 mm. These are separate models, not additive. Both include a 10 µm residual and the parent trial’s register, input and observer allowances.

The force scan uses 1,450 positions, 192 calibrated geometries, 16 anchor-offset combinations (±0.20 mm per coordinate), ±5% estimated tension, 0.10 journal friction and adverse gravity loads. It assumes planar force along the hole centers and does not resolve leg twist, edge wear, spring tilt or axial thrust. The focus estimates use nominal gravity-neutral load deflections. Confirm coincidence from both directions against ground glass.

Run `python left_spring.py` then `python left_check.py` in the project CAD environment after generating the parent trial. The latter reads both STEP assemblies for comparison.
