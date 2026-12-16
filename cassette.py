"""Metal finder support and loaded torsion spring. Coordinates in the finder frame."""
import math

import cadquery as cq
import fasteners
import numpy as np
from scipy.optimize import brentq

from body import BUY, METAL, pin, ring, rounded, vertical_holes
from mechanism import cam_hook, cassette, drive, fits, mirror, pivot, setup_hole

posts = [complex(*point) for point in cassette.posts]
foot_hook = complex(*cassette.spring_foot)
axes = (pivot,mirror)
deck = 72.5+cassette.spacer
roof = deck+cassette.bridge
foot_z = 70.5+cassette.lower_lip
upper_z = roof-cassette.upper_lip-cassette.upper_reserve-2
outline = [(-28.3,.5),(17.5,.5),(33,4),(54,4),(66,-13),(79,-13),(85,-3),
           (85,10.5),(29,10.5),(17,18.25),(-17,18.25),(-28.3,8.8)]
lift = cassette.mirror_lift


def bridge(bottom,top,outline=outline):
    plate = cq.Workplane("XY",origin=(0,0,bottom)).polyline(outline).close().extrude(top-bottom).val()
    return rounded(plate,"|Z",2.7)


def pocket(outline=outline,posts=posts,lift=lift):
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


def supports(add,axes=axes,posts=posts,outline=outline,lift=lift):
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


def spring_path(theta,upper_tip=drive.spring_tip):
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


def return_spring(theta,upper_tip=drive.spring_tip):
    path = spring_path(theta,upper_tip)
    circle = cq.Wire.makeCircle(drive.spring_wire/2,(foot_hook.real,foot_hook.imag,71.1),(0,0,1))
    wire = cq.Solid.sweep(circle,[],path,True,True)
    return wire.translate((mirror.real,mirror.imag,0))
