# TOYO / 65 — flared light box with stock M3 nuts

**Use the nuts, not tapped sheet. Fit study, not an order release.** The larger chamber clears the nuts without printed pockets. They now clamp the sleeve, RF fork and one grip layer to the M65 flange before that assembly goes onto the camera. The four outer M4 screws attach the fork to either chamber. No nut is trapped inside an inaccessible pocket.

[Toyo STEP](Toyo.step) · [Lomo STEP](Lomo.step) · [Toyo preview](Toyo.png) · [Lomo preview](Lomo.png) · [Grip side](heads.png) · [Inside the joint](section.pdf) · [Exploded view](assembly.png) · [Chamber seat](seat.png)

![Rear view before installing the chamber. Gold: four full hex nuts. Open holes: the independent M4 pattern.](nuts.png)

## Hardware and assembly

1. **Inspect the actual flange first.** The model assumes Ø82 × 5 mm, four Ø4.5 through holes on Ø72.5 at 45°, with 90° front seats. Each modeled seat is Ø6.60 at the mouth and 1.05 deep down to the Ø4.50 bore, leaving only 0.45 mm radially to the nominal M65 envelope. Inspect the real female thread roots and chamfer. These are assumptions, **not instructions to cut the purchased ring**. If seats are flat, oversized, too shallow or absent, stop. Test that every screw lies below the face before trying the empty helicoid. The barrel covers the screws.
2. **Assemble off the chamber.** From lens to film: M65 ring, grip roots and gap shields, stainless fork, flared sleeve, nuts. Aim the sleeve nose toward the lens. The original grip and flange bores stay Ø4.5. The four inner fork and sleeve holes are Ø3.4, with 0.2 mm nominal radial screw clearance. Center the parts; clearance holes do not locate the RF precisely.
3. **Use four [M3 × 12 DIN 7991, Ø6 head, 2 mm hex](https://www.accu.co.uk/countersunk-socket-head-screws/495096-SSK-M3-12-10-9-Z) and four [DIN 934 M3 full nuts, 5.5 mm AF × 2.4](https://www.accu.co.uk/hexagon-nuts/7888-HPN-M3-A2)** as the trial sizes. Check the actual head profile: [ISO 10642 M3 can have a Ø6.72 head](https://www.tme.eu/Document/8ccf0396b9d8180afe969e47af892318/BN_2104_1_Bossard_1.pdf#page=1), which is not the seat modeled here. From the flange face the stack is 5 + 1.5 + 1.5 + 1.2 = 9.2 mm. With the head 0.10 below flush, the 12 mm screw reaches 2.90 beyond the sleeve, or 0.50 beyond the nut. No washer is budgeted. Check actual thread emergence and complete nut engagement. Do not substitute a thicker locknut without checking reach.
4. Hold a nut from the rear with a 5.5 mm socket; turn the screw from the front. A Ø9 × 65 rear approach and Ø6 × 65 front approach clear with both chamber and helicoid off. Hold a flat toward the aperture as shown, and seat the screws evenly in a cross pattern. Verify dry contact, grip rigidity and no lateral slip. If a nut loosens, remove the module and correct it; do not operate with loose hardware near the rear glass.
5. **Fit the rear system.** Set the heat inserts and rear seal in the bare print. Install the Lomo upper keeper first. Center the sleeve rim in the printed pocket and fit the four outer [M4 × 6 button screws](https://www.accu.co.uk/socket-button-screws/8127-SSB-M4-6-A2) on the Ø92 rectangle (X ±20, Z ±41.425). Nominal reach 4.5; minimum grip/head clearance 0.83. For service remove the four outer screws to expose all four nuts. Toyo pulls left; the Lomo bottom keeper releases and film ejects down.

## Why not tap the fork?

Neither Ø4.5 nor Ø3.4 can take an M3 thread directly. A *new* blank could take a smaller pilot ([Ø2.5 conventional cutting drill](https://nederland.bossard.com/assets/cms/0192397b-5592-48c0-ba2b-ca33e088dbe5/Alles%20over%20schroefdraad.pdf#page=4); use the shop's own [tapping input sizes](https://sendcutsend.com/services/tapping/) for automated work). A 1.50 mm sheet gives at most 3 pitches of M3 × 0.5 before edge breaks, just 0.50 screw diameters. The stock nut is 4.8 pitches high before chamfers. Neither count is a guaranteed number of full threads.

Tapping is physically possible in suitable stock, but this is below the [fabricator's 1 to 1.5 diameter guideline](https://sendcutsend.com/wp-content/uploads/2025/11/5.11.pdf#page=5). As a sensitivity screen, the [NASA tapped-hole estimate](https://ntrs.nasa.gov/api/citations/19900009424/downloads/19900009424.pdf#page=25) gives P = pi × pitch diameter × material shear strength × effective engagement / 3. With pitch diameter 2.675 mm, the coefficient is 4.20 N per MPa at 1.5 mm or 2.80 N per MPa if one pitch is lost. These are not allowable loads or torque values. The sheet grade, thread form, preload, local bending, impact load and grip-induced slip have not been measured. No strength certification is implied for either assembly. Tapping just the fork also leaves the sleeve behind it unclamped by those screws.

## Clearances and sealing

- Chamber opening at the rim: Ø79.90. Dry sleeve: Ø82.50 × 1.20 rim in an Ø83 pocket. The metal mouth is **Ø65.40**, flaring away from the **Ø57** nose; the Ø79.90 opening is not the optical aperture. The nose enters the assumed Ø59 fixed bore 4 mm. Nominal gaps: 0.50 radial to bore, 0.40 axial to spigot, 1.50 radial to the swept rear cell. Check real bore, runout, thread reach and both stops.
- The continuous seat lies **outside** the nuts, 1.30 mm wide. At any nut clock the nominal corner clears the PA12 by 0.525 and the sleeve mouth by 0.375. Using up the entire 0.20 screw float **and** 0.25 rim offset in the same direction leaves only 0.075 to the chamber before manufacturing errors. Face one flat inward and verify the plate lies flat without pulling it down with screws. Check for interference, rocking and distortion under grip load. Measure the assembled stack, not just nominal stock thickness.
- **Light leak hold:** the solid model blocks the capped cavity with ideal nut bearing and screw envelopes. Removing the nut closures, lifting the rim by 0.10 or notching the rear seal opens a path. The screw holes now face the chamber; real thread flanks, gaps and reflections are not modeled. Check opacity and fog with a capped lens and dark control while illuminating each seam, including the screw locations. Repeat under grip load after reseating both backs.
- Check the 70.80 mm loaded register and 14 mm stroke. Recalibrate the RF after fastening. If both sheet layers measure 1.524 instead of 1.500 mm, that alone changes the stack by 0.048 mm, more than the existing 0.040 mm loaded-register budget.

## Toyo illumination

[Interactive comparison](illumination.html) · [30 positions at f/4, f/11 and f/16](illumination.csv) · [Ray section](field.pdf) · [Independent counts](field.csv) · [Nut rotation and play](optics.json)

![Mechanical corner loss before and after opening the chamber](corners.png)

Mechanical light loss 0.05 mm inside the Toyo corner. The last column is the fraction of the whole negative losing at least one stop at f/16, not corner loss.

| From film | f/4 | f/11 | f/16 | Prior split f/16 | New area ≥1 stop |
|---|---:|---:|---:|---:|---:|
| Infinity | 0% | 0% | 0% | 0% | 0% |
| 1 m | 23.0% | 0% | 0% | 0% | 0% |
| 0.8 m | 35.8% | 0% | 0% | 12.7% | 0% |
| 0.7 m | 45.8% | 8.8% | 0% | 51.2% | 0% |
| 0.6 m | 59.9% | 46.0% | 42.3% | 99.1% | 0% |
| 0.472 m | 86.0% | 100% | 100% | 100% | 1.03% |

The full model includes all four nuts and screws. A cylindrical envelope covering any nut clock and 0.20 mm screw float still gives zero sampled f/16 corner loss at 0.70 m. This does not include misalignment of the flange, sleeve, glass or film. The Lomo f/16 corner samples clear at all 15 checked positions. These are external pupil-ray estimates, **not** measured lens shading. The viewer's optional lens estimate does not trace the internal optics. Zero means no blocked samples, not guaranteed uniform exposure.

[Clearance and seal checks](fit.json) · [Register and RF checks](review.json) · [Motion sweep](motion.json)

Regenerate from the project root with assertions enabled: `python nut_fit.py`, then `python nut_light.py --jobs 4` using the optical requirements. Keep both earlier viewers for the comparisons. Do not mix the previous chambers, fork, sleeve or cutting files with this version.
