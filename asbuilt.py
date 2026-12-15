"""Cam refit after measuring the fixed metal centres and selected rolling surfaces."""
import argparse
import csv
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import cadquery as cq
import numpy as np

from audit import first_contact
from mechanism import drive, mirror, pivot, motion, outline, travel, cam_stations
from quote import ORDER, BLANKS, smooth_cam
from pins import pins


def reference():
    output = drive.output_arm*np.exp(1j*np.radians(drive.output_lead_deg))
    return {"pivot_x_from_spindle":pivot.real-mirror.real,"pivot_y_from_spindle":pivot.imag-mirror.imag,
            "tip_y_from_spindle_inf":drive.input_y+drive.roller-mirror.imag,
            "pivot_to_input":drive.input_arm,"output_x":output.real,"output_y":output.imag,
            "input_radius_loaded":drive.roller,"output_radius_loaded":drive.roller,
            "spindle_od":pins["C_spindle"].reference_od}


def refit(measured, target):
    nominal = reference()
    for key,value in nominal.items():
        if not np.isfinite(measured[key]) or abs(measured[key]-value)>.05:
            raise ValueError(f"Review full layout, not just cam: {key}")
    if not pins["C_spindle"].min_od<=measured["spindle_od"]<=pins["C_spindle"].diameter:
        raise ValueError("Spindle outside 4 h7")
    output = complex(measured["output_x"],measured["output_y"])
    geom = SimpleNamespace(pivot_x=mirror.real+measured["pivot_x_from_spindle"],
                           pivot_y=mirror.imag+measured["pivot_y_from_spindle"],
                           input_y=mirror.imag+measured["tip_y_from_spindle_inf"]-measured["input_radius_loaded"],
                           input_arm=measured["pivot_to_input"],output_arm=abs(output),
                           output_lead_deg=np.degrees(np.angle(output)),roller=measured["output_radius_loaded"])
    solution = partial(motion,geometry=geom)
    cam,error = smooth_cam(solution)
    stock = cq.importers.importStep(str(BLANKS/"C_profile_cam_stock.step")).val()
    assert cam.isValid() and len(cam.Solids())==1 and cam.cut(stock).Volume()<1e-6
    boundary = outline(solution)
    segments = np.column_stack([boundary,np.roll(boundary,-1)])
    state = solution(np.linspace(0,travel,1401))
    angles = np.array([first_contact(lever,segments,geom.roller) for lever in state.lever])
    residual = max(abs(angles-state.theta)/state.slope)
    assert residual < .0001 and min(np.diff(angles))>0
    assert min(state.slope*state.arm)>.14 and max(np.degrees(state.pressure))<22
    assert max(abs(state.pickup.real-drive.tab_x))<drive.tab_width/2-1
    target.mkdir(parents=True,exist_ok=False)
    cq.exporters.export(cam,str(target/"measured_cam.step"))
    with (target/"measured_flank.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["extension_mm","contact_x_mm","contact_y_mm"])
        for ext,point in zip(cam_stations(),solution(cam_stations()).contact):
            writer.writerow([ext,point.real,point.imag])
    print(f"CAD only: spline deviation {error:.3g} mm; polygon equivalent {residual:.6g} mm. Verify installed trace and complete sweep.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measurements",type=Path,nargs="?")
    parser.add_argument("--target",type=Path)
    args = parser.parse_args()
    if args.measurements is None:
        with (ORDER/"cam_setup.csv").open("w",newline="") as stream:
            writer = csv.writer(stream,lineterminator="\n")
            writer.writerow(["feature","nominal_mm","measured_mm"])
            for feature,dimension in reference().items():
                writer.writerow([feature,dimension,""])
    elif args.target is None:
        parser.error("Specify --target with a new directory; never replace the master")
    else:
        with args.measurements.open(newline="") as stream:
            values = {row["feature"]:float(row["measured_mm"]) for row in csv.DictReader(stream)}
        refit(values,args.target)
