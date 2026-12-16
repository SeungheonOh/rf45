import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import cadquery as cq
import ezdxf
import numpy as np
import trimesh
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

from audit import audit, compare_source
from holder import toyo_holder, slide_view, slide_check
from graflok import graflok, graflok_bounds, exit_check
from body import COLORS, BUY, CUT, lightbox, bracket, front, grip, handgrip, instant_back, block, axial, bolt_sites, pin, turn_back, reference
from finder import linkage, optics, platforms, finder_blank, plate_y, main_front, main_radius
from mechanism import OUT, outline, drive, mount, travel, back, lens, neck_y, ray_radius, verify, motion, pivot, mirror, rf, park_pin, clearance, fixed_bore
from mechanism import CFG, head_shift, lomo, lomo_seat, field_at, direct_path, folded_path, eye_plane, cam_hook, setup_hole
from pins import pins


def inspect_source(path):
    shapes = cq.importers.importStep(str(path)).solids().vals()
    assert len(shapes) == 6
    data = {"source":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"solids":[], "interferences":[]}
    for index,shape in enumerate(shapes):
        bounds = shape.BoundingBox()
        data["solids"].append({"index":index,"valid":shape.isValid(),"bbox_mm":
            [round(getattr(bounds,key),5) for key in ("xmin","xmax","ymin","ymax","zmin","zmax")]})
        for other in range(index):
            volume = shape.intersect(shapes[other]).Volume()
            if volume > 1e-5:
                data["interferences"].append({"pair":[other,index],"volume_mm3":volume})
    data["comparison"] = compare_source(shapes)
    (OUT/"source_audit.json").write_text(json.dumps(data,indent=2)+"\n")


def scene(ext, fixed=None, instant=False, *, layout=reference, front_parts=None, finder_layout=None):
    parts = {} if fixed is None else fixed.copy()

    def add(name,shape,kind,color):
        assert name not in parts
        assert len(shape.Solids()) == 1 and shape.isValid(), name
        if name.startswith("C_") and name!="C_saddle":
            shape = shape.translate((head_shift.real,head_shift.imag,0))
        parts[name] = shape.Solids()[0], kind, color

    if fixed is None:
        if instant:
            instant_back(add,layout)
            graflok(add)
        else:
            lightbox(add,layout)
            toyo_holder(add)
        bracket(add,layout)
        handgrip(add,layout)
        platforms(add,finder_layout)
        optics(add,finder_layout)
    else:
        for name in list(parts):
            if name.startswith(("A_","C_spindle","C_torsion","C_upper_spacer")) or group(name) != "static":
                del parts[name]
    if front_parts is None:
        assert layout is reference
        front(add,ext)
    else:
        for name,part in front_parts.items():
            assert name.startswith("A_")
            add(name,*part)
    if finder_layout is None:
        linkage(add,ext)
    else:
        finder_layout.linkage(add,ext)
    return parts


def group(name):
    if name=="C_torsion_return":
        return "spring"
    if name.startswith(("A_pickup","A_pushrod","A_translating","A_shutter","A_rear","A_front","A_filter")):
        return "linear"
    if name.startswith(("C_rocker","C_input","C_output")):
        return "rocker"
    if name.startswith("C_yaw_") or name in ("C_first_surface","C_profile_cam"):
        return "mirror"
    return "static"


