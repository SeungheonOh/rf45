"""Mechanical review of the exported sleeve studies. Does not release order files."""
import argparse
import json

import cadquery as cq
import numpy as np

import adjusted
import audit
import build
import fastener_check
import insert_check
from body import axial, block, sleeve
from mechanism import CFG, OUT, drive, lens, lomo, travel


folder = OUT/"M65_sleeve"


def load(variant,directory=folder):
    parts = audit.read_parts(directory/(variant+".step"))
    parts["A_pushrod"] = parts.pop("A_trial_pickup")
    assert "A_light_sleeve" in parts and "A_bolt_0" not in parts
    assert all(len(part.Solids())==1 and part.isValid() for part in parts.values())
    return parts


def solids(parts):
    return {name:(part.Solids()[0],None,None) for name,part in parts.items()}


def pose(fixed,extension):
    if not extension:
        return fixed
    front = {}
    for name,(part,kind,color) in fixed.items():
        if not name.startswith("A_"):
            continue
        if build.group(name)=="linear":
            if extension>travel:
                continue
            part = part.translate((0,extension,0))
        front[name] = part,kind,color
    return build.scene(extension,fixed,front_parts=front)


def save(name,report,directory=folder):
    (directory/name).write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")


def sweep(directory=folder):
    toyo,lomo = solids(load("Toyo",directory)),solids(load("Lomo",directory))
    common = set(toyo)&set(lomo)
    assert all(name.startswith(("B_","L_")) for name in set(toyo)^set(lomo))
    for name in common:
        first,second = toyo[name][0],lomo[name][0]
        assert abs(first.Volume()-second.Volume())<1e-5 and (first.Center()-second.Center()).Length<1e-5,name
    extra = {name:part for name,part in lomo.items() if name not in common}
    margins = build.check_pin_lengths(lomo)
    stations = []
    for extension in [*np.linspace(0,travel,15),travel+drive.park_extra]:
        parts = pose(toyo,extension)
        if extension<=travel:
            assert set(toyo)==set(parts)
            assert abs(parts["A_shutter"][0].BoundingBox().ymin-lens.register-extension)<1e-5
            assert parts["A_pushrod"][0].distance(parts["C_input_roller"][0])<1e-5
        instant = {name:part for name,part in parts.items() if name in common}|extra
        for key,value in build.check_pin_lengths(parts|extra,extension!=0).items():
            margins[key] = min(value,margins.get(key,value))
        gap = parts["C_torsion_return"][0].distance(parts["C_mirror_foot_MR74"][0])
        assert gap>.10
        station = {"extension_mm":extension,"parked":bool(extension>travel),
                   "Toyo_pairs":build.overlap_check(parts,extension),
                   "additional_Lomo_pairs":build.overlap_check(instant,extension,extra_only=True),
                   "spring_to_lower_mirror_bearing_mm":round(gap,6)}
        print(station,flush=True)
        stations.append(station)
    save("motion.json",{"shared_solids":len(common),"pin_envelope_gaps_below_1mm":margins,
                        "scope":"Nominal pairs after bounding box rejection. Moving groups only after zero. Park removes the linear group.",
                        "stations":stations},directory)


def hardware(parts):
    boxes = {name:part.BoundingBox() for name,part in parts.items()}
    checked = []
    for joint in fastener_check.joints:
        if joint.prefix=="A_bolt":
            continue
        names = sorted(name for name in parts if name.startswith(joint.prefix))
        assert len(names)==joint.count
        for name in names:
            fastener_check.check(joint,name,parts,boxes)
            checked.append(name)
    gauges = {}
    face = boxes["A_light_sleeve"].ymin
    end = boxes["A_female_M65x1_envelope"].ymax
    for name in parts:
        if name.startswith("B_flange_insert_"):
            site = parts[name].Center()
            key = name.replace("B_flange_insert","A_bolt")
            gauges[key] = axial(site.x,site.z,end-14,end,2)
    assert len(gauges)==4
    inserts = insert_check.check(parts|gauges)
    return {"heads_and_approach_checked":len(checked),"insert_pockets_checked":len(inserts),
            "flange_paths":"Unreleased. Four virtual headless Ø4 x 14 gauges for insert paths only, not installed screws.",
            "gauge_reach_mm":round(face-end+14,4)}


