"""Pilot geometry in the virgin print, and the embedded metal envelope after setting."""
import cadquery as cq

from mechanism import CFG


kit = CFG.heatsets
front = (0,-1,0)
rear = (0,1,0)
below = (0,0,1)
clamp_depth = 5.90
guide_depth = 4.65


def pilot(spec,origin,direction,depth=None,delta=0.):
    depth = spec.depth if depth is None else depth
    diameter = spec.pilot+delta
    assert spec.thread<diameter<spec.od and depth-spec.length>=2*spec.pitch-1e-6
    lead = (spec.od+.10-diameter)/2
    mouth = cq.Vector(origin)
    axis = cq.Vector(direction)
    stem = cq.Solid.makeCylinder(diameter/2,depth,mouth,axis)
    chamfer = cq.Solid.makeCone(diameter/2+lead,diameter/2,lead,mouth,axis)
    return stem.fuse(chamfer).clean()


def installed(spec,origin,direction):
    outer = cq.Solid.makeCylinder(spec.pilot/2,spec.length,origin,direction)
    inner = cq.Solid.makeCylinder(spec.thread/2,spec.length,origin,direction)
    return outer.cut(inner)


def vertical(site,base):
    return (site.real,site.imag,base)
