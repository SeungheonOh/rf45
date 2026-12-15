import math
import cadquery as cq
from mechanism import CFG, back, mount, neck_y, flange_y, lens, drive, travel, ray_radius, head_shift, lomo, lomo_seat

grip = CFG.grip

PRINT = "print"
METAL = "metal"
BUY = "reference"
COLORS = {"body":"#486683", "ivory":"#F1E3C7", "rail":"#68808C", "metal":"#ABB9C4",
          "pickup":"#C48149", "cam":"#BC703C", "arm":"#E6B772", "sleeve":"#596C76",
          "lens":"#303E49", "glass":"#4F9DA9", "film":"#697988", "hardware":"#8093A4",
          "seal":"#273439", "trim":"#E4B260", "mirror":"#95E1EE", "spring":"#CA904B",
          "coating":"#174153", "saddle":"#C2CFD6", "handle":"#845034", "ferrule":"#AE7744"}


def block(xmin, xmax, ymin, ymax, zmin, zmax):
    assert xmin < xmax and ymin < ymax and zmin < zmax
    return cq.Solid.makeBox(xmax-xmin, ymax-ymin, zmax-zmin, (xmin, ymin, zmin))


def pin(center, low, high, radius):
    return cq.Solid.makeCylinder(float(radius), high-low, (float(center.real), float(center.imag), low))


def axial(xpos, zpos, low, high, radius):
    return cq.Solid.makeCylinder(radius, high-low, (xpos,low,zpos),(0,1,0))


def cross(ypos, zpos, low, high, radius):
    return cq.Solid.makeCylinder(radius, high-low, (low,ypos,zpos),(1,0,0))


def ring(center, low, high, outside, inside):
    return pin(center,low,high,outside).cut(pin(center,low-1,high+1,inside))


def sleeve(low, high, outside, inside):
    return axial(0,0,low,high,outside).cut(axial(0,0,low-1,high+1,inside))


def taper(start, end, first, last):
    sections = [cq.Workplane("XZ", origin=(0,station,0)).rect(width,height).val()
                for station,(width,height) in [(start,first),(end,last)]]
    return cq.Solid.makeLoft(sections, ruled=True)


def bolt_sites():
    for index in range(4):
        angle = math.radians(mount.clock_deg + 90*index)
        yield mount.bolt_PCD/2 * math.cos(angle), mount.bolt_PCD/2 * math.sin(angle)


def bolts(shape, low, high, diameter):
    return shape.cut(*[axial(xpos,zpos,low,high,diameter/2) for xpos,zpos in bolt_sites()])


def wall_sites():
    return [-40-6j,23-6j,-32+20j,25+10j]


def rounded(shape, direction, radius):
    return cq.Workplane(obj=shape).edges(direction).fillet(radius).val()


def vertical_holes(shape, centers, bottom, top, radius):
    return shape.cut(*[pin(center,bottom,top,radius) for center in centers])


def bell(rear_end):
    sections = []
    for fraction,width,height,radius in [
            (0,151,124,18),(.06,145,121,20),(.23,130,111,26),
            (.55,108,98,36),(.86,95.5,94,44), (1,94,93,46)]:
        station = rear_end + fraction*(neck_y-rear_end)
        section = cq.Workplane("XZ",origin=(0,station,0)).rect(width,height).val()
        sections.append(section.fillet2D(radius,section.Vertices()))
    return cq.Solid.makeLoft(sections)


def chamber(depth,receiver):
    rail = back.rail_gap/2
    rear_end = depth+8
    base = rounded(block(back.left_edge,83,depth,rear_end,-68,68),"|Y",8)
    body = rounded(base,">Y",2.4).fuse(bell(rear_end))
    start = depth-1
    end = neck_y+1
    entry_radius = ray_radius(depth,travel)+1.0
    slope = (mount.throat/2-entry_radius)/(neck_y-depth)
    assert (mount.bolt_PCD-mount.insert_pilot-mount.throat)/2+slope*mount.insert_depth > 1
    engagement = mount.bolt_length-mount.flange_thickness-mount.strap-grip.arm_thickness
    assert 3 <= engagement < mount.insert_depth
    cone = cq.Solid.makeCone(entry_radius-slope,mount.throat/2+slope,end-start,(0,start,0),(0,1,0))
    start_dims = (back.frame_width+4,back.frame_height+4)
    aperture = taper(start,end,start_dims,(69,69)).intersect(cone)
    body = body.cut(aperture, block(receiver.rib_x-receiver.groove_width/2,receiver.rib_x+receiver.groove_width/2,
                                     depth-1,depth+receiver.groove_depth,-rail,rail))
    seal = block(-65.5,65.5,depth-1,depth+1.1,-53,53).cut(block(-63,63,depth-2,depth+2,-50.5,50.5))
    body = body.cut(seal, sleeve(neck_y-.8,neck_y+1,35.3,33.9))
    return bolts(body,neck_y-mount.insert_depth,neck_y+1,mount.insert_pilot)


