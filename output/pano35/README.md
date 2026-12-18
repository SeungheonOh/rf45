# TOYO / 65 · 120 × 25 panorama

**Prototype, not physically tested.** Standard perforated 135 film, 120 × 25 mm gate, 4.8:1 aspect ratio. The complete chamber swaps onto the original four M4 screws. The camera front, grip, lens and finder are unchanged. At f/16 the modeled front passes the full gate at infinity; see [coverage](#coverage) for the small close-focus shadows.

[Mounted STEP](Mounted.step) · [Back STEP](Pano35.step) · [Rewind STEP](Rewind.step) · [21 individual STLs](print/) · [Back exterior](back.png) · [Open gate](gate.png) · [Checks](checks.json)

## How the stop works

![Direct take-up stop and lever at rest](advance.png)

The lever pushes the lower **18-tooth** ratchet. A second, stationary pawl holds the roll on the return stroke. The same knob can be turned by hand. Both drive the take-up shaft through the **offset M3 × 10** screw inside the knob. The center screw is a retainer, not the rewind release.

Film motion turns the two-row sprocket. Its 24-tooth gear turns the 54-tooth cam once per 27 perforations, independent of roll diameter. The cam indexes the ten-position counter and tells the red slider when to drop. The slider's outer end physically blocks the **36-tooth upper rim on the take-up knob**, not the film sprocket. The reaction travels from the knob through the slider and two guides into the housing. The cam has a clearance pocket and exit ramp instead of a dead-end stop.

The nominal pitch is 128.25 mm. Capture on the next tooth can add up to 10° of spool rotation (1.94 mm at the modeled maximum roll radius). This delay is relative to each meter event, not a cumulative extra tooth every frame. Tooth phase alone puts the nominal 8.25 mm gap between about 6.31 and 10.19 mm. Backlash, elasticity and film slip are additional unknowns. **This is a frame lock, not a torque limiter.** A jam or reaching the end of the roll before the stop can still damage perforations.

![Mounted on the unchanged front](mounted.png)

## Hardware and printing

Print **one of each STL**, millimetres, 100% scale. No purchased gears, springs, bearings, washers, inserts or seals. Use opaque black material, including the door and all surfaces facing the film. The CAD colors identify components, not finishes.

| Quantity | Part | Use |
|---:|---|---|
| 4 | Existing M4 × 6 button screws | Reuse the outer chamber screws, not the inner M3s |
| 10 + 1 | M3 × 10 button screws | Ten for the door; one transferable knob drive / rewind park screw |
| 3 + 1 | M3 × 16 and M3 × 20 button screws | Three cover screws, longer one through the return spring heel |
| 2 | M3 × 12 button screws | Printed lock slider guides |
| 4 | M2 × 8 button screws | Two each for the driving and holding pawls |
| 1 + 1 | M3 × 30 and M3 × 40 button screws | Meter pinion and take-up shaft, respectively |
| 1 | M3 × 8 button screw | Printed rewind keeper |
| 2 | Ø4 × 20 smooth dowel pins | Bottom journals |
| 2 | Ø3 × 18 smooth dowel pins | Fixed frame gear and counter pivots |

The STEP files show **assembled** parts with tapped holes at major diameter, the springs under load, and three non-printing references: cassette, film and roll. The STLs have tap pilots and relaxed springs. Print from the STL set, not the assembly. Do not mix the old 18-tooth meter pinion or 54-tooth cam with this pair.

- **Carrier and door:** the one-piece carrier is 284.68 × 74.3 × 102 mm including the holding-pawl pedestal; door width 271 mm. Use a large-bed, dimensionally stable opaque process such as black PA12 powder bed. Keep the mount, rear lands and tongue flat; clear all powder. Check for transmitted light.
- **Rotating parts:** precision tough resin or finely finished PA12. Both gears use module 57.6/78 (about 0.73846) on 28.8 mm centers. Keep supports off flanks and bearing seats. Minimum sampled flank clearance is 0.104 mm. Trial-fit the gear pair and fine brake teeth before committing to the whole set; do not scale components independently.
- **Flexures:** use resilient nylon for the two pawls, return leaf and platen. Clear every gap beneath the leaves. Lap the platen flat and smooth. Polish the narrow lands, shoe and spool slot without rounding away the gate datum. The image area is relieved 0.30 mm beyond each 1.5 mm end land to limit emulsion contact.
- **Threads:** bottom-tap the four Ø3.3 nose pilots M4 × 0.7 (7 mm deep, 4.5 mm engagement). Tap the Ø2.5 pilots M3 × 0.5: ten door seats, four deck posts, keeper post, both drum sockets, two guide seats, the rewind park seat and the offset drive hole in the take-up flange. The drum pilots start inside the D sockets. Tap the Ø1.6 pawl seats on the lever and carrier M2 × 0.4. Use depth stops. Do not tap clearance or pin holes.
- **Pins:** fit Ø4 pins snugly in the carrier, free in the Ø4.26 drum bores; seat Ø3 pins snugly in the deck, free in rotating parts and lid. Nominal stationary bores are line-to-line; finish for your process and actual pins. Reject loose pins. Check the fork and cassette with an empty 135 cartridge before use.

## Assembly and timing

Directions refer to looking at the camera from **behind**. Rotation is viewed from **above**, lens pointing away. Keep the shutter closed and lens capped during film handling. There is no dark slide: rewind before removing a loaded back.

![Counter mechanism with cover removed](gears.png)

1. Place the perforation drum just right of the gate and the slotted take-up core at the far right, D sockets up. Push both Ø4 pins in from below, flush with the underside. Fit the 24-tooth meter shaft and M3 × 30 screw. The meter should turn freely without clamping the case.
2. Set the Ø3 pins 2.6 mm into the deck. Position one tooth pair toward the rear, D-flat right. Fit the 54-tooth cam, pocket facing rear and drive stud right. Fit the counter with stem down and **0 facing rear**. A concave lock pocket faces the cam, not a slot. The stud is outside the wheel.
3. Fit the housing over the axle ends using three M3 × 16 screws. Leave the rear-right hole for the spring. Assemble before mounting: the saddle blocks access to one cover screw.
4. Fit the take-up drive shaft into its drum, offset hole facing right. Slip the lever eye over the large lower flange, handle pointing rearward. Place the wind knob over the small journal. Align the offset holes. Secure the printed cap with the center M3 × 40; it clamps the shaft, **not** the knob. Verify the knob can spin relative to the shaft, then fit the offset M3 × 10 to couple them.
5. Attach the two [printed pawls](pawls.png) with two M2 × 8 each: moving one on the lever, fixed one on the carrier. Their tips meet the lower ratchet, under the grip. Verify forward clicks, a free lever return and no unwind. The pawls are the same shape printed in different orientations.
6. Lower the latch feeler through the lid slot into the cam pocket. Its right nose must sit behind a radial face on the upper knob rim. Fit both printed guides through the slots, flange up, with M3 × 12 screws. The slider must travel 3.5 mm without the guides clamping it. Seat the spring heel between the rear-right ribs with the M3 × 20 screw. Preload the spring tip against the rear edge of the slider, pushing it toward the lens.
7. With **no film**, pull the tab back, move the meter off its home position, then release. Turn the meter by hand. Every 2¼ meter revolutions the counter should advance once and the spring should push the latch forward. Turn the knob gently into the first tooth. **Both lever and knob must stop without film connecting the drums.** Do not proceed if the slider rides over a tooth or force goes into the feeler.
8. Seat the carrier squarely on the sleeve and saddle. Reuse the four stock M4 screws at X = ±20, Z = ±41.42463 on the Ø92 circle. Tighten evenly by hand. Front Y = 39.30, sleeve seat Y = 38.10, emulsion Y = 0. No shims. Support the back separately during testing.

## Load, advance, rewind

![Film path from behind; cover and slider hidden for clarity](loaded.png)

1. Empty back: pull the tab and turn the meter by hand, forward, until the counter approaches **9**. Release the tab. Stop at the first full drop of the slider, nudging the knob forward to seat the brake. Without film the two drums turn independently.
2. Remove the keeper screw and printed washer and lift out the left rewind fork. Insert a cassette, short keyed hub up, lip right, emulsion toward the lens. Lower the fork while turning gently until the crossbar enters the two prongs. Refit the keeper with M3 × 8; the knob must turn freely.
3. Trim only the waste tip to a centered tongue under 21 mm wide. Thread the 1.1 × 22 mm slot without tape or a hook. **Keep film clear of the sprocket and pull the tab to unlock the knob** for two initial wraps. Release, settle the lock, then seat both rows on the meter. Draw extra leader from the cassette as needed. Keep the film straight and lightly tensioned.
4. With the rear facing up, place the loose [platen](platen.png) smooth side against the film, spring pads toward the [door](door.png). Seat the two long steps on the guides outside the film. The door's twin-groove shoe goes over the sprocket and the broad pad over the cassette. Engage the perimeter tongue and close evenly using the ten M3 × 10 screws. Check the seam all around.
5. With the lens capped, advance twice: **9 → 0 → 1**. A single step does not clear the 156 mm from the mouth to the far gate edge. Pull the red tab toward you, swing the thumb lever counterclockwise toward camera right, then manually return it. Release the tab after the first full stroke or two. Keep pumping gently until the separate frame lock engages. The lever sweeps 102° (up to five clicks) per stroke. Its end stops limit the stroke, not the frame. The knob can also be turned counterclockwise directly. Never hold the release throughout an advance.
6. Each frame is nominally **27 × 4.75 = 128.25 mm**, leaving **8.25 mm** to cut between negatives. With 330 mm threading, two blank advances and a 60 mm reserve, plan **eight photos on a 36-exposure roll** (1,605.5 mm), **four on a 24** (1,149.5 mm). Film and loading lengths vary. Stop immediately at unexpected resistance.
7. [Rewind configuration](rewind.png): cap the lens. Remove the **offset** M3 × 10 screw from the right knob, leaving the center screw alone. Pull back the tab and transfer the screw through its hole into the housing to park the slider. The spool is now disconnected from the ratchets. Turn the left knob clockwise. The right core should freewheel while its outer knob stays still and the counter runs backwards. Do not force a stuck leader.
8. After tension drops, finish drawing the leader into the cassette. Open the door, remove the roll, then unpark the tab. Rotate the empty slotted core from inside until its threaded flange hole aligns with the knob hole. Reinstall the offset screw before loading again. Unload in darkness if there is any doubt.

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
