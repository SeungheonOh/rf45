"""External ray comparison for the installed M3 fasteners and flared sleeve."""
import argparse
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from vtk.util.numpy_support import vtk_to_numpy

import illumination as optics
import sleeve_field
from body import axial
from nut_fit import folder, layout, pattern, seat, sites, spec
from split_light import corner_sheet


def compare():
    studies = [optics.baseline(source) for source in (optics.folder,optics.OUT/"M65_split",folder)]
    def readings(index,position,rows,cols):
        return [(frames[index]["iris"][position]["installed"]["corner_loss_pct"],
                 (maps[index,position,-rows:,-cols:]/255)**2) for frames,maps in studies]
    corner_sheet(folder,("Original","Split, no nuts","Flare + M3 nuts"),
                 (optics.extension(700),optics.extension(600),optics.travel),readings,
                 "Same fixed bore, register and film gate. The last column includes all four rear nuts and screw tips.")


def nut_bound(directory):
    optics.load_scene(directory)
    play = (spec.sleeve_bore-3)/2
    radius = spec.nut_AF/math.sqrt(3)+play
    projection = seat-(layout.grip_face+pattern.flange_thickness-spec.inset-spec.screw)
    for xpos,zpos in sites:
        for length,extent in ((spec.nut_height,radius),(projection,spec.sleeve_bore/2)):
            mesh = axial(xpos,zpos,seat-length,seat,extent).toVtkPolyData(.001,.035,True)
            points = vtk_to_numpy(mesh.GetPoints().GetData()).astype(np.float32)
            faces = vtk_to_numpy(mesh.GetPolys().GetData()).reshape(-1,4)[:,1:].astype(np.int32)
            optics.mesh_construction.TriangleMesh(optics.scene,points,faces)
    shifts = []
    for distance in (1000,800,700,600):
        advance = optics.extension(distance)
        index = optics.strokes.index(advance)
        with np.load(directory/f"grid_{index}.npz") as grid:
            installed = grid["probes"][0,:,-1]
        film = np.array([[optics.tips[0],0,optics.tips[1]]],np.float32)
        bound = optics.integrate(film,advance,16384)[0,:,0]
        assert np.all(bound<=installed+1e-6)
        shifts.append({"focus_mm":distance,"nominal_corner_loss_pct":list(map(optics.loss,installed)),
                       "envelope_corner_loss_pct":list(map(optics.loss,bound))})
    return {"scope":"Any nut clock plus screw float within the sleeve. No sleeve decentring, bore tolerance or tilt.",
            "screw_radial_float_mm":round(play,3),"nut_envelope_radius_mm":round(radius,4),
            "stops":optics.stops,"checks":shifts}


def report(directory):
    checks = optics.verify(directory,folder)
    checks["hardware_sensitivity"] = nut_bound(directory)
    optics.build_report(directory,folder)
    compare()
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
