"""Check both exported cameras, assembly paths, fasteners and register."""
from concurrent.futures import ProcessPoolExecutor
import argparse
import csv
import json

import cadquery as cq
import numpy as np
from scipy.spatial import ConvexHull
from OCP.BRepAdaptor import BRepAdaptor_Surface

import audit
import build
import direct
import fastener_check
import handle
import insert_check
import linkage
import mounting
from body import axial, block, sleeve, layout, pin, ring, support_sections, wall_sites
from dry_seals import seal_check
from mechanism import CFG, OUT, direct_path, folded_path, head_shift, lomo, mirror, motion, rf, travel
from mounting import floor, top


checks = OUT/"checks"


def save(name,report):
    (checks/name).write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")


def table(name,head,rows):
    with (OUT/"order"/name).open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(head.split())
        writer.writerows(rows)


def solids(parts):
    return {name:(part.Solids()[0],None,None) for name,part in parts.items()}


def cameras():
    first,second = [audit.read_parts(OUT/(name+".step")) for name in ("Toyo","Lomo")]
    shared = set(first)&set(second)
    for name in shared:
        assert abs(first[name].Volume()-second[name].Volume())<1e-5,name
        assert (first[name].Center()-second[name].Center()).Length<1e-5,name
    assert all(name.startswith(("L_","B_")) for name in set(first)^set(second))
    return first,second,shared


def sleeve_clearance(parts):
    mounted = audit.read_parts("finder_amazon_fit.step")
    sizes = CFG.cassette
    max_length = sizes.bush_length+.10
    max_diameter = sizes.bush_OD+.04
    placement = .02
    measured = {}
    for name,solid in direct.journals(head_shift):
        for actual in (mounted[name],parts[name]):
            assert abs(actual.cut(solid).Volume())<1e-6 and abs(solid.cut(actual).Volume())<1e-6
        bounds = parts[name].BoundingBox()
        lower = "_lower_" in name
        tip = bounds.zmax if lower else bounds.zmin
        ends = (tip-max_length-placement,tip+placement) if lower else (tip-placement,tip+max_length+placement)
        guard = ring(audit.center(parts,name),*ends,max_diameter/2,sizes.bush_ID/2)
        gaps = {}
        for target in ("C_saddle","C_shell_lower","C_yaw_carrier","C_yaw_lock","C_yaw_lock_nut",
                       "B_dark_chamber","L_short_chamber","L_Graflok_case"):
            item = parts[target]
            if target.startswith("C_yaw"):
                item = item.translate((0,0,-.06))
            gap = guard.distance(item)
            assert gap>.30,(name,target,gap)
            if gap<2:
                gaps[target] = round(gap,5)
        measured[name] = dict(thrust_face_mm=round(tip,3),extended_envelope_mm=np.round(ends,3).tolist(),
                              gaps_mm=gaps)
    return dict(geometry_only=True,press_and_shaft_fit_verified=False,seat_depth_error_mm=placement,
                outside_envelope_diameter_mm=max_diameter,max_length_mm=max_length,carrier_drop_mm=.06,
                measured_from_step=measured)


def settled_hook(parts):
    spring = parts["C_extension_return"]
    cover = parts["C_flush_service_cover"]
    floor = 72.50
    drop = spring.BoundingBox().zmin-floor
    assert drop>0
    seated = spring.translate((0,0,-drop))
    assert seated.distance(cover)<1e-5 and abs(seated.intersect(cover).Volume())<1e-5
    assert seated.translate((0,0,-.02)).intersect(cover).Volume()>.001
    for name in ("C_rocker","C_output_pin","C_fulcrum","C_profile_cam","C_bridge_spacer_0"):
        assert abs(seated.intersect(parts[name]).Volume())<1e-5,name
    depth = seated.BoundingBox().zmax-parts["C_profile_cam"].BoundingBox().zmin-.06
    assert depth>1.
    return round(depth,5)


