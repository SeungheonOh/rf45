# Toyo / 65 · In-line mechanical finder

[Head at infinity](output/framelines/inline/inline.step) · [Head at 0.472 m](output/framelines/inline/inline_near.step) · [Reticle artwork](output/framelines/inline/reticle.dxf) · [Cam slots](output/framelines/inline/cam_slots.dxf)

**Optical and mechanical prototype, not an order release.** The main view goes straight through the head. The only sideways path is the original 150 mm coincidence rangefinder. The casing encloses the zoom, parallax plate and drive; the original translating lens pickup enters through the front. No powered display, removable cards, extra folding mirrors or exposed overhead lever.

The finder corrects the **size of the field in the scene** by magnifying the scene as the taking lens focuses closer. The bright corners stay the same apparent size and move right and down together. The RF patch stays on the finder axis. A window in the roof supplies daylight to the edge of a single transparent reticle. The plate is in the upright real image, not on a window in front of the eye.

## Follow the model

1. Hide the five `C_inline_*` housing parts and `C_daylight`. The original `A_pushrod` drives the rocker and mirror as before. The upright on `C_focus_link` picks up the same 14 mm translation, upstream of the RF return spring.
2. Follow the input pin through the diagonal slot on `C_zoom_slide`. The slide travels 8.96 mm sideways. Its other two closed tracks position the positive variator and negative compensator independently. The compensator actually reverses direction partway through focus.
3. The long slot in the link drives the reticle pin sideways. Two inclined ways on the frame convert the same motion to a 1.239 mm right, 1.809 mm down shift. The light collector moves with the frame under a fixed window.
4. Hide the link, slide, cells and reticle frame to see the glass. From the scene: M12 → inverted image → field lens → splitter → moving relay → upright image with both frames → eyepiece. From the RF window: original mirror → second matched M12 → patch stop → field lens → same splitter and relay. The patch stop is 0.24 × 0.132 mm; the side spacing accounts for the unequal cube dimensions.

The head spans 198 mm in X, about 105.2 mm front to back at the finder and 43 mm high, excluding the saddle. The shortened crossbar stays over the original mount. The eyepiece housing projects 59.1 mm behind the original rear face. The small pickup tunnel at the other end reaches Y +42. All stations below are local mm: splitter center Y 0, +Y toward subject, +X right and +Z up looking from behind. To place the head on the camera add (13, −10.78, 0).

## Three net-positive groups

