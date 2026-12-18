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
    mouth = block(-74, -65, -2.5, 2.5, -18.8, 18.8)
    key = block(-82.05, -79.95, 5.6, 15.4, 15, 20)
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
    strip = (cq.Workplane("XY", origin=(0, 0, -17.475)).moveTo(-65, 0).lineTo(frame.METER.real, 0)
             .threePointArc(tangent(frame.METER, frame.RADIUS, angle/2), tangent(frame.METER, frame.RADIUS))
             .lineTo(*tangent(frame.TAKEUP, radius)).lineTo(*tangent(frame.TAKEUP, radius+frame.BASE))
             .lineTo(*tangent(frame.METER, outer))
             .threePointArc(tangent(frame.METER, outer, angle/2), (frame.METER.real, -frame.BASE))
             .lineTo(-65, -frame.BASE).close().extrude(34.95).val())
    holes = []
    for index in range(-29, 6):
        xpos = frame.METER.real+index*frame.PITCH
        for row in (-frame.ROW, frame.ROW):
            holes.append(block(xpos-.99, xpos+.99, -1, 2, row-1.4, row+1.4))
    add("film", strip.cut(*holes), BUY, "emulsion")


def installed(prints):
    parts = prints.copy()
    cuts = [axial(xpos, zpos, layout.box_front-7, layout.box_front+1, 2)
            for xpos, zpos in layout.receiver_sites()]
    cuts += [pin(site, 25.55, frame.DECK+1, 1.5) for site in drive.HOLES]
    def tap(name, tools):
        solid, role, color = parts[name]
        opened = solid.cut(*tools)
        assert opened.Volume() < solid.Volume() and opened.isValid()
        parts[name] = opened, role, color
    tap("carrier", cuts)
    for name, site in (("meter", frame.METER), ("wind", frame.TAKEUP)):
        tap(name+"_drum", [pin(site, 10, 17, 1.5)])
    tap("door", [axial(xpos, zpos, -14.3, frame.BACK+1, 1) for xpos, zpos in frame.FLOAT])
    tap("fork", [pin(frame.SUPPLY, 29, 41, 1.5)])
    tap("latch", [pin(drive.PARK, drive.SLIDE+.6, drive.PARK_HEIGHT+1, 1.5)])
    for index, level in enumerate(frame.CATCHES):
        tap(f"key_{index}", [axial(0, level, -18, -7.5, 1.5)])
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
    tools.append(pin(frame.SUPPLY, 48.01, 48.01+frame.FORK_TRAVEL, 13))
    bench = [pin(center, drive.TOP-.19, 125, 2)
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
        caps.append(pin(site, 32, 33, 4.5) if site == frame.SUPPLY else pin(site, 26, 28, 4.5))
        if site != frame.SUPPLY:
            caps.append(pin(site, -33, -30, 2.1))
    air = volume.cut(carrier, *caps)
    def vented(solid):
        return any(piece.isInside((0, -2, 0)) and piece.isInside((-135, 0, 0)) for piece in solid.Solids())
    assert vented(air) and not vented(air.cut(door))
    assert vented(air.cut(door.translate((0, -.1, 0))))
    plate = parts["platen"][0]
    assert plate.distance(carrier) < 1e-6 and plate.distance(door) < 1e-6
    contact = plate.translate((0, .02, 0)).intersect(carrier).Volume()/.02
    assert contact > 2*plate.BoundingBox().xlen*2.7
    assert abs(plate.BoundingBox().ymax + frame.BASE) < 1e-5
    for shift in (1, 3, 7, 12, 18, 27):
        moved = door.translate((0, -shift, 0))
        assert abs(carrier.intersect(moved).Volume()) < 1e-5
        assert abs(carrier.intersect(plate.translate((0, -shift, 0))).Volume()) < 1e-5
    return dict(door_closed="isolated with throat and shaft bores capped", platen_support_mm2=round(contact, 2),
                door_lift_0_1mm="connected", withdrawal_samples=6)


def bundle(parts, names):
    return cq.Compound.makeCompound([parts[name][0] for name in names])


def door_open(parts):
    opened = parts.copy()
    for index, level in enumerate(frame.CATCHES):
        for key in ("key", "turn", "turn_M3x8"):
            name = f"{key}_{index}"
            solid, role, color = parts[name]
            opened[name] = solid.rotate((0, 0, level), (0, 1, level), 90), role, color
    return opened


def reload_check(parts, camera):
    opened = door_open(parts)
    shell = parts["carrier"][0]
    door = parts["door"][0]
    for index, level in enumerate(frame.CATCHES):
        def turned(name, angle):
            return parts[f"{name}_{index}"][0].rotate((0, 0, level), (0, 1, level), angle)
        zone = block(-18, 18, -21, 1, level-17, level+17)
        seat, skin = shell.intersect(zone), door.intersect(zone)
        for angle in range(0, 91, 10):
            rotor, paddle = turned("key", angle), turned("turn", angle)
            for first, second in ((rotor, seat), (rotor, skin), (paddle, skin)):
                assert abs(first.intersect(second).Volume()) < 1e-5, (level, angle)
        for angle in (-3, 93):
            assert turned("turn", angle).intersect(skin).Volume() > .01
        assert turned("key", 0).translate((0, -.2, 0)).intersect(seat).Volume() > 1
    group = [name for name in opened if name.startswith(("key_", "turn_", "float_", "door", "platen"))]
    removable = bundle(opened, group)
    fixed = bundle(parts | camera, [name for name in parts | camera if name not in group])
    for travel in (.2, 2, 4, 7, 12, 25):
        shifted = removable.translate((0, -travel, 0))
        assert abs(shifted.intersect(fixed).Volume()) < 1e-5, travel
    free = frame.platen(free=True)
    plate = free.translate((0, frame.BACK-free.BoundingBox().ymin, 0))
    assert abs(plate.intersect(bundle(parts, [name for name in group if name != "platen"])).Volume()) < 1e-5
    fork = bundle(parts, ["fork", "rewind", "fork_M3x14"])
    can = parts["cassette_135"][0]
    for travel in range(frame.FORK_TRAVEL+1):
        raised = fork.translate((0, 0, travel))
        assert abs(raised.intersect(shell).Volume()) < 1e-5
        assert abs(raised.intersect(can).Volume()) < 1e-5
    assert raised.translate((0, 0, .2)).intersect(shell).Volume() > 1
    for travel in range(0, 41, 2):
        moved = can.translate((0, -travel, 0))
        assert abs(moved.intersect(shell).Volume()) < 1e-5, travel
        assert abs(moved.intersect(raised).Volume()) < 1e-5
    return dict(captive_turns=len(frame.CATCHES), turn_degrees=90, samples_per_catch=10,
                captive_door_parts=len(group), fork_lift_mm=frame.FORK_TRAVEL, cassette_samples=21)


def profile(solid, height):
    faces = cq.Workplane(obj=solid).section(height).val().Faces()
    def loop(wire):
        return [(point.x, point.y) for point in wire.sample(.001)[0]]
    return unary_union([Polygon(loop(face.outerWire()), [loop(wire) for wire in face.innerWires()])
                        for face in faces])


def timing(parts):
    driver = drive.DRIVER.real, drive.DRIVER.imag
    dial = drive.DIAL.real, drive.DIAL.imag
    meter = frame.METER.real, frame.METER.imag
    low = drive.GEAR+1
    large = profile(parts["frame_45T"][0], low)
    small = profile(parts["meter_drive"][0], low)
    ratio = drive.LARGE/drive.SMALL
    mesh = min(rotate(large, -angle, origin=driver).distance(rotate(small, angle*ratio, origin=meter))
               for angle in np.linspace(0, 360/drive.LARGE, 121))
    star = profile(parts["counter"][0], drive.STAR+1)
    sector = profile(parts["frame_45T"][0], drive.STAR+1)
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


def paddle_sweep(axis, travel):
    pad = pump.mount(pump.thumb_pad())
    bounds = pad.BoundingBox()
    shoulder = profile(drive.shoulder(35, 48), 42)
    levels = np.linspace(pump.PAD_BOTTOM+.1, pump.PAD_TOP-.1, 11)
    contour = unary_union([profile(pad, level) for level in levels])
    motion = [rotate(contour, angle, origin=axis) for angle in range(travel+1)]
    gap = min(position.distance(shoulder) for position in motion)
    reach = max(position.bounds[2] for position in motion)-frame.RIGHT
    overhang = bounds.xmax-frame.RIGHT
    assert gap > .7 and overhang <= 7 and bounds.ylen > 27 and bounds.zlen >= 11
    assert bounds.zmin >= 36 and bounds.zmax <= drive.TOP
    return dict(length_mm=round(bounds.ylen, 2), height_mm=round(bounds.zlen, 2),
                side_overhang_mm=round(overhang, 2), max_side_reach_mm=round(reach, 2),
                min_shoulder_clearance_mm=round(gap, 3), sections=len(levels))


def lever_sweep(parts):
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    travel = pump.LIMIT_ANGLE-pump.PARK_ANGLE
    arm = profile(parts["lever"][0], 44)
    base = profile(parts["housing"][0], 44)
    finger = profile(parts["lever"][0], 41)
    fixed = profile(parts["hold_pawl"][0], 41)
    teeth = profile(parts["wind_knob"][0], 41)
    levels = (36.4, 37.6, 38.7, 39.12, 39.85, 41, 42.8, 44, 45.3, 45.8, 46.4, 47.3)
    for height in levels:
        section = profile(parts["lever"][0], height)
        barriers = unary_union([profile(parts[name][0], height)
                                for name in ("housing", "carrier", "hold_pawl", "latch")])
        for stroke in range(travel+1):
            swept = rotate(section, stroke, origin=axis)
            assert swept.intersection(barriers).area < 1e-5, (height, stroke)
            if height == 41:
                assert swept.distance(fixed) > .5
    for limit in (-1, travel+1):
        assert rotate(arm, limit, origin=axis).intersects(base)
    for face in (finger, fixed):
        assert rotate(teeth, -.5, origin=axis).intersection(face).area > .01
        assert rotate(teeth, .5, origin=axis).intersection(face).area < .001
    return dict(stroke_deg=travel, swept_positions=travel+1, section_heights_mm=levels,
                paddle=paddle_sweep(axis, travel), ratchet_teeth=pump.TEETH,
                full_clicks_per_stroke=math.floor(travel*pump.TEETH/360))


def advance_lock(parts):
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    center = drive.DRIVER.real, drive.DRIVER.imag
    cam = profile(parts["frame_45T"][0], drive.SLIDE+1)
    feeler = profile(parts["latch"][0], drive.SLIDE+1)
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
    leaf_volume = parts["return_leaf"][0].Volume()
    for lift in (-.6, riding, drive.PARK_LIFT, drive.LIFT):
        latch = parts["latch"][0].translate((0, -lift, 0))
        leaf = drive.return_leaf(lift)
        assert leaf.isValid() and len(leaf.Solids()) == 1
        assert abs(leaf.Volume()/leaf_volume-1) < .02
        assert abs(leaf.intersect(latch).Volume()) < 1e-5
        if lift < 0:
            continue
        for name in ("housing", "wind_knob", "frame_45T", "carrier", "meter_drive"):
            assert abs(latch.intersect(parts[name][0]).Volume()) < 1e-5, name
    assert abs(parts["wind_knob"][0].intersect(pin(frame.TAKEUP, 35.2, 48, 3.45)).Volume()) < 1e-5
    return dict(brake_teeth=pump.BRAKE_TEETH, capture_angle_bound_deg=pitch,
                one_tooth_at_full_roll_mm=round(max_run, 3),
                min_gap_from_tooth_phase_only_mm=round(frame_step-frame.WIDTH-max_run, 3),
                cam_clearance_during_capture_mm=round(free, 3), brake_running_gap_mm=round(clear, 3))


def rewind(parts):
    result = parts.copy()
    def move(name, solid):
        result[name] = solid, *parts[name][1:]
    move("clutch", parts["clutch"][0].translate((0, 0, pump.CLUTCH_TRAVEL)))
    park = drive.PARK.real, drive.PARK.imag
    shift = (0, -drive.PARK_LIFT, 0)
    move("park_tab", parts["park_tab"][0].rotate((*park, 0), (*park, 1), 90).translate(shift))
    move("park_M3x6", parts["park_M3x6"][0].translate(shift))
    move("return_leaf", drive.return_leaf(drive.PARK_LIFT))
    move("latch", parts["latch"][0].translate(shift))
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    move("lever", parts["lever"][0].rotate((*axis, 0), (*axis, 1), 3*360/pump.TEETH))
    return result


def clutch_check(parts, parked):
    axis = frame.TAKEUP.real, frame.TAKEUP.imag
    shaft = parts["wind_drive"][0]
    collar = parts["clutch"][0]
    raised = parked["clutch"][0]
    for angle in (-2, 2):
        engaged = shaft.rotate((*axis, 0), (*axis, 1), angle)
        assert collar.intersect(engaged).Volume() > .01
    for travel in np.linspace(0, pump.CLUTCH_TRAVEL, 9):
        moved = collar.translate((0, 0, travel))
        for name in ("wind_drive", "wind_knob", "wind_cap"):
            assert abs(moved.intersect(parts[name][0]).Volume()) < 1e-5, (name, travel)
    assert raised.translate((0, 0, .2)).intersect(parts["wind_cap"][0]).Volume() > 1
    flange = pin(frame.TAKEUP, frame.DECK+.35, 35.2, 9.4)
    gap = raised.distance(flange)
    assert gap > .85 and raised.distance(pin(frame.TAKEUP, 35.2, 53.35, 3.45)) > .2
    park = drive.PARK.real, drive.PARK.imag
    for angle in range(0, 91, 5):
        tab = parts["park_tab"][0].rotate((*park, 0), (*park, 1), angle).translate((0, -drive.LIFT, 0))
        assert abs(tab.intersect(parts["housing"][0]).Volume()) < 1e-5
    assert parked["park_tab"][0].distance(parts["housing"][0]) < 1e-5
    return dict(lift_mm=pump.CLUTCH_TRAVEL, clearance_to_spinning_flange_mm=round(gap, 3),
                park_samples=19, park_lift_mm=drive.PARK_LIFT)


def package_size(parts):
    overall = bundle(parts, parts).BoundingBox()
    dimensions = [round(length, 2) for length in (overall.xlen, overall.zlen, overall.ylen)]
    assert dimensions[0] <= 224 and dimensions[1] <= 109 and dimensions[2] <= 67
    return dict(rest_width_height_depth_mm=dimensions, shell_width_mm=frame.RIGHT-frame.LEFT)


def transport(parts):
    radius = frame.RADIUS
    teeth = profile(parts["meter_drum"][0], frame.ROW)
    axis = frame.METER.real, frame.METER.imag
    web = box(axis[0]-7, -frame.BASE, axis[0]+7, -1e-5)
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
