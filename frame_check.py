"""Screen nominal pupil bundles against the actual bright-frame solids."""
import math

import cadquery as cq
import numpy as np
import vtk

import accuracy
import brightfinder as head
from finder import axis, left, right
from framelines import (backs, bundle, frame, front, gain, mask, power, scale, spacing,
                        spec, stations, strokes)
from mechanism import (cube_x, cube_y, eye_plane, head_shift, lens, motion, rf, travel)


def locator(shapes):
    combined = cq.Compound.makeCompound(shapes)
    local = combined.translate((-head_shift.real,-head_shift.imag,0))
    mesh = local.toVtkPolyData(.005,.06,True)
    tree = vtk.vtkStaticCellLocator()
    tree.SetDataSet(mesh)
    tree.BuildLocator()
    def hit(start,stop):
        point = [0.]*3
        if tree.IntersectWithLine(start,stop,1e-7,vtk.mutable(0.),point,[0.]*3,vtk.mutable(0),vtk.mutable(0)):
            return point
    return hit


def offset(point,station,lateral=False):
    if lateral:
        return station,point.real,axis+point.imag
    return left+point.real,station,axis+point.imag


def verify_foil(foil,extension):
    probe = locator([foil.translate((head_shift.real,head_shift.imag,0))])
    count = 0
    assert not probe(offset(0,mask-.1,True),offset(0,head.guide+.1,True))
    assert probe(offset(2.5,mask-.1,True),offset(2.5,head.guide+.1,True))
    for name in backs:
        for start,stop in strokes(name,extension):
            for mark in np.linspace(start,stop,5):
                for pupil in np.exp(2j*math.pi*np.arange(12)/12)*spec.full_field_pupil/2:
                    slope = (mark-bundle(mark,0,pupil))/power
                    entry = offset(mark-.01*slope,mask-.01,True)
                    exit_point = offset(mark+(spec.mask_thickness+.01)*slope,head.guide+.01,True)
                    assert not probe(entry,exit_point),(extension,name,mark,pupil)
                    count += 1
    return count


def through_cube(mark,pupil,fold):
    eye = eye_plane-spec.relief-spec.eye_CT*(1-1/spec.eye_index)
    entry = bundle(mark,rf.eye_gap,pupil)
    yield offset(pupil,eye)
    yield offset(pupil+(eye_plane-spec.eye_CT-eye)*mark/power,eye_plane-spec.eye_CT)
    yield offset(bundle(mark,0,pupil),eye_plane)
    yield offset(entry,-cube_y/2)
    if fold:
        slope = (mark-bundle(mark,0,pupil))/(power*rf.splitter_index)
        depth = (entry.real+cube_y/2)/(1-slope.real)
        crossing = entry+depth*slope
        assert abs(crossing.real)<min(cube_x,cube_y)/2 and 0<depth<cube_y
        yield offset(crossing,depth-cube_y/2)
        exit_height = bundle(mark,rf.eye_gap+(cube_x+cube_y)/(2*rf.splitter_index),pupil)
        yield offset(exit_height,left+cube_x/2,True)
        yield offset(mark,mask,True)
    else:
        yield offset(bundle(mark,rf.eye_gap+cube_y/rf.splitter_index,pupil),cube_y/2)
        height = bundle(mark,spacing,pupil)
        yield offset(height,front)
        yield offset(height+(spec.bezel_front-front)*mark/scale,spec.bezel_front)


def path_check(parts):
    transparent = {"C_L11737_gauge","C_L3857_gauge","C_cube","C_frame_foil","C_frame_guide"}
    fixed = [shape for name,shape in parts.items() if name.startswith("C_") and name not in transparent
             and shape.BoundingBox().xmin<left+head_shift.real+25]
    direct = locator(fixed)
    folded = locator(fixed+[parts["C_L11737_gauge"]])
    centered = locator([shape for name,shape in parts.items() if name.startswith("C_")
                        and name not in {"C_cube","C_L11744_core","C_first_surface"}])
    directions = np.r_[0,np.exp(2j*math.pi*np.arange(12)/12)]
    for pupil in directions*rf.pupil_diameter/2:
        start = offset(pupil*gain,head.far_face+.001,True)
        stop = offset(pupil*gain,right-2,True)
        assert not centered(start,stop),(start,stop)
    counts = {"direct":0,"folded":0}
    for extension in stations:
        for name in backs:
            for start,stop in strokes(name,extension):
                for mark in np.linspace(start,stop,5):
                    for pupil in directions*spec.full_field_pupil/2:
                        for fold,probe in ((True,folded),(False,direct)):
                            path = list(through_cube(mark,pupil,fold))
                            for first,last in zip(path,path[1:]):
                                obstruction = probe(first,last)
                                assert not obstruction,(extension,name,mark,pupil,fold,obstruction)
                            counts["folded" if fold else "direct"] += 1
    return counts


def external_probe(parts,name):
    gate = "B" if name=="Toyo" else "L"
    shapes = [part for key,part in parts.items() if key[0] in "ACD"+gate
              and part.BoundingBox().ymax>spec.bezel_front+head_shift.imag+.001]
    probe = locator(shapes)
    def blocked(mark):
        height = bundle(mark,spacing,0)
        start = offset(height+(spec.bezel_front+.001-front)*mark/scale,spec.bezel_front+.001)
        stop = offset(height+(200-front)*mark/scale,200)
        return probe(start,stop) is not None
    return blocked


def occlusion(parts):
    """Sample the full scene perimeter beyond the bezel, including the taking lens."""
    report = {}
    for name in backs:
        for extension in (0,travel):
            blocked = external_probe(parts[extension],name)
            outline = frame(name,extension)
            edges = {}
            for edge,direction in (("top",1j),("bottom",-1j),("left",-1),("right",1)):
                count = 0
                for fraction in np.linspace(-1,1,201):
                    unit = direction+(fraction if direction.imag else fraction*1j)
                    mark = outline.center+complex(unit.real*outline.half.real,unit.imag*outline.half.imag)
                    count += blocked(mark)
                edges[edge] = count
            report[f"{name}_{extension}mm"] = edges
    return report


def focus(cassette):
    grid = np.linspace(0,travel,1401)
    state = motion(grid)
    force,loads = accuracy.load_screen(cassette,state)
    flex = accuracy.compliance(cassette,state,force)["combined_mm"]
    curve,_,_ = accuracy.recover(cassette,grid)
    result = accuracy.trim_screen(cassette,grid,curve,flex,loads["gravity_Nmm"],magnification=gain)
    stress = accuracy.trim_screen(cassette,grid,curve,1.5*flex,magnification=gain)
    assert result["within_limit"] and stress["within_limit"]
    return {"gain":gain,"blur_limit_mm":lens.blur_limit,"cases":result["cases"],
            "residual_mm":result["residual_mm"],"at_1.5x_flex_mm":stress["residual_mm"],
            "return_margin_N":result["adjusted_drive"]["return_95_percent_spring_with_extra_drag_N"]}
