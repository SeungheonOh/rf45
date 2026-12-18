"""Film-driven 27-perf stop, ten-position external Geneva and wind shafts."""
import math

import cadquery as cq

from body import BUY, PRINT, block, pin, ring, rounded
from fasteners import button
from pano35 import (CORE, DECK, JOURNAL, METER, PERFS, PILOT_M3, RADIUS, ROW,
                    SUPPLY, TAKEUP)

SMALL, LARGE = 24, 54
MODULE = 2*28.8/(SMALL+LARGE)
LINE = math.radians(210)
DRIVER = METER + MODULE*(SMALL+LARGE)/2 * complex(math.cos(LINE), math.sin(LINE))
STEPS = 10
CENTERS = 27.5
CRANK = CENTERS * math.sin(math.pi/STEPS)
DIAL = DRIVER - CENTERS
LOCK = 5.1
STUD = 1.23
SLOT = 1.46
RIM = 25.4
DIGITS = 13
GEAR = DECK + .35
CAM = GEAR + 4
STAR = CAM + 4.25
CEILING = STAR + 4.35
TOP = CEILING + 3
CAM_RADIUS = 16
PARK = 50 - 39.25j
HOLES = (-4-30.5j, -4+18j, 60+18j, 80-28j)
LIFT = 3.5
PARK_LIFT = 3
GUIDES = (61-17.5j, 75-7j)
SLIDE = TOP+.25
PARK_HEIGHT = SLIDE-4.5


def place(shape, center):
    return shape.translate((center.real, center.imag, 0))


def spin(shape, degrees):
    return shape.rotate((0, 0, 0), (0, 0, 1), degrees)


def polar(radius, angle):
    return radius*math.cos(angle), radius*math.sin(angle)


def prism(points, low, high):
    return cq.Workplane("XY", origin=(0, 0, low)).polyline(points).close().extrude(high-low).val()


def outline(teeth):
    pitch = MODULE*teeth/2
    pressure = math.radians(20)
    base = pitch*math.cos(pressure)
    root = pitch - 1.3*MODULE
    outside = pitch + MODULE
    half = (math.pi*MODULE/4 - .055)/pitch + math.tan(pressure) - pressure
    start = max(base, root)
    flank = []
    for index in range(7):
        radius = start + (outside-start)*index/6
        roll = math.acos(min(1., base/radius))
        flank.append((radius, half - math.tan(roll) + roll))
    if start > root:
        flank.insert(0, (root, half))
    for tooth in range(teeth):
        angle = math.tau*tooth/teeth
        for radius, offset in flank:
            yield polar(radius, angle-offset)
        for radius, offset in reversed(flank):
            yield polar(radius, angle+offset)
        yield polar(root, angle+math.pi/teeth)


def gear(teeth):
    phase = math.degrees(LINE)
    if teeth == LARGE:
        phase += 180 + 180/teeth
    return spin(prism(list(outline(teeth)), GEAR, CAM), phase)


def key(low, high, gap=0):
    return pin(0, low, high, 3.35+gap).cut(block(2.25+gap, 5, -5, 5, low-1, high+1))


def rotor(part):
    return part.cut(key(15.85, 21, .15), pin(0, 10, 17, PILOT_M3), pin(0, -21, -13, 2.13))


def shaft(top):
    journal = pin(0, 19.8, top+.35, JOURNAL)
    return journal.fuse(key(16, 19.8), pin(0, top-2, top+.35, 6.1))


def meter():
    barrel = pin(0, -19.8, 19.8, RADIUS-.6)
    rims = [pin(0, low, high, RADIUS) for low, high in ((-17.7, -12.35), (12.35, 17.7))]
    teeth = []
    for row in (-ROW, ROW):
        lug = prism([(-.68, .35-RADIUS), (.68, .35-RADIUS),
                     (.36, -RADIUS-1.16), (-.36, -RADIUS-1.16)], row-.88, row+.88)
        teeth.extend(spin(lug, index*360/PERFS) for index in range(PERFS))
    return rotor(barrel.fuse(*rims).fuse(*teeth).clean())


def spool():
    barrel = pin(0, -19.8, 19.8, CORE)
    flanges = [pin(0, low, high, 12.6) for low, high in ((-19.8, -17.9), (17.9, 19.8))]
    slit = block(-8, 8, -.55, .55, -10, 10)
    mouth = prism([(-7, -2), (-4.8, -.55), (-4.8, .55), (-7, 2)], -10, 10)
    return rotor(barrel.fuse(*flanges).cut(slit, mouth).clean())


def knob(radius):
    points = [polar(radius - (index%4 in (1, 2))*.85, math.tau*index/96) for index in range(96)]
    return prism(points, 35.35, 43.35)


def arrow(reverse=False):
    angles = [math.radians(degree) for degree in range(-155, -44, 5)]
    path = [polar(9.95, angle) for angle in angles]
    path += [(7.75, -7.75), (7.9, -3.9), (5.1, -5.1)]
    path += [polar(8.55, angle) for angle in reversed(angles)]
    outline = prism(path, 42.6, 44)
    return outline.mirror("YZ") if reverse else outline


