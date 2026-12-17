"""Build both cameras and the standalone modules from the same parts."""
import csv
import json
import math

import cadquery as cq
import numpy as np
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

import direct
import linkage
import mounting
from handle import handle
from holder import toyo_holder
from graflok import graflok
from body import COLORS, lightbox, bracket, handgrip, instant_back, block, axial, pin, turn_back, layout
from finder import (optics, platforms, finder_blank, plate_y, main_front, main_radius,
                    main_join, main_taper, relay_radius)
from mechanism import OUT, travel, back, motion, mirror, rf, head_shift, field_at, direct_path, folded_path, eye_plane
from direct import inventory as pins
from dry_seals import mount_seals
from render import render


def scene():
    parts = {}
    def add(name,shape,kind,color):
        assert name not in parts
        assert len(shape.Solids()) == 1 and shape.isValid(), name
        if name.startswith("C_") and name!="C_saddle":
            shape = shape.translate((head_shift.real,head_shift.imag,0))
        parts[name] = shape.Solids()[0], kind, color

    lightbox(add)
    toyo_holder(add)
    instant_back(add)
    graflok(add)
    bracket(add)
    handgrip(add)
    handle(add)
    platforms(add)
    optics(add,direct.pickup_slot())
    mounting.front(add)
    direct.components(add)
    return parts|mount_seals(layout)


def overlap_check(parts, ext, extra_only=False, grouping=linkage.group, profile="C_profile_cam"):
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
        if moving and name not in ("C_output_pin",):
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
            if other=="C_flush_service_cover" and name in ("C_fulcrum","C_spindle","C_park_stop","C_spring_base_pin"):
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


