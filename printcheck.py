import json
import numpy as np
import trimesh
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from mechanism import OUT


def thickness(mesh, samples=60000):
    points = vtk.vtkPoints()
    points.SetData(numpy_to_vtk(mesh.vertices,deep=True))
    cells = vtk.vtkCellArray()
    cells.SetData(3,numpy_to_vtkIdTypeArray(mesh.faces.flatten(),deep=True))
    data = vtk.vtkPolyData()
    data.SetPoints(points)
    data.SetPolys(cells)
    locator = vtk.vtkStaticCellLocator()
    locator.SetDataSet(data)
    locator.BuildLocator()
    start,faces = trimesh.sample.sample_surface(mesh,samples,seed=6704)
    normals = mesh.face_normals[faces]
    depth = vtk.mutable(0.)
    hit,local = [0.]*3,[0.]*3
    sub,index = vtk.mutable(0),vtk.mutable(0)
    suspects = []
    for point,normal in zip(start,normals):
        if locator.IntersectWithLine(point-.001*normal,point-1.0*normal,1e-7,depth,hit,local,sub,index):
            if normal@mesh.face_normals[int(index)]<-.8:
                suspects.append([float(depth)*.999+.001,*point])
    return np.array(suspects).reshape(-1,4)


def assess(mesh):
    spots = thickness(mesh)
    return {"rays":60000,"opposed_hits_under_1mm":len(spots),"shell_count":mesh.body_count,
            "smallest_flag_xyz_mm":None if not len(spots) else spots[spots[:,0].argmin(),1:].round(2).tolist(),
            "smallest_flag_mm":None if not len(spots) else round(spots[:,0].min(),4)}


def inspect():
    report = {}
    for path in sorted((OUT/"stl").glob("*.stl")):
        if "chamber" not in path.name and "shell" not in path.name:
            continue
        mesh = trimesh.load_mesh(path)
        result = assess(mesh)
        assert mesh.is_volume and result["shell_count"]==1 and max(mesh.extents)<276
        report[path.stem] = result
    (OUT/"pa12_audit.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)
    assert len(report)==4 and all(row["opposed_hits_under_1mm"]==0 for row in report.values()),"Review thin PA12 walls before quoting"


if __name__=="__main__":
    inspect()
