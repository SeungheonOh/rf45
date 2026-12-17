# Short cam and direct pushrod

[Assembly STEP](curved_pin_trial.step) · [Infinity](infinity.png) · [Close](close.png) · [Spring underside](spring.png) · [Checks](checks.json)

**Fit study only.** This is the mechanism and a section of the housing in finder coordinates, not a production camera. The upper bridge, cover and spring are hidden in the two top renders. In CAD, hide C_section and C_trial_bridge to inspect the mechanism. The spring is a clearance envelope, not a spring drawing.

![Short tangent mirror cam at infinity](infinity.png)

## What changed

The contact pin moves from (−13, 1.87) to (−4.60, 0.25) mm at infinity. The rocker pivot, input center, mirror shaft, optical target and [single spring with opposed hooks](../left_spring/README.md) stay fixed. The new [2 mm mirror arm](cam_2mm.step) keeps the computed pin envelope through the working range and overtravel. Its inner edge then continues along the final tangent. The outer edge follows at 5.75 mm normal offset up to the hub transition. The nose is a 1.20 mm deep half ellipse, outside the working profile.

| Quantity | Longer pin trial | Short pin trial |
|---|---:|---:|
| Mirror center to pin at infinity | 88.02 mm | 79.60 mm |
| Downward tangent at profile exit | 21.11° | 3.04° |
| Height lost from crest to exit, arm fixed | 1.143 mm | 0.030 mm |
| Peak forward / return pressure angle | 52.91° / 60.37° | 56.60° / 53.18° |
| Normal error budget with exact hole locations and zero | 35.44 µm | 33.40 µm |

The original roller arm exited at 2.39°. That visible slope is not the pressure angle. Shortening the reach improves the return pressure angle but increases the forward angle and slightly reduces tolerance to edge errors.

The [2.5 mm rocker](rocker_2p5mm.step) now has a solid R3.50 input end. The [rectangular pickup](pushrod.step) is 2.50 mm higher and 2.50 mm shorter than the pinned pickup. It enters a front window above the [continuous cover](cover.step). Feed the pickup from the front, not through the cover. Do not fit an input pin. The left Ø2 × 6 follower and the independent park stop remain. The rod holds infinity; the spring returns the mechanism toward close focus.

## Limits

- The 32-solid STEP was reimported. At 1,401 nominal positions the peak discrepancy from the prescribed mirror angle was below 0.005 arcsecond over 0–14 mm; mirror travel was 8.62522°. This is a geometry check.
- Both contacts stayed closed and the selected clearance pairs passed at 58 poses including 14.49 mm detached park. Nominal minimum checked gap was 0.21 mm from follower to bridge. The recalculated angular extremes of 192 calibrated layouts left 0.351 mm to the case at maximum rotation and 0.388 mm to the thrust washer at minimum rotation. These three extra checks vary the blade angle in the nominal housing; they do not stack physical case, hole and shaft errors.
- Hook insertion was sampled at 11 heights per end. The spring specification is provisional. Verify actual end fit, seating and free return in different orientations before relying on it. No catalog match has been verified.

| Sliding friction | Minimum return | Peak push | Loaded midpoint blur | Reversal blur |
|---|---:|---:|---:|---:|
| 0.10 | 14.25 gf | 2.18 N | 52.1 µm | 48.4 µm |
| 0.20 | 11.57 gf | 2.65 N | 53.2 µm | 54.5 µm |
| 0.40 | 6.42 gf | 4.76 N | 64.1 µm | 88.3 µm |

Force estimates include the same scatter and gravity assumptions as the direct-hook trial. The 10 gf return screen is missed at high friction. The two f/4 blur estimates are separate, not additive. They use the [parent calibration assumptions](../README.md), 10 µm residual contact error and signed relative coordinate cases through ±0.10 mm. Loaded midpoint calibration includes raised pickup compliance and both approach directions. Reversal adds the full modeled direction difference to geometric calibration. Neither provides a guarantee of ≤50 µm. Confirm the seated contact surfaces, spring retention, return and ground-glass coincidence from both directions at infinity, mid-travel, close focus and intermediate positions before release.

Run `python short_arm.py` from the project root in the CAD environment to rebuild just this trial.
