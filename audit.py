"""Forward kinematics from exported B-reps, independent of the cam generator."""

import csv
import json
from pathlib import Path

import cadquery as cq
import ezdxf
import numpy as np
from scipy.spatial import cKDTree
from pins import pins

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


def insertion_check(parts):
    drive = [name for name in parts if name in pins or name.startswith(
        ("C_rocker","C_pivot_","C_mirror_","C_input_","C_output_","C_profile","C_torsion","C_flush_service",
         "C_bridge_","C_bearing_bridge"))]
    shell = parts["C_shell_lower"]
    floor = shell.BoundingBox().zmin
    offsets = [16,14,11,9,8,7,6,5,4,3,2,1.5,1,.5,.25,0]
    assert len(drive)==26 and max(parts[name].BoundingBox().zmax for name in drive) < floor+offsets[0]
    for offset in offsets:
        for name in drive:
            solid = parts[name].translate((0,0,-offset))
            if solid.BoundingBox().zmax>floor:
                assert abs(solid.intersect(shell).Volume())<1e-5,(name,offset)
    return {"loose_drive_parts":len(drive),"offsets_below_shell_mm":offsets}


def cassette_access(parts,theta,setup_length=8):
    shaft = center(parts,"C_spindle")
    direction = complex(-np.sin(theta),np.cos(theta))
    start = shaft+7.1*direction
    driver = cq.Solid.makeCylinder(.50,20,(start.real,start.imag,84.2),(direction.real,direction.imag,0))
    for key in ("C_shell_lower","C_shell_upper","C_window_surround","C_yaw_carrier","C_first_surface"):
        assert abs(driver.intersect(parts[key]).Volume())<1e-6,key
    stage = [key for key in parts if key.startswith("C_yaw_") or key=="C_first_surface"]
    unlocked = parts["C_yaw_lock"].translate((.35*direction.real,.35*direction.imag,0))
    assert unlocked.distance(parts["C_spindle"])>.30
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
        for key in ("C_flush_service_cover","C_profile_cam","C_torsion_return","C_rocker"):
            assert abs(temporary.intersect(parts[key]).Volume())<1e-6,key
    return {"front_hex_key_clear_diameter":1.0,"yaw_lift_checked_mm":9,"setup_pin_checked":not theta,
            "preinstalled_yaw_screw_backoff_mm":.35,
            "lid_off_V_driver_clear_diameter":1.0,"H_key_at_infinity":not theta,
            "H_blade_clear_diameter_at_infinity":4.30 if not theta else None}