def overlap_check(parts, ext, extra_only=False, grouping=group, profile="C_profile_cam"):
    bounds = {key:part[0].BoundingBox() for key,part in parts.items()}
    checks = 0
    for index,(name,(shape,_,_)) in enumerate(parts.items()):
        for other in list(parts)[:index]:
            if extra_only and not (name.startswith("L_") or other.startswith("L_")):
                continue
            if ext and grouping(name)==grouping(other):
                continue
            first,second = bounds[name],bounds[other]
            if any(min(getattr(first,axis+"max"),getattr(second,axis+"max")) -
                   max(getattr(first,axis+"min"),getattr(second,axis+"min")) < .00001 for axis in "xyz"):
                continue
            volume = shape.intersect(parts[other][0]).Volume()
            checks += 1
            if abs(volume)>=.00001 and {name,other}=={profile,"C_output_roller"}:
                wheel = parts["C_output_roller"][0]
                flank = parts[profile][0]
                axle = wheel.Center()
                low,high = bounds["C_output_roller"].zmin,bounds["C_output_roller"].zmax
                radius = bounds["C_output_roller"].xlen/2
                line = cq.Edge.makeLine((axle.x,axle.y,low),(axle.x,axle.y,high))
                inset = pin(complex(axle.x,axle.y),low,high,radius-.00001)
                assert abs(volume-wheel.Volume())<1e-5 and abs(flank.distance(line)-radius)<1e-6
                assert abs(flank.intersect(inset).Volume())<1e-6 and flank.distance(inset)>.000009
                continue
            assert abs(volume)<.00001, (ext,name,other,volume)
    return checks


def check_pin_lengths(parts, moving=False,inventory=pins):
    margins = {}
    for name,stock in inventory.items():
        if moving and name not in ("C_input_pin","C_output_pin"):
            continue
        center = parts[name][0].Center()
        guard = pin(complex(center.x,center.y),*stock.envelope(),stock.diameter/2)
        envelope = guard.BoundingBox()
        for other in ("C_flush_service_cover","C_shell_lower","C_saddle","C_first_surface",
                      "B_dark_chamber","L_short_chamber","L_Graflok_case","A_pushrod"):
            if other not in parts:
                continue
            surface = parts[other][0]
            bounds = surface.BoundingBox()
            if any(getattr(bounds,axis+"min") > getattr(envelope,axis+"max")+1 or
                   getattr(bounds,axis+"max") < getattr(envelope,axis+"min")-1 for axis in "xyz"):
                continue
            if other=="C_flush_service_cover" and name in ("C_fulcrum","C_spindle","C_park_stop"):
                continue
            gap = surface.distance(guard)
            assert gap > .099,(name,other,gap)
            if gap < 1:
                margins[name+" / "+other] = round(gap,5)
    return margins


def assembly(parts,name,include="ABCDL"):
    model = cq.Assembly(name=name)
    for key,(shape,_,color) in parts.items():
        if key[0] in include:
            hex_color = COLORS[color][1:]
            rgb = [int(hex_color[index:index+2],16)/255 for index in [0,2,4]]
            rgb = [value/12.92 if value<=.04045 else ((value+.055)/1.055)**2.4 for value in rgb]
            model.add(shape,name=key,color=cq.Color(*rgb,0.52 if color=="glass" else 1.))
    model.export(str(OUT/(name+".step")))
    loaded = cq.importers.importStep(str(OUT/(name+".step"))).solids().vals()
    assert len(loaded) == sum(key[0] in include for key in parts)
    assert all(item.isValid() for item in loaded)


def solid_volume(shape):
    if not any(face.geomType()=="BSPLINE" for face in shape.Faces()):
        return shape.Volume()
    properties = GProp_GProps()
    residual = BRepGProp.VolumePropertiesGK_s(shape.wrapped,properties,1e-7,True,True)
    assert 0<=residual<1e-4 and properties.Mass()>0
    return properties.Mass()


def export_parts(parts):
    pieces = OUT/"stl"
    pieces.mkdir(exist_ok=True)
    with (OUT/"parts.csv").open("w",newline="") as stream:
        sheet = csv.writer(stream,lineterminator="\n")
        sheet.writerow(["name","role","width_mm","depth_mm","height_mm","solid_cm3","mesh_triangles","finish"])
        for name,(shape,kind,color) in sorted(parts.items()):
            count = 0
            volume = solid_volume(shape)
            if kind not in (BUY,CUT):
                target = pieces/(name+".stl")
                bounds = shape.BoundingBox()
                center = bounds.center
                local = shape.translate((-center.x,-center.y,-bounds.zmin))
                tolerance = .004 if name=="B_dark_chamber" else .008
                assert local.exportStl(str(target),tolerance=tolerance,angularTolerance=.07,relative=False)
                mesh = trimesh.load_mesh(target)
                assert mesh.is_volume and mesh.body_count==1, (name,mesh.is_volume,mesh.body_count)
                assert abs(mesh.volume/volume-1)<.005, (name,mesh.volume,volume)
                count = len(mesh.faces)
            box = shape.BoundingBox()
            sheet.writerow([name,kind,round(box.xlen,3),round(box.ylen,3),round(box.zlen,3),
                            round(volume/1000,4),count,color])