def service(parts):
    spec = CFG.flange_study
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
    top = parts["L_keeper_-1"].translate((0,0,2))
    clash = {name:round(top.intersect(parts[name]).Volume(),4) for name in ("A_pushrod","C_saddle")}
    lower = parts["L_keeper_1"].BoundingBox()
    upper = parts["L_keeper_-1"].BoundingBox()
    case = parts["L_Graflok_case"].BoundingBox()
    rib = parts["L_Graflok_rib"].BoundingBox()
    seat = case.ymax
    lock = CFG.sleeve_study.lower_lock
    drop = lock.drop
    opening = upper.zmin-(case.zmax-drop)
    assert opening>.35
    def check_corridor(path,with_back):
        for name,part in parts.items():
            if name.startswith(("L_lip_screw_1_","L_lower_spacer_","L_keeper_1")):
                continue
            if not with_back and name.startswith("L_Graflok_"):
                continue
            if not path.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped):
                assert abs(path.intersect(part).Volume())<1e-5,name
    check_corridor(block(lower.xmin,lower.xmax,lower.ymin,lower.ymax,lower.zmin-drop,lower.zmax),True)
    check_corridor(block(lower.xmin,lower.xmax,-100,lower.ymax,lower.zmin-drop,lower.zmax-drop),True)
    for xpos in (-30,30):
        spacer = parts[f"L_lower_spacer_{xpos}"].BoundingBox()
        assert spacer.zmax<case.zmin-1 and abs(spacer.ylen-lock.length)<1e-5
        check_corridor(block(spacer.xmin,spacer.xmax,-100,spacer.ymax,spacer.zmin-drop,spacer.zmax),True)
    rear = min(part.BoundingBox().ymin for name,part in parts.items() if name.startswith("L_Graflok_"))
    back = block(-lomo.width/2,lomo.width/2,rear,seat,case.zmin-drop,case.zmax)
    slot = block(-52,52,seat-lomo.slot_setback-lomo.slot_width,seat-lomo.slot_setback,
                 case.zmax-lomo.slot_depth,case.zmax+1)
    sweep = back.cut(slot)
    for name,part in parts.items():
        if name.startswith("L_Graflok_") and name!="L_Graflok_rib":
            assert abs(part.cut(sweep).Volume())<1e-5,name
    check_corridor(sweep,False)
    check_corridor(block(rib.xmin,rib.xmax,seat,rib.ymax,rib.zmin-drop,rib.zmax),False)
    check_corridor(block(-lomo.width/2,lomo.width/2,-100,seat,case.zmin-drop,case.zmax-drop),False)
    seal = parts["L_gate_seal"]
    for offset in np.linspace(0,drop,8):
        skin = seal.translate((0,-.05,offset)).intersect(block(-75,75,seat-.05,seat,-65,65))
        assert skin.Volume()>1 and abs(skin.cut(parts["L_Graflok_case"]).Volume())<1e-5
    return {"bare_helicoid_axial_envelope_clear_without_heads":True,
            "upper_keeper_straight_lift_2mm_overlap_mm3":clash,
            "keeper_route":"Keep upper lock fixed. Remove both bottom screws, lower strip and loose spacers. Slide the supported back down against its seat, then pull rearward.",
            "case_drop_mm":drop,"upper_keeper_clearance_after_drop_mm":round(opening,4),
            "sweeps_clear_with_compressed_seal":True,"seal_support_samples":8}


def review(source):
    toyo,lomo = load("Toyo"),load("Lomo")
    combined = toyo|{name:part for name,part in lomo.items() if name.startswith("L_")}
    report = {"scope":"Reimported sleeve assemblies; calculated near poses. Estimated interfaces, not an order release.",
              "hardware":hardware(combined),"finder":build.optical_paths(solids(toyo)),
              "service":service(lomo)}
    if source:
        report["original_optics"] = audit.compare_source(cq.importers.importStep(source).solids().vals(),toyo)
    for variant,parts in (("Toyo",toyo),("Lomo",lomo)):
        near = {name:part[0] for name,part in pose(solids(parts),travel).items()}
        fastener_check.pickup_access(near)
        report[variant],values = audit.forward_check(parts,near,variant=="Lomo")
        report[variant]["near_target_from_film_mm"] = values[-1,1]
        print(variant,report[variant]["register_check_mm"],flush=True)
    loads = build.load_screen(solids(toyo),toyo["B_dark_chamber"].BoundingBox().ymax)
    report["loads"] = loads
    report["adjustments"] = adjusted.summary(*adjusted.evaluate(toyo,loads),
        "Toyo.step, shared drive and trimmed pickup.","Nominal friction and gravity bounds from the sleeve assembly.")
    save("review.json",report)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",help="Original finder STEP for the optional glass and seat comparison")
    parser.add_argument("--motion",action="store_true",help="Run the solid interference sweep instead of the drive audit")
    args = parser.parse_args()
    if args.motion:
        sweep()
    else:
        review(args.source)
