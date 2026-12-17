# Black PLA-P · what can a lower infill change?

[JLC3DP's material page](https://jlc3dp.com/help/article/pla-plastic) lists **50% default infill**, not 100%. That fraction applies only to the core, not the outer walls. No infill selector or price break was shown in the quote flow. The revised chambers need new quotes in the [budget](budget.md); there is no assumed discount for a custom slice.

## Slicing sensitivity, cm³ of plastic

| Body | Solid STL | Core before masks | Core after masks | At 50% | At 20% | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| Toyo | 244.58 | 162.86 | 134.83 | 177.16 | 136.72 | 40.45 (22.8%) |
| Lomo | 163.09 | 101.31 | 64.99 | 130.59 | 111.10 | 19.50 (14.9%) |

Both percentages use the same hypothetical walls and masks. Plastic = STL volume − masked core × (1 − infill fraction). Core after masks means the volume still eligible for sparse infill. The shoulders now fill the space behind the gate instead of leaving thin return ledges and ribs. Two opposed 1.60 mm perimeter bands meet in most thin walls; those regions have no sparse core.

Method: rasterize the order STLs on a 0.20 mm grid along the optical axis (Y), verify volume within 2%, then reserve four 0.40 mm perimeters in every layer and six 0.20 mm solid layers above and below exposed surfaces. Keep the rails, rear seat, rib land, front seating band and insert bosses dense. No support, waste, bridging, path rounding, infill overlap or shrinkage. These are geometric estimates, not JLC toolpaths, print weights or strength tests.

## Order decision

Keep default infill unless JLC confirms a lower price and can keep the protected areas solid. Do not lighten the grip, lens seats, fastener supports or test coupon. Do not apply an FDM infill setting to the small MJF parts or the spacer tree. The estimator does not establish printability.

Use the same local wall settings on the [coupon](00_heatset_coupon.stl) and housing. Measure the flat lands, reject warped prints and try the actual inserts before assembly. Check the chamber and seams for pinholes with a bright light from every direction, then fog-test with the lens capped. Black filament alone does not prove opacity. Avoid heat and direct sun; do not trust a printed body to carry the camera by the grip without load and creep tests.