def check_stations(extensions):
    first,second,shared = cameras()
    extra = {name:part for name,part in second.items() if name not in shared}
    stations = []
    margins = {}
    for extension in extensions:
        parts = linkage.pose(first,extension)
        instant = {name:part for name,part in parts.items() if name in shared}|extra
        def gap(one,two):
            return round(parts[one].distance(parts[two]),6)
        gaps = build.check_pin_lengths(solids(parts|extra))
        for key,value in gaps.items():
            margins[key] = min(value,margins.get(key,value))
        assert gap("C_output_pin","C_profile_cam")<1e-5
        stop = gap("C_park_stop","C_rocker")
        if extension<=travel:
            assert gap("C_rocker","A_pushrod")<1e-5
            assert gap("C_saddle","A_pushrod")>.3 and stop>.15
            assert gap("D_release_loop","D_release_barrel")<1e-5
            assert gap("D_release_loop","A_shutter_release_plug")<1e-5
        else:
            assert stop<1e-5
        data = {"extension_mm":extension,"stop_gap_mm":stop,"rocker_cam_gap_mm":gap("C_rocker","C_profile_cam"),
                "rear_wall_mm":parts["C_profile_cam"].BoundingBox().ymin-head_shift.imag+13.6}
        data.update(fulcrum_blade_mm=gap("C_fulcrum","C_profile_cam"),
                    rocker_shell_mm=gap("C_rocker","C_shell_lower"),
                    blade_bridge_mm=gap("C_profile_cam","C_bearing_bridge"),
                    blade_bush_mm=gap("C_profile_cam","C_mirror_upper_bush"))
        data.update(bridge_to_carrier_mm=gap("C_bearing_bridge","C_yaw_carrier"),
                    bridge_to_lock_nut_mm=gap("C_bearing_bridge","C_yaw_lock_nut"),
                    glass_roof_mm=gap("C_first_surface","C_shell_upper"),
                    glass_lower_shell_mm=gap("C_first_surface","C_shell_lower"),
                    glass_spindle_mm=gap("C_first_surface","C_spindle"),
                    rocker_cover_mm=gap("C_rocker","C_flush_service_cover"))
        angle = 2*motion(extension).theta
        origin = mirror+head_shift
        beam = cq.Solid.makeCylinder(max(direct_path["gain"],folded_path["gain"])*rf.pupil_diameter/2,28,
                    (origin.real,origin.imag,rf.axis_z),(-np.sin(angle),np.cos(angle),0))
        data["lock_beam_gap_mm"] = min(parts[key].distance(beam) for key in ("C_yaw_lock","C_yaw_lock_nut"))
        data["nut_bridge_after_float_mm"] = data["bridge_to_lock_nut_mm"]-.06
        assert min(data["bridge_to_carrier_mm"],data["bridge_to_lock_nut_mm"])-.06>.20
        for contact in ("C_profile_cam","C_bridge_spacer_0"):
            assert gap("C_extension_return",contact)<1e-5,(extension,contact)
        data.update(level_hook_depth_at_floor_mm=settled_hook(parts),
                    spring_to_bridge_mm=gap("C_extension_return","C_bearing_bridge"),
                    spring_to_cover_mm=gap("C_extension_return","C_flush_service_cover"),
                    spring_to_rocker_mm=gap("C_extension_return","C_rocker"))
        if extension<=travel:
            spine = handle.route(extension)
            radius = 1/max(spine.curvatureAt(station) for station in np.linspace(.001,.999,240))
            data.update(loop_min_radius_mm=round(radius,4),loop_grip_gap_mm=gap("D_release_loop","D_cylindrical_grip"))
            grasp = pin(handle.axis,-55,25,CFG.grip.diameter/2)
            casing = parts["D_release_loop"]
            tools = [axial(xpos,zpos,layout.fork_front,layout.fork_front+100,3.8)
                     for xpos,zpos in layout.receiver_sites()]
            data.update(cable_to_grasp_mm=round(casing.distance(grasp),4),
                        cable_to_chamber_driver_mm=round(min(casing.distance(tool) for tool in tools),4),
                        cable_behind_lens_rim_mm=round(CFG.taking.register+CFG.taking.front_projection+
                                                       extension-casing.BoundingBox().ymax,4))
            assert data["cable_to_grasp_mm"]>18 and data["cable_behind_lens_rim_mm"]>0
            assert data["cable_to_chamber_driver_mm"]>.5
            assert radius>25 and data["loop_grip_gap_mm"]>5
        assert min(value for key,value in data.items() if key not in ("extension_mm","stop_gap_mm"))>.15,data
        assert min(data["spring_to_rocker_mm"],data["spring_to_cover_mm"],data["blade_bush_mm"])>.15
        data["Toyo_pairs"] = build.overlap_check(solids(parts),extension)
        data["additional_Lomo_pairs"] = build.overlap_check(solids(instant),extension,True)
        print(data,flush=True)
        stations.append(data)
    return stations,margins


def sweep():
    extensions = np.append(np.linspace(0,travel,15),linkage.park)
    stations,margins = [],{}
    with ProcessPoolExecutor(max_workers=4) as workers:
        for batch,gaps in workers.map(check_stations,np.array_split(extensions,4)):
            stations.extend(batch)
            for key,value in gaps.items():
                margins[key] = min(value,margins.get(key,value))
    assert np.allclose([row["extension_mm"] for row in stations],extensions)
    save("motion.json",{"stations":stations,"pin_envelope_gaps_mm":margins})


