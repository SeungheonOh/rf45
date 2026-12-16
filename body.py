import math
from dataclasses import dataclass
from types import SimpleNamespace
import cadquery as cq
import fasteners
import heatsets as heat
from nikkor import nikkor
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
from mechanism import CFG, back, mount, neck_y, flange_y, lens, drive, travel, ray_radius, head_shift, lomo, lomo_seat

grip = CFG.grip


@dataclass(frozen=True)
class MountLayout:
    pattern: SimpleNamespace
    box_front: float
    grip_rear: float
    grip_inner: float
    twist_start: float
    grip_axis: float
    baffle: SimpleNamespace | None = None
    outer: SimpleNamespace | None = None
    retention: SimpleNamespace | None = None

    @property
    def insert_face(self):
        return self.box_front-(self.baffle.rim_thickness if self.baffle else 0)

    @property
    def receiver_face(self):
        return self.box_front if self.outer else self.insert_face

    def receiver_sites(self):
        if not self.outer:
            return tuple(bolt_sites(self.pattern))
        offset = self.outer.half_span
        rise = math.sqrt((self.outer.bolt_PCD/2)**2-offset**2)
        return ((offset,rise),(-offset,rise),(-offset,-rise),(offset,-rise))

    @property
    def fork_front(self):
        return self.box_front+mount.strap

    @property
    def grip_face(self):
        return self.grip_rear+grip.arm_thickness

    @property
    def forming_axis(self):
        return self.grip_rear+self.grip_face-self.grip_axis


front_land = flange_y+mount.flange_thickness
reference = MountLayout(mount,neck_y,front_land,mount.base_land_OD/2+grip.land_clearance,
                        grip.twist_start,2*front_land+grip.arm_thickness-grip.center_y)

PRINT = "print"
CUT = "cut"
METAL = "metal"
WOOD = "wood"
BUY = "reference"
COLORS = {"body":"#486683", "ivory":"#F1E3C7", "rail":"#68808C", "metal":"#ABB9C4",
          "ebony":"#272F37","slide":"#3A4651","label":"#ECE9DA","emulsion":"#728D8D",
          "graphite":"#424D55","notch":"#17212A","switch":"#DE4638",
          "pickup":"#C48149", "cam":"#BC703C", "arm":"#E6B772", "sleeve":"#596C76",
          "lens":"#303E49", "glass":"#4F9DA9", "film":"#697988", "hardware":"#8093A4",
          "seal":"#273439", "trim":"#E4B260", "mirror":"#95E1EE", "spring":"#CA904B",
          "coating":"#174153", "saddle":"#C2CFD6", "handle":"#845034", "brass":"#D6AD6A"}


def block(xmin, xmax, ymin, ymax, zmin, zmax):
    assert xmin < xmax and ymin < ymax and zmin < zmax
    return cq.Solid.makeBox(xmax-xmin, ymax-ymin, zmax-zmin, (xmin, ymin, zmin))


def turn_back(solid):
    return solid.rotate((0,0,0),(0,1,0),180)


def left_entry(add):
    def placed(name,solid,kind,color):
        add(name,turn_back(solid),kind,color)
    return placed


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


def bolt_sites(pattern=mount):
    for index in range(4):
        angle = math.radians(pattern.clock_deg + 90*index)
        yield pattern.bolt_PCD/2 * math.cos(angle), pattern.bolt_PCD/2 * math.sin(angle)


def bolts(shape, low, high, diameter,pattern=mount):
    return shape.cut(*[axial(xpos,zpos,low,high,diameter/2) for xpos,zpos in bolt_sites(pattern)])


def wall_sites():
    return [-76-7j,-68+3j,39-6j,53-8j]


def rounded(shape, direction, radius):
    return cq.Workplane(obj=shape).edges(direction).fillet(radius).val()


def bevel(shape, direction, depth):
    return cq.Workplane(obj=shape).edges(direction).chamfer(depth).val()





