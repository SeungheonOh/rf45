import vtk
import numpy as np
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image
from body import COLORS
from build import scene, loading_pose, assembly
from holder import slide_view
from mechanism import OUT, drive, head_shift, mirror, motion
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


def cartridge(parts):
    drive = {key:item for key,item in parts.items() if key.startswith(
        ("C_flush_service","C_rocker","C_input","C_output","C_park","C_profile","C_spindle","C_torsion",
         "C_bearing","C_pivot","C_mirror","C_fulcrum","C_bridge","C_yaw","C_first_surface"))}
    assembly(drive,"cassette","C")
    stage_parts = {name:item for name,item in drive.items() if name.startswith(("C_yaw_","C_first_surface"))}
    assembly(stage_parts,"mirror_trim","C")
    axis = head_shift+mirror
    render(stage_parts,"mirror_trim.png",(1,-1,0),(axis.real,axis.imag,91.15),24,(1800,1200))
    contact = head_shift+motion(0).pickup
    input_parts = {name:item for name,item in drive.items() if name.startswith(("C_input_","C_rocker"))}
    render(input_parts,"lever_trim.png",(.35,1,.88),(contact.real+4,contact.imag,74),17,(1350,900))
    layers = {"C_first_surface":11,"C_yaw_V":-6}
    spread = {}
    for name,(solid,kind,color) in stage_parts.items():
        distance = layers.get(name,0)/np.sqrt(2)
        spread[name] = (solid.translate((-distance,distance+(6 if name=="C_yaw_lock" else 0),0)),kind,color)
    render(spread,"mirror_stack.png",(1,.56,.27),(axis.real-1,axis.imag+1,91),30,(1650,1100))
    exploded = {}
    for key,(solid,kind,color) in drive.items():
        offset = 8
        if key=="C_flush_service_cover":
            offset = -6
        elif key.startswith("C_bridge_screw"):
            offset = -20
        elif key.startswith("C_bridge_spacer") or "_foot_MR74" in key:
            offset = -1
        elif "upper_MR74" in key:
            offset = 17
        elif key=="C_bearing_bridge":
            offset = 26
        elif key.startswith(("C_yaw","C_first_surface")):
            offset = 35
        elif key=="C_torsion_return":
            offset = 3
        elif key=="C_profile_cam":
            offset = 12
        exploded[key] = (solid.translate((0,9 if key=="C_yaw_lock" else 0,offset)),kind,color)
    render(exploded,"cassette.png",(.30,-1,.51),(39,-6,88),95,(2000,1200))


def main():
    parts = scene(0)
    instant = scene(0,instant=True)
    cartridge(parts)
    render(parts,"camera.png",(.64,1,.4),(24,29,34),243,(1900,1500))
    render({name:part for name,part in parts.items() if name.startswith("A_")},
           "nikon.png",(.72,1,.51),(0,79,11),123,(1570,1190))
    render(parts,"shoulder.png",(.64,1,.4),(83,0,63),43,(1260,870))
    render(parts,"rear.png",(1,-1.42,.58),(16,37,22),243,(1700,1250))
    core = {key:value for key,value in parts.items() if key.startswith(("C_","A_pickup","A_pushrod")) and
            not key.startswith(("C_flush","C_saddle","C_fork","C_shell","C_main_gasket","C_bezel","C_aux_shim",
                                "C_window_surround","C_eye_surround"))}
    render(core,"linkage.png",(-.25,1,1.12),(13,24,33),205,(1700,1500))
    drive = {key:value for key,value in parts.items() if key.startswith(("A_pushrod","C_profile",
             "C_spindle","C_input","C_output","C_rocker","C_park","C_fulcrum","C_pivot","C_mirror"))}
    render(drive,"drive.png",(.03,-.6,2.5),(41,24,75),109,(1600,1050))
    render({key:value for key,value in parts.items() if key.startswith(("A_pushrod","A_pickup","C_input","C_rocker"))},
           "pickup.png",(-1,.44,.33),(0,34,28),147,(1500,1400))
    render({key:value for key,value in parts.items() if key.startswith("C_") and
            not key.startswith(("C_saddle","C_fork_screw"))},"optical.png",(.21,1,.29),(13,-7,91),80,(2200,810))
    open_view = {key:value for key,value in parts.items() if key.startswith(("B_dark","A_","C_saddle"))}
    render(open_view,"register.png",(.74,-1,.52),(0,32,6),230,(1600,1450))
    opened = {key:value for key,value in loading_pose(parts).items() if key.startswith("B_")}
    render(opened,"toyo_loading.png",(-.37,-1,.38),(-53,14,0),220,(2000,1280))
    render(slide_view(parts,84,"B"),"toyo_holder.png",(-.38,-1,.44),(-55,0,0),176,(1900,1130))
    exploded = {}
    for key,(solid,kind,color) in parts.items():
        if key.startswith("C_") and not key.startswith(("C_saddle","C_fork_screw")):
            amount = ({"C_L6008_blank":20,"C_main_gasket":39,"C_bezel":55}.get(key,0))
            exploded[key] = solid.translate((0,73 if "bezel_screw" in key else amount,0)),kind,color
    render(exploded,"lens_mount.png",(-1,1,.49),(-55,28,91),100,(1780,1250))
    mounts = {name:part for name,part in parts.items() if name.startswith(("D_","C_saddle","A_bolt","A_M65"))}
    render(mounts,"mounts.png",(.65,1,.57),(38,44,22),204,(1700,1350))
    render(parts,"strap_detail.png",(.32,1,.28),(35,51.8,32),58,(1420,940))
    render(parts,"fork_detail.png",(.62,1,.64),(-22,28,69),57,(1500,980))
    render(parts,"finder_junction.png",(-.70,1,.18),(-62,6,66),80,(1380,1050))
    render(instant,"lomo_junction.png",(-.70,1,.18),(-62,6,66),80,(1380,1050))
    render({"C_saddle":parts["C_saddle"]},"saddle.png",(-.55,1,.95),(0,22,22),185,(1200,1200))
    render(instant,"lomo.png",(-1,-.46,.24),(9,27,20),231,(1570,1320))
    render(instant,"lomo_side.png",(-1,0,0),(0,43,21),210,(1050,1400))
    render(instant,"lomo_rear.png",(-.90,-1,.45),(10,30,21),248,(1740,1350))
    render({key:part for key,part in instant.items() if key.startswith("L_Graflok_")},
           "lomograflok.png",(-.61,-1,-.40),(0,0,0),169,(1600,1140))
    render({key:part for key,part in instant.items() if key.startswith(("L_short","L_keeper"))},
           "lomo_seat.png",(-.66,-1,.64),(0,31,0),218,(1300,1200))


if __name__=="__main__":
    main()
