"""Continuous bright frames: screen in the foil conjugate, patch folded over the screen."""
import argparse
import json
import math
from functools import partial
from types import SimpleNamespace

import numpy as np

import brightfinder as head
import build
import frame_check
from body import BUY, PRINT, block, cross
from build_framelines import installed_models
from framelines import backs, frame, gain, mask, spec, strokes, verify
from mechanism import OUT, drive, head_shift, rf, travel
from mounting import rod_x, top


folder = OUT/"framelines"/"live"
pitch = 23.4/240
counts_per_mm = 512
last_tick = travel*counts_per_mm
axis = rf.axis_z
start = mask-5.4
finish = mask+5.4
rise = 16.6
cover = .45
surface = mask-cover/rf.splitter_index
folds = [(start,axis,135),(start,axis+rise,-45),(finish,axis+rise,45),(finish,axis,-135)]


def reflector(xpos,height,angle,extra=0):
    stock = block(-2.1-extra,2.1+extra,-1.6-extra,1.6+extra,-extra,.5+extra)
    return stock.rotate((0,0,0),(0,1,0),angle).translate((xpos,0,height))


def panel(extra=0):
    return block(surface-extra,surface+1.5+extra,-13.08-extra,16.14+extra,axis-13.08-extra,axis+13.08+extra)


def pocket():
    relief = panel(.20).fuse(block(surface-.2,surface+1.7,15,21,axis-9,axis+9))
    for station in (start,finish):
        relief = relief.fuse(block(station-1.45,station+1.45,-1.45,1.45,axis,axis+rise))
    for pose in folds:
        relief = relief.fuse(reflector(*pose,.12))
    return relief.fuse(cross(0,axis+rise,start,finish,1.40)).clean()


def service_lid(body,add):
    def cutout(extra):
        return block(start-3.5-extra,finish+3.5+extra,-4-extra,4+extra,axis+rise,112)
    add("C_shell_relay_lid",body.intersect(cutout(0)),PRINT,"body")
    return body.cut(cutout(.10))


def add_parts(add):
    add("C_LCD",panel(),BUY,"graphite")
    for index,pose in enumerate(folds):
        add(f"C_relay_{index}",reflector(*pose),BUY,"mirror")
    add("A_pickup_scale",block(rod_x-2.5,rod_x+2.5,11,37,top,top+1),BUY,"trim")
    center = drive.tab_x
    read = 31-head_shift.imag
    add("C_encoder",block(center-4,center+4,read-4,read+4,top+1.7,top+3.7),BUY,"coating")
    add("C_encoder_bridge",block(center-5,center+5,rf.front,read+6,top+3.7,top+6.7),PRINT,"sleeve")


def pixels(extension):
    def address(point):
        return round(119.5-point.imag/pitch),round(119.5+point.real/pitch)
    return [[(*address(first),*address(last)) for first,last in strokes(name,extension)] for name in backs]


def transitions():
    table = []
    worst = dict.fromkeys(backs,0.)
    for count in range(last_tick+1):
        extension = count/counts_per_mm
        current = pixels(extension)
        for name,pattern in zip(backs,current):
            half = frame(name,extension).half
            for (col1,row1,col2,row2),(first,last) in zip(pattern,strokes(name,extension)):
                assert 0<min(col1,col2,row1,row2) and max(col1,col2,row1,row2)<239
                for column,row,ideal in ((col1,row1,first),(col2,row2,last)):
                    error = complex(row-119.5,119.5-column)*pitch-ideal
                    assert max(abs(error.real),abs(error.imag))<pitch*.500001
                    worst[name] = max(worst[name],abs(error.real)/(2*half.real),abs(error.imag)/(2*half.imag))
        if not table or table[-1][1]!=current:
            table.append((count,current))
    return table,worst


def export_positions(table):
    with (folder/"positions.inc").open("w") as stream:
        print(f"constexpr int counts_per_mm = {counts_per_mm};",file=stream)
        print(f"constexpr int last_tick = {last_tick};",file=stream)
        print("constexpr Pattern positions[] = {",file=stream)
        for count,frames in table:
            rectangles = []
            for pattern in frames:
                for col1,row1,col2,row2 in pattern:
                    assert col1==col2 or row1==row2
                    rectangles.append((min(col1,col2),min(row1,row2),abs(col2-col1)+1,abs(row2-row1)+1))
            assert len(rectangles)==16
            marks = ",".join("{%d,%d,%d,%d}" % rectangle for rectangle in rectangles)
            print("    {%d,{%s}}," % (count,marks),file=stream)
        print("};",file=stream)


