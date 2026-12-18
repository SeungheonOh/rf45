"""Check installed geometry and take actual sections through the moving prints."""
import math
from itertools import combinations

import cadquery as cq
import numpy as np
from shapely import Point, Polygon, box, unary_union
from shapely.affinity import rotate, translate

from body import BUY, axial, block, layout, pin, ring
from mechanism import lens, mount
import pano35 as frame
import pano_drive as drive
import pano_lever as pump


def film_parts(add):
    center = frame.SUPPLY
    can = pin(center, -21.3, 20.8, 12.65)
    mouth = block(-105, -96, -2.5, 2.5, -18.8, 18.8)
    key = block(-113.05, -110.95, 5.6, 15.4, 15, 20)
    can = can.fuse(mouth, pin(center, -26.35, -21, 5.5))
    can = can.cut(pin(center, 14, 22, 4.6)).fuse(key)
    add("cassette_135", can, BUY, "ebony")
    radius = 10.45
    add("roll", ring(frame.TAKEUP, -17.475, 17.475, radius, frame.CORE), BUY, "film")
    distance = frame.TAKEUP-frame.METER
    angle = math.atan2(distance.imag, distance.real) - math.asin((radius-frame.RADIUS)/abs(distance))
    def tangent(center, size, phase=angle):
        return center.real+size*math.sin(phase), center.imag-size*math.cos(phase)
    outer = frame.RADIUS+frame.BASE
    strip = (cq.Workplane("XY", origin=(0, 0, -17.475)).moveTo(-96, 0).lineTo(frame.METER.real, 0)
             .threePointArc(tangent(frame.METER, frame.RADIUS, angle/2), tangent(frame.METER, frame.RADIUS))
             .lineTo(*tangent(frame.TAKEUP, radius)).lineTo(*tangent(frame.TAKEUP, radius+frame.BASE))
             .lineTo(*tangent(frame.METER, outer))
             .threePointArc(tangent(frame.METER, outer, angle/2), (frame.METER.real, -frame.BASE))
             .lineTo(-96, -frame.BASE).close().extrude(34.95).val())
    holes = []
    for index in range(-40, 6):
        xpos = frame.METER.real+index*frame.PITCH
        for row in (-frame.ROW, frame.ROW):
            holes.append(block(xpos-.99, xpos+.99, -1, 2, row-1.4, row+1.4))
    add("film", strip.cut(*holes), BUY, "emulsion")


def installed(prints):
    parts = prints.copy()
    cuts = [axial(xpos, zpos, layout.box_front-7, layout.box_front+1, 2)
            for xpos, zpos in layout.receiver_sites()]
    cuts += [axial(xpos, zpos, frame.BACK-1, frame.BACK+8, 1.5) for xpos, zpos in frame.DOOR_SITES]
    cuts += [pin(site, 36.5, drive.CAM+.4, 1.5) for site in drive.HOLES]
    cuts.append(pin(frame.KEEP, 36, 44, 1.5))
    def tap(name, tools):
        solid, role, color = parts[name]
        opened = solid.cut(*tools)
        assert opened.Volume() < solid.Volume() and opened.isValid()
        parts[name] = opened, role, color
    tap("carrier", cuts)
    for name, site in (("meter", frame.METER), ("wind", frame.TAKEUP)):
        tap(name+"_drum", [pin(site, 10, 17, 1.5)])
    tap("housing", [pin(site, 47.45, drive.TOP+1, 1.5) for site in drive.GUIDES]
        + [pin(drive.PARK, 47.5, drive.TOP+1, 1.5)])
    tap("wind_drive", [pin(pump.DOG, 36.05, 40, 1.5)])
    for name, angle in (("lever", pump.PARK_ANGLE+pump.PAWL_ANGLE), ("carrier", pump.HOLD_ANGLE)):
        tap(name, [pin(frame.TAKEUP+pump.turn(site, angle), 35.15, 40, 1) for site in pump.FOOT])
    return parts


