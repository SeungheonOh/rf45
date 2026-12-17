"""Fluted through-bolt grip with a drop-in mechanical cable release."""
import math

import cadquery as cq
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

import fasteners
from body import BUY, PRINT, block, circle_poles, grip, layout, pin, ring, rounded, smooth_shell
from mechanism import lens

release = grip.release
axis = complex(grip.center_x,layout.grip_axis)
half = grip.length/2
seat = half+grip.arm_thickness
head = seat+grip.washer
nut_face = -head-grip.standoff
crown = half+grip.crown
tilt = math.radians(release.tilt)
normal = (0,math.sin(tilt),math.cos(tilt))
shoulder = crown-(release.offset-release.roll_start)*math.tan(tilt)-release.recess/normal[2]
plug_radius = 56
barrel_length = release.barrel_length
cable_radius = 2
outlet = tuple(-component for component in normal)
flex_length = release.length-(barrel_length+7+release.stroke)-(plug_radius-34.35)


def route(extension):
    angle = math.radians(release.plug_angle)
    radial = np.array([math.cos(angle),0,-math.sin(angle)])
    end = plug_radius*radial+[0,lens.register+release.plug_y+extension,0]
    start = [axis.real,axis.imag+release.offset+barrel_length*outlet[1],shoulder+barrel_length*outlet[2]]

    def draft(offset):
        guides = np.array([[102.,95,-5],[91,160,-29],[112,176,-48],[131,159,-74],[93,90,-73]])
        guides[1:4,:2] += offset*np.array([[.42,.62],[.56,.78],[.40,.52]])
        points = np.array([start,*guides,end])
        distances = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        return CubicSpline(distances,points,bc_type=((1,outlet),(1,-radial)))

    def error(offset):
        spline = draft(offset)
        points = spline(np.linspace(0,spline.x[-1],1201))
        return np.linalg.norm(np.diff(points,axis=0),axis=1).sum()-flex_length

    spline = draft(brentq(error,-40,40))
    vectors = [cq.Vector(*point) for point in spline(spline.x)]
    spine = cq.Edge.makeSpline(vectors,parameters=spline.x.tolist(),
                               tangents=(cq.Vector(*outlet),cq.Vector(*-radial)),scale=False)
    assert abs(spine.Length()-flex_length)<.01
    return spine


def loop(extension):
    spine = route(extension)
    plane = cq.Plane(origin=spine.startPoint(),normal=outlet)
    return cq.Workplane(plane).circle(cable_radius).sweep(spine).val()


def cap_screw(length):
    cap = rounded(pin(0,-6,0,5),"<Z",.4)
    return fasteners.recess(cap.fuse(pin(0,0,length,3)),-6,"hex",5,3)


def nut(flats,height,bore):
    blank = cq.Workplane("XY").polygon(6,2*flats/math.sqrt(3)).extrude(height).val()
    return blank.cut(pin(0,-1,height+1,bore))


def on_release(shape):
    return shape.rotate((0,0,0),(1,0,0),-release.tilt).translate((0,release.offset,shoulder))


def shoulder_skin():
    radius = grip.diameter/2
    section = circle_poles(radius,32)
    projection = release.offset+13-radius
    nose = [point-1j*projection*max(0,-point.imag/radius)**1.12 for point in section]
    rings = [(-half,section),(-12,section),(half-39,section),(half-27,section),
             (half-21,nose),(half-16,nose),(half-5,nose),(crown,nose)]
    stock = smooth_shell(rings,[0,.32,.54,.69,.88,1]).rotate((0,0,0),(1,0,0),90)
    stock = stock.cut(on_release(block(-30,30,-50,70,release.recess,60)))
    ridge = [edge for edge in stock.Edges() if abs(edge.Center().y-release.roll_start)<.01
             and abs(edge.Center().z-crown)<.01]
    assert len(ridge)==1
    stock = stock.fillet(12,ridge)
    rim = [edge for edge in stock.Edges() if edge.BoundingBox().zmin>half-21
           and edge.BoundingBox().xlen>12 and edge.geomType()!="LINE"]
    stock = stock.fillet(2.25,rim[:1])
    return rounded(stock,"<Z",2.25)


