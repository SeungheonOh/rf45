"""Monotone contact and folded pickup, in finder coordinates."""
import json

import numpy as np
from scipy.optimize import brentq

import audit
import finder
import mounting
from accuracy import bend_width, top_face
from angle_parts import rotate
from angle_study import xy
from body import axial, block, pin
from build import assembly
from fabricate import sheet, single_step
from hook_arm import DirectTrial, hole_radius
from left_check import calibrated_states, evaluate, hook_insertion
from left_spring import cover_hole
from linkage import extrude, roller_bend
from mechanism import drive, head_shift, lens, mirror, mount, travel
from pin_accuracy import focus, recover
from pin_cam import Geometry, extensions, folder, profile, selected
from pin_parts import clearances
from render import render
from straight_loads import compliance

directory = folder/'short_arm'
width = 4.90
nose_depth = 1.20
cam_hole = 15.55+7.35j


def horizontal_exit():
    def layout(abscissa):
        return Geometry(complex(abscissa,.12),input_radius=3.50,close_weight=1.20)

    root = brentq(lambda value:layout(value).path(profile[-1]).direction.imag,-6.,-1.)
    result = layout(root)
    direction = result.path(profile).direction
    assert direction.real.min()>0 and direction.imag.min()>-1e-12 and abs(direction[-1].imag)<1e-12
    return result


geometry = horizontal_exit()


def tangent_arm(layout,hook):
    path = layout.path(profile)
    entry,exit_axis = path.direction[[0,-1]]
    outside = path.flank+1j*width*path.direction
    tip,throat = path.flank[[0,-1]]
    shoulder = outside[-1]
    heel = throat+(-27-throat.real)*exit_axis/exit_axis.real
    neck = heel+1j*width*exit_axis
    radius = 4.60
    base,turn = radius*np.exp(-2.55j),radius*np.exp(1.27j)
    contour = [
        ("profile",(profile,path.flank)),
        ("line",[throat,heel]),
        ("curve",[heel,heel+10*exit_axis,base-4j*base/radius,base]),
        ("arc",[base,-1j*radius,turn]),
        ("curve",[turn,turn+5j*turn/radius,neck+12*exit_axis,neck]),
        ("line",[neck,shoulder]),
        ("offset",[outside[::-1],-exit_axis,-entry]),
        ("nose",[tip+.5j*width*entry,1j*entry,width/2,nose_depth])]
    blank = extrude(contour,77.05,79.05).translate((mirror.real,mirror.imag,0))
    return blank.cut(pin(mirror,76,80,2.075),pin(hook,76,80,hole_radius))


class ShortTrial(DirectTrial):
    arm_shape = staticmethod(tangent_arm)
    fixture = mounting.PickupLayout(levels=(55,65),bottom=49.5,angle=63.5,start=10,end=90)

    @staticmethod
    def pickup_slot():
        return block(39.8,48.2,17,21,72.75,75.95)

    def __init__(self):
        super().__init__((cover_hole,cam_hole),geometry)


def section():
    return finder.housing(ShortTrial.pickup_slot()).intersect(block(-45,93,-16,21,70,90.5)).clean()


def contour_metrics(layout):
    path = layout.path(profile)
    state = layout.state(extensions[extensions<=travel])
    return dict(follower_mm=xy(layout.tip),reach_mm=abs(layout.tip-mirror),
                tangent_deg=np.angle(path.direction[-1],deg=True),
                crest_to_exit_mm=path.flank.imag.max()-path.flank.imag[-1],
                peak_forward_deg=max(state['forward']),peak_reverse_deg=max(state['reverse']),
                ideal_normal_allowance_um=focus(layout)['normal_budget_um'])


def check_shape(turn):
    parts = audit.read_parts(directory/'curved_pin_trial.step')
    return check_contour(parts,geometry,turn)


def check_contour(parts,geometry,turn):
    blade = parts['C_mirror_arm']
    face = top_face(blade)
    assert len(face.innerWires())==2
    stations = np.linspace(profile[0],profile[-1],15601)
    path = geometry.path(stations)
    check = bend_width(face,mirror,path.flank,path.direction,width)
    curves = [edge._geomAdaptor() for edge in face.outerWire().Edges()]
    working, = [curve for curve in curves if np.allclose(
        [curve.FirstParameter(),curve.LastParameter()],profile[[0,-1]])]
    edge_points = np.array([complex(point.X(),point.Y()) for point in map(working.Value,stations)])
    span = min((edge for edge in face.outerWire().Edges() if edge.geomType()=='LINE'),
               key=lambda edge:edge.Center().y)
    assert span.BoundingBox().ylen<1e-6 and abs(span.Center().y-edge_points[-1].imag)<1e-6
    assert min(np.diff(edge_points.real))>0 and min(np.diff(edge_points.imag))>=0
    check.update(profile_stations=len(stations),drop_mm=max(edge_points.imag)-edge_points.imag[-1],
                 straight_run_mm=span.Length())
    angles = [turn.min(),turn[:,extensions<=travel].max(),turn.max()]
    extremes = []
    for angle in angles:
        arm = rotate(blade,mirror,angle)
        case = arm.distance(parts['C_section'])
        washer = arm.distance(parts['C_upper_thrust_0'])
        assert min(case,washer)>.30,(angle,case,washer)
        extremes.append(dict(angle_deg=np.degrees(angle),case_mm=case,washer_mm=washer))
    return dict(offset=check,layouts=len(turn),sampled_extremes=extremes)


