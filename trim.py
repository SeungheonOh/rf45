"""Full-width mirror carrier and input roller adjustment. +Y faces glass; mm."""
import math

import numpy as np

from body import BUY, METAL, axial, block, pin
from cassette import lock_screw
from mechanism import CFG, cassette, drive, fixed_bore, mirror, rf


trim = CFG.trim
front = -rf.mirror_thickness-trim.pad
back = front-trim.wall
face = back-trim.gap
rear = face-trim.web


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def compliance(thickness=trim.wall):
    length = trim.screw_z-trim.root_z
    step = length/1200
    stations = (np.arange(1200)+.5)*step
    edge = np.maximum(trim.blend-stations,0)
    depth = thickness+2*(trim.blend-np.sqrt(trim.blend**2-edge**2))
    for location in trim.land_z:
        depth += trim.pad*(abs(stations+trim.root_z-location)<.45)
    curvature = 12*(length-stations)/(trim.modulus*trim.width*depth**3)
    shear = 2.4*(1+trim.poisson)/(trim.modulus*trim.width*depth)
    def travel_at(height):
        reach = height-trim.root_z-stations
        return np.sum(np.maximum(reach,0)*curvature+shear*(reach>0))*step
    lands = np.array([travel_at(level) for level in trim.land_z])
    post = 4*length**3/(trim.modulus*17*trim.web**3)
    return travel_at(trim.screw_z),post,lands


def carrier(free):
    blade,post,lands = compliance()
    shifts = trim.preload*lands/(blade+post) if free else [0.,0.]
    top = 98.7
    root = trim.root_z
    half = trim.width/2
    body = pin(0,82.7,root,8).fuse(block(-8.5,8.5,rear,-3,82.7,root),
            block(-half,half,back-.6,front+.6,82.7,root),block(-8.5,8.5,rear,face,root,top),
            block(-half,half,back,front,root,top)).clean()
    roots = [edge for edge in body.Edges() if edge.BoundingBox().xlen>23.9
             and abs(edge.Center().z-root)<1e-5 and min(abs(edge.Center().y-side) for side in (front,back))<1e-6]
    assert len(roots)==2
    body = body.fillet(trim.blend,roots)
    for level,shift in zip(trim.land_z,shifts):
        body = body.fuse(block(-half,half,front,-rf.mirror_thickness-shift,level-.45,level+.45))
    tap = axial(0,cassette.lock_height,0,9,.8).rotate((0,0,0),(0,0,1),-45)
    body = body.clean().cut(pin(0,82,85.6,fixed_bore/2),tap)
    return body.cut(axial(0,trim.screw_z,rear-1,face+.25,.8))


def mirror_stage(add,theta):
    def mount(name,shape,kind=BUY,colour="hardware"):
        add(name,place(shape,theta),kind,colour)
    mount("C_yaw_carrier",carrier(False),METAL,"sleeve")
    mount("C_yaw_lock",lock_screw().rotate((0,0,0),(0,0,1),-45))
    screw = lock_screw().rotate((0,0,0),(0,0,1),180)
    mount("C_yaw_V",screw.translate((0,back+drive.shaft/2-.003,trim.screw_z-cassette.lock_height)),BUY,"brass")
    width,height = rf.mirror_width/2,rf.mirror_height/2
    glass = block(-width,width,-rf.mirror_thickness,0,rf.axis_z-height,rf.axis_z+height)
    mount("C_first_surface",glass,BUY,"mirror")