def spring_install(parts):
    spring = parts["C_extension_return"]
    column = parts["C_bridge_spacer_0"]
    plate = parts["C_bearing_bridge"]
    blade = parts["C_profile_cam"]
    cover = parts["C_flush_service_cover"]
    assert abs(cover.BoundingBox().zmin-70.5)<1e-5
    lift = 7.
    assert spring.BoundingBox().zmin+lift>column.BoundingBox().zmax
    for offset in np.linspace(lift,0,15):
        for key,fixed in [("C_extension_return",[column,cover,parts["C_rocker"],parts["C_fulcrum"]]),
                          ("C_profile_cam",[spring,column,parts["C_rocker"],parts["C_output_pin"]]),
                          ("C_spindle",[parts["C_mirror_lower_bush"]])]:
            lifted = parts[key].translate((0,0,offset))
            for item in fixed:
                if not lifted.BoundingBox().wrapped.IsOut(item.BoundingBox().wrapped):
                    assert abs(lifted.intersect(item).Volume())<1e-5,(key,offset)
    assert max(spring.distance(column),spring.distance(blade))<1e-5
    assert max(column.distance(plate),column.distance(cover))<1e-5
    eye_clear = direct.eye_id-column.BoundingBox().xlen
    assert .30-1e-6<=eye_clear<.50
    axis = audit.center(parts,"C_bridge_spacer_0")
    assert abs(axis-head_shift-direct.base)<1e-5
    screw = parts["C_bridge_screw_0"]
    assert abs(audit.center(parts,"C_bridge_screw_0")-axis)<1e-5
    assert abs(column.BoundingBox().zlen-CFG.cassette.spacer)<1e-5
    clearance = screw.distance(column)
    assert .04<clearance<.06
    assert sum(name.startswith("C_bridge_screw_") for name in parts)==4
    assert not any(name.startswith("C_spring_") for name in parts)
    for surface,level in [(cover,72.45),(plate,79.55)]:
        land = pin(axis,level-.02,level+.02,2.44).cut(pin(axis,level-.1,level+.1,1.2))
        assert abs(land.cut(surface).Volume())<1e-5
    hook = direct.cam_hole+head_shift
    unit = (axis-hook)/abs(axis-hook)
    slot = linkage.tangent_link(hook,2.5,hook+10*unit,2.5,79.4,83)
    assert slot.distance(plate)>.19
    guide = pin(hook-.30*unit,76.75,87,.375)
    probe_gap = min(guide.distance(target) for target in (blade,plate,spring,parts["C_rocker"]))
    assert probe_gap>.30
    center = audit.center(parts,"C_pivot_upper_bush")
    bore_radius = CFG.cassette.bush_OD/2
    rim = pin(center,79.51,82.49,5.50).cut(pin(center,79,83,bore_radius+.001))
    lower = block(center.real-6,center.real+6,center.imag-6,center.imag,79,83)
    assert abs(rim.intersect(lower).cut(plate).Volume())<1e-5
    return {"hook_lane_diameter_mm":5,"hook_lane_length_mm":10,"guide_probe_OD_mm":.75,
            "guide_clearance_mm":probe_gap,"relief_side_bore_wall_min_mm":5.50-bore_radius,
            "insertion_lift_mm":lift,"samples_per_part":15,"eye_diametral_clearance_mm":eye_clear,
            "screw_to_spacer_radial_mm":clearance,"verified_capture_land_OD_mm":4.88,
            "settling_check":"Level coil at floor, cam 0.06 above center; excludes coil tilt, hook twist and shock.",
            "fixed_end":"Closed eye around bridge spacer 0; captured by both plates",
            "hook_depth_mm":spring.BoundingBox().zmax-blade.BoundingBox().zmin}


def pickup_swing(rod,knee,release,angle,approach):
    half = CFG.pickup.rail_width/2
    pivot = complex(rod.center.x+half,8.)
    end = rod.ymax+CFG.pickup.shim-CFG.pickup.shim_min
    bands = [(half,rod.ymin,knee-20,floor),(rod.xlen/2,knee-20,end,floor),
             (rod.xlen/2,knee,end,rod.zmin)]
    turns = np.linspace(0,np.deg2rad(angle),8)
    for width,start,stop,bottom in bands:
        corners = np.array([complex(rod.center.x+offset,level+release)
                            for offset in (-width,width) for level in (start,stop)])
        positions = pivot+(corners-pivot)*np.exp(-1j*turns[:,None])
        sag = max(abs(corners-pivot))*(1-np.cos(turns[1]/2))+.002
        square = sag*np.array([1+1j,1-1j,-1+1j,-1-1j])
        for before,after in zip(positions,[*positions[1:],positions[-1]+1j*approach]):
            points = (np.r_[before,after][:,None]+square).ravel()
            coords = np.column_stack((points.real,points.imag))
            outline = coords[ConvexHull(coords).vertices]
            yield cq.Workplane("XY",origin=(0,0,bottom)).polyline(outline.tolist()).close().extrude(top-bottom).val()


