"""Read back the functional cam edge, then screen preload, flex and calibrated trim."""
import csv
import math

import numpy as np
from OCP.gp import gp_Pnt, gp_Vec
from scipy.interpolate import PchipInterpolator

import adjusted
import audit
from build import group
from mechanism import (arcmin, drive, fits, head_shift, lens, mag, mirror, motion, mount, travel)
from reverse_drive import checks, folder, pivot, stop_land, stroke, tab
from reverse_fit import floor, top
from reverse_review import read, rim
from sleeve_review import save
from trim import trim


def loads(parts):
    torques = {"mirror":0.,"rocker":0.}
    densities = {"C_profile_cam":2.7,"C_yaw_carrier":2.81,"C_first_surface":2.5,
                 "C_rocker":2.81,"C_input_eccentric":2.81}
    for name,shape in parts.items():
        kind = group(name)
        if kind not in torques:
            continue
        mass = shape.Volume()*densities.get(name,7.85)*1e-6
        anchor = mirror if kind=="mirror" else pivot
        torques[kind] += mass*9.81*abs(audit.center(parts,name)-head_shift-anchor)
    return torques


def pickup_screen(force):
    width = 6.
    thickness = mount.plate
    axis = complex(tab+head_shift.real,48.)
    reach = abs(axis)-35.
    overhang = (71.75-axis.imag)*axis/abs(axis)
    inertia = width*thickness**3/12
    twist = width*thickness**3/3*(1-.63*thickness/width)
    bending = force*((reach+overhang.imag)**3-overhang.imag**3)/(3*drive.steel_modulus*inertia)
    twisting = force*(overhang.real+1.6)**2*reach/(75000*twist)
    section = (drive.tab_width-.8)*(top-floor)
    rod_inertia = section*(top-floor)**2/12
    buckling = math.pi**2*drive.pickup_modulus*rod_inertia/(2*70)**2
    compression = force*70/(drive.pickup_modulus*section)
    return {"tab_width_proxy_mm":width,"board_bend_mm":bending,"board_twist_at_tip_mm":twisting,
            "rail_buckling_proxy_N":buckling,"straight_compression_mm":compression,
            "input_budget_left_for_elbow_and_other_drift_mm":fits.input_error-bending-twisting-compression}


def section_screen(parts,state,normal_force):
    boundary = rim(parts)
    modulus = 69000.
    moment = []
    for station in np.arange(-80.,-2.,.25):
        first,second = boundary.T
        active = (first.real<=station)!=(second.real<=station)
        left = first[active]
        line = (second-first)[active]
        heights = np.sort((left+line*(station-left.real)/line.real).imag)
        assert len(heights)==2
        width = np.ptp(heights)
        thickness = 1.35 if -56<=station<=-39 else 2.8
        for center,radius in ((-10,1.1),(-5,.65)):
            width -= 2*math.sqrt(max(0,radius**2-(station-center)**2))
        assert width>7
        inertia = thickness*width**3/12
        arm = state.contact-complex(station,np.mean(heights))
        normal = state.normal*np.exp(-1j*state.theta)
        lever = (arm*normal.conjugate()).imag
        moment.append((lever**2/inertia+normal.real**2/(thickness*width))*.25/modulus)
    deflection = np.sum(moment,axis=0)*normal_force
    return deflection


def pitch_fits(parts):
    top = max(parts["C_profile_cam"].Faces(),key=lambda item:item.Center().z)
    working, = [edge for edge in top.outerWire().Edges() if edge._geomAdaptor().FirstParameter()<-.5]
    profile = working._geomAdaptor()
    position,derivative = gp_Pnt(),gp_Vec()
    origin = audit.center(parts,"C_spindle")
    parameters = np.linspace(profile.FirstParameter(),profile.LastParameter(),12001)
    values = []
    for parameter in parameters:
        profile.D1(float(parameter),position,derivative)
        values.append((complex(position.X(),position.Y())-origin,complex(derivative.X(),derivative.Y())))
    flank,tangent = np.array(values).T
    direction = 1j*tangent/abs(tangent)
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    def pitch(delta):
        locus = flank+(radius+delta)*direction
        assert min(np.diff(abs(locus)))>0
        return PchipInterpolator(abs(locus),np.unwrap(np.angle(locus)),extrapolate=False)
    discrepancy = max(abs(flank-stroke(parameters).contact))
    assert discrepancy<.000005,discrepancy
    return pitch,discrepancy


