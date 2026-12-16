"""Forward kinematics from exported B-reps, independent of the cam generator."""

import json
from pathlib import Path

import cadquery as cq
import numpy as np

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"


def read_parts(name):
    assembly = cq.Assembly.load(str(OUT/name))
    return {child.name: child.toCompound() for child in assembly.children}


def xy(point):
    return complex(point.x, point.y)


def center(parts, name):
    return xy(parts[name].Center())


def bush_axis(parts):
    cap = parts["C_input_eccentric"]
    rim = max((edge for edge in cap.Edges() if edge.geomType()=="CIRCLE"),key=lambda edge:edge.radius())
    return xy(rim.arcCenter())


def eccentric_access(parts):
    from mechanism import motion, CFG
    trim_settings = CFG.trim
    axis = bush_axis(parts)
    cap = parts["C_input_eccentric"].BoundingBox().zmax
    tip = cq.Solid.makeBox(1.20,.32,.55,(-.60,1.49,cap-.45))
    shank = cq.Solid.makeCylinder(.60,20,(0,1.65,cap+.10))
    entry = tip.fuse(shank)
    minimum = np.inf
    for shift in np.linspace(-trim_settings.eccentric_limit_deg,trim_settings.eccentric_limit_deg,9):
        angle = np.degrees(motion(0).phi)+shift
        tool = entry.rotate((0,0,0),(0,0,1),angle).translate((axis.real,axis.imag,0))
        for name in ("C_shell_lower","C_bearing_bridge","C_profile_cam","C_input_pin","C_input_eccentric"):
            target = parts[name]
            if name in ("C_input_eccentric","C_input_pin"):
                target = target.rotate((axis.real,axis.imag,0),(axis.real,axis.imag,1),shift)
            gap = tool.distance(target)
            assert gap>.05,(shift,name,gap)
            minimum = min(minimum,gap)
    return {"shank_OD_mm":1.2,"offset_mm":1.65,"min_gap_mm":round(minimum,4),"settings":9}


def cassette_access(parts,theta,setup_length=8):
    shaft = center(parts,"C_spindle")
    direction = complex(-np.sin(theta),np.cos(theta))
    start = shaft+7.1*direction
    driver = cq.Solid.makeCylinder(.50,20,(start.real,start.imag,parts["C_yaw_lock"].Center().z),(direction.real,direction.imag,0))
    for key in ("C_shell_lower","C_shell_upper","C_window_surround","C_yaw_carrier","C_first_surface"):
        assert abs(driver.intersect(parts[key]).Volume())<1e-6,key
    stage = [key for key in parts if key.startswith("C_yaw_") or key=="C_first_surface"]
    unlocked = parts["C_yaw_lock"].translate((.35*direction.real,.35*direction.imag,0))
    assert unlocked.distance(parts["C_spindle"])>.30
    carrier = parts["C_yaw_carrier"]
    assert carrier.distance(parts["C_spindle"])<1e-5
    assert min(carrier.distance(parts["C_bridge_screw_"+str(index)]) for index in (2,3))>.3
    for screw,sign in [("C_yaw_lock",-1),("C_yaw_V",1)]:
        nut = parts[screw+"_nut"]
        assert nut.distance(parts[screw])<1e-5 and nut.distance(carrier)<1e-5
        for offset in np.linspace(0,6,13):
            assert abs(nut.translate((0,0,sign*offset)).intersect(carrier).Volume())<1e-5,(screw,offset)
    for lift in (0,1,3,5,7,9):
        for key in stage:
            item = unlocked if key=="C_yaw_lock" else parts[key]
            lifted = item.translate((0,0,lift))
            assert abs(lifted.intersect(parts["C_shell_lower"]).Volume())<1e-6,key
    normal = front_normal(parts)
    direction = (-normal.real,-normal.imag,0)
    start = parts["C_yaw_V"].Center()+cq.Vector(*direction)*2.8
    tool = cq.Solid.makeCylinder(.50,34,start,direction)
    for key in stage+["C_shell_lower"]:
        assert abs(tool.intersect(parts[key]).Volume())<1e-6,("V",key)
    if not theta:
        lock_axis = center(parts,"C_input_H")-bush_axis(parts)
        forward = lock_axis/abs(lock_axis)
        direction = (forward.real,forward.imag,0)
        start = parts["C_input_H"].Center()+cq.Vector(*direction)*1.75
        tool = cq.Solid.makeCylinder(.50,34,start,direction)
        for key in ("C_shell_lower","C_rocker","C_input_H","A_pushrod","C_flush_service_cover","C_saddle"):
            assert abs(tool.intersect(parts[key]).Volume())<1e-6,("H",key)
        axis = bush_axis(parts)
        cap = parts["C_input_eccentric"].BoundingBox().zmax
        slot = cq.Solid.makeCylinder(2.15,20,(axis.real,axis.imag,cap+.05))
        assert abs(slot.intersect(parts["C_shell_lower"]).Volume())<1e-6
        site = shaft+complex(*json.loads((ROOT/"design.json").read_text())["cassette"]["setup"])
        temporary = cq.Solid.makeCylinder(1,setup_length,(site.real,site.imag,69))
        for key in ("C_flush_service_cover","C_profile_cam","C_extension_return","C_rocker"):
            assert abs(temporary.intersect(parts[key]).Volume())<1e-6,key
    return {"front_hex_key_clear_diameter":1.0,"yaw_lift_checked_mm":9,"setup_pin_checked":not theta,
            "open_nut_insertion":"Bare PA12 carrier: lock from below, vertical trim from above",
            "insertion_samples_each":13,
            "preinstalled_yaw_screw_backoff_mm":.35,
            "lid_off_V_driver_clear_diameter":1.0,"H_key_at_infinity":not theta,
            "centered_probe_diameter_mm":4.30 if not theta else None,
            "eccentric_tool":eccentric_access(parts) if not theta else None}


