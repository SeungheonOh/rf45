"""Re-import the alternate finder; independently test motion, service and assembly."""
import sys
import numpy as np

import audit
import build
import fastener_check
import insert_check
import sleeve_review
import split_fit
from body import axial, block
from mechanism import drive, travel
from reverse_drive import folder, front, rear, park_extra
from reverse_fit import floor, top, pose, nut_fit, stock


def read(name):
    parts = audit.read_parts(folder/(name+".step"))
    for key,shape in parts.items():
        assert len(shape.Solids())==1 and shape.isValid(),key
    return parts


def rim(parts):
    face = max(parts["C_profile_cam"].Faces(),key=lambda item:item.Center().z)
    shaft = audit.center(parts,"C_spindle")
    segments = []
    for edge in face.outerWire().Edges():
        profile = edge._geomAdaptor()
        end = profile.LastParameter()
        steps = 760 if abs(end-travel-drive.overrun)<1e-5 else 120
        if front and edge.Length()>35:
            steps = 1200
        grid = np.linspace(profile.FirstParameter(),end,steps+1 if edge.geomType()!="LINE" else 2)
        points = [complex(value.X(),value.Y())-shaft for value in map(profile.Value,grid)]
        segments.extend(zip(points,points[1:]))
    if not front:
        assert len(segments)==(760+8*120 if rear else 760+5*120+1)
    else:
        assert len(segments)>=760+7*120 and len(face.outerWire().Edges())==8
    return np.array(segments)


def sweep():
    toyo = sleeve_review.solids(read("Toyo"))
    lomo = sleeve_review.solids(read("Lomo"))
    common = set(toyo)&set(lomo)
    for name in common:
        first,second = toyo[name][0],lomo[name][0]
        assert abs(first.Volume()-second.Volume())<1e-5 and (first.Center()-second.Center()).Length<1e-5,name
    assert all(name.startswith(("B_","L_")) for name in set(toyo)^set(lomo))
    extra = {name:item for name,item in lomo.items() if name not in common}
    gaps = build.check_pin_lengths(lomo,inventory=stock)
    stations = []
    for extension in [*np.linspace(0,travel,15),travel+park_extra]:
        parts = pose(toyo,extension)
        instant = {name:item for name,item in parts.items() if name in common}|extra
        def gap(first,second):
            return round(parts[first][0].distance(parts[second][0]),6)
        if extension<=travel:
            assert set(parts)==set(toyo) and gap("A_pushrod","C_input_roller")<1e-5
        for name,value in build.check_pin_lengths(parts|extra,extension!=0,stock).items():
            gaps[name] = min(value,gaps.get(name,value))
        station = {"extension_mm":extension,"Toyo_pairs":build.overlap_check(parts,extension),
                   "additional_Lomo_pairs":build.overlap_check(instant,extension,extra_only=True),
                   "spring_to_bearing_mm":gap("C_torsion_return","C_mirror_foot_MR74"),
                   "eccentric_to_cam_mm":gap("C_input_eccentric","C_profile_cam"),
                   "park_stop_mm":gap("C_rocker","C_park_stop"),
                   "fulcrum_to_cam_mm":gap("C_fulcrum","C_profile_cam")}
        if extension<=travel:
            station["pickup_to_fork_mm"] = gap("A_pushrod","C_saddle")
            station["pickup_to_rocker_mm"] = gap("A_pushrod","C_rocker")
            assert station["pickup_to_fork_mm"]>.3 and station["pickup_to_rocker_mm"]>.15
            assert station["park_stop_mm"]>.15
        else:
            assert station["park_stop_mm"]<1e-5
        assert station["spring_to_bearing_mm"]>.10 and station["eccentric_to_cam_mm"]>.3
        assert station["fulcrum_to_cam_mm"]>.6
        print(station,flush=True)
        stations.append(station)
    sleeve_review.save("motion.json",{"stations":stations,"pin_envelope_gaps_mm":gaps},folder)


def access(parts):
    rod = parts["A_pushrod"].BoundingBox()
    board = parts["A_pickup_lensboard"].BoundingBox()
    approach = board.ymax+rod.ylen
    nose = block(rod.xmin,rod.xmax,rod.ymin,approach,floor,top)
    foot = block(rod.xmin,rod.xmax,rod.ymax-drive.pickup_radius-3,approach,rod.zmin,top)
    assert abs(parts["A_pushrod"].cut(nose,foot).Volume())<1e-5
    radius = np.hypot(board.xmax,board.zmax)
    clock = axial(0,0,board.ymin,approach,radius)
    for path in [nose,foot,clock]:
        for name,part in parts.items():
            if name.startswith("A_") and (build.group(name)=="linear" or name.startswith("A_fixed")):
                continue
            if not path.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped):
                assert abs(path.intersect(part).Volume())<1e-5,("insertion",name)
    return {"service_extension":travel,"board_swing_radius_mm":radius,"pickup_release":"straight forward, remove both M2 first"}


def review():
    report,combined = {},{}
    for name in ("Toyo","Lomo"):
        far = read(name)
        close = pose(sleeve_review.solids(far),travel)
        near = {key:item[0] for key,item in close.items()}
        report[name],_ = audit.forward_check(far,near,name=="Lomo",None,rim,stock,.25 if rear else .35)
        del report[name]["dxf_step_boundary_error_mm"]
        report[name]["pickup_service"] = access(near)
        report[name]["outer_bolts"] = split_fit.outer_access(sleeve_review.solids(far),nut_fit.layout)
        if name=="Lomo":
            report["service"] = sleeve_review.service(far)
        print(name,report[name]["max_mirror_error_arcsec"],flush=True)
        combined.update(far)
    gauges = {name.replace("A_outer_gauge","A_bolt"):part for name,part in combined.items()}
    report["insert_gauges"] = len(insert_check.check(gauges,(2,3) if rear else ()))
    boxes = {name:part.BoundingBox() for name,part in combined.items()}
    heads = []
    for joint in fastener_check.joints:
        if joint.prefix=="A_bolt":
            continue
        names = sorted(name for name in combined if name.startswith(joint.prefix))
        assert len(names)==joint.count
        for name in names:
            heads.append(fastener_check.check(joint,name,combined,boxes)[0])
    report["head_approaches"] = heads
    sleeve_review.save("review.json",report,folder)


if __name__=="__main__":
    {"sweep":sweep,"review":review}[sys.argv[1]]()
