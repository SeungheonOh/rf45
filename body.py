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
from mechanism import CFG, back, mount, lens, head_shift, lomo, lomo_seat, pivot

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
        yield round(pattern.bolt_PCD/2*math.cos(angle),10),round(pattern.bolt_PCD/2*math.sin(angle),10)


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


def shoulder_outline(inset=0,extension=0):
    width = -back.left_edge-inset+extension/2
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
    outline = [-point for point in half[len(quadrant):]]+half+[-point for point in half[:len(quadrant)]]
    return [point-extension/2 for point in outline]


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


def smooth_shell(rows,knots,creases=()):
    count = len(rows[0][1])
    assert len(rows)==len(knots)+2
    poles = TColgp_Array2OfPnt(1,count,1,len(rows))
    for row,(level,ring_points) in enumerate(rows,1):
        assert len(ring_points)==count
        for index,coord in enumerate(ring_points,1):
            poles.SetValue(index,row,gp_Pnt(coord.real,level,coord.imag))
    steps = count-2*len(creases)
    multiplicities = [3 if index%steps in creases else 1 for index in range(steps+1)]
    surface = Geom_BSplineSurface(
        poles,array(TColStd_Array1OfReal,range(steps+1)),array(TColStd_Array1OfReal,knots),
        array(TColStd_Array1OfInteger,multiplicities),array(TColStd_Array1OfInteger,[4,*([1]*(len(knots)-2)),4]),
        3,3,True,False)
    skin = cq.Face(BRepBuilderAPI_MakeFace(surface,1e-7).Face())
    ends = [cq.Face.makeFromWires(cq.Wire.assembleEdges([edge])) for edge in skin.Edges()
            if edge.IsClosed()]
    assert len(ends)==2
    return cq.Solid.makeSolid(cq.Shell.makeShell([skin,*ends]))


def circle_poles(radius,count):
    scale = radius*3/(2+math.cos(math.tau/count))
    return [scale*complex(math.sin(index*math.tau/count),-math.cos(index*math.tau/count))
            for index in range(count)]


def bell(depth,inset=0,layout=layout,extension=0):
    outline = shoulder_outline(inset,extension)
    knots,stations = taper_stations()
    rim = circle_poles(layout.outer.land_radius-inset,len(outline))
    rows = [(depth+(layout.box_front-depth)*fraction,
             [rear+(front-rear)*blend for rear,front in zip(outline,rim)])
            for fraction,blend in stations]
    return smooth_shell(rows,knots)


