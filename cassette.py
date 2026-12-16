"""Metal finder support and loaded torsion spring. Coordinates in the finder frame."""
import math

import cadquery as cq
import fasteners
import numpy as np
from scipy.optimize import brentq

from body import BUY, METAL, block, pin, ring, rounded, vertical_holes
from mechanism import cam_hook, cassette, drive, fits, mirror, pivot, setup_hole, motion, travel
from pins import pins

posts = [complex(*point) for point in cassette.posts]
foot_hook = complex(*cassette.spring_foot)
axes = (pivot,mirror)
deck = 72.5+cassette.spacer
roof = deck+cassette.bridge
foot_z = 70.5+cassette.lower_lip
upper_z = roof-cassette.upper_lip-cassette.upper_reserve-2
outline = [(35,18),(35,1),(53,-1),(62,-9.5),(79,-9.5),
           (85,-3),(85,10.5),(62,10.5),(46,18)]


def bridge(bottom,top,outline=outline):
    plate = cq.Workplane("XY",origin=(0,0,bottom)).polyline(outline).close().extrude(top-bottom).val()
    return rounded(plate,"|Z",2.7)


def pocket(outline=outline,posts=posts,lift=0):
    rim = cq.Workplane("XY",origin=(0,0,72)).polyline(outline).close().offset2D(.5)
    space = rim.extrude(roof+lift+.45-72).val()
    return space.fuse(*[pin(point,72,70.5+cassette.bolt+.65,2.6) for point in posts])


def seats(cover,axes=axes,posts=posts):
    cover = vertical_holes(cover,axes,70,73,cassette.shoulder_id/2)
    cover = vertical_holes(cover,axes,foot_z,73,fits.bearing_seat/2)
    cover = vertical_holes(cover,posts,70,73,1.12)
    for point in posts:
        cover = cover.cut(cq.Solid.makeCone(2.10,1.10,1,(point.real,point.imag,70.5)))
    return cover.cut(pin(mirror+foot_hook,70,73,.65),pin(mirror+setup_hole,70,73,1.10))


def supports(add,axes=axes,posts=posts,outline=outline,lift=0):
    plate = vertical_holes(bridge(deck,roof+lift,outline),axes,deck-1,roof+lift+1,cassette.shoulder_id/2)
    plate = vertical_holes(plate,axes,deck-1,roof-cassette.upper_lip,cassette.upper_seat/2)
    if lift:
        plate = vertical_holes(plate,[mirror],deck-1,roof+lift-cassette.upper_lip,cassette.upper_seat/2)
    plate = vertical_holes(plate,posts,deck-1,roof+lift+1,1)
    add("C_bearing_bridge",plate,METAL,"metal")
    for index,point in enumerate(posts):
        add(f"C_bridge_spacer_{index}",ring(point,72.5,deck,2,1.05),BUY,"brass")
        screw = fasteners.countersunk(2,cassette.bolt,2.1)
        add(f"C_bridge_screw_{index}",screw.translate((point.real,point.imag,70.5)),BUY,"hardware")


def lock_screw():
    start = drive.shaft/2-.003
    end = start+cassette.lock_length
    height = cassette.lock_height
    screw = cq.Solid.makeCylinder(.8,cassette.lock_length,(0,start,height),(0,1,0))
    key = cq.Workplane("XZ",origin=(0,end+.1,height)).polygon(6,1.4/math.sqrt(3)).extrude(1.6)
    return screw.cut(key.val())


bottom_leg,top_leg,bend = 72.88,75.52,.75


def winding(theta,radius):
    start = np.angle(foot_hook)-math.acos(radius/abs(foot_hook))
    end = np.angle(cam_hook)+theta+math.acos(radius/abs(cam_hook))
    swept = start-end+math.tau*(drive.spring_turns+1)
    legs = sum(math.sqrt(abs(anchor)**2-radius**2) for anchor in (foot_hook,cam_hook))
    length = legs+math.hypot(radius*swept,top_leg-bottom_leg)
    return start,swept,legs,length


def coil(theta):
    length = winding(0,drive.spring_mean/2)[-1]
    radius = brentq(lambda trial:winding(theta,trial)[-1]-length,3,5)
    return (radius,*winding(theta,radius))


