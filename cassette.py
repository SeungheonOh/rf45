"""Metal finder support and installed extension spring. Coordinates in the finder frame."""

import math

import cadquery as cq
import fasteners
import numpy as np

from body import BUY, METAL, pin, ring, rounded, vertical_holes
from mechanism import cassette, drive, fits, foot_hook, mirror, pivot, return_load, setup_hole, spring
from pins import pins

posts = [complex(*point) for point in cassette.posts]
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
    return cover.cut(pin(mirror+foot_hook,70,73,fits.pin_seat/2),pin(mirror+setup_hole,70,73,1.10))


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


def spring_eyes(theta):
    load = return_load(theta)
    delta = load.anchor-foot_hook
    axis = delta/abs(delta)
    inset = (spring.eye_id-pins["C_spring_cam_pin"].reference_od)/2
    return mirror+foot_hook+axis*inset,mirror+load.anchor-axis*inset


def return_spring(theta):
    start,end = spring_eyes(theta)
    span = abs(end-start)
    def eye(center):
        return cq.Solid.makeTorus((spring.eye_id+spring.wire)/2,spring.wire/2,(center,0,0))
    def bar(low,high,radius):
        return cq.Solid.makeCylinder(radius,high-low,(low,0,0),(1,0,0))
    coil = bar(1.85,span-1.85,spring.od/2)
    envelope = coil.fuse(bar(1.41,2,spring.wire/2),bar(span-2,span-1.41,spring.wire/2),eye(0),eye(span))
    return envelope.rotate((0,0,0),(0,0,1),np.degrees(np.angle(end-start))).translate(
        (start.real,start.imag,spring.height))
