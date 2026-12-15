import csv
import math
import sys
import numpy as np
from scipy.optimize import least_squares
from mechanism import lens


def fit(rows):
    samples = [(float(row["target_from_film_mm"]),float(row["extension_mm"])) for row in rows]
    samples = [(distance,ext) for distance,ext in samples if math.isfinite(distance) and ext>0]
    if len(set(distance for distance,_ in samples)) < 4:
        raise ValueError("Need at least four distinct finite film-to-chart distances, after zeroing infinity.")
    distance, measured = np.array(samples).T

    def errors(values):
        focal, principal = values
        delta = distance-principal-focal
        denominator = delta+np.sqrt(np.maximum(delta**2-4*focal**2,0))
        return 2*focal**2/denominator-measured

    result = least_squares(errors,[lens.f,lens.front_H_at_infinity],bounds=([55,40],[75,140]))
    focal, principal = result.x
    if not result.success or min(distance) <= principal+3*focal:
        raise ValueError("Check the measurements, units and subject datum.")
    print(f"Suggested taking.f = {focal:.6f}, front_H_at_infinity = {principal:.6f}")
    for target,delta in zip(distance,errors(result.x)):
        print(f"{target:10.2f} mm   residual {delta:+.5f} mm")
    if max(abs(errors(result.x))) > .020 or result.active_mask.any():
        raise ValueError("Outside the curve allocation or fitted bounds; do not cut this cam.")
    print("Check held-out distances and reversal error before updating design.json.")


if __name__ == "__main__":
    with open(sys.argv[1],newline="") as stream:
        fit(csv.DictReader(stream))
