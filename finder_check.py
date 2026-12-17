"""Sample direct lines of sight from the finder joints to the optics in the exported STEP."""

import json
import math

import numpy as np
import trimesh
import vtk

import audit
from direct import pickup_slot
from finder import axis, left, mirror_bay_half_width, plate_y, right, window_lap, window_reach
from mechanism import OUT, head_shift, mirror, mirror_top, motion, rf, travel
from printcheck import polydata


def obstacles(parts,lift):
    meshes = []
    for name in ("C_shell_lower","C_shell_upper","C_bearing_bridge","C_flush_service_cover",
                 "C_main_gasket","C_bezel"):
        shift = lift if name=="C_shell_upper" else 0
        shape = parts[name].translate((-head_shift.real,-head_shift.imag,shift))
        vertices,faces = shape.tessellate(.005,.055)
        meshes.append(trimesh.Trimesh([point.toTuple() for point in vertices],faces,process=False))
    scene = vtk.vtkStaticCellLocator()
    scene.SetDataSet(polydata(trimesh.util.concatenate(meshes)))
    scene.BuildLocator()
    hit,location = [0.]*3,[0.]*3
    depth,sub,cell = vtk.mutable(0.),vtk.mutable(0),vtk.mutable(0)
    def blocked(start,end):
        return scene.IntersectWithLine(start,end,1.e-7,depth,hit,location,sub,cell)
    return blocked


def optical_targets():
    for extension in np.linspace(0,travel,5):
        tangent = np.exp(1j*(math.pi/4+motion(extension).theta))
        for offset in np.linspace(-rf.mirror_width/2+.1,rf.mirror_width/2-.1,5):
            spot = mirror+offset*tangent
            for level in np.linspace(mirror_top-rf.mirror_height+.1,mirror_top-.1,5):
                yield spot.real,spot.imag,level
    for xpos,half_y,half_z in [(left,7.9,7.4),(left+9,6.4,6.4)]:
        for offset in (-half_y,0,half_y):
            for height in (-half_z,0,half_z):
                yield xpos,offset,axis+height
    for diameter,station in [(rf.main_OD,rf.main_cone_y+rf.main_relief+.1),
                             (rf.main_OD,rf.main_front-.1),(rf.eye_OD,-10.4)]:
        for angle in np.arange(24)*math.pi/12:
            for radius in (diameter/2-.05,diameter/4):
                yield left+radius*math.cos(angle),station,axis+radius*math.sin(angle)


def entries(lift):
    front,back = rf.front+.001,rf.rear-.001
    inner,outer = right-mirror_bay_half_width-4,right+window_reach+4
    bottom = axis-window_reach-window_lap
    level = axis-rf.lap_height
    seam = np.linspace(level-rf.lap_gap+.01,level+lift-.01,3)
    gaps = np.linspace(.01,rf.lap_gap-.01,3)
    slot = pickup_slot().BoundingBox()
    yield "open_pickup",[(xpos,front,height) for xpos in np.linspace(slot.xmin+.01,slot.xmax-.01,9)
                         for height in np.linspace(slot.zmin+.01,slot.zmax-.01,5)]
    yield "front",[(xpos,front,height) for xpos in np.arange(-53.7,95.9,1.2)
                  if xpos<inner-rf.lap_gap or xpos>outer+rf.lap_gap for height in seam]
    returns = [(xpos,front,bottom-gap) for xpos in np.linspace(inner+3,outer-3,23) for gap in gaps]
    for sign,border in ((-1,inner),(1,outer)):
        for gap in gaps:
            returns.extend((border+sign*gap,front,height) for height in np.linspace(bottom+3,level,9))
            returns.extend((border+sign*((3+gap)*math.cos(angle)-3),front,bottom+3-(3+gap)*math.sin(angle))
                           for angle in np.linspace(0,math.pi/2,12))
    yield "window_return",returns
    yield "eyepiece_return",[(left+(12.45+gap)*math.cos(angle),back,axis-(12.45+gap)*math.sin(angle))
                            for angle in np.linspace(.14,math.pi-.14,41) for gap in gaps]
    yield "rear",[(xpos,back,height) for xpos in np.arange(-95.9,95.9,1.4)
                 if abs(xpos-left)>12.45 for height in seam]
    yield "sides",[(side,ypos,height) for side,end in [(-96.001,plate_y),(96.001,rf.front)]
                  for ypos in np.arange(rf.rear+.7,end-.65,.8) for height in seam]
    yield "faceplate",[(left+20.91+gap,front,axis+height) for gap in (0,.115,.23) for height in np.arange(-19,19,.5)]
    yield "cover",[(xpos,ypos,70.49) for ypos in (-13.66,18.56) for xpos in np.arange(-43,88,.5)]
    yield "cover_ends",[(xpos,ypos,70.49) for xpos in (-47.06,91.86) for ypos in np.arange(-10.5,15.5,.5)]


def check():
    lift = .10
    blocked = obstacles(audit.read_parts(OUT/"finder.step"),lift)
    assert not blocked((right,rf.front+.1,axis),(right,0,axis))
    assert blocked((0,rf.front+.1,axis),(0,0,axis))
    targets = list(optical_targets())
    counts = {}
    for name,sources in entries(lift):
        for source in sources:
            for target in targets:
                assert blocked(source,target),(name,source,target)
        counts[name] = len(sources)*len(targets)
    return {"upper_shell_lift_mm":lift,"rays_by_origin":counts,"direct_paths_found":0,
            "scope":"Opaque fixed geometry; open rod port. Excludes intended apertures, transmission, reflections and print errors."}


if __name__=="__main__":
    assert __debug__
    result = check()
    print(sum(result["rays_by_origin"].values()),"direct rays screened")
    (OUT/"checks"/"finder_light.json").write_text(json.dumps(result,indent=2)+"\n")
