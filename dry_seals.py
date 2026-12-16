"""Replaceable dry seals and closed-volume checks of the clamped joint."""
import cadquery as cq

from body import BUY, axial, block, heat, sleeve, strap_root
from graflok import exit_check
from holder import slide_check
from mechanism import back, lomo_seat, mount
from mounting import spigot_end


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


def air_test(box,frame_seal,layout,seat,baffle,closures):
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
    baffle_spec = layout.baffle
    tip = end+baffle_spec.engagement
    radius = (baffle_spec.tube_ID+baffle_spec.tube_OD)/4
    test_cap = axial(0,0,tip,tip+.2,radius)
    air = boundary.cut(box,rear_cap)
    def connected(domain):
        volumes = domain.Solids()
        assert all(part.isValid() for part in volumes)
        interior = [part for part in volumes if part.isInside(center)]
        assert len(interior)==1 and any(part.isInside(outside) for part in volumes)
        return interior[0].isInside(outside)
    split_frame = frame_seal.cut(block(0,70,seat-1,seat+.10,-.05,.05))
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


def compression(free,seated):
    squeeze = 1-seated/free
    assert .10 <= squeeze <= .30,(free,seated)
    return round(100*squeeze,3)


def check_supports(box,layout):
    face = layout.insert_face
    spec = layout.retention
    land = sleeve(face-.1,face,spec.rim_radius-.05,spec.chamber_radius+.05)
    assert abs(land.cut(box).Volume())<1e-5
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


def seal_check(parts,layout,instant,closures=()):
    from build import loading_check, loading_pose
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
    baffle = parts["A_light_sleeve"][0]
    assert abs(baffle.distance(spigot)-(spigot_end(layout)-tip))<1e-5
    assert box.distance(parts["A_female_M65x1_envelope"][0])>layout.pattern.collar.axial_allowance
    supported(gate,holder,seat-.05,seat,-.05)
    supported(gate,box,seat+frame.depth,seat+frame.depth+.05,.05)
    area = gate.Volume()/frame.depth
    checks = {"air_connected_to_outside":air_test(box,gate,layout,seat,baffle,closures),
              "printed_supports":check_supports(box,layout),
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
