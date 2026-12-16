"""Two-pattern clearance study only. The inner holes have no assigned retention."""
from dataclasses import replace
import json

import audit
import fasteners
import insert_check
import sleeve_review
from body import BUY, METAL, axial, bolt_sites
from build import assembly, overlap_check, scene
from dry_seals import back_seal, mount_seals, seal_check
from flange_fit import trial_fronts, trial_layout
from mechanism import CFG, OUT, mount, travel
from mount_study import check_stack
from render import render
from sleeve_fit import check_sleeve, light_sleeve


folder = OUT/"M65_split"
layout = replace(trial_layout(),baffle=CFG.sleeve_study,outer=CFG.split_study)


def buttons():
    gauge = fasteners.button(4,layout.outer.button_length)
    return {f"A_outer_gauge_{index}":(fasteners.along_y(gauge,xpos,layout.fork_front,zpos,-1),BUY,"trim")
            for index,(xpos,zpos) in enumerate(layout.receiver_sites())}


def outer_access(parts,layout):
    fork = parts["C_saddle"][0]
    plane = layout.fork_front
    radius = layout.outer.clearance_hole/2
    sites = []
    for index,(xpos,zpos) in enumerate(layout.receiver_sites()):
        button = parts[f"A_outer_gauge_{index}"][0]
        arm = parts["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        bore = axial(xpos,zpos,layout.box_front,plane,radius)
        bearing = axial(xpos,zpos,layout.box_front,plane,4.9).cut(bore)
        assert abs(bore.intersect(fork).Volume())<1e-5 and abs(bearing.cut(fork).Volume())<1e-5
        assert button.distance(fork)<1e-5
        head = axial(xpos,zpos,plane,plane+2.2,3.8)
        path = axial(xpos,zpos,plane+.001,plane+100,3.8)
        for name,(solid,_,_) in parts.items():
            if solid is button or path.BoundingBox().wrapped.IsOut(solid.BoundingBox().wrapped):
                continue
            assert abs(path.intersect(solid).Volume())<1e-5,(name,index)
        gap = head.distance(arm)
        assert gap>.5
        sites.append({"xz_mm":[xpos,zpos],"head_to_strap_mm":round(gap,4),
                      "barrel_radial_margin_mm":round(layout.outer.bolt_PCD/2-3.8-layout.pattern.barrel_OD/2,4)})
    reach = layout.outer.button_length-mount.strap
    return {"outer":sites,"clear_approach_diameter_mm":7.6,"approach_length_mm":100,
            "reach_mm":reach,"pilot_floor_gap_mm":CFG.heatsets.M4.depth-reach}


def access(parts,boxname):
    box = parts[boxname][0]
    for xpos,zpos in bolt_sites(layout.pattern):
        stop = axial(xpos,zpos,layout.insert_face-.1,layout.insert_face,layout.pattern.clearance_hole/2)
        assert abs(stop.cut(box).Volume())<1e-5
    return outer_access(parts,layout)|{
            "inner_stack_to_floor_mm":round(layout.grip_face+layout.pattern.flange_thickness-layout.insert_face,4),
            "inner_clearance_past_sleeve_mm":0,"inner_retention":"Not modeled. Flush seats assumed. No threaded part."}


def views(parts,variant):
    render(parts,folder/(variant+".png"),(-.65,1,.33),(13,30,23),240,(1750,1350))
    if variant!="Toyo":
        return
    joint = {name:item for name,item in parts.items() if name.startswith(
        ("A_outer_gauge","A_female","B_dark","B_flange","C_saddle","D_","A_light_sleeve"))}
    render(joint,folder/"mount.png",(-.24,1,.18),(0,42,0),123,(1620,1260))
    bare = {name:item for name,item in joint.items() if name.startswith(("B_","C_","A_outer_gauge","A_light"))}
    render(bare,folder/"patterns.png",(0,1,0),(0,44,3),134,(1440,1260))
    steps = (("B_",-110),("A_light",-41),("C_",10),("D_",88),("A_female",216),("A_outer",250))
    stack = {name:(part.translate((0,offset,0)),kind,color) for prefix,offset in steps
             for name,(part,kind,color) in joint.items() if name.startswith(prefix)}
    render(stack,folder/"stack.png",(-1,.47,.24),(0,80,10),225,(2290,1030))


def study():
    folder.mkdir(exist_ok=True)
    guard = light_sleeve(layout)
    _,fronts,_ = trial_fronts(export=False)
    gaps = check_sleeve(layout,guard,fronts)
    checks = {"scope":"Clearance only. Not a fastened camera or order file.",
              "inner_xz_mm":list(bolt_sites(layout.pattern)),
              "guard_mm":{key:round(value,5) for key,value in gaps.items() if not key.startswith("M4")}}
    assemblies = {}
    for variant,instant in (("Toyo",False),("Lomo",True)):
        parts = scene(0,instant=instant,layout=layout,front_parts=fronts[0])
        parts.update(mount_seals(layout)|back_seal(layout,instant)|buttons())
        parts["A_light_sleeve"] = guard,METAL,"cam"
        boxname = "L_short_chamber" if instant else "B_dark_chamber"
        box = parts[boxname][0]
        assert abs(box.BoundingBox().ymax-layout.box_front)<1e-5
        assert max(guard.distance(box),box.distance(parts["C_saddle"][0]))<1e-5
        result = {"parts":len(parts),"chamber_cm3":round(box.Volume()/1000,3),
                  "mount":check_stack(parts,layout),"access":access(parts,boxname),
                  "pairs":overlap_check(parts,0),"seals":seal_check(parts,layout,instant)}
        assembly(parts,"M65_split/"+variant)
        checks[variant] = result
        print(variant,result,flush=True)
        assemblies[variant] = parts
    (folder/"fit.json").write_text(json.dumps(checks,indent=2)+"\n")
    for variant,parts in assemblies.items():
        views(parts,variant)


def review(directory=folder,motion=True):
    checks = {}
    combined = {}
    for variant in ("Toyo","Lomo"):
        parts = sleeve_review.load(variant,directory)
        near = {name:item[0] for name,item in sleeve_review.pose(sleeve_review.solids(parts),travel).items()}
        checks[variant],_ = audit.forward_check(parts,near,variant=="Lomo")
        if variant=="Lomo":
            checks["service"] = sleeve_review.service(parts)
        combined.update(parts)
    gauges = {name.replace("A_outer_gauge","A_bolt"):part for name,part in combined.items()}
    checks["insert_gauges"] = len(insert_check.check(gauges))
    (directory/"review.json").write_text(json.dumps(checks,indent=2,allow_nan=False)+"\n")
    if motion:
        sleeve_review.sweep(directory)


if __name__=="__main__":
    study()
    review()
