"""Check stock head envelopes and axial approach corridors using reimported STEP."""
from dataclasses import dataclass

import cadquery as cq

import heatsets as heat
from finder import clamps, fasteners
import handle
from mechanism import CFG, cassette, mount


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


joints = [
    Joint("C_bridge_screw",4,"-z",3.8,0,cassette.bolt,2+cassette.spacer,cassette.bridge,"bare cassette",.05),
    Joint("C_cover_screw",len(fasteners),"-z",3.8,0,5,2,heat.kit.M2.depth,"before support",.05),
    Joint("C_clamp_screw",len(clamps),"-z",3.8,0,25,20,heat.clamp_depth,"before support",.05),
    Joint("C_fork_screw",4,"-z",4.7,0,6,1.5,heat.kit.M25.depth,"before chamber",.05),
    Joint("C_bezel_screw",4,"+y",3.8,0,4,1.5,heat.kit.M2.depth,"before chamber",.10),
    Joint("A_outer_screw",4,"+y",7.6,2.2,CFG.outer.button_length,mount.strap,heat.kit.M4.depth,"front"),
    Joint("A_pickup_screw",2,"+y",3.8,2,CFG.pickup.screw,mount.plate+CFG.pickup.shim+mount.strap+CFG.pickup.washer,
          CFG.pickup.nut_depth,"front"),
    Joint("D_grip_bolt",1,"+z",10,6,CFG.grip.bolt,handle.head-handle.nut_face,CFG.grip.locknut,"grip"),
    Joint("D_release_screw",2,"+y",5.7,1.65,18,handle.jaw_width,2.4,"release"),
    Joint("B_guide",4,"-y",5,2,17.8,14,heat.guide_depth,"Toyo"),
    Joint("L_lip_screw",4,"-y",5.7,1.65,CFG.lomo.keeper_screw,CFG.lomo.keeper_thickness,heat.kit.M3.depth,"Instax"),
]


def in_stage(name,stage):
    if stage=="Instax":
        return not name.startswith("B_")
    if stage=="Toyo":
        return not name.startswith("L_")
    if stage=="bare cassette":
        return name.startswith(("C_flush","C_bridge","C_park","C_spindle","C_fulcrum"))
    if stage=="before support":
        return name.startswith("C_") and not name.startswith(("C_saddle","C_fork_screw"))
    if stage=="before chamber":
        return name.startswith("C_")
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
        return "A_pickup_plate"
    if name.startswith("A_outer_screw"):
        return "C_saddle"
    if name=="D_grip_bolt":
        return "D_upper_washer"
    if name.startswith("D_release_screw"):
        return "D_release_cap"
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
    through_cover = joint.prefix=="C_fork_screw" and name.replace("screw","insert") not in parts
    depth = cassette.cover_thickness if through_cover else joint.depth
    spare = depth-reach
    if joint.prefix=="A_pickup_screw":
        level = name.split("_")[-1]
        shims = sorted(key for key in parts if key.startswith(f"A_pickup_shim_{level}_"))
        stack_names = [contact,*shims,"A_pushrod",f"A_pickup_washer_{level}",f"A_pickup_nut_{level}"]
        for first,second in zip(stack_names,stack_names[1:]):
            assert parts[first].distance(parts[second])<1e-5,(first,second)
        assert abs(boxes[stack_names[-1]].ymin-bounds.ymin+spare)<1e-5
        assert -spare-(CFG.pickup.shim_max-CFG.pickup.shim)>=.4-1e-6
    elif through_cover:
        plate = boxes["C_flush_service_cover"]
        assert abs(plate.zlen-depth)<1e-5 and depth/.45>=4
        assert abs(bounds.zmax-plate.zmax+spare)<1e-5 and 0<-spare<=2.55+1e-5
        tip = cq.Solid.makeCylinder(1.25,-spare+.20,(bounds.center.x,bounds.center.y,plate.zmax))
        near = tip.BoundingBox().wrapped
        near.Enlarge(.21)
        for key,item in parts.items():
            if key.startswith("C_") and key not in (name,"C_flush_service_cover"):
                if not boxes[key].wrapped.IsOut(near):
                    assert tip.distance(item)>.2,(name,key)
    elif joint.prefix=="C_bridge_screw":
        plate = boxes["C_bearing_bridge"]
        spacer = boxes[name.replace("screw","spacer")]
        assert abs(plate.zlen-depth)<1e-5 and abs(plate.zmin-spacer.zmax)<1e-5
        assert abs(bounds.zmax-plate.zmax+spare)<1e-5
        assert min(reach,depth)>=3 and 0<=-spare<=.1
    elif name.startswith("D_"):
        lock = "D_locknut" if name=="D_grip_bolt" else name.replace("screw","nut")
        assert abs(getattr(boxes[lock],axis+"min")-getattr(bounds,axis+"min")+spare)<1e-5
        assert -spare>=(2 if name=="D_grip_bolt" else .5),name
    else:
        assert spare>=.20-1e-6,(name,spare)
    return [name,joint.stage,joint.axis,*[round(value,3) for value in
            (width,joint.rise,joint.inset,length,stack,reach,spare)]]
