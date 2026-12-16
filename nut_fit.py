"""Stock-nut trial. All machined seats in the purchased flange remain conditional."""
from dataclasses import replace
import json
import math

import cadquery as cq

import fasteners
import split_fit
from body import BUY, METAL, axial, bolt_sites, bolts, sleeve
from build import assembly, overlap_check, scene
from dry_seals import back_seal, mount_seals, seal_check, spigot_end
from flange_fit import flange, shoulder, trial_fronts
from mechanism import CFG, OUT, lens, travel
from render import render
from sleeve_section import section_sheet


folder = OUT/"M65_nuts"
spec = CFG.nut_study
layout = replace(split_fit.layout,retention=spec)
pattern = layout.pattern
seat = layout.insert_face
sites = tuple(bolt_sites(pattern))


def flare():
    collar = pattern.collar
    face = layout.box_front
    step,lip = face+collar.ledge_height,face+collar.height
    nose = spigot_end(layout)+layout.baffle.engagement
    inner,outer = layout.baffle.tube_ID/2,layout.baffle.tube_OD/2
    profile = [(spec.mouth_radius,seat),(spec.rim_radius,seat),(spec.rim_radius,face),
               (collar.outer_radius,face),(collar.outer_radius,step),(collar.tip_radius,step),
               (collar.tip_radius,lip),(outer,lip),(outer,nose),(inner,nose),(inner,lip)]
    part = cq.Workplane("XY").polyline(profile).close().revolve(360,(0,0,0),(0,1,0)).val()
    for station,radius in ((face,collar.outer_radius),(step,collar.tip_radius),(lip,outer)):
        edge, = [item for item in part.Edges() if item.geomType()=="CIRCLE" and
                 abs(item.Center().y-station)<1e-5 and abs(item.radius()-radius)<1e-5]
        part = part.fillet(.2,[edge])
    return bolts(part,seat-1,face+1,spec.sleeve_bore,pattern)


def fittings():
    radius = spec.head_diameter/2
    edge = spec.head_height-radius+1.5
    mouth = radius+edge+spec.inset
    depth = mouth-pattern.clearance_hole/2
    assert .0<edge<.5 and 0<depth<pattern.flange_thickness
    assert (pattern.bolt_PCD-pattern.thread_OD)/2-mouth>.3
    ring = flange(pattern)
    bolt = fasteners.cylinder(radius,0,edge).fuse(
        cq.Solid.makeCone(radius,1.5,radius-1.5,(0,0,edge)),fasteners.cylinder(1.5,spec.head_height,spec.screw))
    bolt = fasteners.recess(bolt,0,"hex",2,1.2)
    nut = (cq.Workplane("XZ",origin=(0,seat,0)).polygon(6,2*spec.nut_AF/math.sqrt(3))
           .extrude(spec.nut_height).val().cut(axial(0,0,seat-spec.nut_height-1,seat+1,1.5)))
    parts = {"A_light_sleeve":(flare(),METAL,"cam")}
    for index,(xpos,zpos) in enumerate(sites):
        sink = cq.Solid.makeCone(mouth,mouth-depth,depth,(xpos,shoulder,zpos),(0,-1,0))
        ring = ring.cut(sink)
        screw = fasteners.along_y(bolt,xpos,shoulder-spec.inset,zpos,-1)
        rotation = -math.degrees(math.atan2(zpos,xpos))-30
        clocked = nut.rotate((0,0,0),(0,1,0),rotation).translate((xpos,0,zpos))
        parts[f"A_M3_screw_{index}"] = screw,BUY,"hardware"
        parts[f"A_M3_nut_{index}"] = clocked,BUY,"trim"
    parts["A_female_M65x1_envelope"] = ring,BUY,"metal"
    assert all(solid.isValid() and len(solid.Solids())==1 for solid,_,_ in parts.values())
    return parts


