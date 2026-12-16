import cadquery as cq
from body import BUY, axial, block, bevel, rounded, slotted_head, left_entry
from mechanism import back

front = back.film_depth
mid = front-back.holder_thickness/2
right = back.holder_left+back.holder_length
exit_x = right-back.pull_length
slide_y = front-back.slide_inset
half = back.holder_width/2


def reverse(shape):
    return shape.mirror("XZ",(0,mid,0))


def panel(left_edge,right_edge,low,high,height,radius):
    return rounded(block(left_edge,right_edge,low,high,-height,height),"|Y",radius)


def toyo_holder(add):
    add = left_entry(add)
    chassis = panel(back.holder_left,exit_x,mid,front,half,1.6)
    gate = block(-back.frame_width/2,back.frame_width/2,mid-1,front+1,-back.frame_height/2,back.frame_height/2)
    chamber = block(-64,64,mid-1,.15,-50.5,50.5)
    track = block(-65,exit_x+1,slide_y-back.slide_thickness/2-.15,slide_y+back.slide_thickness/2+.15,-51.4,51.4)
    chassis = chassis.cut(gate,chamber,track)
    lip = [edge for edge in chassis.Edges() if abs(edge.Center().y-front)<.001
           and abs(edge.Center().x)<=back.frame_width/2+.01 and abs(edge.Center().z)<=back.frame_height/2+.01]
    chassis = chassis.chamfer(.65,None,lip)
    rib = panel(back.rib_x-back.rib_width/2,back.rib_x+back.rib_width/2,front,front+back.rib_height,58.5,1)
    chassis = chassis.fuse(bevel(rib,">Y",.42))
    pieces = []

    def part(name,shape,color):
        pieces.append((name,shape,color))

    flap_x = back.holder_left+1
    chassis = chassis.cut(panel(flap_x,-66,front-.85,front+1,58,.9))
    flap = panel(flap_x+.2,-66.2,front-.85,front-.04,57.8,.8)
    grooves = [block(flap_x+1+index*1.5,flap_x+1.6+index*1.5,front-.34,front+1,-53,53) for index in range(5)]
    part("load_flap",flap.cut(*grooves),"slide")
    chassis = chassis.cut(panel(74,exit_x-2,front-.55,front+1,43,1.2))
    part("label",panel(74.25,exit_x-2.25,front-.55,front-.15,42.75,1),"label")
    for side in [-1,1]:
        suffix = "top" if side==1 else "bottom"
        zpos = side*55
        flutes = [block(-54,54,front-.35,front+1,zpos+offset,zpos+offset+.65)
                  for offset in [-1.8,-.3,1.2]]
        chassis = chassis.cut(*flutes)
        fastener = axial(78,zpos,front-.9,front+1,2.1)
        chassis = chassis.cut(fastener)
        screw = slotted_head(1.9,.85,2.8,.52,.45).rotate((0,0,0),(1,0,0),-90)
        part("stud_"+suffix,screw.translate((78,front-.9,zpos)),"hardware")
        tab = cq.Workplane("XZ",origin=(86,front,zpos)).slot2D(8,2.4,90).extrude(.85).val()
        recess = cq.Workplane("XZ",origin=(86,front+1,zpos)).slot2D(8.4,2.8,90).extrude(1.85).val()
        chassis = chassis.cut(recess)
        part("lock_"+suffix,tab,"metal")
    part("film",block(-back.film_width/2,back.film_width/2,-back.sheet,0,
                      -back.film_height/2,back.film_height/2),"emulsion")
    part("bed",block(-63.75,63.75,mid+back.septum/2,-back.sheet,-50.4,50.4),"ebony")
    part("slide_blade",panel(-64.5,exit_x+.5,slide_y-back.slide_thickness/2,
                            slide_y+back.slide_thickness/2,51,1.8),"slide")
    pull = bevel(panel(exit_x+.5,right,slide_y-1.75,slide_y+1.75,52,2),"not |Y",.38)
    ribs = [block(right-1.5-index*1.5,right-.85-index*1.5,slide_y+1.32,slide_y+2,-48,48)
            for index in range(4)]
    grooves = [axial(exit_x+3.4,station,slide_y+1.15,slide_y+2,1.05) for station in range(32,48,3)]
    pull = pull.cut(*ribs,*grooves,block(exit_x+1.8,exit_x+5,slide_y+1.4,slide_y+2,-45,25))
    part("slide_pull",pull,"metal")
    part("slide_index",block(exit_x+1.9,exit_x+4.9,slide_y+1.4,slide_y+1.75,-44.9,24.9),"label")
    add("B_Toyo_frame",chassis.fuse(reverse(chassis)).clean(),BUY,"ebony")
    add("B_Toyo_septum",block(-64,64,mid-back.septum/2,mid+back.septum/2,-50.5,50.5),BUY,"metal")
    for name,shape,color in pieces:
        add("B_Toyo_A_"+name,shape,BUY,color)
        add("B_Toyo_B_"+name,reverse(shape),BUY,"ebony" if name=="slide_index" else color)


def slide_view(parts,travel,side="A"):
    return {name:(shape.translate((-travel,0,0)) if name.startswith("B_Toyo_"+side+"_slide") else shape,kind,color)
            for name,(shape,kind,color) in parts.items() if name.startswith("B_Toyo_")}


def slide_check(parts):
    for side in ["A","B"]:
        prefix = "B_Toyo_"+side+"_slide"
        moving = [shape for name,(shape,_,_) in parts.items() if name.startswith(prefix)]
        assert parts[prefix+"_pull"][0].BoundingBox().xmax < -exit_x
        travel = exit_x+1+max(shape.BoundingBox().xmax for shape in moving)
        for shape in moving:
            box = shape.BoundingBox()
            path = block(box.xmin-travel,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax)
            for name,(fixed,_,_) in parts.items():
                if not name.startswith(prefix) and fixed.BoundingBox().ymin<box.ymax and fixed.BoundingBox().ymax>box.ymin:
                    assert abs(path.intersect(fixed).Volume())<1e-6,name
    return {"dark_slide_withdrawal_each_mm":travel,"dark_slides_swept_clear":2,"holder_and_slide_direction":"-X"}
