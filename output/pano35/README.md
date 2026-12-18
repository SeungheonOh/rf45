# TOYO / 65 · 120 × 25 panorama

**Prototype, not physically tested.** Standard perforated 135 film, 120 × 25 mm gate, 4.8:1 aspect ratio. The complete chamber swaps onto the original four M4 screws. The camera front, grip, lens and finder are unchanged. At f/16 the modeled front passes the full gate at infinity; see [coverage](#coverage) for the small close-focus shadows.

[Mounted STEP](Mounted.step) · [Back STEP](Pano35.step) · [Rewind STEP](Rewind.step) · [24 individual STLs](print/) · [Open gate](gate.png) · [Checks](checks.json)

![Compact back with both catches locked](back.png)

**No tools for a roll change.** The two rear catches turn 90°; the door and pressure plate lift off together. The cassette fork pulls up and stays captive. No screw moves between shooting and rewind. The four M4 screws are only for changing the entire back.

At rest the complete back is **223.70 wide × 108.25 high × 66.05 deep** including the mount and controls. The door flows into two broad handholds, with no separate grip pads. The scalloped wheel doubles as the lift clutch.

The [thumb paddle](paddle.png) wraps around the right rear corner. Its front-to-back span is **27.73 mm**, up from 14.7 mm, and its height is 11.2 mm. The five shallow flutes face your thumb. The paddle projects 6.70 mm past the 217 mm body when parked, reaching 21.79 mm beyond it during the stroke. Leave additional room for your thumb, the release, both lift knobs and the door.

## How the stop works

![Scalloped wheel and thumb paddle at rest](advance.png)

The underside of the side lever carries a curved printed pawl. It pushes the **18-tooth upper ratchet** inside the shoulder. A second pawl holds the winding drum during lever return. Turning the scalloped wheel by hand drives the same drum. Two printed pins under the wheel couple both inputs to the take-up shaft. The center screw is a permanent retainer.

Film motion turns the two-row sprocket. Its 20-tooth gear turns the 45-tooth cam once per 27 perforations, independent of roll diameter. The cam indexes the ten-position counter and tells the slider when to drop. The slider physically blocks the [36-tooth lower brake rim](stop.png) on the winding drum, not the film sprocket. Two integral guide posts carry the reaction into the chassis. The cam has a clearance pocket and exit ramp instead of a dead-end stop.

The nominal pitch is 128.25 mm. Capture on the next tooth can add up to 10° of spool rotation (1.94 mm at the modeled maximum roll radius). This delay is relative to each meter event, not a cumulative extra tooth every frame. Tooth phase alone puts the nominal 8.25 mm gap between about 6.31 and 10.19 mm. Backlash, elasticity and film slip are additional unknowns. **This is a frame lock, not a torque limiter.** A jam or reaching the end of the roll before the stop can still damage perforations.

![Mounted on the unchanged front](mounted.png)

## Hardware and printing

Print **one of each STL**, millimetres, 100% scale. No purchased gears, springs, bearings, washers, inserts or seals. Use opaque black material throughout the film chamber. The exterior is matte graphite with a single red release (`park_tab`); use black screws. The cutaway colors identify internal parts. The fasteners below are installed once, not removed to load film.

| Quantity | Part | Use |
|---:|---|---|
| 4 | Existing M4 × 6 button screws | Reuse the outer chamber screws, not the inner M3s |
| 2 | M3 × 8 button screws | Quarter-turn paddle retainers |
| 4 | M2 × 10 button screws | Floating pressure plate retainers |
| 1 + 5 | M3 × 14 and M3 × 20 button screws | Rewind knob and recessed shoulder cover screws |
| 1 | M3 × 22 button screw | Meter pinion |
| 1 | M3 × 45 button screw | Take-up spindle |
| 1 | M3 × 6 button screw | Recessed red release pivot |
| 2 | Ø3 × 16 smooth dowel pins | Frame gear and counter pivots |
| 2 | Ø4 × 20 smooth dowel pins | Bottom journals |


The STEP files show **assembled** parts with tapped holes at major diameter, the springs under load, and three non-printing references: cassette, film and roll. The STLs have tap pilots and relaxed springs. Print from the STL set, not the assembly. Do not mix these parts with previous versions.

- **Carrier and door:** one-piece carrier 217 × 57.8 × 102 mm in XYZ. Use a dimensionally stable opaque process such as black PA12 powder bed. Keep the mount, rear lands and tongue flat; clear all powder, especially in the blind bayonet seats. Check for transmitted light.
- **Rotating parts:** precision tough resin or finely finished PA12. The 20:45 gears use module 0.64 on 20.8 mm centers. Keep supports off flanks and bearing seats. Minimum sampled flank clearance is 0.104 mm. Trial-fit the gear pair and brake teeth; do not scale components independently.
- **Flexures:** use resilient nylon for the lever including its integral drive pawl, holding pawl, return leaf and platen. Clear every gap beneath the leaves. Lap the platen flat and smooth. Polish the narrow lands, shoe and spool slot without rounding away the gate datum. The image area is relieved 0.30 mm beyond each 1.5 mm end land to limit emulsion contact.
- **Threads:** bottom-tap the four Ø3.3 nose pilots M4 × 0.7 (7 mm deep, 4.5 mm engagement). Tap the Ø2.5 pilots M3 × 0.5: both bayonet keys, five cover seats, rewind fork, both drum sockets and the red tab pivot. The drum pilots start inside the D sockets. Tap the four Ø1.6 pilots inside the door M2 × 0.4. Use depth stops. Do not tap clearance or pin holes.
- **Pins:** fit Ø4 pins snugly in the carrier, free in the Ø4.26 drum bores; seat Ø3 pins snugly in the deck, free in rotating parts and lid. Nominal stationary bores are line-to-line; finish for your process and actual pins. Reject loose pins. Check the fork and cassette with an empty 135 cartridge before use.

## Assembly and timing

Directions refer to looking at the camera from **behind**. Rotation is viewed from **above**, lens pointing away. Keep the shutter closed and lens capped during film handling. There is no dark slide: rewind before removing a loaded back.

### Captive door and cassette fork

![Inside of the assembled door, unlocked](door.png)

1. Insert each T-key from inside the door. With its crossbar vertical, place the matching paddle on the D-flat from behind, ribbed end pointing inward. Index 0 goes at the bottom, 1 at the top. The small peg rides in the curved track. Fit the recessed M3 × 8. Adjust for light drag and no axial slop. Both paddles should turn a quarter revolution clockwise from behind: upper points left, lower right. The crossbars now pass through the horizontal slots. Check that each positively retains the seated door when returned to vertical.
2. Set the [platen](platen.png) over the four pilots with its spring feet on the door and its polished face out. Install the four M2 × 10 from the film side. Set the undersides of their heads 6.45 mm above the inner door surface. They **retain, not clamp**; the plate must float about 0.57 mm and return without binding. Recess every head below the guide surface. Check that no screws loosen in cycling.
3. From the film bay, push the fork up into the stepped left journal, prongs down. Slide the rewind knob onto the top flat and secure it with M3 × 14. The buried flange retains the fork. Check 7 mm upward travel, full return and free rotation. The knob stays attached for loading.

### Wind and meter

![Counter mechanism with cover removed](gears.png)

1. Place the perforation drum just right of the gate and the slotted take-up core at the far right, D sockets up. Push the Ø4 pins in from below, flush with the underside. Fit the 20-tooth meter shaft and M3 × 22. The meter should turn freely without clamping the case.
2. Set the Ø3 pins 2.6 mm into the deck. Point one pair of sprocket teeth rearward with the D-flat to the right. Fit the 45-tooth cam, pocket facing rear and drive stud right. Fit the counter with stem down and **0 facing rear**. A concave lock pocket faces the cam, not a slot. The stud is outside the wheel.
3. Seat the take-up spindle in the slotted core. Lower the combined brake and ratchet drum (`wind_knob`) over the spindle, fine teeth down. Align the two through holes left–right with those in the flange. Push the stationary pawl foot into the curved socket ahead of the spindle. Lower the side lever, pawl down, into the ratchet. The pad should hug the right edge toward the rear. Check [both pawl tips](pawls.png).
4. Attach the red tab to the pivot on top of the slider with M3 × 6. Set it left–right. Lower the slider slots over the two guide posts, round feeler in the cam pocket and right tooth against the [brake](stop.png). Fit the return leaf heel over the rectangular peg with the pad pressing the rear edge of the slider toward the lens. Check 3.5 mm travel and free return.
5. Lower the single shoulder cover over both axle ends and the lever boss. Align the rear notch to the release stem and the side opening to the lever, without trapping either spring. Fit five recessed M3 × 20 screws evenly. Do this before mounting, as the finder overhangs the cover.
6. Drop the scalloped wheel (`clutch`) through the two drum holes, pins down into the flange. Fit the cap and M3 × 45 through its center. The cap clamps the spindle, **not** the wheel. Lift the wheel 3.85 mm and hold it up: the spool must turn independently. Lower and turn gently until both pins seat. Verify forward clicks, free manual return and no unwind.
7. With **no film**, pull the tab back, move the meter off its home position, then release. Turn the meter by hand. Every 2¼ meter revolutions the counter should advance once and the spring should push the latch forward. Turn the knob gently into the first tooth. **Both lever and knob must stop without film connecting the drums.** Do not proceed if the slider rides over a tooth or force goes into the feeler.
8. Seat the carrier squarely on the sleeve and saddle. Reuse the four stock M4 screws at X = ±20, Z = ±41.42463 on the Ø92 circle. Tighten evenly by hand. Front Y = 39.30, sleeve seat Y = 38.10, emulsion Y = 0. No shims. Support the back separately during testing.

## Change a roll

**Rewind before opening.** Cap the lens. Pull the red tab fully back and turn it 90° so its long axis points front–back. Let it bear against the housing. This parks the slider clear of the meter. Lift the **whole scalloped wheel** on the right to its stop and hold it up while turning the left knob clockwise. The core should freewheel with the counter running backwards. Do not touch the center screw or force a stuck leader. After tension drops, finish drawing the leader into the cassette. See the [rewind position](rewind.png).

![Quarter-turn catches open: top points left, bottom points right](unlocked.png)

1. Support the door. From behind, rotate both catches 90° clockwise to horizontal. Grip the curved ends and pull straight back. The plate and both catches come away with the door. Lift the left knob, remove the cassette and lower the knob. If you are not sure the film is fully rewound, open only in darkness.
2. Lower the right wheel, gently turning it until both pins seat. Pull the tab back, rotate it to run left–right and release. Verify that the drive is coupled before loading. Keep both knobs down during shooting.

## Load and advance

![Film path from behind; cover and slider hidden for clarity](loaded.png)

1. Empty back: pull the tab and turn the meter by hand, forward, until the counter approaches **9**. Release the tab. Stop at the first full drop of the slider, nudging the knob forward to seat the brake. Without film the two drums turn independently.
2. Pull the left knob up. Insert a cassette, short keyed hub up, lip right, emulsion toward the lens. Lower the fork while turning gently until the crossbar enters the two prongs. Check rotation.
3. Trim only the waste tip to a centered tongue under 19 mm wide. Thread the 1.1 × 20 mm slot without tape or a hook. **Keep film clear of the sprocket and pull the tab to unlock the knob** for two initial wraps. Release, settle the lock, then seat both rows on the meter. Draw extra leader from the cassette as needed. Keep the film straight and lightly tensioned.
4. With both paddles horizontal, seat the door squarely. The twin-groove shoe goes over the sprocket and the broad pad over the cassette. Press the door home and turn the paddles counterclockwise until both point toward the center. Check the seam at both ends. Do not use the catches to force a misaligned door shut.
5. With the lens capped, advance twice: **9 → 0 → 1**. One pitch only just clears the 125 mm from cassette mouth to far gate edge; allow a leader margin. Pull the red tab toward you. Sweep the right-side pad outward toward the lens and manually return it. Release the tab after two full strokes. Repeat gently until the frame lock engages. Each 62° stroke gives up to three clicks. The ends of the slot limit stroke, not frame spacing. Alternatively turn the scalloped wheel counterclockwise. Never hold the release throughout an advance.
6. Each frame is nominally **27 × 4.75 = 128.25 mm**, leaving **8.25 mm** to cut between negatives. With 330 mm threading, two blank advances and a 60 mm reserve, plan **eight photos on a 36-exposure roll** (1,605.5 mm), **four on a 24** (1,149.5 mm). Film and loading lengths vary. Stop immediately at unexpected resistance.
7. At the end of the roll, follow [Change a roll](#change-a-roll). Do not open a loaded back to reset a jam in daylight.

## Coverage

![Geometric vignetting map](coverage.png)

The [Nikon SW 65/4 drawing, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) gives a 170 mm image circle at f/16. Gate diagonal: 122.58 mm. The existing finder does not mark this frame.

| f/16, nominal geometry | Back alone | With unchanged front | End midpoint | Corner |
|---|---:|---:|---:|---:|
| Infinity | 120 mm | 120 mm | 100% | 100% |
| +14 mm extension | 120 mm | 117 mm | 97.4% | 79.7% |

Widths indicate full-height rectangles passing every sampled ray. The gate remains 120 × 25. Percentages describe visible pupil area, not measured brightness. The [CSV](coverage.csv) separates chamber, mount and rear rim at f/4 and f/16. It uses 384 equal-area samples per 0.5 mm station, the project's pupil distance and scaled diameter, sleeve, side screw and nut silhouettes and a straight-ray Ø49.4 rear opening. It excludes natural falloff, refraction and film curl. The project's f/4 coverage specification is only 110 mm; the geometric pass at infinity does not guarantee lens coverage wide open.

Film dimensions: [ISO 1007:2000, Table 2](https://previewnorm.com/iso/ISO%201007-2000%20PDF.pdf#page=14) and [ISO 1007:1979, Tables 1–3](https://preview.sist.si/sist-preview/5471/7a0511be7f66486ea22ffd527fa3c945/ISO-1007-1979.pdf). The modeled cartridge and 0.14 mm stock are fit references, not a guarantee for every cassette.

## Verification before photography

- The [report](checks.json) checks static assembly overlaps, register, gate, screw paths, gear and Geneva sections, sprocket, slide and knob phases, selected lever sections over the stroke and a separate rewind assembly. The ideal closed chamber isolates air with **throat and journals plugged**. A 0.10 mm door lift reconnects it. This is not a physical light test.
- The lever check covers 63 positions at 12 heights. A separate projection of 11 paddle sections gives 0.94 mm minimum sampled clearance to the shoulder outline. This excludes the connecting arm, which intentionally contacts the slot ends. Check for rubbing, flex and free return on the actual print before loading.
- The reload check samples both quarter turns, travel stops and locked retention, moves the door clear, lifts the fork and withdraws the cartridge. The raised wheel pins clear the spinning flange by 1.00 mm. Verify by hand that both catches resist accidental rotation, the corners stay flat under spring load and the drive stays coupled in every shooting orientation.
- First prove the direct stop without film. Then run a sacrificial roll in both directions. Check the brake catches at different spool phases, that the follower has clearance and the lever never drives past a locked knob. Mark successive gate edges and verify average 27-perforation steps. Inspect for buckling, torn holes, scratches, backlash and frame overlap.
- Centered stock gives only 0.175 mm nominal clearance to each perforation row. Check edge tracking: tolerances or side play can put holes into a 25 mm frame.
- Check the actual film plane at center and ends against the camera datum. Target the measured film thickness between platen and lands, with no pinching. Test spring recovery, plate flatness, and thread retention. Pressure, wear and flex fatigue are not validated by collision tests.
- Fog-test the opaque prints, moving shafts, mount and door under bright light with the lens capped. Then shoot a uniformly lit field at infinity and close focus, f/16. Compare scans including the film edges to the map before relying on coverage.

### Rebuild on the panorama branch

From the worktree root, with the shipped Toyo STEP files and parts table present:

```sh
uv venv --python 3.12
uv pip install -r requirements-pano35.txt
.venv/bin/python pano_build.py
```

Only the panorama outputs are generated. The camera reference comes from the existing assemblies; the Toyo/Lomo build does not run.
