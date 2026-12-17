"""A stationary track plate and a vertically travelling selector in the same focal plane."""
import math
from functools import lru_cache

import numpy as np
import shapely as geom
from shapely.affinity import translate

from framelines import frame, travel


stroke = 2.95
gap = .025


def upper(extension):
    outline = frame("Toyo",extension)
    return outline.center.imag+outline.half.imag


def drop(extension):
    return stroke*(upper(0)-upper(extension))/(upper(0)-upper(travel))


def targets(extension):
    phase = drop(extension)/stroke
    toyo = frame("Toyo",extension)
    lomo = frame("Lomo",extension)
    for point in toyo.corners():
        inward = -math.copysign(1,point.real)
        width = .10 if point.imag>0 else .29
        yield point,point+width*inward
    for side in (-1,1):
        for height in (-1,1):
            xpos = side*((2.27+.78*phase) if height>0 else (1.92+1.05*phase))
            center = complex(xpos,toyo.center.imag+height*toyo.half.imag)
            width = .025 if height>0 else .18
            yield center-width/2,center+width/2
    for side in (-1,1):
        point = complex(lomo.center.real+side*lomo.half.real,-.23-2.85*phase)
        yield point+.043j,point-.043j
    for sign in (-1,1):
        height = lomo.center.imag+sign*lomo.half.imag
        for xpos,delta in [(-4.18+phase*.55,.12),(5.9-phase*1.6,-.29)]:
            yield complex(xpos,height),complex(xpos+delta,height)


def openings(moving):
    for index,track in enumerate(zip(*(targets(ext) for ext in steps))):
        points = np.array(track)+moving*1j*shifts[:,None]
        perimeter = np.r_[points[:,0],points[::-1,1]]
        radius = (.055 if index<4 else .040) if index<8 else .049
        opening = geom.Polygon(np.column_stack((perimeter.real,perimeter.imag)))
        yield opening.buffer(radius,quad_segs=3).simplify(.001)


steps = np.linspace(0,travel,57)
shifts = np.array([drop(ext) for ext in steps])


@lru_cache
def plates():
    return list(openings(False)),list(openings(True))


def visible(extension):
    fixed,moving = plates()
    return geom.intersection(fixed,[translate(slot,yoff=-drop(extension)) for slot in moving])


def check():
    fixed,moving = plates()
    count = len(fixed)
    clearance = math.inf
    for index,slot in enumerate(moving):
        sweeps = [translate(slot,yoff=-offset) for offset in np.linspace(0,stroke,121)]
        for other,track in enumerate(fixed):
            if index!=other:
                reserve = geom.distance(track,sweeps).min()-stroke/240
                assert reserve>.02,(index,other,reserve)
                clearance = min(clearance,reserve)
    residual = np.zeros(count)
    area = math.inf
    stations = np.linspace(0,travel,1401)
    for extension in stations:
        patches = visible(extension)
        assert len(patches)==count and all(mark.geom_type=="Polygon" for mark in patches)
        area = min(area,geom.area(patches).min())
        assert area>.003,(area,extension)
        centers = geom.get_coordinates(geom.centroid(patches))
        desired = np.mean(list(targets(extension)),axis=1)
        residual = np.maximum(residual,abs(centers[:,0]+1j*centers[:,1]-desired))
    return {"stations":len(stations),"patches":count,"minimum_lit_mm2":area,
            "wrong_track_clearance_mm":clearance,"centroid_error_mm":residual.tolist()}


if __name__=="__main__":
    print(check())
