# TOYO / 65 · straight-arm rangefinder

**[Compact rangefinder](COMPACT.md)** · [Infinity STEP](output/framelines/compact/compact.step) · [Near STEP](output/framelines/compact/compact_near.step) · [Fixed frame foil](output/framelines/compact/foil.dxf). 107 × 35 × 34 mm, a 70 mm baseline and one direct mirror cam. Both frames stay fixed at infinity. Experimental; the production files and prices below describe the original head.

[Earlier in-line zoom experiment](INLINE.md) · [Infinity STEP](output/framelines/inline/inline.step) · [Near STEP](output/framelines/inline/inline_near.step).

[Earlier sliding-mask prototype](MECHANICAL.md) · [Infinity STEP](output/framelines/live/coupled.step) · [Near STEP](output/framelines/live/coupled_near.step) · [Sliding transparency proof](output/framelines/live/proof.pdf).

[Manual card variant and shared glass](FRAMELINES.md) · [Card sight preview](output/framelines/sight.png) · [1:1 cards](output/pdf/framelines.pdf).

[One-camera cost](output/order/budget.md) · [Parts and prices](output/order/budget.csv) · [Order readiness](output/order/readiness.md) · [Camera walkthrough](output/toyo65.mp4) · [Assembly sequence](output/order/assembly.md) · [Parts to quote](output/order/manifest.csv) · [Shop drawings](output/order/shop_cards.pdf) · [Hardware](output/order/hardware.csv)

![Toyo 4×5 camera with the coupled finder](output/Toyo.png)

One camera front, one 192 × 35 × 40 mm finder, two interchangeable light boxes. Camera and module STEP assemblies use common coordinates; individual shop files use local part datums. The lens faces +Y. Camera right as viewed from behind is +X. The film plane is Y=0.

| Assembly | Infinity | Close (+14 mm) | Rear module |
|---|---|---|---|
| Toyo 4×5, holder and slides pull left | [STEP](output/Toyo.step) | [STEP](output/Toyo_near.step) | [34.48 mm chamber](output/Toyo_chamber.step) |
| LomoGraflok, left entry, exit down | [STEP](output/Lomo.step) | [STEP](output/Lomo_near.step) | [15.08 mm chamber](output/Lomo_chamber.step) |

[Mounted front and sleeve](output/front.step) · [Grip and straps](output/grip.step) · [Optical finder](output/finder.step) · [Single-arm support](output/order/step/C_saddle.step) · [Cassette at infinity](output/cassette.step) · [Cassette at close focus](output/cassette_near.step) · [All modeled parts](output/parts.csv)

## Grip and shutter

