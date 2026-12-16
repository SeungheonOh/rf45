import csv
import json
import math
from zipfile import ZipFile, ZIP_DEFLATED

import cadquery as cq
import ezdxf
import numpy as np
import trimesh

from audit import read_parts
from cassette import retention_screen
from trim import carrier, screen
from finder import eccentric, rocker, trim
from build import solid_volume
from body import block, fork_blank, pin, sleeve
from mechanism import OUT, drive, mount, rf, pivot, mirror, head_shift, cam_stations, motion, outline
from printcheck import inspect
from straps import preform
from mechanism import fits, fixed_bore, cam_hook, setup_hole, cassette

ORDER = OUT/"order"
BLANKS = ORDER/"01_blanks"
FLATS = ORDER/"02_cut_mm"
FINISH = ORDER/"03_finished_geometry"
NYLON = ORDER/"04_PA12"
ORIGIN = (0,0,0)

routes = {
    "A_pickup_lensboard":("steel","Turn skirt from oversize blank; match thread to actual M65; clock pickup and finish shutter seat"),
    "A_pushrod":("6061-T6","Profile 8 plate; tap two M2; preserve flat roller contact"),
    "B_pressure_frame":("6061-T6","Flat cut 3; ease edges; finish four guide holes together"),
    "B_pull_-1":("6061-T6","Two identical pull bars in all; bond to back of frame after surface prep"),
    "B_pull_1":("6061-T6","Same as other pull; order two total"),
    "C_aux_shim_low":("black PET","Die cut 0.50 edge spacer; no printed ring"),
    "C_main_gasket":("black soft foam","Cut 2.00 free; STEP shows seated thickness; check edge pressure"),
    "C_bezel":("brass","Flat cut 1.5; 4 face countersinks to suit actual M2 heads"),
    "C_eye_surround":("brass","Flat cut 1.2; break edges"),
    "C_window_surround":("brass","Flat cut 1.2; break edges"),
    "C_flush_service_cover":("6061-T6","2 plate; countersink from bottom; 7 H7 counterbores from top leaving 0.30 lips"),
    "C_bearing_bridge":("304 stainless","2 plate; underside counterbores to leave 0.40 lips; four M2 x 0.4 through taps; STEP thread proxies only"),
    "C_profile_cam":("6061-T6","Rough 3 plate; finish to 2.8; use smooth master and critical drawing"),
    "C_rocker":("7075-T651","Finish 5 H7 for eccentric, 4 and 2 H7 for pins; transverse M1.6 H lock per pp.2 and 8"),
    "C_input_eccentric":("7075-T651","Turn shank and flange together; offset 2 H7 pin seat; top screwdriver slot per p.8. Do not bond OD"),
    "C_saddle":("304 stainless",f"Swept fork; countersink underside before hand forming {mount.strap:g} sheet to inside R{mount.bend_radius:.2f} after coupon"),
    "C_yaw_carrier":("7075-T651","Free state; full-width wall and two lands; 4 H7; radial lock and V taps M1.6 x 0.35 per p.8"),
    "D_cylindrical_grip":("wood","Turn; drill insert ends to hardware"),
    "D_upper_arm":("304 stainless","Laser only 1.50 annealed; holes included. Hand form to upper fixture stations"),
    "D_lower_arm":("304 stainless","Same blank flipped over; two total. Hand form opposite to upper"),
    "L_keeper_-1":("304 stainless","Flat cut 1.5; deburr film side; confirm slot profile"),
    "L_keeper_1":("304 stainless","Same as other keeper; order two total")
}


def single_step(name,shape,folder):
    path = folder/(name+".step")
    assert len(shape.Solids())==1 and shape.isValid(),name
    cq.exporters.export(shape.Solids()[0],str(path))
    loaded = cq.importers.importStep(str(path)).solids().vals()
    assert len(loaded)==1 and loaded[0].isValid(),name
    assert abs(loaded[0].Volume()/shape.Volume()-1)<.001,name
    return str(path.relative_to(ORDER))


def as_flat(shape,normal):
    if normal=="Y":
        return shape.rotate(ORIGIN,(1,0,0),90)
    if normal=="X":
        return shape.rotate(ORIGIN,(0,1,0),-90)
    return shape