def drive_gaps(parts,pins=pins,input_face=.35):
    def circles(name,axis):
        return sorted({round(2*edge.radius(),6) for edge in parts[name].Edges()
                       if edge.geomType()=="CIRCLE" and abs(xy(edge.arcCenter())-axis)<1e-5})
    def height(name):
        return parts[name].BoundingBox().zlen
    def top(name):
        return parts[name].BoundingBox().zmax
    def base(name):
        return parts[name].BoundingBox().zmin
    gaps = {}
    def record(key,value,low,high):
        assert low-1e-6<=value<=high+1e-6,(key,value)
        gaps[key] = round(value,6)
    def fit(key,housing,pin,low=.002,high=.020):
        axis = center(parts,pin)
        record(key,min(circles(housing,axis))-max(circles(pin,axis)),low,high)
    def land(name,mate,minimum):
        start,end = pins[name].full_land()
        engagement = min(end,top(mate))-max(start,base(mate))
        record(name+"_"+mate+"_land_min",engagement,minimum,height(mate))
    for name,stock in pins.items():
        low,high = stock.ends()
        assert abs(low-base(name))<1e-6 and abs(high-top(name))<1e-6
        diameters = circles(name,center(parts,name))
        assert abs(max(diameters)-stock.reference_od)<1e-6
        assert abs(max(diameters)-min(diameters)-.6)<1e-6
        record(name+"_stock_length",height(name),stock.length,stock.length)
    for side in ("input","output"):
        pin = f"C_{side}_pin"
        roller = f"C_{side}_roller"
        seat = "C_input_eccentric" if side=="input" else "C_rocker"
        fit(side+"_pin_bond",seat,pin)
        fit(side+"_race_bond",roller,pin,.001,.010)
        land(pin,roller,1.80)
        land(pin,seat,2.35)
        assert base(pin)<base(roller) and top(pin)>top(roller)
        clearance = base("C_rocker")-top(roller) if side=="input" else base(roller)-top("C_rocker")
        target = input_face if side=="input" else .65
        record(side+"_face",clearance,target-.05,target+.05)
        surface = "A_pushrod" if side=="input" else "C_profile_cam"
        record(side+"_overlap",min(top(surface),top(roller))-max(base(surface),base(roller)),1.90,2.05)
    direction = center(parts,"C_fulcrum")-center(parts,"C_input_pin")
    axis = bush_axis(parts)
    offset = (center(parts,"C_input_pin")-axis)*np.conjugate(direction)/abs(direction)
    record("eccentric_offset_toward_pivot",offset.real,.095,.105)
    record("eccentric_off_neutral",abs(offset.imag),0,.00001)
    gap = min(circles("C_rocker",axis))-min(circles("C_input_eccentric",axis))
    record("eccentric_diametral_gap",gap,.004,.020)
    for screw,part in (("C_yaw_V","C_yaw_carrier"),("C_input_H","C_input_eccentric")):
        record(screw+"_contact",parts[screw].distance(parts[part]),0,.00001)
    for label,shaft in (("pivot","C_fulcrum"),("mirror","C_spindle")):
        for level in ("foot","upper"):
            name = f"C_{label}_{level}_MR74"
            assert abs(height(name)-2)<1e-6 and circles(name,center(parts,shaft))==[4,7]
            fit(name+"_inner",name,shaft,.001,.012)
            land(shaft,name,1.40)
            seat = "C_flush_service_cover" if level=="foot" else "C_bearing_bridge"
            diameters = circles(seat,center(parts,shaft))
            assert len(diameters)==2 and diameters[0]==6.2
            record(name+"_outer",diameters[-1]-7,.002 if level=="foot" else .06,.023 if level=="foot" else .11)
            if level=="foot":
                record(name+"_lip",base(name)-base(seat),.29,.31)
            else:
                record(name+"_upper_relief",top(seat)-.4-top(name),.09,.11)
    for index in range(4):
        spacer = f"C_bridge_spacer_{index}"
        screw = f"C_bridge_screw_{index}"
        record(spacer+"_height",height(spacer),6.98,7.02)
        record(screw+"_length",height(screw),12,12)
        for seat in ("C_bearing_bridge","C_flush_service_cover"):
            assert parts[spacer].distance(parts[seat])<1e-6
        record(screw+"_projection",top(screw)-top("C_bearing_bridge"),.95,1.05)
    record("lock_tip_to_spindle",parts["C_yaw_lock"].distance(parts["C_spindle"]),0,.00001)
    fit("rocker_fixed","C_rocker","C_fulcrum")
    land("C_fulcrum","C_rocker",2.5)
    for name in ("C_profile_cam","C_yaw_carrier"):
        fit(name+"_fixed",name,"C_spindle")
        land("C_spindle",name,2.1)
    fit("park_fixed","C_flush_service_cover","C_park_stop")
    land("C_park_stop","C_flush_service_cover",1.6)
    record("rocker_face_to_lower_bearing",base("C_rocker")-top("C_pivot_foot_MR74"),.25,.35)
    record("carrier_face_to_bridge",base("C_yaw_carrier")-top("C_bearing_bridge"),1.15,1.25)
    record("shaft_tip_below_cover",base("C_flush_service_cover")-base("C_spindle"),.10,.60)
    return gaps


def glass_gaps(parts,settings):
    cube = parts["C_cube"]
    eye_gap = cube.distance(parts["C_L11191_blank"])
    aux_gap = cube.distance(parts["C_NMN_blank"])
    assert abs(eye_gap-settings["eye_gap"])<1e-6 and abs(aux_gap-settings["aux_gap"])<1e-6
    assert abs(parts["C_aux_shim_low"].BoundingBox().xlen-aux_gap)<1e-6
    assert cube.distance(parts["C_aux_shim_low"])<1e-6
    assert parts["C_NMN_blank"].distance(parts["C_aux_shim_low"])<1e-6
    return {"eye_gap_mm":round(eye_gap,6),"aux_gap_mm":round(aux_gap,6),
            "main_proxy_only_min_distance_mm":round(cube.distance(parts["C_L6008_blank"]),6)}


