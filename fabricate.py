"""Export only the matched parts of the assembled camera. All dimensions in mm."""
import csv
from hashlib import sha256
import json
import math

import cadquery as cq
import ezdxf
import numpy as np
import trimesh

import audit
import insert_check
from body import block, layout, pin, ring, support_blank, taper, vertical_holes, wall_sites
from cassette import axes, bearing_plate, posts
from finder import service_cover
from build import solid_volume
from mechanism import OUT, back, cassette, drive, head_shift, lomo, lomo_seat, mirror, mount, pivot, rf
from mounting import connector, pickup_blank, strip
from direct import geometry, inventory as pins
from pin_cam import profile
from printcheck import assess
from straps import preform
from trim import carrier


ORDER = OUT/"order"
FLATS = ORDER/"cut_mm"
STEP = ORDER/"step"
NYLON = ORDER/"PA12"
RESIN = ORDER/"SLA"
FDM = ORDER/"FDM"
filament_parts = {"C_shell_lower","C_shell_upper","B_dark_chamber","L_short_chamber","D_cylindrical_grip"}
ORIGIN = (0,0,0)

routes = {
    "A_pickup_plate":("304 stainless",f"{mount.plate:.2f} sheet; lower edge forward 90° return R{mount.bend_radius:.2f} inside. Quote STEP + step/A_pickup_plate.pdf; DXF reference only. No threads or countersinks."),
    "A_pushrod":("304 stainless",f"{mount.strap:.2f} sheet; laser two slots, one shop bend 90° inside R{mount.bend_radius:.2f}. Quote formed STEP with step/A_pushrod.pdf, not CNC. Check bearing edge. DXF reference only."),
    "B_pressure_frame":("5052 aluminum","3 sheet; quote STEP including edge breaks; verify four Ø3.4 guides together and deburr."),
    "C_aux_shim_low":("black PET","0.50 sheet, inspect optical spacing."),
    "C_main_gasket":("soft opaque foam","2.00 free; verify compression against actual lens."),
    "C_bezel":("5052 aluminum","1.50 sheet; four M2 front countersinks per STEP must be supplied finished. No taps."),
    "C_flush_service_cover":("304 stainless",f"Rev B6. 2.00 laser sheet. DXF blank only: finish two Ø{cassette.bush_pilot:g} to Ø{cassette.bush_OD:g} H7; drill two Ø2.05 and tap M2.5x0.45 through. Eleven underside countersinks per STEP + PDF. Bridge screw holes clear."),
    "C_bearing_bridge":("304 stainless",f"Rev B6. 3.00 laser sheet. DXF blank only: finish two Ø{cassette.bush_pilot:g} to Ø{cassette.bush_OD:g} H7; drill four Ø1.60 and tap M2x0.4 through. Match to cover per STEP + PDF."),
    "C_profile_cam":("5052 aluminum","Flat 2.00; Ø4.15 bond, Ø2.00 hook. STEP controls edge. Inspect combined residual after calibration; no piercing on track."),
    "C_rocker":("5052 aluminum","Flat 2.50; Ø4.15 and 2.15 fixture bond bores. No threads. Check R3.50 contact and smooth edge."),
    "C_saddle":("304 stainless",f"{mount.strap:.2f} sheet. Quote formed STEP with step/C_saddle.pdf. Preserve rocker cutout R{cassette.bush_relief_radius:.2f}. One shop bend 90° rearward R{mount.bend_radius:.2f} inside; four underside countersinks. DXF reference only."),
    "D_upper_arm":("304 stainless","1.50 annealed sheet. Laser only. Upper: 12 and 3 o'clock from rear. Hand twist."),
    "D_lower_arm":("304 stainless","1.50 annealed sheet. Laser only. Lower: 6 and 9 o'clock from rear. Hand twist opposite."),
    "L_keeper_1":("304 stainless",f"Two identical flat locks, {lomo.keeper_thickness:.2f} sheet. Two round Ø3.4 holes each. Deburr both sides."),
    "D_gap_seal_left":("opaque foam","1.80 free; install in gap only. Not a flange shim."),
}
pairs = {"B_pull_-1":"B_pull_1","L_keeper_1":"L_keeper_-1"}
routes["D_gap_seal_right"] = routes["D_gap_seal_left"]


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