def winding(add):
    top = 41.25
    driver = gear(SMALL).fuse(shaft(DECK)).cut(pin(0, 15, top+1, 1.68), pin(0, top, 45, 3.25)).clean()
    add("meter_drive", place(driver, METER), PRINT, "cam")
    bolt = button(3, 30).rotate((0, 0, 0), (1, 0, 0), 180)
    add("meter_M3x30", place(bolt.translate((0, 0, top)), METER), BUY, "metal")
    for center, name, drum in ((METER, "meter", meter()), (TAKEUP, "wind", spool())):
        add(name+"_drum", place(drum, center), PRINT, "trim")
        add(name+"_pin_4x20", pin(center, -35, -15, 2), BUY, "metal")
    fork = pin(0, 15.6, 35.35, JOURNAL).cut(block(-1.37, 1.37, -5, 5, 14, 21.8))
    fork = fork.fuse(pin(0, 22.3, 24.5, 5.7), key(35.35, 40)).cut(pin(0, 29, 41, PILOT_M3))
    grip = rounded(block(-11, 11, -2.5, 2.5, 42, 48), "|Z", 2.3)
    rewind = knob(13).cut(arrow(True)).fuse(grip, pin(0, 42, 48, 4))
    rewind = rewind.cut(key(35, 40.2, .15), pin(0, 39, 49, 1.7), pin(0, 45, 49, 3.15))
    screw = button(3, 14).rotate((0, 0, 0), (1, 0, 0), 180)
    add("fork", place(fork.clean(), SUPPLY), PRINT, "notch")
    add("rewind", place(rewind.clean(), SUPPLY), PRINT, "graphite")
    add("fork_M3x14", place(screw.translate((0, 0, 45)), SUPPLY), BUY, "notch")


def driver():
    wheel = gear(LARGE)
    cam = pin(0, CAM, STAR-.35, CAM_RADIUS)
    notch = prism([(-1.35, -18), (-1.35, -12.3), (3, -12.3), (10, -15), (10, -18)],
                  CAM-1, STAR)
    lock = pin(0, STAR-.35, STAR+4, LOCK)
    sector = [(0, 0), *[polar(10, math.radians(angle)) for angle in range(-75, 76, 15)]]
    lock = lock.cut(prism(sector, STAR-.5, STAR+5))
    crank = pin(CRANK, STAR-.35, STAR+3.8, STUD)
    thrust = pin(0, DECK+.12, GEAR, 4.5)
    lip = pin(0, STAR+4, CEILING-.12, 4).cut(prism(sector, STAR+3, CEILING))
    return wheel.fuse(thrust, cam.cut(notch), lock, lip, crank).cut(pin(0, DECK, CEILING, 1.63)).clean()


