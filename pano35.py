"""120 x 25 panorama on 135 film. World axes and mount are shared with Toyo."""
import math

from body import BUY, PRINT, axial, block, layout, pin, ring, rounded, taper
from fasteners import along_y, button

WIDTH, HEIGHT = 120., 25.
FUNNEL_END = 71.5
CUP = 26
BASE = .14
PITCH = 4.75
PERFS = 12
ROW = 34.95 / 2 - 2 - 2.8 / 2
RADIUS = PERFS * PITCH / math.tau - BASE / 2
SUPPLY = -112 + 10.5j
KEEP = SUPPLY - 16.6
TAKEUP = 122 + 11.75j
METER = complex(95, RADIUS)
DECK = 38
DOOR_SITES = [(column, level) for column in (-119, -60, 0, 62, 126) for level in (-32, 32)]
BACK = -10
CORE = 6.25
JOURNAL = 4
PILOT_M3 = 1.25
PILOT_M4 = 1.65


def carrier():
    face = layout.receiver_face
    seat = layout.insert_face
    mouth = layout.retention.chamber_radius
    flange = axial(0, 0, 23, face, layout.outer.land_radius)
    wings = taper(0, 32, (176, 47), (98, 47))
    shell = rounded(block(-132, 139, BACK, 6, -35, 35), "|Y", 4)
    left = rounded(block(-132, -85, 3, 27, -35, 35), "|Z", 3)
    right = rounded(block(82, 139, 2, 28.5, -35, 35), "|Z", 3)
    shell = shell.fuse(left, right, wings, flange)
    recess = axial(0, 0, seat, face + 1, layout.retention.rim_radius + layout.baffle.pocket_clearance)
    funnel = taper(1, seat, (WIDTH, HEIGHT), (FUNNEL_END, HEIGHT))
    chamber = axial(0, 0, CUP, seat, mouth)
    shell = shell.cut(recess, chamber, funnel, block(-WIDTH/2, WIDTH/2, -1, 1, -HEIGHT/2, HEIGHT/2))
    for xpos, zpos in layout.receiver_sites():
        shell = shell.cut(axial(xpos, zpos, face - 7, face + 1, PILOT_M4))
    rear = block(-126, 133, BACK - 1, 0, -21.5, 21.5)
    guides = [block(-87, 84, -1.45, 0, low, high) for low, high in ((-21.5, -17.76), (17.76, 21.5))]
    left_bay = block(-125.2, -88, BACK - 1, 24, -26.9, 22)
    right_bay = block(84.4, 135, BACK - 1, 25.5, -21.5, 21.5)
    cheek = block(-98.7, -88, 5, 23, -21, 21)
    shell = shell.cut(rear, left_bay, right_bay).fuse(*guides, cheek, pin(KEEP, 35, 43.75, 3))
    land = WIDTH/2 + 1.5
    shell = shell.cut(*[block(start, end, -1, .3, -HEIGHT/2, HEIGHT/2)
                        for start, end in ((-89, -land), (land, 85))])
    shell = shell.cut(pin(KEEP, 36, 44, PILOT_M3))
    shell = shell.cut(lap(.23), *[axial(xpos, zpos, BACK - 1, BACK + 8, PILOT_M3)
                                  for xpos, zpos in DOOR_SITES])
    for center in (SUPPLY, METER, TAKEUP):
        top = DECK if center == METER else 35
        if center != SUPPLY:
            shell = shell.fuse(pin(center, -21.5, -20, 5.6), pin(center, 20, 21.5, 5.6))
            shell = shell.cut(pin(center, -36, -19.9, 2))
        shell = shell.cut(pin(center, 19, top + 1, JOURNAL + .16),
                          pin(center, top - 2.4, top + 1, 6.4))
    return shell.clean()


def lap(gap):
    outside = block(-129.1-gap, 137.6+gap, BACK-.1, BACK+2.1+gap, -29.45-gap, 29.45+gap)
    inside = block(-127.6+gap, 136.1-gap, BACK-1, BACK+3, -27.95+gap, 27.95-gap)
    return outside.cut(inside)


def cover():
    lid = rounded(block(-132, 139, -14, BACK, -35, 35), "|Y", 4)
    shoe = rounded(block(89, 100, BACK, -.29, -17.6, 17.6), "|Z", 1.4)
    for row in (-ROW, ROW):
        shoe = shoe.cut(block(88, 101, -2.25, 0, row-1.65, row+1.65))
    cradle = block(-124, -103, BACK, -2.7, -18, 18)
    stops = [block(start, end, BACK, -2, -12, 12) for start, end in ((-89, -86.7), (86.7, 89))]
    lid = lid.fuse(lap(0), shoe, cradle, *stops)
    return lid.cut(*[axial(xpos, zpos, -15, -9, 1.7) for xpos, zpos in DOOR_SITES]).clean()


def platen(free=False):
    plate = rounded(block(-86.3, 86.3, -4.2, -BASE, -17.55, 17.55), "|Z", .9)
    stop = block(-85.5, 83.5, -8, -1.45, 15.1, 20.85)
    plate = plate.fuse(stop, stop.mirror("XY"))
    root = block(17, 22, -8.5, -4.2, -14, -5)
    leaf = block(20, 55, -8.5, -6.9, -14, -5)
    pad = rounded(block(52, 57, BACK, -7.4, -14, -5), "|Z", .8)
    spring = leaf.fuse(pad).clean()
    if free:
        spring = spring.rotate((21, 0, 0), (21, 0, 1), -math.degrees(math.atan(.55/34)))
    spring = spring.fuse(root)
    pair = spring.fuse(spring.mirror("XY"))
    return plate.fuse(pair, pair.mirror("YZ")).clean()


def frame_parts(add, deck, stops):
    chassis = carrier().fuse(deck, *stops).clean()
    chassis = chassis.cut(pin(METER, 34, DECK+1, 4.16), pin(METER, DECK-2.4, DECK+1, 6.4))
    add("carrier", chassis, PRINT, "body")
    add("door", cover(), PRINT, "graphite")
    add("platen", platen(), PRINT, "rail")
    add("keeper", ring(KEEP, 43.75, 46.25, 5.35, 1.7), PRINT, "rail")
    screw = button(3, 8).rotate((0, 0, 0), (1, 0, 0), 180)
    add("keeper_M3x8", screw.translate((KEEP.real, KEEP.imag, 46.25)), BUY, "metal")
    for index, (xpos, zpos) in enumerate(DOOR_SITES):
        add(f"door_M3x10_{index}", along_y(button(3, 10), xpos, -14, zpos), BUY, "hardware")