def optical_paths(parts):
    axis = rf.axis_z
    obstructions = ["C_shell_lower","C_shell_upper","C_bezel","C_main_gasket"]
    envelope = finder_blank().translate((head_shift.real,head_shift.imag,0))
    for key in ["C_shell_lower","C_shell_upper","C_flush_service_cover"]:
        assert abs(parts[key][0].cut(envelope).Volume())<1e-6,key
    body = cq.Compound.makeCompound([parts[name][0] for name in obstructions])
    body = body.translate((-head_shift.real,-head_shift.imag,0))
    radius = max(direct_path["gain"],folded_path["gain"])*rf.pupil_diameter/2
    direct = cq.Solid.makeCylinder(radius,70,(-mirror.real,-27,axis),(0,1,0))
    lateral = cq.Solid.makeCylinder(radius,rf.base,(-mirror.real,mirror.imag,axis),(1,0,0))
    for ray in [direct,lateral]:
        assert body.intersect(ray).Volume()<1e-6
    glass = parts["C_first_surface"][0]
    hub = mirror+head_shift
    face = min(glass.Faces(),key=lambda surface:abs(complex(surface.Center().x,surface.Center().y)-hub))
    assert abs(face.Area()-rf.mirror_width*rf.mirror_height)<1e-5
    assert abs(glass.Volume()/face.Area()-rf.mirror_thickness)<1e-6
    assert abs(complex(face.Center().x,face.Center().y)-hub)<1e-6
    normal = complex(face.normalAt().x,face.normalAt().y)
    vertical_margin = rf.mirror_height/2-abs(axis-face.Center().z)-radius
    margins = []
    window_gaps = []
    assert relay_radius>=radius
    for ext in np.linspace(0,travel,15):
        angle = 2*motion(ext).theta
        direction = normal*np.exp(.5j*angle)
        reflected = 1-2*direction.real*direction
        assert abs(reflected-1j*np.exp(1j*angle))<1e-6
        margins.append(rf.mirror_width/2-radius/abs(direction.real))
        gauge = cq.Solid.makeCylinder(relay_radius,48,(mirror.real,mirror.imag,axis),(-math.sin(angle),math.cos(angle),0))
        window_gaps.append(body.distance(gauge))
    assert min(window_gaps)>.4
    trigger_top = max(item[0].BoundingBox().zmax for key,item in parts.items() if key.startswith("D_release_"))
    trigger_margin = axis-relay_radius-trigger_top
    assert trigger_margin>0
    assert min(vertical_margin,min(margins))>0
    field = min(field_at(station,aperture) for station,aperture in
                [(rf.rear,8.75),(eye_plane,7.25),(8,7.25),(rf.main_seat_land,7.6),
                 (main_front,rf.gasket_ID/2),(rf.front,16.4)])
    compression = 1-(plate_y-main_front)/rf.gasket_free
    assert 0<compression<.25 and rf.gasket_ID>32.8 and rf.gasket_OD<rf.main_OD
    lens_blank = parts["C_L6008_blank"][0]
    shell = cq.Compound.makeCompound([parts[name][0] for name in parts if name.startswith(("C_shell","C_bezel_insert"))])
    main_axis = head_shift.real-mirror.real
    bore = axial(main_axis,axis,lens_blank.BoundingBox().ymax-2,
                 head_shift.imag+rf.front+10,main_radius-.001)
    assert shell.intersect(bore).Volume()<1e-6
    for distance in [.05,.5,1,2,4,6,9,12]:
        assert shell.intersect(lens_blank.translate((0,distance,0))).Volume()<1e-6
    for pair in [("C_shell_lower","C_L6008_blank"),("C_L6008_blank","C_main_gasket"),("C_main_gasket","C_bezel")]:
        assert parts[pair[0]][0].distance(parts[pair[1]][0])<1e-6
    assert sorted(face.geomType() for face in lens_blank.Faces())==["CONE","CYLINDER","PLANE","SPHERE"]
    taper, = [face for face in lens_blank.Faces() if face.geomType()=="CONE"]
    rim = rf.main_OD/2
    inside,outside = sorted(edge.radius() for edge in taper.Edges() if edge.geomType()=="CIRCLE")
    assert abs(inside-main_join(rf.main_relief))<1e-6 and abs(outside-rim)<1e-6
    assert abs(taper.cut(shell).Area())<1e-6
    assert abs(lens_blank.intersect(shell).Volume())<1e-6
    support = sum(face.Area() for face in shell.Faces() if face.geomType()=="CONE" and
                  abs(face._geomAdaptor().Cone().SemiAngle()-math.atan2(1,rf.main_cone_slope))<1e-7)
    expected = math.pi*(main_radius**2-main_join(0)**2)*math.hypot(1,rf.main_cone_slope)
    assert abs(support-expected)<1e-5
    return {"integral_rims_and_cover_within_blank":True,"gasket_squeeze_percent":100*compression,
            "mirror_center_above_axis_mm":face.Center().z-axis,
            "mirror_axial_probe_min_margin_mm":{"horizontal":min(margins),"vertical":vertical_margin},
            "window_shell_probe":{"diameter_mm":2*relay_radius,"stations":len(window_gaps),"min_gap_mm":min(window_gaps)},
            "trigger_below_relay_probe_mm":trigger_margin,
            "front_insertion_nominal_radial_gap_mm":rf.main_radial_clearance,
            "main_taper":{"axial_per_radial":rf.main_cone_slope,"glass_join_radius_mm":main_join(rf.main_relief),
                          "seat_join_radius_mm":main_join(0),"glass_edge_thickness_mm":rf.main_front-main_taper(rim),
                          "glass_contact_area_mm2":taper.Area(),"seat_area_mm2":support},
            "clear_shell_probe_diameter_mm":2*radius,"proxy_full_pupil_field_at_stops_deg":field}


def pose(parts,extension):
    solids = linkage.pose({name:item[0] for name,item in parts.items()},extension)
    return {name:(solid,*parts[name][1:]) for name,solid in solids.items()}


def chamber_sections(parts):
    level = layout.receiver_sites()[0][1]
    remove = block(-110,110,-20,50,level,80)
    plane = block(-110,110,-20,50,level,level+.025)
    for label,name in [("Toyo","B_dark_chamber"),("Lomo","L_short_chamber")]:
        body = parts[name][0]
        render({name:parts[name]},name+"_inside.png",(-.22,-1,.16),(0,24,0),148,(1220,830))
        view = {"body":(body.cut(remove),"print","body"),"cut":(body.intersect(plane),"section","arm")}
        center = (0,17,-17) if label=="Toyo" else (7,26,-13)
        render(view,label+"_section.png",(.22,-.85,.89),center,150,(1540,1060))