def blank_section(shape,normal,depth,thick,reduce=None):
    oriented = as_flat(shape,normal)
    bottom = oriented.BoundingBox().zmin
    wires = cq.Workplane("XY").newObject([oriented]).section(bottom+depth).wires().vals()
    wires = sorted(wires,key=lambda item:cq.Face.makeFromWires(item).Area(),reverse=True)
    for index,wire in enumerate(wires):
        assert wire.IsClosed()
        if reduce and index and len(wire.Edges())==1:
            edge = wire.Edges()[0]
            for diameter,pilot in reduce.items():
                if abs(2*edge.radius()-diameter)<.001:
                    wires[index] = cq.Wire.makeCircle(pilot/2,edge.arcCenter(),(0,0,1))
    flat = cq.Solid.extrudeLinear(wires[0],wires[1:],(0,0,thick))
    return flat.translate((0,0,-bottom-depth))


def sheet(name,shape):
    assert shape.isValid() and len(shape.Solids())==1
    path = FLATS/(name+".dxf")
    doc = ezdxf.new("R2010",units=ezdxf.units.MM)
    space = doc.modelspace()
    faces = cq.Workplane(obj=shape).faces(">Z").vals()
    assert len(faces)==1
    face = faces[0]
    areas = []
    for wire in face.Wires():
        edges = wire.Edges()
        if len(edges)==1 and edges[0].geomType()=="CIRCLE":
            edge = edges[0]
            center = edge.arcCenter()
            space.add_circle((center.x,center.y),edge.radius())
            areas.append(math.pi*edge.radius()**2)
        else:
            points = wire.sample(.002)[0]
            values = np.array([(point.x,point.y) for point in points])
            space.add_lwpolyline(values,close=True)
            areas.append(abs(np.sum(values[:,0]*np.roll(values[:,1],-1)-values[:,1]*np.roll(values[:,0],-1)))/2)
    assert abs(2*max(areas)-sum(areas)-face.Area())<max(.1,face.Area()*.002),name
    doc.saveas(path)
    loaded = ezdxf.readfile(path)
    assert loaded.units==ezdxf.units.MM and len(loaded.modelspace())==len(areas)
    assert all(entity.dxftype()=="CIRCLE" or entity.closed for entity in loaded.modelspace())
    return str(path.relative_to(ORDER))


def smooth_cam(solution=motion, bore=fixed_bore):
    stations = cam_stations()
    traced = outline(solution)
    count = len(stations)
    points = np.r_[traced,traced[0]]
    limits = [0,count-1,count-1+64,count-1+64+93,count-1+64+93+72,len(traced)]
    def vector(value):
        return cq.Vector(value.real,value.imag,0)
    flank = cq.Edge.makeSpline([vector(value) for value in traced[:count]],parameters=stations.tolist())
    segments = [flank]
    for start,end in zip(limits[1:-1],limits[2:]):
        segments.append(cq.Edge.makeSpline([vector(value) for value in points[start:end+1]]))
    wire = cq.Wire.assembleEdges(segments)
    sector = cq.Solid.extrudeLinear(wire,[],(0,0,2.8)).cut(
        pin(0,-1,4,bore/2),pin(cam_hook,-1,4,.65),pin(setup_hole,-1,4,1.10))
    grid = np.linspace(stations[0],stations[-1],4001)
    curve = flank._geomAdaptor()
    error = max((curve.Value(float(station)).Distance(vector(target).toPnt()))
                for station,target in zip(grid,solution(grid).contact))
    assert error<.0001,error
    return sector,error


def localize(key,shape):
    if key.startswith("C_"):
        shape = shape.translate((-head_shift.real,-head_shift.imag,0)) if key!="C_saddle" else shape
    if key in ["C_rocker","C_yaw_carrier"]:
        center = pivot if key=="C_rocker" else mirror
        rotation = math.degrees(motion(0).phi) if key=="C_rocker" else 45
        shape = shape.translate((-center.real,-center.imag,0)).rotate(ORIGIN,(0,0,1),-rotation)
    return shape.translate((0,0,-shape.BoundingBox().zmin))