def pickup_set(trial,parts):
    fixture = trial.fixture
    height = (73.10+75.60-mount.strap)/2
    tip = geometry.pickup.imag+geometry.input_radius
    front = mounting.pickup(height,tip,fixture)
    board = front['A_pickup_plate'][0]
    rod = front['A_pushrod'][0]
    for name,(solid,kind,color) in front.items():
        if name!='A_pushrod':
            parts[name] = solid.translate((-head_shift.real,-head_shift.imag,0)),kind,color
        if name not in ('A_pickup_plate','A_pushrod'):
            assert all(abs(solid.intersect(part).Volume())<1e-6 for part in (board,rod)),name
    assert abs(rod.distance(board)-mounting.strip.shim-mounting.strip.spacer)<1e-6
    tools = [axial(xpos,zpos,mounting.layout.fork_front-travel,150,3.8)
             for xpos,zpos in mounting.layout.receiver_sites()]
    tool_gap = min(solid.distance(tool) for solid,_,_ in front.values() for tool in tools)
    assert tool_gap>1
    def check_lens(name,solid,kind,color):
        assert abs(solid.intersect(board).Volume())<1e-6,name
    mounting.nikkor(check_lens,lens.register)
    base = mounting.connector()
    sheet("connector_blank",mounting.connector(flat=True,fixture=fixture),directory)
    flat,allowance = mounting.pickup_blank(height,tip,fixture)
    sheet("pushrod_blank",flat,directory)
    return dict(screw_heights_mm=fixture.levels,tool_clearance_mm=tool_gap,
                bend_allowance_mm=allowance,baseline_mm_per_N=compliance(base,rod),
                revised_mm_per_N=compliance(board,rod,fixture))


def previews(trial):
    for name,extension in [('infinity',0.),('close',travel)]:
        parts = trial.pose(extension)
        visible = {key:value for key,value in parts.items() if key in
                   ('A_pushrod','C_mirror_arm','C_rocker','C_rocker_shaft','C_contact_pin',
                    'C_park_stop','C_mirror_shaft','C_first_surface','C_yaw_carrier')}
        render(visible,directory/(name+'.png'),(0,-.42,1),(35,3,77),41,(1800,720))
        if not extension:
            parts['C_trial_spring'] = trial.spring_model(trial.base,trial.hook,True),'study','spring'
            bottom = {key:value for key,value in parts.items()
                      if not key.startswith(('C_trial_cover','C_lower','C_shell_clamp','C_fork_screw'))}
            render(bottom,directory/'spring.png',(0,-.43,-1),(34,1,76),49,(1800,720))


def export():
    directory.mkdir(exist_ok=True)
    trial,case = ShortTrial(),section()
    parts = trial.pose(0)
    parts['C_section'] = case,'study','body'
    pickup = pickup_set(trial,parts)
    assembly(parts,'checks/pin_cam/short_arm/curved_pin_trial')
    for name,key in [('cam_2mm','C_mirror_arm'),('rocker_2p5mm','C_rocker'),
                     ('cover','C_trial_cover'),('pushrod','A_pushrod'),('connector','A_pickup_plate')]:
        single_step(name,parts[key][0],directory)
        if key in ('C_mirror_arm','C_rocker'):
            sheet(name,parts[key][0],directory)
    previews(trial)
    stressed = calibrated_states(geometry)
    result = dict(step=recover(directory,geometry),pickup=pickup,contour=check_shape(stressed['turn']),
                  hooks=hook_insertion(trial),nose_depth_mm=nose_depth,
                  original_exit_deg=np.angle(roller_bend(drive.blade_width)[1],deg=True),
                  longer=contour_metrics(selected()[0]),short=contour_metrics(geometry))
    result.update(clearances(trial,case))
    result['performance'] = evaluate(trial,stressed)
    result['close_calibration_weight'] = geometry.close_weight
    (directory/'checks.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    export()