def spring_section(parts):
    center = head_shift+(direct.base+direct.cam_hole)/2
    along = direct.base-direct.cam_hole
    normal = -1j*along/abs(along)
    section = block(-25,25,0,16,69,85).rotate((0,0,0),(0,0,1),np.angle(along,deg=True))
    section = section.translate((center.real,center.imag,0))
    visible = {"C_extension_return":parts["C_extension_return"]}
    for name in ("C_flush_service_cover","C_bearing_bridge","C_bridge_spacer_0","C_bridge_screw_0","C_profile_cam","C_rocker"):
        solid,role,color = parts[name]
        cut = solid.intersect(section)
        if cut.Solids():
            visible[name] = cut,role,color
    (OUT/"order").mkdir(exist_ok=True)
    render(visible,"order/spring_section.png",(normal.real,normal.imag,.15),(center.real,center.imag,76.35),18,(1590,680))


def finder_views(head):
    shells = {name:head[name] for name in ("C_shell_lower","C_shell_upper")}
    raised = shells["C_shell_upper"]
    shells["C_shell_upper"] = (raised[0].translate((0,0,13)),*raised[1:])
    render(shells,"finder_lap.png",(-.25,1,.58),(head_shift.real,head_shift.imag,97),100,(1780,815))
    center = head_shift-mirror.real
    axis = rf.axis_z
    section = block(center.real,center.real+.2,head_shift.imag+5,head_shift.imag+22,axis-2,112)
    seat = {}
    for name in ("C_shell_upper","C_bezel","C_main_gasket","C_L6008_blank"):
        shape,kind,tint = head[name]
        seat[name] = (shape.intersect(section),kind,"mirror" if name=="C_L6008_blank" else tint)
    render(seat,"negative_seat.png",(-1,0,0),(center.real,head_shift.imag+13,axis+15),12,(1460,765))


def solid_size(solid):
    bounds = Bnd_Box()
    BRepBndLib.AddOptimal_s(solid.wrapped,bounds,False,False)
    limits = bounds.Get()
    return tuple(limits[index+3]-limits[index] for index in range(3))