def evaluate():
    parts = read("cassette")
    result = checks(rim(parts)[:,0])
    torques = loads(parts)
    grid = np.linspace(0,travel,1401)
    ideal = stroke(grid)
    drag = torques["mirror"]+drive.friction_Nmm
    force = (ideal.torque+drag)/ideal.arm
    flex = section_screen(parts,ideal,force)
    pitch,discrepancy = pitch_fits(parts)
    hub = audit.center(parts,"C_spindle")
    bearing = audit.center(parts,"C_fulcrum")
    center = audit.bush_axis(parts)
    neutral = (center-bearing)/abs(center-bearing)
    length = abs(center-bearing)
    secondary = (audit.center(parts,"C_output_pin")-bearing)/neutral
    boss = audit.center(parts,"C_park_stop")-bearing
    stop_radius = parts["C_park_stop"].BoundingBox().xlen/2
    horizontal = audit.front_normal(parts)
    def solve(arm,height,curve):
        axis = (np.sqrt(abs(arm)**2-height**2)+1j*height)/arm
        output = bearing-hub+secondary*axis
        angle = np.angle(output*np.exp(-1j*curve(abs(output))))
        assert np.isfinite(angle).all()
        return angle,axis
    nominal = pitch(0)
    installed = (audit.center(parts,"C_input_pin")-bearing)/neutral
    nominal_angles,_ = solve(installed,(installed*neutral).imag+grid,nominal)
    assert max(abs(nominal_angles-ideal.theta))<5e-6
    normal = fits.cam_error+fits.follower_error+2*fits.axis_excursion+max(flex)
    curves = [pitch(normal),pitch(-normal)]
    drift = fits.input_error+fits.axis_excursion
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    worst = [0.,0.]
    minimum_return,maximum_push = np.inf,0.
    stop_gap,edge_gap = np.inf,np.inf
    samples = 0
    blade = 0.
    for eccentric in (.095,.100,.105):
        for setting in np.linspace(-trim.eccentric_limit_deg,trim.eccentric_limit_deg,9):
            for clearance in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
                arm = length-eccentric*np.exp(1j*math.radians(setting))-1j*clearance/2
                blade = max(blade,abs(((arm-installed)*neutral).imag))
                for residual in (0.,-.008,.008):
                    datum = (arm*neutral).imag+residual
                    zero,_ = solve(arm,datum,nominal)
                    for sign in (-1,1):
                        height = datum+grid+sign*drift
                        for curve in curves:
                            angles,axis = solve(arm,height,curve)
                            gain = np.gradient(angles,grid)
                            torque = ideal.torque+(ideal.theta-angles)*drive.rate_Nmm_per_rad
                            rocker = torques["rocker"]/(arm*axis).real
                            minimum_return = min(minimum_return,min((torque-drag)*gain-rocker))
                            maximum_push = max(maximum_push,max((torque+drag)*gain+rocker))
                            stop_gap = min(stop_gap,min(abs(secondary*axis-boss))-stop_land-stop_radius)
                            edge_gap = min(edge_gap,drive.tab_width/2-max(abs((pivot+arm*axis).real-tab)))
                            actual = angles-zero+sign*angular
                            for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                predicted,_ = adjusted.reflection(horizontal*np.exp(1j*actual),advance,hub.imag,150.)
                                assert np.isfinite(predicted).all() and np.all(np.diff(predicted)>0)
                                image = lens.f**2*predicted/(lens.f**2+predicted*(predicted-grid))
                                miss = abs(grid-image)+fits.loaded_register_error+fits.lens_fit_error
                                blur = max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
                                index = int(residual!=0)
                                worst[index] = max(worst[index],blur)
                                samples += 1
    result["pickup_proxy"] = pickup_screen(maximum_push)
    result["loaded"] = {"gravity_bounds_Nmm":torques,"worst_normal_load_N":max(force),
        "min_return_N":minimum_return,"max_push_N":maximum_push,
        "peak_cam_beam_estimate_mm":max(flex),"peak_cam_beam_equivalent_extension_mm":max(flex/(ideal.slope*ideal.arm)),
        "STEP_flank_error_mm":discrepancy,"normal_budget_including_flex_mm":normal,
        "nominal_spline_error_arcsec":max(abs(nominal_angles-ideal.theta))*60/arcmin,
        "min_stop_gap_mm":stop_gap,"min_rod_edge_mm":edge_gap,
        "largest_trim_datum_change_mm":blade,"calibrated_cases":samples,"positions_per_case":len(grid),
        "matched_conditional_f4_mm":worst[0],"residual_conditional_f4_mm":worst[1]}
    print(result["loaded"],result["pickup_proxy"])
    assert max(worst)<lens.blur_limit and minimum_return>.03 and edge_gap>1 and stop_gap>.1
    save("accuracy.json",result,folder)
    original = motion(grid)
    with (folder/"motion.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow("extension_mm mirror_deg rocker_deg input_camera_x input_camera_y output_camera_x output_camera_y old_effective_mm new_effective_mm pressure_deg normal_N cam_flex_proxy_mm".split())
        for row in zip(grid,np.degrees(nominal_angles),np.degrees(ideal.phi),
                       (ideal.pickup+head_shift).real,(ideal.pickup+head_shift).imag,
                       (ideal.roller+head_shift).real,(ideal.roller+head_shift).imag,
                       original.arm,ideal.arm,np.degrees(ideal.pressure),force,flex):
            writer.writerow([round(value,9) for value in row])


if __name__=="__main__":
    evaluate()
