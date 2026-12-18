"""Film-driven 27-perf stop, ten-position external Geneva and wind shafts."""
import math

import cadquery as cq

from body import BUY, PRINT, block, pin, rounded, smooth_shell
from fasteners import button
from pano35 import (CORE, DECK, JOURNAL, METER, PERFS, PILOT_M3, RADIUS, ROW,
                    SUPPLY, TAKEUP)

SMALL, LARGE = 20, 45
MODULE = .64
LINE = math.radians(186.5)
DRIVER = METER + MODULE*(SMALL+LARGE)/2 * complex(math.cos(LINE), math.sin(LINE))
STEPS = 10
CENTERS = 19.1
CRANK = CENTERS * math.sin(math.pi/STEPS)
DIAL = DRIVER - CENTERS
LOCK = 3.55
STUD = .93
SLOT = 1.16
RIM = 17.6
DIGITS = 8.6
GEAR = DECK + .35
CAM = GEAR + 3.6
STAR = 39.75
CEILING = STAR + 4.35
TOP = 47.5
CAM_RADIUS = 11.9
PARK = 54 - 22.75j
HOLES = (15.5-5j, 17+22j, 69+24j, 86+24j, 109-6j)
LIFT = 3.5
PARK_LIFT = 3
GUIDES = (69-7j, 86-7j)
SLIDE = 36.55
PARK_HEIGHT = 43.25
HIGH = 39.15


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


def scallop(radius, low, high, count):
    def rim(inset):
        points = []
        for index in range(count*8):
            angle = math.tau*index/(count*8)
            reach = radius-inset-1.48*math.cos(angle*count/2)**4
            points.append(complex(*polar(reach, angle)))
        return points
    edge, face = rim(0), rim(1.5)
    rows = [(low, face), (low, edge), (low+1.45, edge),
            (high-1.45, edge), (high, edge), (high, face)]
    return smooth_shell(rows, [0, .3, .7, 1]).rotate((0, 0, 0), (1, 0, 0), 90)


def rewind_grip():
    bar = rounded(block(-11, 11, -4.15, 4.15, 42, 48), "|Z", 4)
    bar = rounded(bar, ">Z", 2.15)
    wheel = scallop(13, 35.35, 43.35, 12)
    knob = wheel.fuse(bar).Solids()[0]
    heel = [edge for edge in knob.Edges() if abs(edge.Center().z-43.35) < 1e-5
            and edge.geomType() == "LINE"]
    return knob.fillet(.55, heel).cut(arrow(True))


def arrow(reverse=False):
    angles = [math.radians(degree) for degree in range(-155, -44, 5)]
    path = [polar(9.95, angle) for angle in angles]
    path += [(7.75, -7.75), (7.9, -3.9), (5.1, -5.1)]
    path += [polar(8.55, angle) for angle in reversed(angles)]
    outline = prism(path, 42.6, 44)
    return outline.mirror("YZ") if reverse else outline


def winding(add):
    top = 33.4
    driver = gear(SMALL).fuse(shaft(DECK)).cut(pin(0, 15, top+1, 1.68), pin(0, top, 45, 3.25)).clean()
    add("meter_drive", place(driver, METER), PRINT, "cam")
    bolt = button(3, 22).rotate((0, 0, 0), (1, 0, 0), 180)
    add("meter_M3x22", place(bolt.translate((0, 0, top)), METER), BUY, "metal")
    for center, name, drum in ((METER, "meter", meter()), (TAKEUP, "wind", spool())):
        add(name+"_drum", place(drum, center), PRINT, "trim")
        add(name+"_pin_4x20", pin(center, -35, -15, 2), BUY, "metal")
    fork = pin(0, 15.6, 35.35, JOURNAL).cut(block(-1.37, 1.37, -5, 5, 14, 21.8))
    fork = fork.fuse(pin(0, 22.3, 24.5, 5.7), key(35.35, 40)).cut(pin(0, 29, 41, PILOT_M3))
    rewind = rewind_grip()
    rewind = rewind.cut(key(35, 40.2, .15), pin(0, 39, 49, 1.7), pin(0, 45, 49, 3.15))
    screw = button(3, 14).rotate((0, 0, 0), (1, 0, 0), 180)
    add("fork", place(fork.clean(), SUPPLY), PRINT, "notch")
    add("rewind", place(rewind.clean(), SUPPLY), PRINT, "graphite")
    add("fork_M3x14", place(screw.translate((0, 0, 45)), SUPPLY), BUY, "notch")