def trace(parts,table):
    probe = frame_check.locator([shape for name,shape in parts.items() if name.startswith("C_")
                                and not name.startswith(("C_relay_","C_L11744","C_first_surface","C_cube"))])
    count = 0
    for ray in np.exp(2j*math.pi*np.arange(48)/48)*rf.pupil_diameter/2*gain:
        point = np.array([head.far_face+.001,ray.real,axis+ray.imag])
        direction = np.array([1.,0.,0.])
        for xpos,height,angle in folds:
            normal = np.array([math.sin(math.radians(angle)),0.,math.cos(math.radians(angle))])
            center = np.array([xpos,0.,height])
            forward = direction@normal
            assert forward>0
            distance = ((center-point)@normal)/forward
            hit = point+distance*direction
            assert distance>0 and abs(hit[1])<1.6 and np.linalg.norm(hit-center)<2.1
            assert not probe(point,hit),(point,hit)
            point = hit
            direction = direction-2*forward*normal
        stop = point+direction*(head.right-2-point[0])
        assert np.linalg.norm(stop-[head.right-2,ray.real,axis+ray.imag])<1e-6
        assert not probe(point,stop)
        count += 1
    overlay = frame_check.locator([shape for name,shape in parts.items() if name.startswith("C_")
                                  and name not in ("C_LCD","C_cube","C_L3857_gauge")])
    marks = 0
    samples = set()
    for _,frame_pixels in table:
        for pattern in frame_pixels:
            for col1,row1,col2,row2 in pattern:
                for column,row in ((col1,row1),(col2,row2)):
                    for side in (-.5,.5):
                        for edge in (-.5,.5):
                            samples.add(complex(row+side-119.5,119.5-column+edge))
    for point in sorted(samples,key=lambda pair:(pair.real,pair.imag)):
        mark = point*pitch
        for pupil in np.exp(2j*math.pi*np.arange(16)/16)*spec.full_field_pupil/2:
            path = list(frame_check.through_cube(mark,pupil,True))
            for first,last in zip(path,path[1:]):
                assert not overlay(first,last),(mark,pupil,first,last)
            marks += 1
    return {"patch_rays":count,"screen_pixel_corner_rays":marks,"extra_patch_path_mm":2*rise}


def generate(cameras=False):
    assert __debug__
    folder.mkdir(exist_ok=True,parents=True)
    verify()
    table,worst = transitions()
    camera = build.scene(partial(head.optics,relay=relay),head.platforms)
    close = build.pose(camera,travel)
    report = trace({name:item[0] for name,item in camera.items()},table)
    report.update(encoder_positions=last_tick+1,display_patterns=len(table),max_rounding_fraction=worst)
    print(report,flush=True)
    for suffix,parts in (("",camera),("_near",close)):
        for label,include in (("Toyo","ABCD"),("Lomo","ACDL")):
            selected = {key:item for key,item in parts.items() if key[0] in include}
            report[label+suffix] = build.overlap_check(selected,0,extra_only=label=="Lomo")
        finder = {name:item for name,item in parts.items() if name.startswith("C_") or name.startswith(
                  ("A_pickup","A_pushrod"))}
        build.assembly(finder,"coupled"+suffix,folder=folder)
    scale = camera["A_pickup_scale"][0].BoundingBox()
    reader = camera["C_encoder"][0].BoundingBox()
    assert scale.ymin+travel<reader.ymin and scale.ymax>reader.ymax
    assert reader.zmin>scale.zmax and abs(reader.center.x-scale.center.x)<1e-5
    report["encoder_air_gap_mm"] = reader.zmin-scale.zmax
    report["encoder_counts_per_mm"] = counts_per_mm
    report["display_pitch_mm"] = pitch
    (folder/"verification.json").write_text(json.dumps(report,indent=2)+"\n")
    export_positions(table)
    if cameras:
        installed_models(folder,camera,close)


relay = SimpleNamespace(pocket=pocket,add_parts=add_parts,tunnel=finish,service_lid=service_lid)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras",action="store_true",help="Export complete camera STEPs for both backs")
    generate(parser.parse_args().cameras)
