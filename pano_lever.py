"""Thumb pump, independent hold pawl and removable knob-to-spool drive dog."""
import math

from body import BUY, PRINT, block, pin, ring, rounded
from fasteners import button
from pano35 import TAKEUP
from pano_drive import place, prism, shaft, spin

PARK_ANGLE = -90
LIMIT_ANGLE = 12
PAWL_ANGLE = 45
HOLD_ANGLE = 115
TEETH = 18
ROOT, TIP = 11.9, 13.7
BRAKE_TEETH = 36
BRAKE_ROOT, BRAKE_TIP = 12.5, 14.7
DOG_RADIUS = 8.4
DOGS = (-DOG_RADIUS, DOG_RADIUS)
CLUTCH_TRAVEL = 4
PIVOT = 11.25
LOW, HIGH = 35.32, 39.15
FOOT = (15.7-23.7j, 15.7-29.1j)
ANCHOR = (13-19.5j, 18.3-19.5j)
PAWL_TOP = 43.55
PILOT_M2 = .8
STOP_RADIUS = 2.35


def turn(point, degrees):
    angle = math.radians(degrees)
    return point*complex(math.cos(angle), math.sin(angle))


def mount(solid, degrees):
    return place(spin(solid, degrees), TAKEUP)


def screw(size, length, site, level):
    flipped = button(size, length).rotate((0, 0, 0), (1, 0, 0), 180)
    return flipped.translate((site.real, site.imag, level))


def drum_drive():
    spindle = shaft(35).fuse(pin(0, 35.35, 39.45, PIVOT), pin(0, 39.45, 50, 4))
    return place(spindle.cut(pin(0, 15, 51, 1.68), *[pin(site, 36.25, 40, 2) for site in DOGS]).clean(), TAKEUP)


def clutch():
    rim = ring(0, 49.95, 53.25, 11.2, 4.65).fuse(ring(0, 53.25, 62.35, 11.2, 6.95))
    lip = ring(0, 62.1, 64.8, 13.35, 6.95)
    lip = rounded(lip, ">Z", .8)
    return place(rim.fuse(lip, *[pin(site, 36.55, 50, 1.82) for site in DOGS]).clean(), TAKEUP)


def ratchet():
    rim = []
    for tooth in range(TEETH):
        top = PARK_ANGLE+PAWL_ANGLE+tooth*360/TEETH
        for degree, radius in ((0, TIP), (2, TIP), (360/TEETH, ROOT)):
            point = turn(radius, top+degree)
            rim.append((point.real, point.imag))
    wheel = prism(rim, 39.45, 44.25)
    teeth = []
    for tooth in range(BRAKE_TEETH):
        start = -90+tooth*360/BRAKE_TEETH
        for degree, radius in ((0, BRAKE_ROOT), (8, BRAKE_TIP), (10, BRAKE_TIP)):
            point = turn(radius, start+degree)
            teeth.append((point.real, point.imag))
    brake = prism(teeth, 53.6, 59.2)
    grip = pin(0, 44.25, 53.6, 14).cut(*[
        pin(turn(14.65, 15*index), 44, 54, 1.35) for index in range(24)])
    hub = wheel.fuse(grip, brake).cut(pin(0, 49.75, 61, 11.6))
    return place(hub.cut(pin(0, 39, 51, 4.16), *[pin(site, 39, 50, 2) for site in DOGS]), TAKEUP)


def foot(bottom, top):
    return rounded(block(12.25, 19.15, -32, -20.75, bottom, top), "|Z", 1.6)


def anchor(bottom, top):
    return rounded(block(10.6, 20.7, -22, -17, bottom, top), "|Z", 1.6)


def pawl(fixed=False):
    beam = [(14.5, -21), (15.8, -21), (15.8, 0), (12.05, 0), (13.65, -2.3), (14.5, -3)]
    finger = prism(beam, 39.85, PAWL_TOP)
    pad = anchor if fixed else foot
    return pad(HIGH, PAWL_TOP).fuse(finger).cut(
        *[pin(site, HIGH-1, PAWL_TOP+1, 1.12) for site in (ANCHOR if fixed else FOOT)]).clean()


def seat(bottom):
    pad = anchor(bottom, HIGH)
    return pad.cut(*[pin(site, 35.15, 40, PILOT_M2) for site in ANCHOR])


def carrier_stops():
    front = turn(complex(16.5, 6+STOP_RADIUS), LIMIT_ANGLE)
    rear = turn(complex(18, -8-STOP_RADIUS), PARK_ANGLE)
    shelf = rounded(block(100, 117, 19, 38.5, 29, 35), "|Z", 4)
    pedestal = mount(seat(30), HOLD_ANGLE)
    return [shelf, pedestal, *[pin(TAKEUP+site, 32, HIGH, STOP_RADIUS) for site in (rear, front)]]


def lever():
    eye = pin(0, LOW, HIGH, 14.3)
    arm = block(10, 39, -8, 6, LOW, HIGH)
    thumb = rounded(block(37, 44, -10, 3, LOW, 50), "|Z", 3)
    thumb = rounded(thumb, ">Z", 1.2)
    web = prism([(23, -6), (32, -13), (36, -7), (36, -5), (23, -5)], LOW, HIGH)
    part = eye.fuse(arm, thumb, web, spin(foot(LOW, HIGH), PAWL_ANGLE))
    part = part.cut(pin(0, LOW-1, HIGH+1, PIVOT+.2),
                    *[pin(turn(site, PAWL_ANGLE), LOW-1, HIGH+1, PILOT_M2) for site in FOOT])
    for level in (41, 44, 47):
        groove = pin(0, -12, 12, .75).rotate((0, 0, 0), (1, 0, 0), 90)
        part = part.cut(groove.translate((44.25, 0, level)))
    return part.clean()


def mechanism(add):
    add("wind_drive", drum_drive(), PRINT, "rail")
    add("wind_knob", ratchet(), PRINT, "ebony")
    stem = ring(TAKEUP, 50, 57.25, 4.42, 1.7)
    cap = ring(TAKEUP, 57.25, 60.75, 6.55, 1.7)
    add("wind_cap", stem.fuse(cap).clean(), PRINT, "slide")
    add("clutch", clutch(), PRINT, "graphite")
    add("wind_M3x50", screw(3, 50, TAKEUP, 60.75), BUY, "notch")
    add("lever", mount(lever(), PARK_ANGLE), PRINT, "graphite")
    for label, angle, sites in (("pump", PARK_ANGLE+PAWL_ANGLE, FOOT), ("hold", HOLD_ANGLE, ANCHOR)):
        add(label+"_pawl", mount(pawl(label=="hold"), angle), PRINT, "slide")
        for index, site in enumerate(sites):
            position = TAKEUP+turn(site, angle)
            add(f"{label}_M2x8_{index}", screw(2, 8, position, PAWL_TOP), BUY, "notch")