def sheet(name,shape,folder=FLATS):
    assert shape.isValid() and len(shape.Solids())==1
    path = folder/(name+".dxf")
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


def chamber_check(name):
    part = cq.importers.importStep(str(STEP/(name+".step"))).val()
    bounds = part.BoundingBox()
    assert part.isValid() and len(part.Solids())==1
    part = part.translate((0,0,-bounds.center.z))
    receiver,seat = (back,back.film_depth) if name=="B_dark_chamber" else (lomo,lomo_seat)
    width = back.frame_width+2*back.gate_margin
    height = back.frame_height+2*back.gate_margin
    def window(offset):
        half_x,half_z = width/2+offset,height/2+offset
        return block(-half_x,half_x,seat,seat+.01,-half_z,half_z)
    assert abs(window(-.001).intersect(part).Volume())<1e-5
    assert abs(window(1).cut(window(.01)).cut(part).Volume())<1e-5
    depth,margin = layout.insert_face,.35
    corner = math.hypot(receiver.frame_width,receiver.frame_height)/2
    radius = layout.retention.mouth_radius+margin
    frame = (receiver.frame_width+2*margin,receiver.frame_height+2*margin)
    cone = cq.Solid.makeCone(corner+margin,radius,depth,(0,0,0),(0,1,0))
    rays = cone.intersect(taper(0,depth,frame,(2*radius,2*radius)))
    assert abs(rays.intersect(part).Volume())<1e-5
    mesh = trimesh.load_mesh(FDM/(name+".stl"))
    mesh.apply_translation((bounds.center.x,bounds.center.y,-bounds.center.z))
    stations = np.arange(30.25,-back.left_edge-2,.5)
    stations = np.r_[-stations,stations]
    levels = [30.03,abs(layout.receiver_sites()[0][1]),height/2-2.36]
    for level in levels+[-value for value in levels]:
        edges = trimesh.intersections.mesh_plane(mesh,[0,0,1],[0,0,level])
        left,right = np.sort(edges[:,:,0],axis=1).T
        hits = ((left[:,None]<=stations)&(stations<right[:,None])).sum(axis=0)
        assert np.all(hits==2),(name,level,stations[hits!=2])
    return {"gate_mm":[width,height],"edge_margin_vs_Toyo_mm":back.gate_margin,
            "frame_to_mouth_extra_clearance_mm":margin,"unbroken_STL_wall_traces":len(stations)*len(levels)*2}


def printable(name,shape):
    bounds = shape.BoundingBox()
    center = bounds.center
    part = shape.translate((-center.x,-center.y,-bounds.zmin))
    fdm = name in filament_parts
    resin = name=="A_light_sleeve"
    path = (RESIN if resin else FDM if fdm else NYLON)/(name+".stl")
    tolerance = .003 if resin else .004 if name.endswith("_chamber") else .008
    assert part.exportStl(str(path),tolerance=tolerance,angularTolerance=.05 if resin else .07,relative=False)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.is_watertight and mesh.body_count==1
    assert abs(mesh.volume/solid_volume(shape)-1)<.005
    report = assess(mesh,fdm=fdm)
    if resin:
        sleeve = layout.baffle
        wall = (sleeve.tube_OD-sleeve.tube_ID)/2
        assert wall>=.8-1e-6 and report["smallest_flag_mm"]>=wall-tolerance,report
        assert abs(2*np.linalg.norm(mesh.vertices[:,:2],axis=1).min()-57)<.001
        assert abs(mesh.extents[2]-shape.BoundingBox().zlen)<.001
        report.update(nose_wall_mm=round(wall,4),mesh_chord_mm=tolerance,supplier_wall_approval_required=True)
    else:
        assert report["opposed_hits_under_1mm"]==0,(name,report)
    if fdm:
        assert all(span>=minimum for span,minimum in zip(sorted(mesh.extents),(10,30,30)))
        if not name.startswith("C_shell"):
            assert report["opposed_hits_in_screen"]==0,(name,report)
    return path,report|{"triangles":len(mesh.faces),"watertight":True}


