import vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image
from body import COLORS
from mechanism import OUT, drive, head_shift, mirror
from cassette import spring_path


def spring_mesh(shape):
    center = head_shift+mirror
    offset = shape.BoundingBox().zmin-71.1
    points = vtk.vtkPoints()
    path = spring_path(0).sample(600)[0]
    line = vtk.vtkCellArray()
    line.InsertNextCell(len(path))
    for sample in path:
        line.InsertCellPoint(points.InsertNextPoint(center.real+sample.x,center.imag+sample.y,offset+sample.z))
    axis = vtk.vtkPolyData()
    axis.SetPoints(points)
    axis.SetLines(line)
    tube = vtk.vtkTubeFilter()
    tube.SetInputData(axis)
    tube.SetRadius(drive.spring_wire/2)
    tube.SetNumberOfSides(24)
    tube.CappingOn()
    tube.Update()
    return tube.GetOutput()


def stage(parts,size,film=False):
    actors = {}
    display = vtk.vtkRenderer()
    display.SetBackground(.94,.95,.96)
    display.SetBackground2(1,1,1)
    display.GradientBackgroundOn()
    display.SetUseFXAA(True)
    display.SetUseSSAO(True)
    display.SetSSAORadius(6)
    display.SetSSAOBias(.45)
    display.SetSSAOKernelSize(24 if film else 128)
    display.SetSSAOBlur(True)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.SetSize(*size)
    window.SetMultiSamples(0 if film else 4)
    window.AddRenderer(display)
    for name,(shape,_,color) in parts.items():
        if name=="C_torsion_return":
            mesh = spring_mesh(shape)
        else:
            mesh = shape.toVtkPolyData(.025,.16,True) if film else shape.toVtkPolyData(.003,.08,True)
        mesh.SetLines(vtk.vtkCellArray())
        mesh.SetVerts(vtk.vtkCellArray())
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(mesh)
        mapper.ScalarVisibilityOff()
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        style = actor.GetProperty()
        rgb = COLORS[color][1:]
        style.SetColor(*(int(rgb[index:index+2],16)/255 for index in [0,2,4]))
        metal = color in ("saddle","metal","arm","cam","hardware","trim","brass")
        style.SetInterpolationToPhong()
        style.SetAmbient(.17)
        style.SetDiffuse(.86)
        style.SetSpecular(.42 if metal else .12)
        style.SetSpecularPower(34 if metal else 23)
        if color in ("coating","glass"):
            style.SetSpecular(.5)
            style.SetSpecularPower(60)
        if color=="glass":
            style.SetOpacity(.82)
        display.AddActor(actor)
        actors[name] = actor
    lights = vtk.vtkLightKit()
    lights.SetKeyLightAzimuth(40)
    lights.SetKeyLightElevation(47)
    lights.SetKeyLightIntensity(.92)
    lights.AddLightsToRenderer(display)
    return actors,display,window


def aim(display,direction,look,span):
    camera = display.GetActiveCamera()
    camera.SetFocalPoint(*look)
    camera.SetPosition(*(np.array(look)+400*np.array(direction)))
    camera.SetViewUp(0,0,1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(span/2)
    display.ResetCameraClippingRange()


def capture_frame(window,size):
    window.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.ReadFrontBufferOff()
    capture.Update()
    rgb = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
    return Image.fromarray(rgb.reshape(size[1],size[0],3)[::-1])


def render(parts, target, direction, look, span, size):
    actors,display,window = stage(parts,size)
    aim(display,direction,look,span)
    capture_frame(window,size).save(OUT/target)
    window.Finalize()
