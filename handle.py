"""Grip, all-metal clamp stack and detachable mechanical release saddle."""
import math

import cadquery as cq
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

import fasteners
from body import BUY, PRINT, axial, block, grip, layout, pin, ring, rounded
from mechanism import lens

release = grip.release
axis = complex(grip.center_x,layout.grip_axis)
half = grip.length/2
seat = half+grip.arm_thickness
head = seat+grip.standoff+grip.washer
nut_face = -seat-grip.washer
jaw_width = 15
jaw_level = seat-4
shoulder = seat+grip.standoff-.45
boss_spacing = 8.5
plug_radius = 56
barrel_length = 30
cable_radius = 2
flex_length = release.length-(barrel_length+7+release.stroke)-(plug_radius-34.35)


def route(extension):
    angle = math.radians(release.plug_angle)
    radial = np.array([math.cos(angle),0,-math.sin(angle)])
    end = plug_radius*radial+[0,lens.register+release.plug_y+extension,0]
    start = [axis.real,axis.imag+release.offset,shoulder-barrel_length]

    def draft(offset):
        guides = np.array([[112.,107,9],[139,167,-9],[164,173,-35],[169,150,-60],[102,88,-56]])
        guides[1:4,:2] += offset*np.array([[.42,.62],[.56,.78],[.40,.52]])
        points = np.array([start,*guides,end])
        distances = np.r_[0,np.cumsum(np.linalg.norm(np.diff(points,axis=0),axis=1))]
        return CubicSpline(distances,points,bc_type=((1,[0,0,-1]),(1,-radial)))

    def error(offset):
        spline = draft(offset)
        points = spline(np.linspace(0,spline.x[-1],1201))
        return np.linalg.norm(np.diff(points,axis=0),axis=1).sum()-flex_length

    spline = draft(brentq(error,-40,40))
    vectors = [cq.Vector(*point) for point in spline(spline.x)]
    spine = cq.Edge.makeSpline(vectors,parameters=spline.x.tolist(),
                               tangents=(cq.Vector(0,0,-1),cq.Vector(*-radial)),scale=False)
    assert abs(spine.Length()-flex_length)<.01
    return spine


def loop(extension):
    spine = route(extension)
    plane = cq.Plane(origin=spine.startPoint(),normal=(0,0,-1))
    return cq.Workplane(plane).circle(cable_radius).sweep(spine).val()


def cap_screw(length):
    cap = rounded(pin(0,-6,0,5),"<Z",.4)
    return fasteners.recess(cap.fuse(pin(0,0,length,3)),-6,"hex",5,3)


def nut(flats,height,bore):
    blank = cq.Workplane("XY").polygon(6,2*flats/math.sqrt(3)).extrude(height).val()
    return blank.cut(pin(0,-1,height+1,bore))


def skin():
    radius = grip.diameter/2
    end = half-grip.end_relief
    shell = rounded(pin(0,-end,end,radius),"not |Z",1.4).cut(pin(0,-half,half,radius-2.6))
    for sign in (-1,1):
        for offset in (6,8.2):
            shell = shell.cut(cq.Solid.makeTorus(radius+.12,.55,(0,0,sign*(half-offset))))
    hub = pin(0,-end,end,8.6)
    web = block(8,16,-1,1,-end,end)
    ribs = [web.rotate((0,0,0),(0,0,1),angle) for angle in range(0,360,60)]
    shell = shell.fuse(hub,*ribs).clean().cut(pin(0,-half,half,5.35))
    for sign in (-1,1):
        limit = grip.tube/2-.8
        shell = shell.cut(pin(0,*sorted((sign*limit,sign*half)),6.4))
    return shell


def saddle():
    split = release.split/2
    center = release.offset
    rear,front = center-jaw_width/2,center+jaw_width/2
    deck = rounded(block(-12,12,-12,center-split,seat,shoulder),"|Z",3)
    feet = [block(-3,2,low,high,seat-1.3,seat) for low,high in [(-10.5,-7.95),(7.55,10.5)]]
    back = rounded(block(-12,12,rear,center-split,seat-9,shoulder),"|Z",1.3)
    body = deck.fuse(*feet,back).clean().cut(pin(0,seat-1,shoulder+1,5.4))
    cap = rounded(block(-12,12,center+split,front,seat-9,shoulder),"|Z",1.3)
    cutter = (cq.Workplane("XY",origin=(0,center,seat-10)).rect(release.barrel,release.barrel)
              .extrude(20).val().rotate((0,center,0),(0,center,1),45))
    bores = [axial(side*boss_spacing,jaw_level,rear-1,front+1,1.75) for side in (-1,1)]
    return body.cut(cutter,*bores),cap.cut(cutter,*bores)


def handle(add):
    assert grip.length==grip.tube+2*grip.collar
    def place(name,shape,color="metal",kind=BUY):
        add("D_"+name,shape.translate((axis.real,axis.imag,0)),kind,color)

    place("cylindrical_grip",skin(),"handle",PRINT)
    place("core_tube",ring(0,-grip.tube/2,grip.tube/2,5,4))
    for name,sign in (("upper",1),("lower",-1)):
        place(name+"_collar",ring(0,*sorted((sign*grip.tube/2,sign*half)),6,3.2))
    place("standoff",ring(0,seat,head-grip.washer,5,3.2))
    place("upper_washer",ring(0,head-grip.washer,head,9,3.2))
    place("lower_washer",ring(0,nut_face,-seat,6,3.2))
    place("grip_bolt",cap_screw(grip.bolt).mirror("XY").translate((0,0,head)),"graphite")
    place("locknut",nut(10,grip.locknut,3).translate((0,0,nut_face-grip.locknut)),"graphite")
    body,cap = saddle()
    place("release_saddle",body,"body",PRINT)
    place("release_cap",cap,"body",PRINT)
    center = release.offset
    for side in (-1,1):
        xpos = side*boss_spacing
        screw = fasteners.along_y(fasteners.button(3,18),xpos,center+jaw_width/2,jaw_level,-1)
        lock = fasteners.along_y(nut(5.5,2.4,1.5),xpos,center-jaw_width/2,jaw_level,-1)
        place(f"release_screw_{side}",screw,"graphite")
        place(f"release_nut_{side}",lock)
    barrel = pin(center*1j,shoulder-barrel_length,shoulder,release.barrel/2)
    collar = rounded(pin(center*1j,shoulder,shoulder+3,release.shoulder/2),"not |Z",.5)
    place("release_barrel",barrel.fuse(collar),"sleeve")
    plunger = pin(center*1j,shoulder+3,shoulder+4+release.stroke,1.65)
    button = rounded(pin(center*1j,shoulder+4+release.stroke,shoulder+7+release.stroke,6),"not |Z",.65)
    place("release_button",plunger.fuse(button),"trim")
    add("D_release_loop",loop(0),BUY,"graphite")
    socket = ring(0,29.30,34.35,2.7,1.6).cut(block(-3,3,2.15,3,29,29.90))
    plug = pin(0,31.35,34.35,1.45).fuse(pin(0,34.35,plug_radius,2.8))
    for name,item in (("socket",socket),("plug",plug)):
        mounted = item.rotate((0,0,0),(0,1,0),90+release.plug_angle)
        add("A_shutter_release_"+name,mounted.translate((0,lens.register+release.plug_y,0)),BUY,"metal")
