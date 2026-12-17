"""Smooth through-bolt grip with an inboard drop-in cable release."""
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
cant = math.radians(release.cant)
normal = (math.sin(cant),math.sin(tilt)*math.cos(cant),math.cos(tilt)*math.cos(cant))
shoulder = crown-(release.offset-release.roll_start)*math.tan(tilt)-release.recess/normal[2]
plug_radius = 56
barrel_length = release.barrel_length
cable_radius = 2
outlet = tuple(-component for component in normal)
lock_top = 8
button_base = lock_top+1
button_height = 3
button_radius = 5
stem_radius = 1.25
flex_length = release.length-(barrel_length+button_base+button_height+release.stroke)-(plug_radius-34.35)


def route(extension):
    angle = math.radians(release.plug_angle)
    radial = np.array([math.cos(angle),0,-math.sin(angle)])
    end = plug_radius*radial+[0,lens.register+release.plug_y+extension,0]
    start = np.array([axis.real-release.inset,axis.imag+release.offset,shoulder])+barrel_length*np.array(outlet)

    def draft(offset):
        guides = np.array([[71.3,103.3,-10.8],[6.8,100.1,-90.5],[19.7,90.9,-112.4],
                           [47.2,82,-117.2],[65.9,78.7,-103.5]])
        guides[1:4,2] -= offset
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
    return (shape.rotate((0,0,0),(0,1,0),release.cant)
            .rotate((0,0,0),(1,0,0),-release.tilt).translate((-release.inset,release.offset,shoulder)))


def shoulder_skin():
    radius = grip.diameter/2
    section = circle_poles(radius,32)
    end = complex(-release.inset,-release.offset)
    nose = section.copy()
    for index in range(-7,8):
        angle = math.radians(22.5*index)
        if -4<=index<=2:
            nose[index] = end+radius*complex(math.sin(angle),-math.cos(angle))
        elif index==-5:
            nose[index] = end-radius+10j
        elif index<0:
            nose[index] = -radius+end*(.01 if index==-7 else .22)-5j
        else:
            nose[index] = radius+end*{3:1,4:.71,5:.39,6:.13,7:.01}[index]-5j
    rings = [(-half,section),(-12,section),(half-39,section),(half-27,section),
             (half-21,nose),(half-16,nose),(half-5,nose),(crown,nose)]
    stock = smooth_shell(rings,[0,.32,.54,.69,.88,1]).rotate((0,0,0),(1,0,0),90)
    stock = stock.cut(on_release(block(-60,60,-50,70,release.recess,60)))
    ridge = [edge for edge in stock.Edges() if edge.geomType()=="LINE" and abs(edge.Center().z-crown)<.01]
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
    return stock.cut(channels())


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
    guide = barrel.fuse(collar).cut(pin(0,-2-release.stroke,4,1.9))
    place("release_barrel",on_release(guide),"switch")
    lock = rounded(ring(0,3,lock_top,5.5,1.9),"not |Z",.35)
    place("release_lock",on_release(lock))
    top = button_base+release.stroke
    plunger = pin(0,-1,top,stem_radius)
    button = rounded(pin(0,top,top+button_height,button_radius),"not |Z",.65)
    place("release_button",on_release(plunger.fuse(button)))
    add("D_release_loop",loop(0),BUY,"graphite")
    socket = ring(0,29.30,34.35,2.7,1.6).cut(block(-3,3,2.15,3,29,29.90))
    plug = pin(0,31.35,34.35,1.45).fuse(pin(0,34.35,plug_radius,2.8))
    for name,item in (("socket",socket),("plug",plug)):
        mounted = item.rotate((0,0,0),(0,1,0),90+release.plug_angle)
        add("A_shutter_release_"+name,mounted.translate((0,lens.register+release.plug_y,0)),BUY,"metal")