def front_normal(parts):
    spindle = center(parts,"C_spindle")
    glass = parts["C_first_surface"]
    surface = min(glass.Faces(), key=lambda face: abs(xy(face.Center())-spindle))
    assert abs(xy(surface.Center())-spindle) < 1e-6
    return xy(surface.normalAt())


def first_contact(lever, rim, radius):
    starts,ends = rim.T
    direction = (ends-starts)/abs(ends-starts)
    paths = abs(lever)
    candidates = []
    for side in [-1,1]:
        offset = starts+side*1j*direction*radius
        parallel = (offset*direction.conjugate()).real
        perp = (offset*direction.conjugate()).imag
        valid = abs(perp) <= paths
        distance = np.sqrt(np.maximum(paths**2-perp**2,0))
        for along in [distance,-distance]:
            hit = valid & (along>=parallel) & (along<=parallel+abs(ends-starts))
            candidates.extend(((along+1j*perp)*direction)[hit])
    vertices = rim.ravel()
    good = abs(abs(vertices)-paths)<=radius
    vertices = vertices[good]
    adjacent = (abs(vertices)**2 + paths**2 - radius**2)/(2*abs(vertices))
    opposite = np.sqrt(np.maximum(0,paths**2-adjacent**2))
    for side in [-1,1]:
        candidates.extend(vertices/abs(vertices)*(adjacent+side*1j*opposite))
    angles = np.angle(lever/np.asarray(candidates))
    return min(angles[angles>=np.radians(-1)])


def shutter_mount(assembly,settings,extension):
    stock = settings["mount"]
    adapter = stock["adapter"]
    def part(name):
        return assembly["A_"+name]
    def size(name):
        return part(name).BoundingBox()
    shoulder = size("shutter").ymin
    base = size("female_M65x1_envelope").ymax
    face = size("translating_sleeve").ymax
    ring = size("shutter_retainer")
    plate = part("pickup_plate")
    board = part("M65_adapter")
    probe = cq.Solid.makeCylinder(.25,20,(0,shoulder-12,-19),(0,1,0))
    at_bore = board.intersect(probe).BoundingBox()
    tab = plate.intersect(probe).BoundingBox()
    assert np.allclose([face-base,at_bore.ymax-face,at_bore.ylen,tab.ylen],
                       [stock["collapsed"]+extension,adapter["rise"],adapter["web"],stock["plate"]],atol=.0001)
    assert np.allclose([tab.ymax,tab.ymin,at_bore.ymin,size("shutter_stem").ymin],
                       [shoulder,at_bore.ymax,ring.ymax,size("rear_cell").ymax],atol=.0001)
    assert board.distance(part("translating_sleeve"))<.0001
    gap = ring.ymin-size("rear_cell").ymax
    assert gap>0 and abs(gap-part("rear_cell").distance(part("shutter_retainer")))<.0001
    assert abs(shoulder-base-(stock["collapsed"]+extension+adapter["rise"]+stock["plate"]))<.0001
    return {"seated_adapter_rise":at_bore.ymax-face,"adapter_web":at_bore.ylen,"connector":tab.ylen,
            "clamped_total":shoulder-ring.ymax,"ring_to_cell":gap,"helicoid_base_to_shutter":shoulder-base}


