"""Three-point mirror trim in local coordinates: +Y is the reflective normal."""
import math

import cadquery as cq
import numpy as np

from body import BUY, METAL, axial, block, pin
from cassette import lock_screw
from mechanism import CFG, cassette, fixed_bore, mirror, rf


trim = CFG.trim
back = -rf.mirror_thickness-trim.backing
face = back-trim.gap
rear = face-trim.web
ball = (-trim.span/2, back-trim.gap/2, trim.datum_z)
draw = (-trim.span/6, trim.datum_z+trim.rise/3)
adjusters = {"V":(ball[0],ball[2]+trim.rise), "H":(-ball[0],ball[2])}


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def socket(diameter,length,head=0):
    size = .7 if diameter==1.6 else 1.5
    part = axial(0,0,-length,0,diameter/2)
    if head:
        part = part.fuse(axial(0,0,-length-head,-length,1.9))
    tool = cq.Workplane("XZ",origin=(0,-length-head-.1,0)).polygon(6,2*size/math.sqrt(3))
    return part.cut(tool.extrude(-(.8 if diameter==1.6 else 1.1)).val())


def seat(sign):
    radius = trim.ball/math.sqrt(2)-trim.gap/2
    apex = (ball[0],ball[1]-sign*trim.ball/math.sqrt(2),ball[2])
    return cq.Solid.makeCone(0,radius+.1,radius+.1,apex,(0,sign,0))


def bias_spring():
    radius = (trim.spring_od-trim.spring_wire)/2
    length = trim.spring_length-trim.spring_wire
    helix = cq.Wire.makeHelix(length/5,radius,length)
    wire = cq.Wire.makeCircle(trim.spring_wire/2,(radius,0,0),(0,1,0))
    coil = cq.Solid.sweep(wire,[],helix,True,True).rotate((0,0,0),(1,0,0),90)
    return coil.translate((draw[0],rear-trim.spring_wire/2,draw[1]))


def mirror_stage(add,theta):
    def mount(name,shape,kind=BUY,colour="hardware"):
        add(name,place(shape,theta),kind,colour)
    hub = pin(0,82.7,85.3,8).fuse(block(-8.5,8.5,rear,face,85.3,95.6))
    tap = axial(0,cassette.lock_height,0,9,.8).rotate((0,0,0),(0,0,1),-45)
    hub = hub.cut(pin(0,82,85.6,fixed_bore/2),tap,seat(1),axial(*draw,rear-1,face+1,1.1))
    for tag,(pos,height) in adjusters.items():
        hub = hub.cut(axial(pos,height,rear-1,face+1,.8))
        mount("C_yaw_"+tag,socket(1.6,3).translate((pos,back,height)),BUY,"brass")
    mount("C_yaw_carrier",hub,METAL,"sleeve")
    mount("C_yaw_lock",lock_screw().rotate((0,0,0),(0,0,1),-45))
    mount("C_yaw_ball",cq.Solid.makeSphere(trim.ball/2,ball,angleDegrees1=-90))
    mount("C_yaw_spring",bias_spring(),BUY,"spring")
    tip = rear-trim.spring_length+8
    assert back+1.2<tip<-rf.mirror_thickness-.4
    mount("C_yaw_draw",socket(2,8,2).translate((draw[0],tip,draw[1])))
    plate = block(-12,12,back,-rf.mirror_thickness,86.1,94.9)
    plate = plate.cut(seat(-1),axial(*draw,back-1,0,1))
    mount("C_yaw_plate",plate,METAL,"metal")
    width,height = rf.mirror_width/2,rf.mirror_height/2
    glass = block(-width,width,-rf.mirror_thickness,0,rf.axis_z-height,rf.axis_z+height)
    mount("C_first_surface",glass,BUY,"mirror")
