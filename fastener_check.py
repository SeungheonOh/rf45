"""Check stock head envelopes and axial approach corridors using reimported STEP."""
import csv
import math
from dataclasses import dataclass

import cadquery as cq

from audit import read_parts, OUT
from body import block, axial
import heatsets as heat
from mechanism import mount, drive


@dataclass(frozen=True)
class Joint:
    prefix: str
    count: int
    axis: str
    head: float
    rise: float
    length: float
    stack: float
    depth: float
    stage: str
    inset: float = 0
    pilot: str = ""


joints = [
    Joint("C_bridge_screw",4,"-z",3.8,0,12,9,2,"bare cassette",.05),
    Joint("C_cover_screw",8,"-z",3.8,0,5,2,heat.kit.M2.depth,"before fork",.05),
    Joint("C_clamp_screw",6,"-z",3.8,0,25,20,heat.clamp_depth,"before fork",.05),
    Joint("C_fork_screw",4,"-z",4.7,0,6,1.5,heat.kit.M25.depth,"before chamber",.05),
    Joint("C_bezel_screw",4,"+y",3.8,0,4,1.5,heat.kit.M2.depth,"before chamber",.10),
    Joint("A_bolt",4,"+y",8,.9,mount.bolt_length,5,heat.kit.M4.depth,"before helicoid"),
    Joint("A_pickup_screw",2,"+y",3.8,0,6,2,5.8,"front",.10,"A_pushrod"),
    Joint("D_upper_screw",1,"+z",10.5,3.3,12,1.5,13,"grip"),
    Joint("D_lower_screw",1,"-z",10.5,3.3,12,1.5,13,"grip"),
    Joint("B_guide",4,"-y",5,2,17.8,14,heat.guide_depth,"Toyo"),
    Joint("L_lip_screw",4,"-y",5.7,1.65,6,1.5,heat.kit.M3.depth,"Instax"),
]


def in_stage(name,stage):
    if stage=="Instax":
        return not name.startswith("B_")
    if stage=="Toyo":
        return not name.startswith("L_")
    if stage=="bare cassette":
        return name.startswith(("C_flush","C_bridge","C_park","C_spindle","C_fulcrum"))
    if stage=="before fork":
        return name.startswith("C_") and not name.startswith(("C_saddle","C_fork_screw"))
    if stage=="before chamber":
        return name.startswith("C_")
    if stage=="before helicoid":
        return not name.startswith("A_") or name.startswith(("A_M65_flange","A_bolt"))
    return True


def seat(name):
    if name.startswith("C_clamp_screw") and name.endswith(("_0","_1")):
        return "C_shell_lower"
    if name.startswith(("C_cover","C_bridge","C_clamp")):
        return "C_flush_service_cover"
    if name.startswith("C_fork"):
        return "C_saddle"
    if name.startswith("C_bezel"):
        return "C_bezel"
    if name.startswith("A_pickup"):
        return "A_pickup_lensboard"
    if name.startswith("A_bolt"):
        return "D_upper_arm" if name.endswith(("_0","_1")) else "D_lower_arm"
    if name.startswith("D_"):
        return name.replace("_screw","_arm")
    if name.startswith("B_"):
        return name.replace("guide","spring")
    return "L_keeper_"+name.split("_")[3]