def driver():
    wheel = gear(LARGE)
    cam = pin(0, CAM, STAR-.35, CAM_RADIUS)
    notch = prism([(-1.35, -14), (-1.35, -8.2), (3, -8.2), (10, -11), (10, -14)],
                  CAM-1, STAR)
    lock = pin(0, STAR-.35, STAR+4, LOCK)
    sector = [(0, 0), *[polar(10, math.radians(angle)) for angle in range(-75, 76, 15)]]
    lock = lock.cut(prism(sector, STAR-.5, STAR+5))
    crank = pin(CRANK, STAR-.35, STAR+3.8, STUD)
    thrust = pin(0, DECK+.12, GEAR, 4.5)
    lip = pin(0, STAR+4, CEILING-.12, 3).cut(prism(sector, STAR+3, CEILING))
    return wheel.fuse(thrust, cam.cut(notch), lock, lip, crank).cut(pin(0, DECK, CEILING, 1.63)).clean()


def numeral(number):
    segments = ("abcdef", "bc", "abdeg", "abcdg", "bcfg", "acdfg", "acdefg", "abc", "abcdefg", "abcdfg")
    bars = []
    for key, xpos, ypos in (("a", 0, 2.4), ("b", 1.4, 1.2), ("c", 1.4, -1.2),
                            ("d", 0, -2.4), ("e", -1.4, -1.2), ("f", -1.4, 1.2), ("g", 0, 0)):
        if key in segments[number]:
            wide, high = (1.37, .35) if xpos == 0 else (.35, 1.16)
            bars.append(block(.76*(xpos-wide), .76*(xpos+wide), .76*(ypos-high)-DIGITS,
                              .76*(ypos+high)-DIGITS, STAR+3.35, STAR+5))
    return spin(bars[0].fuse(*bars[1:]), -number*360/STEPS)


def geneva():
    wheel = pin(0, STAR, STAR+4, RIM)
    pocket = pin(CENTERS, STAR-1, STAR+5, LOCK+.25)
    slot = block(CENTERS-CRANK-SLOT-.25, 28, -SLOT, SLOT, STAR-1, STAR+5)
    for index in range(STEPS):
        angle = index*360/STEPS
        wheel = wheel.cut(spin(pocket, angle), spin(slot, angle+180/STEPS), numeral(index))
    hub = pin(0, DECK+.12, CEILING-.12, 3)
    return wheel.fuse(hub).cut(pin(0, DECK, CEILING, 1.64)).clean()


def release():
    beam = prism([(50,-10.8), (89,-10.8), (89,-8), (104,-8), (104,-4), (102.7,-1.7), (101.8,.15),
                  (101,.15), (101,-2.4), (98,-4), (95,-4), (95,-.4), (64,-.4),
                  (64,-6.8), (50,-6.8)], SLIDE, HIGH)
    sense = DRIVER-10.5j
    tongue = block(sense.real-.95, sense.real+.95, -8, sense.imag, SLIDE, HIGH)
    stem = block(50, 58, PARK.imag, -9, SLIDE, HIGH)
    latch = beam.fuse(tongue, pin(sense, SLIDE, HIGH, .95), stem, pin(PARK, SLIDE, HIGH, 4),
                      pin(PARK, HIGH, PARK_HEIGHT, 2.22)).clean()
    for site in GUIDES:
        slot = (cq.Workplane("XY", origin=(site.real, site.imag+LIFT/2, SLIDE-1))
                .slot2D(4.1+LIFT, 4.1, 90).extrude(6).val())
        latch = latch.cut(slot)
    return latch.cut(pin(PARK, SLIDE+.6, PARK_HEIGHT+1, PILOT_M3))


def park_switch():
    tab = rounded(block(-7.25, 7.25, -4, 4, HIGH+.2, PARK_HEIGHT+1.95), "|Z", 3.3)
    tab = rounded(rounded(tab, ">Z", .8), "<Z", .65)
    return place(tab.cut(pin(0, HIGH, PARK_HEIGHT, 2.4), pin(0, PARK_HEIGHT-.2, 46, 3.1)), PARK)


def return_leaf(lift=0):
    heel = block(91, 97, -16.3, -12, SLIDE, HIGH)
    tip = -10.8-lift
    end = block(63, 66, tip-1.95, tip, SLIDE, HIGH)
    edge = [(92, -15.9), (84, -15.9), (73, -15.9), (64, tip-1.75)]
    leaf = (cq.Workplane("XY", origin=(0, 0, SLIDE)).moveTo(*edge[0])
            .bezier(edge[1:], includeCurrent=True).lineTo(64, tip-.5)
            .bezier([(73,-14.65), (84,-14.65), (92,-14.65)], includeCurrent=True)
            .close().extrude(HIGH-SLIDE).val())
    return heel.fuse(leaf, end).cut(block(92, 96, -15.5, -12.8, SLIDE-1, HIGH+1)).clean()


def shoulder(low, high, inset=0):
    return rounded(block(11+inset, 118-inset, -18.5+inset, 29.5-inset, low, high), "|Z", 9-inset)


