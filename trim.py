"""Full-width mirror carrier and trim. +Y faces glass; mm."""
import math

import cadquery as cq
import numpy as np

from body import BUY, PRINT, axial, block, pin
from cassette import lock_screw, roof
from mechanism import CFG, cassette, mirror, mirror_top, rf


trim = CFG.trim
front = -rf.mirror_thickness-trim.pad
back = front-trim.wall
face = back-trim.gap
rear = face-trim.web
lock_stop = 5.95
hub_radius = 8
nut_space = 2.60
lock_pocket_top = cassette.lock_height+nut_space
vertical_stop = rear+(trim.web-trim.slot_depth)/2


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def compliance(thickness=trim.wall):
    length = trim.screw_z-trim.root_z
    step = length/1200
    stations = (np.arange(1200)+.5)*step
    edge = np.maximum(trim.blend-stations,0)
    depth = thickness+2*(trim.blend-np.sqrt(trim.blend**2-edge**2))
    for location in trim.land_z:
        depth += trim.pad*(abs(stations+trim.root_z-location)<.65)
    curvature = 12*(length-stations)/(trim.modulus*trim.width*depth**3)
    shear = 2.4*(1+trim.poisson)/(trim.modulus*trim.width*depth)
    def travel_at(height):
        reach = height-trim.root_z-stations
        return np.sum(np.maximum(reach,0)*curvature+shear*(reach>0))*step
    lands = np.array([travel_at(level) for level in trim.land_z])
    post = 4*length**3/(trim.modulus*trim.post_width*trim.web**3)
    return travel_at(trim.screw_z),post,lands


def radial(shape):
    return shape.rotate((0,0,0),(0,0,1),-45)


def nut(low,height):
    high = low+trim.nut_thickness
    hexagon = (cq.Workplane("XZ",origin=(0,high,height)).polygon(6,2*trim.nut_af/math.sqrt(3))
               .extrude(trim.nut_thickness).val().rotate((0,0,height),(0,1,height),90))
    return hexagon.cut(axial(0,height,low-1,high+1,1))


def lock_crown():
    root = trim.root_z
    top = lock_pocket_top+1.05
    land = trim.slot_width/2
    profile = (cq.Workplane("XZ",origin=(0,hub_radius+1,0))
               .moveTo(-5.5,root-.25).lineTo(-5.5,root)
               .bezier([(-3.7,root),(-3.65,top),(-land,top)],includeCurrent=True)
               .lineTo(land,top)
               .bezier([(3.65,top),(3.7,root),(5.5,root)],includeCurrent=True)
               .lineTo(5.5,root-.25).close().extrude(hub_radius+1-2.2).val())
    crown = profile.intersect(pin(0,root-1,top+1,hub_radius))
    return radial(crown).cut(block(-12,12,-10,.45,root,90))


def carrier(free):
    blade,post,lands = compliance()
    shifts = trim.preload*lands/(blade+post) if free else [0.,0.]
    top = trim.screw_z+2.7
    blade_top = trim.land_z[-1]+1.5
    root = trim.root_z
    underside = roof+.80
    half = trim.width/2
    post_half = trim.post_width/2
    body = pin(0,underside,root,hub_radius).fuse(block(-post_half,post_half,rear,-3,underside,root),
            block(-half,half,back-.6,front+.6,underside,root),block(-post_half,post_half,rear,face,root,top),
            block(-half,half,back,front,root,blade_top)).clean()
    roots = [edge for edge in body.Edges() if edge.BoundingBox().xlen>trim.width-.1
             and abs(edge.Center().z-root)<1e-5 and min(abs(edge.Center().y-side) for side in (front,back))<1e-6]
    assert len(roots)==2
    body = body.fillet(trim.blend,roots)
    for level,shift in zip(trim.land_z,shifts):
        body = body.fuse(block(-half,half,front,-rf.mirror_thickness-shift,level-.65,level+.65))
    throat = CFG.direct.shaft/math.sqrt(2)
    saddle = (cq.Workplane("XY",origin=(0,0,roof)).polyline([(0,-throat),(2.4,2.4-throat),
              (2.4,2.4),(-2.4,2.4),(-2.4,2.4-throat)]).close().extrude(3.7).val())
    slot = trim.slot_width/2
    bore = trim.clearance/2
    driver = axial(0,cassette.lock_height,0,9,bore).fuse(
        block(-bore,bore,0,9,82,cassette.lock_height)).clean()
    key = block(-slot,slot,lock_stop-trim.slot_depth,lock_stop,82,lock_pocket_top)
    pocket = block(-slot,slot,vertical_stop,vertical_stop+trim.slot_depth,trim.screw_z-nut_space,top+1)
    relief = block(-13,13,-11,11,82,underside+.2).cut(pin(0,81,84,hub_radius))
    journal = pin(0,82,cassette.hub_pocket_top,4.2)
    lock_head = axial(0,cassette.lock_height,hub_radius-.60,11,trim.head_relief/2)
    mouth = block(-slot,slot,0,lock_stop,82,cassette.hub_pocket_top)
    return body.fuse(lock_crown()).clean().cut(relief,journal,radial(saddle),radial(key),pocket,
        radial(driver),radial(lock_head),radial(mouth),axial(0,trim.screw_z,rear-1,face+.25,bore)).clean()


def mirror_stage(add,theta):
    def mount(name,shape,kind=BUY,colour="hardware"):
        add(name,place(shape,theta),kind,colour)
    mount("C_yaw_carrier",carrier(False),PRINT,"sleeve")
    mount("C_yaw_lock",radial(lock_screw()))
    mount("C_yaw_lock_nut",radial(nut(lock_stop-trim.nut_thickness,cassette.lock_height)),BUY,"metal")
    mount("C_yaw_V_nut",nut(vertical_stop,trim.screw_z),BUY,"metal")
    screw = lock_screw().rotate((0,0,0),(0,0,1),180)
    mount("C_yaw_V",screw.translate((0,back+CFG.direct.shaft/2,trim.screw_z-cassette.lock_height)),BUY,"brass")
    width = rf.mirror_width/2
    glass = block(-width,width,-rf.mirror_thickness,0,mirror_top-rf.mirror_height,mirror_top)
    mount("C_first_surface",glass,BUY,"mirror")