def spring_path(theta,upper_tip=77.5):
    radius,start,swept,_,_ = coil(theta)
    def point(center,height):
        return cq.Vector(center.real,center.imag,height)
    def leg(anchor,tangent,height,sign,tip):
        axis = (tangent-anchor)/abs(tangent-anchor)
        corner = anchor+bend*axis
        first = point(anchor,tip)
        second = point(anchor,height+sign*bend)
        mid = point(anchor+axis*bend*(1-2**-.5),height+sign*bend*(1-2**-.5))
        last = point(corner,height)
        return [cq.Edge.makeLine(first,second),cq.Edge.makeThreePointArc(second,mid,last),
                cq.Edge.makeLine(last,point(tangent,height))]
    stations = np.linspace(0,1,257)
    centers = radius*np.exp(1j*(start-swept*stations))
    samples = [point(center,bottom_leg+fraction*(top_leg-bottom_leg))
               for center,fraction in zip(centers,stations)]
    helix = []
    for index in range(0,len(samples)-1,16):
        tangents = [point(-1j*centers[step]*swept,0 if step in (0,len(samples)-1) else top_leg-bottom_leg)
                    for step in (index,index+16)]
        helix.append(cq.Edge.makeSpline(samples[index:index+17],tangents=tangents))
    lower = leg(foot_hook,centers[0],bottom_leg,-1,71.1)
    upper = leg(cam_hook*np.exp(1j*theta),centers[-1],top_leg,1,upper_tip)
    return cq.Wire.assembleEdges([*lower,*helix,*reversed(upper)])


def return_spring(theta,upper_tip=77.5):
    path = spring_path(theta,upper_tip)
    circle = cq.Wire.makeCircle(drive.spring_wire/2,(foot_hook.real,foot_hook.imag,71.1),(0,0,1))
    wire = cq.Solid.sweep(circle,[],path,True,True)
    return wire.translate((mirror.real,mirror.imag,0))


def retention_screen():
    state = motion(np.linspace(0,travel+drive.park_extra,1436))
    winding_data = np.array([coil(angle) for angle in state.theta])
    radii,_,angles,legs,lengths = winding_data.T
    turns = angles/math.tau
    assert np.ptp(lengths)<1e-7
    wire = drive.spring_wire
    mean = 2*radii[0]
    effective = turns[0]+legs[0]/(3*math.pi*mean)
    rate = drive.steel_modulus*wire**4/(64*mean*effective)
    face_gap = min(bottom_leg-72.5,75.9-top_leg)-wire/2
    pitch = (top_leg-bottom_leg)/max(turns)
    coil_gap = pitch/math.hypot(1,pitch/(math.pi*mean))-wire
    bearing_gap = min(radii)-3.5-wire/2
    assert min(face_gap,coil_gap)>.015 and bearing_gap>.10
    torque = max(state.torque)+drive.friction_Nmm
    pin_load = max(state.load)
    output = pins["C_output_pin"].min_od
    spindle = pins["C_spindle"].min_od
    def shear(moment,diameter,engagement):
        return moment/(math.pi*diameter*engagement*diameter/2)
    shaft_shear = shear(torque,spindle,2.8)
    arm_shear = shear(pin_load*drive.output_arm,spindle,2.5)
    pin_bending = 32*pin_load*1.65/(math.pi*output**3)
    pin_bond = shear(pin_load*drive.roller,output,1.8)
    post_gap = cassette.bolt+.05-2-cassette.spacer-cassette.bridge
    assert .5<=post_gap<=1.35 and foot_z+2<73.1 and upper_z>78.7
    assert abs(setup_hole-cam_hook)>3
    return {
        "scope":"Static service-load screen, not a strength rating or proof of cured retention.",
        "positions_including_park":len(state.ext),
        "bridge_screw_nominal_projection_mm":post_gap,
        "lower_outer_ring_shoulder_radial_mm":(7-cassette.shoulder_id)/2,
        "upper_outer_ring_od_engagement_mm":upper_z+2-deck,
        "upper_shoulder_reserve_mm":cassette.upper_reserve,
        "mirror_set_screw_nominal_recess_mm":8-3.994/2-cassette.lock_length,
        "spring_installed_turns_inf":turns[0],"spring_installed_turns_park":turns[-1],
        "spring_body_mean_OD_range_mm":[2*min(radii),2*max(radii)],
        "spring_min_ideal_helix_gap_mm":coil_gap,"spring_nominal_face_gap_mm":face_gap,
        "spring_min_radial_reserve_to_MR74_mm":bearing_gap,
        "spring_leg_corrected_estimate_Nmm_rad":rate,
        "spring_windup_target_at_inf_deg":math.degrees(state.torque[0]/drive.rate_Nmm_per_rad),
        "spring_target_torque_inf_Nmm":state.torque[0],"spring_target_torque_close_Nmm":drive.preload_Nmm,
        "peak_cam_design_moment_Nmm":torque,"peak_output_N":pin_load,
        "output_pin_bending_MPa":pin_bending,"cam_joint_mean_torsion_MPa":shaft_shear,
        "rocker_joint_mean_torsion_MPa":arm_shear,
        "output_inner_ring_mean_torsion_if_stalled_MPa":pin_bond,
        "setup_pin_tangential_force_N":torque/abs(setup_hole),
        "full_area_assumption":"Minimum reference diameter and stated engaged lengths. No allowance for gaps in wetting, peel, fatigue, shock or contamination."
    }
