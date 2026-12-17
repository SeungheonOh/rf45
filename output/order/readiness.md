# Can I order and assemble this at home?

**Not as one unchecked order.** The camera is designed for loose, finished parts and hand assembly. Both nominal CAD assemblies pass the motion and assembly screens. The precision parts, owned interfaces, press fits and spring loads are still conditional. No shop assembly, home tapping, pin cutting or reaming is assumed.

[Costs and sensitivity](budget.md) · [Purchase rows with links](budget.csv) · [Fabrication manifest](manifest.csv) · [Stock specifications](hardware.csv) · [Assembly and calibration](assembly.md)

## Order sequence

1. **Before paying for custom parts:** gauge the actual lens stack, mating flange, both backs and optics below. Resolve the [JLC inquiry](jlc_inquiry.txt) and the remaining three precision drawings. Do not buy cam or rocker blanks separately. Get an inspected finished-part price first.
2. **Low-cost samples:** start with the [$4.99 PA12 coupon](00_heatset_coupon.stl) and actual inserts; try a [Vello TSR-40](https://www.bhphotovideo.com/c/product/1425606-REG/vello_tsr_40_threaded_shutter_release_cable.html) only after confirming the mechanical socket. Measure its fixed collar and check firing/return before ordering the two jaws. Neither sample validates the full body.
3. **Check the small parts first:** verify catalog quantities, actual springs, pins, bearings, screw heads and spacer lengths. Select free-running sets, then approve the bearing seats and fits with the shop. Never force a dowel through a miniature bearing. A sharp camera requires more than parts that fit together.
4. **Release to fabrication in matched groups:** order the five finished drive parts to the drawings, the qualified PA12 prints, bare sheet work and remaining machined pieces. Use the file in the manifest once per line; where a web estimator needed a STEP instead of the cutting DXF, [budget.csv](budget.csv) records the input used. Only the support, pickup plate and rod need supplier bends. Hand-form the two different grip blanks. Cut the four nonmetal templates locally.
5. **Dry-fit and test before bonding:** mount the cassette on the bench, then assemble the grip and both chambers in turn. Prove return, shutter operation, retention and actual film focus; test light leaks and grip load before using film. See the [sequence and tool directions](assembly.md).

## What JLC can and cannot price automatically

The 2026-12-16 individual uploads cover nine raw PA12 lines including the coupon, six bare stainless sheet lines and eleven CNC lines. They are **estimator results**, not final quotes. Threads were selected for the rocker, cover and bridge. A CNC representative was contacted and the [written request](jlc_inquiry.txt) submitted with only the two individual part packets. Receipt is not acceptance. No parts were purchased.

- Laser cutting is appropriate for the strap blanks and removable locks. JLC lists [±0.10 mm cutting accuracy](https://jlccnc.com/capabilities) and [5052 sheet sizes](https://jlccnc.com/help/article/materials-supported-in-sheet-metal-fabrication), not the specified 2.15 mm 6061-T6 or 2.50 mm 7075-T651. A laser outline alone also cannot make the rocker's radial thread. The proposed cam error is about **33 times smaller** than that cutting tolerance.
- Even [JLC's tighter published EDM figure](https://jlccnc.com/capabilities/edm-machining-service) of 0.02 mm is insufficient as a guaranteed finished profile. The [tolerance sweep](budget.md#effect-of-cam-error-at-f4) finds 0.05481 mm modeled f/4 blur at ±0.020 and 0.09230 at ±0.100, versus 0.04687 at ±0.003. Those are sensitivity cases, not measurements of parts. Only use oversize blanks if the shop also delivers the finished, inspected track, bores and taps.
- JLC publishes a [30 × 10 × 3 mm minimum for flat metal CNC](https://jlccnc.com/help/article/what-are-the-maximum-and-minimum-processing-sizes-for-cnc). Both levers, the 2.50 bridge, miniature eccentric and thin brass trim need individual confirmation. Confirm the small Toyo pull bars, 3 mm beveled frame and dry sleeve's 1.20 rim, too. An accepted web upload does not waive limits. The two brass surrounds can be quoted as simple flat stock elsewhere if their drawings are met; keep the bezel countersinks.
- A manual quote replaces the corresponding estimate. Check all pack minimums, quantity breaks, procurement region, thread preparation, inspection and any setup charges. **No labor rate or cosmetic finish is added.** Stock hardware and supplies remain separate from the JLC fabrication rows; catalogue references and allowances are not a confirmed single-vendor cart.

### Precision drawing acceptance

| Loose part | Required before release |
|---|---|
| [Cam](step/C_profile_cam.pdf) | 6061-T6, 2.15 thick. Require smooth continuous working edge within ±0.003 normal to the registered [trace](cam_profile.csv), referenced to the spindle, not a free best fit. Ø4 and Ø2 H7. No edge rounding into track. |
| [Rocker](step/C_rocker.pdf) | 7075-T651, 2.50 thick. Ø4, Ø5 and Ø2 H7. Confirm actual axis positions, flatness and the M1.6 × 0.35 side thread into the bushing bore. |
| [Eccentric](step/C_input_eccentric.pdf) | Ø2 H7, 0.100 ±0.005 offset, fit to actual Ø5 bore with 0.004–0.020 diametral clearance. Verify tool slot. |
| [Cover](step/C_flush_service_cover.pdf) | Lower Ø7 H7 seats 1.70 deep in 2.00 floor; 0.30 remaining. Confirm two M2.5 through taps, stop and spring seats and countersinks. |
| [Bridge](step/C_bearing_bridge.pdf) | Four M2 taps, two Ø7.08 underside reliefs, 1.60 and 2.10 deep; 0.40 minimum remaining. Confirm thin shoulders, flatness and same shaft spacing as cover. |

Ask for measured positions and bore sizes. H7 controls size, not center locations, play or runout. The model allows 0.002 mm loaded motion per axis and 0.003 mm residual follower error. A stock RC bearing listing does **not** promise this. Check loaded lost motion with a suitable indicator or obtain measured parts, then check the assembled drive optically. If the supplier cannot confirm the geometry, hold those lines for another precision shop; do not upsize them to 3 mm or relax the track tolerance.

## Consolidated loose parts · both backs

Quantities below are installed or required for setup, not guaranteed retail pack sizes. [The shopping list](budget.csv) includes every fastener, adhesive, spacer, shim and consumable. Buy spares where selection is necessary; surplus is not included in the one-off estimate unless a pack is specified.

- **Eight dowels:** [MISUMI MSHHM](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf) 2-6 ×4 (two followers, two spring posts), 2-8 ×1 stop, 4-10 ×1 rocker, 4-15 ×1 spindle, 2-10 ×1 temporary assembly pin. Verify h7 stock, not interference dowels. [Seven installed heights](pins.csv); remove the setup pin before fitting the support.
- **Bearings and spacers:** four [MR74 open](https://www.avidrc.com/product/p/367/4x7x2-Open) and two [MR52 open](https://www.avidrc.com/product/p/669/2x5x2-Open). Select four [2.1 ID × 4 OD × 7 spacers](https://www.ebay.com/itm/298254226428) to within 0.02 spread. Verify free rotation, 0.10 roof relief, metal-only retention and no axial squeeze with the four M2 × 12 screws tightened. Keep 641 off tracks; dried VC-3 is for adjustment drag, not bearing retention.
- **RF spring:** one [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) with coplanar eyes. Eye clocking and unit price need confirmation. Check 1.33 N at 19.13 and 1.60 N at 20.23 inside the loops, each within 5%. Verify both post tip gaps 0.20 ±0.05. The worst modeled residual return is just **0.007 N** with the weaker spring and extra bearing drag. Test every orientation and release from the near stop; reject rubbing, incomplete return or hysteresis.
- **Adjustment and pickup:** two M1.6 DIN 934 nuts, two M1.6 × 5 and one M1.6 × 3 flat set screws. Two M2 × 10 pickup screws with washers and nuts, eight 0.50 shims nominal (one 10-pack), selected pairs of 0.05 / 0.10 / 0.20 trim shims. Match left/right stack thicknesses. Six plain M3 nuts overall: four flange, two trigger.
- **Grip:** one M6 × 150 DIN 912, M6 DIN 985 nut, Ø18 and Ø12 washers, one 5 mm standoff, two 15 mm collars and one [100 mm aluminum tube](https://www.servocity.com/metric-aluminum-tubing/). Confirm spacer end squareness, bolt thread ≥24 and the actual locknut height. The cable clamp takes two M3 × 18 buttons. See [stack and tool access](assembly.md#grip-and-cable-release).
- **Inserts:** 22 M2, 2 M2.5, 4 M3 and 8 M4 installed. Add three of each if testing the full [coupon](coupon.csv). Check the [actual kit](https://www.amazon.com/dp/B0D2KB8743), not just the thread label. Of [36 pilots](heatsets.csv), 15 lack a full twice-knurl-diameter boss: eight M4 chamber, four M3 keeper and cover inserts 3–5. Test representative thin walls for splitting, pullout and creep as well as the coupon.
- **Toyo:** four [AMPG STR601M3X14](https://us.c.misumi-ec.com/book/1AM1_USA_02/pdf/0020.pdf) shoulder screws, four pressure pads and four springs. The screw needs a Ø3 × 14 shoulder and **M2** tip. The [Lee metric catalog, p. 135](https://www.leespring.com/sites/default/files/2021-02/compression-springs-lee-spring-us.pdf) gives a close stock candidate, LCM045B 05S. The stainless rate is 5/6 of the music-wire rate. This gives 11.60 / 24.17 N instead of the CAD reference 11.95 / 24.89 N seated/open. Nominal 0.35 radial guide clearance and only 0.20 radial margin at the screw head: verify centering, force, stock and minimum quantities before buying the set.
- **Lomo:** two identical locks, four M3 × 6 buttons. No lock spacers or rear gasket. The front dry sleeve and two strap-gap shields remain; the soft front lens gasket is for the finder glass only.

## Physical acceptance checks

| Interface | Check on the bench |
|---|---|
| Owned M65 and shutter | Ø82 × 5, Ø72.50 screw circle, Ø4.50 bores with recessed M3 seats. Check Ø58 sleeve in fixed bore, lens rear clearance and non-rotating pickup. Confirm retainer and cell seating with 1.50 assumed board web and 1.50 pickup. Measure from rear of helicoid to shutter shoulder: 23.50 / 37.50 assumed, not measured. |
| Film position | 70.80 at infinity and 84.80 at close, shoulder to film. Check both sides of a loaded Toyo and the real Instax plane. Verify register ±0.040 and lens-fit contribution ≤0.020. Calibrate actual image focus before adjusting coincidence. |
| Prints and glass | [PA12 MJF](https://jlc3dp.com/help/article/pa12-hp-nylon) ±0.30 mm through 100 mm and ±0.4% above does not guarantee register, flatness or pilot sizes. Check 3.55 nut slots against 3.20 flats, mirror V seat, glass edge, 0.25 radial main pocket clearance and actual splitter gaps. Inspect powder evacuation and opacity. |
| Grip and release | Trial-form the two roots: 1.00 nominal ligament and 4.52% estimated peak developed edge strain. Check the bracket within 0.25 over 50. Prove load over padding before carrying. Validate shutter connector, plunger, hand clearance and cable return through focus. Unplug and swing clear for service. |
| Optical and back test | Check both directions at infinity, several intermediate targets and 14 extension. Test left-side holder and slide travel, Lomo grooves, lock removal and downward ejection. Both dry 2.50 lands close in nominal CAD; a simulated 0.10 lift opens a path. Fog-test every seam under load; CAD cannot prove light tightness. |

The assembly checks sample 15 drive stations plus park, 43 screw-head approaches, separate flange and adjustment access, and 16 cassette insertion heights. The optical calculation samples 1,401 focus positions and 2,916 trim/error combinations per cam allowance. Passing these checks does not qualify actual production parts.
