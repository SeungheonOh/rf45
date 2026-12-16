import math
from dataclasses import dataclass
from types import SimpleNamespace
import cadquery as cq
import fasteners
import heatsets as heat
from OCP.Geom import Geom_BSplineSurface
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace
from OCP.TColgp import TColgp_Array2OfPnt
from OCP.TColStd import TColStd_Array1OfInteger, TColStd_Array1OfReal
from mechanism import CFG, back, mount, lens, travel, ray_radius, head_shift, lomo, lomo_seat

grip = CFG.grip


@dataclass(frozen=True)
class MountLayout:
    pattern: SimpleNamespace
    box_front: float
    grip_rear: float
    grip_inner: float
    twist_start: float
    grip_axis: float
    baffle: SimpleNamespace
    outer: SimpleNamespace
    retention: SimpleNamespace

    @property
    def insert_face(self):
        return self.box_front-self.baffle.rim_thickness

    @property
    def receiver_face(self):
        return self.box_front

    def receiver_sites(self):
        offset = self.outer.half_span
        rise = math.sqrt((self.outer.bolt_PCD/2)**2-offset**2)
        return ((offset,rise),(-offset,rise),(-offset,-rise),(offset,-rise))

    @property
    def fork_front(self):
        return self.box_front+mount.strap

    @property
    def web_radius(self):
        return self.outer.land_radius+self.outer.web_overhang

    @property
    def grip_face(self):
        return self.grip_rear+grip.arm_thickness

    @property
    def forming_axis(self):
        return self.grip_rear+self.grip_face-self.grip_axis


shoulder = lens.register-mount.plate-mount.adapter.rise-mount.collapsed
grip_rear = shoulder-CFG.flange.flange_thickness-grip.arm_thickness
layout = MountLayout(CFG.flange,grip_rear-mount.strap,grip_rear,CFG.flange.grip_inner_radius,
                     CFG.flange.twist_start,grip_rear+grip.arm_thickness/2+grip.forward_offset,CFG.sleeve,CFG.outer,CFG.retention)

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


def bolt_sites(pattern=CFG.flange):
    for index in range(4):
        angle = math.radians(pattern.clock_deg + 90*index)
        yield pattern.bolt_PCD/2 * math.cos(angle), pattern.bolt_PCD/2 * math.sin(angle)


def bolts(shape, low, high, diameter,pattern=CFG.flange):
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


def bell(depth,inset=0,layout=layout):
    outline = shoulder_outline(inset)
    count = len(outline)
    knots,stations = taper_stations()
    poles = TColgp_Array2OfPnt(1,count,1,len(stations))
    land = layout.outer.land_radius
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


def raised_throat(body,aperture,layout):
    start = layout.insert_face
    baffle = layout.baffle
    spec = layout.retention
    pocket = spec.rim_radius+baffle.pocket_clearance
    rear_radius = layout.outer.bolt_PCD/2-spec.support_radius-.5
    run = mount.boss_depth-baffle.rim_thickness
    assert spec.chamber_radius+1<spec.rim_radius<pocket<layout.outer.bolt_PCD/2-spec.support_radius
    assert 0<run and rear_radius>spec.chamber_radius
    length = start-aperture.BoundingBox().ymin
    slope = (rear_radius-spec.chamber_radius)/run
    open_bore = cq.Solid.makeCone(spec.chamber_radius,spec.chamber_radius+slope*length,
                                 length,(0,start,0),(0,-1,0))
    support_end = layout.box_front-mount.boss_depth
    for xpos,zpos in layout.receiver_sites():
        support = axial(xpos,zpos,support_end-.85,start+.1,spec.support_radius+.1)
        if aperture.intersect(support).Volume()>1e-6:
            relief = cq.Workplane(obj=support).edges("<Y").fillet(.8).val()
            aperture = aperture.cut(relief)
    recess = axial(0,0,start,layout.box_front+1,pocket)
    return body.cut(aperture,open_bore,recess).clean()


def rear_groove(depth,layout):
    frame = layout.pattern.rear_frame
    def edge(offset):
        width,height = frame.center_x+offset,frame.center_z+offset
        return block(-width,width,depth-1,depth+frame.depth,-height,height)
    return edge(frame.groove_width/2).cut(edge(-frame.groove_width/2))


