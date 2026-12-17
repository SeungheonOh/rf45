# TOYO / 65 · dual bright frames

This page covers the manual card comparison. For the **focus-driven, no-swap design**, use the [mechanical finder](MECHANICAL.md) and its matching shells and masks instead.

[Infinity STEP](output/framelines/finder.step) · [Close STEP](output/framelines/finder_near.step) · [Sight and 1:1 artwork](output/pdf/framelines.pdf) · [Card table](output/framelines/calibration.csv) · [Verification](output/framelines/verification.json)

![Infinity and close focus with both film gates and camera obstruction](output/framelines/sight.png)

Use the **long joined corners for Toyo 120 × 95** and the **short split corners for LomoGraflok 99 × 62**. Both are visible at once. Color in the drawing is a key, not two different emitters. Focus with the existing moving patch. The cross in the preview just identifies its center.

**Experimental, not an order release.** The head and cut patterns are real CAD. The optics are a first-order design with glass fit gauges, not a measured lens prescription. Check the glass, line focus, distortion, usable pupil and light level on a bench before printing the head or ordering a set of masks. The camera itself blocks part of the lower-right scene. The overlay can still be seen there; it cannot reveal a hidden subject.

## Manual parallax

Zero the extension at true infinity. Measure forward travel of the non-rotating lens carriage relative to its collapsed stop, not distance from the finder. Pick the nearest whole millimeter, **00–14**, and insert that numbered card until it bottoms. Each has both formats. Keep the projecting key toward the photographer, foil toward the splitter, light guide toward the moving mirror. The exposed top edge collects light. Recheck the patch after changing cards.

| Card | Subject from film | Toyo right / up | Lomo right / up | Toyo width × height | Lomo width × height |
|---|---:|---:|---:|---:|---:|
| 00 | Infinity | 0 / 0 | +0.32 / −1.67 | 20.31 × 16.08 | 16.75 × 10.49 |
| 02 | 2.271 m | +0.30 / −0.44 | +0.60 / −1.98 | 18.81 × 14.89 | 15.52 × 9.72 |
| 05 | 1.007 m | +0.67 / −0.98 | +0.94 / −2.37 | 16.89 × 13.37 | 13.93 × 8.73 |
| 14 | 0.472 m | +1.42 / −2.07 | +1.62 / −3.11 | 12.72 × 10.07 | 10.50 × 6.57 |

The cam still couples range to focus. It does **not** move the frame. The screened spring return margin is only 0.007 N under the adverse drive assumptions. A follower would add unqualified drag, and translating a fixed reticle would leave a substantial size error. These inserts change both position and size without loading the drive. For the 1,401 sampled settings, nearest-card rounding alone moves any edge by at most 1.72% of the corresponding Toyo dimension or 1.80% for Lomo. This does not include lens distortion, eye position, printing or registration error.

## Lomo offset

