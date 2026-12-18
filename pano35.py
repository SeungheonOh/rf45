"""120 x 25 panorama on 135 film. World axes and mount are shared with Toyo."""
import math

import cadquery as cq

from body import BUY, PRINT, axial, block, layout, pin, rounded, taper
from fasteners import along_y, button

WIDTH, HEIGHT = 120., 25.
FUNNEL_END = 71.5
CUP = 26
BASE = .14
PITCH = 4.75
PERFS = 12
ROW = 34.95 / 2 - 2 - 2.8 / 2
RADIUS = PERFS * PITCH / math.tau - BASE / 2
SUPPLY = -81 + 10.5j
TAKEUP = 101 + 11.75j
METER = complex(74, RADIUS)
DECK = 31.25
LEFT, RIGHT = -99, 118
CORNER = 13
BACK = -10
REAR = BACK-5.4
CATCHES = (-28.6, 28.6)
FLOAT = [(column, level) for column in (-44, 44) for level in (-19.15, 19.15)]
FORK_TRAVEL = 7
SWEEP = 11
CORE = 6.25
JOURNAL = 4
PILOT_M3 = 1.25
PILOT_M4 = 1.65


def shoulder_outline(start, end):
    blank = block(LEFT, RIGHT, start, end, -35, 35)
    corners = cq.Workplane(obj=blank).edges("|Y")
    outer = corners.filter(lambda edge: edge.Center().x < 0 or edge.Center().z < 0)
    profile = outer.fillet(CORNER)
    seat = profile.edges("|Y").filter(lambda edge: edge.Center().x > RIGHT-.01 and edge.Center().z > 34.99)
    return seat.fillet(8).val()


def chassis_blank():
    plan = (cq.Workplane("XY", origin=(0, 0, -35))
            .moveTo(LEFT, BACK).lineTo(LEFT, 7)
            .bezier([(LEFT, 19), (-95, 27.5), (-81, 27.5)], includeCurrent=True)
            .bezier([(-57, 27.5), (-60, 9), (-34, 9)], includeCurrent=True)
            .lineTo(37, 9)
            .bezier([(60, 9), (51, 29.5), (81, 29.5)], includeCurrent=True)
            .lineTo(109, 29.5).radiusArc((RIGHT, 20.5), 9)
            .lineTo(RIGHT, BACK).close().extrude(70).val())
    boundary = shoulder_outline(BACK-1, 31)
    body = plan.intersect(boundary).Solids()[0]
    edges = [edge for edge in body.Edges() if abs(edge.Center().y-9) < 1e-5
             and abs(edge.Center().z) > 34.9 and edge.geomType() == "LINE"]
    return body.fillet(3.8, edges)


def carrier():
    face = layout.receiver_face
    seat = layout.insert_face
    mouth = layout.retention.chamber_radius
    flange = rounded(axial(0, 0, 23, face, layout.outer.land_radius), "<Y", 3.2)
    wings = taper(0, 32, (132, 43), (98, 43))
    shell = chassis_blank().fuse(wings, flange)
    recess = axial(0, 0, seat, face + 1, layout.retention.rim_radius + layout.baffle.pocket_clearance)
    funnel = taper(1, seat, (WIDTH, HEIGHT), (FUNNEL_END, HEIGHT))
    chamber = axial(0, 0, CUP, seat, mouth).cut(block(8, 50, CUP-1, 32, DECK-2, 50))
    shell = shell.cut(recess, chamber, funnel, block(-WIDTH/2, WIDTH/2, -1, 1, -HEIGHT/2, HEIGHT/2))
    for xpos, zpos in layout.receiver_sites():
        shell = shell.cut(axial(xpos, zpos, face - 7, face + 1, PILOT_M4))
    rear = block(-94.5, 114, BACK-1, 0, -21.5, 21.5)
    guides = [block(-64, 63, -1.45, 0, low, high) for low, high in ((-21.5, -17.76), (17.76, 21.5))]
    left_bay = rounded(block(-94.5, -67.5, BACK-4, 24, -21.5, 22), "|Z", 10)
    mouth_slot = block(-77, -64.6, BACK-1, 3, -19.3, 19.3)
    hub = block(-87, -75, BACK-1, 17, -26.9, -20)
    right_bay = rounded(block(63.4, 114, BACK-5, 25.5, -21.5, 21.5), "|Z", 10)
    shell = shell.cut(rear, left_bay, mouth_slot, hub, right_bay).fuse(*guides)
    land = WIDTH/2 + 1.5
    shell = shell.cut(*[block(start, end, -1, .3, -HEIGHT/2, HEIGHT/2)
                        for start, end in ((-65, -land), (land, 64))])
    shell = shell.cut(lap(.23))
    for level in CATCHES:
        shell = shell.cut(axial(0, level, BACK-1, -5, 2.9),
                          block(-5.5, 5.5, BACK-1, -5, level-2.05, level+2.05),
                          axial(0, level, -6.25, -2.5, 5.6))
    for center in (SUPPLY, METER, TAKEUP):
        top = 35 if center == SUPPLY else DECK
        if center != SUPPLY:
            shell = shell.fuse(pin(center, -21.5, -20, 5.6), pin(center, 20, 21.5, 5.6))
            shell = shell.cut(pin(center, -36, -19.9, 2))
        shell = shell.cut(pin(center, 19, top + 1, JOURNAL + .16))
        if center == SUPPLY:
            shell = shell.cut(pin(center, 21, 24.5+FORK_TRAVEL, 5.95))
        else:
            shell = shell.cut(pin(center, top - 2.4, top + 1, 6.4))
    return shell.clean()