def parts_table(parts):
    with (OUT/"parts.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["name","system","role","width_mm","depth_mm","height_mm","solid_cm3","finish"])
        for name,(solid,kind,color) in sorted(parts.items()):
            system = {"B":"Toyo","L":"Lomo"}.get(name[0],"common")
            writer.writerow([name,system,kind,*[round(value,3) for value in solid_size(solid)],
                             round(solid_volume(solid)/1000,5),color])


def generate():
    assert __debug__, "CAD checks require Python assertions"
    OUT.mkdir(exist_ok=True)
    checks = OUT/"checks"
    checks.mkdir(exist_ok=True)
    parts = scene()
    for name,(solid,_,_) in parts.items():
        assert solid.isValid() and len(solid.Solids())==1,name
    print("Camera solids",len(parts),flush=True)
    parts_table(parts)
    close = pose(parts,travel)
    chamber_sections(parts)
    for label,include in [("Toyo","ABCD"),("Lomo","ACDL")]:
        camera = {name:item for name,item in parts.items() if name[0] in include}
        assembly(camera,label)
        assembly(close,label+"_near",include)
        print(label,len(camera),flush=True)
        render(camera,label+".png",(-.65,1,.33),(37,49,16),303,(1750,1350))
        if label=="Lomo":
            receiver = {key:item for key,item in camera.items() if key.startswith("L_") and not key.startswith("L_Graflok_")}
            render(receiver,"lomo_lip.png",(-.48,-1,.35),(6,22,2),188,(1520,1120))
            render({key:item for key,item in camera.items() if key.startswith("L_")},
                   "lomo_seated.png",(-.55,-1,.47),(4,4,0),207,(1520,1120))
        if label=="Toyo":
            render(camera,"grip.png",(.4,1,.54),(90,79,35),128,(1420,1090))
            render(camera,"grip_exit.png",(.03,1,.10),(72,79,6),186,(1060,1270))
            render(camera,"grip_side.png",(1,.22,.12),(106,74,0),180,(1060,1490))
            mount_view = {key:item for key,item in camera.items() if not key.startswith("B_")}
            render(mount_view,"mount_rear.png",(0,-1,0),(23,40,21),205,(1650,1350))
            render(camera,"chamber_access.png",(0,1,0),(9,45,8),128,(1570,1250))
            render(camera,"support.png",(.25,1,.29),(5,26,60),93,(1520,900))
            render(camera,"pickup.png",(.86,1,.47),(45,40,57),93,(1500,950))
            hardware = {key:part for key,part in camera.items() if key.startswith(("A_pickup","A_pushrod","A_M65_adapter","A_shutter_retainer"))}
            render(hardware,"pickup_mount.png",(-.85,-.72,.48),(53,36,57),81,(1440,990))
            render(hardware,"connector.png",(-.44,1,.39),(11,60,14),120,(1470,1120))
    render({"C_saddle":parts["C_saddle"]},"bracket.png",(-.67,1,.79),(0,15,17),175,(1200,1200))
    for label,prefix in [("Toyo_chamber","B"),("Lomo_chamber","L"),("grip","D"),("front","A")]:
        assembly(parts,label,prefix)
    head = {name:item for name,item in parts.items() if name.startswith("C_") and
            not name.startswith(("C_saddle","C_fork_screw"))}
    assembly(head,"finder")
    assembly(head|{"C_saddle":parts["C_saddle"]},"finder_amazon_fit")
    finder_views(head)
    drive_parts = {name:item for name,item in head.items() if name in pins or name.startswith(
        ("C_flush_service","C_rocker","C_input","C_output","C_park","C_profile","C_spindle","C_spring","C_extension",
         "C_bearing","C_pivot","C_mirror","C_fulcrum","C_bridge","C_yaw","C_first_surface"))}
    assembly(drive_parts,"cassette")
    spring_section(drive_parts)
    bare = {name:item for name,item in drive_parts.items() if not name.startswith(("C_yaw","C_first_surface"))}
    render(bare,"bridge.png",(0,-.32,1),(35.4,-8.6,76),53,(1730,605))
    render(bare,"hook_clearance.png",(0,-.30,1),(31,-7,77),38,(1240,835))
    underside = {name:item for name,item in head.items() if not name.startswith(("C_saddle","C_fork_screw"))}
    render(underside,"finder_underside.png",(0,-.08,-1),(13,-8.28,72),55,(1690,455))
    carrier = {name:item for name,item in drive_parts.items() if name.startswith(("C_yaw","C_first_surface","C_spindle"))}
    hub = mirror+head_shift
    render(head,"mirror_window.png",(-.24,1,.15),(hub.real-3,hub.imag+rf.front-3,rf.axis_z),35,(1360,780))
    render(carrier,"mirror_holder.png",(1,-.3,.7),(hub.real,hub.imag-2,91),39,(1240,970))
    render(carrier,"mirror.png",(.16,1,.34),(hub.real,hub.imag,93),31,(1060,980))
    render(carrier,"mirror_lock.png",(.14,1,.34),(hub.real,hub.imag+3,85.8),14,(1360,700))
    underside = {name:item for name,item in drive_parts.items() if name.startswith(("C_bridge_spacer_0","C_bridge_screw_0","C_output_pin","C_fulcrum","C_extension","C_profile","C_spindle","C_rocker"))}
    render(underside,"extension.png",(.15,.5,-1),(40,-12,75),41,(1400,820))
    assembly({name:close[name] for name in drive_parts},"cassette_near")
    exposed = {name:item for name,item in drive_parts.items() if name!="C_bearing_bridge" and "_upper_" not in name}
    exposed["A_pushrod"] = parts["A_pushrod"]
    render(exposed,"open.png",(.12,-.53,1),(44,-8,76),65,(1890,940))
    detail = {name:item for name,item in exposed.items() if not name.startswith("C_bridge_")}
    render(detail,"infinity.png",(0,-.22,1),(10,-10.5,77.9),14.5,(1600,900))
    (checks/"optics.json").write_text(json.dumps(optical_paths(parts),indent=2,default=float)+"\n")


if __name__=="__main__":
    generate()