def gate_sections():
    half_width = back.frame_width/2+back.gate_margin
    half_height = back.frame_height/2+back.gate_margin
    count = 64
    corner = round(math.atan2(half_width,half_height)*count/math.tau)
    sites = [corner,count//2-corner,count//2+corner,count-corner,count+corner]
    circle = circle_poles(1.,count)*2
    limits = circle[corner]
    rim,gate = [],[]
    for side,(first,last) in enumerate(zip(sites,sites[1:])):
        sector = [(circle[first-1]+4*circle[first]+circle[first+1])/6,
                  (2*circle[first]+circle[first+1])/3,*circle[first+1:last],
                  (circle[last-1]+2*circle[last])/3]
        rim.extend(sector)
        for index,point in enumerate(sector):
            xpos = half_width*point.real/limits.real
            zpos = half_height*point.imag/abs(limits.imag)
            if side%2==0 or index==0:
                xpos = math.copysign(half_width,point.real)
            if side%2==1 or index==0:
                zpos = math.copysign(half_height,point.imag)
            gate.append(complex(xpos,zpos))
    return rim,gate,[site-corner for site in sites[:-1]]


def smooth_cavity(depth,layout):
    front = layout.insert_face
    floor = layout.receiver_face-mount.boss_depth
    radius = layout.retention.chamber_radius
    support = layout.outer.bolt_PCD/2-layout.retention.support_radius
    shoulder = floor-1.65
    assert depth+back.shell_wall<shoulder and radius+1<support
    rim,gate,creases = gate_sections()
    throat = [(front,radius),(front-1.5,radius+.32),(floor+.95,support-.75),
              (floor-.25,support-.45),(floor-.95,support+.12),(floor-1.35,support+2.3)]
    rows = [(level,[size*point for point in rim]) for level,size in throat]
    lip = [point*(layout.outer.land_radius-back.shell_wall-1.6) for point in rim]
    length = min(shoulder-depth-.8,(layout.box_front-depth)*.34)
    for distance,fraction in [(0,.015),(.045,.14),(.17,.29),(.42,.49),(.7,.74),(.90,.94),(1.,1.)]:
        loop = [start+(end-start)*fraction for start,end in zip(lip,gate)]
        rows.append((shoulder-distance*length,loop))
    rows.append((depth,gate))
    return smooth_shell(rows,list(range(len(rows)-2)),creases)


def chamber(depth,receiver,layout=layout,extension=0):
    rail = receiver.rib_length/2+2 if receiver is lomo else back.rail_gap/2
    body = bell(depth,layout=layout,extension=extension)
    neck_y = layout.insert_face
    assert mount.boss_depth-heat.kit.M4.depth>1.2
    recess = axial(0,0,neck_y,layout.box_front+1,layout.retention.rim_radius+layout.baffle.pocket_clearance)
    rib = block(receiver.rib_x-receiver.groove_width/2,receiver.rib_x+receiver.groove_width/2,
                depth-1,depth+receiver.groove_depth,-rail,rail)
    body = body.cut(smooth_cavity(depth,layout)).cut(recess,rib).clean()
    assert body.isValid() and len(body.Solids())==1
    return body.cut(*[heat.pilot(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
                      for xpos,zpos in layout.receiver_sites()])


def chamber_inserts(add,prefix,layout):
    for index,(xpos,zpos) in enumerate(layout.receiver_sites()):
        insert = heat.installed(heat.kit.M4,(xpos,layout.receiver_face,zpos),heat.front)
        add(f"{prefix}_flange_insert_{index}",insert,BUY,"brass")


def guide_blank(body,depth,rear):
    datum = max((face for face in body.Faces() if face.geomType()=="PLANE"
                 and abs(face.Center().y-depth)<1e-4),key=lambda face:face.Area())
    return cq.Solid.extrudeLinear(datum.outerWire(),[],(0,rear-depth,0))


def side_guides(body,depth,shoulder,stop,low,high):
    guides = guide_blank(body,depth,shoulder)
    channel = block(stop,-back.left_edge+1,shoulder-1,depth+1,low,high)
    guides = guides.cut(channel)
    tips = [edge for edge in guides.Edges() if edge.Center().x>back.rib_x
            and low-.01<edge.Center().z<high+.01 and edge.BoundingBox().ylen>depth-shoulder-.01]
    assert len(tips)==2
    return rounded(guides.fillet(back.entry_radius,tips),"<Y",back.rear_roll)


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
    guides = side_guides(body,depth,shoulder,back.holder_left,-rail,rail)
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
        add(f"B_pull_{side}",pull,PRINT,"rail")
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
    stop = lomo.outer_center_x-lomo.width/2-lomo.case_clearance
    extension = back.left_edge-stop+lomo.stop_wall
    body = chamber(lomo_seat,lomo,layout,extension)
    shoulder = lomo_seat-lomo.slot_setback
    rail = lomo.height/2+lomo.case_clearance
    guides = side_guides(body,lomo_seat,shoulder,stop,lomo.outer_center_z-rail,lomo.outer_center_z+rail)
    body = body.fuse(guides).clean()
    half = lomo.tongue_span/2
    sheet = shoulder-lomo.keeper_thickness
    reach = lomo.slot_depth-lomo.slot_floor_gap
    assert 0<reach<lomo.slot_depth and lomo.keeper_thickness<lomo.slot_width
    assert lomo.keeper_half_pitch+4<half<lomo.slot_span/2
    for side in (-1,1):
        inner = lomo.outer_center_z+side*(lomo.height/2-reach)
        edges = sorted((inner,side*67.5))
        keeper = rounded(block(-half,half,sheet,shoulder,*edges),"|Y",1.75)
        level = (lomo.outer_center_z+side*(rail+68))/2
        for xpos in (-lomo.keeper_half_pitch,lomo.keeper_half_pitch):
            site = (xpos,shoulder,level)
            body = body.cut(heat.pilot(heat.kit.M3,site,heat.rear))
            keeper = keeper.cut(axial(xpos,level,sheet-1,shoulder+1,1.7))
            insert = heat.installed(heat.kit.M3,site,heat.rear)
            add(f"L_lip_insert_{side}_{xpos}",insert,BUY,"brass")
            screw = fasteners.button(3,lomo.keeper_screw)
            add(f"L_lip_screw_{side}_{xpos}",fasteners.along_y(screw,xpos,sheet,level),BUY,"metal")
        add(f"L_keeper_{side}",keeper,METAL,"saddle")
    add("L_short_chamber",body.clean(),PRINT,"ivory")


def sheet_bend(tangent_y,tangent_z,inner,thickness,xmin,xmax,side=1):
    outer = inner+thickness
    tube = cross(tangent_y,tangent_z,xmin,xmax,outer).cut(
        cross(tangent_y,tangent_z,xmin-1,xmax+1,inner))
    bottom,top = sorted((tangent_z,tangent_z+side*outer))
    return tube.intersect(block(xmin,xmax,tangent_y,tangent_y+outer,bottom,top))


def rocker_relief(pad):
    center = pivot+head_shift
    radius = CFG.cassette.bush_relief_radius
    cutter = pin(0,68,72,radius).rotate((0,0,0),(0,0,1),90)
    pad = pad.cut(cutter.translate((center.real,center.imag,0))).clean()
    ends = [edge for edge in pad.Edges() if edge.BoundingBox().zlen>mount.strap-.01
            and abs(abs(complex(edge.Center().x,edge.Center().y)-center)-radius)<1e-6]
    assert len(ends)==2
    return pad.fillet(3.,ends).clean()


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
    return web,rocker_relief(pad),bend_y,bend_z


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


def strap_roots(outside,layout=layout,drill=True):
    rim = layout.pattern.flange_OD/2
    start = layout.twist_start
    upper = grip.root_height+grip.strap_width/2
    lower = grip.root_height-grip.strap_width/2

    def join(level,offset):
        height = level+offset
        radius = rim+abs(offset)
        reach = math.sqrt(radius**2-height**2)
        assert reach < start
        return (reach*rim/radius,height*rim/radius),(reach,level)

    top_arc,top_line = join(upper,grip.upper_blend)
    bottom_arc,bottom_line = join(lower,-grip.lower_blend)
    contour = (cq.Workplane("XZ",origin=(0,outside,0))
               .moveTo(-rim,0).threePointArc((0,rim),top_arc).tangentArcPoint(top_line,relative=False)
               .lineTo(start,upper).lineTo(start,lower).lineTo(*bottom_line)
               .tangentArcPoint(bottom_arc,relative=False)
               .threePointArc((0,-rim),(-rim,0)).close())
    low,high = outside-grip.arm_thickness-1,outside+1
    stock = contour.extrude(grip.arm_thickness).val().cut(axial(0,0,low,high,layout.grip_inner))
    if drill:
        stock = bolts(stock,low,high,layout.pattern.clearance_hole,layout.pattern)
    roots = {}
    extent = math.hypot(start,rim)+1
    for name,sign in (("upper",1),("lower",-1)):
        edge = grip.seam_gap/2
        angle = sign*grip.seam_deg
        clip = block(-extent,extent,low,high,edge,extent).rotate((0,0,0),(0,1,0),angle)
        root = stock.intersect(clip)
        normal = cq.Vector(math.sin(math.radians(angle)),0,math.cos(math.radians(angle)))
        ends = [item for item in root.Edges() if item.BoundingBox().ylen>1 and
                abs(item.Center().dot(normal)-edge)<1e-5]
        assert len(ends)==4
        root = root.fillet(1.25,ends)
        assert abs(root.BoundingBox().xmax-start)<1e-5
        roots[name] = root if sign==1 else root.mirror("XY")
    return roots


def handgrip(add,layout=layout):
    center = complex(grip.center_x,layout.forming_axis)
    half = grip.length/2
    width = grip.strap_width/2
    front,outside = layout.grip_rear,layout.grip_face
    plane = (0,(front+outside)/2,0)
    start,end = grip_path(layout)
    roots = strap_roots(outside,layout)
    terminal = (cq.Workplane("XY",origin=(0,0,half))
                .moveTo(end.x,end.y-width)
                .bezier([(end.x+7,end.y-width),(center.real-7,center.imag-width),
                         (center.real,center.imag-width)],includeCurrent=True)
                .threePointArc((center.real+width,center.imag),(center.real,center.imag+width))
                .bezier([(center.real-7,center.imag+width),(end.x+7,end.y+width),
                         (end.x,end.y+width)],includeCurrent=True)
                .close().extrude(grip.arm_thickness).val())
    arm = quarter_twist(start,end).fuse(terminal).clean()
    assert arm.BoundingBox().xmax>center.real+width-.01

    surface = half+grip.arm_thickness
    arm = arm.cut(pin(center,half-1,surface+1,3.3))
    for name,terminal_arm in [("upper",arm),("lower",arm.mirror("XY"))]:
        mounted = roots[name].fuse(terminal_arm).clean()
        add("D_"+name+"_arm",mounted.mirror("XZ",plane),METAL,"saddle")
