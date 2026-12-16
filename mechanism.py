from pathlib import Path
from types import SimpleNamespace
import csv
import json
import math

import numpy as np
from scipy.optimize import brentq
from pins import pins

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
CFG = json.loads((ROOT / "design.json").read_text(), object_hook=lambda entries: SimpleNamespace(**entries))
lens, back, mount, rf, drive = CFG.taking, CFG.back, CFG.mount, CFG.finder, CFG.drive
fits = CFG.fits
cassette = CFG.cassette
cam_hook = complex(*cassette.spring_cam)
setup_hole = complex(*cassette.setup)
fixed_bore = fits.shaft_seat
lomo = CFG.lomo
lomo_seat = back.film_depth+lomo.film_shift
head_shift = complex(back.left_edge+96,lomo_seat-lomo.depth-rf.rear)
mirror_film_y = rf.mirror_y+head_shift.imag
travel = lens.travel
mirror = complex(rf.base / 2, rf.mirror_y)
pivot = complex(drive.pivot_x, drive.pivot_y)
flange_y = lens.register - mount.plate - mount.collapsed - mount.flange_thickness
neck_y = flange_y - mount.strap
cube_x, cube_y, cube_z = rf.splitter_xyz
reduction = 1 - 1 / rf.splitter_index
eye_plane = rf.mirror_y - cube_y/2 - rf.eye_gap
eye_y = eye_plane - rf.eye_thickness/2 + rf.eye_H_offset
aux_start = -mirror.real + cube_x/2 + rf.aux_gap
aux_x = aux_start + rf.aux_thickness/2 + rf.aux_H_offset
main_vertex = rf.mirror_y + rf.main_seat_center + rf.main_seat_R + rf.main_relief
main_y = (main_vertex + rf.mirror_y + rf.main_front)/2 + rf.main_H_offset
direct_gap = main_y-eye_y-cube_y*reduction
folded_gap = aux_x+mirror.real+rf.mirror_y-eye_y-(cube_x+cube_y)*reduction/2
ideal_mag = -rf.negative / rf.positive
corners = math.hypot(back.frame_width, back.frame_height) / 2
arcmin = math.pi / 10800


def view_path(distance):
    height = 1 - distance/rf.negative
    slope = -1/rf.negative - height/rf.positive
    gain = 1/(height + rf.eye_relief*slope)
    return {"reduced_spacing_mm":distance, "additional_reduced_spacing_for_afocal_mm":
            rf.positive + rf.negative - distance, "gain":gain,
            "divergence_at_pupil_dioptres":1000*slope*gain}


direct_path = view_path(direct_gap)
folded_path = view_path(folded_gap)
mag = min(ideal_mag,folded_path["gain"])


def field_at(station,aperture):
    distance = min(station,main_y)-eye_y - reduction*np.clip(station-mirror.imag+cube_y/2,0,cube_y)
    scale = direct_path["gain"]
    fraction = 1-(direct_gap-max(distance,0))/rf.negative
    if distance<0:
        fraction -= distance*(-1/rf.negative-fraction/rf.positive)
    margin = aperture - rf.pupil_diameter/2 * scale * fraction
    lever = scale*(rf.eye_relief + distance - max(distance,0)*rf.eye_relief/rf.positive) + max(0,station-main_y)
    return 2*math.degrees(math.atan(margin/lever))


def subject(ext):
    if ext == 0:
        return math.inf
    return lens.front_H_at_infinity + ext + lens.f + lens.f**2 / ext


def extension(distance):
    if math.isinf(distance):
        return 0.0
    return brentq(lambda ext: subject(ext) - distance, 1e-9, travel + 1e-7)


