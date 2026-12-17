"""Sample direct lines of sight from the finder joints to the optics in the exported STEP."""

import json
import math

import numpy as np
import trimesh
import vtk

import audit
from direct import pickup_slot
from finder import (axis, eye_mouth_radius, eye_recess_depth, eye_recess_radius, left,
                    main_taper, mirror_bay_half_width, plate_y, right, split_level, window_reach)
from mechanism import OUT, head_shift, mirror, mirror_top, motion, pivot, rf, travel
from printcheck import polydata


def obstacles(parts,lift):
    meshes = []
    for name in ("C_shell_lower","C_shell_upper","C_bearing_bridge","C_flush_service_cover",
                 "C_main_gasket","C_bezel","C_pivot_lower_bush","C_pivot_upper_bush","C_fulcrum",
                 "C_mirror_lower_bush","C_mirror_upper_bush","C_spindle"):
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
    for diameter,station in [(rf.main_OD,main_taper(rf.main_OD/2)+.1),
                             (rf.main_OD,rf.main_front-.1),(rf.eye_OD,-10.4)]:
        for angle in np.arange(24)*math.pi/12:
            for radius in (diameter/2-.05,diameter/4):
                yield left+radius*math.cos(angle),station,axis+radius*math.sin(angle)


def entries(lift):
    front,back = rf.front+.001,rf.rear-.001
    inner,outer = right-mirror_bay_half_width,right+window_reach
    seam = split_level+np.array([.1,.5,.9])*lift if lift else [split_level]
    slot = pickup_slot().BoundingBox()
    yield "open_pickup",[(xpos,front,height) for xpos in np.linspace(slot.xmin+.01,slot.xmax-.01,9)
                         for height in np.linspace(slot.zmin+.01,slot.zmax-.01,5)]
    yield "journal_ends",[(site.real+radius*math.cos(angle),site.imag+radius*math.sin(angle),70.49)
                          for site in (pivot,mirror) for angle in np.arange(24)*math.pi/12
                          for radius in (1.997,2.,2.002,2.5,3.49)]
    yield "front",[(xpos,front,height) for xpos in np.arange(-53.7,95.9,.8)
                  if xpos<inner-4 or xpos>outer+4 for height in seam]
    yield "window_edges",[(edge+sign*offset,front,height) for edge,sign in ((inner,-1),(outer,1))
                          for offset in np.linspace(.02,4,41) for height in seam]
    eye_edges = []
    for height in seam:
        edge = math.sqrt(eye_mouth_radius**2-(axis-height)**2)
        rim = math.sqrt(eye_recess_radius**2-(axis-height)**2)
        for sign in (-1,1):
            eye_edges.extend((left+sign*offset,back+eye_recess_depth,height)
                             for offset in np.linspace(edge+.02,rim-.02,37))
            eye_edges.extend((left+sign*offset,back,height)
                             for offset in np.linspace(rim+.02,rim+4,41))
    yield "eyepiece_edges",eye_edges
    yield "rear",[(xpos,back,height) for xpos in np.arange(-95.9,95.9,.8)
                  if abs(xpos-left)>eye_recess_radius+3.8 for height in seam]
    yield "sides",[(side,ypos,height) for side,end in [(-96.001,plate_y),(96.001,rf.front)]
                  for ypos in np.arange(rf.rear+.7,end-.65,.8) for height in seam]
    yield "faceplate",[(left+20.91+gap,front,axis+height) for gap in (0,.115,.23) for height in np.arange(-19,19,.5)]
    yield "cover",[(xpos,ypos,70.49) for ypos in (-13.66,18.56) for xpos in np.arange(-43,88,.5)]
    yield "cover_ends",[(xpos,ypos,70.49) for xpos in (-47.06,91.86) for ypos in np.arange(-10.5,15.5,.5)]


def check(parts,lift):
    blocked = obstacles(parts,lift)
    assert not blocked((right,rf.front+.1,axis),(right,0,axis))
    assert blocked((0,rf.front+.1,axis),(0,0,axis))
    targets = list(optical_targets())
    counts = {}
    paths = {}
    for name,sources in entries(lift):
        for source in sources:
            for target in targets:
                if not blocked(source,target):
                    assert lift and name in ("window_edges","eyepiece_edges"),(name,source,target)
                    paths[name] = paths.get(name,0)+1
        counts[name] = len(sources)*len(targets)
    return {"upper_shell_lift_mm":lift,"rays_by_origin":counts,"direct_paths_found":sum(paths.values()),
            "direct_paths_by_origin":paths}


if __name__=="__main__":
    assert __debug__
    parts = audit.read_parts(OUT/"finder.step")
    result = {"scope":"Opaque fixed geometry; open rod port. Excludes intended apertures, transmission, reflections and print errors."}
    for label,lift in (("seated",0.),("loose_lid",.10)):
        report = check(parts,lift)
        print(label,sum(report["rays_by_origin"].values()),"direct rays screened;",report["direct_paths_by_origin"])
        result[label] = report
    (OUT/"checks"/"finder_light.json").write_text(json.dumps(result,indent=2)+"\n")
