"""Independent curved, sliding-pin drive. All dimensions use the finder frame."""
from dataclasses import dataclass
from itertools import product
from types import SimpleNamespace
import json

import numpy as np

from angle_study import contact_state, end, factors, frictions, post_offsets, spring_action, xy
from mechanism import CFG, OUT, cam_hook, drive, foot_hook, mirror, motion, pivot, spring, travel
from sheet_check import phase

folder = OUT/'checks'/'pin_cam'
pin_radius = drive.roller_pin/2
extensions = np.linspace(0,end,1450)
profile = np.linspace(-.90,14.70,313)
face_width = 6.25
nose_length = 1.20
pad_x,pad_width = drive.tab_x,CFG.pickup.rail_width
site = 42.75-.75j
old_posts = mirror+foot_hook,mirror+cam_hook
gravity = (2.25,.36)


@dataclass(frozen=True)
class Geometry:
    tip: complex
    pickup: complex = site
    input_radius: float = pin_radius
    close_weight: float = 1.

    @property
    def direct_input(self):
        return self.input_radius!=pin_radius

    @property
    def reach(self):
        return abs(self.pickup-pivot)

    def path(self,extension):
        target = motion(extension)
        turn = phase(pivot-1j*self.pickup.imag,self.reach,extension)
        rise = self.pickup.imag+extension-pivot.imag
        lateral = np.sqrt(self.reach**2-rise**2)
        follower = pivot+(self.tip-pivot)*np.exp(1j*turn)
        velocity = 1j*(follower-pivot)/lateral
        relative = velocity-1j*(follower-mirror)*target.slope
        normal = -1j*relative/abs(relative)
        point = follower-pin_radius*normal
        direction = relative*np.exp(-1j*target.theta)/abs(relative)
        pitch = (follower-mirror)*np.exp(-1j*target.theta)
        flank = (point-mirror)*np.exp(-1j*target.theta)
        outside = flank+1j*face_width*direction
        return SimpleNamespace(**locals())

    def state(self,extension):
        data = self.path(extension)
        result = contact_state(pivot,data.target.theta,data.normal,data.follower,data.point,
                               self.reach,data.lateral,data.rise)
        result['side'] = data.rise+self.input_radius
        np.testing.assert_allclose(result['velocity'],data.target.slope,atol=1e-11)
        assert result['slip'].min()>0
        return result

    def rim(self):
        data = self.path(profile)
        angle = np.linspace(0,np.pi,121)
        nose = data.flank[0]+data.direction[0]*(.5j*face_width*(1+np.cos(angle))-nose_length*np.sin(angle))
        return np.r_[data.outside[::-1],nose,data.flank]


def balance(action,arms,sign,weights=gravity,scale=None):
    torque,tension,_ = action
    lever,effective,length = arms
    if scale is None:
        scale = 1-sign*.05
    drag = drive.friction_Nmm+weights[0]+.10*drive.shaft/2*scale*tension
    normal = (scale*torque-sign*drag)/lever
    return normal,(normal*effective-sign*weights[1])/length


def anchor_screen(geometry):
    state = geometry.state(np.array([0.,end]))
    returning = factors(state,.40,1)
    pushing = factors(state,.20,-1)
    options = []
    for fixed_x,fixed_y,mobile_x,mobile_y in product((51.,51.5,52.),(3.75,4.,4.25),
                                                      (69.5,70.,70.5,71.),(9.,9.5,10.,10.5,11.,11.5)):
        base,hook = complex(fixed_x,fixed_y),complex(mobile_x,mobile_y)
        actions = [spring_action(state['turn'],base+first,hook+second) for first,second in post_offsets()]
        if any(span.min()<=spring.free or span.max()>=spring.max_length or
               1.05*force.max()>=spring.max_load for _,force,span in actions):
            continue
        reserve = min(balance(action,returning,1)[1].min() for action in actions)
        effort = max(balance(action,pushing,-1)[1].max() for action in actions)
        if reserve>=.010:
            options.append((effort,base,hook,reserve))
    if options:
        effort,base,hook,reserve = min(options,key=lambda item:item[0])
        return dict(fixed=xy(base),moving=xy(hook),accepted=len(options),push_N=effort,return_N=reserve)


def loads(geometry,base,hook):
    state = geometry.state(extensions)
    actions = [spring_action(state['turn'],base+left,hook+right) for left,right in post_offsets()]
    result = {}
    for coefficient in frictions:
        returning = factors(state,coefficient,1)
        pushing = factors(state,coefficient,-1)
        attempts = [balance(action,pushing,-1) for action in actions]
        result[str(coefficient)] = dict(
            return_N=min(balance(action,returning,1)[1].min() for action in actions),
            push_N=max(force.max() for _,force in attempts),pin_N=max(load.max() for load,_ in attempts))
    return dict(friction=result,spring_min_mm=min(span.min() for _,_,span in actions),
                spring_max_mm=max(span.max() for _,_,span in actions),
                spring_max_N=1.05*max(force.max() for _,force,_ in actions))


def screen(geometry):
    state = geometry.state(extensions)
    data = geometry.path(extensions)
    wall = min((mirror+geometry.rim()*np.exp(1j*motion(end).theta)).imag)+13.6
    reserve = min((data.follower.imag+13.6)-2.65)
    pad = pad_width/2-max(abs(pivot.real+data.lateral-pad_x))
    in_focus = extensions<=travel
    lever = min(state['lever'][in_focus])
    return dict(pin=xy(geometry.tip),input=xy(geometry.pickup),reach_mm=abs(geometry.tip-mirror),
                min_lever_mm=lever,peak_arcsec_per_10um=np.degrees(.01/lever)*3600,
                push_angle_deg=max(state['forward'][in_focus]),return_angle_deg=max(state['reverse'][in_focus]),
                return_at_park_deg=state['reverse'][-1],rear_cam_mm=wall,rear_rocker_mm=reserve,
                pad_center_reserve_mm=pad,anchors=anchor_screen(geometry))


def study():
    original = Geometry(motion(0).roller,motion(0).pickup)
    rows = [screen(Geometry(complex(-shift,.95+.23*(shift-9)))) for shift in range(8,17)]
    passing = [row for row in rows if row['anchors'] and min(row['rear_cam_mm'],row['rear_rocker_mm'])>.65
               and row['return_at_park_deg']<62 and row['pad_center_reserve_mm']>.75]
    chosen = max(passing,key=lambda row:row['min_lever_mm'])
    geometry = Geometry(complex(*chosen['pin']))
    base,hook = [complex(*chosen['anchors'][key]) for key in ('fixed','moving')]
    effort = loads(geometry,base,hook)
    assert effort['friction']['0.4']['return_N']>=.010
    assert spring.free<effort['spring_min_mm']<effort['spring_max_mm']<spring.max_length
    assert effort['spring_max_N']<spring.max_load
    return dict(original_pin_conversion=screen(original),longer=rows,selected=chosen,
                spring=effort,original_posts_on_selected=loads(geometry,*old_posts),
                gravity_guard_Nmm=gravity)


def selected():
    row = json.loads((folder/'selection.json').read_text())['selected']
    return Geometry(complex(*row['pin'])),complex(*row['anchors']['fixed']),complex(*row['anchors']['moving'])


if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    (folder/'selection.json').write_text(json.dumps(study(),indent=2,allow_nan=False)+'\n')