def lightbox(add):
    depth = back.film_depth
    rear = depth - back.holder_thickness
    rail = back.rail_gap/2
    clamp = rear - 2
    body = chamber(depth,back)
    for side in [-1,1]:
        zlow, zhigh = sorted((side*rail,side*68))
        body = body.fuse(rounded(block(-75,67,clamp,depth,zlow,zhigh),"|Z",2.5))
    for xpos in [-55,55]:
        bridge = rounded(block(xpos-6,xpos+6,clamp-5,clamp,-67.5,67.5),"|Y",3)
        for side in [-1,1]:
            zpos = side*(rail+68)/2
            body = body.cut(axial(xpos,zpos,clamp-1,clamp+5,2.1))
            bridge = bridge.cut(axial(xpos,zpos,clamp-6,clamp+1,1.7))
            pad_low,pad_high = sorted((side*39,side*56))
            add("B_pad_%d_%d"%(xpos,side),block(xpos-5,xpos+5,clamp,rear,pad_low,pad_high),BUY,"seal")
        add("B_clamp_%d"%xpos,bridge,PRINT,"rail")
    add("B_dark_chamber",body.clean(),PRINT,"ivory")
    dummy = block(back.holder_left,back.holder_left+back.holder_length,rear,depth,
                  -back.holder_width/2,back.holder_width/2)
    dummy = dummy.cut(block(-back.frame_width/2,back.frame_width/2,0,depth+1,
                            -back.frame_height/2,back.frame_height/2))
    add("B_Toyo_envelope",dummy,BUY,"film")


def instant_back(add):
    body = chamber(lomo_seat,lomo)
    shoulder = lomo_seat-lomo.slot_setback
    left = lomo.outer_center_x-lomo.width/2
    bottom = lomo.outer_center_z-lomo.height/2
    envelope = rounded(block(left,left+lomo.width,lomo_seat-lomo.depth,lomo_seat,bottom,bottom+lomo.height),"|Y",5)
    opening = taper(0,lomo_seat+1,(lomo.frame_width,lomo.frame_height),(120,94))
    envelope = envelope.cut(opening)
    for side in [-1,1]:
        edge = lomo.height/2+side*lomo.outer_center_z
        assert 59 <= edge <= 61
        groove_z = sorted([side*(edge-lomo.slot_depth),side*(edge+1)])
        envelope = envelope.cut(block(-52,52,shoulder-lomo.slot_width,shoulder,*groove_z))
        foot_z = sorted([side*(edge+.6),side*68])
        foot = block(-38,38,shoulder,lomo_seat,*foot_z)
        body = body.fuse(foot)
        lip_z = sorted([side*(edge-lomo.slot_depth+.7),side*67.5])
        keeper = rounded(block(-37,37,shoulder-1.5,shoulder,*lip_z),"|Y",1.75)
        for xpos in [-30,30]:
            body = body.cut(axial(xpos,64.3*side,shoulder-1,shoulder+5.5,2.1))
            keeper = keeper.cut(axial(xpos,64.3*side,shoulder-2,shoulder+1,1.7))
        add("L_keeper_%d"%side,keeper,METAL,"saddle")
    add("L_short_chamber",body.clean(),PRINT,"ivory")
    add("L_Graflok_envelope",envelope,BUY,"film")