def motion(ext, geometry=drive):
    delta = lens.front_H_at_infinity + lens.f - mirror_film_y
    denom = lens.f**2 + ext * (delta + ext)
    theta = 0.5 * np.arctan2(rf.base * ext, denom)
    slope = 0.5 * rf.base * (lens.f**2 - ext**2) / (denom**2 + (rf.base * ext)**2)
    origin = complex(geometry.pivot_x, geometry.pivot_y)
    phi = np.arcsin((origin.imag - geometry.input_y - ext) / geometry.input_arm)
    axis = np.exp(1j * phi)
    pickup = origin - geometry.input_arm * axis
    output_axis = axis*np.exp(1j*np.radians(geometry.output_lead_deg))
    roller = origin + geometry.output_arm * output_axis
    velocity = -1j * geometry.output_arm * output_axis / (geometry.input_arm * np.cos(phi))
    lever = roller - mirror
    tangent = velocity - 1j * slope * lever
    normal = -1j * tangent / np.abs(tangent)
    pitch = lever * np.exp(-1j * theta)
    contact = (lever - geometry.roller * normal) * np.exp(-1j * theta)
    arm = -np.imag(np.conj(normal) * lever)
    pressure = np.arccos(np.clip(np.real(normal * np.conj(velocity)) / np.abs(velocity), -1, 1))
    close_angle = .5 * np.arctan2(rf.base * travel, lens.f**2 + travel * (delta + travel))
    torque = drive.preload_Nmm + drive.rate_Nmm_per_rad * (close_angle - theta)
    load = (torque + drive.friction_Nmm) / arm
    force = (torque + drive.friction_Nmm) * slope
    return SimpleNamespace(**locals())


def sweep_curve(start,handle,control,end,segments):
    along = np.arange(1,segments+1)/segments
    backtrack = 1-along
    return (backtrack**3*start+3*along*backtrack**2*handle+
            3*along**2*backtrack*control+along**3*end)


def cam_stations(infinity_overrun=drive.overrun):
    limits = [-infinity_overrun,0,travel,travel+drive.overrun]
    samples = [np.linspace(start,end,math.ceil((end-start)/.04),endpoint=False)
               for start,end in zip(limits,limits[1:])]
    return np.concatenate([*samples,[limits[-1]]])


def outline(solution=motion):
    profile = solution(cam_stations()).contact
    boss = 5.6*np.exp(1j*np.radians(np.linspace(192,393,94)))
    crown = -24.7+17.85j
    toe = (profile[-1]-profile[-2])/abs(profile[-1]-profile[-2])
    heel = (profile[1]-profile[0])/abs(profile[1]-profile[0])
    return np.concatenate((profile,
        sweep_curve(profile[-1],profile[-1]+7*toe+.12j,boss[0]*(1-1.5j),boss[0],64),
        boss[1:],
        sweep_curve(boss[-1],boss[-1]*(1+1.65j),-9+17.85j,crown,72),
        sweep_curve(crown,-28.5+17.85j,profile[0]-1.6*heel,profile[0],48)[:-1]))


def park_pin():
    state = motion(travel+drive.park_extra)
    xpos = -4.
    radius = pins["C_park_stop"].reference_od/2
    ypos = pivot.imag + (xpos-pivot.real)*np.tan(state.phi) + (3.15+radius)/np.cos(state.phi)
    return complex(xpos,ypos)


def clearance(roller, outline_points):
    segments = np.roll(outline_points, -1) - outline_points
    relative = roller - outline_points
    along = np.clip(np.real(relative / segments), 0, 1)
    return np.min(np.abs(relative - along * segments)) - drive.roller


def ray_radius(plane, ext, stop=16):
    ratio = plane / (lens.pupil_at_infinity + ext)
    return corners * (1 - ratio) + lens.pupil_f4_diameter * 2 / stop * ratio


def csv_file(name, header, values):
    with (OUT / name).open("w", newline="") as stream:
        table = csv.writer(stream,lineterminator="\n")
        table.writerow(header.split())
        for row in values:
            table.writerow([round(float(value), 9) for value in row])


def track(ext):
    state = motion(ext)
    return [ext, subject(ext), subject(ext) - lens.front_H_at_infinity - ext,
            lens.register + ext, np.degrees(state.theta), np.degrees(state.phi),
            state.pickup.real, state.pickup.imag, state.roller.real, state.roller.imag,
            state.contact.real, state.contact.imag, np.degrees(state.pressure),
            state.arm, state.load, state.force]


