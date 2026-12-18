"""Enclosed short-throw side lever with an axially sliding scalloped wheel."""
import math

from body import BUY, PRINT, block, pin, ring, rounded
from fasteners import button
from pano35 import DECK, TAKEUP
from pano_drive import TOP, place, prism, shaft, shoulder, spin

PARK_ANGLE = 0
LIMIT_ANGLE = 62
PAWL_ANGLE = -85
HOLD_ANGLE = 155
TEETH = 18
ROOT, TIP = 9.65, 11.1
BRAKE_TEETH = 36
BRAKE_ROOT, BRAKE_TIP = 10.6, 12.6
DOGS = (-6.05, 6.05)
CLUTCH_TRAVEL = 3.85
PIVOT = 8.6
LOW, HIGH = 42.75, 45.4
PAWL_LOW, PAWL_HIGH = 39.55, 42.38
ENTRY, EXIT = -48, -33
SHAFT_TOP = 55.3


def turn(point, degrees):
    angle = math.radians(degrees)
    return point*complex(math.cos(angle), math.sin(angle))


def mount(solid, degrees=0):
    return place(spin(solid, degrees), TAKEUP)


def screw(size, length, site, level):
    flipped = button(size, length).rotate((0, 0, 0), (1, 0, 0), 180)
    return flipped.translate((site.real, site.imag, level))


def sector(inner, outer, start, end, bottom, top):
    steps = math.ceil((end-start)/3)
    angles = [start+(end-start)*index/steps for index in range(steps+1)]
    points = [turn(outer, angle) for angle in angles] + [turn(inner, angle) for angle in reversed(angles)]
    return prism([(point.real, point.imag) for point in points], bottom, top)


def drum_drive():
    spindle = shaft(DECK).fuse(pin(0, DECK+.35, 35.2, 9.4), pin(0, 35.2, SHAFT_TOP-1.95, 3.45))
    return place(spindle.cut(pin(0, 15, 56, 1.68), *[pin(site, 32, 36, 1.79) for site in DOGS]).clean(), TAKEUP)


def clutch():
    rim = pin(0, 49.5, 54.7, 14.45).cut(*[
        pin(turn(16.4, 30*index), 49, 55, 3.15) for index in range(12)])
    rim = rounded(rim, "|Z", .8)
    rim = rounded(rounded(rim, ">Z", .7), "<Z", .55)
    button_ring = rim.fuse(pin(0, TOP+.3, 50, 11.15), *[pin(site, 32.35, 48, 1.6) for site in DOGS])
    return place(button_ring.cut(pin(0, 47, 56, 3.69), pin(0, 49.5, 56, 5.42)).clean(), TAKEUP)


def ratchet():
    rim = []
    for tooth in range(TEETH):
        top = PAWL_ANGLE+tooth*360/TEETH
        for degree, radius in ((0, TIP), (2, TIP), (360/TEETH, ROOT)):
            point = turn(radius, top+degree)
            rim.append((point.real, point.imag))
    wheel = prism(rim, 39.3, 42.48)
    teeth = []
    for tooth in range(BRAKE_TEETH):
        start = -90+tooth*360/BRAKE_TEETH
        for degree, radius in ((0, BRAKE_ROOT), (8, BRAKE_TIP), (10, BRAKE_TIP)):
            point = turn(radius, start+degree)
            teeth.append((point.real, point.imag))
    brake = prism(teeth, 35.42, 39.3)
    hub = wheel.fuse(brake, pin(0, 42.48, 47.65, PIVOT))
    return place(hub.cut(pin(0, 35, 48, 3.65), *[pin(site, 35, 48, 1.79) for site in DOGS]), TAKEUP)


def pawl():
    leaf = sector(11.98, 13.14, -78, 0, PAWL_LOW, PAWL_HIGH)
    nib = prism([(9.82, 0), (12.7, 0), (12.5, -3.2), (11.54, -3)], PAWL_LOW, PAWL_HIGH)
    return leaf.fuse(nib).clean()


def lever():
    eye = ring(0, LOW, HIGH, 14.95, PIVOT+.2)
    arm = sector(12, 27, ENTRY, EXIT, LOW, HIGH)
    handle = rounded(block(17.9, 23.25, -26.3, -11.6, 39, 46.6), "|Z", 2.55)
    handle = rounded(rounded(handle, ">Z", .9), "<Z", .9)
    for reach in (-22, -19, -16):
        handle = handle.cut(pin(23.63+reach*1j, 38, 47, .84))
    root = sector(11.65, 14.55, -86, -70, PAWL_LOW, LOW)
    spring = spin(root.fuse(pawl()), PAWL_ANGLE)
    return mount(eye.fuse(arm, handle, spring).clean())


def enclose(deck, lid, add):
    slot = sector(13, 32, ENTRY, EXIT+LIMIT_ANGLE, DECK-1, HIGH+.18)
    lid = lid.cut(mount(slot), pin(TAKEUP, 45, 49, PIVOT+.28))
    fence = shoulder(DECK, LOW-.2).cut(shoulder(DECK-1, LOW, 1.9))
    fence = fence.intersect(mount(sector(13, 32, ENTRY+.6, EXIT+LIMIT_ANGLE-.6, DECK-1, HIGH)))
    anchor = sector(13.05, 15.35, -91, -70, DECK, PAWL_HIGH)
    head = sector(11.7, 14, -86, -70, PAWL_LOW, PAWL_HIGH)
    foot = sector(13.35, 15.05, -89, -72, DECK-3, DECK)
    upright = mount(anchor.fuse(head, pawl(), foot).clean(), HOLD_ANGLE)
    add("hold_pawl", upright, PRINT, "rail")
    socket = mount(sector(13.18, 15.22, -89.7, -71.3, DECK-3.2, DECK+.2), HOLD_ANGLE)
    return deck.fuse(fence).clean(), lid.clean(), socket


def mechanism(add):
    add("wind_drive", drum_drive(), PRINT, "rail")
    add("wind_knob", ratchet(), PRINT, "slide")
    hat = ring(TAKEUP, SHAFT_TOP-1.95, SHAFT_TOP+1.95, 5.13, 1.7).cut(pin(TAKEUP, SHAFT_TOP, 58, 3.12))
    add("wind_cap", rounded(hat.clean(), ">Z", .42), PRINT, "ebony")
    add("clutch", clutch(), PRINT, "graphite")
    add("wind_M3x45", screw(3, 45, TAKEUP, SHAFT_TOP), BUY, "notch")
    add("lever", lever(), PRINT, "slide")