def front(add, ext):
    face = lens.register+ext
    plate = face-mount.plate
    front = flange_y+mount.flange_thickness
    flange = bolts(sleeve(flange_y,front,mount.flange_OD/2,mount.flange_ID/2),flange_y-1,front+1,mount.clearance_hole)
    add("A_M65_flange",flange,BUY,"metal")
    shoulder = front + mount.base_land_height
    base = sleeve(front,shoulder,mount.base_land_OD/2,mount.fixed_ID/2)
    teeth = []
    for index in range(360):
        radius = mount.fixed_OD/2 - (.5 if index%3==1 else 0)
        teeth.append((radius*math.cos(math.radians(index)),radius*math.sin(math.radians(index))))
    knurl = cq.Workplane("XZ",origin=(0,front+mount.collapsed-2,0)).polyline(teeth).close().extrude(mount.collapsed-5-mount.base_land_height).val()
    barrel = sleeve(shoulder,front+mount.collapsed,mount.fixed_OD/2-.6,mount.fixed_ID/2).fuse(knurl)
    cavity = axial(0,0,front+1,front+mount.collapsed+1,mount.moving_OD/2+.25)
    add("A_fixed_helicoid",base.fuse(barrel).cut(cavity).clean(),BUY,"lens")
    seat = front+grip.arm_thickness
    for index,(xpos,zpos) in enumerate(bolt_sites()):
        screw = axial(xpos,zpos,seat-mount.bolt_length,seat,2).fuse(axial(xpos,zpos,seat,seat+mount.head_height,mount.head_OD/2))
        add("A_bolt_%d"%index,screw,BUY,"hardware")
    add("A_translating_sleeve",sleeve(plate-16,plate,mount.moving_OD/2,mount.moving_ID/2),BUY,"sleeve")
    add("A_rear_cell",axial(0,0,face-lens.rear_projection,face-6,lens.rear_cell_diameter/2),BUY,"lens")
    add("A_shutter_stem",axial(0,0,face-6,face,16.25),BUY,"metal")
    add("A_shutter",axial(0,0,face,face+21,32),BUY,"sleeve")
    end = face+lens.front_projection
    front_cell = axial(0,0,face+21,end,lens.front_diameter/2)
    front_cell = front_cell.cut(axial(0,0,end-4,end+1,27),axial(0,0,end-1.5,end+1,33),
                                sleeve(end-10,end-8.5,lens.front_diameter/2+1,34))
    add("A_front_cell",front_cell,BUY,"lens")
    add("A_front_glass",axial(0,0,end-4,end-2.5,26.9),BUY,"coating")
    add("A_filter_rim",sleeve(end-1.5,end-.5,32.7,31.9),BUY,"trim")
    left = drive.tab_x+head_shift.real-drive.tab_width/2
    right = drive.tab_x+drive.tab_width/2
    right += head_shift.real
    upright = rounded(block(left,right,plate,face,25,72.9),"|Y",1.75)
    board = axial(0,0,plate,face,35).fuse(upright).clean()
    roots = [edge for edge in board.Edges() if 33<edge.Center().z<36 and abs(edge.Length()-mount.plate)<.01]
    board = board.fillet(5,roots)
    board = board.cut(axial(0,0,plate-1,face+1,mount.copal_bore/2))
    board = board.fuse(sleeve(plate-mount.skirt_height,plate,mount.moving_ID/2,mount.skirt_ID/2))
    nose = drive.input_y+drive.roller+head_shift.imag+ext
    runner = rounded(block(left,right,nose,plate,68.8,72.9),"|Y",.6)
    for xpos in [left+2.1,right-2.1]:
        board = board.cut(axial(xpos,70.85,plate-1,face+1,1.1))
        runner = runner.cut(axial(xpos,70.85,plate-7,plate+1,.825))
    add("A_pickup_lensboard",board.clean(),METAL,"sleeve")
    add("A_pushrod",runner.clean(),METAL,"metal")


def sheet_bend(tangent_y,tangent_z,inner,thickness,xmin,xmax,side=1):
    outer = inner+thickness
    tube = cross(tangent_y,tangent_z,xmin,xmax,outer).cut(
        cross(tangent_y,tangent_z,xmin-1,xmax+1,inner))
    bottom,top = sorted((tangent_z,tangent_z+side*outer))
    return tube.intersect(block(xmin,xmax,tangent_y,tangent_y+outer,bottom,top))


def shelf_return(tangent_x,inner):
    outer = inner+mount.strap
    center_z = 69-inner
    curve = axial(tangent_x,center_z,14.5,22,outer).cut(axial(tangent_x,center_z,14,23,inner))
    curve = curve.intersect(block(tangent_x,tangent_x+outer,14.5,22,center_z,center_z+outer))
    skirt = block(tangent_x+inner,tangent_x+outer,14.5,22,62,center_z)
    skirt = cq.Workplane(obj=skirt).edges("|X and <Z").fillet(2).val()
    return curve.fuse(skirt)


