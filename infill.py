"""Compare infill fractions on the watertight order meshes, not the bounding boxes."""
import numpy as np
from scipy.ndimage import distance_transform_edt, minimum_filter1d
import trimesh
import vtk
from vtk.util.numpy_support import vtk_to_numpy

from body import layout
from mechanism import OUT, back, lomo, mount
from printcheck import polydata

ORDER = OUT/"order"
LAYER = .20
PERIMETER = 1.60
SKINS = 6


def layers(mesh, pitch):
    spacing = np.array([pitch,LAYER,pitch])
    dims = np.ceil(mesh.extents/spacing).astype(int)
    origin = mesh.bounds[0]+spacing/2
    stencil = vtk.vtkPolyDataToImageStencil()
    stencil.SetInputData(polydata(mesh))
    stencil.SetOutputOrigin(*origin)
    stencil.SetOutputSpacing(*spacing)
    stencil.SetOutputWholeExtent(0,int(dims[0]-1),0,int(dims[1]-1),0,int(dims[2]-1))
    image = vtk.vtkImageStencilToImage()
    image.SetInputConnection(stencil.GetOutputPort())
    image.SetInsideValue(1)
    image.SetOutsideValue(0)
    image.SetOutputScalarTypeToUnsignedChar()
    image.Update()
    voxels = vtk_to_numpy(image.GetOutput().GetPointData().GetScalars()).reshape(tuple(dims[::-1]))
    assert abs(voxels.sum()*spacing.prod()/mesh.volume-1)<.02
    axes = [start+step*np.arange(size) for start,step,size in zip(origin,spacing,dims)]
    return voxels,axes


def estimate(name, receiver, pitch=.20):
    mesh = trimesh.load_mesh(ORDER/"FDM"/(name+".stl"))
    assert mesh.is_volume and mesh.body_count==1
    voxels,(across,depth,height) = layers(mesh,pitch)
    core = minimum_filter1d(voxels,2*SKINS+1,axis=1,mode="constant",cval=0)
    across = across+mesh.extents[0]/2+back.left_edge
    height = (height-mesh.extents[2]/2)[:,None]
    bosses = np.zeros((len(height),len(across)),dtype=bool)
    for xpos,zpos in layout.receiver_sites():
        bosses |= (across-xpos)**2+(height-zpos)**2<=(layout.retention.support_radius+1)**2
    rear = back.holder_thickness-1.5 if receiver is back else lomo.slot_setback
    front = mesh.bounds[1,1]
    seat = mesh.bounds[0,1]+rear+back.shell_wall
    locator = np.abs(across+receiver.rib_x)<=receiver.groove_width/2+back.shell_wall
    available = protected = 0
    for index,level in enumerate(depth):
        layer = voxels[:,index,:]
        distance = distance_transform_edt(np.pad(layer,1))[1:-1,1:-1]
        inside = (distance*pitch>PERIMETER) & (core[:,index,:]!=0)
        available += np.count_nonzero(inside)
        if level<=seat or level>=front-layout.baffle.rim_thickness-back.shell_wall:
            continue
        if level<=seat+receiver.groove_depth:
            inside[:,locator] = False
        if level>=front-mount.boss_depth-1:
            inside[bosses] = False
        protected += np.count_nonzero(inside)
    count = int(voxels.sum())
    assert 0<=protected<=available<count
    volume = mesh.volume/1000
    return volume,volume*available/count,volume*protected/count


def infill_report():
    lines = [
        "# Black PLA-P · what can a lower infill change?", "",
        "[JLC3DP's material page](https://jlc3dp.com/help/article/pla-plastic) lists **50% default infill**, "
        "not 100%. That fraction applies only to the core, not the outer walls. No infill selector or price "
        "break was shown in the quote flow. The revised chambers need new quotes in the [budget](budget.md); "
        "there is no assumed discount for a custom slice.", "",
        "## Slicing sensitivity, cm³ of plastic", "",
        "| Body | Solid STL | Core before masks | Core after masks | At 50% | At 20% | Reduction |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for label,name,receiver in [("Toyo","B_dark_chamber",back),("Lomo","L_short_chamber",lomo)]:
        volume,available,protected = estimate(name,receiver)
        standard = volume-.5*protected
        light = volume-.8*protected
        lines.append(f"| {label} | {volume:.2f} | {available:.2f} | {protected:.2f} | "
                     f"{standard:.2f} | {light:.2f} | {standard-light:.2f} ({100*(standard-light)/standard:.1f}%) |")
    lines += ["",
        "Both percentages use the same hypothetical walls and masks. Plastic = STL volume − masked core × "
        "(1 − infill fraction). Core after masks means the volume still eligible for sparse infill. "
        "The shoulders now fill the space behind the gate instead of leaving thin return ledges and ribs. "
        "Two opposed 1.60 mm perimeter bands meet in most thin walls; those regions have no sparse core.", "",
        "Method: rasterize the order STLs on a 0.20 mm grid along the optical axis (Y), verify volume "
        "within 2%, then reserve four 0.40 mm perimeters in every layer and six 0.20 mm solid layers "
        "above and below exposed surfaces. Keep the rails, rear seat, rib land, front seating band "
        "and insert bosses dense. No support, waste, bridging, path rounding, infill overlap or shrinkage. "
        "These are geometric estimates, not JLC toolpaths, print weights or strength tests.", "",
        "## Order decision", "",
        "Keep default infill unless JLC confirms a lower price and can keep the protected areas solid. "
        "Do not lighten the grip, lens seats, fastener supports or test coupon. Do not apply an FDM infill "
        "setting to the small MJF parts or the spacer tree. The estimator does not establish printability.", "",
        "Use the same local wall settings on the [coupon](00_heatset_coupon.stl) and housing. "
        "Measure the flat lands, reject warped prints and try the actual inserts before assembly. "
        "Check the chamber and seams for pinholes with a bright light from every direction, then fog-test "
        "with the lens capped. Black filament alone does not prove opacity. Avoid heat and direct sun; "
        "do not trust a printed body to carry the camera by the grip without load and creep tests."]
    (ORDER/"infill.md").write_text("\n".join(lines)+"\n")


if __name__=="__main__":
    infill_report()
