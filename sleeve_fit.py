"""Four-hole internal M65 baffle. Isolated fit study, never a production export."""
from dataclasses import replace
import json
import math

import cadquery as cq

from body import METAL, axial, bolts, sleeve
from build import assembly, overlap_check, scene
from dry_seals import back_seal, mount_seals, seal_check, spigot_end
from flange_fit import trial_fronts, trial_layout
from mechanism import CFG, OUT, back, lens, lomo, mount, travel
from mount_study import check_stack
from render import render
from sleeve_section import section_sheet


folder = OUT/"M65_sleeve"


def light_sleeve(layout):
    spec,study = layout.pattern,layout.baffle
    collar = spec.collar
    face,seat = layout.box_front,layout.insert_face
    ledge = face+collar.ledge_height
    shoulder = face+collar.height
    end = spigot_end(layout)+study.engagement
    outer,inner = study.tube_OD/2,study.tube_ID/2
    profile = [(study.recess_radius,seat),(study.rim_radius,seat),(study.rim_radius,face),
               (collar.outer_radius,face),(collar.outer_radius,ledge),(collar.tip_radius,ledge),
               (collar.tip_radius,shoulder),(outer,shoulder),(outer,end),(inner,end),(inner,shoulder),
               (study.mouth_radius,face+.10),(study.mouth_radius,seat+study.recess_depth),
               (study.recess_radius,seat+study.recess_depth)]
    part = cq.Workplane("XY").polyline(profile).close().revolve(360,(0,0,0),(0,1,0)).val()
    for station,radius,blend in [(face,collar.outer_radius,.20),(shoulder,outer,.20),
                                 (ledge,collar.tip_radius,.20),(seat+study.recess_depth,study.recess_radius,.10)]:
        rim = [edge for edge in part.Edges() if edge.geomType()=="CIRCLE" and
               abs(edge.Center().y-station)<1e-5 and abs(edge.radius()-radius)<1e-5]
        assert len(rim)==1
        part = part.fillet(blend,rim)
    part = bolts(part,seat-1,face+1,spec.clearance_hole,spec)
    assert len(part.Solids())==1 and part.isValid()
    return part


def check_sleeve(layout,part,fronts):
    spec,study = layout.pattern,layout.baffle
    collar = spec.collar
    face,seat = layout.box_front,layout.insert_face
    end = spigot_end(layout)
    lip = face+collar.height
    nose = end+study.engagement
    crest_gap = collar.thread_clear_diameter/2-collar.tip_radius
    radial = (spec.male_bore-study.tube_OD)/2
    axial_gap = end-lip
    thread_overlap = lip-layout.grip_face
    return_gap = study.recess_depth-study.pilot_height
    rim_gap = study.recess_radius-collar.outer_radius
    assert min(thread_overlap,axial_gap,return_gap,study.pilot_height,study.engagement)>collar.axial_allowance
    assert min(radial,crest_gap,rim_gap,study.pocket_clearance,layout.grip_inner-collar.outer_radius)>collar.radial_allowance
    assert 0<study.recess_depth<study.rim_thickness and study.rim_radius-(spec.bolt_PCD+spec.clearance_hole)/2>1
    assert study.tube_OD-study.tube_ID>=1 and study.tube_ID>lens.rear_cell_diameter
    assert study.engagement<=spec.male_length+1 and nose<fronts[0]["A_translating_sleeve"][0].BoundingBox().ymin
    assert abs(part.BoundingBox().ymax-nose)<1e-5
    assert abs(part.distance(fronts[0]["A_male_M65x1_envelope"][0])-min(axial_gap,radial))<1e-5
    assert part.distance(fronts[0]["A_female_M65x1_envelope"][0])>collar.axial_allowance
    swept = axial(0,0,lens.register-lens.rear_projection,lens.register+travel,lens.rear_cell_diameter/2)
    cell_gap = part.distance(swept)
    assert abs(cell_gap-(study.tube_ID-lens.rear_cell_diameter)/2)<1e-5 and cell_gap>1
    for extension,front in fronts.items():
        assert abs(front["A_shutter"][0].BoundingBox().ymin-lens.register-extension)<1e-5
        assert abs(front["A_rear_cell"][0].BoundingBox().ymin-lens.register+lens.rear_projection-extension)<1e-5
    for low,high,inside,outside in [(seat,face,study.recess_radius+.1,study.recess_radius+.55),
                                    (face-.3,face+collar.ledge_height-.1,study.mouth_radius+.15,collar.outer_radius-.35),
                                    (lip,nose,study.tube_ID/2+.05,study.tube_OD/2-.05)]:
        assert low<high and inside<outside
        band = sleeve(low,high,outside,inside)
        assert abs(band.cut(part).Volume())<1e-5
    stack = layout.grip_face+spec.flange_thickness-seat
    return {"floor_y":seat,"fork_seat_y":face,"spigot_end_y":end,"shoulder_y":lip,"nose_y":nose,
            "tube_engagement":study.engagement,"tube_radial_gap":radial,"rear_cell_sweep":cell_gap,
            "thread_overlap":thread_overlap,"tip_to_crest":crest_gap,"shoulder_to_spigot":axial_gap,
            "return_radial_gap":rim_gap,"return_axial_gap":return_gap,"pilot_overlap":study.pilot_height,
            "stack_under_unrecessed_head":stack,"M4x10_reach":10-stack,"M4x14_reach":14-stack,
            "mount_direct_path_overlap_after_allowance":study.engagement-collar.axial_allowance}


