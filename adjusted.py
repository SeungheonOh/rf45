"""Installed adjustments: solve exported cam contacts and the 3-D reflected chief ray."""
import csv
import json
import math

import cadquery as cq
import numpy as np
from OCP.gp import gp_Pnt, gp_Vec
from scipy.interpolate import PchipInterpolator

from audit import bush_axis, center, edges, first_contact, front_normal, read_parts
from mechanism import OUT, arcmin, drive, error_terms, fits, lens, mag, motion, rf, travel, worst_defocus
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


def machining_screen(parts):
    folder = OUT/"order"/"03_finished_geometry"
    def load(name):
        return cq.importers.importStep(str(folder/(name+".step"))).val()
    def holes(shape,diameter):
        return {complex(round(edge.arcCenter().x,8),round(edge.arcCenter().y,8))
                for edge in shape.Edges() if edge.geomType()=="CIRCLE" and abs(2*edge.radius()-diameter)<1e-6}
    def axis(shape,diameter):
        point, = holes(shape,diameter)
        return point
    rocker = load("C_rocker")
    bush = load("C_input_eccentric")
    offset = axis(bush,fits.pin_seat)-axis(bush,trim.eccentric_shank)
    long_arm = axis(rocker,trim.eccentric_seat)-axis(rocker,fits.shaft_seat)
    short_arm = axis(rocker,fits.pin_seat)-axis(rocker,fits.shaft_seat)
    left,right = sorted(holes(load("C_flush_service_cover"),fits.bearing_seat),key=lambda point:point.real)
    spindle = center(parts,"C_spindle")
    baseline = (spindle-center(parts,"C_cube")).real
    pivot = spindle+left-right
    neutral = (center(parts,"C_input_pin")-pivot)/(long_arm+offset)
    assert abs(abs(neutral)-1)<1e-7 and abs(pivot-center(parts,"C_fulcrum"))<1e-6
    cam = load("C_profile_cam")
    origin = axis(cam,fits.shaft_seat)
    top = max(cam.Faces(),key=lambda face:face.Center().z)
    working,*blends = sorted(top.outerWire().Edges(),key=lambda edge:edge.Length())
    flank = working._geomAdaptor()
    position,gradient = gp_Pnt(),gp_Vec()
    samples = []
    for parameter in np.linspace(flank.FirstParameter(),flank.LastParameter(),30001):
        flank.D1(float(parameter),position,gradient)
        samples.append((complex(position.X(),position.Y())-origin,complex(gradient.X(),gradient.Y())))
    profile,tangent = np.array(samples).T
    normal = -1j*tangent/abs(tangent)
    def pitch(delta):
        locus = profile+(radius+delta)*normal
        assert np.all(np.diff(abs(locus))<0)
        return PchipInterpolator(abs(locus)[::-1],np.unwrap(np.angle(locus))[::-1],extrapolate=False)
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    tip = parts["A_pushrod"].BoundingBox().ymin-parts["C_input_roller"].BoundingBox().ylen/2
    nominal = pitch(0)
    def contact(arm,height,curve):
        heading = (-np.sqrt(abs(arm)**2-height**2)+1j*height)/arm
        follower = left-right+short_arm*heading
        return np.angle(follower)-curve(abs(follower))
    grid = np.linspace(0,travel,14001)
    angle = contact(long_arm+offset,tip-pivot.imag+grid,nominal)
    discrepancy = max(abs(angle-motion(grid).theta))/arcmin*60
    assert np.all(np.diff(angle)>0) and discrepancy<.01
    margins = {}
    for label,extension in (("infinity",0),("near",travel),("park",travel+drive.park_extra)):
        site = motion(extension).pitch+origin
        wheel = cq.Vertex.makeVertex(site.real,site.imag,top.Center().z)
        assert abs(working.distance(wheel)-radius)<1e-6
        margins[label] = min(edge.distance(wheel) for edge in blends)-radius
        assert margins[label]>0
    radial = fits.cam_error+fits.follower_error+2*fits.axis_excursion
    curves = (pitch(-radial),pitch(radial))
    drift = fits.input_error+fits.axis_excursion
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    face = front_normal(parts)
    def blur(actual,stroke,advance):
        implied,_ = reflection(face*np.exp(1j*actual),advance,spindle.imag,baseline)
        assert np.isfinite(implied).all() and min(np.diff(implied))>0
        image = lens.f**2*implied/(lens.f**2+implied*(implied-stroke))
        miss = abs(stroke-image)+fits.loaded_register_error+fits.lens_fit_error
        return max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
    screen = grid[::10]
    worst = [0.,0.]
    for eccentric in (.095,offset.real,.105):
        for cap in np.linspace(-trim.eccentric_limit_deg,trim.eccentric_limit_deg,9):
            for clearance in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
                arm = long_arm+eccentric*np.exp(1j*math.radians(cap))-1j*clearance/2
                for residual in (0.,-.008,.008):
                    height = (arm*neutral).imag+residual
                    zero = contact(arm,height,nominal)
                    for sign in (-1,1):
                        for curve in curves:
                            actual = contact(arm,height+screen+sign*drift,curve)-zero+sign*angular
                            for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                index = int(residual!=0)
                                worst[index] = max(worst[index],blur(actual,screen,advance))
    assert max(worst)<lens.blur_limit,worst
    return {"source":"Finished STEP: smooth cam, cover, rocker, eccentric; assembled rollers and spindle.",
            "scope":"Sampled post-calibration errors. Register and lens-fit allowances applied at film, not as rod travel. Not as-built proof.",
            "nominal_stations":len(grid),"max_mirror_error_arcsec":discrepancy,
            "nearest_adjacent_blend_nominal_gap_mm":margins,
            "trim_stations_per_case":len(screen),"normal_error_mm":radial,"input_drift_mm":drift,
            "matched_f4_mm":worst[0],"residual_f4_mm":worst[1],"remaining_blur_mm":lens.blur_limit-max(worst)}


def evaluate(parts=None,loads=None):
    if parts is None:
        parts = read_parts("camera_infinity.step")
    if loads is None:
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
    return rows,ideal,machining_screen(parts)


def summary(rows,state,machining,source,loads):
    report = {"finished_geometry":machining,
              "source":source,
              "scope":"Sampled rigid cam and 3D reflected ray. Uses nominal beam response and f/4 allocations. Not evidence of physical accuracy.",
              "loads":loads,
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
    return report


def main():
    rows,state,machining = evaluate()
    folder = OUT/"order"
    with (folder/"adjusted_sweep.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key:round(float(value),9) if isinstance(value,(float,np.floating)) else value
                             for key,value in row.items()})
    report = summary(rows,state,machining,
                     "camera_infinity.step, shared mechanism. Check both endpoint audits for identity.",
                     "Actual cam gain and spring phase; nominal friction and gravity bounds from validation.json.")
    print(report)
    (folder/"adjusted_sweep.json").write_text(json.dumps(report,indent=2,default=float)+"\n")


if __name__=="__main__":
    main()