def interference(parts, camera):
    solids = {key: value[0] for key, value in (parts | camera).items()}
    bounds = {key: item.BoundingBox() for key, item in solids.items()}
    pairs = 0
    for first, second in combinations(solids, 2):
        if first in camera:
            continue
        if any(min(getattr(bounds[name], axis+"max") for name in (first, second)) -
               max(getattr(bounds[name], axis+"min") for name in (first, second)) < .00001
               for axis in "xyz"):
            continue
        hit = solids[first].intersect(solids[second])
        assert abs(hit.Volume()) < 1e-5, (first, second, hit.Volume(), hit.Center())
        pairs += 1
    return pairs


def fit(parts, camera, extension):
    carrier = parts["carrier"][0]
    assert (frame.WIDTH, frame.HEIGHT) == (120, 25)
    gate = block(-frame.WIDTH/2, frame.WIDTH/2, -.1, 1, -frame.HEIGHT/2, frame.HEIGHT/2)
    assert abs(gate.intersect(carrier).Volume()) < 1e-6
    for shift in ((.05, 0, 0), (-.05, 0, 0), (0, 0, .05), (0, 0, -.05)):
        assert gate.translate(shift).intersect(carrier).Volume() > .5
    seat = layout.insert_face
    land = axial(0, 0, seat-.1, seat, 41.2).cut(axial(0, 0, seat-1, seat+1, 40))
    assert land.cut(carrier).Volume() < 1e-5
    assert land.translate((0, .1, 0)).cut(camera["A_light_sleeve"][0]).Volume() < 1e-5
    assert carrier.distance(camera["C_saddle"][0]) < 1e-5
    for index, (xpos, zpos) in enumerate(layout.receiver_sites()):
        screw = camera[f"A_outer_screw_{index}"][0].BoundingBox()
        assert abs(screw.center.x-xpos) < .001 and abs(screw.center.z-zpos) < .001
        assert abs(layout.box_front-screw.ymin-4.5) < .001
    register = camera["A_pickup_plate"][0].BoundingBox().ymin + mount.plate
    assert abs(register-lens.register-extension) < .001
    return dict(pairs_checked=interference(parts, camera), register_mm=round(register, 3),
                receiver_sites_xz_mm=layout.receiver_sites(), contact_band_mm=1.2,
                tool_paths=access(parts, camera))


def access(parts, camera):
    tools = [axial(xpos, zpos, layout.fork_front+2.21, 142, 3.8)
             for xpos, zpos in layout.receiver_sites()]
    tools.append(pin(drive.PARK, drive.SLIDE+4.01, 125, 2))
    tools.append(pin(pump.DOG, 48.61, 125, 2))
    tools.append(pin(frame.KEEP, 47.91, 125, 2))
    tools.append(pin(frame.SUPPLY, 48.01, 72, 13))
    bench = [pin(center, drive.TOP+1.66+(4 if center == drive.HOLES[-1] else 0), 125, 2)
             for center in drive.HOLES]
    for probes, assembly in ((tools, camera | parts), (bench, parts)):
        for probe in probes:
            for name, (part, _, _) in assembly.items():
                if not probe.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped):
                    assert abs(probe.intersect(part).Volume()) < 1e-5, (probe.Center(), name)
    return dict(mounted=len(tools), bench_only=len(bench))


def enclosure(parts):
    carrier = parts["carrier"][0]
    door = parts["door"][0]
    volume = block(-140, 150, -20, 42, -55, 60)
    caps = [axial(0, 0, layout.insert_face, 39, 41)]
    for site in (frame.METER, frame.TAKEUP, frame.SUPPLY):
        caps.append(pin(site, 28, 30, 4.5))
        if site != frame.SUPPLY:
            caps.append(pin(site, -33, -30, 2.1))
    air = volume.cut(carrier, *caps)
    def vented(solid):
        return any(piece.isInside((0, -2, 0)) and piece.isInside((-135, 0, 0)) for piece in solid.Solids())
    assert vented(air) and not vented(air.cut(door))
    assert vented(air.cut(door.translate((0, -.1, 0))))
    plate = parts["platen"][0]
    assert plate.distance(carrier) < 1e-6 and plate.distance(door) < 1e-6
    assert plate.translate((0, .02, 0)).intersect(carrier).Volume() > 18
    assert abs(plate.BoundingBox().ymax + frame.BASE) < 1e-5
    for shift in (1, 3, 7, 12, 18, 27):
        moved = door.translate((0, -shift, 0))
        assert abs(carrier.intersect(moved).Volume()) < 1e-5
        assert abs(carrier.intersect(plate.translate((0, -shift, 0))).Volume()) < 1e-5
    return dict(door_closed="isolated with throat and shaft bores capped",
                door_lift_0_1mm="connected", withdrawal_samples=6)


