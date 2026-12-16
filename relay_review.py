"""Review exported three-arm or tapered two-arm studies."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
import json
import sys
import numpy as np

import audit
import build
import fastener_check
import insert_check
import relay
import taper
import reverse_review
import sleeve_review
from mechanism import head_shift, mirror, rf, travel


study = taper if "--taper" in sys.argv else relay


def cameras():
    first,second = [audit.read_parts(study.folder/(name+".step")) for name in ("Toyo","Lomo")]
    shared = set(first)&set(second)
    for name in shared:
        assert abs(first[name].Volume()-second[name].Volume())<1e-5,name
        assert (first[name].Center()-second[name].Center()).Length<1e-5,name
    assert all(name.startswith(("L_","B_")) for name in set(first)^set(second))
    return first,second,shared


def check_stations(extensions):
    first,second,shared = cameras()
    extra = {name:part for name,part in second.items() if name not in shared}
    stations = []
    margins = {}
    for extension in extensions:
        parts = study.pose(first,extension)
        instant = {name:part for name,part in parts.items() if name in shared}|extra
        def gap(one,two):
            return round(parts[one].distance(parts[two]),6)
        gaps = build.check_pin_lengths(sleeve_review.solids(parts|extra),inventory=study.stock)
        for key,value in gaps.items():
            margins[key] = min(value,margins.get(key,value))
        profile = getattr(study,"profile_part","C_profile_cam")
        if study is relay:
            assert gap("C_transfer_roller","C_rocker")<1e-5
        assert gap("C_output_roller",profile)<1e-5
        stop = gap("C_park_stop","C_rocker")
        if extension<=travel:
            assert gap("C_input_roller","A_pushrod")<1e-5
            assert gap("C_saddle","A_pushrod")>.3 and stop>.15
        else:
            assert stop<1e-5
        data = {"extension_mm":extension,"stop_gap_mm":stop,"cap_gap_mm":gap("C_input_eccentric","C_profile_cam"),
                "rear_wall_mm":parts["C_profile_cam"].BoundingBox().ymin-head_shift.imag+13.6}
        if study is relay:
            data.update(relay_shell_mm=gap("C_reverser","C_shell_lower"),axle_rocker_mm=gap("C_relay_axle","C_rocker"))
        else:
            data.update(fulcrum_blade_mm=gap("C_fulcrum","C_profile_cam"),
                        rocker_shell_mm=gap("C_rocker","C_shell_lower"),
                        blade_bridge_mm=gap("C_profile_cam","C_bearing_bridge"),
                        blade_spring_bearing_mm=gap("C_profile_cam","C_mirror_upper_MR74"))
            assert gap("C_torsion_return","C_mirror_foot_MR74")>.10
        assert min(value for key,value in data.items() if key not in ("extension_mm","stop_gap_mm"))>.15,data
        data["Toyo_pairs"] = build.overlap_check(sleeve_review.solids(parts),extension,grouping=study.group,profile=profile)
        data["additional_Lomo_pairs"] = build.overlap_check(sleeve_review.solids(instant),extension,True,study.group,profile)
        print(data,flush=True)
        stations.append(data)
    return stations,margins


def sweep():
    extensions = np.append(np.linspace(0,travel,15),study.park)
    stations,margins = [],{}
    with ProcessPoolExecutor(max_workers=4) as workers:
        for batch,gaps in workers.map(check_stations,np.array_split(extensions,4)):
            stations.extend(batch)
            for key,value in gaps.items():
                margins[key] = min(value,margins.get(key,value))
    assert np.allclose([row["extension_mm"] for row in stations],extensions)
    sleeve_review.save("motion.json",{"stations":stations,"pin_envelope_gaps_mm":margins},study.folder)


def review():
    first,second,_ = cameras()
    near = study.pose(first,travel)
    data = {"infinity":audit.cassette_access(first,0,10 if study is taper else 8),
            "close":audit.cassette_access(near,study.stroke(travel).theta),
            "pickup":reverse_review.access(near)}
    settings = json.loads((audit.ROOT/"design.json").read_text())
    for name,model in (("Toyo",first),("Lomo",second)):
        origin = audit.center(model,"C_spindle")
        assert abs(origin-mirror-head_shift)<1e-6 and abs(origin-audit.center(model,"C_cube")-rf.base)<1e-6
        data[name] = audit.stack(model,study.pose(model,travel),settings,name=="Lomo")
    parts = first|second
    boxes = {name:solid.BoundingBox() for name,solid in parts.items()}
    heads = []
    for joint in fastener_check.joints:
        if joint.prefix=="A_bolt":
            continue
        names = sorted(name for name in parts if name.startswith(joint.prefix))
        assert len(names)==(6 if study is relay and joint.prefix=="C_bridge_screw" else joint.count)
        for name in names:
            actual = replace(joint,length=14,stack=11,depth=2.45) if name in (
                "C_bridge_screw_4","C_bridge_screw_5") else joint
            if study is taper and joint.prefix=="C_bridge_screw":
                actual = replace(joint,depth=joint.depth+taper.lift)
            heads.append(fastener_check.check(actual,name,parts,boxes)[0])
    data["head_approaches"] = heads
    gauges = {name.replace("A_outer_gauge","A_bolt"):solid for name,solid in parts.items()}
    data["insert_gauges"] = len(insert_check.check(gauges,(2,3)))
    cassette = audit.read_parts(study.folder/"cassette.step")
    mounted = {name:solid for name,solid in cassette.items() if not name.startswith(("C_yaw_","C_first_surface"))}
    shell = first["C_shell_lower"]
    offsets = [16,14,11,9,8,7,6,5,4,3,2,1.5,1,.5,.25,0]
    print(len(heads),"heads;",len(mounted),"parts before mirror")
    for offset in offsets:
        for name,solid in mounted.items():
            if solid.BoundingBox().zmax-offset>shell.BoundingBox().zmin:
                assert abs(solid.translate((0,0,-offset)).intersect(shell).Volume())<1e-5,(offset,name)
    data["insertion_offsets_mm"] = offsets
    sleeve_review.save("review.json",data,study.folder)


if __name__=="__main__":
    assert study.front
    {"sweep":sweep,"review":review}[sys.argv[1]]()
