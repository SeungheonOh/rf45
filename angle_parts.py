"""Independent clearance model of the straight-edge study. Not an order pack."""
import json

import cadquery as cq
import numpy as np

import cassette
import fasteners
import finder
import mounting
from angle_study import directory, end, face_stations, mirror_pin, pad_width, pad_x, pickup, radius, setup
from body import block, pin, ring, vertical_holes, wall_sites
from build import assembly
from finder import planar, skin
from linkage import tangent_link
from mechanism import CFG, drive, head_shift, mirror, mount, spring, travel
from pins import pins
from render import render
from sheet_check import phase, position
from trim import mirror_stage

axis,tip,slope,reach,level = mirror_pin()
normal = np.exp(1j*slope)
elbow = 44.6-1.7j
pad_radius = 2.35
low,high = 73.10,75.60
blade_low,blade_high = 77.20,79.20
slot = .85
stop_range = 1.1
outline = [(-28,0),(-11,-2),(16,-12.6),(79,-12.6),(85,-3),(85,10.5),
           (63,10.5),(47,.0),(15,.0),(15,18.25),(-17,18.25),(-28,8.8)]


def angles(extension):
    rocker = phase(axis-1j*pickup.imag,reach,extension)
    correction = np.arcsin(-axis.imag/reach)-np.angle(pickup-axis)
    blade = position(axis,tip,slope+correction,reach,level,extension+pickup.imag)
    return rocker,blade


def rotate(solid,center,angle):
    return solid.rotate((center.real,center.imag,0),(center.real,center.imag,1),np.degrees(angle))


def stop_site():
    return axis+(elbow-axis)*np.exp(1j*angles(end)[0])+3.10j


def stop_check():
    params,_ = setup(mirror_pin(),True,pickup,pad_x,pad_width)
    pivots,_,angles_at_zero,lengths,_,offsets,_ = params
    def centers(extension):
        angle = angles_at_zero+phase(pivots,lengths,extension+offsets)-slope
        return pivots+(elbow-axis)*np.exp(1j*angle)
    park = centers(end)
    close = centers(travel)
    limit = stop_site()
    adjustments,clearances = [],[]
    for lateral in (-.2,0,.2):
        for rise in (-.2,0,.2):
            delta = park-limit+complex(lateral,rise)
            shift = delta.imag+np.sqrt(3.10**2-delta.real**2)
            adjustments.append(shift)
            clearances.append(abs(close+complex(lateral,rise)-limit-1j*shift)-3.10)
    assert np.max(np.abs(adjustments))<stop_range and np.min(clearances)>0
    return dict(fixed_stop_min_full_focus_mm=np.min(abs(close-limit))-3.10,
                adjustment_mm=[np.min(adjustments),np.max(adjustments)],
                adjusted_full_focus_gap_mm=np.min(clearances))


def rocker_arm():
    start,finish = [axis+(level+radius-1j*station)*normal for station in face_stations]
    face = planar([axis,start,finish,finish+4.6*normal,axis-3.1],low,high)
    path = [axis,34.5+0j,40+0j,elbow,pickup]
    web = [tangent_link(first,2.10,last,2.10,low,high) for first,last in zip(path,path[1:])]
    plate = face.fuse(*web,pin(axis,low,high,4.15),pin(pickup,low,high,pad_radius)).clean()
    return plate.cut(pin(axis,72,77,2),pin(pickup,72,77,1))


def blade_parts(hook,tip=tip):
    radial = (mirror-tip)/abs(mirror-tip)
    def opening(site):
        return tangent_link(site-slot*radial,1.10,site+slot*radial,1.10,76,81)

    clamps = [tip+length*radial for length in (7,14)]
    link = tangent_link(tip,3.15,mirror,3.15,blade_low,blade_high)
    wing = tangent_link(mirror,4.25,hook,2.7,blade_low,blade_high)
    blade = link.fuse(wing).clean().cut(pin(mirror,76,81,2),pin(hook,76,81,1),
                                        *[opening(site) for site in [tip,*clamps]])
    shoe = tangent_link(tip,2.75,clamps[-1],2.75,blade_high,blade_high+1)
    shoe = vertical_holes(shoe,clamps,79,81,1.1).cut(pin(tip,79,81,1))
    parts = dict(C_mirror_arm=(blade,'cam'),C_pin_slide=(shoe,'metal'),
                 C_contact_pin=(pin(tip,74.2,80.2,1),'graphite'),
                 C_moving_post=(pin(hook,72.8,78.8,1),'hardware'),
                 C_mirror_shaft=(pin(mirror,*pins['C_spindle'].ends(),pins['C_spindle'].reference_od/2),'hardware'))
    for index,site in enumerate(clamps):
        screw = fasteners.cylinder(1.75,-1.3,0).fuse(fasteners.cylinder(1,0,5))
        screw = fasteners.recess(screw,-1.3,'hex',1.3,.65)
        nut = cq.Workplane("XY",origin=(site.real,site.imag,80.2)).polygon(6,8/np.sqrt(3)).extrude(1.6).val()
        parts[f'C_clamp_{index}'] = screw.translate((site.real,site.imag,blade_low)),'hardware'
        parts[f'C_nut_{index}'] = nut.cut(pin(site,80,82,1)),'brass'
    def add(name,shape,kind,color):
        parts[name] = shape,color
    mirror_stage(add,0)
    return parts