def access(parts,parked):
    rod = parts["A_pushrod"].BoundingBox()
    board = parts["A_pickup_plate"].BoundingBox()
    approach = board.ymax+rod.ylen
    knee = rod.ymax-CFG.mount.bend_radius-CFG.mount.strap
    release,swing = .64,21.
    assert linkage.park-travel<release<CFG.pickup.shim_min
    assert not any(name.startswith("A_pickup_spacer") for name in parts)
    def clear(path,targets):
        bounds = path.BoundingBox().wrapped
        for name,part in targets.items():
            if not bounds.IsOut(part.BoundingBox().wrapped):
                assert abs(path.intersect(part).Volume())<1e-5,("pickup access",name)
    angle = np.deg2rad(CFG.grip.release.plug_angle)
    origin = parts["A_shutter"].BoundingBox().ymin+CFG.grip.release.plug_y
    withdrawal = pin(0,34.36,handle.plug_radius+20,2.9).rotate((0,0,0),(0,1,0),90+np.rad2deg(angle))
    unplugged = {name:part for name,part in parts.items() if name not in ("D_release_loop","A_shutter_release_plug")}
    clear(withdrawal.translate((0,origin,0)),unplugged)
    fixed = {name:part for name,part in unplugged.items()
             if name!="A_pushrod" and (not name.startswith("A_pickup_") or name=="A_pickup_plate")}
    for level in CFG.pickup.levels:
        nut = parts[f"A_pickup_nut_{level}"].BoundingBox()
        clear(axial(nut.center.x,level,nut.ymin-18,nut.ymin,3.5),fixed)
    obstacles = {name:parked.get(name,part) for name,part in fixed.items()}
    for start,bottom in ((rod.ymin,floor),(knee,rod.zmin)):
        clear(block(rod.xmin,rod.xmax,start,rod.ymax+release,bottom,top),fixed)
    for path in pickup_swing(rod,knee,release,swing,approach):
        clear(path,obstacles)
    stock = CFG.mount
    radius = np.hypot(stock.return_end,stock.return_tangent+stock.bend_radius+stock.plate)+.01
    clock = axial(0,0,board.ymin,approach,radius)
    plate = parts["A_pickup_plate"]
    assert abs(plate.cut(clock).Volume())<1e-5
    clear(clock,{name:part for name,part in obstacles.items() if linkage.group(name)!="linear"})
    levers = [part for name,part in parts.items() if name.startswith("A_shutter_lever_")]
    lever_radius = 39.1
    envelope = axial(0,0,min(lever.BoundingBox().ymin for lever in levers),
                     max(lever.BoundingBox().ymax for lever in levers),lever_radius)
    assert all(abs(lever.cut(envelope).Volume())<1e-5 for lever in levers)
    lever_gap = envelope.distance(plate)
    assert lever_gap>1
    return {"service_extension":travel,"board_swing_radius_mm":radius,"nut_tool_OD_mm":7,
            "first_step":"Unscrew cable at shutter. Withdraw and park flexible loop outside lensboard swing.",
            "release_plug_withdrawal_mm":20,
            "shutter_lever_envelope_radius_mm":lever_radius,"plate_to_lever_envelope_mm":lever_gap,
            "pickup_release":"Remove M2 hardware and shims; ease forward, swing foot toward grip then withdraw forward.",
            "release_forward_mm":release,"swing_toward_grip_deg":swing}


def service(parts):
    spec = CFG.flange
    shoulder = parts["A_female_M65x1_envelope"].BoundingBox().ymax
    base = shoulder+spec.rear_land_height
    spindle = sleeve(shoulder-spec.male_length,shoulder,spec.thread_OD/2,spec.male_bore/2)
    swept = spindle.fuse(sleeve(shoulder,base,spec.rear_land_OD/2,spec.male_bore/2),
                         sleeve(base,base+150,spec.barrel_OD/2,spec.male_bore/2))
    for name,part in parts.items():
        if name.startswith("A_") and name not in ("A_female_M65x1_envelope","A_light_sleeve"):
            continue
        if not swept.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped):
            assert abs(swept.intersect(part).Volume())<1e-5,name
    return {"bare_helicoid_axial_envelope_clear_without_heads":True}|lomo_loading(parts)