def localize(name,shape):
    if name=="A_light_sleeve":
        upright = as_flat(shape,"Y")
        return upright.translate((0,0,-upright.BoundingBox().zmin))
    if name=="C_yaw_carrier":
        shape = carrier(True)
        return shape.translate((0,0,-shape.BoundingBox().zmin))
    if name.startswith("C_") and name!="C_saddle":
        shape = shape.translate((-head_shift.real,-head_shift.imag,0))
    if name in ("C_rocker","C_profile_cam"):
        center = mirror if name=="C_profile_cam" else pivot
        shape = shape.translate((-center.real,-center.imag,0))
    return shape.translate((0,0,-shape.BoundingBox().zmin))


def tapped_step(name,assembled):
    if name=="C_bearing_bridge":
        make_plate,sites = bearing_plate,posts
        drill,major,depth,seat_depth = 1.6,2.,cassette.bridge,cassette.bridge
        assert depth>=3 and len(sites)==4
    else:
        make_plate,sites = service_cover,wall_sites()[2:]
        drill,major,depth,seat_depth = 2.05,2.5,cassette.cover_thickness,cassette.cover_thickness
        assert depth==2 and len(sites)==2
    blank = make_plate(pilots=True)
    rough = make_plate(laser=True)
    assert abs(blank.cut(rough).Volume())<1e-5
    assert abs(rough.BoundingBox().zlen-depth)<1e-5
    flat = sheet(name,rough)
    holes = ezdxf.readfile(flat).modelspace().query("CIRCLE")
    pilot_sites = {complex(hole.dxf.center.x,hole.dxf.center.y) for hole in holes
                   if abs(2*hole.dxf.radius-cassette.bush_pilot)<1e-5}
    assert len(pilot_sites)==2 and all(min(abs(site-point) for point in pilot_sites)<1e-5 for site in axes)
    assert all(min(abs(site-complex(hole.dxf.center.x,hole.dxf.center.y)) for site in sites)>1 for hole in holes)
    path = single_step(name,blank.translate((0,0,-blank.BoundingBox().zmin)),STEP)
    part = cq.importers.importStep(str(path)).val()
    assert abs(part.BoundingBox().zlen-depth)<1e-5
    cylinders = [face for face in part.Faces() if face.geomType()=="CYLINDER"]
    def inspect(centers,diameter,length):
        for site in centers:
            bore, = [face for face in cylinders if abs(complex(face.Center().x,face.Center().y)-site)<1e-5
                     and abs(2*face._geomAdaptor().Cylinder().Radius()-diameter)<1e-5]
            assert abs(bore.BoundingBox().zlen-length)<1e-5
    inspect(sites,drill,depth)
    inspect(axes,cassette.bush_OD,seat_depth)
    assert cassette.bush_OD-cassette.bush_pilot>=.50
    finished = vertical_holes(part,sites,-1,depth+1,major/2)
    assert abs(finished.Volume()-assembled.Volume())<1e-4
    assert abs(finished.cut(assembled).Volume())<1e-5
    sinks = sum(face.geomType()=="CONE" for face in part.Faces())
    assert sinks==(11 if name=="C_flush_service_cover" else 0)
    return path,str(flat.relative_to(ORDER)),{"height_mm":depth,"tap_pilots":len(sites),"drill_mm":drill,
                 "laser_seat_pilot_mm":cassette.bush_pilot,"countersinks":sinks,"stock":"304 stainless sheet",
                 "seat_limits_mm":[cassette.bush_OD,cassette.bush_OD+cassette.bush_H7],
                 "thread_major_mm":major,"bore_depth_mm":seat_depth,"bearing_bores":len(axes)}