def profile(solid, height):
    faces = cq.Workplane(obj=solid).section(height).val().Faces()
    return unary_union([Polygon([(point.x, point.y) for point in face.outerWire().sample(.001)[0]])
                        for face in faces])


def timing(parts):
    driver = drive.DRIVER.real, drive.DRIVER.imag
    dial = drive.DIAL.real, drive.DIAL.imag
    meter = frame.METER.real, frame.METER.imag
    low = drive.GEAR+1
    large = profile(parts["frame_54T"][0], low)
    small = profile(parts["meter_drive"][0], low)
    ratio = drive.LARGE/drive.SMALL
    mesh = min(rotate(large, -angle, origin=driver).distance(rotate(small, angle*ratio, origin=meter))
               for angle in np.linspace(0, 360/drive.LARGE, 121))
    star = profile(parts["counter"][0], drive.STAR+1)
    sector = profile(parts["frame_54T"][0], drive.STAR+1)
    gap = math.inf
    positions = []
    half = 180/drive.STEPS
    for angle in np.linspace(0, 360, 721):
        phase = math.radians(-angle)
        if 90+half <= angle <= 270-half:
            index = half+math.degrees(math.atan2(drive.CRANK*math.sin(phase),
                                               drive.CENTERS+drive.CRANK*math.cos(phase)))
        else:
            index = 0 if angle < 180 else 2*half
        positions.append(index)
        follower = rotate(star, index, origin=dial)
        gap = min(gap, rotate(sector, -angle, origin=driver).distance(follower))
    assert min(np.diff(positions)) > -1e-6 and positions[-1] == 360/drive.STEPS
    assert mesh > .09 and gap > .2, (mesh, gap)
    per_frame = frame.PERFS * ratio
    step = per_frame*frame.PITCH
    assert per_frame == 27 and step-frame.WIDTH == 8.25
    return dict(perfs_per_frame=per_frame, pitch_mm=step, gap_mm=step-frame.WIDTH,
                meter_turns=ratio, gear_teeth=[drive.SMALL, drive.LARGE],
                gear_clearance_mm=round(mesh, 4), geneva_clearance_mm=round(gap, 4),
                gear_samples=121, geneva_samples=len(positions), count_step_degrees=positions[-1])


def lever_sweep(parts):
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    travel = pump.LIMIT_ANGLE-pump.PARK_ANGLE
    arm = profile(parts["lever"][0], 37)
    base = profile(parts["carrier"][0], 37)
    finger = profile(parts["pump_pawl"][0], 41)
    fixed = profile(parts["hold_pawl"][0], 41)
    teeth = profile(parts["wind_knob"][0], 41)
    for stroke in range(travel+1):
        assert rotate(arm, stroke, origin=axis).intersection(base).area < 1e-5, stroke
        assert rotate(finger, stroke, origin=axis).distance(fixed) > .5
    for limit in (-1, travel+1):
        assert rotate(arm, limit, origin=axis).intersects(base)
    for face in (finger, fixed):
        assert rotate(teeth, -.5, origin=axis).intersection(face).area > .01
        assert rotate(teeth, .5, origin=axis).intersection(face).area < .001
    return dict(stroke_deg=travel, swept_positions=travel+1, ratchet_teeth=pump.TEETH,
                full_clicks_per_stroke=math.floor(travel*pump.TEETH/360))


