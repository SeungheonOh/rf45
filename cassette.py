"""Metal finder support and installed extension spring. Coordinates in the finder frame."""

import math

import cadquery as cq
import fasteners
import numpy as np

from body import BUY, METAL, pin, ring, rounded, vertical_holes
from mechanism import CFG, cassette, drive, fits, foot_hook, mirror, pivot, return_load, setup_hole, spring
from pins import pins

posts = [complex(*point) for point in cassette.posts]
axes = (pivot,mirror)
deck = 72.5+cassette.spacer
roof = deck+cassette.bridge
foot_z = 70.5+cassette.lower_lip
upper_z = roof-cassette.upper_lip-cassette.upper_reserve-2
corner_radius = 2.7


def bridge_outline():
    hook = complex(*CFG.direct.hook)
    toward = posts[CFG.direct.post_index]-hook
    slope = toward.imag/toward.real
    crest = hook.imag+corner_radius*math.hypot(1,slope)
    flare = .55
    mouth = hook.real-flare*(hook.imag-.5)-corner_radius*math.hypot(1,flare)
    peak = (mouth+flare*(crest-.5-slope*hook.real))/(1-flare*slope)
    def tangent(xpos):
        return (xpos,crest+slope*(xpos-hook.real))
    return [(-4,.5),(mouth,.5),tangent(peak),tangent(20),(32,-13),(85,-13),
            (85,10.5),(53,10.5),(18,18.25),(-4,18.25)]


outline = bridge_outline()


def bridge(bottom,top,outline=outline):
    plate = cq.Workplane("XY",origin=(0,0,bottom)).polyline(outline).close().extrude(top-bottom).val()
    return rounded(plate,"|Z",corner_radius)


def pocket(outline=outline,posts=posts):
    edge = cq.Workplane(obj=bridge(72,73,outline)).faces("<Z").val().outerWire()
    rim, = edge.offset2D(.5)
    space = cq.Solid.extrudeLinear(rim,[],(0,0,roof+.45-72))
    return space.fuse(*[pin(point,72,70.5+cassette.bolt+.65,2.6) for point in posts])


def seats(cover,axes=axes,posts=posts):
    cover = vertical_holes(cover,axes,70,73,cassette.shoulder_id/2)
    cover = vertical_holes(cover,axes,foot_z,73,fits.bearing_seat/2)
    cover = vertical_holes(cover,posts,70,73,1.12)
    for point in posts:
        cover = cover.cut(cq.Solid.makeCone(2.10,1.10,1,(point.real,point.imag,70.5)))
    return cover.cut(pin(mirror+foot_hook,70,73,fits.pin_seat/2),pin(mirror+setup_hole,70,73,1.10))


def bearing_plate(*,pilots=False):
    plate = vertical_holes(bridge(deck,roof),axes,deck-1,roof+1,3.5)
    return vertical_holes(plate,posts,deck-1,roof+1,.8 if pilots else 1.)


def supports(add):
    add("C_bearing_bridge",bearing_plate(),METAL,"metal")
    for index,point in enumerate(posts):
        add(f"C_bridge_spacer_{index}",ring(point,72.5,deck,2,1.05),BUY,"brass")
        screw = fasteners.countersunk(2,cassette.bolt,2.1)
        add(f"C_bridge_screw_{index}",screw.translate((point.real,point.imag,70.5)),BUY,"hardware")


def lock_screw():
    start = CFG.direct.shaft/2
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