def lap(gap):
    def loop(offset, start, end):
        width = 24.6+offset
        rim = rounded(block(LEFT+1.5-offset, RIGHT-1.35+offset, start, end, -width, width), "|Y", 3)
        return rim.fuse(block(-90.1-offset, -71.9+offset, start, end, -30-offset, -20))
    return loop(gap, BACK-.1, BACK+2.1+gap).cut(loop(-1.35-gap, BACK-1, BACK+3))


def stop_track():
    start, end = REAR-1, REAR+1
    arc = axial(0, 0, start, end, SWEEP+1.25).cut(axial(0, 0, start-1, end+1, SWEEP-1.25))
    arc = arc.intersect(block(0, 13, start-1, end+1, 0, 13))
    return arc.fuse(axial(SWEEP, 0, start, end, 1.25), axial(0, SWEEP, start, end, 1.25))


def door_skin():
    crest = REAR-6.1
    cap = [(0,-15.8), (2,-19), (6,crest), (11,crest), (20,crest)]
    sweep = [(29,crest), (31,crest), (43,REAR), (48,REAR), (59,REAR)]
    section = cq.Workplane("XY", origin=(0, 0, -35)).moveTo(LEFT, BACK).lineTo(LEFT, -11.5)
    for poles in (cap, sweep):
        section = section.bezier([(LEFT+offset, depth) for offset, depth in poles], includeCurrent=True)
    section = section.lineTo(RIGHT-59, REAR)
    for poles in ([cap[-1], *sweep[:-1]], [(0,-11.5), *cap[:-1]]):
        section = section.bezier([(RIGHT-offset, depth) for offset, depth in reversed(poles)], includeCurrent=True)
    blank = section.lineTo(RIGHT, BACK).close().extrude(70).val()
    outline = shoulder_outline(crest-1, BACK+1)
    skin = blank.intersect(outline).Solids()[0]
    edges = [edge for edge in skin.Edges() if edge.geomType() == "LINE"
             and abs(edge.Center().y-REAR) < 1e-5 and abs(edge.Center().z) > 34.9]
    return skin.fillet(2.8, edges)


def format_mark():
    engraving = cq.Workplane("XZ", origin=(0, REAR+.47, 0)).text("120 × 25", 5.4, .65,
                                                                font="Arial", combine=False)
    return engraving.vals()


