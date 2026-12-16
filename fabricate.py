"""Export only the matched parts of the assembled camera. All dimensions in mm."""
import csv
from hashlib import sha256
import json
import math

import cadquery as cq
import ezdxf
import numpy as np
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
import trimesh

import audit
import insert_check
import linkage
from body import layout, sleeve, support_blank
from build import solid_volume
from dry_seals import rear_seal
from mechanism import OUT, back, cam_stations, drive, head_shift, lens, mirror, motion, mount, pivot, rf
from mounting import pickup_blank, strip
from pins import pins
from printcheck import assess
from straps import preform
from trim import carrier


ORDER = OUT/"order"
FLATS = ORDER/"cut_mm"
STEP = ORDER/"step"
NYLON = ORDER/"PA12"
ORIGIN = (0,0,0)

routes = {
    "A_light_sleeve":("6061-T6","Turn dry baffle; 1.20 rim and four Ø3.4 through. Inspect flatness, bore and axial clearance."),
    "A_pickup_lensboard":("Q235 steel","Skirt left oversize. Must quote external M65x1 per thread PDF; verify engagement and clocking."),
    "A_pushrod":("304 stainless",f"{mount.strap:.2f} sheet; laser two slots, one shop bend 90° inside R{mount.bend_radius:.2f}. Quote formed STEP with step/A_pushrod.pdf, not CNC. Check bearing edge. DXF reference only."),
    "B_pressure_frame":("6061-T6","3 sheet; ease edges and finish four guide bores together."),
    "B_pull_-1":("6061-T6","Bond both pull bars to pressure frame after trial fit."),
    "C_aux_shim_low":("black PET","0.50 sheet, inspect optical spacing."),
    "C_main_gasket":("soft opaque foam","2.00 free; verify compression against actual lens."),
    "C_bezel":("brass","1.50 sheet; countersink four M2 seats on front per STEP."),
    "C_eye_surround":("brass","1.20 sheet; deburr."),
    "C_window_surround":("brass","1.20 sheet; deburr."),
    "C_flush_service_cover":("6061-T6","2.00 floor plus integral bosses; tap both M2.5x0.45; MR74 seats and stop bore per fit card."),
    "C_bearing_bridge":("304 stainless","2.50 plate; underside seats at different depths. Tap four M2x0.4 through."),
    "C_profile_cam":("6061-T6","2.15 finished. Critical roller face per STEP; no laser finish. Check loaded contact."),
    "C_rocker":("7075-T651","2.50 finished; 4, 5, 2 H7; radial M1.6x0.35 at 51 degrees."),
    "C_input_eccentric":("7075-T651","Finish eccentric pin seat and screwdriver slot; no retaining compound on shank."),
    "C_saddle":("304 stainless",f"{mount.strap:.2f} sheet. Quote formed STEP with step/C_saddle.pdf. One shop bend 90° rearward R{mount.bend_radius:.2f} inside; four underside countersinks. DXF reference only."),
    "C_yaw_carrier":("7075-T651","Free state. 4 H7; yaw lock and vertical M1.6x0.35 taps."),
    "D_cylindrical_grip":("wood","Turn grip; check end insert pilots."),
    "D_upper_arm":("304 stainless","1.50 annealed sheet, two laser blanks only. Hand form opposite twists."),
    "L_keeper_-1":("304 stainless","1.50 sheet; deburr film side, check slots."),
    "B_gate_seal":("opaque foam","1.40 free, one unbroken rear seal per back."),
    "D_gap_seal_left":("opaque foam","1.80 free; install in gap only. Not a flange shim."),
}
pairs = {"D_upper_arm":"D_lower_arm","B_pull_-1":"B_pull_1","L_keeper_-1":"L_keeper_1"}
routes["D_gap_seal_right"] = routes["D_gap_seal_left"]
routes["L_gate_seal"] = routes["B_gate_seal"]