def lomo_loading(parts):
    chamber = parts["L_short_chamber"]
    case = parts["L_Graflok_case"]
    seat = case.BoundingBox().ymax
    lift = lomo.loading_lift
    rib = parts["L_Graflok_rib"].BoundingBox()
    margin = seat+lift-rib.ymax
    assert margin>.35 and lift<lomo.slot_setback
    upper,lower = parts["L_keeper_-1"],parts["L_keeper_1"]
    assert abs(upper.mirror("XY").cut(lower).Volume())<1e-5
    assert abs(lower.mirror("XY").cut(upper).Volume())<1e-5
    engagement = {}
    for label,keeper,sign in [("upper",upper,1),("lower",lower,-1)]:
        bounds = keeper.BoundingBox()
        reach = (case.BoundingBox().zmax-bounds.zmin if sign>0 else bounds.zmax-case.BoundingBox().zmin)
        assert abs(reach-(lomo.slot_depth-lomo.slot_floor_gap))<1e-5
        assert abs(bounds.xlen-lomo.tongue_span)<1e-5 and bounds.xlen<lomo.slot_span
        assert abs(bounds.ymax-(seat-lomo.slot_setback))<1e-5
        assert abs(bounds.ylen-lomo.keeper_thickness)<1e-5
        assert keeper.distance(chamber)<1e-5 and keeper.distance(case)<1e-5
        assert keeper.intersect(case.translate((0,-.05,0))).Volume()>1
        engagement[label] = round(reach,4)
    fixed = {name:part for name,part in parts.items()
             if not name.startswith(("L_Graflok_","L_keeper_","L_lip_screw_"))}
    def clear(path,obstacles):
        envelope = path.BoundingBox().wrapped
        for name,solid in obstacles.items():
            if not envelope.IsOut(solid.BoundingBox().wrapped):
                assert abs(path.intersect(solid).Volume())<1e-5,name
    moving = {name:part for name,part in parts.items() if name.startswith("L_Graflok_")}
    moving["L_keeper_-1"] = upper
    stroke = case.BoundingBox().xmax-chamber.BoundingBox().xmin+5
    for name,part in moving.items():
        bounds = part.BoundingBox()
        clear(block(bounds.xmin-stroke,bounds.xmax,bounds.ymin-lift,bounds.ymax-lift,
                    bounds.zmin,bounds.zmax),fixed)
        clear(block(bounds.xmin,bounds.xmax,bounds.ymin-lift,bounds.ymax,
                    bounds.zmin,bounds.zmax),fixed)
    base = lower.BoundingBox()
    clear(block(base.xmin,base.xmax,base.ymin,base.ymax,base.zmin-50,base.zmax),fixed|moving)
    gaps = {}
    for label,vector in [("right",(1,0,0)),("top",(0,0,1)),("bottom",(0,0,-1))]:
        offset = tuple(value*(lomo.case_clearance-.01) for value in vector)
        assert abs(case.translate(offset).intersect(chamber).Volume())<1e-5
        offset = tuple(value*(lomo.case_clearance+.01) for value in vector)
        assert case.translate(offset).intersect(chamber).Volume()>.1
        gaps[label] = lomo.case_clearance
    return {"rail_clearances_mm":gaps,"keeper_engagement_mm":engagement,
            "keeper_side_clearance_mm":(lomo.slot_span-lomo.tongue_span)/2,
            "keeper_slot_free_width_mm":round(lomo.slot_width-lomo.keeper_thickness,4),
            "keeper_route":"Carry the unscrewed upper strip in the top slot. Slide from left off the seat, then seat the rib. Offer the lower strip from below. Two screws per strip.",
            "left_entry_sweep_mm":round(stroke,3),"loading_lift_mm":lift,
            "rib_to_seat_during_slide_mm":round(margin,4),
            "entry_seating_and_lower_strip_sweeps_clear":True}