def compare_source(shapes,parts=None):
    if parts is None:
        parts = read_parts("finder.step")
    origin = parts["C_cube"].Center()
    source = [shape.translate(-shapes[2].Center()).rotate((0,0,0),(1,1,1),120).translate(origin)
              for shape in shapes]
    deviations = {}
    for reference,name in zip(source,["C_NMN_blank","C_L11191_blank","C_cube"]):
        fitted = parts[name]
        deviations[name] = reference.cut(fitted).Volume()+fitted.cut(reference).Volume()
        assert abs(deviations[name])<1e-5
    local = parts["C_shell_lower"]
    def seat(shape):
        faces = shape.Faces()
        sphere = max((face for face in faces if face.geomType()=="SPHERE"),key=lambda face:face.Area())
        cone = min((face for face in faces if face.geomType()=="CONE"),
                   key=lambda face:(face.Center()-sphere.Center()).Length)
        surface = sphere._geomAdaptor().Sphere()
        return np.array([surface.Radius(),*surface.Location().Coord(),sphere.BoundingBox().ymax,
                         cone.BoundingBox().ymin,cone.BoundingBox().ymax,cone.BoundingBox().xlen/2])
    seat_error = max(abs(seat(source[3])-seat(local)))
    assert seat_error<1e-5
    return {"mapping":"centre on splitter; source X,Y,Z become camera Y,Z,X",
            "original_eye_gap_mm":source[1].distance(source[2]),
            "original_aux_gap_mm":source[0].distance(source[2]),
            "reimported_finder":glass_gaps(parts,json.loads((ROOT/"design.json").read_text())["finder"]),
            "glass_boolean_symmetric_difference_mm3":deviations,
            "seat_radius_mm":seat(local)[0],"seat_land_from_splitter_face_mm":seat(local)[4]-origin.y-8,
            "sphere_and_cone_max_datum_difference_mm":seat_error,
            "main_lens":"Not present in source. Housing datums only; no measured glass gap."}


def front_normal(parts):
    spindle = center(parts,"C_spindle")
    glass = parts["C_first_surface"]
    surface = min(glass.Faces(), key=lambda face: abs(xy(face.Center())-spindle))
    assert abs(xy(surface.Center())-spindle) < 1e-6
    return xy(surface.normalAt())


def edges(parts):
    solid = parts["C_profile_cam"]
    top = max(solid.Faces(),key=lambda face:face.Center().z)
    shaft = center(parts,"C_spindle")
    rim = top.outerWire().Edges()
    assert all(edge.geomType()=="LINE" for edge in rim)
    return np.array([[xy(edge.startPoint())-shaft,xy(edge.endPoint())-shaft] for edge in rim])


