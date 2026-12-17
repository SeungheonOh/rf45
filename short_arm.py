"""Short tangent cam with a solid direct-input rocker. Finder-local fit study."""
import json

import numpy as np

import audit
import finder
from accuracy import bend_width, top_face
from angle_parts import rotate
from angle_study import xy
from body import block, pin
from build import assembly
from fabricate import single_step
from hook_arm import DirectTrial, hole_radius
from left_check import calibrated_states, evaluate, hook_insertion
from left_spring import cam_hole, cover_hole
from linkage import extrude, roller_bend
from mechanism import drive, mirror, travel
from pin_accuracy import focus, recover
from pin_cam import Geometry, extensions, folder, profile, selected
from pin_parts import clearances
from render import render

directory = folder/'short_arm'
geometry = Geometry(-4.60+.25j,input_radius=3.50)
width = 5.75
nose_depth = 1.20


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
    blade = parts['C_mirror_arm']
    face = top_face(blade)
    assert len(face.innerWires())==2
    path = geometry.path(np.linspace(profile[0],profile[-1],1561))
    check = bend_width(face,mirror,path.flank,path.direction,width)
    angles = [turn.min(),turn[:,extensions<=travel].max(),turn.max()]
    extremes = []
    for angle in angles:
        arm = rotate(blade,mirror,angle)
        case = arm.distance(parts['C_section'])
        washer = arm.distance(parts['C_upper_thrust_0'])
        assert min(case,washer)>.30,(angle,case,washer)
        extremes.append(dict(angle_deg=np.degrees(angle),case_mm=case,washer_mm=washer))
    return dict(offset=check,layouts=len(turn),sampled_extremes=extremes)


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
    assembly(parts,'checks/pin_cam/short_arm/curved_pin_trial')
    for name,key in [('cam_2mm','C_mirror_arm'),('rocker_2p5mm','C_rocker'),
                     ('cover','C_trial_cover'),('pushrod','A_pushrod')]:
        single_step(name,parts[key][0],directory)
    previews(trial)
    stressed = calibrated_states(geometry)
    result = dict(step=recover(directory,geometry),contour=check_shape(stressed['turn']),
                  hooks=hook_insertion(trial),nose_depth_mm=nose_depth,
                  original_exit_deg=np.angle(roller_bend(drive.blade_width)[1],deg=True),
                  longer=contour_metrics(selected()[0]),short=contour_metrics(geometry))
    result.update(clearances(trial,case))
    result['performance'] = evaluate(trial,stressed)
    (directory/'checks.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    export()
