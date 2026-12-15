import vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image
from body import COLORS
from build import scene
from mechanism import OUT


def render(parts, target, direction, look, span, size):
    display = vtk.vtkRenderer()
    display.SetBackground(1,1,1)
    display.SetUseFXAA(True)
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(True)
    window.SetSize(*size)
    window.SetMultiSamples(4)
    window.AddRenderer(display)
    for name,(shape,_,color) in parts.items():
        mesh = shape.toVtkPolyData(.003,.08,True)
        mapper = vtk.vtkPolyDataMapper()
        mapper.SetInputData(mesh)
        mapper.ScalarVisibilityOff()
        actor = vtk.vtkActor()
        actor.SetMapper(mapper)
        style = actor.GetProperty()
        rgb = COLORS[color][1:]
        style.SetColor(*(int(rgb[index:index+2],16)/255 for index in [0,2,4]))
        style.SetAmbient(.29)
        style.SetDiffuse(.81)
        style.SetSpecular(.17)
        style.SetSpecularPower(32)
        if color=="glass":
            style.SetOpacity(.82)
        display.AddActor(actor)
    lights = vtk.vtkLightKit()
    lights.SetKeyLightAzimuth(40)
    lights.SetKeyLightElevation(47)
    lights.SetKeyLightIntensity(.92)
    lights.AddLightsToRenderer(display)
    camera = display.GetActiveCamera()
    camera.SetFocalPoint(*look)
    camera.SetPosition(*(np.array(look)+400*np.array(direction)))
    camera.SetViewUp(0,0,1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(span/2)
    display.ResetCameraClippingRange()
    window.Render()
    capture = vtk.vtkWindowToImageFilter()
    capture.SetInput(window)
    capture.ReadFrontBufferOff()
    capture.Update()
    rgb = vtk_to_numpy(capture.GetOutput().GetPointData().GetScalars())
    frame = Image.fromarray(rgb.reshape(size[1],size[0],3)[::-1])
    frame.save(OUT/target)
    window.Finalize()


def main():
    parts = scene(0)
    render(parts,"camera.png",(.68,1,.38),(0,33,77),350,(1500,1760))
    core = {key:value for key,value in parts.items() if key.startswith(("C_","A_pickup","A_return")) and
            not key.startswith(("C_deck","C_saddle","C_shell","C_standoff","C_main_shim","C_eye_shim","C_aux_shim"))}
    render(core,"linkage.png",(-.48,1,.86),(0,23,80),202,(2200,1570))
    open_view = {key:value for key,value in parts.items() if key.startswith(("B_","A_","C_saddle")) and
                 not key.startswith(("B_Toyo","B_clamp","B_pad"))}
    render(open_view,"register.png",(.74,-1,.52),(0,32,6),230,(1600,1450))


if __name__=="__main__":
    main()
