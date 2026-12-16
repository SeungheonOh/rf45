# Selected straight drive

[Video](compare.mp4) · [Infinity](compare.png) · [Near focus](compare_near.png) · [Straight Toyo](Toyo.step) · [Straight Lomo](Lomo.step) · [Infinity cassette](cassette.step) · [Near cassette](cassette_near.step) · [Short-bend files](../RF_short/README.md)

![Straight cam at infinity](infinity.png)

At infinity, the roller now contacts the cam **0.882 mm before the rounded tip**, up from 0.658 mm. This is distance along the working surface, not extra lens travel. The minimum in 972 modeled adjustment cases is 0.808 mm. The profile continues to the equivalent of −0.80 mm extension instead of −0.60 mm, ending with the same 2.375 × 1.425 mm ellipse radii. No pivot, stop, hole or optical datum moved from the first straight design. The lens still travels 0–14 mm.

## Comparison with the short bend

![Short bend above, straight span below](compare_mid.png)

**The straight span works with a relocated pivot.** Simply joining the former contact end to the hub as sketched would overlap the upper rocker bearing by about 3.9 mm in plan at infinity, even though it looks clear at mid-travel. Moving the rocker pivot 7.50 mm toward the mirror and 0.25 mm toward the lens lets the working curve continue tangentially into a straight, parallel-sided web. The original pivot can instead take a shorter reverse bend.

Both designs retain the 4.75 × 2.15 mm mirror web, 3.80 × 2.50 mm rocker sections, both holes by the mirror, the X +57 mm rod, the 150 mm optical base and the same 10.75 N·mm close preload. The straight blade keeps a gradual transition into the hub to improve stiffness. The curved end still determines mirror rotation. Do not mix the two cams or use the older order pack.

| Calculated quantity | Short bend | Straight |
|---|---:|---:|
| Roller pressure angle at infinity | 34.59° | 17.60° |
| Roller pressure angle at 7 mm | 2.94° | 25.98° |
| Roller pressure angle at 14 mm (peak) | 34.64° | 56.62° |
| Minimum effective mirror lever | 26.98 mm | 46.87 mm |
| Peak contact force | 0.577 N | 0.327 N |
| Peak transverse force at wheel | 0.328 N | 0.153 N |
| Transverse force specifically at close focus | 0.102 N | 0.153 N |
| Peak rod force | 0.291 N | 0.288 N |
| Minimum return with extra 0.05 N·mm drag per bearing | 0.0224 N | 0.0194 N |
| Upper rocker bearing to blade at infinity | 0.604 mm | 0.508 mm |
| Rear clearance at detached park | 0.716 mm | 0.517 mm |
| Conditional defocus blur at f/4 | 0.04609 mm | 0.04711 mm |
| Same check with 1.5× calculated linkage flex | 0.04853 mm | 0.04974 mm |

The straight arm has 43% lower peak contact force and 53% lower peak transverse force. Its pressure angle is smaller only through about 4.96 mm of travel, and its normal force is smaller through about 13.2 mm. The two peaks do not occur at the same focus position. Check very slow reversals near 14 mm in several orientations for sticking or separation. With the lens removed, confirm the extended tip clears the rear wall when the rocker rests on the park pin.

## Fit and assembly

- Coordinates are local finder XY in mm. Add (+13, −10.78) for camera coordinates. The straight rocker pivots at (14.75, 13.75), with a 30.75 mm input radius. Its inter-arm wheel starts at (−4.50, −0.60). It sits 24.0101 mm out at 243.264° from the input arm. Rocker angle is asin((extension − 13.75)/30.75). The mirror still turns 8.62522° over 14 mm.
- Use the matching cover, bearing bridge, rocker, cam and internal shell machining. Seat the same Ø2 × 8 park pin at (28.676, 16.984) with its lower end at Z70.80, **0.25 mm higher** than the short version. Do not shorten it. The pin envelope clears the fork by 0.25 mm. Allowing 0.30 mm chamfer and 0.05 mm placement leaves 1.35 mm full-diameter engagement in the cover. A 0.75 mm ring of cover material around the stop and 0.95 mm around both pivot bearing seats remain in the modeled sections.
- Retain the [slim assembly sequence](../RF_slim/README.md#assembly-and-bench-checks), including the Ø2 × 10 temporary pin, the two Ø2 × 6 wheel pins and the H and V adjustments. The new pivot and park coordinates above supersede the slim ones. The 2.20 mm setup bore and 1.30 mm spring bore remain at (−10, 11) and (−5, 10) relative to the spindle.
- [Straight focus results](accuracy.json) and [short results](../RF_short/accuracy.json) use 1,401 positions, 3,001 runout checks and 2,916 optical tolerance cases. The straight arm reaches 56.76° and 0.329 N in the 972 drive adjustment cases. Both keep the nominal 70.80–84.80 mm register range. Predicted blur assumes the specified fit, optical and observer budgets. The stressed straight design has only 0.00026 mm blur margin. These numbers do not certify production accuracy.
- [Straight motion](motion.json) · [Straight assembly](review.json) · [Straight data](motion.csv) · [Short data](../RF_short/motion.csv). The motion checks use 15 working positions plus detached park at 14.49 mm. Assembly checks cover screw approaches, insert gauges and 16 insertion heights. Measure the actual flange, helicoid, loaded backs, spring and bearing fits before release. Confirm coincidence against loaded-film focus in both directions. No bench measurements are implied.

## Rebuild

Run the following from the project root in the project Python environment for each variant. The comparison uses both exported Toyo assemblies.

    for variant in --short --straight; do
        python taper.py --front "$variant"
        python taper_accuracy.py --front "$variant"
        python relay_review.py sweep --front --taper "$variant"
        python relay_review.py review --front --taper "$variant"
    done
    python reverse_preview.py --front --taper --straight