def drawing():
    doc = ezdxf.new("R2010",units=ezdxf.units.MM)
    space = doc.modelspace()
    space.add_lwpolyline([(point.real,point.imag) for point in outline()],close=True)
    space.add_circle((0,0),fixed_bore/2)
    space.add_circle((cam_hook.real,cam_hook.imag),.65)
    space.add_circle((setup_hole.real,setup_hole.imag),1.1)
    doc.saveas(OUT/"cam_1to1.dxf")


def chamber_checks(start,receiver):
    radius = ray_radius(start,travel)+1
    slope = (mount.throat/2-radius)/(neck_y-start)
    tip_gap = mount.boss_depth-CFG.heatsets.M4.depth
    bottom_wall = mount.boss_tip+tip_gap*mount.boss_slope-CFG.heatsets.M4.pilot/2
    normal_wall = min(tip_gap,bottom_wall/math.hypot(1,mount.boss_slope))
    assert normal_wall>1
    stations = np.linspace(start,neck_y,1001)
    ratio = (stations-start+1)/(neck_y-start+2)
    fraction = stations/(lens.pupil_at_infinity+travel)
    pupil_radius = lens.pupil_f4_diameter/8
    corners = math.hypot(receiver.frame_width,receiver.frame_height)/2
    radius_gap = radius+(stations-start)*slope-corners*(1-fraction)-fraction*pupil_radius
    minimum = np.min(radius_gap)
    for axis in ["frame_width","frame_height"]:
        gate = ((getattr(back,axis)+4)*(1-ratio)+69*ratio)/2
        minimum = min(minimum,min(gate-getattr(receiver,axis)/2*(1-fraction)-fraction*pupil_radius))
    boss_y = neck_y-np.linspace(0,mount.boss_depth,501)
    boss_radius = mount.boss_tip+(boss_y-neck_y+mount.boss_depth)*mount.boss_slope
    footprint = boss_y/(lens.pupil_at_infinity+travel)
    boss_margin = min(min(abs(zpos)-boss_radius-receiver.frame_height/2*(1-footprint)-pupil_radius*footprint)
                      for _,zpos in bolt_sites())
    minimum = min(minimum,boss_margin)
    assert minimum>.5,minimum
    return {"chamber_f16_ray_margin_mm":minimum,"boss_ray_gap_mm":boss_margin,"pilot_wall_radial_mm":bottom_wall,"pilot_wall_normal_mm":normal_wall}


def loading_pose(first):
    lifted = {}
    lift = back.frame_lift
    shift = (lift+back.rib_height)/2
    for name,(solid,kind,color) in first.items():
        if name.startswith(("B_pad","B_pressure","B_pull")):
            solid = solid.translate((0,-lift,0))
        elif name.startswith("B_spring"):
            station = solid.BoundingBox().ymax-lift
            solid = solid.cut(block(-80,80,station,station+lift+1,-80,80))
        elif name.startswith("B_Toyo_"):
            solid = solid.translate((-85,-shift,0))
        lifted[name] = solid,kind,color
    return lifted