def bracket(add):
    thick = mount.strap
    radius = mount.bend_radius
    bend_y,bend_z = neck_y-radius,69-radius
    sweep = sheet_bend(bend_y,bend_z,radius,thick,-46,46)
    tangent_x = 46*math.cos(math.pi/8)
    tangent_z = 46*math.sin(math.pi/8)
    web = (cq.Workplane("XZ",origin=(0,flange_y,0)).moveTo(-46,bend_z).lineTo(-46,52)
           .bezier([(-46,39),(-36,33),(-tangent_x,tangent_z)],includeCurrent=True)
           .threePointArc((0,-46),(tangent_x,tangent_z))
           .bezier([(36,33),(46,39),(46,52)],includeCurrent=True)
           .lineTo(46,bend_z).close().extrude(thick).val())
    shelf = block(-46,46,head_shift.imag-12,bend_y,69,69+thick)
    shelf = cq.Workplane(obj=shelf).edges("|Z and <Y").fillet(7).val()
    fold = 46-mount.stiffener_radius-thick
    returned = shelf_return(fold,mount.stiffener_radius)
    relief = block(fold,47,13,23.5,68,72)
    shelf = shelf.cut(relief,relief.mirror("YZ")).fuse(returned,returned.mirror("YZ"))
    metal = web.fuse(sweep,shelf).clean()
    metal = metal.cut(axial(0,0,neck_y-1,flange_y+1,33.25))
    metal = bolts(metal,neck_y-1,flange_y+1,mount.clearance_hole)
    center_x = drive.tab_x+head_shift.real
    slot = block(center_x-6,center_x+6,head_shift.imag+6,flange_y+1,66,80)
    slot = rounded(slot,"|Z and <Y",3)
    holes = [site+head_shift for site in wall_sites()]
    metal = vertical_holes(metal.cut(slot),holes,68,74,1.35)
    for center in holes:
        metal = metal.cut(cq.Solid.makeCone(2.55,1.35,1.2,(center.real,center.imag,69)))
    add("C_saddle",metal.clean(),METAL,"saddle")


def handgrip(add):
    center = complex(grip.center_x,grip.center_y)
    half = grip.length/2
    thick = grip.arm_thickness
    front = flange_y+mount.flange_thickness
    inside = front+thick
    tangent = inside+grip.bend_radius
    edge = half-grip.bend_radius
    left = center.real-grip.seat_radius
    right = center.real+grip.seat_radius
    inner = 35.7/math.sqrt(2)
    outer = 45/math.sqrt(2)
    neck = (cq.Workplane("XZ",origin=(0,inside,0))
            .moveTo(-inner,inner).threePointArc((-outer,inner),(-outer,outer))
            .threePointArc((-17.220754,41.574579),(0,45))
            .bezier([(34,45),(47,32),(68,39)],includeCurrent=True)
            .bezier([(81,43.33),(83,edge),(left,edge)],includeCurrent=True)
            .lineTo(right,edge).bezier([(right,30),(104,38),(69,26)],includeCurrent=True)
            .bezier([(41,16.4),(35,15.48),(inner,inner)],includeCurrent=True)
            .threePointArc((0,35.7),(-inner,inner)).close().extrude(thick).val())
    neck = bolts(neck,front-1,inside+1,mount.clearance_hole)
    curve = sheet_bend(-tangent,edge,grip.bend_radius,thick,left,right).mirror("XZ")
    end = (cq.Workplane("XY",origin=(0,0,half)).moveTo(left,tangent).lineTo(right,tangent)
           .lineTo(right,center.imag).threePointArc((center.real,center.imag+grip.seat_radius),(left,center.imag))
           .close().extrude(thick).val().cut(pin(center,half-1,half+thick+1,3.3)))
    arm = neck.fuse(curve,end).clean()
    radius = grip.diameter/2
    wood = rounded(pin(center,-half+2,half-2,radius),"not |Z",1.6)
    collar = ring(center,half-2,half,radius-.2,3.3)
    screw = pin(center,half-13,half+thick,3).fuse(rounded(pin(center,half+thick,half+thick+3,5.3),">Z",1.3))
    socket = cq.Workplane("XY",origin=(center.real,center.imag,half+thick+3)).polygon(6,4.62).extrude(-1.8).val()
    screw = screw.cut(socket)
    for name,flip in [("upper",False),("lower",True)]:
        for label,part,kind,color in [("arm",arm,METAL,"saddle"),("ring",collar,METAL,"ferrule"),("screw",screw,BUY,"hardware")]:
            add("D_"+name+"_"+label,part.mirror("XY") if flip else part,kind,color)
        sign = -1 if flip else 1
        wood = wood.cut(pin(center,*sorted([sign*(half-15),sign*half]),3))
        for offset in [6,9]:
            level = sign*(half-offset)
            wood = wood.cut(cq.Solid.makeTorus(radius,.68,(center.real,center.imag,level)))
    add("D_cylindrical_grip",wood,PRINT,"handle")