def advance_lock(parts):
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    center = drive.DRIVER.real, drive.DRIVER.imag
    cam = profile(parts["frame_54T"][0], drive.CAM+1)
    feeler = profile(parts["latch"][0], drive.CAM+1)
    brake = profile(parts["wind_knob"][0], drive.SLIDE+2)
    stop = profile(parts["latch"][0], drive.SLIDE+2)
    pitch = 360/pump.BRAKE_TEETH
    assert rotate(brake, .5, origin=axis).intersection(stop).area > .02
    assert not rotate(brake, -.5, origin=axis).intersects(stop)
    roll_radius = math.sqrt(frame.CORE**2+1650*.16/math.pi)
    max_run = math.radians(pitch)*roll_radius
    frame_step = frame.PERFS*frame.PITCH*drive.LARGE/drive.SMALL
    dwell = 360*max_run/frame_step
    free = min(rotate(cam, -angle, origin=center).distance(feeler)
               for angle in np.linspace(0, dwell, 65))
    assert free > .25 and frame_step-frame.WIDTH-max_run > 6
    riding = drive.CAM_RADIUS-feeler.distance(Point(center))
    clear = translate(stop, yoff=-riding).distance(Point(axis))-pump.BRAKE_TIP
    assert clear > 1 and drive.LIFT-riding > 1
    for lift in (riding, drive.LIFT):
        latch = parts["latch"][0].translate((0, -lift, 0))
        leaf = drive.return_leaf(lift)
        assert abs(leaf.intersect(latch).Volume()) < 1e-5
        for name in ("housing", "wind_knob", "frame_54T", "slide_guide_0", "slide_guide_1"):
            assert abs(latch.intersect(parts[name][0]).Volume()) < 1e-5, name
    assert abs(parts["wind_knob"][0].intersect(pin(frame.TAKEUP, 39.45, 49.75, 4)).Volume()) < 1e-5
    return dict(brake_teeth=pump.BRAKE_TEETH, capture_angle_bound_deg=pitch,
                one_tooth_at_full_roll_mm=round(max_run, 3),
                min_gap_from_tooth_phase_only_mm=round(frame_step-frame.WIDTH-max_run, 3),
                cam_clearance_during_capture_mm=round(free, 3), brake_running_gap_mm=round(clear, 3))


def rewind(parts):
    result = parts.copy()
    def move(name, solid):
        result[name] = solid, *parts[name][1:]
    move("dog_M3x10", pump.screw(3, 10, drive.PARK, drive.SLIDE+4))
    move("return_leaf", drive.return_leaf(drive.LIFT))
    move("latch", parts["latch"][0].translate((0, -drive.LIFT, 0)))
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    for name in ("lever", "pump_pawl", "pump_M2x8_0", "pump_M2x8_1"):
        move(name, parts[name][0].rotate((*axis, 0), (*axis, 1), 5*360/pump.TEETH))
    return result


def transport(parts):
    radius = frame.RADIUS
    teeth = profile(parts["meter_drum"][0], frame.ROW)
    axis = frame.METER.real, frame.METER.imag
    web = box(88, -frame.BASE, 102, -1e-5)
    worst, engaged = math.inf, 10
    for angle in np.linspace(0, 360/frame.PERFS, 121):
        contact = rotate(teeth, angle, origin=axis).intersection(web)
        segments = getattr(contact, "geoms", [contact])
        engaged = min(engaged, len(segments))
        assert not contact.is_empty
        for patch in segments:
            position = patch.centroid.x-axis[0]-math.radians(angle)*(radius+frame.BASE/2)
            center = patch.centroid.x-math.remainder(position, frame.PITCH)
            worst = min(worst, .975-max(abs(center-patch.bounds[index]) for index in (0, 2)))
    assert worst > .25 and engaged >= 1, (worst, engaged)
    full = math.sqrt(frame.CORE**2+1650*.16/math.pi)
    clearance = frame.TAKEUP.imag-full
    assert clearance > .6
    for name in ("carrier", "door", "meter_drum"):
        gauge = ring(frame.TAKEUP, -17.5, 17.5, full, frame.CORE)
        assert abs(gauge.intersect(parts[name][0]).Volume()) < 1e-6
    margin = frame.ROW-1.4-frame.HEIGHT/2
    assert margin > 0
    return dict(tangent_samples=121, min_teeth_per_row=engaged, pitch_margin_mm=round(worst, 3),
                gate_mm=[frame.WIDTH, frame.HEIGHT], nominal_perforation_margin_mm=round(margin, 3),
                radius_1650mm_at_160um_mm=round(full, 3), gate_diagonal_mm=round(math.hypot(frame.WIDTH, frame.HEIGHT), 3))