def joint_checks(parts,boxname):
    guard = parts["A_light_sleeve"][0]
    box = parts[boxname][0]
    fork = parts["C_saddle"][0]
    barrel = parts["A_male_M65x1_envelope"][0]
    ring = parts["A_female_M65x1_envelope"][0]
    land = sleeve(seat-.08,seat,spec.rim_radius-.03,spec.chamber_radius+.03)
    assert abs(land.cut(box).Volume())<1e-5
    assert abs(land.translate((0,.08,0)).cut(guard).Volume())<1e-5
    assert max(fork.distance(guard),fork.distance(box),guard.distance(box),ring.distance(barrel))<1e-5
    cell = axial(0,0,lens.register-lens.rear_projection,lens.register+travel,lens.rear_cell_diameter/2)
    assert guard.distance(cell)>1 and guard.distance(barrel)>pattern.collar.axial_allowance
    front = {key:shape for key,(shape,_,_) in parts.items() if key.startswith(
        ("A_female","A_light","A_M3","C_saddle","D_"))}
    closures = []
    for index,(xpos,zpos) in enumerate(sites):
        screw = parts[f"A_M3_screw_{index}"][0]
        nut = parts[f"A_M3_nut_{index}"][0]
        arm = parts["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        assert max(screw.distance(ring),arm.distance(fork),arm.distance(ring),nut.distance(guard))<1e-5
        assert screw.distance(barrel)>spec.inset-.001
        assert nut.BoundingBox().ymin-screw.BoundingBox().ymin>=.5-1e-5
        tip = axial(xpos,zpos,seat-.15,seat,2.45)
        assert abs(tip.cut(nut,screw).Volume())<1e-5
        closures.append(tip)
        gauges = [axial(xpos,zpos,seat-65,seat-.001,spec.socket_OD/2),
                  axial(xpos,zpos,shoulder+.001,shoulder+65,spec.head_diameter/2)]
        for gauge in gauges:
            for name,solid in front.items():
                if solid is nut or solid is screw or gauge.BoundingBox().wrapped.IsOut(solid.BoundingBox().wrapped):
                    continue
                assert abs(gauge.intersect(solid).Volume())<1e-5,(index,name)
        sweep = axial(xpos,zpos,seat-spec.nut_height,seat,spec.nut_AF/math.sqrt(3))
        assert abs(sweep.intersect(box).Volume())<1e-5
    report = {"socket_OD_before_box_mm":spec.socket_OD,"screw_projection_mm":round(seat-shoulder+spec.inset+spec.screw,4),
              "nut_height_mm":spec.nut_height,"head_recess_mm":spec.inset,
              "cell_radial_gap_mm":round(guard.distance(cell),4),
              "spigot_clearance_mm":round(guard.distance(barrel),4),
              "dry_contact_radial_width_mm":round(spec.rim_radius-spec.chamber_radius,4),
              "nut_corner_to_box_mm":round(spec.chamber_radius-pattern.bolt_PCD/2-spec.nut_AF/math.sqrt(3),4),
              "nut_corner_to_mouth_mm":round(pattern.bolt_PCD/2-spec.nut_AF/math.sqrt(3)-spec.mouth_radius,4)}
    return report,closures


def views(parts,variant):
    render(parts,folder/(variant+".png"),(-.65,1,.33),(13,30,23),240,(1750,1350))
    if variant!="Toyo":
        return
    section_sheet(parts,folder/"section.pdf")
    joint = {name:item for name,item in parts.items() if name.startswith(
        ("A_female","A_light","A_M3","C_saddle","D_"))}
    render(joint,folder/"nuts.png",(.25,-1,.16),(0,44,1),111,(1660,1360))
    render(joint,folder/"heads.png",(-.18,1,.21),(0,44,3),115,(1660,1360))
    opened = {name:item for name,item in parts.items() if name.startswith(("B_dark","B_flange"))}
    render(opened,folder/"seat.png",(-.48,1,.15),(0,28,5),158,(1700,1340))
    opened.update({name:(solid.translate((0,122,0)),kind,color) for name,(solid,kind,color) in joint.items()})
    render(opened,folder/"assembly.png",(.87,-.64,.30),(12,83,8),198,(1950,1250))


def study():
    folder.mkdir(exist_ok=True)
    _,fronts,_ = trial_fronts(export=False)
    front = fronts[0]|fittings()|split_fit.buttons()
    checks = {"scope":"Fit study. Assumed 90 degree countersinks and ideal sealed thread envelopes.",
              "inner_xz_mm":sites,"parameters_mm":vars(spec)}
    for variant,instant in (("Toyo",False),("Lomo",True)):
        parts = scene(0,instant=instant,layout=layout,front_parts=front)
        parts.update(mount_seals(layout)|back_seal(layout,instant))
        boxname = "L_short_chamber" if instant else "B_dark_chamber"
        inner,closures = joint_checks(parts,boxname)
        print(variant,inner,flush=True)
        result = {"parts":len(parts),"chamber_cm3":round(parts[boxname][0].Volume()/1000,3),
                  "inner":inner,"access":split_fit.outer_access(parts,layout),"pairs":overlap_check(parts,0)}
        assembly(parts,"M65_nuts/"+variant)
        print(variant,"STEP exported",flush=True)
        result["seals"] = seal_check(parts,layout,instant,closures)
        checks[variant] = result
        views(parts,variant)
        print(variant,result["seals"],flush=True)
    (folder/"fit.json").write_text(json.dumps(checks,indent=2)+"\n")


if __name__=="__main__":
    study()
    split_fit.review(folder)
