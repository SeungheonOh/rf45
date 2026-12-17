# Single left spring · curved cam trial

**The return is stronger, but this is not a focusing upgrade.** The single spring on the left narrowly reaches 10 gram-force at the rod under the modeled adverse conditions. It also pulls hard enough to increase connector flex and the difference between the two focusing directions. Leave the current camera alone pending a physical return and repeatability test.

[Trial assembly](curved_pin_trial.step) · [Orange arm](cam_2mm.step) · [Cover](cover.step) · [Force and focus](comparison.json) · [Clearances](clearance.json) · [Original pin trial](../README.md)

![At infinity, viewed from below with the service cover removed](infinity.png)

![At 14 mm extension](close.png)

The free-looking post at the top of these views is fixed in the omitted cover. The other is in the orange arm, not in the rocker. One [LE 014A 03 M](https://www.lily-bearing.com/products/le-014a-03-m/) spans these posts. No extra spring, bearings or changes to the working contour, rocker, pivots or rectangular 6.20 mm strip. The moving post at infinity goes from (71, 10) to (14.25, 6.25), and the cover post from (51, 3.75) to (38, −11.50) in finder-local XY, mm. Hide C_trial_cover in STEP to see the mechanism from below. The coil in STEP is a clearance envelope.

## What changed

| Modeled result | Pivot-side spring | Left spring |
|---|---:|---:|
| Peak return pressure angle | 60.37° | 60.37° |
| High friction, anchors varied: minimum return | 1.50 gf | 11.89 gf |
| High friction, anchors and linkage varied: minimum return | 1.17 gf | 10.15 gf |
| Same screen: required peak push at infinity | 1.21 N | 5.91 N |
| Same screen: peak spring tension | 2.53 N | 4.82 N |
| Same screen: detached park equivalent, not usable focus | 0.70 gf | 7.78 gf |
| Moderate friction, nominal linkage: connector deflection difference on reversal | 14.7 µm | 71.5 µm |

The longer moment arm increases torque. It cannot change the contact normal. The 10 gf goal applies only to 0–14 mm, with the weakest point at 14 mm. The screen samples every 0.01 mm through detached park (14.49 mm), with ±5% spring force, 16 combinations of ±0.20 mm on both post coordinates, journal friction 0.10, 1 N·mm extra mirror drag and adverse 2.25 / 0.36 N·mm gravity moments. The combined screen adds 192 calibrated combinations of relative pivot and pin-vector errors up to ±0.10 mm. It evaluates normals on the nominal curved face, not local burrs, binding or dynamic breakaway. Required spring length 26.76–32.40 mm; the assumed 33.655 mm length and 4.893 N load limits leave little room for stretching it during installation. The assumed ±5% is not a supplier guarantee. Verify load, eye orientation and end capture on real hardware.

## Focus risk

Both rigid assemblies reproduce the same 1,401-point ideal curve. The 35-solid STEP reimported, and the selected clearance checks passed at 58 nominal positions. The nearest coil/eye-to-shell gap is 0.589 mm. Both contacts close throughout. This does not check tolerance stacks by solid collision or establish repeatability under spring force.

Predicted peak f/4 defocus blur, µm, with 10 µm remaining contact error. Limit **50 µm**. Each row uses the same assumed sliding coefficient at both contacts.

| Friction | Original reversal screen | Left reversal screen | Original loaded midpoint | Left loaded midpoint |
|---|---:|---:|---:|---:|
| 0.10 | 47.5 | 49.0 | 47.7 | 54.2 |
| 0.20 | 47.9 | 54.4 | 47.7 | 55.9 |
| 0.40 | 48.7 | 83.5 | 50.6 | 64.5 |

- **Reversal screen:** prior three-point calibration with 0.01 mm shim steps, plus the full direction-dependent blade and connector difference. It treats static bending as compensated.
- **Loaded midpoint:** first-order estimate including the spring's own bending moment at its new hole, the opposing follower force and connector compliance. Set the infinity zero halfway between approach directions, then select shims to minimize the larger equivalent-extension error over both directions at 7 and 14 mm. This also catches position-dependent bending that a constant zero cannot remove.
- The two methods are separate, not additive. Both use nominal gravity-neutral deflections, the same geometry error cases, ±0.037 mm input drift, 0.060 mm lens and register allowance, and the original observer and mirror allowances. Neither is a measured result or a coupled nonlinear simulation of every force and geometry error. The force test does not certify the focus test. Check the patch from both directions against ground glass at the film plane.

Run `python left_spring.py` and `python left_check.py` in the CAD environment after the parent pin-cam selection exists. Only the trial outputs in this directory are generated.