def slotted_head(radius,height,length,width,depth):
    head = bevel(pin(0,0,height,radius),">Z",min(.35,height*.22))
    pocket = cq.Workplane("XY",origin=(0,0,height-depth)).slot2D(length,width).extrude(depth+1).val()
    return head.cut(pocket)


def vertical_holes(shape, centers, bottom, top, radius):
    return shape.cut(*[pin(center,bottom,top,radius) for center in centers])


def array(kind,values):
    result = kind(1,len(values))
    for index,value in enumerate(values,1):
        result.SetValue(index,value)
    return result


def shoulder_outline(inset=0):
    width = -back.left_edge-inset
    height = 68-inset
    radius = back.corner_radius-inset
    assert radius>0
    corner = complex(width-radius,height-radius)
    diagonal = radius/math.sqrt(2)
    tangent = radius*math.tan(math.pi/8)
    leading = [complex(width,corner.imag*fraction) for fraction in [0,.17,.34,.51,.68,.85,1]]
    arc = [complex(width,corner.imag+tangent),corner+(1+1j)*diagonal,complex(corner.real+tangent,height)]
    trailing = [complex(corner.real*fraction,height) for fraction in [1,.85,.68,.51,.34,.17]]
    quadrant = leading+arc+trailing
    half = quadrant+[height*1j]+[-point.conjugate() for point in quadrant[:0:-1]]
    return [-point for point in half[len(quadrant):]]+half+[-point for point in half[:len(quadrant)]]


def taper_stations():
    knots = [0.,*back.taper_knots,1.]
    assert len(knots)==8 and all(start<end for start,end in zip(knots,knots[1:]))
    expanded = [0.]*3+knots+[1.]*3
    fraction = [sum(expanded[index+1:index+4])/3 for index in range(len(expanded)-4)]
    blend = [0.]
    for index in range(1,len(fraction)):
        rise = expanded[index+3]-expanded[index] if 4<=index<=6 else 0.
        blend.append(blend[-1]+rise)
    return knots,[(station,value/blend[-1]) for station,value in zip(fraction,blend)]


def bell(depth,inset=0,layout=reference):
    outline = shoulder_outline(inset)
    count = len(outline)
    knots,stations = taper_stations()
    poles = TColgp_Array2OfPnt(1,count,1,len(stations))
    land = layout.outer.land_radius if layout.outer else 46.5
    radius = (land-inset)*3/(2+math.cos(math.tau/count))
    for index,rear in enumerate(outline):
        front = radius*complex(math.sin(index*math.tau/count),-math.cos(index*math.tau/count))
        for row,(fraction,blend) in enumerate(stations,1):
            coord = rear+(front-rear)*blend
            poles.SetValue(index+1,row,gp_Pnt(coord.real,depth+(layout.box_front-depth)*fraction,coord.imag))
    surface = Geom_BSplineSurface(
        poles,array(TColStd_Array1OfReal,range(count+1)),array(TColStd_Array1OfReal,knots),
        array(TColStd_Array1OfInteger,[1]*(count+1)),array(TColStd_Array1OfInteger,[4,*([1]*len(back.taper_knots)),4]),
        3,3,True,False)
    skin = cq.Face(BRepBuilderAPI_MakeFace(surface,1e-7).Face())
    ends = [cq.Face.makeFromWires(cq.Wire.assembleEdges([edge])) for edge in skin.Edges()
            if edge.IsClosed()]
    assert len(ends)==2
    return cq.Solid.makeSolid(cq.Shell.makeShell([skin,*ends]))


def flange_bosses(layout=reference):
    reach = mount.boss_depth
    return [cq.Solid.makeCone(mount.boss_tip,mount.boss_tip+reach*mount.boss_slope,reach,
                              (xpos,layout.insert_face-reach,zpos),(0,1,0)) for xpos,zpos in bolt_sites(layout.pattern)]


