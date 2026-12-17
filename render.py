import vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image
from body import COLORS
from mechanism import OUT, head_shift
import direct as spring


def spring_mesh():
    start,end = spring.spring_eyes(0)
    distance = abs(end-start)
    axis = (end-start)/distance
    radius = (spring.outside-spring.wire)/2
    eye = (spring.eye_id+spring.wire)/2*np.exp(1j*np.linspace(.12,2*np.pi,72))
    turns = np.linspace(0,spring.turns*2*np.pi,1441)
    coil = np.linspace(spring.eye_tail,distance-spring.tail,len(turns))+1j*radius*np.cos(turns)
    bend = np.linspace(0,np.pi/2,32)
    hook = distance-spring.elbow*(1-np.sin(bend))
    flat = start+head_shift+axis*np.r_[eye,spring.eye_tail,coil,distance-spring.tail,hook,distance]
    height = spring.height+np.r_[np.zeros(len(eye)+1),radius*np.sin(turns),0,
                                  spring.elbow*(1-np.cos(bend)),spring.reach]
    points = vtk.vtkPoints()
    line = vtk.vtkCellArray()
    line.InsertNextCell(len(flat))
    for point,level in zip(flat,height):
        line.InsertCellPoint(points.InsertNextPoint(point.real,point.imag,level))
    path = vtk.vtkPolyData()
    path.SetPoints(points)
    path.SetLines(line)
    tube = vtk.vtkTubeFilter()
    tube.SetInputData(path)
    tube.SetRadius(spring.wire/2)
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
        if name=="C_extension_return":
            mesh = spring_mesh()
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
