"""Integral front baffle and removable back seals for the Ø82 studies. Dimensions in mm."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
import trimesh

from body import BUY, axial, block, bolt_sites, flange_bosses, heat, seal_groove, sleeve, strap_root
from build import loading_check, loading_pose
from graflok import exit_check
from holder import slide_check
from mechanism import back, lens, lomo, lomo_seat, mount, ray_radius, travel
from printcheck import assess


def frame_outline(frame,side,free):
    width = side*frame.width/2
    lug = side*(frame.groove_width+(frame.tab_interference if free else 0))/2
    def edge(radius,length,station):
        points = [(-length-width,radius+width)]
        for center in (-station,station):
            points.extend([(center-4,radius+width),(center-2,radius+lug),
                           (center+2,radius+lug),(center+4,radius+width)])
        return points
    top = edge(frame.center_z,frame.center_x,40)
    right = [(high,-along) for along,high in edge(frame.center_x,frame.center_z,30)]
    half = top+right
    return half+[(-horizontal,-vertical) for horizontal,vertical in half]


def rear_seal(frame,seat,free=False):
    thick = frame.free if free else frame.depth
    path = cq.Workplane("XZ",origin=(0,seat+frame.depth,0))
    for side in (1,-1):
        path = path.polyline(frame_outline(frame,side,free)).close()
    return path.extrude(thick).val()


def spigot_end(layout):
    return layout.grip_face+layout.pattern.flange_thickness-layout.pattern.male_length


def mount_seals(layout):
    band = sleeve(layout.grip_rear,layout.grip_face,layout.pattern.seal_outer_radius,33.25)
    root = strap_root(layout.grip_face,layout)
    sectors = band.cut(root,root.mirror("XY")).clean().Solids()
    assert len(sectors)==2 and all(piece.isValid() for piece in sectors)
    return {"D_gap_seal_"+side:(piece,BUY,"seal") for side,piece in
            zip(("left","right"),sorted(sectors,key=lambda item:item.Center().x))}


def back_seal(layout,instant):
    name,seat = ("L_gate_seal",lomo_seat) if instant else ("B_gate_seal",back.film_depth)
    return {name:(rear_seal(layout.pattern.rear_frame,seat),BUY,"seal")}


def air_test(box,frame_seal,layout,seat,baffle=None,closures=()):
    frame = layout.pattern.rear_frame
    end = spigot_end(layout)
    center = (0,(seat+end)/2,0)
    outside = (92,seat,0)
    boundary = block(-95,95,seat-20,end+8,-78,78)
    cover = block(-frame.center_x,frame.center_x,seat-.5,seat-.25,-frame.center_z,frame.center_z)
    contact = block(-frame.center_x,frame.center_x,seat-.25,seat,-frame.center_z,frame.center_z)
    band = contact.cut(block(-frame.center_x+.5,frame.center_x-.5,seat-1,seat+1,
                             -frame.center_z+.5,frame.center_z-.5))
    rear_cap = cover.fuse(band).clean()
    collar = layout.pattern.collar
    if baffle is not None:
        study = layout.baffle
        tip = end+study.engagement
        radius = (study.tube_ID+study.tube_OD)/4
    else:
        tip = layout.box_front+collar.height
        radius = (collar.exit_radius+collar.tip_radius)/2
    test_cap = axial(0,0,tip,tip+.2,radius)
    air = boundary.cut(box,rear_cap)
    def connected(domain):
        volumes = domain.Solids()
        assert all(part.isValid() for part in volumes)
        interior = [part for part in volumes if part.isInside(center)]
        assert len(interior)==1 and any(part.isInside(outside) for part in volumes)
        return interior[0].isInside(outside)
    split_frame = frame_seal.cut(block(0,70,seat-1,seat+.10,-.05,.05))
    if baffle is not None:
        controls = {}
        if closures:
            controls["without_nuts"] = connected(air.cut(baffle,test_cap,frame_seal))
            assert controls["without_nuts"]
            baffle = baffle.fuse(*closures).clean()
        capped = air.cut(baffle,test_cap)
        opened = air.cut(baffle.translate((0,.10,0)),test_cap.translate((0,.10,0)),frame_seal)
        results = {"both_capped":connected(capped.cut(frame_seal)),
                   "rear_notch_0.10":connected(capped.cut(split_frame)),
                   "rim_lift_0.10":connected(opened)}|controls
        assert not results["both_capped"] and results["rear_notch_0.10"] and results["rim_lift_0.10"],results
        return results
    results = {"rear_test_throat_capped":connected(air.cut(test_cap,frame_seal)),
               "rear_notch_0.10_throat_capped":connected(air.cut(test_cap,split_frame)),
               "front_cap_at_spigot_plane_without_metal":connected(air.cut(test_cap.translate((0,end-tip,0)),frame_seal))}
    assert not results["rear_test_throat_capped"] and results["rear_notch_0.10_throat_capped"],results
    assert results["front_cap_at_spigot_plane_without_metal"],results
    return results


def compression(free,seated):
    squeeze = 1-seated/free
    assert .10 <= squeeze <= .30,(free,seated)
    return round(100*squeeze,3)


def throat_check(layout):
    spec = layout.pattern
    collar = spec.collar
    start = layout.box_front
    step = start+collar.ledge_height
    tip = start+collar.height
    end = spigot_end(layout)
    aperture = mount.throat/2
    spigot = spec.male_bore/2
    axial_error,radial_error = collar.axial_allowance,collar.radial_allowance
    crest = collar.thread_clear_diameter/2
    assert 0<axial_error and 0<radial_error and crest<=spec.thread_OD/2
    assert start<step<layout.grip_face<tip<end, "Invalid ledge, overlap or spigot clearance; measure before changing the lip"
    overlap = tip-layout.grip_face
    gap = end-tip
    shoulder = layout.grip_face-step
    clearance = crest-collar.tip_radius
    assert min(overlap,gap,shoulder)>axial_error
    assert min(clearance,layout.grip_inner-collar.outer_radius)>radial_error
    at_step = aperture+(collar.exit_radius-aperture)*collar.ledge_height/collar.height
    wall = min(collar.outer_radius-aperture,collar.tip_radius-at_step)
    tangent = aperture+(spigot-aperture)*collar.height/(end-start)
    assert wall>1.1 and aperture>collar.exit_radius>tangent
    film_radius = max(math.hypot(back.film_width,back.film_height),math.hypot(lomo.sheet_width,lomo.sheet_length))/2
    source = crest-radial_error
    projected = source-(source+film_radius)*(gap+axial_error)/(end-axial_error)
    assert projected>collar.exit_radius, "Thread exit may see film directly"
    values = {"ledge_y":step,"tip_y":tip,"spigot_end_y":end,"flange_overlap":overlap,
              "ledge_to_flange":shoulder,"tip_to_spigot":gap,"tip_to_thread_crest":clearance,
              "base_to_grip":layout.grip_inner-collar.outer_radius,"min_straight_wall":wall,
              "tip_margin_to_bore_chord":collar.exit_radius-tangent,"film_radius_bound":film_radius,
              "Toyo_tip_f16_radial_margin_near":collar.exit_radius-ray_radius(tip,travel),
              "seam_overlap_after_allowance":overlap-axial_error,
              "thread_to_film_shadow_after_allowance":projected-collar.exit_radius}
    return {"mm":{key:round(value,4) for key,value in values.items()},
            "sector_squeeze_percent":compression(spec.sector_free,layout.grip_face-layout.grip_rear),
            "front_contact":False,"direct_side_and_thread_to_film_blocked":True}


def check_supports(box,layout):
    face = layout.insert_face
    spec = layout.pattern
    collar = spec.collar
    step = face+collar.ledge_height
    tip = face+collar.height
    base = collar.outer_radius
    nose = collar.tip_radius
    if layout.retention:
        tip = face
        bands = [(face-.1,face,layout.retention.chamber_radius+.05,layout.retention.rim_radius-.05)]
    elif layout.baffle:
        tip = face+layout.baffle.pilot_height
        bands = [(face-.01,tip,base-.50,base-.15)]
    else:
        bands = [(face-.01,step-.15,base-.4,base-.15),
                 (step-.30,step-.15,nose-.95,base-.25),
                 (step-.20,tip,nose-1.05,nose-.10)]
    for start,end,inside,outside in bands:
        assert inside<outside and end>start
        assert abs(sleeve(start,end,outside,inside).cut(box).Volume())<1e-5
    if layout.outer:
        plane = layout.receiver_face
        sites = layout.receiver_sites()
        support = layout.retention.support_radius if layout.retention else heat.kit.M4.od-.05
        for xpos,zpos in sites:
            pilot = heat.pilot(heat.kit.M4,(xpos,plane,zpos),heat.front)
            core = axial(xpos,zpos,plane-mount.boss_depth,plane,support)
            assert abs(core.cut(pilot,box).Volume())<1e-5
            assert abs(pilot.intersect(box).Volume())<1e-5
        return {"outer_sites":len(sites),"full_support_OD_mm":2*support,
                "depth_mm":mount.boss_depth,"floor_mm":round(mount.boss_depth-heat.kit.M4.depth,3),
                "continuous_stepped_wall":True}
    boss_min = spec.bolt_PCD/2-mount.boss_tip-mount.boss_depth*mount.boss_slope
    assert boss_min>lens.rear_cell_diameter/2
    passage = axial(0,0,face-.01,tip+.01,boss_min-.01)
    assert abs(passage.intersect(box).Volume())<1e-5
    tool_radius = 3.25
    tool_margin = spec.bolt_PCD/2-base-tool_radius
    assert tool_margin>collar.radial_allowance
    sites = list(bolt_sites(spec))
    assert len(sites)==4
    for boss,(xpos,zpos) in zip(flange_bosses(layout),sites,strict=True):
        pilot = heat.pilot(heat.kit.M4,(xpos,face,zpos),heat.front)
        core = boss.cut(pilot) if layout.baffle else boss.cut(pilot,seal_groove(layout))
        assert abs(core.cut(box).Volume())<1e-5 and abs(pilot.intersect(box).Volume())<1e-5
        gauge = axial(xpos,zpos,face,tip+10,tool_radius+tool_margin-.01)
        assert abs(gauge.intersect(box).Volume())<1e-5
    return {"retained_bosses":len(sites),"tool_OD6.5_radial_clearance":round(tool_margin,4),
            "verified_clear_diameter":round(2*(boss_min-.01),4),"continuous_stepped_wall":True}


def print_screen(box,instant):
    bounds = box.BoundingBox()
    center = bounds.center
    local = box.translate((-center.x,-center.y,-bounds.zmin))
    with TemporaryDirectory() as folder:
        path = Path(folder)/"chamber.stl"
        assert local.exportStl(str(path),tolerance=.008 if instant else .004,angularTolerance=.07,relative=False)
        mesh = trimesh.load_mesh(path)
        assert mesh.is_volume and mesh.is_watertight and mesh.body_count==1
        result = assess(mesh)
        assert result["opposed_hits_under_1mm"]==0,result
        return result | {"watertight":True,"triangles":len(mesh.faces),"shell_count":int(mesh.body_count)}


def seal_check(parts,layout,instant,closures=()):
    seat = lomo_seat if instant else back.film_depth
    box = parts["L_short_chamber" if instant else "B_dark_chamber"][0]
    holder = parts["L_Graflok_case" if instant else "B_Toyo_frame"][0]
    frame = layout.pattern.rear_frame
    gate = parts["L_gate_seal" if instant else "B_gate_seal"][0]
    spigot = parts["A_male_M65x1_envelope"][0]
    assert gate.isValid() and len(gate.Solids())==1
    def supported(seal,face,low,high,shift):
        skin = seal.translate((0,shift,0)).intersect(block(-75,75,low,high,-65,65))
        assert skin.Volume()>1 and abs(skin.cut(face).Volume())<1e-5
    tip = layout.box_front+layout.pattern.collar.height
    baffle = parts["A_light_sleeve"][0] if layout.baffle else None
    guard = baffle if baffle is not None else box
    assert abs(guard.distance(spigot)-(spigot_end(layout)-tip))<1e-5
    assert box.distance(parts["A_female_M65x1_envelope"][0])>layout.pattern.collar.axial_allowance
    supported(gate,holder,seat-.05,seat,-.05)
    supported(gate,box,seat+frame.depth,seat+frame.depth+.05,.05)
    area = gate.Volume()/frame.depth
    checks = {"air_connected_to_outside":air_test(box,gate,layout,seat,baffle,closures),
              "printed_supports":check_supports(box,layout),
              "chamber_mesh":print_screen(box,instant),
              "rear_footprint_supported":True,"gate_contact_mm2":round(area,3),
              "gate_squeeze_percent":compression(frame.free,frame.depth)}
    if instant:
        return checks | exit_check(parts)
    channel = {name:part for name,part in parts.items() if part[0].BoundingBox().zmin<68}
    opened = loading_pose(channel)
    opened["B_gate_seal"] = rear_seal(frame,seat,True),BUY,"seal"
    loading = loading_check(channel,opened)
    clearance = loading["sliding_gap_each_face_mm"]-(frame.free-frame.depth)
    assert clearance>0
    force = loading["total_seated_force_N"]/2
    return checks | slide_check(channel) | {"unloaded_rib_to_seal_mm":round(clearance,4),
            "spring_force_N":round(force*2,4),"seal_force_target_max_N":round(force,4),
            "average_pressure_target_max_kPa":round(force*1000/area,4)}