def error_terms(state,polygon):
    sensitivity = state.slope*state.arm
    return {"eye":fits.observer_arcmin*arcmin/(2*mag*state.slope),
            "loaded_register":fits.loaded_register_error,
            "pickup_including_bending":fits.input_error,
            "profile_and_roller_normal":(fits.cam_error+fits.follower_error)/sensitivity,
            "rocker_axis":(1+abs(state.velocity))*fits.axis_excursion/sensitivity,
            "mirror_axis":fits.axis_excursion/sensitivity,
            "mirror_zero_and_play":fits.mirror_arcmin*arcmin/state.slope,
            "lens_curve_fit":fits.lens_fit_error,"polygon":polygon}


def worst_defocus(grid,budget):
    worst = 0.
    for shift in (-budget,budget):
        ideal_increment = lens.f**2 * grid / (lens.f**2-grid*shift)
        miss = grid+shift-ideal_increment
        blur = abs(miss)*lens.pupil_f4_diameter/(lens.pupil_at_infinity+ideal_increment)
        worst = max(worst,max(blur))
    return worst


def verify():
    OUT.mkdir(exist_ok=True)
    grid = np.linspace(0, travel, 1401)
    state = motion(grid)
    extended = motion(np.linspace(-drive.overrun, travel+drive.overrun, 2001))
    points = outline()
    tangent = np.gradient(extended.pitch)
    curvature = np.gradient(np.unwrap(np.angle(tangent))) / np.abs(tangent)
    radius = 1 / max(abs(curvature))
    residual = np.array([clearance(center, points) for center in state.pitch])
    sensitivity = state.slope * state.arm
    fitted = []
    for index in range(0, len(grid), 5):
        lever = state.lever[index]
        ideal = state.theta[index]
        actual = brentq(lambda angle: clearance(lever * np.exp(-1j * angle), points), ideal-.0005, ideal+.0005)
        fitted.append(abs(actual - ideal) / state.slope[index])
    assert max(curvature)*drive.roller < 1 and min(state.arm) > 0 and min(state.slope) > 0
    assert 0 < drive.park_extra < drive.overrun
    assert max(abs(clearance(center,points)) for center in extended.pitch) < .00025
    assert max(abs(residual)) < .00025 and max(fitted) < .001
    assert np.max(np.degrees(state.pressure)) < 30
    assert np.max(abs(state.pickup.real - drive.tab_x)) < drive.tab_width / 2 - 1
    assert np.max(abs(state.pickup.imag - grid - drive.input_y)) < 1e-9
    check = np.array([np.arctan2(rf.base, subject(ext) - mirror_film_y) for ext in grid])
    assert np.max(abs(check - 2 * state.theta)) < 1e-12
    assert rf.eye_gap>0 and rf.aux_gap>0 and direct_gap>0 and folded_gap>0
    assert abs(view_path(rf.positive+rf.negative)["gain"]-ideal_mag)<1e-10
    header = "extension_mm target_from_film_mm target_from_H_mm register_mm mirror_delta_deg rocker_deg input_x input_y roller_x roller_y cam_x_local cam_y_local pressure_deg moment_arm_mm roller_N input_N"
    csv_file("motion.csv", header, (track(ext) for ext in np.linspace(0, travel, 281)))
    distances = [math.inf, 20000, 10000, 5000, 3000, 2000, 1500, 1000, 750, 600, 500]
    csv_file("calibration.csv", header, [track(extension(dist)) for dist in distances if dist > subject(travel)] + [track(travel)])
    csv_file("cam_boundary.csv", "x_mm y_mm", [(point.real, point.imag) for point in points])
    csv_file("cam_profile.csv", "extension_mm mirror_deg pitch_x pitch_y corrected_x corrected_y",
             [(ext, np.degrees(motion(ext).theta), motion(ext).pitch.real, motion(ext).pitch.imag,
               motion(ext).contact.real, motion(ext).contact.imag)
              for ext in cam_stations()])
    errors = error_terms(state,max(fitted))
    budget = sum(errors.values())
    worst_blur = worst_defocus(grid,budget)
    tab_inertia = drive.tab_width * mount.plate**3 / 12
    deflection = max(state.force) * 55**3 / (3 * drive.steel_modulus * tab_inertia)
    assert 0 < fits.axis_excursion <= .002
    assert fits.bearing_id == drive.roller_pin == pins["C_input_pin"].diameter == 2
    assert drive.shaft == pins["C_spindle"].diameter == 4 and drive.roller == 2.5
    eye_err = errors["eye"]
    assert worst_blur < lens.blur_limit and deflection < fits.input_error
    csv_file("baseline.csv", "base_mm effective_mm eye_1arcmin_inf_mm eye_1arcmin_near_mm near_mirror_deg",
             [(base,base*mag,arcmin*lens.f**2/(base*mag),
               arcmin*((lens.f**2+travel*(lens.front_H_at_infinity+lens.f-mirror_film_y+travel))**2+
               (base*travel)**2)/(mag*base*(lens.f**2-travel**2)),
               np.degrees(.5*np.arctan2(base,subject(travel)-mirror_film_y))) for base in (75,100,120,150,180)])
    clearances = {}
    for label, plane, diameter in (("box",neck_y,mount.throat),("strap",neck_y,66.5),
                                   ("flange",flange_y,mount.flange_ID),
                                   ("fixed",flange_y+mount.flange_thickness,mount.fixed_ID)):
        clearances[label] = diameter/2 - ray_radius(plane,travel)
    bore = min(mount.skirt_ID,mount.fixed_ID,mount.moving_ID)
    assert min(clearances.values()) > .5 and bore > lens.rear_cell_diameter+1
    main_clear = min(cube_x,cube_z)/2 - .25
    full_angle = field_at(rf.mirror_y+cube_y/2,main_clear)
    result = {
        "near_target_from_film_mm": subject(travel), "near_mirror_deg": np.degrees(state.theta[-1]),
        "optical_status":"Owner reports sharp physical optics. STEP positions preserved; midpoint thin-lens proxies are not a measurement of this stack.",
        "afocal_reduced_spacing_mm":rf.positive+rf.negative,"afocal_gain":ideal_mag,
        "direct_proxy":direct_path,"folded_proxy":folded_path,
        "budget_assumed_gain":mag,"effective_base_for_budget_mm": mag*rf.base,
        "main_H_local_y":main_y,"aux_H_local_x":aux_x,"eye_H_local_y":eye_y,
        "cube_full_pupil_paraxial_field_estimate_deg": full_angle,
        "pressure_max_deg": np.degrees(max(state.pressure)), "min_pitch_curvature_radius_mm": radius,
        "concave_min_radius_mm":radius+drive.roller, "park_pin_xy":[park_pin().real,park_pin().imag],
        "min_torque_arm_mm": min(state.arm), "max_normal_load_N": max(state.load),
        "min_return_force_N": min((state.torque-drive.friction_Nmm)*state.slope),
        "max_pickup_force_N": max(state.force), "plate_bend_55mm_mm": deflection,
        "min_contact_gain_mm_per_mm": min(sensitivity), "max_contact_gap_abs_mm": max(abs(residual)),
        "max_inverted_cam_error_mm": max(fitted), "eye_error_inf_mm": eye_err[0],
        "worst_allocations_mm": {key:np.max(value) for key,value in errors.items()},
        "worst_sum_at_same_position_mm": max(budget),
        "loaded_axis_excursion_required_mm":fits.axis_excursion, "shaft_seat_reference_mm":fixed_bore,
        "combined_normal_budget_mm":max((2+abs(state.velocity))*fits.axis_excursion+fits.cam_error+fits.follower_error),
        "old_rocker_free_radial_equivalent_mm":max(.015*(1+abs(state.velocity))/sensitivity),
        "predicted_f4_defocus_mm_if_allocations_met": worst_blur,
        "f16_margins_mm": clearances, "rear_radial_gap_mm": (bore-lens.rear_cell_diameter)/2
    }
    report = json.dumps(result, indent=2, default=float)
    (OUT/"calculations.json").write_text(report+"\n")
    print(report)


if __name__ == "__main__":
    verify()