def support_check(parts):
    arm = parts["C_saddle"]
    stock = CFG.mount
    inner,outer = stock.bend_radius,stock.bend_radius+stock.strap
    bends = []
    seats = []
    for face in arm.Faces():
        if face.geomType()=="CYLINDER":
            cylinder = BRepAdaptor_Surface(face.wrapped).Cylinder()
            if abs(cylinder.Axis().Direction().X())>.99999:
                width = stock.support_width
                bounds = face.BoundingBox()
                assert np.allclose([bounds.xmin,bounds.xmax],[-width/2,width/2])
                assert abs(face.Area()-np.pi/2*cylinder.Radius()*width)<1e-5
                bends.append(cylinder.Radius())
        if face.geomType()=="CONE":
            bounds = face.BoundingBox()
            assert np.allclose([bounds.xlen,bounds.zlen,bounds.zmin],[5.1,1.2,69])
            seats.append(complex(bounds.center.x,bounds.center.y))
    assert len(bends)==2 and np.allclose(sorted(bends),[inner,outer])
    radius = layout.web_radius
    land = layout.outer.land_radius
    assert radius>land
    coverage_band = sleeve(layout.box_front+.1,layout.fork_front-.1,radius-.01,land-1)
    assert abs(coverage_band.cut(arm).Volume())<1e-5
    overlap = {}
    for name in ("B_dark_chamber","L_short_chamber"):
        seats_at_front = [face for face in parts[name].Faces() if face.geomType()=="PLANE"
                          and abs(face.Center().y-layout.box_front)<1e-5]
        boundary = max(seats_at_front,key=lambda face:face.Area()).outerWire()
        actual = max(np.hypot(point.x,point.z) for point in boundary.sample(.001)[0])
        assert abs(actual-land)<.001 and actual<radius-.01
        overlap[name] = round(radius-actual,4)
    shoulders = [edge for edge in arm.Edges() if edge.geomType() in ("BEZIER","BSPLINE")
                 and edge.BoundingBox().zlen>40]
    assert len(shoulders)==4
    for edge in shoulders:
        neck,rim = sorted((0.,1.),key=lambda station:abs(edge.positionAt(station).x))
        assert abs(abs(edge.positionAt(neck).x)-stock.support_width/2)<1e-5
        assert np.allclose([abs(edge.positionAt(rim).x),edge.positionAt(rim).z],[radius,0])
        assert all(abs(edge.tangentAt(end).z)>1-1e-8 for end in (neck,rim))
        assert np.allclose([edge.curvatureAt(neck),edge.curvatureAt(rim)],[0,1/radius],atol=1e-8)
        assert all(abs(edge.tangentAt(station).z)>.7 for station in np.linspace(0,1,51))
    assert len(seats)==len(wall_sites())==4
    for site in wall_sites():
        assert min(abs(center-site-head_shift) for center in seats)<1e-5
    clearance = []
    for name,part in parts.items():
        if not name.startswith("C_clamp_screw_"):
            continue
        center = part.BoundingBox().center
        gauge = pin(complex(center.x,center.y),67,71,2.3)
        clearance.append(round(arm.distance(gauge),4))
    assert min(clearance)>.75
    _,pad,bend_y,bend_z = support_sections()
    bench_angle = np.degrees(np.arctan(.25/50))
    samples = []
    for angle,shift in [(0,0),(1,-.3),(-1,-.3),(bench_angle,-.3),(-bench_angle,-.3)]:
        probe = pad.rotate((0,bend_y,bend_z),(1,bend_y,bend_z),angle).translate((0,0,shift))
        gaps = {}
        for prefix in ("B_","L_"):
            gap,name = min((probe.distance(solid),name) for name,solid in parts.items()
                           if name.startswith(prefix) and solid.BoundingBox().zmax>65)
            gaps[name] = round(gap,4)
            if abs(angle)<=bench_angle:
                assert gap>.35,(angle,name,gap)
        samples.append({"down_pitch_deg":angle,"height_change_mm":shift,"nearest_back_gap_mm":gaps})
    return {"bend_radii_mm":sorted(bends),"centered_width_mm":stock.support_width,
            "web_radius_mm":radius,"radial_overhang_mm":overlap,
            "shoulder_end_curvature_per_mm":[0,1/radius],"pad_countersinks":len(seats),
            "clamp_tool_OD4.6_edge_margin_mm":clearance,
            "pad_screen":"Solid pad envelope vs both backs. Zero gap means possible interference. Pickup adjustment is evaluated separately in accuracy.json.",
            "bench_max_rise_over_50_mm":.25,"samples":samples}


def interfaces():
    first,second,shared = cameras()
    for label,parts,instant in [("Toyo",first,False),("Lomo",second,True)]:
        camera = solids(parts)
        report,closures = mounting.joint_checks(camera,"L_short_chamber" if instant else "B_dark_chamber")
        translating = {name for name in camera if linkage.group(name)=="linear"}
        report.update(mounting.outer_access(camera,layout,translating))
        report.update(seal_check(camera,layout,instant,closures))
        if instant:
            report.update(service(parts))
        print(label,"mount and back checked",flush=True)
        save(label+".json",report)