def strap_seat():
    width = grip.strap_width/2+.8
    entrance = grip.diameter/2+1
    return (cq.Workplane("XY",origin=(0,0,half))
            .moveTo(-entrance-2,-width-4.2).lineTo(-entrance,-width-4.2)
            .bezier([(7-entrance,-width-4.2),(-7,-width),(0,-width)],includeCurrent=True)
            .threePointArc((width,0),(0,width))
            .bezier([(-7,width),(7-entrance,width-3.8),(-entrance,width-3.8)],includeCurrent=True)
            .lineTo(-entrance-2,width-3.8).close().extrude(grip.crown+1).val())


def channels():
    inside = grip.core_diameter/2
    outside = grip.diameter/2-2.8
    web = block(inside-1,outside+1,-1.15,1.15,-half-2,half)
    ribs = [web.rotate((0,0,0),(0,0,1),angle) for angle in range(0,360,60)]
    roof = half-9
    channel = ring(0,-half-1,roof,outside,inside).cut(*ribs)
    slots = rounded(channel,"|Z",1.2)
    lead = pin(0,-half-2,roof-2,outside+1).fuse(cq.Solid.makeCone(outside,outside-2,2,(0,0,roof-2)))
    return slots.intersect(lead).cut(cq.Solid.makeCone(inside,inside+2,2,(0,0,roof-2)))


def skin():
    assert release.bore>max(5.6,release.barrel) and release.socket>release.shoulder>release.bore
    stock = shoulder_skin().cut(on_release(pin(0,-barrel_length,10,release.bore/2)),
                                on_release(pin(0,0,10,release.socket/2)),
                                pin(0,-half-1,crown+1,grip.bolt_clearance/2),strap_seat())
    lip = [edge for edge in stock.Edges() if edge.geomType()=="CIRCLE"
           and abs(edge.Center().z-crown)<1e-5]
    assert len(lip)==1
    stock = stock.fillet(.8,lip)
    center = grip.diameter/2+2.5
    low,high = 10-half,half-50
    flute = pin(center,low,high,3).fuse(cq.Solid.makeSphere(3,(center,0,high)),
             cq.Solid.makeSphere(3,(center,0,low),angleDegrees1=-90,angleDegrees2=0)).clean()
    cutters = [flute.rotate((0,0,0),(0,0,1),360*index/grip.flutes) for index in range(grip.flutes)]
    return stock.cut(*cutters).cut(channels())


def handle(add):
    def place(name,shape,color="metal",kind=BUY):
        add("D_"+name,shape.translate((axis.real,axis.imag,0)),kind,color)

    place("cylindrical_grip",skin(),"handle",PRINT)
    place("upper_washer",ring(0,seat,head,6,3.2))
    place("lower_washer",ring(0,-head,-seat,9,3.2))
    place("standoff",ring(0,nut_face,-head,5,3.2))
    place("grip_bolt",cap_screw(grip.bolt).mirror("XY").translate((0,0,head)),"graphite")
    place("locknut",nut(10,grip.locknut,3).translate((0,0,nut_face-grip.locknut)),"graphite")
    barrel = pin(0,-barrel_length,0,release.barrel/2)
    collar = rounded(pin(0,0,3,release.shoulder/2),"not |Z",.5)
    guide = barrel.fuse(collar).cut(pin(0,1-release.stroke,4,1.9))
    place("release_barrel",on_release(guide),"sleeve")
    plunger = pin(0,3,4+release.stroke,1.65)
    button = rounded(pin(0,4+release.stroke,7+release.stroke,6),"not |Z",.65)
    place("release_button",on_release(plunger.fuse(button)),"trim")
    add("D_release_loop",loop(0),BUY,"graphite")
    socket = ring(0,29.30,34.35,2.7,1.6).cut(block(-3,3,2.15,3,29,29.90))
    plug = pin(0,31.35,34.35,1.45).fuse(pin(0,34.35,plug_radius,2.8))
    for name,item in (("socket",socket),("plug",plug)):
        mounted = item.rotate((0,0,0),(0,1,0),90+release.plug_angle)
        add("A_shutter_release_"+name,mounted.translate((0,lens.register+release.plug_y,0)),BUY,"metal")
