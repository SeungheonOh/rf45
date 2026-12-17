# TOYO / 65 · direct-drive rangefinder

**Hold before manufacture.** [Whole-camera audit and no-gauge checks](output/order/camera_audit.md) · [Inspection requirements](output/order/fit_requirements.md) · [Calibration sensitivity](output/checks/release.json). Nominal CAD clearance is not a matched bearing fit. The 2.00 mm pickup stacks shown are not a calibrated setting.

[Priced subtotal and unquoted items](output/order/budget.md) · [Parts and prices](output/order/budget.csv) · [Order readiness](output/order/readiness.md) · [Camera walkthrough](output/toyo65.mp4) · [Assembly sequence](output/order/assembly.md) · [Parts to quote](output/order/manifest.csv) · [Shop drawings](output/order/shop_cards.pdf) · [Hardware](output/order/hardware.csv)

[JLC submissions and material prices](output/order/quote_review.md) · [Mount audit](output/order/register_audit.md) · [Per-piece screws](output/order/screw_sources.md) · [B6 sleeve fit](output/order/rf_sourcing.md#amazon-bronze-fit)

![Toyo 4×5 camera with the coupled finder](output/Toyo.png)

One camera front, one 192 × 35 × 40 mm finder, two interchangeable light boxes. Camera and module STEP assemblies use common coordinates; individual shop files use local part datums. The lens faces +Y. Camera right as viewed from behind is +X. The film plane is Y=0.

| Assembly | Infinity | Close (+14 mm) | Rear module |
|---|---|---|---|
| Toyo 4×5, holder and slides pull left | [STEP](output/Toyo.step) | [STEP](output/Toyo_near.step) | [34.48 mm chamber](output/Toyo_chamber.step) |
| LomoGraflok, left entry, exit down | [STEP](output/Lomo.step) | [STEP](output/Lomo_near.step) | [15.08 mm chamber](output/Lomo_chamber.step) |

[Mounted front and sleeve](output/front.step) · [Grip and straps](output/grip.step) · [Optical finder](output/finder.step) · [Single-arm support](output/order/step/C_saddle.step) · [Cassette at infinity](output/cassette.step) · [Cassette at close focus](output/cassette_near.step) · [All modeled parts](output/parts.csv)

## Grip and shutter

[Trigger detail](output/grip.png) · [Cable exit](output/grip_exit.png) · [Side view](output/grip_side.png) · [Grip STEP](output/grip.step) · [Print STL](output/order/FDM/D_cylindrical_grip.stl) · [Installation](output/order/assembly.md#grip-and-cable-release)

The smooth Ø36 grip stands vertically between the straps. One **M6 × 150** bolt clamps the 130 mm reinforced printed core, with an 8 mm crown around the head. No grip inserts, tube or separate clamp. Form the two different flat straps by hand. Support the camera from below: test for movement and creep before relying on the grip.

The owned 40 cm [eTone release](https://www.ebay.com/itm/187153365165) drops into the integral shoulder. The socket pitches 20° forward and cants 17° to bring the **cable exit 12.77 mm toward the lens axis** from the bolt. The stationary flange rests in the recess without positive retention. Check the barrel, flange, plug, stroke, cable length and hand clearance against the actual release. The [motion check](output/checks/motion.json) models a possible route, not the stiffness of the cable. Disconnect and move it aside before swinging the pickup or turning the lensboard.

## Back interfaces

[Section through Toyo](output/Toyo_section.png) · [Section through Lomo](output/Lomo_section.png) · [Infill comparison](output/order/infill.md)

The [Toyo](output/B_dark_chamber_inside.png) and [Lomo](output/L_short_chamber_inside.png) chambers each have a **123 × 98 mm rectangular gate**. That leaves 1.5 mm per edge around the modeled 120 × 95 mm Toyo film opening. The inside tapers continuously to the throat with no cantilevered seat, return pockets or exposed support ribs. [Export checks](output/checks/fabrication.json) cover the full rectangular gate, the frame-to-mouth clearance and cross sections through the printed shoulders. Gold highlights the cut, not a separate part. The CAD palette separates components; all print previews use black material. The low-cost PLA-P configuration is for fit testing, not hot or load-bearing use. Confirm the [finder walls, back flatness and finished cam profile](output/order/readiness.md#fabrication-changes) before ordering.

Both backs use full top and bottom rails, a right stop and an open blade side. The [Lomo chamber](output/lomo_lip.png) is 179.50 mm wide. It takes two identical [stainless strips](output/order/cut_mm/L_keeper_1.dxf) with two round holes each and four M3 × 6 screws. Carry the upper strip in the case slot during left entry, seat the rib, then fit the lower strip from below. See [loaded view](output/lomo_seated.png) and [instructions](output/order/assembly.md#lomograflok-loading).

Neither rear seat has a gasket or foam recess. Both have a continuous 2.50 mm contact band in the nominal model; a simulated 0.10 mm lift opens a path. Check real mating faces and fog-test both backs. The front sleeve, grip gap shields and finder glass gasket remain in use.

## M65 mount

[Rear view with chamber off](output/mount_rear.png) · [Upper strap DXF](output/order/cut_mm/D_upper_arm.dxf) · [Lower strap DXF](output/order/cut_mm/D_lower_arm.dxf)

The four inner M3s are at **12, 3, 6 and 9 o’clock** on the estimated Ø72.50 circle. Viewed from behind, the upper strap takes 12 and 3; the lower takes 6 and 9. Laser cut one of each, not mirrored copies. Both twists and grip ends retain their original locations. The outer M4 circle and optical register do not change.

The [dry sleeve](output/order/SLA/A_light_sleeve.stl) is now a single black SLA print. The Ø57 throat starts 0.25 earlier to support the nose root. Check the Ø58.60 exterior in the actual helicoid. The M3 × 12 screws and full nuts stay in place without added shims. [Test the rim under load](output/order/assembly.md#mount-and-backs) before relying on the grip.

This moves the nut shadows away from the Toyo diagonals. It does not eliminate clipping by the sleeve or lens; a small shadow can move to the side edges at close focus. Verify the purchased flange, seating and pickup alignment before ordering.

## Finder support

[Rangefinder shopping list](output/order/rf_sourcing.md) · exact sizes, retail links, installed fit checks and alternatives that need a redesign. Check bushing availability and spring attachments before ordering the plates.

[Installed close-up](output/support.png) · [Bracket alone](output/bracket.png) · [Formed STEP](output/order/step/C_saddle.step) · [Shop drawing](output/order/step/C_saddle.pdf)

Both backs use one centered 50 mm neck and a 144 mm wide pad hidden under the finder. The pad retains the four original screws. Quote one rearward 90° bend in bare 1.50 mm 304 stainless using [JLC's standard outer radius](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) of 2.75 mm (1.25 mm inside). Send the STEP and matching PDF, not the estimated flat DXF.

Check squareness on the bench before assembly. The nominal clearance over both chambers is 1.00 mm, but a 1° downward tilt with a 0.30 mm low bend can foul the Toyo. See the [clearance samples](output/checks/review.json) and [fit sequence](output/order/assembly.md#single-arm-finder-support).

## Shutter and infinity

[Chamber screw access](output/chamber_access.png) · [Connector view](output/connector.png) · [Folded plate](output/order/step/A_pickup_plate.step) · [Bend drawing](output/order/step/A_pickup_plate.pdf) · [Seating and calibration](output/order/assembly.md#shutter-stack-and-infinity)

Both cells seat on the shutter, not on the plate. Adding material between the shutter and the helicoid moves the whole lens forward. The [Nikon 65/4 drawing, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) specifies 70.80 mm from the shutter shoulder to film. The separate [purchased adapter](https://www.ebay.com/itm/145732415424) replaces the old custom threaded board; the pickup plate has only a bore and two plain holes.

- The lower edge of the slim 1.50 mm pickup plate bends toward the lens. All four outer M4 buttons have a straight Ø7.6 × 100 mm approach with the lens and pushrod installed. The closest plate clearance is 3.04 mm; the grip straps limit the overall nominal margin to 0.83 mm. Check the actual driver and shutter controls before use.
- Clamp: 1.50 estimated web + 1.50 connector = 3.00. The modeled retainer clears the rear cell by 0.50. The 5.00 estimated adapter rise is **not** its web thickness.
- Register: 39.30 film to chamber front + 1.50 support + 1.50 grip + 5.00 flange + 17.00 helicoid + 5.00 rise + 1.50 connector = 70.80. The two [reimported stacks](output/checks/review.json) extend to 84.80. The support pad still locates the same finder; the cam does not change.
- Hold the order pending the actual stop heights and optical test. The projection, thread fit, local web, ring and film seats are not verified. Update `mount.collapsed`, `mount.adapter`, `mount.plate` and the measured back datums before rebuilding.

## Direct drive

[Open mechanism](output/open.png) · [Running edge](output/infinity.png) · [Spring underside](output/extension.png) · [Mirror mount](output/mirror_holder.png) · [Bench assembly](output/order/assembly.md#loose-cassette--open-bench)

![Spring on the existing M2 bridge screw spacer, at right; direct hook through cam, at left](output/order/spring_section.png)

The rectangular pickup pushes the gold rocker directly. Its single Ø2 × 6 follower slides on the orange cam. Both arms are flat 5052 sheet blanks. The cam has a 4.90 mm wide contact region with a monotone running edge and horizontal exit, not a U-shaped groove. The mirror rotates 8.62522° over 14 mm. Its vertical screw sets patch height; clock the carrier for infinity and adjust equal pickup shim stacks for tracking.

[Bridge and spring access](output/bridge.png) · [Hook detail](output/hook_clearance.png) · [Mirror lock and driver access](output/mirror_lock.png) · [Finder underside](output/finder_underside.png)

Use the [20 × 20 × 2 mm mirror](output/mirror.png) on the [M2 carrier](output/mirror_holder.png). The reflective plane still passes through the spindle axis; the beam now strikes 4.50 mm above the lower edge. Reuse **two M2 × 6 button heads and two M2 nuts** from the Kadrick kit. Fit the [unloaded PA12 print](output/order/PA12/C_yaw_carrier.stl) and verify [tip contact, nut capture and key access](output/order/assembly.md#optics-and-trim) before bonding. The [beam check](output/checks/optics.json) covers the on-axis probe, not off-axis image quality.

The [mirror window](output/mirror_window.png) is a straight 20.5 × 14 mm opening with R1.75 corners. Its inner edge meets the mirror cavity wall. The opening extends farther toward the splitter because the beam moves 6.21 mm that way at the front face at close focus. The lower edge clears the lock key. No window trim or separate cover glass is required.

The [printed shell halves](output/finder_lap.png) meet on one flush straight seam across the window and eyepiece. The 1.80 mm lap has lateral clearance, not a vertical gap. A fixed fin beside the open pickup screens the mirror bay without touching the rod. Use both revised shells and the 11 mm rear adjustment post together.

The [large negative section](output/negative_seat.png) uses the original socket taper: 0.58 mm axial per mm radial, to the Ø37 glass edge and the Ø37.50 bore without a flat ledge on either. The original `rf.step` defines that seat to Ø36.20, not a separate large glass solid. The glass profile is inferred. Check its taper and edge thickness before ordering. The 0.25 mm radial loading clearance is intentional.

The [stray-light screen](output/checks/finder_light.json) found no direct paths through unintended openings when seated. A 0.10 mm lid lift admitted light at both window edges. Check the fit after tightening. The model does not predict flare, reflections or light transmission through printed walls. Follow the [physical check](output/order/assembly.md#optics-and-trim) before use.

The 3 mm [bridge](output/order/step/C_bearing_bridge.pdf) has a flared opening over the spring hook. Four M2 × 12 screws go into it from below. Four short M2 × 5 screws retain the [cover](output/order/step/C_flush_service_cover.pdf); five long M2 × 25 screws clamp the shell. Both plates are flat laser-cut 304 stainless. The cover is 2 mm thick throughout. Send each blank DXF, finished STEP and PDF as one job; the shop must finish the bores, threads and cover countersinks.

One existing M2 × 12 bridge screw doubles as the spring anchor. The closed eye goes around the **smooth Ø4.10 × 7 spacer**, not the thread. The bridge traps it against the service cover. The upward leg enters the Ø2 cam hole 1.60 mm. The level-coil check retained 1.015 mm engagement at the floor with 0.06 cam lift; check for twist, wear and unhooking under shock. The spring is a fit and force specification, **not a verified stock SKU**.

One [PA12 spacer tree](output/order/PA12/C_spacer_tree.stl) supplies the posts and thrust collars, including two spares of each. [Measure under clamp](output/order/assembly.md#printed-spacers) before using them. Use **only the 4 × 16 mm mirror spindle**. Set the upper end to Z85.75, the carrier underside to Z83.30 and the glass bottom to Z86.00. The shorter spindle no longer meets minimum bearing engagement.

The [mounted finder STEP](output/finder_amazon_fit.step) and both cameras use four [uxcell 4 × 6 × 4 sleeves](https://www.amazon.com/dp/B0FH24YQXG). Use **Rev B6** for both plates. The Ø5.50 laser pilots are finished to Ø6 H7 (6.000–6.012) by the shop. Prior Ø7 drawings and quotes are not valid.

Verify [sample fits](output/order/rf_sourcing.md#amazon-bronze-fit) before releasing either plate. Press the outside only, into matched shop-finished bores. Select 0.010–0.012 diametral running clearance after pressing and set 0.08–0.12 end float with loose thrust packs. Do not bond the journals. Verify smooth rotation with the bridge fully tightened.

## Bent pickup

[Rod fitting](output/pickup_mount.png) · [Installed](output/pickup.png) · [Formed strip drawing](output/order/step/A_pushrod.pdf) · [Pickup procedure](output/order/assembly.md#bent-pickup)

The two M2 × 10 screws at X +57, Z +55/+65 clamp the strip directly against the matched shim packs. At +14, unplug the cable, remove both fastener stacks and shims, ease the strip 0.64 toward the lens and swing the foot 21° toward the grip before withdrawing it forward. Never rotate the adapter with the strip engaged. Square the bracket and check assembled reach first: the same 1.10–2.90 shim range must cover both bend error and tracking trim.

## Verification and release conditions

- [Motion](output/checks/motion.json) · [Spring, rod and register](output/checks/review.json) · [Full focus sweep](output/checks/motion.csv) · [Numerical checks](output/checks/accuracy.json) · [Manufacturing checks](output/checks/fabrication.json)
- Tested both backs at 15 focus positions plus detached park. At contact friction 0.20 and journal friction 0.10, the sampled force screen predicts minimum return 11.56 gf in use, 10.57 gf parked, peak push 2.74 N. At contact friction 0.40 the return fails. Test for sticking under actual loads.
- For 4,569 sampled layouts and 1,401 extensions the maximum predicted f/4 defocus blur is **0.04942 mm** against 0.050. This requires three-point calibration, ±0.10 relative coordinate placement and **0.010 combined** residual at contact, including journal play. It is not a laser cutting tolerance or an optical guarantee. See [assumptions and release checks](output/order/readiness.md#what-passed-in-cad).
- Do not order from archived trials under `output/checks/`. Only [the current manufacturing manifest](output/order/manifest.csv) and [hardware list](output/order/hardware.csv) describe this build. Confirm the actual spring, contact finish, installed bushing fits, inserts, optics, flange dimensions and light seals before releasing parts.

See the [mount photo audit, stop measurements and release limits](output/order/register_audit.md) and [register check results](output/checks/register.json). Both registers pass in CAD only.

## Rebuild

Python 3.12 with the packages in [requirements.txt](requirements.txt); FFmpeg on PATH for the walkthrough. Run from the project folder with assertions enabled. Keep [prices.csv](prices.csv), [assembly.md](output/order/assembly.md), [hardware.csv](output/order/hardware.csv), [readiness.md](output/order/readiness.md) and the [inquiry record](output/order/jlc_inquiry.txt) in place: these are maintained production inputs.

    python build.py
    python register_check.py
    python finder_check.py
    python accuracy.py
    python review.py
    python fabricate.py
    python shop_cards.py
    python quote_pack.py
    python release_check.py
    python animate.py

[Parameters](design.json) → [optical target](mechanism.py) → [cam equations](pin_cam.py) → [production geometry and spring](direct.py) → [assembled checks](drive_check.py). The direct drive uses the `direct` and `pickup` settings and `cassette.posts`; the legacy roller and spring definitions are not a shopping list. When changing a datum, requalify the hard dimensions, stock hardware, drawings and instructions as well as the checks. The packaging and animation commands produce four individual RF drawing packets and separate formed-part quote pairs in `output/C_saddle.zip`, `output/A_pickup_plate.zip` and `output/A_pushrod.zip`, the full production ZIP, print, sheet and replacement-pair ZIPs (no automatic submission) and the 55-second MP4. The ZIP includes the heat-set coupon, quote manifest with SHA-256 hashes, infill comparison, cost and readiness sheets, assembly guide and matching individual fabrication files. Running the build does not refresh external prices. The budget combines December 16–17 previews; confirm the shop operations and material approvals before ordering.