def match_edges(first, second):
    assert len(first)==len(second)
    midpoints = second.mean(axis=1)
    tree = cKDTree(np.column_stack((midpoints.real,midpoints.imag)))
    samples = first.mean(axis=1)
    _,indices = tree.query(np.column_stack((samples.real,samples.imag)))
    others = second[indices]
    error = np.minimum(abs(first-others).max(axis=1),abs(first-others[:,::-1]).max(axis=1))
    assert len(set(indices)) == len(first) and max(error)<1e-6
    return float(max(error))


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
        assert abs(shoulder-assembly["A_pickup_lensboard"].BoundingBox().ymax)<.001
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
    flange_stack = nominal["flange_thickness"]
    if "A_light_sleeve" in far:
        flange_stack = settings["flange_study"]["flange_thickness"]+settings["grip"]["arm_thickness"]
        ring = bounds("A_female_M65x1_envelope")
        assert abs(ring.ymax-box.ymax-nominal["strap"]-flange_stack)<.001
        assert abs(bounds("A_light_sleeve").ymin-box.ymax+settings["sleeve_study"]["rim_thickness"])<.001
    summed = seat+box.ymax-seat_y+nominal["strap"]+flange_stack+nominal["collapsed"]+nominal["plate"]
    assert abs(summed-register)<.001
    return {name:round(number,5) for name,number in {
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


def forward_check(far,near,instant,perimeter_path=OUT/"cam_1to1.dxf",boundary=None,stock=pins,input_face=.35):
    settings = json.loads((ROOT/"design.json").read_text())
    taking = settings["taking"]
    focal = taking["f"]
    principal = taking["front_H_at_infinity"]
    shaft = center(far,"C_spindle")
    splitter = center(far,"C_cube")
    pivot = center(far,"C_fulcrum")
    follower = center(far,"C_input_roller")-pivot
    arm = center(far,"C_output_roller")-pivot
    input_radius = far["C_input_roller"].BoundingBox().ylen/2
    radius = far["C_output_roller"].BoundingBox().xlen/2
    rod = far["A_pushrod"].BoundingBox()
    stroke = near["A_shutter"].BoundingBox().ymin-far["A_shutter"].BoundingBox().ymin
    assert abs(stroke-taking["travel"]) < 1e-6
    assert abs(near["A_pushrod"].BoundingBox().ymin-rod.ymin-stroke) < 1e-6
    read_edges = edges if boundary is None else boundary
    rim = read_edges(far)
    drawing_error = None
    if perimeter_path is not None:
        drawing = ezdxf.readfile(perimeter_path)
        perimeter = drawing.modelspace().query("LWPOLYLINE")[0]
        assert perimeter.closed
        points = np.array([complex(*coords) for coords in perimeter.get_points("xy")])
        drawing_error = match_edges(rim,np.column_stack((points,np.roll(points,-1))))
    normal = front_normal(far)
    sweep = np.angle(front_normal(near)/normal)
    clock_error = match_edges(rim*np.exp(1j*sweep),read_edges(near))
    direct = (center(far,"C_L6008_blank")-splitter)
    direct /= abs(direct)
    incoming = (shaft-splitter)/abs(shaft-splitter)
    assert abs(direct-1j)<1e-7 and abs(incoming-1)<1e-7
    results = []
    for forward in np.linspace(0,stroke,1401):
        height = rod.ymin+forward-input_radius-pivot.imag
        pin = complex(np.copysign(np.sqrt(abs(follower)**2-height**2),follower.real),height)
        assert rod.xmin < (pivot+pin).real < rod.xmax
        output = pivot+arm*pin/follower
        angle = first_contact(output-shaft,rim,radius)
        rotated = normal*np.exp(1j*angle)
        ray = incoming-2*(incoming*rotated.conjugate()).real*rotated
        assert ray.imag>0
        if forward:
            object_distance = 1/(1/focal-1/(focal+forward))
            target = principal+forward+object_distance
            wanted = complex(splitter.real,target)-shaft
            wanted /= abs(wanted)
        else:
            target,wanted = np.inf,direct
        error = np.angle(ray/wanted)/2
        inverse = -ray.real/((shaft.real-splitter.real)*ray.imag)
        reduced = inverse/(1+(shaft.imag-principal-focal)*inverse)
        predicted = 2*focal**2*reduced/(1+np.sqrt(1-(2*focal*reduced)**2))
        results.append([forward,target,np.degrees(angle),np.degrees(angle-error),
                        np.degrees(error)*3600,predicted-forward])
    values = np.array(results)
    assert abs(angle-sweep)<1e-6
    assert abs(output-center(near,"C_output_roller"))<1e-6
    assert np.all(np.diff(values[:,2])>0)
    assert max(abs(values[:,5]))<.001 and max(abs(values[:,4]))<1
    report = {
        "register_check_mm":stack(far,near,settings,instant),
        "drive_insertion_at_infinity":insertion_check(far),
        "front_tool_at_infinity":cassette_access(far,0),
        "front_tool_at_near":cassette_access(near,sweep),
        "fit_gaps_infinity_mm":drive_gaps(far,stock,input_face),"fit_gaps_near_mm":drive_gaps(near,stock,input_face),
        "optical_mount_infinity":glass_gaps(far,settings["finder"]),
        "optical_mount_near":glass_gaps(near,settings["finder"]),
        "samples":len(results),"rod_stroke_mm":stroke,"measured_arms_mm":[abs(follower),abs(arm)],
        "base_mm":abs(shaft-splitter),"near_mirror_change_deg":np.degrees(sweep),
        "max_mirror_error_arcsec":max(abs(values[:,4])),
        "max_equivalent_extension_error_mm":max(abs(values[:,5])),
        "dxf_step_boundary_error_mm":drawing_error,"near_cam_clocking_error_mm":clock_error,
        "monotonic":True
    }
    return report,values


def audit(prefix=""):
    far = read_parts(prefix+"camera_infinity.step")
    near = read_parts(prefix+"camera_near.step")
    report,values = forward_check(far,near,bool(prefix))
    with (OUT/(prefix+"forward_audit.csv")).open("w",newline="") as stream:
        table = csv.writer(stream,lineterminator="\n")
        table.writerow("stroke_mm target_from_film_mm cam_deg required_deg error_arcsec extension_error_mm".split())
        table.writerows(np.round(values,10))
    (OUT/(prefix+"forward_audit.json")).write_text(json.dumps(report,indent=2)+"\n")
    print(report)


if __name__ == "__main__":
    audit()
    audit("lomo_")
