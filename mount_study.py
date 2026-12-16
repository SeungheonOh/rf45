"""Whole-camera geometry for the covered-hole M65 mounting study."""
from body import BUY, axial, bolt_sites, seal_groove, sleeve, strap_root
from build import assembly, overlap_check, scene
from mechanism import CFG, lens
from render import render


def gap_seals(layout):
    band = sleeve(layout.grip_rear,layout.grip_face,layout.pattern.seal_outer_radius,33.25)
    root = strap_root(layout.grip_face,layout)
    sectors = band.cut(root,root.mirror("XY")).clean().Solids()
    assert len(sectors)==2 and all(piece.isValid() for piece in sectors)
    return {"D_gap_seal_"+side:(piece,BUY,"seal") for side,piece in
            zip(("left","right"),sorted(sectors,key=lambda item:item.Center().x))}


def check_stack(parts,layout):
    spec = layout.pattern
    grip = parts["D_cylindrical_grip"][0]
    fork = parts["C_saddle"][0]
    flange = parts["A_female_M65x1_envelope"][0]
    barrel = parts["A_male_M65x1_envelope"][0]
    assert abs(grip.Center().y-layout.grip_axis)<1e-5
    assert abs(layout.fork_front-layout.grip_rear)<1e-6
    assert abs(layout.grip_face-flange.BoundingBox().ymin)<1e-5
    groove = seal_groove(layout)
    mask = sleeve(layout.box_front,layout.fork_front,46,0.1).intersect(groove)
    assert abs(mask.cut(fork).Volume())<1e-5
    gaps = []
    seats = []
    for xpos,zpos in bolt_sites(spec):
        arm = parts["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        for plate in (fork,flange):
            assert arm.distance(plate)<1e-5
        pilot = axial(xpos,zpos,layout.box_front-1,layout.box_front+1,(CFG.heatsets.M4.od+.1)/2)
        gaps.append(groove.distance(pilot))
        bore = axial(xpos,zpos,layout.box_front-.1,layout.grip_face+spec.flange_thickness+.1,spec.clearance_hole/2)
        for item,low,high in [(fork,layout.box_front,layout.fork_front),(arm,layout.grip_rear,layout.grip_face),
                              (flange,layout.grip_face,layout.grip_face+spec.flange_thickness)]:
            seat = axial(xpos,zpos,low,high,spec.clearance_hole/2+.75).cut(bore)
            assert abs(seat.cut(item).Volume())<1e-5
            assert abs(bore.intersect(item).Volume())<1e-5
        seats.append(arm.distance(barrel))
    assert min(gaps)>1 and min(seats)>0
    return {"grip_axis_y":grip.Center().y,"grip_to_helicoid":min(seats),
            "groove_to_insert_mouth":min(gaps),"bolt_paths":len(gaps),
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


def fit_cameras(fronts,layout):
    seals = gap_seals(layout)
    result = {}
    for name,instant in [("Toyo",False),("Lomo",True)]:
        parts = scene(0,instant=instant,layout=layout,front_parts=fronts[0]) | seals
        box = parts["L_short_chamber" if instant else "B_dark_chamber"][0]
        fork = parts["C_saddle"][0]
        assert abs(box.BoundingBox().ymax-layout.box_front)<1e-5 and fork.distance(box)<1e-5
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
                        "back_only" if instant else "all_pairs_after_bbox_filter":checks}
        assembly(parts,"M65_"+name+"_fit")
        view = (-.76,1,.36) if instant else (.55,1,.38)
        render(parts,"M65_"+name+"_fit.png",view,(13,34,20) if instant else (21,27,30),
               246 if instant else 238,(2048,1600))
        if not instant:
            views(parts)
        print(name,"rear grip study",result[name],flush=True)
    return result
