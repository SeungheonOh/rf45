"""Left-side direct-hook fit envelope. No purchase SKU is assumed."""
import cadquery as cq
import numpy as np
from scipy.optimize import brentq

from angle_study import cross
from body import pin
from finder import swivel
from mechanism import mirror
from pin_cam import face_width, nose_length, profile
from pin_parts import Trial


def swept_arm(geometry,hook):
    data = geometry.path(profile)
    crest = brentq(lambda value:geometry.path(value).direction.imag,profile[0],profile[-1])
    upper_grid = np.r_[profile[profile<crest],crest]
    upper = geometry.path(upper_grid).outside
    radius = 4.60
    base,turn = radius*np.exp(-2.55j),radius*np.exp(1.27j)
    axis = 1j*data.direction[0]
    lower_end,upper_end = -45+2.25j,-45+8.5j

    def point(site):
        return cq.Vector(site.real+mirror.real,site.imag+mirror.imag,77.05)

    def curve(*sites):
        return cq.Edge.makeBezier(list(map(point,sites)))

    def blend(edge,finish,first,second,guide):
        path = edge._geomAdaptor()
        station = path.LastParameter()
        speed = path.DN(station,1)
        change = path.DN(station,2)
        direction = complex(speed.X(),speed.Y())
        curvature = cross(direction,complex(change.X(),change.Y()))/abs(direction)**3
        direction /= abs(direction)
        vertex = path.Value(station)
        start = complex(vertex.X(),vertex.Y())-mirror
        control = start+direction*(second+1.2j*curvature*first**2)
        return curve(start,start+first*direction,control,guide,finish-12,finish-6,finish)

    working = cq.Edge.makeSpline(list(map(point,data.flank)),parameters=profile.tolist())
    back = cq.Edge.makeSpline(list(map(point,upper)),parameters=upper_grid.tolist())
    edges = [
        working,
        blend(working,lower_end,1.2,2.25,-64+2.76j),
        cq.Edge.makeLine(point(lower_end),point(-27+2.25j)),
        curve(-27+2.25j,-16+2.25j,base-4j*base/radius,base),
        cq.Edge.makeThreePointArc(point(base),point(-1j*radius),point(turn)),
        curve(turn,turn+5j*turn/radius,-13+8.5j,-25+8.5j),
        cq.Edge.makeLine(point(-25+8.5j),point(upper_end)),
        blend(back,upper_end,1.3,5.1,-64+9.10j),
        back,
        cq.Edge.makeEllipse(face_width/2,nose_length,point(data.flank[0]+axis*face_width/2),
                            xdir=(axis.real,axis.imag,0),angle1=0,angle2=180)]
    plate = cq.Solid.extrudeLinear(cq.Wire.assembleEdges(edges),[],(0,0,2))
    return plate.cut(pin(mirror,76,80,2.075),pin(hook,76,80,hole_radius))


wire = .40
outside = 3.50
turns = 35
hole_radius = 1.
inset = hole_radius-wire/2
height = 74.775
reach = 3.875
elbow = .85
tail = 2.35
free = turns*wire+2*tail
rate = 79000*wire**4/(8*(outside-wire)**3*turns)
initial = .5


def action(angle,base,hook):
    arm = (hook-mirror)*np.exp(1j*angle)
    line = base-mirror-arm
    span = abs(line)-2*inset
    tension = initial+rate*(span-free)
    return tension*cross(arm,line)/abs(line),tension,span


def hook_end():
    path = (cq.Workplane("XZ").moveTo(0,-reach).lineTo(0,-elbow)
            .threePointArc((elbow*(1-1/np.sqrt(2)),elbow*(1/np.sqrt(2)-1)),(elbow,0))
            .lineTo(tail+.10,0).wire().val())
    return cq.Workplane("XY",origin=(0,0,-reach)).circle(wire/2).sweep(path).val()


def hooked_spring(base,hook,illustration=False):
    along = (hook-base)/abs(hook-base)
    span = abs(hook-base)-2*inset
    start = base+inset*along
    lower = hook_end()
    upper = lower.rotate((0,0,0),(0,1,0),180).translate((span,0,0))
    assert span>free
    if illustration:
        coils = [cq.Solid.makeTorus((outside-wire)/2,wire/2,(center,0,0),(1,0,0))
                 for center in np.linspace(tail+wire/2,span-tail-wire/2,turns)]
        joins = [cq.Solid.makeCylinder(wire/2,(outside-wire)/2,(site,0,0),(0,0,sign))
                 for site,sign in [(tail,1),(span-tail,-1)]]
        shape = cq.Compound.makeCompound([lower,upper,*joins,*coils])
    else:
        coil = cq.Solid.makeCylinder(outside/2,span-2*tail,(tail,0,0),(1,0,0))
        shape = coil.fuse(lower,upper).clean()
    return swivel(shape,start,np.angle(along)).translate((0,0,height))


class DirectTrial(Trial):
    direct_hooks = True
    arm_shape = staticmethod(swept_arm)
    spring_action = staticmethod(action)
    spring_model = staticmethod(hooked_spring)