This is an independent real-image design. The [Epson manual](https://download.epson-europe.com/pub/download/194/epson19372eu.pdf#page=51) identifies a real-image finder, not a prescription for this camera. A [three-positive-group finder patent](https://patents.google.com/patent/US5936775A/en) illustrates why a positive group can include negative glass.

- Objective: matched 2.8 mm f/2.8 camera lenses used as passive objectives, with a +10 field lens 2.20 behind each first image. Main image Y +12.350; field lens +10.150.
- Erecting relay: +12 and −20, together **positive** (effective focal length 11.46 to 8.81). The relay inverts the image a second time, keeping the upright plane at Y −49.503. The cam solution fixes both conjugates over 57 mm of reduced distance.
- Eyepiece: +18 and +22 separated by 12, effective focal length 14.143. From the scene-facing artwork to the first principal plane allow 6.565, including 0.137 compensation for the 0.40 plate at assumed index 1.52. Nominal pupil plane 12.715 behind the last principal plane, only 6.715 behind the shell.

| Lens travel | Subject from film | +12 Y | −20 Y | Frame shift X / Z |
|---:|---:|---:|---:|---:|
| 0 | ∞ | −18.204 | −31.141 | 0 / 0 |
| 5 | 1.007 m | −16.296 | −30.857 | +0.442 / −0.646 |
| 7 | 0.767 m | −15.589 | −30.955 | +0.619 / −0.904 |
| 10 | 0.589 m | −14.574 | −31.359 | +0.885 / −1.292 |
| 14 | 0.472 m | −13.271 | −32.506 | +1.239 / −1.809 |

Let e be the 65 mm lens extension. With the main finder entrance pupil assumed at camera Y +17.5, the zoom ratio relative to infinity is `1 + e(139 + e)/4225`. The required relay magnification is 1.68 times that ratio. The fore/aft separation and axial position are solved in [real_image.py](real_image.py), not linearly interpolated between stops. This holds the gate scale on the reticle constant at `2.8 × 1.68 / (0.78 × 65)` mm per film mm. Angular gain increases from 0.426× to 0.643×. Changing the pupil location requires regenerating the cam.

## Glass shortlist

| Qty | Catalog part | Nominal diameter / focal length, mm | Function | Each, USD |
|---:|---|---|---|---:|
| 2 | [Arducam LN013](https://www.arducam.com/m27280m07s-2.html) | M12, 14 OD / +2.8 | Scene and patch | 12.99 |
| 2 | [Surplus Shed L13903](https://www.surplusshed.com/pages/item/l13903.html) | 9.6 / +10 DCX coated | Field lenses | 4.50 |
| 1 | [L13551](https://www.surplusshed.com/pages/item/l13551.html) | 16 / +12 DCX uncoated | Variator | 4.50 |
| 1 | [L5922](https://www.surplusshed.com/pages/item/l5922.html) | 15.5 / −20 DCV coated | Compensator | 4.50 |
| 1 | [L10992](https://www.surplusshed.com/pages/item/l10992.html) | 25 / +18 DCX uncoated | Eyepiece field | 4.50 |
| 1 | [L6711](https://www.surplusshed.com/pages/item/l6711.html) | 22.8 / +22 DCX coated | Eye lens | 4.50 |

**$52.98 glass subtotal** at advertised prices, excluding shipping, mounting, light guide, artwork, cases and the original splitter and mirror. Compare the [DCX list](https://www.surplusshed.com/search_lenses.php?type=DCX&diameter_to=9&diameter_from=34&focal_length_to=9&focal_length_from=23&sort=focal_length&sortby=+asc) and [DCV list](https://www.surplusshed.com/search_lenses.php?type=DCV&diameter_to=9&diameter_from=20&focal_length_to=-35&focal_length_from=-12&sort=focal_length&sortby=+asc). Arducam fulfillment is unconfirmed; [RobotShop](https://www.robotshop.com/products/arducam-1-27-m12-mount-28mm-focal-length-low-distortion-camera-lens) lists $13.66 each, restocking. The [LN013 drawing and specifications](https://www.arducam.com/doc/Arducam_M12_Lens_Kit_LK005.pdf#page=11) are the starting point, not proof that the full 4×5 field will be sharp.

## Artwork and machining

- Reticle DXF looks **from the eye**, in mm. Plate 18 × 14 × 0.40; nominal 0.08-wide scattering lines on the scene side. Reverse the transfer if viewing the artwork from the scene. Test edge illumination, a blackened perimeter except for the collector and clear optical bonding before commissioning a final reticle. Layer colors identify patterns; they do not require colored lighting.
- Toyo: joined corners on 11.134 × 8.814. Lomo: split corners on 9.185 × 5.752. Lomo center is 0.176 right, 0.914 down relative to Toyo. This is the inverse of the [estimated film offset](FRAMELINES.md#lomo-offset) for downward ejection, 1.90 left and 9.85 up. Measure the real spacer before making the plate. The case center and 19.4 mm register correction are not the gate center.
- Cam DXF uses local XY at infinity. Cut only **Slide, Variator, Compensator, Input** on the 2 mm slide. **FocusLink** is a fourth slot on a different part; use the STEP for its outline. Ø1.40 pins, nominal slot width 1.47. The 0.035 nominal radial play is a precision-fitting target, not a print tolerance. Assemble the stock linkage first, then the bottom and barrel, cells and guides, race, slide, upper link, window and lid. The contact foot needs a positive joint to the translating pickup.

## Verification and bench work

Run `python real_image.py` then `python inline_finder.py --cameras` with the repo dependencies. Omitting `--cameras` skips the local four-assembly ZIP. Only `output/framelines/inline` is written.

- [Ray report](output/framelines/inline/rays.json): 1,401 focus settings, 22,416 first-order corner rays including the two extreme radial pupil samples. The numerical gate reprojection residual checks the math only. **Centered Ø1 mm pupil**; no claim of a comfortable eye box. The assumed usable image radius is 3.40; the required diagonal radius is 3.297. There is little margin.
- [Geometry report](output/framelines/inline/geometry.json): four follower clearances throughout travel, endpoint solid intersections for both backs, midpoint moving-head checks, STEP reimport and 72 internal scene paths at each of three positions. These are samples, not a continuous collision proof or a full patch ray trace. The camera hides part of the lower-right scene: at close focus 77/201 Toyo and 66/201 Lomo bottom-edge sight lines meet hardware. The reticle is downstream so its marks remain available there.
- **Bench first.** Verify the M12 pair at infinity on a grid: actual back focus, clear diameter ≥6.60 at the first image, low distortion over the full diagonal, entrance location and assumed 13 mm exit-pupil distance. Match the patch scale and orientation. Confirm that the real +12/−20 pair keeps the image sharp at the plate through travel and that the eyepiece resolves all eight corners together. Check field curvature, flare, color fringes, daylight contrast and eye movement. The STEP curvatures, M12 cores and retainers are fit gauges, not optical prescriptions or measured glass seats.
- Shim the reticle and eyepiece to measured principal planes, then check a ruled target on both loaded film registers at infinity, 1.01 m, 0.472 m and intermediate settings, in both directions. Validate clamp access, guide preload, case closure, stray light, pickup stiffness, added torque, backlash and mirror return. The original RF force and tolerance analysis does not qualify the new drive.
