"""CAD for the standalone spring-return pin cam, in finder coordinates."""
import json

import cadquery as cq
import numpy as np

import angle_parts
import cassette
import finder
import mounting
from body import block, pin, ring
from build import assembly
from fabricate import single_step
from linkage import tangent_link
from mechanism import head_shift, mirror, motion, mount, pivot, setup_hole, travel
from pin_cam import end, face_width, folder, nose_length, pin_radius, profile, selected, spring_action
from pins import pins
from render import render
from trim import mirror_stage


def rocker(geometry):
    blank = pin(pivot,73.10,75.60,4.15)
    input_end = geometry.input_radius if geometry.direct_input else 2.65
    for center,radius in [(geometry.tip,2.65),(geometry.pickup,input_end)]:
        bar = tangent_link(pivot,1.90,center,1.90,73.10,75.60)
        blank = blank.fuse(bar,pin(center,73.10,75.60,radius))
    rounded = cq.Workplane(obj=blank.clean()).edges('|Z').fillet(2).val()
    holes = [pin(pivot,72,77,2.075),pin(geometry.tip,72,77,1.075)]
    if not geometry.direct_input:
        holes.append(pin(geometry.pickup,72,77,1.075))
    return rounded.cut(*holes)


def blade(geometry,hook):
    data = geometry.path(profile)
    throat,shoulder = data.flank[-1],data.outside[-1]
    direction = data.direction[-1]
    axis = 1j*data.direction[0]
    radius = 4.60
    base,turn = radius*np.exp(-2.55j),radius*np.exp(.52j)
    crown = -7+14.35j

    def point(site):
        return cq.Vector(site.real+mirror.real,site.imag+mirror.imag,77.05)

    def curve(*sites):
        return cq.Edge.makeBezier(list(map(point,sites)))

    edges = [
        cq.Edge.makeSpline(list(map(point,data.flank)),parameters=profile.tolist()),
        curve(throat,throat+3.25*direction,-70+2.25j,-66+2.25j),
        cq.Edge.makeLine(point(-66+2.25j),point(-27+2.25j)),
        curve(-27+2.25j,-16+2.25j,base-4j*base/radius,base),
        cq.Edge.makeThreePointArc(point(base),point(-1j*radius),point(turn)),
        curve(turn,turn+4j*turn/radius,crown+6.4,crown),
        curve(crown,crown-8,-17+8.5j,-25+8.5j),
        cq.Edge.makeLine(point(-25+8.5j),point(-63+8.5j)),
        curve(-63+8.5j,-68+8.5j,shoulder+3.3*direction,shoulder),
        cq.Edge.makeSpline(list(map(point,data.outside[::-1])),parameters=(-profile[::-1]).tolist()),
        cq.Edge.makeEllipse(face_width/2,nose_length,point(data.flank[0]+axis*face_width/2),
                            xdir=(axis.real,axis.imag,0),angle1=0,angle2=180)]
    plate = cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],(0,0,2))
    return plate.cut(pin(mirror,76,80,2.075),pin(hook,76,80,1.075),pin(mirror+setup_hole,76,80,1.1))


def straight_pickup(geometry,fixture=mounting.standard_pickup):
    height = (73.10+75.60-mount.strap)/2 if geometry.direct_input else mounting.floor
    strip = mounting.pickup(height,geometry.pickup.imag+geometry.input_radius,fixture)['A_pushrod'][0]
    return strip.translate((-head_shift.real,-head_shift.imag,0))


def opening():
    return block(39.8,49.05,-2.65,21,69,73.5)


def shell():
    return finder.housing().intersect(block(-45,93,-16,21,70,90.5)).cut(opening()).clean()


class Trial(angle_parts.Trial):
    pivot = pivot
    fixture = mounting.standard_pickup
    pickup_slot = staticmethod(opening)
    arm_shape = staticmethod(blade)
    spring_action = staticmethod(spring_action)
    direct_hooks = False

    def __init__(self,posts=None,geometry=None):
        if geometry is None:
            self.geometry,self.base,self.hook = selected()
        else:
            self.geometry = geometry
            assert posts is not None
        if posts is not None:
            self.base,self.hook = posts
        unit = (self.geometry.pickup-pivot)*np.exp(1j*self.rotation(end)[0])/self.geometry.reach
        self.limit = pivot+unit*(14+2.90j)
        self.static = angle_parts.supports(self.base,pivot,cassette.outline,self.pickup_slot,self.limit,.35j*unit)
        self.static['C_park_stop'] = pin(self.limit,*pins['C_park_stop'].ends(),1),'hardware'
        if self.direct_hooks:
            del self.static['C_fixed_post']
        else:
            plate,color = self.static['C_trial_cover']
            self.static['C_trial_cover'] = plate.cut(pin(mirror+setup_hole,70,73,1.1)),color
        for index,(axis,below,above) in enumerate([(pivot,.45,3.85),(mirror,4.4,.4)]):
            self.static[f'C_lower_thrust_{index}'] = ring(axis,72.60,72.60+below,3,2.05),'metal'
            self.static[f'C_upper_thrust_{index}'] = ring(axis,79.50-above,79.50,3,2.05),'metal'
        self.strip = straight_pickup(self.geometry,self.fixture)
        self.short = dict(C_rocker=(rocker(self.geometry),'arm'),
                          C_rocker_shaft=(pin(pivot,70.95,80.95,2),'hardware'),
                          C_contact_pin=(pin(self.geometry.tip,73.29,79.29,1),'hardware'))
        if not self.geometry.direct_input:
            self.short['C_input_pin'] = pin(self.geometry.pickup,70.70,76.70,pin_radius),'hardware'
        shaft = pins['C_spindle']
        self.long = dict(C_mirror_arm=(self.arm_shape(self.geometry,self.hook),'cam'),
                         C_mirror_shaft=(pin(mirror,*shaft.ends(),shaft.reference_od/2),'hardware'))
        if not self.direct_hooks:
            self.long['C_moving_post'] = pin(self.hook,72.70,78.70,1),'hardware'
        def add(name,shape,kind,color):
            self.long[name] = shape,color
        mirror_stage(add,0)

    def rotation(self,extension):
        return self.geometry.path(extension).turn,motion(extension).theta


