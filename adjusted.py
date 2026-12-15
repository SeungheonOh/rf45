"""Installed adjustments: solve exported cam contacts and the 3-D reflected chief ray."""
import csv
import json
import math

import numpy as np

from audit import bush_axis, center, edges, first_contact, front_normal, read_parts
from mechanism import OUT, arcmin, drive, error_terms, lens, motion, rf, travel, worst_defocus
from trim import compliance, trim


def reflection(horizontal,advance,position,base):
    wall,post,lands = compliance()
    motion_at_lands = (advance-trim.preload)*lands/(wall+post)
    tilt = math.atan((motion_at_lands[1]-motion_at_lands[0])/np.ptp(trim.land_z))
    shift = np.interp(rf.axis_z,trim.land_z,motion_at_lands)
    normal = horizontal*math.cos(tilt)
    lateral = 1-2*normal.real**2
    forward = -2*normal.real*normal.imag
    vertical = -2*normal.real*math.sin(tilt)
    assert min(forward)>0 and np.allclose(lateral**2+forward**2+vertical**2,1)
    intercept = shift/horizontal.real
    inverse = -lateral/((base+intercept)*forward)
    reduced = inverse/(1+(position-lens.front_H_at_infinity-lens.f)*inverse)
    extension = 2*lens.f**2*reduced/(1+np.sqrt(1-(2*lens.f*reduced)**2))
    return extension,np.arcsin(vertical)/arcmin


def evaluate():
    parts = read_parts("camera_infinity.step")
    loads = json.loads((OUT/"validation.json").read_text())
    pivot = center(parts,"C_fulcrum")
    spindle = center(parts,"C_spindle")
    base = spindle.real-center(parts,"C_cube").real
    bush = bush_axis(parts)
    inward = (pivot-bush)/abs(pivot-bush)
    neutral = np.angle(inward)
    eccentricity = (center(parts,"C_input_pin")-bush)/inward
    assert abs(eccentricity-trim.eccentricity)<1e-6
    output = (center(parts,"C_output_roller")-pivot)/inward
    rod = parts["A_pushrod"].BoundingBox()
    bearing = parts["C_input_roller"].BoundingBox().ylen/2
    radius = parts["C_output_roller"].BoundingBox().ylen/2
    stop = center(parts,"C_park_stop")-pivot
    stop_radius = parts["C_park_stop"].BoundingBox().ylen/2
    rim = edges(parts)
    face = front_normal(parts)
    grid = np.linspace(0,travel,1401)
    ideal = motion(grid)
    allowance = sum(error_terms(ideal,0.).values())
    rows = []
    limit = trim.eccentric_limit_deg
    for gap in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
        corrected = math.degrees(math.asin(math.sin(neutral)+gap/2*math.cos(neutral)/eccentricity.real)-neutral)
        for setting in [*np.linspace(-limit,limit,9),corrected]:
            arm = -abs(pivot-bush)+eccentricity*np.exp(1j*math.radians(setting))-1j*gap/2
            datum = pivot.imag+(arm*inward).imag+bearing-rod.ymin
            for mode,offset in [("matched_pickup",datum),("pickup_residual",datum+.008),
                                ("pickup_residual",datum-.008),("yaw_only",0.)]:
                height = rod.ymin+offset+grid-bearing-pivot.imag
                direction = (-np.sqrt(abs(arm)**2-height**2)+1j*height)/arm
                pickup = pivot+direction*arm
                follower = pivot+direction*output
                angles = np.array([first_contact(point-spindle,rim,radius) for point in follower])
                gain = np.gradient(angles,grid)
                torque = drive.preload_Nmm+drive.rate_Nmm_per_rad*(ideal.theta[-1]-angles)
                drag = drive.friction_Nmm+loads["cam_gravity_bound_Nmm"]
                rocker_load = loads["rocker_gravity_bound_Nmm"]/(pivot.real-pickup.real)
                push = (torque+drag)*gain+rocker_load
                returned = (torque-drag)*gain-rocker_load
                assert max(push)<.35 and min(returned)>.03
                park_gap = min((stop/direction).imag-3.15-stop_radius)
                side_gap = min(min(pickup.real-rod.xmin),min(rod.xmax-pickup.real))
                assert min(gain)>0 and park_gap>.18 and side_gap>1
                assert np.allclose(pickup.imag+ bearing,rod.ymin+offset+grid)
                actual = angles-angles[0]
                for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                    predicted,vertical = reflection(face*np.exp(1j*actual),advance,spindle.imag,base)
                    error = predicted-grid
                    assert min(np.diff(predicted))>0
                    worst = worst_defocus(grid,allowance+abs(error))
                    if mode!="yaw_only":
                        assert worst<lens.blur_limit
                    rows.append(dict(mode=mode,diameter_gap_mm=gap,cap_deg=setting,V_from_touch_mm=advance,
                                     pickup_shift_mm=offset,unmatched_mm=offset-datum,coarse_yaw_arcmin=-angles[0]/arcmin,
                                     max_push_N=max(push),min_return_N=min(returned),
                                     min_gain_deg_per_mm=np.degrees(min(gain)),max_gain_deg_per_mm=np.degrees(max(gain)),
                                     max_gain_error_percent=max(abs(gain/ideal.slope-1))*100,
                                     near_angle_deg=np.degrees(actual[-1]),near_error_mm=error[-1],
                                     max_abs_error_mm=max(abs(error)),vertical_inf_arcmin=vertical[0],
                                     vertical_change_arcmin=max(abs(vertical-vertical[0])),park_gap_mm=park_gap,
                                     rod_edge_mm=side_gap,conditional_f4_mm=worst,inside_budget=worst<=lens.blur_limit))
    return rows,ideal


def main():
    rows,state = evaluate()
    folder = OUT/"order"
    with (folder/"adjusted_sweep.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key:round(float(value),9) if isinstance(value,(float,np.floating)) else value
                             for key,value in row.items()})
    report = {"source":"camera_infinity.step, shared mechanism. Check both endpoint audits for identity.",
              "scope":"Sampled rigid cam and 3D reflected ray. Uses nominal beam response and f/4 allocations. Not evidence of physical accuracy.",
              "loads":"Actual cam gain and spring phase; nominal friction and gravity bounds from validation.json.",
              "peak_push_N":max(row["max_push_N"] for row in rows),
              "minimum_return_N":min(row["min_return_N"] for row in rows),
              "stations_per_case":len(state.ext),"all_monotonic":True,
              "ideal_gain_deg_per_mm_infinity_near":list(np.degrees(state.slope[[0,-1]]))}
    for mode in ("matched_pickup","pickup_residual","yaw_only"):
        selection = [row for row in rows if row["mode"]==mode]
        report[mode] = {"cases":len(selection),"over_budget":sum(not row["inside_budget"] for row in selection),
                        "min_park_gap_mm":min(row["park_gap_mm"] for row in selection),
                        **{key:max(row[key] for row in selection) for key in
                           ("max_abs_error_mm","conditional_f4_mm","max_gain_error_percent","vertical_change_arcmin")}}
    print(report)
    (folder/"adjusted_sweep.json").write_text(json.dumps(report,indent=2,default=float)+"\n")


if __name__=="__main__":
    main()
