# TOYO / 65 · 165 × 35 panorama

**Prototype, not physically tested.** Standard perforated 135 film travels horizontally through a 165 × 35 mm gate, including the sprocket holes. This back replaces the entire Toyo or Lomo chamber. It needs no changes to the front, grip, lens or finder. The front does vignette; see [coverage](#coverage) before printing.

[Mounted STEP](Mounted.step) · [Back STEP](Pano35.step) · [13 individual STLs](print/) · [Back exterior](back.png) · [Open gate](gate.png) · [Checks](checks.json)

![Mounted on the unchanged front](mounted.png)

## Hardware and printing

Print **one of each STL**, millimetres, 100% scale. No purchased gears, springs, bearings, washers, inserts or seals. Use opaque black material, including the door and all surfaces facing the film. The CAD colors identify components, not finishes.

| Quantity | Part | Use |
|---:|---|---|
| 4 | Existing M4 × 6 button screws | Reuse the outer chamber screws, not the inner M3s |
| 10 + 1 | M3 × 10 button screws | Ten for the door; one transferable rewind lock |
| 4 | M3 × 16 button screws | Counter housing and latch anchor |
| 2 | M3 × 30 button screws | Knob/pinion into drum |
| 1 | M3 × 8 button screw | Printed rewind keeper |
| 2 | Ø4 × 20 smooth dowel pins | Bottom journals |
| 2 | Ø3 × 18 smooth dowel pins | Fixed frame gear and counter pivots |

The STEP files show **assembled** parts with tapped holes at thread major diameter, the platen under load, and three non-printing references: cassette, film and roll. The STLs instead contain tap pilots and the relaxed platen with four integral springs. Do not extract print parts from the assembly.

- **Carrier and door:** one-piece prints, 271 mm wide. Carrier envelope 271 × 74.3 × 102 mm. Use a large-bed, dimensionally stable opaque process such as black PA12 powder bed. Keep the mount, rear lands and tongue flat; remove all powder from bores and channels. Do not split across the gate. Check for transmitted light through the material.
- **Rotating parts:** precision tough resin or finely finished PA12, especially the module 0.8 gears, the two sprocket rows and the slot wheel. Print gears with axes vertical or use a support-free powder process. Keep supports off tooth flanks and bearing seats. Minimum sampled gear flank gap is only 0.1035 mm; measure a trial pair before committing to the full set. Do not scale components independently.
- **Flexures:** use resilient nylon for the latch and platen, not brittle standard resin. Clear every gap beneath the leaves. Lap the platen smooth and flat. Polish film lands, shoe and spool slot, ease burrs without rounding away the gate datum, then clean. A coarse printed surface can destroy an entire roll.
- **Threads:** finish the four Ø3.3 pilots in the carrier nose with an M4 × 0.7 bottoming tap (7 mm blind depth, 4.5 mm screw engagement). Tap the Ø2.5 pilots M3 × 0.5: ten door seats, four deck posts, keeper post, both drum sockets, latch park hole and cover storage hole. The drum pilot starts *inside* its D-socket. Use depth stops. Do not enlarge the clearance or pin holes into threads.
- **Pins:** fit Ø4 pins snugly in the carrier, free in the Ø4.26 drum bores; seat Ø3 pins snugly in the deck, free in rotating parts and lid. Nominal stationary bores are line-to-line; finish for your process and actual pins. Reject loose pins. Check the fork and cassette with an empty 135 cartridge before use.

## Assembly and timing

Directions refer to looking at the camera from **behind**. Rotation is viewed from **above**, lens pointing away. Keep the shutter closed and lens capped during film handling. There is no dark slide: rewind before removing a loaded back.

![Counter mechanism with cover removed](gears.png)

1. Put the small toothed drum just right of the gate and the slotted take-up drum at the far right, D sockets up. Insert the two Ø4 pins from below, flush with the underside. Fit the matching pinion and wind knob shafts from above. Match the flats and seat the M3 × 30 screws. The shafts turn with the drums; neither screw clamps the housing. Check end play and free rotation.
2. Set the two Ø3 pins 2.6 mm into the deck. Turn the meter so one pair of teeth faces the rear at the film tangent and the D-flat faces right. Fit the 54-tooth gear with its rectangular notch toward the rear and its single drive pin to the right. Mesh the 18-tooth pinion without forcing it.
3. Fit the ten-slot wheel, stem down, **0 facing the rear**. A concave locking pocket should face the driver, not a slot. The crank should currently be outside the wheel. Set the red latch foot over the rear-right post with its nose in the notch. The pull tab exits toward the photographer.
4. Lower the cover over the axle ends and latch. Fit four M3 × 16 screws. The rear-right screw traps the stationary foot; the blade must still flex. Store the extra M3 × 10 in the round hole to the right of the oval rewind slot. **Install this cover on the bench:** the saddle blocks straight access to one cover screw once mounted.
5. Pull the tab rearward about 3.5 mm. Turn the empty sprocket counterclockwise just far enough to clear the notch, then let the tab go. One stop must equal **three** full sprocket turns and **one** counter increment. Cycle all ten numbers. With the tab held back, verify free reverse motion and downward counting. If a tooth binds, correct the fit before loading.
6. Offer the carrier squarely to the stock sleeve and saddle. Use only the four existing M4 screws at X = ±20, Z = ±41.42463 on the Ø92 circle. Tighten evenly by hand. The front datum is Y = 39.30, the sleeve seat Y = 38.10 and nominal emulsion Y = 0. Do not add shims. Check seating, thread integrity and film register; support the back separately while testing.

## Load, advance, rewind

![Film path from behind; gearbox cover hidden for clarity](loaded.png)

1. With the back empty and the tab pulled, turn the sprocket by hand to **9**, then seat the latch. Use the sprocket, not the take-up knob: until film connects them they are independent. The counter measures film movement, not shutter releases.
2. Remove the keeper screw and printed washer and lift out the left rewind fork. Insert a cassette, short keyed hub up, lip right, emulsion toward the lens. Lower the fork while turning gently until the crossbar enters the two prongs. Refit the keeper with M3 × 8; the knob must turn freely.
3. Trim only the waste tip to a centered tongue under 21 mm wide. Thread the 1.1 × 22 mm through-slot in the right core, without tape or a permanent hook. Turn the right knob counterclockwise for at least two wraps. Seat both perforation rows on the locked meter, drawing additional leader as necessary. Keep the web straight, lightly tensioned and free of folds.
4. With the rear facing up, place the loose [platen](platen.png) smooth side against the film, spring pads toward the [door](door.png). Seat the two long steps on the guides outside the film. The door's twin-groove shoe goes over the sprocket and the broad pad over the cassette. Engage the perimeter tongue and close evenly using the ten M3 × 10 screws. Check the seam all around.
5. With the lens capped, advance twice: **9 → 0 → 1**. One stop alone is shorter than the distance from cassette mouth to far gate edge. For each advance pull the tab, start turning the right knob counterclockwise, release the tab once the notch passes, then wind gently to the first stop. **Do not force it:** this is a positive film stop, not a slipping clutch. Watch the left knob rotate. Expose at 1 and advance one stop between exposures.
6. Each frame uses 36 × 4.75 = **171 mm**, leaving 6 mm nominal separation. The changing take-up diameter affects knob turns, not the metering ratio. For a 330 mm threading allowance, two blank advances and a 60 mm reserve, plan about **six** photos on 1,605.5 mm or **three** on 1,149.5 mm. Actual leader, winding and roll lengths vary. Unexpected resistance means stop, not another frame.
7. To rewind, remove the stored M3 × 10, pull the tab back and thread the screw through the oval cover slot into the moving tab. Snug lightly to hold the latch clear. Turn the left knob clockwise; the right spool must freewheel and the counter runs backwards modulo ten. Stop if the leader hangs up. When tension drops, finish drawing the tongue inside the cassette. Unpark the screw, return it to storage, then open the door and remove the cartridge. If uncertain, unload in darkness.

## Coverage

![Geometric vignetting map](coverage.png)

The [Nikon SW 65/4 drawing, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) gives a 170 mm image circle at f/16. The full-bleed gate diagonal is 168.67 mm. **Circle size alone does not guarantee illumination through the camera.** The fitted sleeve and side nuts shadow the ends even at infinity. The existing finder is unmodified and does not mark this frame.

| f/16, nominal geometry | Back alone | With unchanged front |
|---|---:|---:|
| Infinity | 165 mm | 145 mm |
| +14 mm extension | 138 mm | 114 mm |

Widths are centered, full-height rectangles passing every sampled ray, **not crop instructions**. The gate always remains 165 × 35. End midpoints and corners receive no sampled rays at f/16 with the stock front. The [CSV](coverage.csv) separates chamber, mount and rear-rim estimates at f/4 and f/16. Values are fractions from 384 equal-area pupil samples per 0.5 mm station, using the project's pupil distance, scaled diameter, sleeve, side screw/hex-nut silhouettes and a straight-ray Ø49.4 rear opening. Not a lens prescription or a flat-field measurement. Natural falloff, glass refraction, film curl and the missing emulsion in perforations are not simulated. The project's f/4 coverage specification is only 110 mm.

Film dimensions: [ISO 1007:2000, Table 2](https://previewnorm.com/iso/ISO%201007-2000%20PDF.pdf#page=14) and [ISO 1007:1979, Tables 1–3](https://preview.sist.si/sist-preview/5471/7a0511be7f66486ea22ffd527fa3c945/ISO-1007-1979.pdf). The modeled cartridge and 0.14 mm stock are fit references, not a guarantee for every cassette.

## Verification before photography

- The [build report](checks.json) checks nominal CAD overlaps against both shipped focus poses, register, aperture, screw paths, gear and Geneva sections, a tangent tooth sweep, a rigid approximation of latch travel, door removal and enclosed air with **throat and journals plugged**. A simulated 0.10 mm door lift reconnects the interior. A dry joint is not a proven light seal.
- Run a sacrificial roll from empty to full and back. Mark successive gate edges, verify 36 perforations per step and inspect both faces under magnification. Test the rewind key, end release, counter and latch after repeated cycles. Check that no roll touches the housing.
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
