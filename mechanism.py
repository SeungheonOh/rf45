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
foot_hook = complex(*cassette.spring_foot)
spring = drive.spring
setup_hole = complex(*cassette.setup)
fixed_bore = fits.shaft_seat
lomo = CFG.lomo
lomo_seat = back.film_depth+lomo.film_shift
head_shift = complex(back.left_edge+96,lomo_seat-lomo.depth-rf.rear)
mirror_film_y = rf.mirror_y+head_shift.imag
travel = lens.travel
mirror = complex(rf.base / 2, rf.mirror_y)
mirror_center_z = rf.axis_z+rf.mirror_center_rise
mirror_top = mirror_center_z+rf.mirror_height/2
pivot = complex(drive.pivot_x, drive.pivot_y)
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


roller_origin = complex(*drive.roller_origin)
output = (roller_origin-pivot)*np.exp(1j*np.arcsin((pivot.imag-drive.input_y)/drive.input_arm))


def return_load(theta):
    anchor = cam_hook*np.exp(1j*theta)
    pull = foot_hook-anchor
    spacing = np.abs(pull)
    length = spacing+pins["C_spring_cam_pin"].reference_od
    tension = spring.initial+spring.rate*(length-spring.free)
    moment_arm = (anchor.conjugate()*pull).imag/spacing
    return SimpleNamespace(anchor=anchor,length=length,tension=tension,arm=moment_arm,torque=tension*moment_arm)


def motion(ext):
    delta = lens.front_H_at_infinity + lens.f - mirror_film_y
    denom = lens.f**2 + ext * (delta + ext)
    theta = 0.5 * np.arctan2(rf.base * ext, denom)
    slope = 0.5 * rf.base * (lens.f**2 - ext**2) / (denom**2 + (rf.base * ext)**2)
    phi = np.arcsin((drive.input_y+ext-pivot.imag)/drive.input_arm)
    rate = 1/(drive.input_arm*np.cos(phi))
    axis = np.exp(1j*phi)
    pickup = pivot+drive.input_arm*axis
    roller = pivot+output*axis
    velocity = 1j*output*axis*rate
    lever = roller-mirror
    tangent = velocity-1j*slope*lever
    normal = -1j*tangent/abs(tangent)
    pitch = lever*np.exp(-1j*theta)
    contact = (lever-drive.roller*normal)*np.exp(-1j*theta)
    arm = (normal*lever.conjugate()).imag
    pressure = np.arccos(np.clip((normal*velocity.conjugate()).real/abs(velocity),-1,1))
    torque = return_load(theta).torque
    load = (torque + drive.friction_Nmm) / arm
    force = (torque + drive.friction_Nmm) * slope
    return SimpleNamespace(**locals())


def cam_stations(step=.04):
    limits = [-drive.infinity_overrun,0,travel,travel+drive.overrun]
    samples = [np.linspace(start,end,math.ceil(round((end-start)/step,10)),endpoint=False)
               for start,end in zip(limits,limits[1:])]
    return np.concatenate([*samples,[limits[-1]]])


def ray_radius(plane, ext, stop=16):
    ratio = plane / (lens.pupil_at_infinity + ext)
    return corners * (1 - ratio) + lens.pupil_f4_diameter * 2 / stop * ratio


def csv_file(name, header, values):
    with (OUT / name).open("w", newline="") as stream:
        table = csv.writer(stream,lineterminator="\n")
        table.writerow(header.split())
        for row in values:
            table.writerow([round(float(value), 9) for value in row])
