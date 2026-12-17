import cadquery as cq
from body import BUY, block, bevel, axial, rounded, cross, left_entry, turn_back
from mechanism import lomo, lomo_gate, lomo_seat

rear = lomo_seat-lomo.depth
left = lomo.outer_center_x-lomo.width/2
right = left+lomo.width
low = lomo.outer_center_z-lomo.height/2
high = low+lomo.height


def register_rib():
    return block(lomo.rib_x-lomo.rib_width/2,lomo.rib_x+lomo.rib_width/2,
                 lomo_seat,lomo_seat+lomo.rib_height,-lomo.rib_length/2,lomo.rib_length/2)


def graflok_bounds():
    return turn_back(block(left,right,rear,lomo_seat,low,high).fuse(register_rib()))


def film_opening():
    gate = cq.Workplane("XZ",origin=(-lomo_gate.real,0,-lomo_gate.imag)).rect(lomo.frame_width,lomo.frame_height)
    mouth = cq.Workplane("XZ",origin=(0,lomo_seat+1,0)).rect(120,94)
    return cq.Solid.makeLoft([gate.val(),mouth.val()],ruled=True)


def exit_check(parts):
    slot = parts["L_Graflok_exit"][0].BoundingBox()
    case = parts["L_Graflok_case"][0].BoundingBox()
    assert case.zmin < slot.zmin < case.zmin+6 and slot.xlen>lomo.sheet_width
    run = lomo.sheet_length+14
    path = block(slot.xmin-2,slot.xmax+2,slot.ymin-1,slot.ymax+1,case.zmin-run,case.zmin)
    pull = parts["L_Graflok_pull"][0].BoundingBox()
    assert pull.xmax<0
    slide = block(pull.xmin-180,pull.xmax,pull.ymin,pull.ymax,pull.zmin,pull.zmax)
    for name,(solid,_,_) in parts.items():
        if name.startswith("L_Graflok_"):
            continue
        if solid.BoundingBox().zmin < case.zmin:
            assert abs(solid.intersect(path).Volume())<1e-6,("print",name)
        if solid.BoundingBox().xmin < pull.xmax:
            assert abs(solid.intersect(slide).Volume())<1e-6,("pull",name)
    rib = parts["L_Graflok_rib"][0]
    chamber = parts["L_short_chamber"][0]
    gap = (lomo.groove_width-lomo.rib_width)/2
    assert gap>0 and lomo.groove_depth>lomo.rib_height
    for side in [-1,1]:
        assert rib.translate((side*(gap+.1),0,0)).intersect(chamber).Volume()>1
    return {"lomo_exit_direction":"-Z","lomo_clear_run_below_case_mm":run,
            "lomo_external_pull_sweep_minus_X_mm":180,"lomo_rib_each_side_mm":gap}


def graflok(add):
    add = left_entry(add)
    def part(label,shape,color):
        add("L_Graflok_"+label,shape,BUY,color)

    base = rear+3.6
    bevel_start = right-34
    wall = right-6
    outline = [(left,base),(bevel_start,base),(wall,base+7),(wall,lomo_seat),(left,lomo_seat)]
    case = cq.Workplane("XY",origin=(0,0,low)).polyline(outline).close().extrude(lomo.height).val()
    case = bevel(rounded(case,"|Z",3),"not |Z",1.85)
    shoulder = lomo_seat-lomo.slot_setback
    for side,level in [(-1,low),(1,high)]:
        edges = sorted([level-side*lomo.slot_depth,level+side])
        case = case.cut(block(-lomo.slot_span/2,lomo.slot_span/2,shoulder-lomo.slot_width,shoulder,*edges))
    opening = film_opening()
    slot = cq.Workplane("XY",origin=(-14,base+15,high-5)).slot2D(112,4.2).extrude(6).val()
    case = case.cut(opening,slot)
    part("case",case,"slide")
    part("rib",register_rib(),"slide")
    part("exit",cq.Workplane("XY",origin=(-14,base+15,high-5)).slot2D(111.9,4.1).extrude(.4).val(),"notch")
    door = rounded(block(left+3,bevel_start-1,rear,base,low+3,high-3),"|Y",3)
    door = rounded(door,"<Y",1.25)
    panel = rounded(block(left+6,bevel_start-4,rear-.5,rear+.55,low+6,high-6),"|Y",1.5)
    inset = rounded(block(left+6.4,bevel_start-4.4,rear+.16,rear+.55,low+6.4,high-6.4),"|Y",1.1)
    latch = rounded(block(-31,-2,rear-1,base+1,high-28,high-10),"|Y",1.6)
    windows = [axial(xpos,zpos,rear-1,base+1,radius) for xpos,zpos,radius in
               [(28,high-21,4.7),(48,low+28,2.9)]]
    door = door.cut(panel,latch,*windows)
    part("door",door,"ebony")
    part("door_panel",inset.cut(latch,*windows),"graphite")
    part("catch_well",rounded(block(-30.9,-2.1,base-1,base,high-27.9,high-10.1),"|Y",1.5),"notch")
    part("catch",bevel(block(-30,-3,rear+.48,base-1,high-25,high-21),"<Y",.55),"hardware")
    part("counter_ring",axial(28,high-21,rear+.35,base,4.6).cut(axial(28,high-21,rear,base+1,3.2)),"notch")
    part("counter",axial(28,high-21,rear+.83,base,3.2),"coating")
    part("indicator",axial(48,low+28,rear+.8,base,2.85),"notch")
    part("pull",bevel(rounded(block(wall,right,shoulder+2,lomo_seat-1,low+17,high-17),"|Y",1.5),">Y",.55),"ebony")
    deck = rounded(block(wall,wall+2,base+11,shoulder+1,low+6,high-6),"|X",2)
    deck = bevel(deck,">X",.55)
    for sign in [-1,1]:
        limits = sorted([sign*15,sign*52])
        pad = rounded(block(wall+2,wall+2.26,base+13,shoulder-1,*limits),"|X",1.1)
        part(f"pad_{sign}",pad,"ebony")
    key_y = (base+12+shoulder)/2
    def key(start,length,offset,station,width):
        return (cq.Workplane("YZ",origin=(start,key_y+offset,station))
                .slot2D(length,9).extrude(width).val())
    for station in [-6.5,6.5]:
        deck = deck.cut(key(wall-.1,17,0,station,3))
    part("controls",deck,"graphite")
    part("power_flag",key(wall,17,0,-6.5,.45),"switch")
    part("power",bevel(key(wall+.45,12,-2.4,-6.5,1.9),">X",.42),"ebony")
    button = key(wall,16.6,0,6.5,1.75)
    arrow = (cq.Workplane("YZ",origin=(wall+1.4,key_y,6.5)).polyline([(-3,-1.5),(3,-1.5),(0,2)])
             .close().extrude(.6).val())
    part("eject",button.cut(arrow),"ebony")
    part("power_dot",cross(key_y-2.4,-6.5,wall+2.35,wall+2.46,1.22),"hardware")