def loading_check(first,opened):
    lift = back.frame_lift
    shift = (lift+back.rib_height)/2
    seat = back.film_depth
    height = back.holder_width/2
    rear = seat-back.holder_thickness
    start = back.rib_x-back.rib_width/2
    path = block(back.holder_left,300,rear-shift,seat-shift,-height,height)
    for low,high in [(seat,seat+back.rib_height),(rear-back.rib_height,rear)]:
        path = path.fuse(block(start,300,low-shift,high-shift,-58.5,58.5))
    path = turn_back(path)
    for name,(shape,_,_) in opened.items():
        if not name.startswith("B_Toyo_") and shape.BoundingBox().ymin<seat:
            assert abs(shape.intersect(path).Volume())<1e-5, name
    holder = first["B_Toyo_frame"][0]
    chamber = first["B_dark_chamber"][0]
    assert holder.translate((.1,0,0)).intersect(chamber).Volume()>20
    assert holder.translate((-1,0,0)).intersect(chamber).Volume()>20
    for offset in np.linspace(0,shift,6):
        assert holder.translate((0,-offset,0)).intersect(chamber).Volume()<1e-5
    rate = back.spring_shear*back.spring_wire**4/(8*back.spring_mean**3*back.spring_turns)
    preload = back.spring_free-back.spring_length
    solid_gap = back.spring_length-lift-(back.spring_turns+2)*back.spring_wire
    assert min(preload-1.5,solid_gap,lift-shift,shift-back.rib_height)>0
    return {"holder_slide_swept_clear":True,"frame_retraction_mm":lift,"holder_retraction_mm":shift,
            "sliding_gap_each_face_mm":lift-shift,"spring_rate_each_N_per_mm":rate,
            "total_seated_force_N":4*rate*preload,"total_open_force_N":4*rate*(preload+lift),
            "coil_bind_margin_mm":solid_gap}


