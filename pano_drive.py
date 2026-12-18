"""Film-driven 27-perf stop, ten-position external Geneva and wind shafts."""
import math

import cadquery as cq

from body import BUY, PRINT, block, pin, rounded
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
PARK = 71 - 31j
STOW = 89 - 31.5j
HOLES = (17-30.5j, 17+18j, 81+18j, 101-28j)
LIFT = 3.5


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
    slit = block(-8, 8, -.55, .55, -11, 11)
    mouth = prism([(-7, -2), (-4.8, -.55), (-4.8, .55), (-7, 2)], -11, 11)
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
    for center, name, drum, drive, level in (
        (METER, "meter", meter(), gear(SMALL), DECK),
        (TAKEUP, "wind", spool(), knob(14).cut(arrow()), 35)
    ):
        top = 41.25
        driver = drive.fuse(shaft(level)).cut(pin(0, 15, top+1, 1.68), pin(0, top, 45, 3.25)).clean()
        add(name+"_drum", place(drum, center), PRINT, "trim")
        add(name+"_drive", place(driver, center), PRINT, "cam")
        bolt = button(3, 30).rotate((0, 0, 0), (1, 0, 0), 180)
        add(name+"_M3x30", place(bolt.translate((0, 0, top)), center), BUY, "metal")
        add(name+"_pin_4x20", pin(center, -35, -15, 2), BUY, "metal")
    fork = pin(0, 15.6, 35.35, JOURNAL).cut(block(-1.37, 1.37, -5, 5, 14, 21.8))
    grip = rounded(block(-11, 11, -2.5, 2.5, 42, 48), "|Z", 2.3)
    rewind = fork.fuse(pin(0, 33, 35.35, 6.1), knob(13).cut(arrow(True)), grip).clean()
    add("rewind", place(rewind, SUPPLY), PRINT, "cam")


def driver():
    wheel = gear(LARGE)
    cam = pin(0, CAM, STAR-.35, CAM_RADIUS)
    notch = block(-2.2, 1.45, -18, -13.35, CAM-1, STAR)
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
    low, high = CAM+.3, STAR-.6
    blade = block(69, 102, -25, -23.5, low, high)
    toe = block(DRIVER.real-1.2, DRIVER.real+1.2, -24.5, DRIVER.imag-13.9, low, high)
    foot = block(96, 105, -32, -22, low, high)
    pull = block(67, 75, -40, -24, low, high)
    tab = rounded(block(64, 78, -41, -37, low, high), "|Z", 1.5)
    latch = blade.fuse(foot, toe, pull, tab).clean()
    return latch.cut(pin(PARK+LIFT*1j, low-1, high+1, PILOT_M3),
                     pin(HOLES[-1], low-1, high+1, 1.7))


def casing():
    base = rounded(block(12, 106, -35, 22.95, 35, DECK), "|Z", 4)
    base = base.cut(block(11, 107, -36, -9.9, 34, 35.45))
    lid = rounded(block(12, 106, -35, 22.95, DECK, TOP), "|Z", 4)
    cavity = block(13.9, 104.1, -33, 21.3, DECK-1, CEILING)
    slot = block(64, 78, -36, -32, DECK-1, STAR)
    center = DIAL.imag-DIGITS
    window = (cq.Workplane("XY", origin=(DIAL.real, center-.5, CEILING-.1)).rect(7, 9)
              .workplane(offset=TOP-CEILING+.2).center(0, -2).rect(9, 14).loft(ruled=True).val())
    lid = lid.cut(cavity, slot, window, pin(METER, DECK-1, CAM+.5, 10))
    for site in HOLES:
        base = base.fuse(pin(site, DECK, CAM+.3, 3.6))
        base = base.cut(pin(site, 36.5, CAM+.4, PILOT_M3))
        lid = lid.cut(pin(site, DECK-1, CAM+.3, 3.8))
        lid = lid.fuse(pin(site, STAR-.6 if site == HOLES[-1] else CAM+.3, CEILING, 3.6))
        lid = lid.cut(pin(site, DECK-1, TOP+1, 1.7))
    lid = lid.cut(block(95.8, 105.2, -32.2, -21.8, DECK-1, STAR-.6))
    lid = lid.fuse(pin(STOW, 43, CEILING, 3.2)).cut(pin(STOW, 43.5, TOP+1, PILOT_M3))
    for site in (DRIVER, DIAL):
        base = base.cut(pin(site, DECK-2.6, DECK+1, 1.5))
        lid = lid.cut(pin(site, CEILING-1, TOP-.4, 1.62))
    park_slot = cq.Workplane("XY", origin=(PARK.real, PARK.imag, STAR-1)).slot2D(5.6, 3.5).extrude(10)
    lid = lid.cut(park_slot.val())
    return base.clean(), lid.clean()


def gearbox(add):
    deck, lid = casing()
    add("housing", lid, PRINT, "graphite")
    add("latch", release(), PRINT, "switch")
    add("frame_54T", place(driver(), DRIVER), PRINT, "brass")
    add("counter", place(geneva(), DIAL), PRINT, "ivory")
    for index, site in enumerate((DRIVER, DIAL)):
        add(f"axis_{index}_3x18", pin(site, DECK-2.6, DECK+15.4, 1.5), BUY, "metal")
    screw = button(3, 10).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, TOP))
    add("park_M3x10", place(screw, STOW), BUY, "metal")
    for index, site in enumerate(HOLES):
        bolt = button(3, 16).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, TOP))
        add(f"housing_M3x16_{index}", place(bolt, site), BUY, "metal")
    return deck