def cam_check(path):
    part = cq.importers.importStep(str(path)).val()
    face = max(part.Faces(),key=lambda item:item.Center().z)
    curve, = [edge._geomAdaptor() for edge in face.outerWire().Edges() if edge._geomAdaptor().FirstParameter()<-.5]
    samples = np.linspace(profile[0],profile[-1],3121)
    assert abs(curve.FirstParameter()-samples[0])<1e-7 and abs(curve.LastParameter()-samples[-1])<1e-7
    points = np.array([complex(value.X(),value.Y()) for value in map(curve.Value,samples)])
    error = max(abs(geometry.path(samples).flank-points))
    assert error<5e-6
    with (ORDER/"cam_profile.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["equivalent_extension_mm","X_from_spindle_mm","Y_from_spindle_mm"])
        writer.writerows(np.round(np.column_stack((samples,points.real,points.imag)),9))
    return {"points":len(points),"max_error_mm":error}


def spacer_tree():
    runner = block(-21,21,-1.5,1.5,0,6.4)
    checks = []
    spacers = []
    for count,side,diameter,bore,height,gate in [
        (6,1,cassette.post_OD,cassette.post_ID,cassette.spacer,4.6),
        (4,-1,cassette.thrust_OD,cassette.thrust_ID,cassette.thrust_length,.7)]:
        assert diameter-bore>=2-1e-8 and gate+1.6<height
        for index in range(count):
            center = 8*(index-(count-1)/2)
            site = complex(center,side*(5+diameter/2))
            sleeve = ring(site,0,height,diameter/2,bore/2)
            start,end = sorted((side,5.45*side))
            tab = block(center-.8,center+.8,start,end,gate,gate+1.6)
            runner = runner.fuse(tab,sleeve)
            checks.append(pin(site,-.1,height+.1,bore/2-.001))
            spacers.append(sleeve)
    runner = runner.clean()
    assert len(spacers)==10 and len(runner.Solids())==1 and runner.isValid()
    assert all(abs(runner.intersect(gauge).Volume())<1e-6 for gauge in checks)
    return runner


def generate():
    assert __debug__
    for directory in (STEP,NYLON,RESIN,FDM,FLATS):
        directory.mkdir(exist_ok=True,parents=True)
    insert_check.coupon()
    parts = audit.read_parts("Toyo.step")|audit.read_parts("Lomo_chamber.step")
    with (OUT/"parts.csv").open() as stream:
        roles = {row["name"]:row for row in csv.DictReader(stream)}
    assert parts.keys()==roles.keys()
    names = {name for name,row in roles.items() if row["role"]!="reference"}
    printable_names = {name for name in names if roles[name]["role"]=="print"}
    assert printable_names==filament_parts|{"A_light_sleeve","C_yaw_carrier","B_pull_-1","B_pull_1"}
    assert names-printable_names-set(pairs.values())=={key for key in routes if "seal" not in key}
    shapes = {name:localize(name,parts[name]) for name in routes.keys()|names}
    report = {"nylon":{},"fdm":{},"sla":{},"tapped_plates":{}}
    blanks = {}
    blanks["C_saddle"],allowance = support_blank()
    blanks["A_pushrod"],pickup_allowance = pickup_blank()
    blanks["A_pickup_plate"] = connector(flat=True)
    for arm in ("C_profile_cam","C_rocker"):
        blanks[arm] = shapes[arm]
    straps,development = preform()
    blanks.update(straps)
    report["forming"] = {"support":{"bend_degrees":90,"width_mm":mount.support_width,
                                    "inside_radius_mm":mount.bend_radius,"outside_radius_mm":mount.bend_radius+mount.strap,
                                    "reference_only_K":mount.bend_k,"reference_only_allowance_mm":allowance},
                         "pickup":{"bend_degrees":90,"width_mm":drive.tab_width,"rail_width_mm":strip.rail_width,
                                   "inside_radius_mm":mount.bend_radius,"outside_radius_mm":mount.bend_radius+mount.strap,
                                   "reference_only_K":mount.bend_k,"reference_only_allowance_mm":pickup_allowance},
                         "plate":{"bend_degrees":90,"width_mm":mount.return_end-mount.return_start,
                                  "inside_radius_mm":mount.bend_radius,"front_projection_mm":mount.return_height,
                                  "reference_only_allowance_mm":math.pi/2*(mount.bend_radius+mount.bend_k*mount.plate)},
                         "grip":development}
    profiles = {"C_main_gasket":("Y",.5,rf.gasket_free),"C_aux_shim_low":("X",.25,rf.aux_gap),
                "C_bezel":("Y",.2,rf.retainer_thickness),"B_pressure_frame":("Y",1.5,3),
                "L_keeper_1":("Y",lomo.keeper_thickness/2,lomo.keeper_thickness)}
    for name,dims in profiles.items():
        blanks[name] = blank_section(shapes[name],*dims)
    for name in ("D_gap_seal_left","D_gap_seal_right"):
        blanks[name] = blank_section(shapes[name],"Y",.5,layout.pattern.sector_free)
    lines = []
    def add(system,name,quantity,stock,path,reference,notes):
        lines.append([system,name,quantity,stock,str(path.relative_to(ORDER)),reference,notes,
                      sha256(path.read_bytes()).hexdigest()])
    add("test","heatset_coupon",1,"PLA-P black FDM",ORDER/"00_heatset_coupon.stl","","Print first; match walls and infill; see coupon.csv.")
    name = "C_spacer_tree"
    tree = spacer_tree()
    path,report["nylon"][name] = printable(name,tree)
    reference = str(single_step(name,tree,STEP).relative_to(ORDER))
    add("common",name,1,"PA12 HP MJF black",path,reference,
        "One connected tree: six posts and four collars. Clip side gates; select four and two under clamp per assembly.md. Do not print the shims or bushes.")
    for name in sorted(shapes):
        if name in pairs.values():
            continue
        shape = shapes[name]
        reference = ""
        if name in pairs:
            other = shapes[pairs[name]]
            assert abs(shape.Volume()-other.Volume())<1e-4
        if name in printable_names:
            fdm = name in filament_parts
            stock = "PLA-P black FDM" if fdm else "PA12 HP MJF black"
            notes = "Check seat flatness and opacity. Unfilled pilots; install owned inserts at home."
            if name.startswith("C_shell"):
                notes += " Thin walls below 1.6: confirm with supplier before release."
            if name=="C_yaw_carrier":
                notes = "Unloaded. Keep Ø8.40 underside relief. Clear 4.35 x 2.10 M2 nut slots, Ø2.50 bores, Ø4.60 lock head relief and V seat of powder. No taps. Dry-fit before bonding."
            if name=="B_pull_-1":
                notes = "Two identical printed pulls. Verify PA12 bond to aluminum and load test before use."
            if name=="D_cylindrical_grip":
                notes = "Reinforce the annular core, webs and strap lands. Clear all six underside channels, Ø6.9 bolt passage and tilted socket. Check actual release before printing. Load and creep test."
            process = "fdm" if fdm else "nylon"
            if name=="A_light_sleeve":
                process,stock = "sla","JLC Black Resin SLA"
                notes = "Confirm 0.80 nose wall and opacity before printing. Ø57 clear x Ø58.60 OD. 1.20 flat rim; four Ø3.4 clear. No support scars on lands. Check cure, fit and nut loading."
            path,report[process][name] = printable(name,shape)
            reference = str(single_step(name,shape,STEP).relative_to(ORDER))
            if name.endswith("_chamber"):
                report["fdm"][name].update(chamber_check(name))
        elif name in blanks:
            stock,notes = routes[name]
            flat = sheet(name,blanks[name])
            path = flat
            if name in ("C_saddle","A_pushrod","A_pickup_plate","C_bezel","B_pressure_frame","C_profile_cam","C_rocker"):
                path = single_step(name,shape,STEP)
                reference = str(flat.relative_to(ORDER))
            elif name in ("D_upper_arm","D_lower_arm"):
                assert abs(blanks[name].BoundingBox().zlen-1.5)<1e-5
                reference = str(single_step(name,blanks[name],STEP).relative_to(ORDER))
            elif roles[name]["role"]=="metal":
                reference = str(single_step(name,shape,STEP).relative_to(ORDER))
        elif name in ("C_bearing_bridge","C_flush_service_cover"):
            stock,notes = routes[name]
            path,reference,report["tapped_plates"][name] = tapped_step(name,shape)
        else:
            stock,notes = routes[name]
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
    for obsolete in [STEP/"C_input_eccentric.step",STEP/"C_input_eccentric.pdf",OUT/"C_input_eccentric.zip"]:
        obsolete.unlink(missing_ok=True)
    for jaw in ("D_release_cap","D_release_saddle"):
        (STEP/(jaw+".step")).unlink(missing_ok=True)
        (NYLON/(jaw+".stl")).unlink(missing_ok=True)
    (OUT/"checks"/"fabrication.json").write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")


if __name__=="__main__":
    generate()
