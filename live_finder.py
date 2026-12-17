"""Direct optical RF with a focus-driven daylight reticle."""
import argparse
import json
import math
from functools import partial
from types import SimpleNamespace

import cadquery as cq
import ezdxf
import numpy as np
import shapely as geom

import brightfinder as head
import build
import frame_check
import mask_proof
import reticle
from body import CUT, METAL, PRINT, block, cross
from build_framelines import installed_models
from framelines import bundle, gain, mask, power, spec, verify
from mechanism import OUT, drive, reduction, rf, travel
from mounting import top


folder = OUT/"framelines"/"live"
axis = rf.axis_z
thickness = .18
coat = mask+thickness*reduction
slide = coat+reticle.gap
guide = slide+thickness+.055
tunnel = guide+1.1
half = 11.55
cam_x = -48.
pin_y = 6.
pin_z = 117.
radius = .75
clearance = .025
blade = "C_frame_drive"
selector = ("C_selector","C_follow_pin","C_follow_clip")


def pocket():
    return block(coat-thickness-.04,tunnel+.04,-half-.06,half+.06,axis-12.35,112)


def port(moving):
    offset = reticle.stroke if moving else 0
    aperture = geom.LineString([(0,0),(0,offset)])
    return aperture.buffer(spec.patch_port/2,quad_segs=24)


def prism(profile,xpos,depth):
    outline = list(profile.exterior.coords)[:-1]
    return (cq.Workplane("YZ",origin=(xpos,0,axis)).polyline(outline)
            .close().extrude(depth).val())


def profiles(index):
    upward = (20.,28.6,21.5)[index]
    boundary = geom.box(-half,-9.1,half,upward)
    windows = [port(index==1)]
    if index<2:
        windows.extend(reticle.plates()[index])
    return boundary,windows


def patterned(index,xpos,depth):
    boundary,windows = profiles(index)
    part = prism(boundary,xpos,depth)
    for window in windows:
        part = part.cut(prism(window,xpos-.1,depth+.2))
    return part


def slot():
    points = [(pin_y-ext,pin_z-axis-reticle.drop(ext)) for ext in reticle.steps]
    return geom.LineString(points).buffer(radius+clearance,quad_segs=24).simplify(.0006)


def linkage():
    plate = block(cam_x,cam_x+1.5,-10,27,110.85,119.)
    plate = plate.cut(prism(slot(),cam_x-.1,1.7))
    center = drive.tab_x
    upright = block(center-3,center+3,25,27,top,118)
    tie = block(cam_x,center+3,25,27,112,118)
    return plate.fuse(tie,upright).clean()


def add_parts(add):
    add("C_tracks",patterned(0,coat-thickness,thickness),CUT,"graphite")
    add("C_selector",patterned(1,slide,thickness),CUT,"coating")
    add("C_diffuser",patterned(2,guide,tunnel-guide),CUT,"trim")
    clip = block(slide+thickness,slide+thickness+1.15,3.5,8.5,115.1,119.1)
    axle = cross(pin_y,pin_z,slide+thickness,cam_x+1.9,radius)
    add("C_follow_clip",clip.cut(axle),METAL,"sleeve")
    add("C_follow_pin",axle,METAL,"brass")
    add(blade,linkage(),METAL,"arm")
    rail = block(cam_x-1.45,cam_x+2.95,-11,17,110.5,112.7)
    rail = rail.cut(block(cam_x-.08,cam_x+1.58,-12,18,110.78,113))
    add("C_frame_rail",rail,PRINT,"body")


reticle_head = SimpleNamespace(pocket=pocket,add_parts=add_parts,tunnel=tunnel)


def pose(camera,extension):
    result = build.pose(camera,extension)
    for name in (blade,*selector):
        part,kind,color = camera[name]
        offset = (0,extension,0) if name==blade else (0,0,-reticle.drop(extension))
        result[name] = part.translate(offset),kind,color
    return result


def artwork():
    for index,name in enumerate(("tracks","selector","diffuser","drive")):
        drawing = ezdxf.new("R2010",units=ezdxf.units.MM)
        model = drawing.modelspace()
        if index==3:
            outlines = [geom.box(-10,110.85-axis,27,119-axis),slot()]
        else:
            stock,cuts = profiles(index)
            outlines = [stock,*cuts]
        for outline in outlines:
            model.add_lwpolyline(list(outline.exterior.coords)[:-1],close=True)
        output = folder/(name+".dxf")
        drawing.saveas(output)
        loaded = ezdxf.readfile(output)
        assert loaded.units==ezdxf.units.MM and len(loaded.modelspace())==len(outlines)
        for entity,shape in zip(loaded.modelspace(),outlines):
            assert entity.closed and abs(abs(ezdxf.math.area(entity.get_points("xy")))-shape.area)<1e-6
    mask_proof.export(folder,[profiles(0),profiles(1)])