def cover():
    lid = door_skin()
    shoe = rounded(block(68, 79, BACK, -.29, -17.6, 17.6), "|Z", 1.4)
    for row in (-ROW, ROW):
        shoe = shoe.cut(block(67, 80, -2.25, 0, row-1.65, row+1.65))
    cradle = block(-92, -72, BACK, -2.7, -18, 18)
    lid = lid.fuse(lap(0), shoe, cradle).cut(*format_mark())
    for level in CATCHES:
        track = stop_track()
        if level > 0:
            track = track.rotate((0, 0, 0), (0, 1, 0), 180)
        lid = lid.cut(axial(0, level, REAR-1, BACK+1, 2.87),
                      axial(0, level, -11.6, BACK+1, 4.1),
                      axial(0, level, REAR-1, REAR+1, 5.55), track.translate((0, 0, level)))
    return lid.cut(*[axial(xpos, zpos, -14.3, BACK+1, .8) for xpos, zpos in FLOAT]).clean()


def platen(free=False):
    plate = rounded(block(-64, 65, -4.2, -BASE, -17.55, 17.55), "|Z", .9)
    stop = block(-63.5, 62.5, -8, -1.45, 15.1, 20.85)
    plate = plate.fuse(stop, stop.mirror("XY"))
    root = block(17, 22, -8.5, -4.2, -14, -5)
    leaf = block(20, 55, -8.5, -6.9, -14, -5)
    pad = rounded(block(52, 57, BACK, -7.4, -14, -5), "|Z", .8)
    spring = leaf.fuse(pad).clean()
    if free:
        spring = spring.rotate((21, 0, 0), (21, 0, 1), -math.degrees(math.atan(.55/34)))
    spring = spring.fuse(root)
    pair = spring.fuse(spring.mirror("XY"))
    plate = plate.fuse(pair, pair.mirror("YZ"))
    for xpos, zpos in FLOAT:
        plate = plate.cut(axial(xpos, zpos, -9, 1, 1.28), axial(xpos, zpos, -4.55, 1, 2.25))
    return plate.clean()


def catch_key(gap):
    return axial(0, 0, -17-gap, -14.4+gap, 2.65+gap).cut(block(1.8+gap, 4, -18, -14, -4, 4))


def catch_parts(add):
    cross = axial(0, 0, -6.25, -3, 5.25).intersect(block(-1.8, 1.8, -7, -2, -6, 6))
    rotor = axial(0, 0, -14.45, -3, 2.65).fuse(cross, axial(0, 0, -11.4, -10, 3.85),
                                             catch_key(0)).cut(axial(0, 0, -18, -7.5, PILOT_M3))
    grip = rounded(block(-4.35, 4.35, -19.2, REAR-.3, -4.7, 15.3), "|Y", 4.3)
    grip = rounded(grip, "<Y", 1.1).fuse(axial(0, SWEEP, -16, REAR+.78, 1.05))
    for mark in (7, 9.5, 12):
        groove = pin(0, -2.55, 2.55, .8).rotate((0, 0, 0), (0, 1, 0), 90)
        grip = grip.cut(rounded(rounded(groove, ">X", .75), "<X", .75).translate((0, -19.68, mark)))
    for index, level in enumerate(CATCHES):
        wing = grip if level < 0 else grip.mirror("XY")
        dial = axial(0, 0, -16, -14.5, 5.3).fuse(wing)
        dial = dial.cut(catch_key(.14), axial(0, 0, -20, -16, 1.68), axial(0, 0, -20, -17.25, 3.05))
        add(f"key_{index}", rotor.clean().translate((0, 0, level)), PRINT, "ebony")
        add(f"turn_{index}", dial.clean().translate((0, 0, level)), PRINT, "slide")
        add(f"turn_M3x8_{index}", along_y(button(3, 8), 0, -17.25, level), BUY, "notch")
    for index, (xpos, zpos) in enumerate(FLOAT):
        add(f"float_M2x10_{index}", along_y(button(2, 10), xpos, -3.55, zpos, -1), BUY, "hardware")


def frame_parts(add, deck, cuts):
    shell = carrier().cut(block(10, 120, -11, 30, DECK, 52))
    chassis = shell.fuse(deck).cut(*cuts).clean()
    for center in (METER, TAKEUP):
        chassis = chassis.cut(pin(center, 24, DECK+1, 4.16), pin(center, DECK-2.4, DECK+1, 6.4))
    add("carrier", chassis, PRINT, "slide")
    add("door", cover(), PRINT, "graphite")
    add("platen", platen(), PRINT, "rail")
    catch_parts(add)