def grip_access(parts):
    center = handle.axis
    spec = CFG.grip
    bolt = parts["D_grip_bolt"].BoundingBox()
    chain = ["grip_bolt","upper_washer","upper_arm","cylindrical_grip","lower_arm",
             "lower_washer","standoff","locknut"]
    for upper,lower in zip(chain,chain[1:]):
        assert parts["D_"+upper].distance(parts["D_"+lower])<1e-5,(upper,lower)
    grip = parts["D_cylindrical_grip"]
    assert abs(grip.BoundingBox().zlen-spec.length-spec.crown)<1e-4
    for lift in np.linspace(.1,spec.crown+1,10):
        assert parts["D_upper_arm"].translate((0,0,lift)).distance(grip)>.05
    def corridor(tool,omit):
        bounds = tool.BoundingBox().wrapped
        for name,solid in parts.items():
            if name not in omit and not bounds.IsOut(solid.BoundingBox().wrapped):
                assert abs(tool.intersect(solid).Volume())<1e-5,("grip access",name)
    corridor(pin(center,bolt.zmin,bolt.zmax+spec.bolt,3.10),{"D_grip_bolt","D_locknut"})
    corridor(pin(center,handle.head+.001,bolt.zmax+spec.bolt,5.15),{"D_grip_bolt"})
    corridor(pin(center,handle.seat+.001,handle.crown+30,6.2),{"D_grip_bolt","D_upper_washer"})
    corridor(pin(center,bolt.zmin-50,handle.nut_face-.001,8),{"D_grip_bolt","D_locknut"})
    release = spec.release
    button = parts["D_release_button"]
    barrel = parts["D_release_barrel"]
    assert barrel.distance(grip)<1e-5
    def along(start,end,radius):
        return handle.on_release(pin(0,start,end,radius)).translate((center.real,center.imag,0))
    cable = {"D_release_button","D_release_barrel","D_release_lock","D_release_loop"}
    corridor(along(-49,75,2.9),cable)
    corridor(along(-release.barrel_length,75,release.barrel/2+.2),cable)
    corridor(along(.001,75,release.shoulder/2+.2),cable)
    stroke_top = handle.button_base+release.stroke
    corridor(along(handle.button_base,stroke_top+handle.button_height,handle.button_radius),{"D_release_button"})
    corridor(along(-1-release.stroke,stroke_top,handle.stem_radius),{"D_release_button"})
    pressed = button.translate(tuple(release.stroke*value for value in handle.outlet))
    assert pressed.distance(grip)>.9 and pressed.distance(barrel)>.2
    assert pressed.distance(parts["D_release_lock"])>.4
    start = handle.route(0).startPoint()
    shift = center.real-start.x
    assert shift>release.inset and abs(shift-release.inset-release.barrel_length*handle.normal[0])<1e-5
    projection = parts["D_locknut"].BoundingBox().zmin-bolt.zmin
    assert 2<projection<4 and projection+spec.locknut<24
    return {"clamp_path":chain,"projection_mm":round(projection,4),"bolt_insertion_diameter_mm":6.2,
            "bottom_socket_OD_mm":16,"strap_spacing_mm":spec.length,"crown_mm":spec.crown,
            "button_head_travel_mm":release.stroke,"forward_tilt_deg":release.tilt,
            "inboard_cant_deg":release.cant,"seat_inboard_mm":release.inset,
            "exit_inboard_mm":round(shift,4),"exit_forward_mm":round(start.y-center.imag,4),
            "exit_height_mm":round(start.z,4),"grasp_zone_z_mm":[-55,25],
            "shoulder_radial_gap_mm":(release.socket-release.shoulder)/2,
            "barrel_radial_gap_mm":(release.bore-release.barrel)/2,
            "tip_insertion_OD_mm":5.8,"pressed_grip_gap_mm":round(pressed.distance(grip),4),
            "free_casing_mm":handle.flex_length,"positive_retention":False,
            "limits":"Nominal only. Verify actual plug passage, fixed shoulder, lock access, return, hand clearance and resistance to lift. Test printed core load and creep."}


def bridge_fit(parts):
    plate,cover,shell = (parts[name] for name in ("C_bearing_bridge","C_flush_service_cover","C_shell_lower"))
    assert abs(plate.BoundingBox().zlen-CFG.cassette.bridge)<1e-5
    assert abs(cover.BoundingBox().zlen-CFG.cassette.cover_thickness)<1e-5
    clearance = plate.distance(shell)
    assert clearance>.40
    post_gaps = []
    for index in range(4):
        screw = parts[f"C_bridge_screw_{index}"]
        spacer = parts[f"C_bridge_spacer_{index}"]
        assert abs(screw.distance(spacer)-(CFG.cassette.post_ID-2)/2)<1e-5
        assert spacer.distance(plate)<1e-5 and spacer.distance(cover)<1e-5
        assert screw.distance(plate)<1e-5
        post_gaps.append(screw.distance(shell))
    assert min(post_gaps)>.50
    spindle = direct.inventory["C_spindle"]
    lock_margin = spindle.full_land()[1]-parts["C_yaw_lock"].Center().z
    assert lock_margin>.2
    tip = spindle.envelope()[1]
    cap = pin(audit.center(parts,"C_spindle"),tip-.1,tip,1.)
    carrier = parts["C_yaw_carrier"]
    assert cap.distance(carrier)>.30
    heads = [name for name in parts if name.startswith(("C_cover_screw_","C_bridge_screw_","C_clamp_screw_"))]
    centers = [audit.center(parts,name) for name in heads]
    pitch = min(abs(site-other) for index,site in enumerate(centers) for other in centers[:index])
    assert len(heads)==13 and pitch>7
    return {"underside_M2_count":len(heads),"minimum_M2_spacing_mm":pitch,
            "bridge_shell_clearance_mm":clearance,"screw_shell_gaps_mm":post_gaps,
            "lock_below_full_land_end_mm":lock_margin,"shaft_tip_center_clearance_mm":cap.distance(carrier)}


