# TOYO / 65 · B6 camera audit

**Decision: hold the full order.** The design assembles in the model. A box of ordinary laser cuts, unsorted prints and Amazon hardware is **not** a verified drop-in kit. No physical measurements are assumed and nothing here authorizes manufacture. Keep the two B6 plates together. No additional pack of bearings or screws is a remedy for a failed fit.

## What was checked

- 187 Toyo and 172 Lomo STEP solids at each stop, 139 shared. All 220 named components matched the inventory. Rebuilt the nominal assemblies separately and checked the exported shapes. Corrected the chamber envelopes in the inventory: Toyo **166 × 47.18 × 136**, Lomo **179.50 × 23.08 × 136** (X, Y, Z). Those include rails, **not** the optical register. The actual chamber parts did not change.
- 26 fabrication rows, 28 pieces including the insert coupon and four DIY cuts. One of each shared component set. The 10 STL meshes are closed single bodies. Checked 21 individual STEP files, 16 DXFs and archive contents. The two replacement plates are already among the 13 sheet parts. The print pack has 11 pieces. Do not buy STEP, STL and DXF copies of one item.
- Checked 42 screw/bolt sites: 36 head approaches, four inner flange bolts with their socket paths and two mirror adjusters with tool access. 31 inserts, including both sets of four chamber inserts. Nominal motion checks: both backs, 15 extensions plus park, 16 cassette insertion heights, spring threading, pickup removal, cable motion, both Toyo slides and the Lomo entry/exit paths. Models of purchased parts are envelopes, not scans.
- Both nominal registers are **70.80 mm at infinity and 84.80 at full stroke**. [Nikon's section, p. 8](https://www.galerie-photo.com/manuels/nikkor-lenses-for-large-format%20cameras.pdf#page=8) uses the shutter shoulder, not the rear glass. The f/4 image circle is 110 mm; the 120 × 95 Toyo target diagonal is 153 mm. The focus test is **on axis**, not a corner coverage or sharpness claim.

## Does it work without measuring shims?

The 2.00 mm packs drawn under each pickup screw are assembly references. The following sweep includes a horizontal infinity reset, elastic loading, ±0.010 combined contact residual, input drift, angular error and 0.060 allowed register error. The adjusted cases also use mid and close focus. Peak geometric blur at f/4, **limit 0.050 mm**:

| Pickup setting | Layouts | Push | Return | Result |
|---|---:|---:|---:|---|
| Both packs fixed at 2.00, nominal metal coordinates | 1 | 0.07250 | 0.07491 | Misses |
| Selected 2.09, same nominal coordinates | 1 | 0.04104 | 0.04206 | Modeled pass only |
| Select in 0.05 steps | 4,569 | 0.05199 | 0.05387 | Misses |
| Select in 0.02 steps | 4,569 | 0.05026 | 0.05010 | Misses |
| Select in 0.01 steps | 4,569 | 0.04925 | 0.04942 | Modeled pass |
| Select in 0.01 steps, spring −5% | 4,569 | 0.04865 | 0.04914 | Modeled pass |
| Select in 0.01 steps, spring +5% | 4,569 | 0.04907 | 0.04969 | Modeled pass |

Each adjustable layout was recalibrated independently, then tested over 1,401 positions. These are sampled maxima, not confidence intervals. The loaded screen uses nominal folds and spring anchors. The separate full-reversal screen reaches 0.04939. At +5% load the remaining modeled margin is just **0.00031 mm of blur**, not a part tolerance. **Do not replace 2.00 by a fixed 2.09 everywhere.** Even with nominal bends the selected fine stacks span 1.51–2.69 across the tested loads. A supplier-marked matched pair at each setting would let the builder change both sides by label, without using a gauge. Stock availability and matched thickness are not established.

## Why common stock alone is insufficient

| Interface | Failure case and decision |
|---|---|
| Pivot seats | [uxcell 4 × 6 × 4](https://www.amazon.com/dp/B0FH24YQXG) and [mixed pins](https://www.amazon.com/dp/B08MT3QPMB) have no verified installed fit. Exactly 6.000 OD in 6.000–6.012 seats gives 0–0.012 **looseness**, not retention. Exactly 4.000 bore on a 4.000 pin gives **no running clearance**. The plate and shaft fits are different problems. A tighter hole can pinch the shaft. Do not guess a smaller cut. |
| Matched plates and thrust stack | The running gap is only 0.010–0.012 diametral after fitting. At 0.012, journal displacement alone uses about 0.00525 of 0.010 combined contact allowance. At 0.024 it exceeds the entire allowance. [JLC sheet](https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines) lists ±0.10 cutting and hole tolerances. [PA12](https://jlc3dp.com/help/article/pa12-hp-nylon) lists ±0.30 at spacer size. A thrust collar printed 0.30 too long against 0.10 nominal play could jam by 0.20. The tree is test stock unless qualified. |
| Spring and arms | The simulated spring gives 11.56 gf minimum return in travel and 10.57 parked at contact friction 0.20. At 0.40 it falls below the 10 gf requirement. A retail two-loop spring is **not** interchangeable. No verified source for the required eye, hook, rate and stroke. No proof of hook fatigue life. Follower contact and loaded tracking must be tested on finished edges. |
| Mount and film | The [17–31 unit](https://cnscope.com/new-m65-to-m65-focusing-helicoid-ring-17-31mm-macro-extension-tube) gives nominal stroke, not the installed stop height. A [similar 4 mm flange](https://cnscope.com/m65-x1-lens-flange-board-for-m65x1-focusing-helicoid) instead of the estimated 5 could foul the sleeve by 0.60. The [19 mm reported Lomo shift](https://journal.graflex.org/journal-2022-3.pdf#page=5) differs from 19.40 in CAD. If that difference is real, 0.40 register error at the nominal infinity setting gives 0.103 mm blur by itself. Do not change depth from a rounded report alone. |
| Prints and grip | [PLA-P](https://jlc3dp.com/help/article/pla-plastic) at ±0.30 on a chamber depth can contribute 0.077 mm infinity blur by itself. The finder lap reaches 1.025 wall and 0.20 clearance. The PLA grip is a fit prototype, not approved for carrying. Twelve insert sites have less than the twice-knurl support screen (8 chamber M4 and 4 Lomo M3); this is not proof of failure or strength. The [black resin](https://jlc3dp.com/help/article/jlc-black-resin) sleeve has a 0.80 wall, 0.20 nominal radial clearance and loaded nut seats. Check opacity, distortion and creep. |
| Bends and seals | A low 1° saddle plus a 0.30 low bend contacts the Toyo body. Combined bend and tracking corrections can require 0.642–3.446 versus 1.10–2.90 available. A 0.10 lift opens a connected air path at both film seats. With the finder closed, no direct unintended path in 520,905 sampled rays; 0.10 lift admits rays at both windows. Neither test proves opacity or resistance to flare. |

## If no measuring tools are available

**Before buying:** the [inspection list](fit_requirements.md) identifies what would have to arrive matched or independently verified. It is not an assertion that JLC offers this service. A plate maker with only the STEP cannot certify separate Amazon hardware, and no shop can certify the actual installed register from these photographs. Without that evidence the following checks are useful diagnostics only.

1. **Dry fit, no glass or spring.** Use only the identified matched shafts, spacers and plates. Test both shafts together with screws snug. They must turn gently without catching; a sleeve must not move. Stop if tightening changes the feel. Never force, glue or sand a bearing to fix a mismatch.
2. **Cycle before bonding the stop.** Restrain the return spring. Check continuous contact, smooth reversal at both ends, park and return with the camera tilted. Reject any sticking, spring scraping, rubbing, or motion of the mirror lock. A free spin alone cannot prove the gap.
3. **Taking lens before finder.** With the pickup detached, confirm the fully seated M65 does not rock, scrape or rotate the moving front. The rear lens cell must seat in the shutter. Check a star at f/4 on film or a registered focusing screen at the collapsed stop. Test both Toyo sides and the Lomo film independently. If infinity fails here, adjusting the rangefinder cannot fix it.
4. **Compare images, not dimensions.** With the pickup fitted, compare focus at infinity, mid travel and closest focus from both directions. Move a contrast target until it is sharp on the registered screen at each setting, then check coincidence without moving focus. Use matched labeled shim pairs only, reset infinity after each change and repeat on both backs. If the two directions disagree, resolve binding or play before adjusting again. A visual check cannot certify 0.050 mm blur.
5. **Work the backs and grip.** Support the body independently. Check left slide removal, Lomo locks and clear downward ejection; press and release the cable throughout focus. With the lens capped, compare a lit-seam exposure with a dark control on each back. Stop at fogging, loose joints, slipping inserts, or changes after settling. Do not carry the camera by the print.

See [assembly sequence](assembly.md), [mount evidence](register_audit.md), [B6 sourcing](rf_sourcing.md), [hardware](hardware.csv) and [order manifest](manifest.csv). Numerical results are in the project under `output/checks/release.json`, with separate register, motion, accuracy, finder-light and fabrication reports.
