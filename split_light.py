"""Compare the split bracket with the saved sleeve, including an inner keep-out sensitivity."""
import argparse
import csv
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.optimize import brentq
from vtk.util.numpy_support import vtk_to_numpy

import illumination as optics
import sleeve_field
from body import axial, bolt_sites
from split_fit import folder, layout


def corner_sheet(target,headings,advances,readings,footnote):
    page = Image.new("RGB",(1490,1270),"#f6f5f0")
    draw = ImageDraw.Draw(page)
    ink = "#193947"
    def label(left,top,caption,size,color=ink):
        draw.text((left,top),caption,font=ImageFont.load_default(size=size),fill=color,anchor="lt")
    label(46,38,"TOYO  /  65     +     MECHANICAL VIGNETTING     /     f/16",22)
    label(46,88,"How much of the upper-right corner is lost?",43)
    label(46,154,"24 x 14 mm crop. Darker means less light. Percentages are loss at the corner, not area of the image.",24)
    for index,name in enumerate(headings):
        label(176+index*433,222,name,29)
    position = optics.stops.index(16)
    cols,rows = round(24/optics.step),round(14/optics.step)
    for row,advance in enumerate(advances):
        index = optics.strokes.index(advance)
        distance = round(optics.subject(advance)/1000,5)
        top = 276+row*291
        label(46,top+96,f"{distance:.3f} m",25)
        scenarios = readings(index,position,rows,cols)
        for column,(loss,field) in enumerate(scenarios):
            left = 176+433*column
            levels = np.rint(237*np.clip(field[::-1],0,1)**(1/2.2)).astype(np.uint8)
            patch = Image.fromarray(levels).resize((384,224),Image.Resampling.BILINEAR)
            page.paste(patch,(left,top))
            draw.rectangle((left,top,left+383,top+223),outline="#bfcacb")
            label(left,top+238,f"{loss:.1f}%   lost",22)
    label(46,1166,footnote,22,"#9e4a23")
    label(46,1210,"Same exposure. External hardware only. No measured lens falloff or internal lens clipping.",21)
    page.save(target/"corners.png")


def comparison(directory,reserved):
    original,previous = optics.baseline()
    points = optics.grid(optics.step).reshape(-1,round(optics.width/optics.step),3)
    def readings(index,position,rows,cols):
        advance = optics.strokes[index]
        case = reserved[index*len(optics.stops)+position]
        assert case["distance_m"]==round(optics.subject(advance)/1000,5) and case["f_number"]==16
        with np.load(directory/f"grid_{index}.npz") as grid:
            split = grid["maps"][0,position,-rows:,-cols:]
        film = points[-rows:,-cols:].reshape(-1,3)
        extra = optics.integrate(film,advance,512)[0,position].reshape(rows,cols)
        prior = (previous[index,position,-rows:,-cols:]/255)**2
        return [(original[index]["iris"][position]["installed"]["corner_loss_pct"],prior),
                (case["split_corner_loss_pct"],split),(case["reserve_corner_loss_pct"],extra)]
    corner_sheet(folder,("Original","Split mount","Split + rear clearance*"),
                 (optics.extension(1000),optics.extension(800),optics.travel),readings,
                 "* Four hypothetical 9.6 mm diameter envelopes projecting 4.3 mm behind the sleeve. Not in the CAD.")


def projection_limit(radius,advance,stop):
    distance = optics.lens.pupil_at_infinity+advance
    pupil = optics.lens.pupil_f4_diameter*2/stop
    def clearance(station):
        scale = station/distance
        across = optics.width*(1-scale)
        up = optics.height*(1-scale)
        gap = min(math.hypot(max(0,abs(xpos)-across),max(0,abs(zpos)-up))
                  for xpos,zpos in bolt_sites(layout.pattern))
        return gap-radius-pupil*scale
    face = layout.insert_face
    if clearance(face)<=0:
        return 0.
    return face-brentq(clearance,0,face)


def reserve(directory):
    optics.load_scene(directory)
    spec = layout.outer
    seat = layout.insert_face
    radius = spec.inner_reserve_diameter/2+spec.reserve_wall
    depth = spec.inner_reserve_depth+spec.reserve_wall
    for xpos,zpos in bolt_sites(layout.pattern):
        keepout = axial(xpos,zpos,seat-depth,seat,radius)
        mesh = keepout.toVtkPolyData(.001,.045,True)
        points = vtk_to_numpy(mesh.GetPoints().GetData()).astype(np.float32)
        faces = vtk_to_numpy(mesh.GetPolys().GetData()).reshape(-1,4)
        optics.mesh_construction.TriangleMesh(optics.scene,points,faces[:,1:].astype(np.int32))
    film = np.array([[optics.tips[0],0,optics.tips[1]]],np.float32)
    rows = []
    for index,advance in enumerate(optics.strokes):
        with np.load(directory/f"grid_{index}.npz") as grid:
            clear = grid["probes"][0,:,-1]
        reserved = optics.integrate(film,advance,16384)[0,:,0]
        assert np.all(reserved<=clear+1e-6)
        for position,stop in enumerate(optics.stops):
            rows.append({"distance_m":round(optics.subject(advance)/1000,5) if advance else "infinity",
                         "extension_mm":round(advance,5),"f_number":stop,
                         "maximum_projection_before_bundle_contact_mm":round(projection_limit(radius,advance,stop),4),
                         "split_corner_loss_pct":optics.loss(clear[position]),
                         "reserve_corner_loss_pct":optics.loss(reserved[position])})
    with (folder/"reserve.csv").open("w",newline="") as stream:
        table = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    comparison(directory,rows)
    return {"outer_envelope_OD_mm":2*radius,"outer_envelope_depth_mm":depth,
            "note":"Four hypothetical opaque cylinders from the sleeve floor toward film. Not part of either STEP."}


def report(directory):
    checks = optics.verify(directory,folder)
    checks["reserve"] = reserve(directory)
    optics.build_report(directory,folder)
    (folder/"optics.json").write_text(json.dumps(checks,indent=2)+"\n")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs",type=int,default=4)
    args = parser.parse_args()
    sleeve_field.main(folder)
    with TemporaryDirectory() as scratch:
        directory = Path(scratch)
        optics.run(directory,args.jobs,folder)
        report(directory)
