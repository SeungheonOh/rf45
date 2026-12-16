"""Whole-camera geometry for the covered-hole M65 mounting study."""
import cadquery as cq

from body import axial, bolt_sites, seal_groove, sleeve
from build import assembly, overlap_check, scene
from dry_seals import back_seal, mount_seals, seal_check, throat_check
from mechanism import CFG, lens
from render import render


def check_stack(parts,layout):
    spec = layout.pattern
    grip = parts["D_cylindrical_grip"][0]
    fork = parts["C_saddle"][0]
    flange = parts["A_female_M65x1_envelope"][0]
    barrel = parts["A_male_M65x1_envelope"][0]
    assert abs(grip.Center().y-layout.grip_axis)<1e-5
    assert abs(layout.fork_front-layout.grip_rear)<1e-6
    assert abs(layout.grip_face-flange.BoundingBox().ymin)<1e-5
    if layout.baffle:
        inside = layout.baffle.recess_radius+.30
        outside = (spec.bolt_PCD-CFG.heatsets.M4.od-.10)/2-.15
        assert outside-inside>.24
        groove = sleeve(layout.insert_face,layout.box_front,outside,inside)
        mask = sleeve(layout.box_front,layout.fork_front,outside,inside)
        assert abs(groove.cut(parts["A_light_sleeve"][0]).Volume())<1e-5
        box = parts["L_short_chamber" if "L_short_chamber" in parts else "B_dark_chamber"][0]
        assert abs(sleeve(layout.insert_face-.1,layout.insert_face,outside,inside).cut(box).Volume())<1e-5
    else:
        groove = seal_groove(layout)
        mask = sleeve(layout.box_front,layout.fork_front,46,0.1).intersect(groove)
    assert abs(mask.cut(fork).Volume())<1e-5
    gaps = []
    seats = []
    for xpos,zpos in bolt_sites(spec):
        arm = parts["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        for plate in (fork,flange):
            assert arm.distance(plate)<1e-5
        diameter = spec.clearance_hole if layout.outer else CFG.heatsets.M4.od+.1
        pilot = axial(xpos,zpos,layout.insert_face-1,layout.box_front+1,diameter/2)
        gaps.append(groove.distance(pilot))
        bore = axial(xpos,zpos,layout.insert_face-.1,layout.grip_face+spec.flange_thickness+.1,spec.clearance_hole/2)
        plates = [(fork,layout.box_front,layout.fork_front),(arm,layout.grip_rear,layout.grip_face),
                  (flange,layout.grip_face,layout.grip_face+spec.flange_thickness)]
        if layout.baffle:
            plates.append((parts["A_light_sleeve"][0],layout.insert_face,layout.box_front))
        for item,low,high in plates:
            seat = axial(xpos,zpos,low,high,spec.clearance_hole/2+.75).cut(bore)
            assert abs(seat.cut(item).Volume())<1e-5
            assert abs(bore.intersect(item).Volume())<1e-5
        seats.append(arm.distance(barrel))
    assert min(gaps)>(.14 if layout.baffle else 1) and min(seats)>0
    feature = "contact_band_to_insert_mouth" if layout.baffle else "groove_to_insert_mouth"
    if layout.outer:
        feature = "contact_band_to_inner_hole"
        gaps = [round(value,5) for value in gaps]
    return {"grip_axis_y":grip.Center().y,"grip_to_helicoid":min(seats),
            feature:min(gaps),"bolt_paths":len(gaps),
            "fork_to_pickup":fork.distance(parts["A_trial_pickup"][0])}


def views(parts):
    layers = [("B_dark_chamber",-123),("C_saddle",0),("D_",85),("A_female",210),("A_male",280)]
    exploded = {}
    for prefix,offset in layers:
        for name,(solid,kind,color) in parts.items():
            if name.startswith(prefix):
                exploded[name] = solid.translate((0,offset,0)),kind,color
    render(exploded,"M65_grip_stack.png",(-1,.61,.32),(8,100,10),256,(2240,980))
    joint = {name:parts[name] for name in exploded}
    assembly(joint,"M65_grip_stack")
    render(joint,"M65_grip_joint.png",(-1,.29,.46),(-15,46,20),136,(1400,1030))
    render({"B_dark_chamber":parts["B_dark_chamber"]},"M65_boss.png",(-.24,1,-.12),
           (21.7,43.5,21.7),22,(1560,1090))
    section = parts.copy()
    window = cq.Solid.makeCylinder(85,22.8,(0,42,0),(0,1,0),62).rotate((0,0,0),(0,1,0),-120)
    for name in ("C_saddle","D_gap_seal_left","A_female_M65x1_envelope","A_male_M65x1_envelope","A_translating_sleeve"):
        solid,kind,color = parts[name]
        exposed = solid.cut(window).clean()
        assert exposed.isValid() and 0<exposed.Volume()<solid.Volume()
        section[name] = exposed,kind,color
    render(section,"M65_cutaway.png",(-1,.68,.36),(15,34,24),253,(1960,1480))
    render(section,"M65_lip.png",(-1,.36,.2),(-33,49,1),52,(1560,1090))


def fit_cameras(fronts,layout):
    result = {"throat":throat_check(layout)}
    seals = mount_seals(layout)
    for name,instant in [("Toyo",False),("Lomo",True)]:
        parts = scene(0,instant=instant,layout=layout,front_parts=fronts[0]) | seals
        parts.update(back_seal(layout,instant))
        box = parts["L_short_chamber" if instant else "B_dark_chamber"][0]
        fork = parts["C_saddle"][0]
        tip = layout.box_front+layout.pattern.collar.height
        assert abs(box.BoundingBox().ymax-tip)<1e-5 and fork.distance(box)<1e-5
        rear_limits = [front["A_rear_cell"][0].BoundingBox() for front in fronts.values()]
        swept_cell = axial(0,0,min(bounds.ymin for bounds in rear_limits),max(bounds.ymax for bounds in rear_limits),
                           lens.rear_cell_diameter/2)
        cell_gap = box.distance(swept_cell)
        assert cell_gap>1
        if not instant:
            result.update(check_stack(parts,layout))
        checks = overlap_check(parts,0,extra_only=instant)
        for extension,front in fronts.items():
            seat_y = min(vertex.Center().y for vertex in front["A_shutter"][0].Vertices())
            assert abs(seat_y-lens.register-extension)<1e-5, (name,extension,seat_y)
            assert abs(front["A_trial_pickup"][0].distance(fork)-result["fork_to_pickup"])<1e-5
        for side in ("upper","lower"):
            assert parts["D_"+side+"_arm"][0].distance(box)>0
        result[name] = {"chamber_face_y":layout.box_front,"solids":len(parts),
                        "swept_cell_to_box_mm":round(cell_gap,4),"dry_seals":seal_check(parts,layout,instant),
                        "back_only" if instant else "all_pairs_after_bbox_filter":checks}
        assembly(parts,"M65_"+name+"_fit")
        view = (-.76,1,.36) if instant else (.55,1,.38)
        render(parts,"M65_"+name+"_fit.png",view,(13,34,20) if instant else (21,27,30),
               246 if instant else 238,(2048,1600))
        if not instant:
            views(parts)
        print(name,"rear grip study",result[name],flush=True)
    return result