def rolled_bosses(layout):
    roll = layout.pattern.collar.boss_roll
    slope = mount.boss_slope
    rim = mount.boss_tip+mount.boss_depth*slope
    profile = (cq.Workplane("XY").moveTo(0,-mount.boss_depth).lineTo(mount.boss_tip,-mount.boss_depth)
               .lineTo(rim-1.8*slope,-1.8)
               .bezier([(rim-1.2*slope,-1.2),(rim,-.6),(rim,0)],includeCurrent=True)
               .radiusArc((rim-roll,roll),-roll).lineTo(0,roll).close()
               .revolve(360,(0,0,0),(0,1,0)).val())
    return [profile.translate((xpos,layout.insert_face,zpos)) for xpos,zpos in bolt_sites(layout.pattern)]


def seal_groove(layout):
    face = layout.box_front
    if not hasattr(layout.pattern,"seal_inner_axes"):
        return sleeve(face-.48,face+1,34.1,33.25)
    horizontal,vertical = layout.pattern.seal_inner_axes
    def oval(offset):
        return (cq.Workplane("XZ",origin=(0,face+1,0))
                .ellipse(horizontal+offset,vertical+offset).extrude(1.48).val())
    return oval(.85).cut(oval(0))


def raised_throat(body,aperture,layout):
    collar = layout.pattern.collar
    start = layout.insert_face
    study = layout.baffle
    if layout.retention:
        spec = layout.retention
        pocket = spec.rim_radius+study.pocket_clearance
        rear_radius = layout.outer.bolt_PCD/2-spec.support_radius-.5
        run = mount.boss_depth-study.rim_thickness
        assert spec.chamber_radius+1<spec.rim_radius<pocket<layout.outer.bolt_PCD/2-spec.support_radius
        assert 0<run and rear_radius>spec.chamber_radius
        length = start-aperture.BoundingBox().ymin
        slope = (rear_radius-spec.chamber_radius)/run
        open_bore = cq.Solid.makeCone(spec.chamber_radius,spec.chamber_radius+slope*length,
                                     length,(0,start,0),(0,-1,0))
        recess = axial(0,0,start,layout.box_front+1,pocket)
        return body.cut(aperture,open_bore,recess).clean()
    if study:
        body = body.cut(axial(0,0,start,layout.box_front+1,study.rim_radius+study.pocket_clearance))
        wall = axial(0,0,start,start+study.pilot_height,collar.outer_radius)
        slope = study.pilot_slope
        blend = study.throat_blend
        height = study.pilot_height
    else:
        step,tip = start+collar.ledge_height,start+collar.height
        wall = axial(0,0,start,step,collar.outer_radius).fuse(axial(0,0,step,tip,collar.tip_radius))
        slope = (mount.throat/2-collar.exit_radius)/collar.height
        blend = collar.throat_blend
        height = collar.height
    body = body.fuse(wall).clean()
    bore = cq.Solid.makeCone(mount.throat/2,mount.throat/2-(height+1)*slope,height+1,(0,start,0),(0,1,0))
    aperture = aperture.fuse(bore).clean()
    rim = [edge for edge in aperture.Edges() if edge.geomType()=="CIRCLE" and abs(edge.Center().y-start)<1e-5]
    assert len(rim)==1
    aperture = aperture.fillet(blend,rim)
    if not layout.outer:
        aperture = aperture.cut(*rolled_bosses(layout)).clean()
        shoulders = [edge for edge in aperture.Edges() if edge.geomType()=="BSPLINE" and
                     edge.Center().y>start+min(collar.boss_roll/2,height)]
        assert len(shoulders)==(8 if study else 4)
        aperture = aperture.fillet(collar.boss_blend,shoulders)
    body = body.cut(aperture)
    if study:
        lands = [side for side in body.Faces() if side.geomType()=="PLANE" and abs(side.Center().y-start-height)<1e-5]
        assert len(lands)==1 and len(lands[0].innerWires())==1
        body = body.fillet(study.pilot_roll,lands[0].innerWires()[0].Edges())
    return body


def rear_groove(depth,layout):
    if layout is reference:
        return block(-65.5,65.5,depth-1,depth+1.1,-53,53).cut(block(-63,63,depth-2,depth+2,-50.5,50.5))
    frame = layout.pattern.rear_frame
    def edge(offset):
        width,height = frame.center_x+offset,frame.center_z+offset
        return block(-width,width,depth-1,depth+frame.depth,-height,height)
    return edge(frame.groove_width/2).cut(edge(-frame.groove_width/2))