The [factory manual, pp. 4–6](https://photoscapes.com/wp-content/uploads/2026/11/lomograflok-manual.pdf#page=5) gives gate dimensions but no center coordinates. In figure 13 the inner opening spans 333.70 × 532.90 drawing units. Its center lies 53.00 right and 10.22 up from the larger aperture center. Scaling by 62/333.70 and 99/532.90 gives 9.85 right and 1.90 up in that portrait view. With the slide pulling left and exit down, rotate the rear view 90° counterclockwise: **film center ≈ 1.90 mm left, 9.85 mm up**. This is a drawing estimate, not a dimensioned tolerance. Verify it on the actual spacer; change `lomo.gate_center_x` and `lomo.gate_center_z` in mounted rear-view coordinates, not the case center or 19.4 mm depth correction.

The real image is inverted. Subtract that gate offset multiplied by the same scale as the frame spans from the Toyo center below. The Lomo framing thus moves right and down in the sight. Its short horizontal ticks extend outward to keep the closest corner clear of the patch support. The opening tapers back to the existing chamber mouth; the support, outer case, register rib and eject direction are unchanged.

## Optical path

[Installed head](output/framelines/installed.png) · [Lower shell and optical train](output/framelines/open.png) · [Foil against guide](output/framelines/card.png)

The original [44.46° stop estimate](output/checks/optics.json) cannot encompass the 65 mm lens's 85.42° × 72.32° Toyo gate at infinity. Simply putting marks on the front glass would also leave them far from the scene's focus. This variant uses a reversed Galilean pair and projects a lit mask through the **same cube and ocular** as the patch.

- Direct: scene → −11 mm objective → original splitter → +23 mm ocular → eye. Reduced principal-plane spacing 12 mm; angular gain 11/23.
- Patch: right window → existing rotating mirror → clear Ø3.2 port in the card → small −11 mm negative → splitter → ocular. The small negative sits on a narrow vertical support. The 150 mm base, cam, spring, pickup and support stay put.
- Frame: light guide → foil openings → **around** the small negative and support → splitter → ocular. The foil is 23 reduced mm from the ocular, nominally collimating its light. The RF channel needs no second splitter. The centered Ø4 mm pupil is checked on axis. Full frame marks assume a **centered Ø2 mm pupil at 9.5 mm reduced eye relief**, not the old 17 mm. With the assumed ocular, the pupil is only about 4.4 mm behind the housing; do not assume glasses clearance.

Coordinates are local to the original finder, in mm. +Y is forward, +Z up. The nominal ocular principal plane is Y −8.250; objective Y +9.224; RF negative X −65.862; foil X −54.862. The cube exchanges X and Y, so sight-right is +Y on the card. The DXFs and positives look from the guide toward the cube, +Y right and +Z up, origin at the patch. The keyed edge is on the left in this view. Do not mirror the foil a second time.

The finder axis is 62 mm left and 90.5 mm above the taking lens in camera coordinates. For subject distance D and extension e, use the repository's front principal plane H = 91.5 + e and the reverse-traced entrance pupil P = −9.468 mm from film. The center on the mask is 11 × (62, −90.5) / (D − P). Each gate span is multiplied by 11 × (D − H) / ((65 + e) × (D − P)). At infinity the center is zero and scale is 11/65. This is a frontoparallel subject plane, not a correction for objects at several depths.

## Parts and assembly

Surplus Shed's [negative lens search](https://www.surplusshed.com/search_lenses.php?type=NMN&diameter_to=18&diameter_from=40&focal_length_to=-12&focal_length_from=-10&sort=focal_length&sortby=+asc) and [PCX search](https://www.surplusshed.com/search_lenses.php?type=PCX&diameter_to=12&diameter_from=22&focal_length_to=23&focal_length_from=23&sort=focal_length&sortby=+asc) returned these candidates at $4.50 each during design. Recheck stock and measure samples. Diameter and focal length alone do **not** establish fit. These are additional parts, not covered by the original order budget.

| Quantity | Part | Acceptance before building |
|---:|---|---|
| 1 | L11737, Ø36 −11 mm negative meniscus; L11910 same catalog size | Check center/edge thickness, principal planes, field and rim. The STEP gauge allows Y 8.35–12.25 with a relief on the RF side. Confirm the actual edge clears the side beam; have an optical shop assess any peripheral relief. |
| 1 | L3857, Ø17 +23 mm PCX | Curved face toward cube. Assumed 4.8 center thickness, index 1.52. Measure before cutting the seat. |
| 1 | L11744, Ø20 −11 mm negative meniscus | Optical shop to center and edge a Ø3.00 core **only if** the center fits the 1.20 thick gauge and measured power matches. Confirm no wedge or field mismatch. |
| Reuse | 15.5 × 16 × 15 splitter, first-surface mirror, bezel and screws | Verify reflective diagonal, transmission and clear edges. The bezel is recessed to Y 14.6; do not use the old gasket. |
| 1 each | [Lower](output/framelines/C_shell_lower.stl) and [upper](output/framelines/C_shell_upper.stl) shells | Replace both together. One clamp moves to X −63.2, Y −11.95. Verify the keyed slot on a print. Both meshes are closed, with thin areas below 1.6 mm. |
| 1 each | [Spider](output/framelines/cut_mm/spider.dxf), [gasket](output/framelines/cut_mm/gasket.dxf) | Blackened 1.20 stock, Ø3 bore; soft opaque 1.00 foam, 0.85 seated. Inspect the 0.40 radial wall and deburr. |
| 1 per setting | [Mask DXFs](output/framelines/cut_mm) and [guide](output/framelines/cut_mm/guide.dxf) | 0.05 blackened photoetched foil, 0.15 lines; 1.50 fluorescent light-guide acrylic with aligned center hole. Total thickness 1.55 before fitting. |

1. Bench-test one card before duplicating it. Scatter light locally on the guide face behind the openings, keep the collector edge clear and blacken the port wall. Use an opaque reflective backing away from the port. Keep bonding and backing inside the slot allowance of 0.08 per face. Label the tab, not the active area. Check contrast in shade and against a bright background.
2. Fit the existing [mechanism and trim](output/order/assembly.md#optics-and-trim) using the new shell pair. Omit the old objective, PCX, auxiliary negative and PET spacer. Center the small negative in its spider and seat the two ends in the split pockets. Secure non-optical edges only after alignment. Fit the ocular against the rear lip, then the cube and upper shell. Check for tilt and play.
3. Insert the objective from the front with the side clearance toward the card. Seat the new gasket and bezel. The card drops in from above. Fit light friction shims at the slot edges if needed to retain it against the stops; keep them clear of both light paths. Check retention inverted.
4. Use a distant target and a fixed eye point. Adjust actual glass spacing for an afocal direct image and matched patch, then shim the mask until the lines are sharp without refocusing the eye. A 0.10 mm axial mask error is about 0.19 diopter at 23 mm. Check all four corners: modeled minimum spider-to-ray clearance is only 0.099 mm. A clipped or blurry corner fails this test.
5. Sight a ruled wall at infinity, approximately 1 m and the near stop. Compare each mark with the **loaded film gate** on ground glass at its actual register, including the Lomo offset. Measure deviations on every edge; revise mask geometry if the real glass distorts the field. Check intermediate settings, the whole patch stroke, and lateral eye movement. Reject any design that requires eye movement to see all four corners.

## Rebuild

Use Python 3.12, [requirements.txt](requirements.txt) and assertions. Run `python framelines.py` for the field/registration sweep, then `python build_framelines.py --cameras` for both installed models and checks. Poppler's `pdftoppm` refreshes the preview PNG when available. The optional flag writes four full STEP assemblies to local `output/framelines/cameras.zip` (ignored like the original quote ZIP). Without it the finder STEPs, cut files, drawings, prints and checks still build. Original `build.py` and `output/order` remain the production configuration.

[Verification](output/framelines/verification.json) includes the reimported head, 15,600 direct and 15,600 folded ray paths, 14,400 foil aperture probes, both installed backs at both stops, and the cam accuracy sweep with the new magnification. The sampled chief-ray shadows describe the **finder view**, not film vignetting. This is a thin-lens and mesh-clearance screen, not a wide-angle aberration, ghosting, illumination or manufacturing tolerance simulation.