def trace(parts):
    probe = frame_check.locator([shape for name,shape in parts.items() if name.startswith("C_")
                                and name not in ("C_L11744_core","C_first_surface","C_cube")])
    for ray in np.exp(2j*math.pi*np.arange(48)/48)*rf.pupil_diameter/2*gain:
        start = (head.far_face+.001,ray.real,axis+ray.imag)
        stop = (head.right-2,ray.real,axis+ray.imag)
        assert not probe(start,stop),(start,stop)
    return 48


def optical_check(camera,close):
    report = reticle.check()
    report["straight_patch_rays"] = sum(trace({name:item[0] for name,item in parts.items()})
                                        for parts in (camera,close))
    exempt = ("C_tracks","C_selector","C_diffuser","C_cube","C_L3857_gauge")
    overlay = frame_check.locator([item[0] for name,item in camera.items()
                                  if name.startswith("C_") and name not in exempt])
    fixed,moving = reticle.plates()
    transmission = 0
    rays = 0
    for ext in reticle.steps:
        for index,opening in enumerate(reticle.visible(ext)):
            center = complex(*opening.centroid.coords[0])
            assert geom.contains_xy(fixed[index],center.real,center.imag)
            for pupil in np.exp(2j*math.pi*np.arange(16)/16)*spec.full_field_pupil/2:
                projected = center+reticle.gap*(center-bundle(center,0,pupil))/power
                assert geom.contains_xy(moving[index],projected.real,projected.imag+reticle.drop(ext))
                transmission += 1
            for ypos,zpos in geom.get_coordinates(opening.minimum_rotated_rectangle)[:4]:
                mark = complex(ypos,zpos)
                for pupil in np.exp(2j*math.pi*np.arange(8)/8)*spec.full_field_pupil/2:
                    path = list(frame_check.through_cube(mark,pupil,True))
                    for first,last in zip(path,path[1:]):
                        assert not overlay(first,last),(ext,mark,pupil,first,last)
                    rays += 1
    report["mark_rays"] = rays
    report["through_both_patterns"] = transmission
    return report


def motion_check(camera):
    profile = slot()
    minimum = math.inf
    for ext in np.linspace(0,travel,1401):
        point = geom.Point(pin_y-ext,pin_z-axis-reticle.drop(ext))
        assert profile.contains(point)
        minimum = min(minimum,point.distance(profile.boundary)-radius)
    assert minimum>.02
    moving = camera[blade][0]
    pickup = camera["A_pushrod"][0]
    assert moving.distance(pickup)<1e-6
    report = {"min_pin_clearance_mm":minimum,"selector_travel_mm":reticle.stroke}
    for name in ("C_frame_rail","C_shell_upper","C_shell_lower"):
        clearance_mm = min(moving.translate((0,ext,0)).distance(camera[name][0]) for ext in (0,7,14))
        assert clearance_mm>.04,(name,clearance_mm)
        report[name+"_gap_mm"] = clearance_mm
    return report


def generate(cameras=False):
    assert __debug__
    folder.mkdir(exist_ok=True,parents=True)
    verify()
    camera = build.scene(partial(head.optics,reticle=reticle_head),head.platforms)
    close = pose(camera,travel)
    print("Solids",len(camera),flush=True)
    report = motion_check(camera)
    print(report,flush=True)
    report.update(optical_check(camera,close))
    print(report,flush=True)
    for suffix,parts in (("",camera),("_near",close)):
        for label,include in (("Toyo","ABCD"),("Lomo","ACDL")):
            selected = {key:item for key,item in parts.items() if key[0] in include}
            report[label+suffix] = build.overlap_check(selected,0,extra_only=label=="Lomo")
        finder = {name:item for name,item in parts.items() if name.startswith(("C_","A_pickup","A_pushrod"))}
        build.assembly(finder,"coupled"+suffix,folder=folder)
    artwork()
    (folder/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
    if cameras:
        installed_models(folder,camera,close)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras",action="store_true",help="Export complete camera STEPs for both backs")
    generate(parser.parse_args().cameras)