def pickup_strip(pickup=pickup,pad_x=pad_x,pad_width=pad_width):
    local = mounting.pickup()['A_pushrod'][0].translate((-head_shift.real,-head_shift.imag,0))
    strip = local.cut(block(30,60,-15,12,69,74))
    nose = pickup.imag+radius
    face = [complex(pad_x+side*pad_width/2,nose) for side in (-1,1)]
    mid = [complex(site.real,2) for site in face]
    neck = [complex(drive.tab_x+side*CFG.pickup.rail_width/2,11) for side in (-1,1)]
    shape = [*face,mid[1],neck[1],neck[1]+2j,neck[0]+2j,neck[0],mid[0]]
    height = CFG.pickup.center_z
    return strip.fuse(planar(shape,height-mount.strap/2,height+mount.strap/2)).clean()


def clearance_slot():
    return planar([41.68-11.4j,49.65-11.4j,49.65+21j,40.20+21j,40.20+5j,41.68-2j],69,73.5)


def supports(base,axis=axis,outline=outline,opening=clearance_slot,limit=stop_site(),slide=1j):
    axes = [axis,mirror]
    stop = tangent_link(limit-slide*stop_range,1.05,limit+slide*stop_range,1.05,70,73)
    plate = skin(70.5,72.5).cut(opening(),stop,pin(base,70,73,1))
    plate = vertical_holes(plate,axes,70,73,3.5)
    plate = vertical_holes(plate,finder.fasteners+finder.clamps+cassette.posts,70,73,1.15)
    for site in wall_sites()[2:]:
        plate = plate.fuse(pin(site,72.4,75.4,2.6)).clean().cut(pin(site,70,76,1.25))
    bridge = cassette.bridge(79.5,82,outline)
    bridge = vertical_holes(bridge,axes,79,83,3.5)
    bridge = vertical_holes(bridge,cassette.posts,79,83,1)
    parts = dict(C_trial_cover=(plate,'body'),C_trial_bridge=(bridge,'metal'),
                 C_fixed_post=(pin(base,70.85,76.85,1),'hardware'),
                 C_park_stop=(pin(limit,70.85,74.85,1),'hardware'))
    for index,site in enumerate(axes):
        parts[f'C_lower_sleeve_{index}'] = ring(site,70.6,72.6,3.5,2.01),'brass'
        parts[f'C_upper_sleeve_{index}'] = ring(site,79.5,81.5,3.5,2.01),'brass'
    for index,site in enumerate(cassette.posts):
        parts[f'C_bridge_post_{index}'] = ring(site,72.5,79.5,2,1.05),'brass'
    for index,site in enumerate(wall_sites()[2:]):
        parts[f'C_fork_screw_{index}'] = pin(site,70.5,75,1.25),'metal'
    parts['C_shell_clamp'] = pin(finder.clamps[4],70.5,90.5,1),'metal'
    return parts


def shell_section(outline=outline,opening=clearance_slot,cavity_end=18.1):
    cavity = block(16,42,1,cavity_end,78.8,82.8)
    section = finder.housing().intersect(block(7,93,-16,21,70,90.5))
    return section.cut(cassette.pocket(outline),opening(),cavity).clean()


def extension_spring(base,hook,illustration=False):
    along = (hook-base)/abs(hook-base)
    inset = (spring.eye_id-2*radius)/2
    start = base+along*inset
    span = abs(hook-base)-2*inset
    def eye(center):
        return cq.Solid.makeTorus((spring.eye_id+spring.wire)/2,spring.wire/2,(center,0,0))
    def bar(first,last,outer):
        return cq.Solid.makeCylinder(outer,last-first,(first,0,0),(1,0,0))
    ends = [bar(1.41,2,spring.wire/2),bar(span-2,span-1.41,spring.wire/2),eye(0),eye(span)]
    if illustration:
        coil = [cq.Solid.makeTorus((spring.od-spring.wire)/2,spring.wire/2,(center,0,0),(1,0,0))
                for center in np.linspace(1.95,span-1.95,29)]
        shape = cq.Compound.makeCompound(ends+coil)
    else:
        shape = bar(1.85,span-1.85,spring.od/2).fuse(*ends)
    return finder.swivel(shape,start,np.angle(along)).translate((0,0,spring.height))