def chamber(depth,receiver,layout=layout):
    rail = back.rail_gap/2
    body = bell(depth,layout=layout)
    neck_y = layout.insert_face
    start = depth-1
    end = neck_y+1
    entry_radius = ray_radius(depth,travel)+1.0
    throat = layout.retention.mouth_radius+.5
    slope = (throat-entry_radius)/(neck_y-depth)
    assert mount.boss_depth-heat.kit.M4.depth>1.2
    cone = cq.Solid.makeCone(entry_radius-slope,throat,neck_y-start,(0,start,0),(0,1,0))
    start_dims = (back.frame_width+4,back.frame_height+4)
    aperture = cone.intersect(taper(start,end,start_dims,(69,69)))
    rib = block(receiver.rib_x-receiver.groove_width/2,receiver.rib_x+receiver.groove_width/2,
                depth-1,depth+receiver.groove_depth,-rail,rail)
    body = raised_throat(body,aperture,layout).cut(rib,rear_groove(depth,layout))
    return body.cut(*[heat.pilot(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
                      for xpos,zpos in layout.receiver_sites()])


def chamber_inserts(add,prefix,layout):
    for index,(xpos,zpos) in enumerate(layout.receiver_sites()):
        insert = heat.installed(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
        add(f"{prefix}_flange_insert_{index}",insert,BUY,"brass")


def lightbox(add,layout=layout):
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


def instant_back(add,layout=layout):
    add = left_entry(add)
    chamber_inserts(add,"L",layout)
    body = chamber(lomo_seat,lomo,layout)
    shoulder = lomo_seat-lomo.slot_setback
    for side in [-1,1]:
        lock = layout.baffle.lower_lock if side==1 else None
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


def sheet_bend(tangent_y,tangent_z,inner,thickness,xmin,xmax,side=1):
    outer = inner+thickness
    tube = cross(tangent_y,tangent_z,xmin,xmax,outer).cut(
        cross(tangent_y,tangent_z,xmin-1,xmax+1,inner))
    bottom,top = sorted((tangent_z,tangent_z+side*outer))
    return tube.intersect(block(xmin,xmax,tangent_y,tangent_y+outer,bottom,top))


def support_sections(layout=layout):
    thick = mount.strap
    neck_y,flange_y = layout.box_front,layout.fork_front
    bend_y,bend_z = neck_y-mount.bend_radius,69-mount.bend_radius
    half = mount.support_width/2
    radius = layout.web_radius
    start = bend_z-11
    handle = 12.
    inset = 5*handle**2/(4*radius)
    assert half<radius-inset and start>radius and bend_y>20
    shoulder = [(half,start),(half,start-8),(half,start-14),
                (radius-inset,38.5),(radius,handle),(radius,0)]
    web = (cq.Workplane("XZ",origin=(0,flange_y,0)).moveTo(-half,bend_z).lineTo(-half,start)
           .bezier([(-width,height) for width,height in shoulder[1:]],includeCurrent=True)
           .threePointArc((0,-radius),(radius,0))
           .bezier(shoulder[-2::-1],includeCurrent=True)
           .lineTo(half,bend_z).close().extrude(thick).val())
    web = bolts(web.cut(axial(0,0,neck_y-1,flange_y+1,33.25)),neck_y-1,flange_y+1,
                layout.retention.sleeve_bore,layout.pattern)
    web = web.cut(*[axial(xpos,zpos,neck_y-1,flange_y+1,layout.outer.clearance_hole/2)
                    for xpos,zpos in layout.receiver_sites()])
    rear = head_shift.imag-13
    rim = [(half,bend_y),(half,5),(43,5),(64,0),(72,0),(72,rear),(52,rear),
           (38,-17.3),(-51,-17.3),(-62,rear),(-72,rear),(-72,0),(-64,0),
           (-43,5),(-half,5),(-half,bend_y)]
    pad = cq.Workplane("XY",origin=(0,0,69)).polyline(rim).close().extrude(thick)
    pad = pad.edges("|Z and not >Y").fillet(4).val()
    return web,pad,bend_y,bend_z


def support_blank(layout=layout):
    web,pad,bend_y,bend_z = support_sections(layout)
    allowance = math.pi/2*(mount.bend_radius+mount.bend_k*mount.strap)
    base = web.rotate((0,0,0),(1,0,0),90).translate((0,0,-layout.box_front))
    flat_y = -bend_z-allowance
    half = mount.support_width/2
    reach = block(-half,half,flat_y,-bend_z,0,mount.strap)
    blank = base.fuse(reach,pad.translate((0,flat_y-bend_y,-69))).clean()
    holes = [site+head_shift+1j*(flat_y-bend_y) for site in wall_sites()]
    return vertical_holes(blank,holes,-1,3,1.35),allowance


def bracket(add,layout=layout):
    web,pad,bend_y,bend_z = support_sections(layout)
    half = mount.support_width/2
    sweep = sheet_bend(bend_y,bend_z,mount.bend_radius,mount.strap,-half,half)
    metal = web.fuse(sweep,pad).clean()
    holes = [site+head_shift for site in wall_sites()]
    for center in holes:
        assert abs(pin(center,69,70.5,3.5).cut(metal).Volume())<1e-6
    metal = vertical_holes(metal,holes,68,74,1.35)
    for center in holes:
        metal = metal.cut(cq.Solid.makeCone(2.55,1.35,1.2,(center.real,center.imag,69)))
    add("C_saddle",metal.clean(),METAL,"saddle")


def grip_path(layout=layout):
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


def strap_root(outside,layout=layout):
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


def handgrip(add,layout=layout):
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