def mirror_install(parts):
    glass = parts["C_first_surface"]
    carrier = parts["C_yaw_carrier"]
    spindle = audit.center(parts,"C_spindle")
    normal = audit.front_normal(parts)
    bounds = glass.BoundingBox()
    assert abs(bounds.zlen-rf.mirror_height)<1e-5
    assert abs(glass.Center().z-rf.axis_z-rf.mirror_center_rise)<1e-5
    assert abs(audit.center(parts,"C_first_surface")+normal*rf.mirror_thickness/2-spindle)<1e-5
    assert glass.distance(carrier)<1e-6 and abs(glass.intersect(carrier).Volume())<1e-6
    depth = .001
    contact = glass.translate((-depth*normal.real,-depth*normal.imag,0)).intersect(carrier)
    lands = sorted(contact.Solids(),key=lambda land:land.Center().z)
    assert len(lands)==2
    assert np.allclose([land.Center().z for land in lands],CFG.trim.land_z,atol=1e-5)
    areas = [land.Volume()/depth for land in lands]
    assert np.allclose(areas,CFG.trim.width*1.3,atol=1e-4)
    approach = glass.translate((.1*normal.real,.1*normal.imag,0))
    for lift in np.linspace(0,rf.mirror_height,11):
        assert approach.translate((0,0,lift)).distance(carrier)>.09
    stage = [shape for name,shape in parts.items() if name.startswith("C_yaw_") or name=="C_first_surface"]
    group = cq.Compound.makeCompound(stage)
    roof = parts["C_shell_upper"]
    gaps = [roof.translate((0,0,lift)).distance(group) for lift in range(17)]
    assert min(gaps)>.2
    return {"glass_bottom_above_hub_base_mm":bounds.zmin-carrier.BoundingBox().zmin,
            "glass_z_mm":[bounds.zmin,bounds.zmax],"land_contact_mm2":areas,
            "top_lift_min_gap_mm":min(gaps),"top_lift_samples":len(gaps)}


def review():
    (OUT/"order").mkdir(exist_ok=True)
    first,second,shared = cameras()
    near = linkage.pose(first,travel)
    data = {"bridge_fit":bridge_fit(first),"support":support_check(first|second),"spring_install":spring_install(first),"handle":grip_access(first|second),
            "mirror_fit":mirror_install(first),"infinity":audit.cassette_access(first,0),
            "close":audit.cassette_access(near,motion(travel).theta),
            "pickup":access(near,linkage.pose(first,linkage.park))}
    settings = json.loads((audit.ROOT/"design.json").read_text())
    for name,model in (("Toyo",first),("Lomo",second)):
        origin = audit.center(model,"C_spindle")
        assert abs(origin-mirror-head_shift)<1e-6 and abs(origin-audit.center(model,"C_cube")-rf.base)<1e-6
        loaded = audit.read_parts(OUT/(name+"_near.step"))
        expected = linkage.pose(model,travel)
        assert loaded.keys()==expected.keys()
        for key,part in loaded.items():
            assert (part.Center()-expected[key].Center()).Length<1e-4,(name,key)
        data[name] = audit.stack(model,loaded,settings,name=="Lomo")
    parts = first|second
    data["amazon_sleeve"] = sleeve_clearance(parts)
    boxes = {name:solid.BoundingBox() for name,solid in parts.items()}
    heads = []
    for joint in fastener_check.joints:
        names = sorted(name for name in parts if name.startswith(joint.prefix))
        assert len(names)==joint.count,joint.prefix
        heads.extend(fastener_check.check(joint,name,parts,boxes) for name in names)
    data["head_approaches"] = [row[0] for row in heads]
    table("screw_stacks.csv","part stage access head_OD head_height inset length stack reach spare_negative_is_through",heads)
    gauges = insert_check.check(parts)
    data["insert_gauges"] = len(gauges)
    table("heatsets.csv","site print screw thread knurl_OD length pilot depth reach overlap floor_gap tool_OD full_boss X Y Z press_X press_Y press_Z",gauges)
    cassette = audit.read_parts(OUT/"cassette.step")
    mounted = {name:solid for name,solid in cassette.items() if not name.startswith(("C_yaw_","C_first_surface"))}
    shell = first["C_shell_lower"]
    offsets = [16,14,11,9,8,7,6,5,4,3,2,1.5,1,.5,.25,0]
    print(len(heads),"heads;",len(mounted),"parts before mirror")
    for offset in offsets:
        for name,solid in mounted.items():
            if solid.BoundingBox().zmax-offset>shell.BoundingBox().zmin:
                assert abs(solid.translate((0,0,-offset)).intersect(shell).Volume())<1e-5,(offset,name)
    data["insertion_offsets_mm"] = offsets
    save("review.json",data)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action",choices=["sweep","review","interfaces","all"],nargs="?",default="all")
    selected = parser.parse_args().action
    for action in (sweep,review,interfaces):
        if selected in ("all",action.__name__):
            action()