def field_check(layout):
    study = layout.baffle
    result = {}
    for name,frame in (("Toyo",back),("Lomo",lomo)):
        corner = math.hypot(frame.frame_width,frame.frame_height)/2
        for extension,focus in ((0,"infinity"),(travel,"near")):
            for stop in (4,16):
                def margin(radius,station):
                    ratio = station/(lens.pupil_at_infinity+extension)
                    return round(radius-corner*(1-ratio)-ratio*lens.pupil_f4_diameter*2/stop,4)
                result[f"{name}_{focus}_f{stop}"] = {
                    "reference_throat":margin(mount.throat/2,layout.box_front),
                    "recessed_throat":margin(mount.throat/2,layout.insert_face),
                    "tube_entry":margin(study.tube_ID/2,layout.box_front+layout.pattern.collar.height),
                    "tube_exit":margin(study.tube_ID/2,spigot_end(layout)+study.engagement)}
    return result


def export_part(solid,name):
    path = folder/(name+".step")
    cq.exporters.export(solid,str(path))
    loaded = cq.importers.importStep(str(path)).val()
    assert loaded.isValid() and len(loaded.Solids())==1


def views(parts,variant):
    section = parts.copy()
    window = cq.Solid.makeCylinder(85,22.8,(0,42,0),(0,1,0),62).rotate((0,0,0),(0,1,0),-120)
    for name in ("C_saddle","D_gap_seal_left","A_female_M65x1_envelope","A_male_M65x1_envelope","A_translating_sleeve"):
        solid,kind,color = parts[name]
        opened = solid.cut(window).clean()
        assert opened.isValid() and 0<opened.Volume()<solid.Volume()
        section[name] = opened,kind,color
    render(section,folder/(variant+"_cutaway.png"),(-1,.68,.36),(15,34,24),253,(1960,1480))
    if variant=="Lomo":
        offsets = {"L_Graflok_":(0,-35,-CFG.sleeve_study.lower_lock.drop),
                   "L_keeper_1":(0,-22,-34),"L_lower_spacer_":(0,-13,-34),"L_lip_screw_1_":(0,-47,-34)}
        released = {}
        for name,(part,kind,color) in parts.items():
            for prefix,move in offsets.items():
                if name.startswith(prefix):
                    part = part.translate(move)
            released[name] = part,kind,color
        render(released,folder/"Lomo_release.png",(-.90,-1,-.52),(0,12,-4),290,(1740,1380))
    if variant=="Toyo":
        section_sheet(parts,folder/"section.pdf")
        render(section,folder/"detail.png",(-1,.32,.14),(-33,49,1),50,(1560,1090))
        render({"A_light_sleeve":parts["A_light_sleeve"]},folder/"sleeve.png",
               (-.9,1,.38),(0,47,0),98,(1480,1240))
        layers = [("B_dark_chamber",-132),("A_light_sleeve",-45),("C_saddle",36),
                  ("D_",129),("A_female",250),("A_male",333)]
        exploded = {name:(solid.translate((0,shift,0)),kind,color)
                    for prefix,shift in layers for name,(solid,kind,color) in parts.items() if name.startswith(prefix)}
        render(exploded,folder/"stack.png",(-1,.59,.31),(8,117,11),268,(2430,1020))


def study():
    folder.mkdir(exist_ok=True)
    layout = replace(trial_layout(),baffle=CFG.sleeve_study)
    guard = light_sleeve(layout)
    export_part(guard,"A_light_sleeve")
    _,fronts,checks = trial_fronts(export=False)
    gaps = check_sleeve(layout,guard,fronts)
    checks["baffle"] = vars(layout.baffle)
    checks["sleeve_mm"] = {key:round(value,4) for key,value in gaps.items()}
    checks["corner_radial_margins_mm"] = field_check(layout)
    checks["scope"] = "Concentric geometry and capped air paths only. Negative corner margins mean possible clipping. No head selected, no physical fog or coverage test."
    assemblies = {}
    for variant,instant in (("Toyo",False),("Lomo",True)):
        parts = scene(0,instant=instant,layout=layout,front_parts=fronts[0])
        parts.update(mount_seals(layout))
        parts.update(back_seal(layout,instant))
        parts["A_light_sleeve"] = guard,METAL,"cam"
        boxname = "L_short_chamber" if instant else "B_dark_chamber"
        box = parts[boxname][0]
        fork = parts["C_saddle"][0]
        assert max(guard.distance(box),box.distance(fork),guard.distance(fork))<1e-5
        assert abs(box.BoundingBox().ymax-layout.box_front)<1e-5
        checks[variant] = {"solids":len(parts),"mount":check_stack(parts,layout)}
        checks[variant]["back_pairs" if instant else "pairs"] = overlap_check(parts,0,extra_only=instant)
        checks[variant]["seal"] = seal_check(parts,layout,instant)
        export_part(box,boxname)
        assembly(parts,"M65_sleeve/"+variant)
        print(variant,checks[variant],flush=True)
        assemblies[variant] = parts
    for variant,parts in assemblies.items():
        views(parts,variant)
    (folder/"fit.json").write_text(json.dumps(checks,indent=2,default=vars)+"\n")
    return checks


if __name__=="__main__":
    study()
