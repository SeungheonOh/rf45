"""Front gap shields and ideal closed-volume checks at the rigid back seats."""

from body import BUY, axial, block, heat, sleeve, strap_roots
from graflok import exit_check
from holder import slide_check
from mechanism import back, lomo_seat, mount
from mounting import spigot_end


def mount_seals(layout):
    band = sleeve(layout.grip_rear,layout.grip_face,layout.pattern.seal_outer_radius,33.25)
    roots = strap_roots(layout.grip_face,layout,drill=False)
    sectors = band.cut(*roots.values()).clean().Solids()
    assert len(sectors)==2 and all(piece.isValid() for piece in sectors)
    return {"D_gap_seal_"+side:(piece,BUY,"seal") for side,piece in
            zip(("left","right"),sorted(sectors,key=lambda item:item.Center().x))}


def air_test(box,holder,layout,seat,baffle,closures):
    end = spigot_end(layout)
    center = (0,(seat+end)/2,0)
    span = max(abs(box.BoundingBox().xmin),abs(box.BoundingBox().xmax))+10
    outside = (span-3,seat,0)
    boundary = block(-span,span,seat-20,end+8,-78,78)
    land = block(-65.5,65.5,seat,seat+.05,-53,53).cut(block(-63,63,seat-1,seat+1,-50.5,50.5))
    assert abs(land.cut(box).Volume())<1e-5
    assert abs(land.translate((0,-.05,0)).cut(holder).Volume())<1e-5
    skin = holder.intersect(block(-75,75,seat-.25,seat,-58,58))
    rear_cap = skin.fuse(block(-62,62,seat-.25,seat-.05,-49,49)).clean()
    assert rear_cap.isValid() and len(rear_cap.Solids())==1
    tip = end+layout.baffle.engagement
    radius = (layout.baffle.tube_ID+layout.baffle.tube_OD)/4
    test_cap = axial(0,0,tip,tip+.2,radius)
    air = boundary.cut(box)
    def connected(domain):
        volumes = domain.Solids()
        assert all(part.isValid() for part in volumes)
        interior = [part for part in volumes if part.isInside(center)]
        assert len(interior)==1 and any(part.isInside(outside) for part in volumes)
        return interior[0].isInside(outside)
    controls = {}
    if closures:
        controls["without_nuts"] = connected(air.cut(baffle,test_cap,rear_cap))
        assert controls["without_nuts"]
        baffle = baffle.fuse(*closures).clean()
    capped = air.cut(baffle,test_cap)
    opened = air.cut(baffle.translate((0,.10,0)),test_cap.translate((0,.10,0)),rear_cap)
    results = {"both_capped":connected(capped.cut(rear_cap)),
               "back_lift_0.10":connected(capped.cut(rear_cap.translate((0,-.10,0)))),
               "rim_lift_0.10":connected(opened)}|controls
    assert not results["both_capped"] and results["back_lift_0.10"] and results["rim_lift_0.10"],results
    return results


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
    spigot = parts["A_male_M65x1_envelope"][0]
    tip = layout.box_front+layout.pattern.collar.height
    baffle = parts["A_light_sleeve"][0]
    axial_gap = spigot_end(layout)-tip
    radial_gap = (layout.pattern.male_bore-layout.baffle.tube_OD)/2
    wall = (layout.baffle.tube_OD-layout.baffle.tube_ID)/2
    assert min(axial_gap,radial_gap)>=.20-1e-6 and wall>=.80-1e-6
    assert abs(baffle.distance(spigot)-min(axial_gap,radial_gap))<1e-5
    clearance = axial(0,0,layout.insert_face-.1,spigot_end(layout)+layout.baffle.engagement+.1,28.5)
    assert abs(clearance.intersect(baffle).Volume())<1e-5
    assert abs(layout.baffle.tube_ID-57)<1e-6
    assert box.distance(parts["A_female_M65x1_envelope"][0])>layout.pattern.collar.axial_allowance
    checks = {"air_connected_to_outside":air_test(box,holder,layout,seat,baffle,closures),
              "black_sla_sleeve":{"clear_ID_mm":layout.baffle.tube_ID,"wall_mm":round(wall,4),
                                  "radial_gap_mm":round(radial_gap,4),"axial_gap_mm":round(axial_gap,4),
                                  "clamp_strength_verified":False,"opacity_verified":False},
              "printed_supports":check_supports(box,layout),
              "rear_contact":"Rigid mating faces, no gasket. Ideal CAD contact only.",
              "continuous_contact_band_checked_mm":2.5}
    if instant:
        return checks | exit_check(parts)
    channel = {name:part for name,part in parts.items() if part[0].BoundingBox().zmin<68}
    loading = loading_check(channel,loading_pose(channel))
    return checks | slide_check(channel) | loading