def stack(far,near,settings,instant):
    def bounds(name):
        return far[name].BoundingBox()
    receiver_key = "L_Graflok_case" if instant else "B_Toyo_frame"
    receiver = bounds(receiver_key)
    lands = [face for face in far[receiver_key].Faces() if face.geomType()=="PLANE" and face.normalAt().y>.999]
    seat_y = max(lands,key=lambda face:face.Area()).Center().y
    if not instant:
        outer = [face for face in lands if face.Center().y>0.1 and face.Area()>500]
        seat_y = max(outer,key=lambda face:face.Area()).Center().y
    back_rear = bounds("L_Graflok_door").ymin if instant else receiver.ymin+settings["back"]["rib_height"]
    if instant:
        assert abs(seat_y-back_rear-settings["lomo"]["depth"])<.001
    box = bounds("L_short_chamber" if instant else "B_dark_chamber")
    head = bounds("C_shell_upper")
    lens = settings["taking"]
    seat = settings["back"]["film_depth"]+(settings["lomo"]["film_shift"] if instant else 0)
    film = seat_y-seat
    if not instant:
        assert abs(bounds("B_Toyo_A_film").ymax-film)<1e-5
        assert abs(bounds("B_Toyo_B_film").ymin-back_rear-seat)<1e-5
    flange = bounds("A_shutter").ymin
    near_flange = near["A_shutter"].BoundingBox().ymin
    register = flange-film
    front_face = bounds("A_front_cell").ymax
    for assembly,extension in [(far,0),(near,lens["travel"])]:
        shoulder = assembly["A_shutter"].BoundingBox().ymin
        front_rim = assembly["A_front_cell"].BoundingBox().ymax
        rear_rim = assembly["A_rear_cell"].BoundingBox().ymin
        front_vertex = assembly["A_front_glass"].BoundingBox().ymax
        rear_vertex = assembly["A_rear_glass"].BoundingBox().ymin
        assert abs(front_rim-rear_rim-67)<.001
        assert abs(front_rim-shoulder-lens["front_projection"])<.001
        assert abs(rear_rim-shoulder+lens["rear_projection"])<.001
        assert abs(front_vertex+lens["front_focus"]-lens["f"]-extension-lens["front_H_at_infinity"])<.001
        assert abs(rear_vertex-lens["rear_vertex"]-extension)<.001
        assert abs(rear_vertex+lens["exit_from_rear_glass"]-extension-lens["pupil_at_infinity"])<.001
        stack_dims = shutter_mount(assembly,settings,extension)
        if not extension:
            infinity = stack_dims
    rear_face = back_rear
    assert abs(head.xmin-box.xmin)<.001
    assert abs(film)<.001 and abs(register-lens["register"])<.001
    assert abs(near_flange-film-lens["register"]-lens["travel"])<.001
    finder = settings["finder"]
    assert abs(head.ylen-(finder["front"]-finder["rear"]))<.001
    lower = bounds("C_shell_lower")
    assert abs(head.xlen-192)<.001 and abs(head.zmax-lower.zmin-40)<.001
    if instant:
        assert abs(head.ymin-rear_face)<.001 and head.ymax<receiver.ymax
    nominal = settings["mount"]
    flange_stack = settings["flange"]["flange_thickness"]+settings["grip"]["arm_thickness"]
    ring = bounds("A_female_M65x1_envelope")
    assert abs(ring.ymax-box.ymax-nominal["strap"]-flange_stack)<.001
    assert abs(bounds("A_light_sleeve").ymin-box.ymax+settings["sleeve"]["rim_thickness"])<.001
    summed = seat+box.ymax-seat_y+nominal["strap"]+flange_stack+nominal["collapsed"]+nominal["adapter"]["rise"]+nominal["plate"]
    assert abs(summed-register)<.001
    return {name:round(number,5) for name,number in {
        **infinity,"helicoid_base_to_shutter_near":stack_dims["helicoid_base_to_shutter"],
        "emulsion_to_seat":seat,"box_seat_to_front":box.ymax-seat_y,
        "back_plus_box":box.ymax-rear_face,"rear_to_infinity_shutter_flange":flange-rear_face,
        "shutter_to_emulsion_infinity":register,"shutter_to_emulsion_near":near_flange-film,
        "rear_glass_vertex_infinity":bounds("A_rear_glass").ymin-film,
        "front_glass_vertex_infinity":bounds("A_front_glass").ymax-film,
        "lens_overall_length":front_face-bounds("A_rear_cell").ymin,
        "back_rear_to_lens_front_infinity":front_face-rear_face,
        "back_rear_to_lens_front_near":near["A_front_cell"].BoundingBox().ymax-rear_face,
        "camera_overall_depth_infinity":front_face-min(rear_face,head.ymin),
        "camera_overall_depth_near":near["A_front_cell"].BoundingBox().ymax-min(rear_face,head.ymin),
        "body_left":box.xmin,"finder_left":head.xmin,"finder_front":head.ymax,"finder_rear":head.ymin,
        "finder_width":head.xlen,"finder_depth":head.ylen,"finder_height":head.zmax-lower.zmin,
        "back_front_minus_finder_front":seat_y-head.ymax,
        "back_front":seat_y,"back_rear":rear_face,
        "rod_face_infinity":bounds("A_pushrod").ymin,"rod_face_near":near["A_pushrod"].BoundingBox().ymin
    }.items()}