def preview(trial):
    parts = trial.pose(0)
    parts['C_trial_spring'] = angle_parts.extension_spring(trial.base,trial.hook,True),'study','spring'
    visible = {key:value for key,value in parts.items()
               if not key.startswith(('C_trial_bridge','C_upper','C_shell_clamp'))}
    render(visible,folder/'preview.png',(0,-.45,1),(32,2,77),54,(2048,896))
    bottom = {key:value for key,value in parts.items()
              if not key.startswith(('C_trial_cover','C_lower','C_shell_clamp','C_fork_screw'))}
    render(bottom,folder/'spring.png',(0,-.43,-1),(34,1,76),54,(2048,896))
    render(bottom,folder/'pickup.png',(0,-.43,-1),(44,1,73),16,(1360,850))


def export(trial,section):
    parts = trial.pose(0)
    parts['C_section'] = section,'study','body'
    assembly(parts,'checks/pin_cam/curved_pin_trial')
    for name,key in [('cam_2mm','C_mirror_arm'),('rocker_2p5mm','C_rocker')]:
        single_step(name,parts[key][0],folder)
    preview(trial)


def clearances(trial,section):
    anchors = [f'C_bridge_post_{index}' for index in range(len(cassette.posts))]
    pairs = {
        'C_rocker':['C_trial_cover','C_section','C_fixed_post','C_trial_spring','C_shell_clamp',
                    'C_mirror_arm','A_pushrod',*anchors],
        'C_mirror_arm':['C_section','C_rocker_shaft','C_input_pin','C_fixed_post','C_trial_spring',
                        'C_park_stop','C_trial_bridge','C_upper_thrust_0','C_shell_clamp',*anchors],
        'C_contact_pin':['C_section','C_trial_bridge','C_trial_cover',*anchors],
        'C_input_pin':['C_trial_cover','C_trial_spring','C_section','C_fixed_post','C_park_stop'],
        'C_trial_spring':['C_trial_cover','C_trial_bridge','C_section','C_shell_clamp',
                          'C_lower_thrust_1','C_mirror_shaft',*anchors],
        'A_pushrod':['C_trial_cover','C_section','C_fixed_post','C_trial_spring','C_park_stop'],
        'C_moving_post':['C_trial_cover','C_trial_bridge','C_section','C_lower_thrust_1',*anchors],
        'C_yaw_carrier':['C_trial_bridge','C_section'],
        'C_first_surface':['C_section']}
    stations = np.r_[np.linspace(0,travel,57),end]
    contacts = [('C_contact_pin','C_mirror_arm'),('A_pushrod','C_input_pin')]
    if trial.direct_hooks:
        del pairs['C_moving_post']
        for others in pairs.values():
            if 'C_fixed_post' in others:
                others.remove('C_fixed_post')
        pairs['C_mirror_arm'].remove('C_trial_spring')
        pairs['C_trial_spring'].remove('C_trial_cover')
        pairs['C_trial_spring'].extend(['C_park_stop','C_lower_thrust_0','C_upper_thrust_0',
                                        'C_rocker_shaft','C_contact_pin','C_fork_screw_0'])
        contacts.extend([('C_trial_spring','C_mirror_arm'),('C_trial_spring','C_trial_cover')])
    if trial.geometry.direct_input:
        del pairs['C_input_pin']
        pairs['C_mirror_arm'].remove('C_input_pin')
        pairs['C_rocker'].remove('A_pushrod')
        pairs['C_rocker'].extend(['C_fork_screw_0','C_trial_bridge'])
        pairs['A_pushrod'].extend(['C_mirror_arm','C_shell_clamp','C_trial_bridge',*anchors])
        contacts.remove(('A_pushrod','C_input_pin'))
        contacts.append(('A_pushrod','C_rocker'))
    gaps = {}
    error = volume = 0.
    free = []
    for extension in stations:
        shapes = {name:entry[0] for name,entry in trial.pose(extension).items()}
        shapes['C_section'] = section
        stop_gap = shapes['C_park_stop'].distance(shapes['C_rocker'])
        if extension==end:
            assert stop_gap<1e-6 and shapes['C_park_stop'].intersect(shapes['C_rocker']).Volume()<1e-6
        else:
            free.append(stop_gap)
        for first,last in contacts:
            error = max(error,shapes[first].distance(shapes[last]))
            volume = max(volume,abs(shapes[first].intersect(shapes[last]).Volume()))
        for first,others in pairs.items():
            for last in others:
                gap = shapes[first].distance(shapes[last])
                assert gap>1e-5,(first,last,extension,gap)
                key = first+' / '+last
                if key not in gaps or gap<gaps[key]['mm']:
                    gaps[key] = dict(mm=round(gap,6),extension_mm=extension)
    assert error<1e-6 and volume<1e-6 and min(free)>.1
    return dict(stations=len(stations),max_contact_gap_mm=error,max_contact_overlap_mm3=volume,
                minimum_stop_gap_before_park_mm=min(free),nominal_minima=gaps)


if __name__=='__main__':
    model,section = Trial(),shell()
    export(model,section)
    result = clearances(model,section)
    (folder/'clearance.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
