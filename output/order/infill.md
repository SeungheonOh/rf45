# Black PLA-P · what can a lower infill change?

[JLC3DP's material page](https://jlc3dp.com/help/article/pla-plastic) lists **50% default infill**, not 100%. That fraction applies only to the core, not the outer walls. No infill selector or price break was shown in the quote flow. The [budget](budget.md) uses the actual black PLA-P previews; there is no assumed discount for a custom slice.

## Slicing sensitivity, cm³ of plastic

| Body | Solid STL | Core before masks | Core after masks | At 50% | At 20% | Reduction |
|---|---:|---:|---:|---:|---:|---:|
| Toyo | 148.72 | 49.80 | 24.93 | 136.25 | 128.77 | 7.48 (5.5%) |
| Lomo | 122.74 | 39.62 | 13.26 | 116.11 | 112.13 | 3.98 (3.4%) |

Both percentages use the same hypothetical walls and masks. Plastic = STL volume − masked core × (1 − infill fraction). Core after masks means the volume still eligible for sparse infill. The dark chamber is already open inside with 2.60 mm nominal walls and 2.80 mm webs. Two opposed 1.60 mm perimeter bands meet in most thin walls; those regions have no sparse core.

Method: rasterize the order STLs on a 0.20 mm grid along the optical axis (Y), verify volume within 2%, then reserve four 0.40 mm perimeters in every layer and six 0.20 mm solid layers above and below exposed surfaces. Keep the rails, rear seat, rib land, front seating band and insert bosses dense. No support, waste, bridging, path rounding, infill overlap or shrinkage. These are geometric estimates, not JLC toolpaths, print weights or strength tests.

## Order decision

Keep default infill unless JLC confirms a lower price and can keep the protected areas solid. Do not lighten the grip, lens seats, fastener supports or test coupon. Do not apply an FDM infill setting to the four small MJF lines. The estimator does not establish printability.

Use the same local wall settings on the [coupon](00_heatset_coupon.stl) and housing. Measure the flat lands, reject warped prints and try the actual inserts before assembly. Check the chamber and seams for pinholes with a bright light from every direction, then fog-test with the lens capped. Black filament alone does not prove opacity. Avoid heat and direct sun; do not trust a printed body to carry the camera by the grip without load and creep tests.
