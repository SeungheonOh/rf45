# TOYO / 65 — recessed M65 sleeve

**Fit study, not an order pack.** The four-hole sleeve is common to both cameras. The orange colour identifies the part, not a finish. Full assemblies are uncut. The four covered bolt paths are modeled, but the screws are deliberately omitted until the head seats are measured.

[Toyo STEP](Toyo.step) · [Lomo STEP](Lomo.step) · [Sleeve STEP](A_light_sleeve.step) · [Toyo chamber](B_dark_chamber.step) · [Lomo chamber](L_short_chamber.step) · [Sections through strap gap and bolt](section.pdf) · [Checks](fit.json)

![Exploded mount, lens side on the left](stack.png)

[Toyo cutaway](Toyo_cutaway.png) · [Lomo cutaway](Lomo_cutaway.png) · [Installed detail](detail.png) · [Loose sleeve](sleeve.png)

[Assembly review](review.md) · [Corner coverage section](field.pdf) · [Ray counts](field.csv) · [Drive audit](review.json) · [Interference sweep](motion.json)

**Illumination:** [Offline simulator](illumination.html) · [Focus table and method](illumination.md) · [Mechanical-only sheet](illumination_mechanical.png) · [Scene with lens estimate](illumination_landscape.png) · [All results](illumination.csv). Select a focus distance and aperture, compare the full assembly with the helicoid alone and toggle estimated lens shading separately.

## Lomo bottom release

![Exploded lower strip, spacers and screws, with the back pulled rearward](Lomo_release.png)

Use the matching short chamber in this directory. Earlier drawings with two integral feet and **four** short screws do not apply. The top strip (`L_keeper_-1` after the back rotation) stays on the camera. The bottom strip is `L_keeper_1`. The image separates loose parts for clarity; it is not a removal trajectory.

1. Fit both pairs of M3 heat-sets before the back. Verify the lower pair sit flush or just below the receiver face, not proud in the sliding path. Each pilot is Ø4 × 5.3 deep for assumed Ø4.2 × 4 inserts. Two local bosses retain material in the tapered wall. Install the top strip **before** the fork and pickup with two M3 × 6 buttons.
2. Leave the top screws tight. Support the back with the slide in, ejection slot down and rib left. Put the rib into the groove with the back 3.5 mm below its seated position. Maintain even seating pressure and slide upward into the upper keeper. Do not drag across a lifted gasket.
3. Hold one **unthreaded** 8 mm spacer against each hole on the chamber side of the lower strip. Slip the strip and spacers upward from below, then fit the screws. Use two [RAF M0537-3-SS](https://www.mwcomponents.com/shop/m0537-3-ss) or dimensionally verified equivalents (Ø6 outside, Ø3.2 through). Two [ISO 7380-1 M3 × 14 buttons](https://www.accu.co.uk/socket-button-screws/8105-SSB-M3-14-A2) with 2 mm hex replace the two lower M3 × 6 screws. 14 − 1.5 − 8 = 4.5 mm nominal reach, 0.8 mm to the pilot floor. These are **not** the four M4 front screws.
4. **Remove from below:** support the back, insert the dark slide and remove just the two long screws. Catch the spacers. Slide the bottom strip down clear of the slot, then pull it rearward. Keep the back flat against the seat, slide it down 3.5 mm, then pull straight back. No finder, pickup or top strip removal. Reverse for installation.
5. The 8 mm setback is an estimate. Measure both slot shoulders and both spacer lengths. Too short can crush the back; too long lets the back rock and unloads the gasket. Stop if it binds. Verify loaded film depth, even pressure, slide travel, rib clearance, gasket retention and control clearance on your physical Graflok. Check again after several removals. Allow 100 mm below the exit and follow the back's manual for detachment and ejection.

## What changed

- One opaque metal part: a turned profile with four plain Ø4.50 holes at 45° on the **estimated** Ø72.50 circle. Ø80 × 1.20 rim, Ø58 outside / Ø57 clear tube. Confirm the shop can hold the 0.50 wall round after releasing it from the fixture. No M65 thread on this part. Do not print this thin tube as part of the housing.
- Each chamber has an Ø80.50 pocket. The film plane is Y0, pocket floor Y42.60, fork seating plane Y43.80. The printed return projects 0.45 into the 0.70 recess behind the sleeve. The outer land is continuous; no oval groove, front foam ring or adhesive.
- Each full 7.80 mm support and its blind pilot moved 1.20 rearward, not shortened. The four hole centres, fork, grip, optical finder and 70.80 shutter register are unchanged. At the assumed stack, receiver-to-fork depths are 38.98 Toyo / 19.58 Lomo; receiver-to-pocket depths are **37.78 / 18.38**. Do not subtract the rim twice.
- The sleeve shoulder is at Y47.40. Its nose ends at Y51.80, 4.00 inside the assumed fixed bore. The nominal gap to the spigot end is 0.40 axial. Radial gaps are 0.50 to the Ø59 bore and 1.50 to the Ø54 rear cell over 14 mm travel. These are model values, not measured tolerances.

## Dry assembly and holds

1. Measure flange thickness, bore, thread crests, entry chamfer, male reach, runout, both hole diagonals and head recesses. The shoulder gap is fork + one grip layer + flange − male reach − 3.60. A 4 mm flange with 4 mm reach **hits by 0.60**; the trial uses 5 mm. Recalculate before fabrication.
2. Install the four M4 inserts in the bare pocket before the sleeve. The Ø6.50 tool gauge clears the raised return by 0.30 radially. Verify the actual tip, brass and surrounding print. Keep every mouth flush or slightly below the pocket floor.
3. Place the sleeve with its tube toward the lens. Fit the RF fork, one layer of grip roots with the two gap shields, then the female flange. The rim and chamber land must sit flush with continuous contact and no rocking. The counterbore must not bear on the printed return. Account for eccentricity, warping and grip load; the 0.15 axial and radial allowances are each for the assembled joint.
4. **Do not order the old M4 × 10 screws.** From an unrecessed head seat, 5 + 1.5 + 1.5 + 1.2 = 9.20 to the insert. M4 × 10 reaches 0.80; M4 × 14 would reach 4.80 only from that plane. The modeled old heads foul the barrel. Resolve the real seat, useful threads, floor clearance and pullout before selecting stock screws. The existing inspection sheet for the earlier printed lip is not a release for this version.
5. After confirming fastener fit, hand-seat the empty helicoid over the nose. Reject rubbing, debris, rotation of the pickup or any change in seating height. Check both stops, then repeat with the lens and measure loaded register. Keep both rear gaskets. Do not combine this sleeve with the old integral front lip.

## Tests still required

The sleeve creates an overlapping light path, not a contact seal against the moving lens. With ideal mating faces and the optical openings capped, the CAD air test isolates the cavity. A 0.10 mm rim lift or rear notch connects it to the outside. This does not model scattered light, thread reliefs or print opacity. Compare capped-lens exposures to a dark control, illuminating each seam with the slide withdrawn. Cycle focus and grip load; repeat after reseating on both Toyo faces and the Lomo back. Reject any added fog.

**Toyo coverage is on hold.** The [section and counts](field.pdf) show the chamber blocking all sampled corner rays at f/16 from 7 mm extension. The sleeve also obstructs the near corners independently. Lomo passes this geometric screen. Neither result is a measurement of illumination. See [test procedure and optical assumptions](review.md).

Regenerate from the repository root with `.venv/bin/python sleeve_fit.py`. Parameters are in `design.json` under `sleeve_study` and `flange_study`. Re-run the [additional checks](review.md#reproduction) after changing the geometry. This does not replace the historical files in the purchasing bundles.
