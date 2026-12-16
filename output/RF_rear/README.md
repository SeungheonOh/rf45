# Rear pivot · comparison reference

[Toyo STEP](Toyo.step) · [Lomo STEP](Lomo.step) · [Drive at infinity](cassette.step) · [At close focus](cassette_near.step) · [Crossed arm versus rear cam](compare.mp4)

This is the previous two-arm arrangement. The 2.8 mm cam is full thickness and runs behind the forward pickup, without the crossed version's underside pocket. In camera coordinates the rocker pivot is at (+21, −18.78) and the pickup center is X +64. The input arm is 46 mm; the 14.4 mm output is clocked 100° from it. The spring keeps the rollers loaded as the lens extends.

The low maximum follower pressure angle (10.28°) does not mean low cam force. The effective arm falls to 17.62 mm, and peak normal force reaches 0.973 N in the gravity screen. At a 12 N·mm close preload the conditional f/4 blur is 0.04703 mm, including ±0.008 mm residual pickup setting. This is not a measured result.

[Accuracy](accuracy.json) · [Motion](motion.json) · [Case and hardware checks](review.json) · [Station data](motion.csv). Retain this folder as a matched reference, not a production order. Two right-hand fork screws enter the metal cover instead of inserts. Check actual spring torque, clearances and the purchased flange before machining. Do not mix with the other studies.

Rebuild from the project root with the project Python environment, in order: `python reverse_fit.py --rear`, `python reverse_review.py review --rear`, `python reverse_review.py sweep --rear`, `python reverse_accuracy.py --rear`, `python reverse_preview.py --rear`.
