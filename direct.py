"""Production drive in finder coordinates. Fixed pin, direct input and one eye-to-hook spring."""
import cadquery as cq
import numpy as np
from scipy.optimize import brentq

from angle_study import cross
from body import BUY, METAL, block, pin, ring
from finder import swivel
from linkage import extrude, tangent_link
from mechanism import CFG, mirror, pivot
from pin_cam import Geometry, end, profile
from pins import Dowel
from trim import mirror_stage

stock = CFG.direct
base = complex(*CFG.cassette.posts[stock.post_index])
hole_radius = 1.
width = 4.90
nose_depth = 1.20
cam_hole = complex(*stock.hook)


def horizontal_exit():
    def layout(abscissa):
        return Geometry(complex(abscissa,stock.pin_y),pickup=complex(*stock.input),
                        input_radius=stock.radius,close_weight=stock.close_weight)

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



def rocker(geometry):
    blank = pin(pivot,stock.rocker_z,stock.rocker_z+2.50,4.15)
    input_end = geometry.input_radius
    for center,radius in [(geometry.tip,2.65),(geometry.pickup,input_end)]:
        bar = tangent_link(pivot,1.90,center,1.90,stock.rocker_z,stock.rocker_z+2.50)
        blank = blank.fuse(bar,pin(center,stock.rocker_z,stock.rocker_z+2.50,radius))
    rounded = cq.Workplane(obj=blank.clean()).edges('|Z').fillet(2).val()
    holes = [pin(pivot,72,77,2.075),pin(geometry.tip,72,77,1.075)]
    return rounded.cut(*holes)



unit = (geometry.pickup-pivot)*np.exp(1j*geometry.path(end).turn)/geometry.reach
limit = pivot+unit*(14+2.90j)
pack = "B08MT3QPMB"
inventory = {
    "C_output_pin": Dowel(2,6,79.29,True,pack),
    "C_park_stop": Dowel(2,6,70.80,assortment=pack),
    "C_fulcrum": Dowel(4,10,71.40,assortment=pack),
    "C_spindle": Dowel(4,16,85.75,True,pack),
}
wire = .40
outside = 3.50
turns = 36
eye_id = 4.40
eye_inset = (eye_id-CFG.cassette.post_OD)/2
inset = hole_radius-wire/2
height = 74.775
reach = 3.875
elbow = .85
tail = 2.35
eye_tail = 3.75
free = turns*wire+tail+eye_tail
rate = 79000*wire**4/(8*(outside-wire)**3*turns)
initial = .5


def action(angle,anchor,hook):
    arm = (hook-mirror)*np.exp(1j*angle)
    line = anchor-mirror-arm
    span = abs(line)-eye_inset-inset
    tension = initial+rate*(span-free)
    return tension*cross(arm,line)/abs(line),tension,span


def hook_end():
    path = (cq.Workplane("XZ").moveTo(0,-reach).lineTo(0,-elbow)
            .threePointArc((elbow*(1-1/np.sqrt(2)),elbow*(1/np.sqrt(2)-1)),(elbow,0))
            .lineTo(tail+.10,0).wire().val())
    return cq.Workplane("XY",origin=(0,0,-reach)).circle(wire/2).sweep(path).val()



def spring_eyes(angle):
    moving = mirror+(cam_hole-mirror)*np.exp(1j*angle)
    along = (moving-base)/abs(moving-base)
    return base+eye_inset*along,moving-inset*along


def return_spring(angle):
    start,finish = spring_eyes(angle)
    span = abs(finish-start)
    eye = cq.Solid.makeTorus((eye_id+wire)/2,wire/2)
    neck = cq.Solid.makeCylinder(wire/2,eye_tail-2.20,(2.30,0,0),(1,0,0))
    coil = cq.Solid.makeCylinder(outside/2,span-eye_tail-tail,(eye_tail,0,0),(1,0,0))
    hook = hook_end().rotate((0,0,0),(0,1,0),180).translate((span,0,0))
    spring = coil.fuse(neck,eye,hook).clean()
    return swivel(spring,start,np.angle(finish-start)).translate((0,0,height))


def pickup_slot():
    return block(39.8,48.2,17,21,73.65,76.80)


def stop_slot():
    return tangent_link(limit-.385j*unit,1.05,limit+.385j*unit,1.05,70,73)


lower_face = 73.60
upper_faces = {"pivot":79.40,"mirror":79.30}


def journals(offset=0):
    sizes = CFG.cassette
    length = sizes.bush_length
    for label,site in (("pivot",pivot),("mirror",mirror)):
        for face,start in (("lower",lower_face-length),("upper",upper_faces[label])):
            yield f"C_{label}_{face}_bush",ring(site+offset,start,start+length,sizes.bush_OD/2,sizes.bush_ID/2)


def components(add):
    sites = dict(C_output_pin=geometry.tip,C_park_stop=limit,
                 C_fulcrum=pivot,C_spindle=mirror)
    assert sites.keys()==inventory.keys()
    for name,site in sites.items():
        spec = inventory[name]
        radius = stock.shaft/2 if spec.diameter==4 else 1.
        add(name,pin(site,*spec.ends(),radius),BUY,"hardware")
    add("C_rocker",rocker(geometry),METAL,"arm")
    add("C_profile_cam",tangent_arm(geometry,cam_hole),METAL,"cam")
    add("C_extension_return",return_spring(0),BUY,"spring")
    sizes = CFG.cassette
    for name,journal in journals():
        add(name,journal,BUY,"brass")
    for label,site,start in [("pivot_upper",pivot,76.40),("mirror_lower",mirror,73.60)]:
        spacer = ring(site,start,start+sizes.thrust_length,sizes.thrust_OD/2,sizes.thrust_ID/2)
        add(f"C_{label}_thrust",spacer,BUY,"graphite")
    for label,site,start,thickness in [
        ("pivot_lower",pivot,73.60,.20),("mirror_trim",mirror,76.60,.40),("mirror_upper",mirror,79.10,.20)]:
        add(f"C_{label}_thrust",ring(site,start,start+thickness,3.5,2.05),BUY,"metal")
    mirror_stage(add,0)