def chamber(depth,receiver,layout=reference):
    rail = back.rail_gap/2
    body = bell(depth,layout=layout)
    neck_y = layout.insert_face
    start = depth-1
    end = neck_y+1
    entry_radius = ray_radius(depth,travel)+1.0
    throat = layout.retention.mouth_radius+.5 if layout.retention else mount.throat/2
    slope = (throat-entry_radius)/(neck_y-depth)
    assert mount.boss_depth-heat.kit.M4.depth>1.2
    raised = hasattr(layout.pattern,"collar")
    extension = 0 if raised else 1
    cone = cq.Solid.makeCone(entry_radius-slope,throat+extension*slope,
                             neck_y+extension-start,(0,start,0),(0,1,0))
    start_dims = (back.frame_width+4,back.frame_height+4)
    aperture = cone.intersect(taper(start,end,start_dims,(69,69)))
    rib = block(receiver.rib_x-receiver.groove_width/2,receiver.rib_x+receiver.groove_width/2,
                depth-1,depth+receiver.groove_depth,-rail,rail)
    if raised:
        body = raised_throat(body,aperture,layout).cut(rib)
    else:
        body = body.cut(aperture.cut(*flange_bosses(layout)),rib)
    grooves = [rear_groove(depth,layout)]
    if not layout.baffle:
        grooves.append(seal_groove(layout))
    body = body.cut(*grooves)
    return body.cut(*[heat.pilot(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
                      for xpos,zpos in layout.receiver_sites()])


def chamber_inserts(add,prefix,layout):
    for index,(xpos,zpos) in enumerate(layout.receiver_sites()):
        insert = heat.installed(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
        add(f"{prefix}_flange_insert_{index}",insert,BUY,"brass")


def lightbox(add,layout=reference):
    add = left_entry(add)
    chamber_inserts(add,"B",layout)
    depth = back.film_depth
    rear = depth - back.holder_thickness
    rail = back.rail_gap/2
    frame_face = rear-1
    frame_rear = frame_face-3
    shoulder = frame_face+1.5
    head = frame_rear-back.spring_length
    body = chamber(depth,back,layout)
    datum = max((face for face in body.Faces() if face.geomType()=="PLANE"
                 and abs(face.Center().y-depth)<1e-4),key=lambda face:face.Area())
    guides = cq.Solid.extrudeLinear(datum.outerWire(),[],(0,shoulder-depth,0))
    channel = block(back.holder_left,-back.left_edge+1,shoulder-1,depth+1,-rail,rail)
    guides = guides.cut(channel)
    tips = [edge for edge in guides.Edges() if edge.Center().x>back.rib_x
            and abs(edge.Center().z) < rail+.01 and edge.BoundingBox().ylen>depth-shoulder-.01]
    assert len(tips)==2
    guides = guides.fillet(back.entry_radius,tips)
    guides = rounded(guides,"<Y",back.rear_roll)
    body = body.fuse(guides).clean()
    frame = rounded(block(-69,65,frame_rear,frame_face,-67.7,67.7),"|Y",4)
    window = rounded(block(-55,53,frame_rear-1,frame_face+1,-47,47),"|Y",7)
    frame = bevel(frame.cut(window),"<Y",.55)
    for side in [-1,1]:
        edge = side*60-2
        pull = rounded(block(edge-3.2,edge+3.2,frame_rear-6.5,frame_rear,-30,30),"|Y",3)
        pull = rounded(pull,"<Y",1.5)
        for station in [-3,0,3]:
            pull = pull.cut(cross(frame_rear-6.7,station,edge-4,edge+4,.62))
        add(f"B_pull_{side}",pull,METAL,"rail")
    outer = (back.spring_mean+back.spring_wire)/2
    inner = outer-back.spring_wire
    for xpos in [-55,55]:
        for side in [-1,1]:
            suffix = "%d_%d"%(xpos,side)
            zpos = side*(rail+68)/2
            site = (xpos,shoulder,zpos)
            body = body.cut(heat.pilot(heat.kit.M2,site,heat.rear,heat.guide_depth))
            frame = frame.cut(axial(xpos,zpos,frame_rear-1,frame_face+1,1.7))
            insert = heat.installed(heat.kit.M2,site,heat.rear)
            add("B_rail_insert_"+suffix,insert,BUY,"brass")
            add("B_guide_"+suffix,fasteners.along_y(fasteners.guide(),xpos,head,zpos),BUY,"metal")
            coil = axial(xpos,zpos,head,frame_rear,outer).cut(axial(xpos,zpos,head-1,frame_rear+1,inner))
            add("B_spring_"+suffix,coil,BUY,"spring")
            pad_low,pad_high = sorted((side*51,side*58))
            add("B_pad_"+suffix,block(xpos-7,xpos+7,frame_face,rear,pad_low,pad_high),BUY,"seal")
    add("B_pressure_frame",frame.clean(),METAL,"rail")
    add("B_dark_chamber",body.clean(),PRINT,"ivory")


def instant_back(add,layout=reference):
    add = left_entry(add)
    chamber_inserts(add,"L",layout)
    body = chamber(lomo_seat,lomo,layout)
    shoulder = lomo_seat-lomo.slot_setback
    for side in [-1,1]:
        lock = layout.baffle.lower_lock if layout.baffle and side==1 else None
        edge = lomo.height/2+side*lomo.outer_center_z
        assert 59 <= edge <= 61
        if lock:
            assert lock.length==lomo.slot_setback and lock.spacer_OD>lock.spacer_ID>3
        else:
            foot_z = sorted([side*(edge+.6),side*67.8])
            body = body.fuse(block(-38,38,shoulder,lomo_seat,*foot_z))
        lip_z = sorted([side*(edge-lomo.slot_depth+.7),side*67.5])
        keeper = bevel(rounded(block(-37,37,shoulder-1.5,shoulder,*lip_z),"|Y",1.75),"<Y",.24)
        for xpos in [-30,30]:
            site = (xpos,lomo_seat if lock else shoulder,64.3*side)
            if lock:
                boss = axial(xpos,site[2],lomo_seat,lomo_seat+heat.kit.M3.depth+1.5,3.6)
                boss = cq.Workplane(obj=boss).edges(">Y").fillet(.85).val()
                body = body.fuse(boss).clean()
                spacer = sleeve(shoulder,lomo_seat,lock.spacer_OD/2,lock.spacer_ID/2)
                add(f"L_lower_spacer_{xpos}",spacer.translate((xpos,0,site[2])),BUY,"metal")
            body = body.cut(heat.pilot(heat.kit.M3,site,heat.rear))
            keeper = keeper.cut(axial(xpos,64.3*side,shoulder-2,shoulder+1,1.7))
            insert = heat.installed(heat.kit.M3,site,heat.rear)
            add(f"L_lip_insert_{side}_{xpos}",insert,BUY,"brass")
            screw = fasteners.button(3,lock.screw if lock else 6)
            add(f"L_lip_screw_{side}_{xpos}",fasteners.along_y(screw,xpos,shoulder-1.5,64.3*side),BUY,"metal")
        add("L_keeper_%d"%side,keeper,METAL,"saddle")
    add("L_short_chamber",body.clean(),PRINT,"ivory")


def front(add, ext, adapter=None):
    plate = flange_y+mount.flange_thickness+mount.collapsed+ext
    face = plate+(mount.plate if adapter is None else adapter.stand_off)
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
    engagement = mount.bolt_length-(seat-reference.box_front)
    assert heat.kit.M4.length-.3 <= engagement <= heat.kit.M4.depth-.5
    for index,(xpos,zpos) in enumerate(bolt_sites()):
        add("A_bolt_%d"%index,fasteners.along_y(fasteners.flange(mount.bolt_length),xpos,seat,zpos,-1),BUY,"metal")
    add("A_translating_sleeve",sleeve(plate-16,plate,mount.moving_OD/2,mount.moving_ID/2),BUY,"sleeve")
    if adapter is not None:
        web = sleeve(face-adapter.web,face,adapter.outside/2,adapter.bore/2)
        skirt = sleeve(plate-adapter.skirt,face-adapter.web,mount.moving_ID/2,mount.skirt_ID/2)
        add("A_stock_Copal0_M65",web.fuse(skirt).clean(),BUY,"sleeve")
        nikkor(add,face,adapter.web)
        return
    nikkor(add,face)
    center = drive.tab_x+head_shift.real
    left = center-drive.tab_width/2
    right = center+drive.tab_width/2
    upright = rounded(block(left,right,plate,face,25,55.8),"|Y",3.5)
    board = axial(0,0,plate,face,35).fuse(upright).clean()
    roots = [edge for edge in board.Edges() if 33<edge.Center().z<36 and abs(edge.Length()-mount.plate)<.01]
    board = board.fillet(9,roots)
    board = board.cut(axial(0,0,plate-1,face+1,mount.copal_bore/2))
    board = board.fuse(sleeve(plate-mount.skirt_height,plate,mount.moving_ID/2,mount.skirt_ID/2))
    nose = drive.input_y+drive.roller+head_shift.imag+ext
    runner = curved_pickup(left,nose,plate)
    for station in [44,52]:
        bore = axial(center,station,plate-1,face+1,1.1)
        recess = cq.Solid.makeCone(1.1,2.15,1.05,(center,face-1.05,station),(0,1,0))
        board = board.cut(bore,recess)
        runner = runner.cut(axial(center,station,plate-drive.pickup_root-1,plate+1,.825))
        screw = fasteners.countersunk(2,6,2.15,mount.plate)
        add("A_pickup_screw_%d"%station,fasteners.along_y(screw,center,face,station,-1),BUY,"metal")
    add("A_pickup_lensboard",board.clean(),METAL,"sleeve")
    add("A_pushrod",runner.clean(),METAL,"metal")


def curved_pickup(left,nose,plate):
    radius = drive.pickup_radius
    knee = plate-radius
    top = 72.9
    base = top-radius
    underside = top-drive.pickup_thickness
    foot = plate-drive.pickup_root
    runner = (cq.Workplane("YZ",origin=(left,0,0))
              .moveTo(nose,top).lineTo(knee,top)
              .threePointArc((knee+radius/math.sqrt(2),base+radius/math.sqrt(2)),(plate,base))
              .lineTo(plate,40.5).lineTo(foot,40.5).lineTo(foot,base-3)
              .bezier([(foot,base+6),(knee+6,underside),(knee-3,underside)],includeCurrent=True)
              .lineTo(nose,underside).close().extrude(drive.tab_width).val())
    sides = [edge for edge in runner.Edges() if edge.Length()>30]
    return runner.fillet(1.1,sides)


def sheet_bend(tangent_y,tangent_z,inner,thickness,xmin,xmax,side=1):
    outer = inner+thickness
    tube = cross(tangent_y,tangent_z,xmin,xmax,outer).cut(
        cross(tangent_y,tangent_z,xmin-1,xmax+1,inner))
    bottom,top = sorted((tangent_z,tangent_z+side*outer))
    return tube.intersect(block(xmin,xmax,tangent_y,tangent_y+outer,bottom,top))


def fork_sections(layout=reference):
    thick = mount.strap
    neck_y,flange_y = layout.box_front,layout.fork_front
    bend_y,bend_z = neck_y-mount.bend_radius,69-mount.bend_radius
    inside = mount.fork_inner
    shift = mount.fork_offset
    back_edge = head_shift.imag-13
    assert bend_z>53 and inside>12
    drop = layout.outer.web_drop if layout.outer else 0
    web = (cq.Workplane("XZ",origin=(0,flange_y,0)).moveTo(-46,bend_z).lineTo(-46,-drop)
           .threePointArc((0,-46-drop),(46,-drop)).lineTo(46,bend_z).lineTo(inside,bend_z)
           .lineTo(inside,53).lineTo(10,44).tangentArcPoint((-10,44),relative=False)
           .lineTo(-inside,53).lineTo(-inside,bend_z).close().extrude(thick).val())
    web = web.fillet(6,[edge for edge in web.Edges() if abs(edge.Center().z-53)<.01])
    bore = layout.retention.sleeve_bore if layout.retention else layout.pattern.clearance_hole
    web = bolts(web.cut(axial(0,0,neck_y-1,flange_y+1,33.25)),neck_y-1,flange_y+1,bore,layout.pattern)
    if layout.outer:
        web = web.cut(*[axial(xpos,zpos,neck_y-1,flange_y+1,layout.outer.clearance_hole/2)
                        for xpos,zpos in layout.receiver_sites()])
    def edge(root):
        return [(root+(shift if index>=3 else 0),bend_y+(head_shift.imag-bend_y)*index/5)
                for index in range(6)]

    outer = edge(46)
    inner = edge(inside)
    tongue = (cq.Workplane("XY",origin=(0,0,69)).moveTo(*inner[0]).lineTo(*outer[0])
              .bezier(outer[1:],includeCurrent=True)
              .lineTo(46+shift,back_edge).lineTo(inside+shift,back_edge)
              .lineTo(*inner[-1]).bezier(inner[-2::-1],includeCurrent=True)
              .close().extrude(thick).edges("|Z and <Y").fillet(4).val())
    return web,tongue,bend_y,bend_z


def fork_blank(layout=reference):
    web,tongue,bend_y,bend_z = fork_sections(layout)
    allowance = math.pi/2*(mount.bend_radius+mount.bend_k*mount.strap)
    base = web.rotate((0,0,0),(1,0,0),90).translate((0,0,-layout.box_front))
    flat_y = -bend_z-allowance
    reach = block(mount.fork_inner,46,flat_y,-bend_z,0,mount.strap)
    panel = tongue.translate((0,flat_y-bend_y,-69)).fuse(reach)
    blank = base.fuse(panel,panel.mirror("YZ")).clean()
    holes = [site+head_shift+1j*(flat_y-bend_y) for site in wall_sites()]
    return vertical_holes(blank,holes,-1,3,1.35),allowance


def bracket(add,layout=reference):
    web,tongue,bend_y,bend_z = fork_sections(layout)
    sweep = sheet_bend(bend_y,bend_z,mount.bend_radius,mount.strap,mount.fork_inner,46)
    arm = sweep.fuse(tongue)
    metal = web.fuse(arm,arm.mirror("YZ")).clean()
    holes = [site+head_shift for site in wall_sites()]
    for center in holes:
        assert abs(pin(center,69,70.5,3.5).cut(metal).Volume())<1e-6
    metal = vertical_holes(metal,holes,68,74,1.35)
    for center in holes:
        metal = metal.cut(cq.Solid.makeCone(2.55,1.35,1.2,(center.real,center.imag,69)))
    add("C_saddle",metal.clean(),METAL,"saddle")


def grip_path(layout=reference):
    plane = (layout.grip_rear+layout.grip_face)/2
    start = cq.Vector(layout.twist_start,plane,grip.root_height)
    end = cq.Vector(grip.center_x-grip.diameter/2-1,layout.forming_axis+4,(grip.length+grip.arm_thickness)/2)
    return start,end


def twist_section(start,end,along):
    blend = along**2*(3-2*along)
    setback = along**3*(4-3*along)
    center = cq.Vector(start.x+(end.x-start.x)*along,start.y+(end.y-start.y)*setback,
                       start.z+(end.z-start.z)*blend)
    slope = 6*along*(1-along)
    tangent = cq.Vector(end.x-start.x,(end.y-start.y)*12*along**2*(1-along),
                        (end.z-start.z)*slope).normalized()
    angle = math.pi*blend/2
    edge = cq.Vector(0,-math.sin(angle),math.cos(angle))
    normal = edge.cross(tangent).normalized()
    return center,tangent,tangent.cross(normal),normal


def quarter_twist(start,end):
    sections = []
    for index in range(17):
        center,tangent,across,normal = twist_section(start,end,index/16)
        width = across*(.5*grip.strap_width)
        gauge = normal*(.5*grip.arm_thickness)
        corners = [center-width-gauge,center-width+gauge,center+width+gauge,center+width-gauge]
        sections.append(cq.Wire.makePolygon(corners,close=True))
    return cq.Solid.makeLoft(sections)


def strap_root(outside,layout=reference):
    inside = layout.grip_inner
    rim = layout.pattern.flange_OD/2
    start = layout.twist_start
    upper = grip.root_height+grip.strap_width/2
    lower = grip.root_height-grip.strap_width/2

    def join(radius,level,blend):
        height = level+blend
        reach = math.sqrt((radius+blend)**2-height**2)
        assert reach < start
        return (reach*radius/(radius+blend),height*radius/(radius+blend)),(reach,level)

    top_arc,top_line = join(rim,upper,grip.upper_blend)
    bottom_arc,bottom_line = join(inside,lower,grip.lower_blend)
    inner = inside/math.sqrt(2)
    outer = rim/math.sqrt(2)
    contour = (cq.Workplane("XZ",origin=(0,outside,0))
               .moveTo(-inner,inner).threePointArc((-outer,inner),(-outer,outer))
               .threePointArc((0,rim),top_arc).tangentArcPoint(top_line,relative=False)
               .lineTo(start,upper).lineTo(start,lower).lineTo(*bottom_line)
               .tangentArcPoint(bottom_arc,relative=False)
               .threePointArc((0,inside),(-inner,inner)).close())
    return contour.extrude(grip.arm_thickness).val()


def handgrip(add,layout=reference):
    center = complex(grip.center_x,layout.forming_axis)
    half = grip.length/2
    radius = grip.diameter/2
    width = grip.strap_width/2
    front,outside = layout.grip_rear,layout.grip_face
    plane = (0,(front+outside)/2,0)
    start,end = grip_path(layout)
    support = strap_root(outside,layout)
    terminal = (cq.Workplane("XY",origin=(0,0,half))
                .moveTo(end.x,end.y-width)
                .bezier([(end.x+7,end.y-width),(center.real-7,center.imag-width),
                         (center.real,center.imag-width)],includeCurrent=True)
                .threePointArc((center.real+width,center.imag),(center.real,center.imag+width))
                .bezier([(center.real-7,center.imag+width),(end.x+7,end.y+width),
                         (end.x,end.y+width)],includeCurrent=True)
                .close().extrude(grip.arm_thickness).val())
    arm = support.fuse(quarter_twist(start,end),terminal).clean()
    assert arm.BoundingBox().xmax>center.real+width-.01

    arm = bolts(arm,front-1,outside+1,layout.pattern.clearance_hole,layout.pattern)
    surface = half+grip.arm_thickness
    arm = arm.cut(pin(center,half-1,surface+1,3.3))
    wood = rounded(pin(center,-half,half,radius),"not |Z",3.5)
    bolt = fasteners.button(6,12).mirror("XY").translate((center.real,center.imag,surface))
    insert = ring(center,half-13,half,4.5,3)
    for name,sign in [("upper",1),("lower",-1)]:
        for inset in [6,8.2]:
            station = sign*(half-inset)
            groove = cq.Solid.makeTorus(radius+.12,.55,(center.real,center.imag,station))
            wood = wood.cut(groove)
        for label,part,kind,color in [("arm",arm,METAL,"saddle"),("screw",bolt,BUY,"metal"),
                                      ("insert",insert,BUY,"metal")]:
            mounted = part if sign==1 else part.mirror("XY")
            add("D_"+name+"_"+label,mounted.mirror("XZ",plane),kind,color)
        wood = wood.cut(pin(center,*sorted([sign*(half-15),sign*(half+1)]),4.5))
    add("D_cylindrical_grip",wood.mirror("XZ",plane),WOOD,"handle")