def mantle():
    plan = (cq.Workplane("XY", origin=(0, 0, 35.32))
            .moveTo(-23, -2)
            .radiusArc((-15, -10), -8)
            .bezier([(-4, -10), (-1, -18.5), (20, -18.5)], includeCurrent=True)
            .lineTo(109, -18.5).radiusArc((118, -9.5), -9)
            .lineTo(118, 20.5).radiusArc((109, 29.5), -9)
            .lineTo(20, 29.5)
            .bezier([(15.6, 29.5), (15.6, 22.4), (10, 22.4)], includeCurrent=True)
            .lineTo(-15, 22.4).radiusArc((-23, 14.4), -8)
            .close().extrude(14).val())
    rise = (cq.Workplane("XZ", origin=(0, 32, 0))
            .moveTo(-25, 34).lineTo(-25, 39.3).lineTo(-20, 39.3)
            .bezier([(-9, 39.3), (-9, 39.3), (0, TOP), (3, TOP), (12, TOP)], includeCurrent=True)
            .lineTo(120, TOP).lineTo(120, 34).close().extrude(55).val())
    skin = plan.intersect(rise).Solids()[0]
    edge = [line for line in skin.Edges() if line.Center().x > 117.99 and line.Center().z > TOP-.01]
    return skin.fillet(3.15, edge)


def dial_window():
    def contour(center, depth, width, length, radius):
        blank = rounded(block(-width/2, width/2, -length/2, length/2, depth-1, depth), "|Z", radius)
        loop = cq.Workplane(obj=blank).faces(">Z").wires().val()
        return loop.translate((DIAL.real, DIAL.imag-DIGITS-center, 0))
    throat = contour(.5, CEILING-.1, 5.6, 7.2, 1.2)
    cheek = contour(1.65, TOP-1.55, 6.6, 9.6, 1.85)
    rim = contour(2.7, TOP-.25, 8.7, 12, 2.85)
    opening = contour(3.2, TOP+.12, 10.5, 13.5, 3.6)
    return cq.Solid.makeLoft([throat, cheek, rim, opening])


def casing():
    floor = shoulder(25.75, DECK).cut(block(9, 120, -20, -9.95, 25, 32))
    lip = shoulder(35.32, 36.35).intersect(block(9, 120, -20, -8.78, 35, 37))
    rib = shoulder(31, 36).intersect(block(9, 120, -9.95, -8.78, 30, 37))
    base = floor.fuse(lip, rib, block(92.17, 95.83, -15.33, -12.97, 36.35, HIGH+.05))
    lid = mantle().fuse(shoulder(DECK, 35.32)).clean()
    cavity = shoulder(DECK-1, 45.65, 1.9)
    relief = rounded(block(-19, 7, -7, 19.5, 34, 36.8), "|Z", 6)
    lid = lid.cut(rounded(relief, ">Z", 1.25))
    lid = lid.cut(cavity, block(9, 120, -21, -9.95, 30, 36.35),
                  block(49.65, 58.35, -20, -15, 36, 39.55))
    lid = lid.fuse(block(61, 98, -16.6, -12, HIGH+.3, 46))
    for site in (DIAL, DRIVER):
        lid = lid.fuse(pin(site, CEILING, 46, 3.8)).cut(pin(site, CEILING-1, 45.2, 1.62))
    center = DIAL.imag-DIGITS
    lid = lid.fuse(pin(complex(DIAL.real, center), CEILING, 46, 6.25)).cut(dial_window())
    for site in GUIDES:
        base = base.fuse(pin(site, DECK, 36.35, 2.85), pin(site, 36.35, HIGH+.2, 1.9))
        lid = lid.fuse(pin(site, HIGH+.3, 46, 3.6))
    for site in HOLES:
        lid = lid.fuse(pin(site, DECK, 46, 3.35))
        lid = lid.cut(pin(site, 30, TOP+1, 1.7), pin(site, TOP-1.85, TOP+1, 3.1))
    return base.clean(), lid.cut(rib, lip).clean()


def gearbox(add, side):
    deck, lid = casing()
    deck, lid, socket = side.enclose(deck, lid, add)
    add("housing", lid, PRINT, "graphite")
    add("latch", release(), PRINT, "slide")
    add("park_tab", park_switch(), PRINT, "switch")
    add("park_M3x6", side.screw(3, 6, PARK, PARK_HEIGHT), BUY, "notch")
    add("return_leaf", return_leaf(), PRINT, "ebony")
    add("frame_45T", place(driver(), DRIVER), PRINT, "brass")
    add("counter", place(geneva(), DIAL), PRINT, "ivory")
    for index, site in enumerate((DRIVER, DIAL)):
        add(f"axis_{index}_3x16", pin(site, DECK-2.6, DECK+13.4, 1.5), BUY, "metal")
    for index, site in enumerate(HOLES):
        add(f"housing_M3x20_{index}", side.screw(3, 20, site, TOP-1.85), BUY, "notch")
    cuts = [pin(site, DECK-2.6, DECK+1, 1.5) for site in (DRIVER, DIAL)]
    cuts.extend(pin(site, 25.55, DECK+1, PILOT_M3) for site in HOLES)
    return deck, [*cuts, socket]