def check(joint,name,parts,boxes):
    sign,axis = joint.axis
    direction = cq.Vector(0,axis=="y",axis=="z")*(1 if sign=="+" else -1)
    bounds = boxes[name]
    width = bounds.xlen
    length = getattr(bounds,axis+"len")-joint.rise
    extra = 2 if joint.prefix=="C_fork_screw" and int(name.split("_")[-1])>=2 and name.replace("screw","insert") in parts else 0
    if name.startswith("L_lip_screw_1_"):
        spacer = "L_lower_spacer_"+name.split("_")[-1]
        if spacer in parts:
            extra = boxes[spacer].ylen
            assert parts[spacer].distance(parts[seat(name)])<1e-5
            assert parts[spacer].distance(parts["L_short_chamber"])<1e-5
    assert abs(width-joint.head)<1e-5 and abs(length-joint.length-extra)<1e-5,name
    face = bounds.center+direction*(length/2-joint.rise/2+joint.inset)
    approach = cq.Solid.makeCylinder(width/2,40,face+direction*.001,direction)
    approach_bounds = approach.BoundingBox().wrapped
    for key,solid in parts.items():
        if key==name or not in_stage(key,joint.stage):
            continue
        if boxes[key].wrapped.IsOut(approach_bounds):
            continue
        assert abs(approach.intersect(solid).Volume())<1e-5,(name,key)
    contact = seat(name)
    assert parts[name].distance(parts[contact])<1e-5,(name,contact)
    stack = joint.stack+extra
    reach = length+joint.inset-stack
    spare = joint.depth-reach
    if joint.pilot:
        entry = face-direction*(stack+.005)
        def cylinder(radius):
            return cq.Solid.makeCylinder(radius,reach-.01,entry,-direction)
        land = cylinder(1.35).cut(cylinder(.83))
        missing = land.cut(parts[joint.pilot]).Volume()
        assert missing<1e-5,(name,joint.pilot,missing)
    if joint.prefix=="C_bridge_screw":
        assert .5<=-spare<=1.35
    else:
        assert spare>=.20-1e-6,(name,spare)
    return [name,joint.stage,joint.axis,*[round(value,3) for value in
            (width,joint.rise,joint.inset,length,stack,reach,spare)]]


def pickup_access(parts=None):
    if parts is None:
        parts = read_parts("camera_near.step")
    rod = parts["A_pushrod"].BoundingBox()
    board = parts["A_pickup_lensboard"].BoundingBox()
    face = board.ymax-mount.plate
    assert abs(face-rod.ymax)<1e-5
    approach = face+rod.ylen
    bar = block(rod.xmin,rod.xmax,rod.ymin,approach,rod.zmax-drive.pickup_thickness,rod.zmax)
    root = block(rod.xmin,rod.xmax,face-drive.pickup_radius-3,approach,rod.zmin,rod.zmax)
    assert abs(parts["A_pushrod"].cut(bar,root).Volume())<1e-5
    radius = math.hypot(max(abs(board.xmin),abs(board.xmax)),max(abs(board.zmin),abs(board.zmax)))
    clocking = axial(0,0,face,approach,radius)
    boxes = {name:solid.BoundingBox().wrapped for name,solid in parts.items()}
    for path in (bar,root,clocking):
        bounds = path.BoundingBox().wrapped
        for name,solid in parts.items():
            if name.startswith(("A_pickup","A_front","A_rear","A_filter","A_shutter","A_pushrod")):
                continue
            if not bounds.IsOut(boxes[name]):
                assert abs(solid.intersect(path).Volume())<1e-5,("pickup insertion",name)
    assert abs(parts["A_pushrod"].intersect(clocking).Volume())<1e-5


def main():
    pickup_access()
    parts = read_parts("camera_infinity.step") | read_parts("lomo_lightbox.step")
    boxes = {key:shape.BoundingBox() for key,shape in parts.items()}
    rows = []
    for joint in joints:
        matches = sorted(name for name in parts if name.startswith(joint.prefix))
        assert len(matches)==joint.count,joint.prefix
        for name in matches:
            rows.append(check(joint,name,parts,boxes))
    assert not {name for name in parts if "_screw" in name and not name.startswith(("B_Toyo","L_Graflok"))}-{row[0] for row in rows}
    with (OUT/"order"/"screw_stacks.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["part","install_stage","access_from","head_OD","external_height","inset",
                         "nominal_length","stack","penetration","depth_left_negative_is_through"])
        writer.writerows(rows)
    print(f"{len(rows)} fitted heads: STEP widths, lengths, seats, 40 mm approaches, pilot lands, rod insertion and board rotation checked")


if __name__=="__main__":
    main()