class Trial:
    pivot = axis
    spring_model = staticmethod(extension_spring)
    rotation = staticmethod(angles)
    check_stop = staticmethod(stop_check)

    def __init__(self):
        data = json.loads((directory/'motion.json').read_text())
        np.testing.assert_allclose([complex(*data['pivot']),complex(*data['pin'])],[axis,tip])
        self.base = complex(*data['fixed_post'])
        self.hook = complex(*data['moving_post'])
        self.static = supports(self.base)
        self.long = blade_parts(self.hook)
        self.short = dict(C_rocker=(rocker_arm(),'arm'),C_input_pin=(pin(pickup,70.85,76.85,1),'hardware'),
                          C_rocker_shaft=(pin(axis,70.95,80.95,2),'hardware'))
        self.strip = pickup_strip()

    def pose(self,extension):
        rocker,blade = self.rotation(extension)
        parts = self.static.copy()
        for group,center,angle in [(self.short,self.pivot,rocker),(self.long,mirror,blade)]:
            for name,(solid,color) in group.items():
                parts[name] = rotate(solid,center,angle),color
        parts['A_pushrod'] = self.strip.translate((0,extension,0)),'metal'
        hook = mirror+(self.hook-mirror)*np.exp(1j*blade)
        parts['C_trial_spring'] = self.spring_model(self.base,hook),'spring'
        return {name:(shape,'study',color) for name,(shape,color) in parts.items()}


def clearance(trial,shell):
    contacts = [('C_contact_pin','C_rocker'),('A_pushrod','C_input_pin')]
    pairs = {
        'C_rocker': ['C_trial_cover','C_trial_bridge','C_mirror_arm','C_trial_spring',
                     'C_clamp_0','C_clamp_1','C_shell_clamp','C_section','A_pushrod'],
        'C_rocker_shaft': ['C_mirror_arm','C_contact_pin','C_pin_slide'],
        'C_input_pin': ['C_trial_cover','C_mirror_arm','C_trial_spring'],
        'C_park_stop': ['C_mirror_arm','C_clamp_1','A_pushrod','C_contact_pin'],
        'C_mirror_arm': ['C_trial_bridge','C_section','C_trial_spring','C_shell_clamp'],
        'C_pin_slide': ['C_trial_bridge','C_section','C_shell_clamp'],
        'C_contact_pin': ['C_trial_bridge','C_section','C_trial_cover'],
        'C_trial_spring': ['C_trial_cover','C_trial_bridge','C_bridge_post_2','C_bridge_post_3',
                           'C_section','C_mirror_shaft','C_shell_clamp'],
        'C_moving_post': ['C_trial_cover','C_trial_bridge','C_section'],
        'A_pushrod': ['C_trial_cover','C_section','C_fixed_post'],
        'C_yaw_carrier': ['C_trial_bridge','C_section'],
        'C_first_surface': ['C_section'],
    }
    for index in range(2):
        pairs[f'C_clamp_{index}'] = ['C_trial_bridge','C_section']
        pairs[f'C_nut_{index}'] = ['C_trial_bridge','C_section']
    extensions = np.r_[np.linspace(0,travel,57),end]
    gaps = {}
    contact_errors = []
    for extension in extensions:
        shapes = {name:part[0] for name,part in trial.pose(extension).items()}
        shapes['C_section'] = shell
        for first,second in contacts:
            contact_errors.append(shapes[first].distance(shapes[second]))
            assert shapes[first].intersect(shapes[second]).Volume()<1e-6
        stop_gap = shapes['C_rocker'].distance(shapes['C_park_stop'])
        if extension==end:
            assert stop_gap<1e-6 and shapes['C_rocker'].intersect(shapes['C_park_stop']).Volume()<1e-6
        else:
            assert stop_gap>0
        for name,others in pairs.items():
            for other in others:
                gap = shapes[name].distance(shapes[other])
                assert gap>1e-5, (extension,name,other,gap)
                key = name+' / '+other
                if key not in gaps or gaps[key]['clearance_mm']>gap:
                    gaps[key] = dict(clearance_mm=round(gap,6),extension_mm=extension)
    assert max(contact_errors)<1e-6
    return dict(stations=len(extensions),max_contact_gap_mm=max(contact_errors),
                stop=trial.check_stop(),nominal_minima=gaps)


def preview(trial,directory=directory):
    parts = trial.pose(0)
    parts['C_trial_spring'] = extension_spring(trial.base,trial.hook,True),'study','spring'
    exposed = {name:entry for name,entry in parts.items()
               if not name.startswith(('C_trial_bridge','C_upper','C_shell_clamp'))}
    render(exposed,directory/'preview.png',(0,-.65,1),(47,1,77),44,(1800,888))
    underside = {name:entry for name,entry in parts.items()
                 if not name.startswith(('C_trial_cover','C_lower','C_shell_clamp','C_trial_bridge',
                                         'C_upper','C_bridge_post','C_fork_screw'))}
    render(underside,directory/'contact.png',(0,-.38,-1),(49,.9,76),40,(1800,888))


def main():
    trial = Trial()
    shell = shell_section()
    parts = trial.pose(0)
    parts['C_section'] = shell,'study','body'
    assembly(parts,'checks/low_angle/drive_study')
    preview(trial)
    result = clearance(trial,shell)
    (directory/'clearance.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