def quote():
    for folder in [BLANKS,FLATS,FINISH,NYLON]:
        folder.mkdir(parents=True,exist_ok=True)
    assembled = read_parts("camera_infinity.step") | read_parts("lomo_lightbox.step")
    with (OUT/"parts.csv").open() as stream:
        roles = {row["name"]:row["role"] for row in csv.DictReader(stream) if row["role"]!="reference"}
    assert {name for name in roles if roles[name]!="print"}==set(routes)
    parts = {key:localize(key,assembled[key]) for key in roles}
    parts["C_yaw_carrier"] = carrier(True).translate((0,0,-82.7))
    parts["C_rocker"] = rocker().translate((0,0,-73.1))
    parts["C_input_eccentric"] = eccentric().translate((0,0,-73.2))
    parts["C_profile_cam"],error = smooth_cam()
    fork,allowance = fork_blank()
    strap,development = preform()
    assert len(fork.Solids())==1
    shaft_stock = block(-30,7,-7,19,0,3).cut(pin(0,-1,4,1.7))
    assert abs(parts["C_profile_cam"].cut(shaft_stock).Volume())<1e-6
    board = parts["A_pickup_lensboard"]
    rear = board.BoundingBox().ymin
    stock = sleeve(rear,rear+mount.skirt_height,32.6,31.5).translate((0,0,35))
    blanks = {"C_saddle":fork,"C_profile_cam":shaft_stock,"D_upper_arm":strap,"D_lower_arm":strap.mirror("XZ"),
              "A_pickup_lensboard":board.fuse(stock).clean()}
    profiles = {
        "C_main_gasket":("Y",.5,rf.gasket_free),"C_aux_shim_low":("X",.25,rf.aux_gap),
        "C_bezel":("Y",.2,rf.retainer_thickness),"C_window_surround":("Y",.6,1.2),
        "C_eye_surround":("Y",.6,1.2),"C_rocker":("Z",.25,2.5,{fixed_bore:3.5,fits.pin_seat:1.5,trim.eccentric_seat:4.5}),
        "B_pressure_frame":("Y",1.5,3),"L_keeper_-1":("Y",.75,1.5),"L_keeper_1":("Y",.75,1.5),
        "A_pushrod":("X",5.65,drive.tab_width),
        "C_bearing_bridge":("Z",.75,cassette.bridge,{cassette.upper_seat:5.5,2:1.4}),
        "C_flush_service_cover":("Z",1.5,2,{fits.bearing_seat:5.5,fits.pin_seat:1.5,1.3:.9})}
    for name,spec in profiles.items():
        blanks[name] = blank_section(parts[name],*spec)
    assert parts["C_rocker"].cut(blanks["C_rocker"]).Volume()<1e-6
    rows = []
    for key,kind in roles.items():
        shape = parts[key]
        if kind=="print":
            material,notes = "PA12","One STL only after heat-set coupon; inspect pilots, loaded register and optical fits. No printed threads."
            path = OUT/"stl"/(key+".stl")
            mesh = trimesh.load_mesh(path)
            assert mesh.is_volume and mesh.body_count==1
            assert abs(mesh.volume/solid_volume(shape)-1)<.005,key
        else:
            material,notes = routes[key]
        final = single_step(key,shape,NYLON if kind=="print" else FINISH)
        raw = flat = ""
        if key in blanks:
            raw = single_step(key+"_stock",blanks[key],BLANKS)
            if key!="A_pickup_lensboard":
                flat = sheet(key+"_stock",blanks[key])
        system = {"B":"Toyo","L":"Instax"}.get(key[0],"common")
        rows.append([key,system,1,material,raw,flat,final,notes])
    with (ORDER/"routes.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["part","system","qty","material","blank_STEP","cut_DXF","finished_STEP","operations_after_verification"])
        writer.writerows(rows)
    report = {"individual_finished_parts":len(parts),"blank_steps":len(blanks),"flat_dxfs":len(blanks)-1,
              "fork_bend_allowance_mm":allowance,"fork_k_factor":mount.bend_k,"smooth_cam_max_sample_error_mm":error,
              "cam_profile_stations":4001,"grip":development}
    (ORDER/"audit.json").write_text(json.dumps(report,indent=2)+"\n")
    (ORDER/"retention.json").write_text(json.dumps(retention_screen(),indent=2,default=float)+"\n")
    (ORDER/"adjustment.json").write_text(json.dumps(screen(),indent=2,default=float)+"\n")
    print(report)
    inspect()
    for system,label in [("Toyo","Toyo"),("Instax","Lomo")]:
        with ZipFile(OUT/(label+"_PA12.zip"),"w",ZIP_DEFLATED) as pack:
            for key,variant,*rest in rows:
                if variant in ("common",system) and roles[key]=="print":
                    pack.write(OUT/"stl"/(key+".stl"),key+".stl")


if __name__=="__main__":
    quote()
