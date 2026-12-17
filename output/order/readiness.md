# Direct drive · procurement and acceptance

**Fit and quote package, not a production release.** Confirm the spring, post-press shaft fits and optical test before buying the entire camera. Use [hardware.csv](hardware.csv) for quantities, [manifest.csv](manifest.csv) for fabrication, [assembly.md](assembly.md) for setting dimensions, and [budget.csv](budget.csv) for priced and unpriced rows. The [previous supplier correspondence](jlc_inquiry.txt) is about different geometry.

## Order sequence

1. **Measure owned parts first.** Check the lens and both backs against the table below. Prove actual flange register. Print the insert coupon first, not both cameras.
2. **Confirm a spring source.** One closed horizontal eye around spacer 0, upward leg through the moving arm. No second spring, special post, collars, glue at the anchor or additional screw. Confirm eye ID, hook reach, clocking, force curve and fatigue travel per [spring requirements](assembly.md#one-spring-on-the-shared-bridge-screw). No matching catalog part is verified.
3. **Prove the drive on the bench.** Quote flat arms separately from the two finished support plates. Check measured shafts, bushing bores, fixture and working-edge accuracy. Source matched shims. Test loaded travel in both directions before committing to the other parts. The spring envelope and color renders are not wire-form drawings.
4. **Confirm outsourced prints, bends and fits.** Do not buy both STEP and DXF or both STL and STEP. No insert purchase or supplier installation. Try the cassette with both shells, then each chamber on the same front. Recheck under grip load and after repeated cycling.

## Fabrication changes

| Part | Process | Release check |
|---|---|---|
| [Cam](step/C_profile_cam.pdf) | 2.00 flat 5052, laser blank | Ø4.15 spindle bond hole; Ø2 hook only. Keep lead-ins off the track. The exact [profile](cam_profile.csv) runs into a horizontal tangent. Gauge after deburring, not just before. |
| [Rocker](step/C_rocker.pdf) | 2.50 flat 5052, laser blank | Ø4.15 and Ø2.15 bond holes. Inspect rounded input R3.50. No tapped hole or roller. |
| [Cover](step/C_flush_service_cover.pdf) | 6061-T6 with integral bosses | Finish two Ø7 H7 through bores. Tap only two Ø2.05 pilots M2.5 × 0.45 through. Check 2.00 floor and 5.00 overall, slot, countersinks and flatness. |
| [Bridge](step/C_bearing_bridge.pdf) | 3.00 stainless | Finish both Ø7 H7 bores. Tap four Ø1.60 pilots M2 × 0.40 through. Check bore spacing against the cover and inspect the thin outer rim before pressing. |
| [Pickup](step/A_pushrod.pdf) and [connector](step/A_pickup_plate.pdf) | Two bare 304 blanks with one shop bend each | Confirm bend lines, short flange and flat seating; no taps. Retain 1.50 gauge and check reach with both shim packs. |
| [Finder mount](step/C_saddle.pdf) | One formed stainless support | Four flush pad screws, bend inside R1.25. Check support square before setting rod. |
| Toyo pressure frame and pulls | 3 mm 5052 sheet plus two PA12 pulls | Confirm bevel, guides, flatness and proof-test adhesive under spring load. |
| Main lens retainer | 1.50 sheet 5052 | Four flush countersinks; check glass and gasket clearance. The mirror window is a plain through-opening in both shell halves. |
| Dry M65 sleeve | Turned 6061 | Verify four nut clearances, land flatness and Ø58/57 stepped nose with 0.50 wall. |

**CNC quote:** send the PDFs and matching individual STEP files together. The bridge meets the [published flat metal size minimum](https://jlccnc.com/) and the cover meets the shaped-part envelope, but neither is vendor-approved. Confirm the two 7.000–7.015 bores per plate, matched centers, flatness and completed threads in writing. Do not use the assembly bores as drill sizes. See [thread guidance](https://jlccnc.com/help/article/threaded-hole-guideline).

**Chambers: requote both.** The smooth Toyo and Lomo bodies replace the ribbed versions. They have continuous walls from the 123 × 98 gate to the throat. Their [STL volumes and slicing estimates](infill.md) are not supplier prices. Request black PLA-P with ordinary infill and dense support around the inserts and lands; no insert installation. Check the actual holder opening, register, flatness and light seal before loading film.

**Black print holds.** [JLC PLA-P](https://jlc3dp.com/help/article/pla-plastic) recommends walls above 1.60, a 30 × 30 × 10 minimum build and 50% default infill. See [where infill matters](infill.md). The 48 × 36 × 11 coupon fits. The pull pair, mirror carrier and two cable jaws stay in black PA12 because of small dimensions. No sub-1.60 opposing faces were found on either chamber or the grip in 60,000 samples each. This is a screen, not a minimum-wall guarantee. Confirm support removal and opacity. PLA-P is a **prototype** option: JLC excludes direct sun, high heat and load-bearing use. Support the camera underneath during testing.

**Finder walls need approval.** The revised lower shell sampled down to 1.050 and upper to 1.250 mm. Confirm printing without filling the port, bridge-screw relief or glass seats. If using black PA12 instead, requote and requalify the insert pilots. No chamber or grip price is a guarantee of opacity, strength or film register.

## Loose parts · both backs

- **Four dowels:** [MISUMI MSHHM](https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf) Ø4 × 10 and Ø4 × 15, one each. Two Ø2 × 6: output contact and park stop. [Shaft heights](pins.csv). No input pin.
- **Pivots:** four [Bowman AM 04 07 03](https://old.bowman.co.uk/bearing-selector?code=BI/4/7X3) 4 × 7 × 3 bushes. Two OD6 thrust spacers × 3, two OD7 × 0.20 shims, one OD7 × 0.40 shim. See [fitting procedure](assembly.md#prepare-the-two-plates-and-shafts); allow for spare stock to select a match.
- **Bridge:** four M2 × 12 countersunk screws and four smooth metal spacers ID2.1 OD4 × 7. The spring fits over spacer 0 before tightening. Check that the eye never sees a thread and the leg does not unhook.
- **Adjustments:** two M1.6 × 5 flat points in two M1.6 nuts. Two M2 × 10 pickup screws with washers, nuts and measured shim packs. Four 0.50 shims per screw at nominal; also source 0.010 mm adjustment increments.
- **First-surface mirror:** 20 × 20 × 2, no cutting. Use the revised upper shell and PA12 carrier. Inspect actual glass thickness, the 0.65-high lands, roof gap and spindle clearance before bonding. A thick glue layer moves the reflecting plane off the pivot.
- **Grip:** one M6 × 150 DIN 912, M6 DIN 985 nut, Ø18 and Ø12 washers, one 5 mm standoff, two 15 mm collars and one [100 mm aluminum tube](https://www.servocity.com/metric-aluminum-tubing/). Confirm spacer end squareness, bolt thread ≥24 and the actual locknut height. The cable clamp takes two M3 × 18 buttons. See [stack and tool access](assembly.md#grip-and-cable-release).
- **Owned inserts ($0):** 17 M2, 2 M2.5, 4 M3 and 8 M4 installed. Add three of each if testing the full [coupon](coupon.csv). Check the [actual kit](https://www.amazon.com/dp/B0D2KB8743), not just the thread label. Of [31 pilots](heatsets.csv), 12 lack a full twice-knurl-diameter boss: eight M4 chamber and four M3 keeper sites. Test representative thin walls for splitting, pullout and creep as well as the coupon.
- **Toyo:** four [AMPG STR601M3X14](https://us.c.misumi-ec.com/book/1AM1_USA_02/pdf/0020.pdf) shoulder screws, four pressure pads and four springs. The screw needs a Ø3 × 14 shoulder and **M2** tip. The [Lee metric catalog, p. 135](https://www.leespring.com/sites/default/files/2021-02/compression-springs-lee-spring-us.pdf) gives a close stock candidate, LCM045B 05S. The stainless rate is 5/6 of the music-wire rate. This gives 11.60 / 24.17 N instead of the CAD reference 11.95 / 24.89 N seated/open. Nominal 0.35 radial guide clearance and only 0.20 radial margin at the screw head: verify centering, force, stock and minimum quantities before buying the set.
- **Lomo:** two identical locks, four M3 × 6 buttons. No lock spacers or rear gasket. The front dry sleeve and two strap-gap shields remain; the soft front lens gasket is for the finder glass only.

## Physical acceptance checks

| Interface | Check on the bench |
|---|---|
| Owned M65 and shutter | Ø82 × 5, Ø72.50 screw circle, Ø4.50 bores with recessed M3 seats. Check Ø58 sleeve in fixed bore, lens rear clearance and non-rotating pickup. Confirm retainer and cell seating with 1.50 assumed board web and 1.50 pickup. Measure from rear of helicoid to shutter shoulder: 23.50 / 37.50 assumed, not measured. |
| Film position | 70.80 at infinity and 84.80 at close, shoulder to film. Check both sides of a loaded Toyo and the real Instax plane. Verify register ±0.040 and lens-fit contribution ≤0.020. Calibrate actual image focus before adjusting coincidence. |
| Prints and glass | Neither [PLA-P](https://jlc3dp.com/help/article/pla-plastic) nor [PA12 MJF](https://jlc3dp.com/help/article/pa12-hp-nylon) at ±0.30 mm through 100 mm and ±0.4% above guarantees register, flatness or pilot sizes. Check 3.55 nut slots against 3.20 flats, mirror V seat, glass edge, 0.25 radial main pocket clearance and actual splitter gaps. Inspect powder evacuation and opacity. |
| Grip and release | Trial-form the two roots: 1.00 nominal ligament and 4.52% estimated peak developed edge strain. Check the bracket within 0.25 over 50. Prove load over padding before carrying. Validate shutter connector, plunger, hand clearance and cable return through focus. Unplug and swing clear for service. |
| Optical and back test | Check both directions at infinity, several intermediate targets and 14 extension. Test left-side holder and slide travel, Lomo grooves, lock removal and downward ejection. Both dry 2.50 lands close in nominal CAD; a simulated 0.10 lift opens a path. Fog-test every seam under load; CAD cannot prove light tightness. |

## What passed in CAD

- The flared relief clears a 5 × 10 probe path toward the spring at infinity. At least 2.00 of steel remains on the **cut side** of the rocker bore. The opposite outside edge is still only 1.00 from the bore. Verify press distortion, not just diameter before pressing.
- 15 drive positions plus park, 38 screw-head approaches, 16 cassette insertion heights, 15 sampled heights for spring/arm insertion. Eye ID4.40 on OD4 gives 0.40 diametral play. An OD4.88 annular land was checked at both ends. Level spring on the floor with +0.06 cam lift retains 1.015 mm up-hook engagement. Check tilt, shock, rubbing and wire-end retention physically.
- 1,450 force stations, 192 signed layout cases, 16 anchor combinations at ±0.20, ±5% spring load, adverse gravity, journal friction 0.10 and contact friction 0.20. Minimum predicted return **11.46 gf** in use, **10.48 gf** parked, peak push **2.73 N**. At contact friction 0.40 the active minimum drops to 6.49 gf: **fails** the 10 gf criterion. Verify breakaway force and absence of stick-slip before use.
- 1,401 focus stations, 4,569 sampled layouts (729 three-level plus 3,840 seeded near corners). The model applies ±0.10 to each relative XY component of pivot, input and follower vectors. With 0.060 register allowance, 0.037 input drift, 0.000423 rad angular allowance and **0.010 combined** residual normal error after calibration, peak modeled on-axis f/4 blur is **0.04938 mm** on reversal. Loaded push and return: 0.04926 and 0.04934. Alternative screens, not additive. Nominal elastic loads, not simultaneous force extremes. No proof between samples.
- **Do not budget 0.010 separately for each part.** A first-order seat-shift calculation at 0.010 / 0.012 / 0.017 / 0.024 diametral running gap predicts 4.3 / 5.2 / 7.3 / 10.4 µm equivalent normal error after zeroing. The largest fit alone exceeds the combined allowance. Target 0.010–0.012 installed, then check the remaining contact error, wear and loaded reversal. A 0.015 residual already produced 0.05177 mm blur in the signed cases. A raw laser blank is not acceptance.
- **Bend and tracking corrections share one shim range.** The 7,392 bend samples require 1.222–2.766 coarse. The sampled optical corrections need −0.58/+0.68 more. Independent extremes could require 0.642–3.446, outside the qualified 1.10–2.90. Check the actual stack; square and correct the bends first. For full correction reserve aim for 1.68–2.22 before tracking trim. The nominal 2.00 fits. Verify the rod releases cleanly and the stop does not limit 14 mm travel.
