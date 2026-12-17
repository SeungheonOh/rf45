# One camera · USD before shipping and tax

2026-12-16 · [Every priced item](budget.csv) · [Order holds](readiness.md) · [Hardware dimensions](hardware.csv)

| Scope | Black prints | Sheet | CNC | JLC subtotal | Retail | Prior + allowances | Planning total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Toyo | $58.15 | $28.55 | $233.32 | $320.02 | $42.03 | $139.09 | $501.14 |
| Lomo | $50.34 | $26.28 | $233.32 | $309.94 | $42.27 | $97.09 | $449.30 |
| Both | $75.53 | $31.13 | $233.32 | $339.98 | $42.27 | $139.09 | $521.34 |

## Which back adds what?

- Adding Toyo to Lomo: **$72.04**. Adding Lomo to Toyo: **$20.20**. No second finder, grip or M65 assembly.
- Both cost **$266.49 less** than the previous $787.83 plan. The previous $191.34 Toyo increment was $102.52 for nylon, $43.82 for the machined frame and pulls, $42 for hardware and pads, and $3 for inserts. It was not a single print price.
- See [core infill vs hollowing](infill.md) and the [CNC changes and print holds](readiness.md#fabrication-changes). Heat-set inserts are on hand ($0); no shop installation or labor is included.

Toyo stock spring candidate: four Lee LCM045B 05S (302 stainless), 0.967 N/mm each. At 9.50 mm seated / 6.25 mm open: 11.60 / 24.17 N total; 3.05 mm nominal travel remaining to solid. Check [guide and head fit](readiness.md) before substituting for the CAD reference springs.

One shared front, grip, cable, finder and coupon. Both means two complete chambers, one fitted at a time. Includes stock hardware, eight dowels including setup, trim shims, adhesives and DIY seals. Excludes all optics including the 26 × 10 mirror, lens/shutter, adapter, helicoid, flange, holders, tools, film, labor, freight, tax, spare builds and cosmetic finishes. If the mirror is missing, source it separately before assembly.

Preview = individual web estimator, not an accepted drawing. Threads were selected on the rocker, cover and bridge. The PDFs were attached but nobody has confirmed the critical fits. Retail = catalog reference, not a checked cart. Prior = earlier price on the same shaft. Allowance = unconfirmed purchasing estimate; check pack quantities, minimum orders and availability. The planning total does not include an unknown precision-shop premium. Do not add a second set of blanks if the shop quotes finished parts instead. See [holds and cost sensitivity](readiness.md).

Prices in budget.csv are per complete configuration, not per piece. qty_per_scope applies once per system (twice only for per chamber in the Both configuration). qty_both is the physical total. Use the column for your build, not the sum of the three columns. The quote_input is the actual file type tested; do not buy a STEP and a DXF for the same part.

## Replace an estimate, do not add it twice

- Both backs: $461.53 plus the confirmed cam and rocker quote (replaces $59.81).
- If one shop supplies all five precision parts: $331.22 plus its quote (replaces $190.12).
- These are alternative calculations. All remaining web estimates and allowances still apply.

## Effect of cam error at f/4

Only the cam normal error bound changes. This uses the same nominal flex, other fit errors and trim grid as the production check. These are modeled bounds, not predictions of a particular shop's accuracy.

| Cam error ±mm | Peak blur mm | Minimum face beyond infinity mm | Blur and reserve |
|---:|---:|---:|---|
| 0.003 | 0.04687 | 0.809 | pass |
| 0.005 | 0.04780 | 0.806 | pass |
| 0.010 | 0.05014 | 0.797 | fail |
| 0.020 | 0.05481 | 0.780 | fail |
| 0.100 | 0.09230 | 0.641 | fail |

At 1.5× estimated flex the drawing specification gives 0.04938 mm blur against 0.050 mm. Keep the ±0.003 mm drawing until an actual supplier process is qualified. This screen does not model laser taper, local roughness, burrs or shaft location errors outside the fit budget.