def numeral(number):
    segments = ("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    bars = []
    for key, xpos, ypos in (("a", 0, 2.4), ("b", 1.4, 1.2), ("c", 1.4, -1.2),
                            ("d", 0, -2.4), ("e", -1.4, -1.2), ("f", -1.4, 1.2), ("g", 0, 0)):
        if key in segments[number]:
            wide, high = (1.37, .35) if xpos == 0 else (.35, 1.16)
            bars.append(block(xpos-wide, xpos+wide, ypos-high-DIGITS, ypos+high-DIGITS, STAR+3.35, STAR+5))
    return spin(bars[0].fuse(*bars[1:]), -number*360/STEPS)


def geneva():
    wheel = pin(0, STAR, STAR+4, RIM)
    pocket = pin(CENTERS, STAR-1, STAR+5, LOCK+.25)
    slot = block(CENTERS-CRANK-SLOT-.25, 28, -SLOT, SLOT, STAR-1, STAR+5)
    for index in range(STEPS):
        angle = index*360/STEPS
        wheel = wheel.cut(spin(pocket, angle), spin(slot, angle+180/STEPS), numeral(index))
    hub = pin(0, DECK+.12, CEILING-.12, 3.7)
    return wheel.fuse(hub).cut(pin(0, DECK, CEILING, 1.64)).clean()


def release():
    high = SLIDE+4
    beam = prism([(46,-24), (58.5,-24), (70,-20), (102,-20), (102,-9), (81,-9),
                  (81,2), (69,2), (69,-9), (54,-9), (46,-15)], SLIDE, high)
    feeler = pin(DRIVER-14.6j, CAM+.65, SLIDE, .95)
    pull = block(46, 53.5, PARK.imag, -22, SLIDE, high)
    tab = pin(PARK, SLIDE, high, 4)
    dog = prism([(98,-19), (105,-19), (105,-5), (102.8,-3.25),
                 (101.8,-1.85), (101,-1.85), (101,-4), (98,-6)], SLIDE, high)
    latch = beam.fuse(feeler, pull, tab, dog, pin(PARK, PARK_HEIGHT, SLIDE, 2.6)).clean()
    for site in GUIDES:
        slot = (cq.Workplane("XY", origin=(site.real, site.imag+LIFT/2, SLIDE-1))
                .slot2D(6.3+LIFT, 6.3, 90).extrude(6).val())
        latch = latch.cut(slot)
    return rounded(latch, ">Z", .4).cut(pin(PARK, PARK_HEIGHT-1, high-.8, PILOT_M3))


def park_switch():
    tab = rounded(block(-7.25, 7.25, -4, 4, PARK_HEIGHT+.2, SLIDE-.2), "|Z", 1.7)
    tab = rounded(tab, "<Z", .55)
    return place(tab.cut(pin(0, PARK_HEIGHT, SLIDE, 2.82)), PARK)


def return_leaf(lift=0):
    heel = block(75, 84, -32, -25, TOP, TOP+4)
    tip = -24-lift
    end = block(54.5, 57, tip-2.6, tip, TOP+.25, TOP+3.75)
    edge = [(76, -28.6), (74, -28.6), (64, -27.8), (56, tip-2.2)]
    leaf = (cq.Workplane("XY", origin=(0, 0, TOP+.25)).moveTo(*edge[0])
            .bezier(edge[1:], includeCurrent=True).lineTo(77, tip-.9)
            .bezier([(64,-26.5), (74,-27.3), (76,-27.3)], includeCurrent=True)
            .close().extrude(3.5).val())
    return heel.fuse(leaf, end).cut(pin(HOLES[-1], TOP-1, TOP+5, 1.7)).clean()


def casing():
    base = rounded(block(-9, 85, -35, 22.65, 35, DECK), "|Z", 7)
    base = base.cut(block(-10, 86, -36, -9.9, 34, 35.45))
    lid = rounded(block(-9, 85, -35, 22.65, DECK, TOP), "|Z", 7)
    lid = rounded(lid, ">Z", 1.35)
    cavity = rounded(block(-7.1, 83.1, -33, 21.3, DECK-1, CEILING), "|Z", 5)
    slot = block(47.7, 50.4, -25, -18, CEILING-1, TOP+1)
    center = DIAL.imag-DIGITS
    window = (cq.Workplane("XY", origin=(DIAL.real, center-.5, CEILING-.1)).rect(7, 9)
              .workplane(offset=TOP-CEILING+.2).center(0, -2).rect(9, 14).loft(ruled=True).val())
    lid = lid.cut(cavity, slot, window, pin(METER, DECK-1, CAM+.5, 10))
    for site in HOLES:
        base = base.fuse(pin(site, DECK, CAM+.3, 3.6))
        base = base.cut(pin(site, 36.5, CAM+.4, PILOT_M3))
        lid = lid.cut(pin(site, DECK-1, CAM+.3, 3.8))
        lid = lid.fuse(pin(site, CAM+.3, CEILING, 3.6))
        lid = lid.cut(pin(site, DECK-1, TOP+1, 1.7))
        if site != HOLES[-1]:
            lid = lid.cut(pin(site, TOP-1.8, TOP+1, 3.1))
    lid = lid.fuse(block(74, 84, -33.5, -32.15, TOP, TOP+2.8),
                   block(74, 84, -24.85, -23.6, TOP, TOP+2.8))
    for site in GUIDES:
        lid = lid.fuse(pin(site, 47, CEILING, 4)).cut(pin(site, 47.45, TOP+1, PILOT_M3))
    for site in (DRIVER, DIAL):
        base = base.cut(pin(site, DECK-2.6, DECK+1, 1.5))
        lid = lid.cut(pin(site, CEILING-1, TOP-.4, 1.62))
    return base.clean(), lid.clean()


def gearbox(add):
    deck, lid = casing()
    add("housing", lid, PRINT, "graphite")
    add("latch", release(), PRINT, "slide")
    add("park_tab", park_switch(), PRINT, "switch")
    add("park_M3x6", place(button(3, 6).translate((0, 0, PARK_HEIGHT)), PARK), BUY, "notch")
    add("return_leaf", return_leaf(), PRINT, "ebony")
    for index, site in enumerate(GUIDES):
        cap = rounded(ring(site, TOP+4.5, TOP+8.3, 5, 1.68), ">Z", .55)
        guide = ring(site, TOP, TOP+4.5, 3, 1.68).fuse(cap).cut(pin(site, TOP+6.5, TOP+9, 3.1)).clean()
        add(f"slide_guide_{index}", guide, PRINT, "ebony")
        screw = button(3, 12).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, TOP+6.5))
        add(f"guide_M3x12_{index}", place(screw, site), BUY, "notch")
    add("frame_54T", place(driver(), DRIVER), PRINT, "brass")
    add("counter", place(geneva(), DIAL), PRINT, "ivory")
    for index, site in enumerate((DRIVER, DIAL)):
        add(f"axis_{index}_3x18", pin(site, DECK-2.6, DECK+15.4, 1.5), BUY, "metal")
    for index, site in enumerate(HOLES):
        length = 20 if site == HOLES[-1] else 14
        level = TOP+4 if site == HOLES[-1] else TOP-1.8
        bolt = button(3, length).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, level))
        add(f"housing_M3x{length}_{index}", place(bolt, site), BUY, "notch")
    return deck
