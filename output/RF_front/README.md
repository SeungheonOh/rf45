# Front pivot A · two arms

[Toyo](Toyo.step) · [Lomo](Lomo.step) · [Cassette at infinity](cassette.step) · [At 14 mm](cassette_near.step) · [Pickup](pickup.png) · [Rear versus front pivot](compare.mp4) · [A versus B](../RF_relay/compare.mp4)

![Lens at the top, front-pivot layout below the previous layout](compare.png)

**Prototype A first.** The gold rocker pushes on the bronze cam to the left of its fulcrum. With the mirror on the right, the mirror arm's left end needs to rise as the lens retracts. The point on the opposite side of the rocker pivot does this directly. Putting that point between the rod and pivot instead needs [B's reversing lever](../RF_relay/README.md).

## Motion

X increases toward the mirror window, Y toward the subject. Add (+13, −10.78) mm to finder coordinates to get camera coordinates. The pivot moves 21 mm forward to (+26.6, +2.22) in camera coordinates, 7 mm behind the finder front. The detachable rod center is X +57. The pickup is 8 mm wide; its roller center moves from X +55.84 to +58.58. The optics, 150 mm rangefinder base, fork holes, 192 × 35 × 40 shell and 70.80 mm infinity register are unchanged.

For lens extension e in mm, use a rocker angle of asin((e − 13)/32) about the local pivot (13.6, 13). The output roller is 20 mm from that pivot, clocked 244° from the input arm. Rotate the roller center around the mirror shaft by minus the required mirror angle, then offset this pitch path by 2.5 mm along its left normal in order of increasing extension. Mirror rotation is half the required sight-line convergence, not a fixed multiple of lens travel. It reaches 8.62522° at 14 mm.

The two visible slopes serve different purposes. The working edge angle from horizontal in the cam frame falls from 80.26° to 62.17° at infinity and from 50.91° to 8.21° at close focus versus the rear pivot. The peak slope of the opposite shoulder falls from 71.89° to 45.55°. That shoulder supports the spring and setup holes; the roller never touches it.

The actual follower pressure angle **increases** from 10.28° to 48.96° peak. The longer perpendicular arm reduces peak normal load from 0.973 to 0.479 N. The modeled peak side component rises slightly, 0.174 to 0.181 N. The previous 30° screen is not met. The front study checks positive leverage, pressure cosine, surface speed, loaded return and bearing drag instead. This is a tradeoff, not proof of smoother feel.

## Fit and assembly

Use this board, pickup, shells, cover, bridge, rocker, eccentric and cam together. The cam is unstepped and 2.8 mm thick. Fit the project Ø4 × 10 and Ø4 × 15 shafts, Ø2 × 6 follower pins, Ø2 × 8 stop, four MR74 and two MR52 bearings. The input pin starts at Z70.70 and its wheel at Z70.85. Check the actual stock fits before bonding fixed joints. Keep outer roller races and the eccentric OD free. The changed H screw is clocked 45° in the rocker. The two right fork screws are M2.5 × 6 into integral 4.9 mm metal lands; Ø2.5 in the model denotes nominal thread, not tap drill. Nominal reach is 4.55 mm. Keep the other fork inserts.

Assemble the cassette outside the shell, holding the mirror arm at infinity with the temporary pin. Seat the loaded spring and bridge, test the free rollers, then install from below and add the mirror from above. Set H with the upper shell removed at infinity: loosen the side lock, rotate the eccentric in its offset slot and relock. Use the single mirror V screw. Recheck after reseating the optics. Set close-focus preload by spring free angle, **not** by shifting the stop. The study uses 12 N·mm at close and 15 N·mm/rad rate; 2 N·mm less preload than the earlier 14 N·mm option means 7.64° less winding at the same rate. Measure both, do not assume a supplied spring meets them. For board removal, extend to close focus, remove both M2 pickup screws and withdraw the rod forward before unscrewing the M65.

## Checks and limits

- [STEP review](review.json): two backs, 1,401 reflected-ray positions per back. Peak nominal discrepancy below 0.022 arcsecond is numerical agreement, not accuracy in hardware. The checks cover 36 insert gauges and 38 screw approaches across the combined camera variants. Cartridge insertion, mirror lift, setup pin and H/V tools are checked at the modeled positions.
- [Moving fits](motion.json): 0–14 mm in 1 mm steps plus unloaded park at 14.35. Minimum sampled operating gaps: cam to input cap 0.861, cam to fulcrum 0.948, rod to fork 0.350, rod to rocker 0.200, stop 0.215 mm. These are nominal, not tolerance extrema or a continuous solid sweep.
- [Tolerance and load results](accuracy.json) · [Travel table](motion.csv): 2,916 calibrated cases × 1,401 stations per preload. At 12 N·mm the conditional f/4 defocus diameter is 0.04035 mm with matched pickup or 0.04348 mm including ±0.008 mm residual, below 0.050 mm. A 69 GPa beam approximation adds 3.23 µm peak cam flex to the error budget. Local deformation, alignment, friction and actual spring torque need physical validation.
- Test slow reversals at both ends and several intermediate targets, especially near the high pressure angle. Verify no roller lift, skidding, backlash or binding with the camera in different orientations. Recheck the loaded film plane and infinity on both backs, the M65 seats, front rotation and light sealing. **Not an order release.**

From the repository root run `python reverse_fit.py --front`, `python reverse_review.py review --front`, `python reverse_review.py sweep --front`, `python reverse_accuracy.py --front`, `python reverse_preview.py --front`. Comparisons read the saved rear and crossed studies.
