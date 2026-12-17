# TOYO / 65 · mechanically coupled bright frames

[Infinity STEP](output/framelines/live/coupled.step) · [0.472 m STEP](output/framelines/live/coupled_near.step) · [4:1 transparency test](output/framelines/live/proof.pdf) · [Checks](output/framelines/live/verification.json)

**One sliding mask, two changing frames.** The lens carriage takes the focus reading twice. The original rocker turns the rangefinder mirror. A separate slotted link on the lens pushrod lowers a light mask by 2.95 mm during the same 14 mm stroke. Nothing pushes on the mirror arm. There is no screen, battery, extra reflection or format change.

The physical finder shows **segmented marks**, not complete rectangles. Toyo has eight marks on two rows, with the four outside tips at the corners. Lomo has six: two at the top, two at the bottom and one on either side. Read the side marks for Lomo width, not the ends of the upper ticks. Colors and dashed gate outlines in the proof are comparison aids. Both patterns use daylight. A static amber tint over the six Lomo tracks could separate them further; test light loss before adding it.

## Try the motion

Print page 2 of the [proof](output/framelines/live/proof.pdf) at 100% on clear film. Check the 50 mm ruler. Cut the two black rectangles apart. Superimpose them facing the same way, flush at the bottom and sides. Hold A fixed on a light table. Slide B straight down **11.80 mm** to simulate the full stroke at four times size. The circle remains open. Watch the two patterns shrink, moving right and down by different amounts.

| Focus from film | Lens travel | Actual selector drop | Toyo projected size | Lomo projected size |
|---|---:|---:|---:|---:|
| Infinity | 0 | 0 | 20.31 × 16.08 | 16.75 × 10.49 |
| 2.271 m | 2 | 0.599 | 18.81 × 14.89 | 15.52 × 9.72 |
| 1.007 m | 5 | 1.357 | 16.89 × 13.37 | 13.93 × 8.73 |
| 0.472 m | 14 | 2.950 | 12.72 × 10.07 | 10.50 × 6.57 |

All dimensions in mm. These are continuous design targets on the mask plane, not measured film coverage. For print ejection down, slide pulling left, the Lomo film center is estimated **1.90 left and 9.85 up** looking from the back. The lens inverts both axes. See the [measurement of the manual illustration](FRAMELINES.md#lomo-offset). Confirm on the supplied spacer before phototooling. Changing the gate center requires regenerating the complete pattern and rerunning clearance checks.

## Inspect the assembly

Hide the two shell halves in the STEP. Follow `A_pushrod` to the upright and crossbar of `C_frame_drive`. That assembly travels forward with the lens, despite belonging to the finder group. Its cam blade slides in `C_frame_rail`. The closed slot drives the Ø1.50 follower pin in either direction. The selector, clip and pin move vertically; the tracks and diffuser stay still. The moving link is an exposed prototype, not a finished enclosure. Check both forward and reverse travel for binding and bending.

The scene passes through the objective, cube and eyepiece. The patch comes directly from the existing yaw mirror through the round and elongated clearances, small negative and cube. The masks sit in the side arm of the same splitter. The two patterns face each other close to the ocular focal plane. Each fixed window follows one desired mark's path. Its mate traces the same path with the cam's drop added back. As the cam descends, only their intersection lights up. Different track slopes move different edges by different amounts, unlike sliding a rigid frame.

## Bench parts

Use the [shared glass and bench limits](FRAMELINES.md#parts-and-assembly), not the card variant's shells or card. The STEP solids for the lenses are fit gauges. From the cube toward the yaw mirror:

1. [Fixed tracks](output/framelines/live/tracks.dxf): 0.18 clear stock, opaque pattern on the far face. Align the Ø3.2 RF opening with the patch. Clamp on the blank margins.
2. [Selector](output/framelines/live/selector.dxf): 0.18 clear stock, opaque pattern on the near face. Set **0.025 mm** between patterned faces using edge spacers. The long clear port extends upward from the patch at infinity. Check that the loaded plate stays flat. The CAD shows transparent windows as through openings for inspection; expose the narrow tracks photographically, do not cut them through thick sheet. Physically clear the RF ports.
3. [Daylight guide](output/framelines/live/diffuser.dxf): 1.10 light-guide stock, 0.055 behind the selector. Scatter light toward the masks, blacken the bore and keep the top edge clear. Prevent ambient light from bypassing the mask edges.
4. [Cam blade](output/framelines/live/drive.dxf): 1.50 stock, 1.55 nominal slot width. This outline is the blade only; see the STEP for the attached upright and tie. Pin center at infinity: local Y +6, Z 117. The profiles look from the mirror toward the cube, +Y right and +Z up; the origin is the RF beam at Z 90.5. Register both mask artworks in this common view before reversing a contact-print face.

**Not a fabrication release.** The nominal gap is smaller than ordinary print or molded-part tolerances. The clip bond, guide shims, mounting joints, preload and stray-light seals still need physical development. The original spring's 0.007 N modeled reserve does not qualify this mechanism. The new link takes force directly from the translating carriage. Check added focus torque and pushrod deflection, mirror return, pin backlash and plate drag before relying on the distance scale.

## Verification

Use Python 3.12 with [requirements.txt](requirements.txt). Run `python reticle.py` for the mask sweep and `python live_finder.py --cameras` to regenerate the optical and mechanical checks, artwork, proof, head STEPs and local `output/framelines/live/cameras.zip` with both cameras at both stops. Leave assertions enabled. The original quote and production CAD are separate.

The [nominal checks](output/framelines/live/verification.json) found 14 distinct illuminated intersections across 1,401 settings. The closest unrelated track pair has at least 0.152 mm separation. The largest displacement of a lit patch centroid from its designed tick midpoint is 0.153 mm, not a film-plane accuracy rating. The straight path check samples the centered Ø4 mm pupil at both stops. The field checks use a centered Ø2 mm pupil: 25,536 paths around the marks and 12,768 centroid paths between the two coatings. CAD interference checks cover both installed backs at both endpoints; the cam slot is sampled throughout.

These are geometric checks. Confirm the actual pupil and eye relief, sharpness across the field, distortion and visibility against bright subjects. Use a ruled wall and the loaded film registers at infinity, about 1 m, near focus and several intermediate settings. Compare both focus directions. The camera still occludes part of the lower-right scene.