[Trigger detail](output/grip.png) · [Grip STEP](output/grip.step) · [Hardware and installation](output/order/assembly.md#grip-and-cable-release)

One **M6 × 150** bolt clamps the two steel straps against a 130 mm metal stack (15 + 100 + 15). The Ø36 black PLA-P prototype grip shell is 129 mm tall to leave 0.50 mm relief at each end. The old grip inserts are gone. Form one of each **flat** blank by hand. The two individual arm STEPs are flat for JLC sheet quoting; see the assembly for the twists.

A detachable two-screw V-clamp carries a [mechanical cable release](https://www.bhphotovideo.com/c/product/1425606-REG/vello_tsr_40_threaded_shutter_release_cable.html). The stationary collar sits on the saddle, not on the moving plunger. The modeled route retains the same free cable length over the full stroke. Socket angle, collar dimensions, casing length and button travel are adjustable estimates, not measured Copal or Vello geometry. Disconnect and move the cable aside **before** turning the lensboard.

## Back interfaces

[Section through Toyo](output/Toyo_section.png) · [Section through Lomo](output/Lomo_section.png) · [Infill comparison](output/order/infill.md)

The relieved chambers have nominal 2.60 mm skins and four 2.80 mm ribs behind the M4 supports. Gold highlights the cut, not a separate part. The CAD palette separates components; all print previews use black material. The low-cost PLA-P configuration is for fit testing, not hot or load-bearing use. Confirm the [finder walls, back flatness and finished cam profile](output/order/readiness.md#fabrication-changes) before ordering.

Both backs use full top and bottom rails, a right stop and an open blade side. The [Lomo chamber](output/lomo_lip.png) is 179.50 mm wide. It takes two identical [stainless strips](output/order/cut_mm/L_keeper_1.dxf) with two round holes each and four M3 × 6 screws. Carry the upper strip in the case slot during left entry, seat the rib, then fit the lower strip from below. See [loaded view](output/lomo_seated.png) and [instructions](output/order/assembly.md#lomograflok-loading).

Neither rear seat has a gasket or foam recess. Both have a continuous 2.50 mm contact band in the nominal model; a simulated 0.10 mm lift opens a path. Check real mating faces and fog-test both backs. The front sleeve, grip gap shields and finder glass gasket remain in use.

## M65 mount

[Rear view with chamber off](output/mount_rear.png) · [Upper strap DXF](output/order/cut_mm/D_upper_arm.dxf) · [Lower strap DXF](output/order/cut_mm/D_lower_arm.dxf)

The four inner M3s are at **12, 3, 6 and 9 o’clock** on the estimated Ø72.50 circle. Viewed from behind, the upper strap takes 12 and 3; the lower takes 6 and 9. Laser cut one of each, not mirrored copies. Both twists and grip ends retain their original locations. The outer M4 circle and optical register do not change.

This moves the nut shadows away from the Toyo diagonals. It does not eliminate clipping by the sleeve or lens; a small shadow can move to the side edges at close focus. Verify the purchased flange, seating and pickup alignment before ordering.

## Finder support

[Installed close-up](output/support.png) · [Bracket alone](output/bracket.png) · [Formed STEP](output/order/step/C_saddle.step) · [Shop drawing](output/order/step/C_saddle.pdf)

Both backs use one centered 50 mm neck and a 144 mm wide pad hidden under the finder. The pad retains the four original screws. Quote one rearward 90° bend in bare 1.50 mm 304 stainless using [JLC's standard outer radius](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) of 2.75 mm (1.25 mm inside). Send the STEP and matching PDF, not the estimated flat DXF.

Check squareness on the bench before assembly. The nominal clearance over both chambers is 1.00 mm, but a 1° downward tilt with a 0.30 mm low bend can foul the Toyo. See the [clearance samples](output/checks/review.json) and [fit sequence](output/order/assembly.md#single-arm-finder-support).

## Shutter and infinity

[Chamber screw access](output/chamber_access.png) · [Connector view](output/connector.png) · [Folded plate](output/order/step/A_pickup_plate.step) · [Bend drawing](output/order/step/A_pickup_plate.pdf) · [Seating and calibration](output/order/assembly.md#shutter-stack-and-infinity)

Both cells seat on the shutter, not on the plate. Adding material between the shutter and the helicoid moves the whole lens forward. The [Nikon 65/4 drawing, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) specifies 70.80 mm from the shutter shoulder to film. The separate [purchased adapter](https://www.ebay.com/itm/145732415424) replaces the old custom threaded board; the pickup plate has only a bore and two plain holes.

- The lower edge of the slim 1.50 mm pickup plate bends toward the lens. All four outer M4 buttons have a straight Ø7.6 × 100 mm approach with the lens and pushrod installed. The closest plate clearance is 5.99 mm; the grip straps limit the overall nominal margin to 0.83 mm. Check the actual driver and shutter controls before use.
- Clamp: 1.50 estimated web + 1.50 connector = 3.00. The modeled retainer clears the rear cell by 0.50. The 5.00 estimated adapter rise is **not** its web thickness.
- Register: 39.30 film to chamber front + 1.50 support + 1.50 grip + 5.00 flange + 17.00 helicoid + 5.00 rise + 1.50 connector = 70.80. The two [reimported stacks](output/checks/review.json) extend to 84.80. The support pad still locates the same finder; the cam does not change.
- Hold the order pending the actual stop heights and optical test. The projection, thread fit, local web, ring and film seats are not verified. Update `mount.collapsed`, `mount.adapter`, `mount.plate` and the measured back datums before rebuilding.

## Bent pickup

[Installed](output/pickup.png) · [Mount detail](output/pickup_mount.png) · [Formed STEP](output/order/step/A_pushrod.step) · [Shop drawing](output/order/step/A_pushrod.pdf) · [Setup and removal](output/order/assembly.md#bent-pickup)

The pickup is a 1.50 mm 304 strip with a single shop bend, an 8 mm slotted foot and a 6.20 mm rail. No pickup machining or threading. Two M2 × 10 socket screws and matched 2.00 shim stacks attach the strip to the folded connector. Confirm that the shop accepts the short bend line and roller edge. Vertical slots set contact height; equal stock shims set reach; the existing eccentric trims infinity. The cam, lever ratios, bracket and finder stay fixed.

The [pickup screen](output/checks/accuracy.json) tests 7,392 bend and fit combinations **after squaring the bracket**, not a raw 1° bracket. It allows ±1° on the pickup, ±0.30 mm bracket placement, and ±0.40 mm pickup reach. Required vertical adjustment reaches 2.07 mm against 2.25 mm nominal. The 14 mm stroke loses at most 0.000175 mm to bracket pitch after zeroing. About 0.0030 mm remains in the input budget for edge variation, joint slip and unmodelled flex. Standard laser tolerances alone cannot guarantee the f/4 result; check a sample.

## Drive

![Straight two-arm linkage with the upper bridge removed](output/open.png)

The external pickup at X +57 operates the eccentric input wheel. Both rollers are on the rocker. The straight mirror arm keeps the 4.75 × 2.15 web, Ø2 H7 spring anchor and Ø2.20 setup hole. The [infinity close-up](output/infinity.png) shows the Ø5 roller contacting the working flank 0.882 mm before the elliptical tip. Minimum modeled reserve across 972 drive settings is 0.809 mm. Nominal rear clearance is 0.756 mm at close focus and 0.517 mm at detached park.

The 150 mm base calls for a half-angle mirror rotation of 0–8.62522° as the shutter moves from 70.80 to 84.80 mm ahead of film. The profile follows the roller envelope, not a constant-ratio circular arc. The [travel table](output/checks/motion.csv) includes pressure angle and load. Check for sticking near close focus: the nominal pressure angle reaches 56.62°. Animation shows the motion and a schematic explosion, not tool access or race spin.

[Extension spring and cam](output/extension.png) · [Printed mirror holder](output/mirror_holder.png) · [Carrier STL](output/order/PA12/C_yaw_carrier.stl)

The [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) pulls between two additional stock Ø2 × 6 dowels. Select coplanar loops. The model measures length inside the eyes, computes tension from initial tension plus rate × stretch, then multiplies by the perpendicular moment arm. Torque drops from 12.34 to 9.12 N·mm as the lens extends. With 5% less force and the extra bearing drag allowance, the worst modeled return margin is only **0.007 N**. Check free return in both directions and at different camera orientations. The coil in STEP is a clearance envelope.

The PA12 mirror holder seats against a V and uses two captive DIN 934 M1.6 nuts. Keep the cam, pivots, bridge and screws metal. Gauge each print, set the height and optical zero, then recheck after settling. [Assembly and fit checks](output/order/assembly.md#optics-and-trim) are required, particularly for creep and shaft retention.

## Verification and release conditions

- [Contact and focus](output/checks/accuracy.json): 1,401 focus positions, 3,001 runout positions, 2,916 optical combinations. Maximum modeled on-axis f/4 defocus blur **0.04687 mm** against 0.050 mm; 0.04938 mm at 1.5× estimated mechanism flex. This is a conditional model, not an uncertainty guarantee.
- [Motion](output/checks/motion.json) and [assembly](output/checks/review.json): 15 working stations plus park, loaded backs, pin envelopes, pickup withdrawal, offset tool access, 43 screw-head approaches, 36 heat-set gauges and 16 cassette insertion heights.
- [Toyo](output/checks/Toyo.json) and [Lomo](output/checks/Lomo.json): independent flange screws and nuts, dry sleeve seat, support around inserts, holder loading, back removal and ideal capped-volume tests. [Finder optics](output/checks/optics.json) covers insertion and nominal probe paths, not a lens prescription.
- [Fabrication](output/checks/fabrication.json): single-solid STEP reimports, closed 1:1 DXFs in mm, five FDM and four MJF designs plus an FDM test coupon, 60,000 sampled thickness rays per print and 3,081 points on the actual order cam. Use the formed plate STEP with its bend drawing; no custom M65 thread. The grip arms are laser blanks, not CNC orders.

**Do not release a complete order on nominal measurements.** Confirm the owned flange seats and thread engagement, both helicoid stops and rotation, the two loaded film planes, actual glass and heat-set kit, and spring torque. Test intrinsic light tightness, repeatability and loaded focus on the built camera. A centered ray or sealed CAD volume is not a physical light test. See the [assembly guide](output/order/assembly.md) for the specific holds.

## Rebuild

Python 3.12 with the packages in [requirements.txt](requirements.txt); FFmpeg on PATH for the walkthrough. Run from the project folder with assertions enabled. Keep [prices.csv](prices.csv), [assembly.md](output/order/assembly.md), [hardware.csv](output/order/hardware.csv), [readiness.md](output/order/readiness.md) and the [inquiry record](output/order/jlc_inquiry.txt) in place: these are maintained production inputs.

    python build.py
    python accuracy.py
    python review.py
    python fabricate.py
    python shop_cards.py
    python animate.py

The [parameters](design.json), [drive equations](mechanism.py) and [linkage geometry](linkage.py) define one configuration. When changing a datum, requalify the hard dimensions, stock hardware, drawings and instructions as well as the checks. The final two commands produce five individual RF drawing packets and separate formed-part quote pairs in `output/C_saddle.zip`, `output/A_pickup_plate.zip` and `output/A_pushrod.zip`, the full production ZIP and the 55-second MP4. The ZIP includes the heat-set coupon, quote manifest with SHA-256 hashes, infill comparison, cost and readiness sheets, assembly guide and matching individual fabrication files. Running the build does not refresh external prices. The budget refers to the 2026-12-16 quote session; requote changed parts.