def checks(first,instant):
    receivers = {}
    for key,parts,start,receiver in [("B_dark_chamber",first,back.film_depth,back),
                                      ("L_short_chamber",instant,lomo_seat,lomo)]:
        skin = [face for face in parts[key][0].Faces() if face.geomType()=="BSPLINE"
                and face._geomAdaptor().IsUPeriodic() and face.Area()>10000]
        assert len(skin)==1
        receivers[key] = chamber_checks(start,receiver) | {"periodic_skin_area_mm2":skin[0].Area()}
    handles = [part[0] for name,part in first.items() if name.startswith("D_")]
    slide_gap = min(shape.BoundingBox().ymin for shape in handles)-back.film_depth
    keepout = graflok_bounds()
    instant_gap = min(shape.distance(keepout) for shape in handles)
    for name,(solid,_,_) in instant.items():
        if name.startswith("L_Graflok_"):
            assert abs(solid.cut(keepout).Volume())<1e-5,name
    strap_gap = min(instant["D_"+side+"_arm"][0].distance(instant["L_short_chamber"][0])
                    for side in ["upper","lower"])
    assert min(slide_gap,instant_gap,strap_gap)>0
    wood = first["D_cylindrical_grip"][0]
    bearing = neck_y+mount.strap+mount.flange_thickness+grip.arm_thickness
    grip_axis = wood.BoundingBox().center.y
    assert abs(grip_axis-(2*bearing-grip.arm_thickness-grip.center_y))<1e-5
    assert grip_axis>bearing
    for xpos,zpos in bolt_sites():
        strap = first["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        pad = axial(xpos,zpos,bearing-.03,bearing,mount.head_OD/2)
        pad = pad.cut(axial(xpos,zpos,bearing-1,bearing+1,mount.clearance_hole/2))
        assert abs(pad.cut(strap).Volume())<1e-6
    for side in ["upper","lower"]:
        arm = first["D_"+side+"_arm"][0]
        assert arm.distance(wood)<1e-5 and arm.distance(first["A_M65_flange"][0])<1e-5
    head_gap = (mount.bolt_PCD-mount.base_land_OD-mount.head_OD)/2
    assert head_gap>0 and mount.base_land_height>mount.head_height+grip.arm_thickness
    state = motion(np.linspace(0,travel,1401))
    pickup_gap = min(6-np.abs(state.pickup.real-drive.tab_x)-drive.roller)
    assert pickup_gap>.5
    sweep = motion(np.linspace(0,travel+drive.park_extra,1436))
    contour = outline()
    bearing_gap = min(clearance((pivot-mirror)*np.exp(-1j*angle),contour)+drive.roller-3.5 for angle in sweep.theta)
    stop_gap = np.imag((park_pin()-pivot)*np.exp(-1j*sweep.phi))-3.15-pins["C_park_stop"].reference_od/2
    assert min(stop_gap)>-1e-8 and abs(stop_gap[-1])<1e-8 and bearing_gap>.25
    assert min(sweep.normal.imag * -1)>0 and max(sweep.phi)<math.pi/2
    assert np.allclose(sweep.pickup.imag+drive.roller,drive.input_y+drive.roller+sweep.ext)
    return {"receivers":receivers,"grip_axis_y_mm":grip_axis,
            "grip_to_Toyo_slide_plane_mm":slide_gap,"grip_to_Lomo_envelope_mm":instant_gap,
            "twist_to_short_box_mm":strap_gap,"full_flange_head_seats":4,
            "pivot_bearing_min_plan_clearance_mm":bearing_gap,"near_stop_clearance_mm":stop_gap[1400],
            "park_rod_face_y_mm":sweep.pickup.imag[-1]+drive.roller+head_shift.imag,
            "screw_head_to_helicoid_radial_mm":head_gap,"input_roller_slot_margin_mm":pickup_gap}


def optical_paths(parts):
    axis = rf.axis_z
    obstructions = ["C_shell_lower","C_shell_upper","C_window_surround","C_eye_surround","C_bezel","C_main_gasket"]
    envelope = finder_blank().translate((head_shift.real,head_shift.imag,0))
    for key in ["C_window_surround","C_eye_surround","C_flush_service_cover"]:
        assert abs(parts[key][0].cut(envelope).Volume())<1e-6,key
    body = cq.Compound.makeCompound([parts[name][0] for name in obstructions])
    body = body.translate((-head_shift.real,-head_shift.imag,0))
    radius = max(direct_path["gain"],folded_path["gain"])*rf.pupil_diameter/2
    direct = cq.Solid.makeCylinder(radius,70,(-mirror.real,-27,axis),(0,1,0))
    lateral = cq.Solid.makeCylinder(radius,rf.base,(-mirror.real,mirror.imag,axis),(1,0,0))
    for ray in [direct,lateral]:
        assert body.intersect(ray).Volume()<1e-6
    for ext in np.linspace(0,travel,15):
        angle = 2*motion(ext).theta
        patch = cq.Solid.makeCylinder(radius,48,(mirror.real,mirror.imag,axis),(-math.sin(angle),math.cos(angle),0))
        assert body.intersect(patch).Volume()<1e-6
    field = min(field_at(station,aperture) for station,aperture in
                [(rf.rear,8.75),(eye_plane,7.25),(8,7.25),(rf.main_seat_land,7.6),
                 (main_front,rf.gasket_ID/2),(rf.front,16.4)])
    compression = 1-(plate_y-main_front)/rf.gasket_free
    assert 0<compression<.25 and rf.gasket_ID>32.8 and rf.gasket_OD<rf.main_OD
    lens_blank = parts["C_L6008_blank"][0]
    shell = cq.Compound.makeCompound([parts[name][0] for name in parts if name.startswith(("C_shell","C_bezel_insert"))])
    bore = axial(head_shift.real-mirror.real,axis,lens_blank.BoundingBox().ymax-2,
                 head_shift.imag+rf.front+10,main_radius-.001)
    assert shell.intersect(bore).Volume()<1e-6
    for distance in [.05,.5,1,2,4,6,9,12]:
        assert shell.intersect(lens_blank.translate((0,distance,0))).Volume()<1e-6
    for pair in [("C_shell_lower","C_L6008_blank"),("C_L6008_blank","C_main_gasket"),("C_main_gasket","C_bezel")]:
        assert parts[pair[0]][0].distance(parts[pair[1]][0])<1e-6
    return {"surrounds_and_cover_within_blank":True,"gasket_squeeze_percent":100*compression,
            "front_insertion_nominal_radial_gap_mm":rf.main_radial_clearance,
            "clear_shell_probe_diameter_mm":2*radius,"proxy_full_pupil_field_at_stops_deg":field}


def load_screen(parts,front_y=neck_y):
    def gravity_torque(center, components):
        moment = 0.
        for name,density in components:
            solid = parts[name][0]
            mass = solid.Volume()*density*1e-6
            centroid = solid.Center()
            moment += mass * 9.81 * abs(complex(centroid.x,centroid.y)-center)
        return moment

    rotor = gravity_torque(mirror+head_shift,[("C_profile_cam",2.7),("C_yaw_carrier",2.81),("C_first_surface",2.5),
                          ("C_yaw_lock",7.85),("C_yaw_V",7.85)])
    rocker = gravity_torque(pivot+head_shift,[("C_rocker",2.81),("C_input_pin",7.85),("C_output_pin",7.85),
                                   ("C_input_H",7.85),("C_input_eccentric",2.81),
                                   ("C_input_roller",7.85),("C_output_roller",7.85)])
    state = motion(np.linspace(0,travel,1401))
    adverse = rotor*state.slope + rocker/(drive.input_arm*np.cos(state.phi))
    minimum = min((state.torque-drive.friction_Nmm)*state.slope-adverse)
    peak = max(state.force+adverse)
    spring_rate = drive.steel_modulus*drive.spring_wire**4/(64*drive.spring_mean*drive.spring_turns)
    spring_stress = max(state.torque)*32/(math.pi*drive.spring_wire**3)
    inertia = drive.tab_width*mount.plate**3/12
    bend = peak*55**3/(3*drive.steel_modulus*inertia)
    nose = parts["A_pushrod"][0].BoundingBox()
    straight_area = (drive.tab_width-2.2)*drive.pickup_thickness
    compression = peak*nose.ylen/(drive.pickup_modulus*straight_area)
    assert minimum>0 and bend+compression<.025
    start_y = front_y-mount.bend_radius
    reach = start_y-head_shift.imag
    assert reach>0
    width = 2*(46-mount.fork_inner)
    bridge_inertia = width*mount.strap**3/12
    force = drive.bridge_mass_kg*9.81
    centerline = front_y+mount.strap/2
    radius = mount.bend_radius + mount.strap/2
    level = 69+mount.strap/2
    angles = np.linspace(0,np.pi/2,501)
    loaded_y = centerline-drive.bridge_cg_offset
    stations = np.r_[complex(centerline,46),centerline-radius+radius*np.cos(angles)+
                     1j*(level-radius+radius*np.sin(angles)),
                     np.linspace(start_y,head_shift.imag,1001)[1:]+1j*level,complex(head_shift.imag-5,level)]
    mid = (stations[:-1]+stations[1:])/2
    rotation = force*(mid.real-loaded_y)*np.abs(np.diff(stations))/(drive.steel_modulus*bridge_inertia)
    fraction = np.clip((start_y-mid.real)/reach,0,1)
    slope = 30*mount.fork_offset/reach*(fraction*(1-fraction))**2
    rotation *= 1+slope**2
    min_width = width/(2*math.hypot(1,1.875*mount.fork_offset/reach))
    fork_gap = mount.fork_inner-abs(drive.tab_x+head_shift.real)-drive.tab_width/2
    assert min_width>drive.tab_width and fork_gap>0
    drift = np.sum(rotation*(71.75-mid.imag))
    tilt = np.sum(rotation)
    head_gap = min(parts[name][0].distance(parts["C_shell_lower"][0]) for name in parts if name.startswith("D_"))
    assert head_gap>0
    return {"cam_gravity_bound_Nmm":rotor, "rocker_gravity_bound_Nmm":rocker,
            "min_return_with_gravity_N":minimum,"peak_drive_with_gravity_N":peak,
            "plate_drive_bend_with_gravity_mm":bend, "rod_axial_compression_est_mm":compression,
            "spring_est_rate_Nmm_rad":spring_rate,
            "uncorrected_wire_bending_MPa":spring_stress,
            "combined_bend_width_mm":width,"projected_leg_width_mm":min_width,
            "fork_sweep_run_mm":reach,"fork_rod_lateral_gap_mm":fork_gap,
            "curved_strip_pitch_deg":math.degrees(tilt),
            "curved_strip_shift_mm":drift,"grip_to_RF_housing_mm":head_gap,
            "grip_to_saddle_mm":min(parts[name][0].distance(parts["C_saddle"][0])
                                    for name in parts if name.startswith("D_")),
            "bolt_head_axial_gap_mm":mount.base_land_height-mount.head_height-grip.arm_thickness
            if "A_bolt_0" in parts else None}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source",type=Path)
    args = parser.parse_args()
    verify()
    first = scene(0)
    instant = scene(0,instant=True)
    alternative = {key:part for key,part in instant.items() if key.startswith("L_")}
    result = checks(first,instant)
    result.update(exit_check(instant))
    opened = loading_pose(first)
    result.update(loading_check(first,opened))
    result.update(slide_check(first))
    result["loading_pose_checks"] = overlap_check({key:part for key,part in opened.items() if key.startswith("B_")},0)
    result.update(load_screen(first))
    result.update(optical_paths(first))
    count = 0
    instant_checks = 0
    spring_gaps = []
    margins = check_pin_lengths(instant)
    for ext in np.linspace(0,travel,15):
        current = scene(ext,first) if ext else first
        for key,gap in check_pin_lengths(current,ext!=0).items():
            margins[key] = min(gap,margins.get(key,gap))
        assert current["A_pushrod"][0].distance(current["C_input_roller"][0])<1e-6
        spring_gaps.append(current["C_torsion_return"][0].distance(current["C_mirror_foot_MR74"][0]))
        count += overlap_check(current,ext)
        alternate = {key:value for key,value in current.items() if not key.startswith("B_")} | alternative
        instant_checks += overlap_check(alternate,ext,extra_only=True)
        print(f"Solid interference check: {ext:.3f} mm clear",flush=True)
    parked = scene(travel+drive.park_extra,first)
    parked = {name:part for name,part in parked.items() if not name.startswith("A_")}
    check_pin_lengths(parked,True)
    spring_gaps.append(parked["C_torsion_return"][0].distance(parked["C_mirror_foot_MR74"][0]))
    assert min(spring_gaps)>.10
    result["spring_MR74_min_gap_including_park_mm"] = min(spring_gaps)
    result["pin_length_envelope_gaps_under_1_mm"] = margins
    result["parked_without_front_checks"] = overlap_check(parked,travel+drive.park_extra)
    result["park_position_clear"] = True
    result.update({"positions":15,"BRep_common_operations":count,"solid_count_per_assembly":len(first)})
    result.update({"extra_instax_intersections":instant_checks,"instant_solids":len(instant)})
    assembly(first,"camera_infinity")
    assembly(current,"camera_near")
    assembly(instant,"lomo_camera_infinity")
    assembly(alternate,"lomo_camera_near")
    assembly(instant,"lomo_lightbox","L")
    assembly({key:value for key,value in instant.items() if key.startswith("L_Graflok_")},"lomograflok","L")
    assembly({key:value for key,value in first.items() if not key.startswith(("C_saddle","C_fork_screw"))},"finder","C")
    assembly({"C_saddle":first["C_saddle"]},"saddle","C")
    assembly(first,"grip","D")
    assembly(first,"lightbox","B")
    assembly(opened,"toyo_loading","B")
    assembly(slide_view(first,0),"toyo_holder","B")
    assembly(slide_view(first,84),"toyo_slide","B")
    assembly(first,"front","A")
    lens_parts = {key:part for key,part in first.items() if key.startswith(("A_front","A_rear","A_filter","A_shutter"))}
    assembly(lens_parts,"nikkor_sw65","A")
    for ext,label in [(0,"infinity"),(travel,"near")]:
        sample = {}
        def collect(name,shape,kind,color):
            assert shape.isValid() and len(shape.Solids())==1,name
            sample[name] = (shape.Solids()[0],kind,color)
        front(collect,ext,CFG.stock_adapter)
        overlap_check(sample,0)
        assembly(sample,"adapter_fit_"+label,"A")
    print("STEP reimports passed",flush=True)
    if args.source:
        inspect_source(args.source)
    export_parts(first|alternative)
    drawing()
    audit()
    audit("lomo_")
    result["watertight_single_STLs"] = sum(value[1] not in (BUY,CUT) for value in (first|alternative).values())
    (OUT/"validation.json").write_text(json.dumps(result,indent=2,default=float)+"\n")
    print(result)


if __name__ == "__main__":
    main()