def single_step(name,shape,folder):
    path = folder/(name+".step")
    assert len(shape.Solids())==1 and shape.isValid(),name
    cq.exporters.export(shape.Solids()[0],str(path))
    loaded = cq.importers.importStep(str(path)).solids().vals()
    assert len(loaded)==1 and loaded[0].isValid(),name
    assert abs(loaded[0].Volume()/shape.Volume()-1)<.001,name
    return path


def as_flat(shape,normal):
    if normal=="Y":
        return shape.rotate(ORIGIN,(1,0,0),90)
    if normal=="X":
        return shape.rotate(ORIGIN,(0,1,0),-90)
    return shape


def blank_section(shape,normal,depth,thick):
    oriented = as_flat(shape,normal)
    bottom = oriented.BoundingBox().zmin
    wires = cq.Workplane("XY").newObject([oriented]).section(bottom+depth).wires().vals()
    wires = sorted(wires,key=lambda item:cq.Face.makeFromWires(item).Area(),reverse=True)
    assert all(wire.IsClosed() for wire in wires)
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
    return path


def board_drawing():
    order = ORDER
    raw = cq.importers.importStep(str(order/"step/A_pickup_lensboard_stock.step")).val()
    page = Canvas(str(order/"A_pickup_lensboard_thread.pdf"),pagesize=(820,550),invariant=True)
    page.setTitle("A_pickup_lensboard  /  thread requirement")
    def text(left,bottom,content,size=11,bold=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(content,font,size)<806
        page.setFont(font,size)
        page.setFillColor(HexColor("#193348"))
        page.drawString(left,bottom,content)
    text(29,511,"A_pickup_lensboard   /   external thread",21,True)
    text(30,488,"1 pc    /    Q235 steel    /    mm    /    no coating    /    RFQ only, verify mating sample before release")
    page.setStrokeColor(HexColor("#245771"))
    page.line(29,473,790,473)
    face = raw.BoundingBox().ymax
    center = raw.BoundingBox().zmin+lens.front_diameter/2
    def section(plane,offset,map_point):
        view = cq.Workplane(plane).newObject([raw]).section(offset)
        path = page.beginPath()
        for wire in view.wires().vals():
            for index,point in enumerate(wire.sample(.01)[0]):
                draw = path.moveTo if index==0 else path.lineTo
                draw(*map_point(point))
            path.close()
        page.setFillColor(HexColor("#DFE8EE"))
        page.drawPath(path,stroke=1,fill=1,fillMode=0)
    section("XZ",mount.plate/2-face,lambda point:(177+3.7*point.x,244+3.7*(point.z-center)))
    section("XY",center,lambda point:(399+3.7*(point.y-face),244+3.7*point.x))
    page.setDash(4,3)
    page.line(28,244,429,244)
    page.line(177,91,177,397)
    page.setDash()
    page.line(383,364,400,402)
    page.line(400,402,439,402)
    text(445,410,"M65 x 1 - 6g   /   external RH",16,True)
    text(445,390,"Thread only the cylindrical skirt, not the disc.",11)
    text(445,372,f"Ø65.2 raw stock; skirt length {mount.skirt_height:.2f} from seating face.")
    text(445,354,f"Clear ID Ø{mount.skirt_ID:.2f}. Chamfer start; agree runout at shoulder.")
    text(445,336,"Confirm fit, usable engagement and angular index on sample.")
    text(445,318,"Quote thread separately if not included. No cosmetic finish.")
    text(445,277,"Front mounting face",14,True)
    text(445,256,f"Ø{mount.copal_bore:.2f} through; shoulder thickness {mount.plate:.2f} ±0.01.")
    text(445,238,"Hold seat flatness and parallelism to rear land within 0.01.")
    text(445,220,"2 x Ø2.20 through, Ø4.30 x 90° front countersinks.")
    text(445,202,f"X={head_shift.real+drive.tab_x:.2f}; Z=+44 and +52 from bore axis.")
    text(445,184,"No taps. Loose M2 screws with shims and nuts behind tab.")
    text(30,60,"Front convention: X right when viewed from the rear. Cross-section through the bore. Views not to scale.")
    text(30,36,"The smooth stock STEP is not the thread major diameter. Do not manufacture without dimensional approval.",11,True)
    page.save()



def printable(name,shape):
    bounds = shape.BoundingBox()
    center = bounds.center
    part = shape.translate((-center.x,-center.y,-bounds.zmin))
    path = NYLON/(name+".stl")
    assert part.exportStl(str(path),tolerance=.004 if name=="B_dark_chamber" else .008,
                          angularTolerance=.07,relative=False)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.is_watertight and mesh.body_count==1
    assert abs(mesh.volume/solid_volume(shape)-1)<.005
    report = assess(mesh)
    assert report["opposed_hits_under_1mm"]==0,(name,report)
    return path,report|{"triangles":len(mesh.faces),"watertight":True}


def localize(name,shape):
    if name=="C_yaw_carrier":
        return carrier(True).translate((0,0,-82.7))
    if name.startswith("C_") and name!="C_saddle":
        shape = shape.translate((-head_shift.real,-head_shift.imag,0))
    if name in ("C_rocker","C_input_eccentric","C_profile_cam"):
        center = mirror if name=="C_profile_cam" else pivot
        shape = shape.translate((-center.real,-center.imag,0))
        if name!="C_profile_cam":
            shape = shape.rotate(ORIGIN,(0,0,1),-math.degrees(motion(0).phi))
            if name=="C_input_eccentric":
                shape = shape.translate((-linkage.boss,0,0))
    return shape.translate((0,0,-shape.BoundingBox().zmin))


def cam_check(path):
    part = cq.importers.importStep(str(path)).val()
    face = max(part.Faces(),key=lambda item:item.Center().z)
    curve, = [edge._geomAdaptor() for edge in face.outerWire().Edges() if edge._geomAdaptor().FirstParameter()<-.5]
    samples = cam_stations(.005)
    assert abs(curve.FirstParameter()-samples[0])<1e-7 and abs(curve.LastParameter()-samples[-1])<1e-7
    points = np.array([complex(value.X(),value.Y()) for value in map(curve.Value,samples)])
    error = max(abs(motion(samples).contact-points))
    assert error<5e-6
    with (ORDER/"cam_profile.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["equivalent_extension_mm","X_from_spindle_mm","Y_from_spindle_mm"])
        writer.writerows(np.round(np.column_stack((samples,points.real,points.imag)),9))
    return {"points":len(points),"max_error_mm":error}


def generate():
    assert __debug__
    for directory in (STEP,NYLON,FLATS):
        directory.mkdir(exist_ok=True,parents=True)
    insert_check.coupon()
    parts = audit.read_parts("Toyo.step")|audit.read_parts("Lomo_chamber.step")
    with (OUT/"parts.csv").open() as stream:
        roles = {row["name"]:row for row in csv.DictReader(stream)}
    assert parts.keys()==roles.keys()
    names = {name for name,row in roles.items() if row["role"]!="reference"}
    printable_names = {name for name in names if roles[name]["role"]=="print"}
    assert printable_names=={"C_shell_lower","C_shell_upper","B_dark_chamber","L_short_chamber"}
    assert names-printable_names-set(pairs.values())=={key for key in routes if "seal" not in key}
    shapes = {name:localize(name,parts[name]) for name in routes.keys()|names}
    report = {"nylon":{}}
    blanks = {}
    blanks["C_saddle"],allowance = support_blank()
    blanks["A_pushrod"],pickup_allowance = pickup_blank()
    blanks["D_upper_arm"],development = preform()
    report["forming"] = {"support":{"bend_degrees":90,"width_mm":mount.support_width,
                                    "inside_radius_mm":mount.bend_radius,"outside_radius_mm":mount.bend_radius+mount.strap,
                                    "reference_only_K":mount.bend_k,"reference_only_allowance_mm":allowance},
                         "pickup":{"bend_degrees":90,"width_mm":drive.tab_width,"rail_width_mm":strip.rail_width,
                                   "inside_radius_mm":mount.bend_radius,"outside_radius_mm":mount.bend_radius+mount.strap,
                                   "reference_only_K":mount.bend_k,"reference_only_allowance_mm":pickup_allowance},
                         "grip":development}
    profiles = {"C_main_gasket":("Y",.5,rf.gasket_free),"C_aux_shim_low":("X",.25,rf.aux_gap),
                "C_bezel":("Y",.2,rf.retainer_thickness),"C_window_surround":("Y",.6,1.2),
                "C_eye_surround":("Y",.6,1.2),"B_pressure_frame":("Y",1.5,3),
                "L_keeper_-1":("Y",.75,1.5)}
    for name,dims in profiles.items():
        blanks[name] = blank_section(shapes[name],*dims)
    for name in ("B_gate_seal","L_gate_seal"):
        blanks[name] = as_flat(rear_seal(layout.pattern.rear_frame,back.film_depth,True),"Y")
    for name in ("D_gap_seal_left","D_gap_seal_right"):
        blanks[name] = blank_section(shapes[name],"Y",.5,layout.pattern.sector_free)
    lines = []
    def add(system,name,quantity,stock,path,reference,notes):
        lines.append([system,name,quantity,stock,str(path.relative_to(ORDER)),reference,notes,
                      sha256(path.read_bytes()).hexdigest()])
    add("test","heatset_coupon",1,"PA12",ORDER/"00_heatset_coupon.stl","","Print first; see coupon.csv.")
    for name in sorted(shapes):
        if name in pairs.values():
            continue
        shape = shapes[name]
        reference = ""
        if name in pairs:
            other = shapes[pairs[name]]
            assert abs(shape.Volume()-other.Volume())<1e-4
        if name in printable_names:
            stock,notes = "PA12 MJF/SLS","Virgin pilots. Qualify inserts before printing housing."
            path,report["nylon"][name] = printable(name,shape)
            reference = str(single_step(name,shape,STEP).relative_to(ORDER))
        elif name in blanks:
            stock,notes = routes[name]
            flat = sheet(name,blanks[name])
            path = flat
            if name in ("C_saddle","A_pushrod"):
                path = single_step(name,shape,STEP)
                reference = str(flat.relative_to(ORDER))
            elif roles[name]["role"]=="metal":
                reference = str(single_step(name,shape,STEP).relative_to(ORDER))
        else:
            stock,notes = routes[name]
            if name=="A_pickup_lensboard":
                rear = shape.BoundingBox().ymin
                blank = sleeve(rear,rear+mount.skirt_height,32.6,31.5).translate((0,0,lens.front_diameter/2))
                path = single_step(name+"_stock",shape.fuse(blank).clean(),STEP)
                board_drawing()
                reference = "A_pickup_lensboard_thread.pdf"
            else:
                path = single_step(name,shape,STEP)
            if name=="C_profile_cam":
                report["cam"] = cam_check(path)
        add(roles[name]["system"],name,2 if name in pairs else 1,stock,path,reference,notes)
        print(name,flush=True)
    with (ORDER/"manifest.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["system","part","qty","stock","quote_file","reference_not_second_order","instructions","sha256"])
        writer.writerows(lines)
    report["order_lines_including_coupon"] = len(lines)
    report["units_including_coupon"] = sum(row[2] for row in lines)
    with (ORDER/"pins.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["name","stock","finder_X","finder_Y","Z_low","Z_high","set_from"])
        for name,pin in pins.items():
            point = audit.center(parts,name)-head_shift
            bounds = parts[name].BoundingBox()
            assert np.allclose([bounds.zmin,bounds.zmax],pin.ends(),atol=1e-5,rtol=0)
            writer.writerow([name,pin.sku,round(point.real,5),round(point.imag,5),*pin.ends(),"top" if pin.from_top else "bottom"])
    (OUT/"checks"/"fabrication.json").write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")


if __name__=="__main__":
    generate()
