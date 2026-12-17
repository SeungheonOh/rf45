"""Fixed infinity frames and a pin-driven mirror in one short optical head."""
import argparse
import json
import math

import cadquery as cq
import ezdxf
import numpy as np
import shapely as geom

import body
import brightfinder
import build
import fasteners
import frame_check
import mounting
from body import BUY, CUT, METAL, axial, block, cross, pin, ring, rounded
from build_framelines import installed_models
from framelines import backs, bundle, entrance, frame, gain, gate_centers, power, scale, spec
from mechanism import OUT, cube_x, cube_y, cube_z, drive, eye_plane, head_shift, lens, rf, subject, travel


folder = OUT/"framelines"/"compact"
base = 70.
right = drive.tab_x
left = right-base
axis = 87.5
shift = (left-brightfinder.left,0,axis-brightfinder.axis)
mask = brightfinder.mask+shift[0]
guide = mask+spec.mask_thickness
edge = guide+spec.guide_thickness
rear,front = -14.2,20.8
low,high = -48.,59.
floor,ceiling = 70.5,104.5
sites = [-31-1j,-15+6j,30-1j,51-3j]
move_x = -48.
rod_x = right+head_shift.real+move_x
pin_start = 4.3
radius = .75
play = .005
moving = ("C_vane","C_shaft","C_carrier","C_mirror")
samples = np.linspace(0,travel,1401)


def angle(extension):
    return .5*math.atan2(base,subject(extension)-head_shift.imag)


def follower(extension):
    distance = pin_start+extension
    theta = angle(extension)
    return distance*math.sin(theta),distance*math.cos(theta)


def groove():
    path = geom.LineString([follower(ext) for ext in samples[::10]])
    return path.buffer(radius+play,quad_segs=64).simplify(.0001)


def cam_outline():
    nose = geom.LineString([(0,0),(0,4),(.1,9),(1.35,18.3)]).buffer(1.55,quad_segs=24)
    return nose.union(geom.Point(0,0).buffer(3.25,quad_segs=36))


def prism(profile):
    return (cq.Workplane("XY",origin=(right,0,73.1)).polyline(list(profile.exterior.coords)[:-1])
            .close().extrude(2).val())


def mirror_drive(add):
    axle = pin(right,73.1,80.6,2)
    add("C_shaft",axle,METAL,"hardware")
    blade = prism(cam_outline()).cut(prism(groove()),axle)
    add("C_vane",blade,METAL,"brass")
    add("C_bush",ring(right,75.25,80.45,3.5,2.003),BUY,"sleeve")
    add("C_pickup_pin",pin(complex(right,pin_start),71.1,75.3,radius),METAL,"hardware")
    shelf = block(-13,13,-3.2,1,80.6,82.5)
    backing = block(-13,13,-3.2,-1.5,82.5,92.5)
    holder = shelf.fuse(backing,pin(0,80.6,82.5,2.4)).clean()
    mirror = block(-13,13,-1.5,0,82.5,92.5)
    for name,shape,color in (("C_carrier",holder,"graphite"),("C_mirror",mirror,"mirror")):
        add(name,shape.rotate((0,0,0),(0,0,1),45).translate((right,0,0)),BUY if name=="C_mirror" else METAL,color)


def mount(add):
    web,pad,bend_y,bend_z = body.support_sections()
    half = body.mount.support_width/2
    bend = body.sheet_bend(bend_y,bend_z,body.mount.bend_radius,body.mount.strap,-half,half)
    saddle = web.fuse(bend,pad.intersect(block(-72,26,-24,42,68,71))).clean()
    for index,site in enumerate(sites):
        location = site+head_shift+move_x
        assert pin(location,69,70.5,2.55).cut(saddle).Volume()<1e-6,site
        seat = cq.Solid.makeCone(2.55,1.35,1.2,(location.real,location.imag,69))
        saddle = saddle.cut(seat,pin(location,68,72,1.35))
        screw = fasteners.countersunk(2.5,6,2.55)
        add(f"C_base_screw_{index}",screw.translate((site.real,site.imag,69)),BUY,"metal")
    add("C_saddle",saddle,METAL,"saddle")


def ticks(name):
    outline = frame(name,0)
    for corner in outline.corners():
        horizontal = -math.copysign(1,corner.real)
        vertical = -1j*math.copysign(1,corner.imag)
        if name=="Toyo":
            yield corner,corner+horizontal*2.5
            yield corner,corner+vertical*1.8
        else:
            yield corner+horizontal*.22,corner+horizontal*1.72
            yield corner+vertical*.22,corner+vertical*1.32


def artwork(name):
    for start,stop in ticks(name):
        margin = .5*spec.line
        yield geom.box(min(start.real,stop.real)-margin,min(start.imag,stop.imag)-margin,
                       max(start.real,stop.real)+margin,max(start.imag,stop.imag)+margin)


def collector(clearance=0):
    window = rounded(block(-2.4-clearance,11.6+clearance,10.45,front-.25+clearance,
                           axis-6-clearance,axis+6+clearance),"|Y",1.7)
    elbow = block(guide-clearance,5,10.35-clearance,13.5+clearance,axis-5.4,axis+5.4)
    return window.fuse(elbow).clean()


def reticle(add):
    aperture = cross(0,axis,mask-1,edge+1,spec.patch_port/2)
    foil = block(mask,guide,-11.2,11.2,axis-9,axis+9).cut(aperture)
    for name in backs:
        for window in artwork(name):
            start,bottom,end,top = window.bounds
            foil = foil.cut(block(mask-.1,guide+.1,start,end,axis+bottom,axis+top))
    add("C_dual_foil",foil,CUT,"graphite")
    light = block(guide,edge,-11.2,11.2,axis-9,axis+9).cut(aperture)
    add("C_light_guide",light.fuse(collector()).clean(),CUT,"label")


def optical_train(add):
    cube = block(left-cube_x/2,left+cube_x/2,-cube_y/2,cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",cube,BUY,"glass")
    add("C_L11482",axial(left,axis,9.05,11.9,14.25),BUY,"glass")
    add("C_L14340",axial(left,axis,eye_plane-4.8,eye_plane,6.8),BUY,"glass")
    add("C_L11744",cross(0,axis,brightfinder.near_face+shift[0],brightfinder.far_face+shift[0],1.5),BUY,"glass")
    add("C_spider",brightfinder.spider().translate(shift),CUT,"seal")
    reticle(add)


def opening():
    def section(station,width,height,corner):
        wire = cq.Workplane("XZ",origin=(left,station,axis)).rect(width,height).val()
        return wire.fillet2D(corner,wire.Vertices())
    return cq.Solid.makeLoft([section(11.89,27.2,25.6,6),section(front+.1,39.6,31.6,4)],ruled=True)


def housing(add):
    outer = rounded(block(low,high,rear,front,floor,ceiling),"|Z",3.)
    outer = rounded(outer,">Z or <Z",.55)
    port = rounded(block(right-13,right+11,10,front+1,axis-6,axis+6),"|Y",2)
    body_shell = outer.cut(opening(),port,
        axial(left,axis,9,12,14.33),axial(left,axis,7.95,9.1,10.1),
        axial(left,axis,rear-1,-8,6.86),
        block(left-7.81,left+7.81,-8.05,8.05,axis-7.58,axis+7.58),
        brightfinder.side_light().translate(shift),
        block(left+5.2,left+8.85,-8.6,-6,axis-6.6,axis+6.6),
        block(left+7.55,left+18.6,6,9,axis-8.3,axis+8.3),
        cross(0,axis,left+7.73,left+10,1.93),
        block(left+8.46,left+9.82,-.48,.48,axis-9.58,axis+9.58),
        block(mask-.06,edge+.06,-11.26,11.26,axis-9.06,axis+9.06),
        collector(.07),rounded(block(-2.47,11.67,20,22,axis-6.07,axis+6.07),"|Y",1.7),
        cross(0,axis,edge-.01,right-10,3.2),
        block(right-12,right+13,-12.3,11,80.5,94),
        pin(right,75.15,80.6,3.52),
        block(right-3.45,right+3.45,-3.4,20,72.9,75.5),
        block(right-3.26,right+3.26,2.2,front+1,70.94,73))
    for site in sites:
        body_shell = body_shell.cut(pin(site,69,76,1.25))
    for label,bottom,top,color in (("base",69,axis,"ebony"),("hood",axis,103,"ebony"),("cap",103,105,"metal")):
        part = body_shell.intersect(block(low-1,high+1,-16,22,bottom,top))
        add("C_compact_"+label,part,METAL,color)


def connector():
    front_face = lens.register
    shoulder = front_face-body.mount.plate
    disc = axial(0,0,shoulder,front_face,34.5)
    tongue = rounded(block(rod_x-6,rod_x+6,shoulder,front_face,25,56),"|Y",3)
    plate = disc.fuse(tongue).clean().cut(axial(0,0,shoulder-1,front_face+1,body.mount.copal_bore/2))
    return plate.cut(*[axial(rod_x,level,shoulder-1,front_face+1,1.1) for level in mounting.strip.levels])


def relocate(parts):
    for name,(solid,kind,color) in parts.items():
        if name=="A_pickup_plate":
            parts[name] = connector(),kind,color
        elif name.startswith(("A_pickup","A_pushrod","C_")) and name!="C_saddle":
            parts[name] = solid.translate((move_x,0,0)),kind,color
    strip,kind,color = parts["A_pushrod"]
    hole = pin(head_shift+complex(right+move_x,pin_start),70,74,radius)
    original = strip.Volume()
    strip = strip.cut(hole)
    assert abs(original-strip.Volume()-math.pi*radius**2*1.5)<1e-5
    parts["A_pushrod"] = strip,kind,color
    return parts


def camera():
    return relocate(build.scene(optical_train,housing,mount,mirror_drive))


def pose(parts,extension):
    updated = build.pose(parts,extension)
    origin = rod_x,head_shift.imag
    for name in moving:
        shape,kind,color = parts[name]
        turned = shape.rotate((*origin,0),(*origin,1),math.degrees(angle(extension)))
        updated[name] = turned,kind,color
    shape,kind,color = parts["C_pickup_pin"]
    updated["C_pickup_pin"] = shape.translate((0,extension,0)),kind,color
    return updated


def check_drive():
    slot = groove()
    clearance = math.inf
    for extension in samples:
        point = geom.Point(follower(extension))
        assert slot.contains(point)
        clearance = min(clearance,point.distance(slot.boundary)-radius)
        ray = 2*angle(extension)
        distance = subject(extension)-head_shift.imag
        assert abs(math.tan(ray)-base/distance)<1e-10
    assert clearance>.0045
    return {"pin_stations":len(samples),"min_radial_mm":clearance,"near_mirror_deg":math.degrees(angle(travel))}


def view_path(mark,pupil,fold):
    path = [np.array(point)+shift for point in frame_check.through_cube(mark,pupil,fold)]
    if not fold:
        direction = np.array([mark.real/scale,1.,mark.imag/scale])
        rim = path[-1]+direction*(11.9-spec.bezel_front)
        assert np.linalg.norm(rim-[left,11.9,axis])<14.25
        path.append(path[-1]+direction*(front-spec.bezel_front+.001))
    return path


def check_frames(parts):
    transparent = ("C_cube","C_L11482","C_L14340","C_dual_foil","C_light_guide")
    fixed = [shape for name,(shape,*_) in parts.items() if name.startswith("C_") and name not in transparent]
    hit = frame_check.locator(fixed)
    foil = frame_check.locator([parts["C_dual_foil"][0]])
    count = 0
    for name in backs:
        for start,stop in ticks(name):
            for mark in np.linspace(start,stop,9):
                for pupil in np.exp(2j*math.pi*np.arange(24)/24)*spec.full_field_pupil/2:
                    slope = (mark-bundle(mark,0,pupil))/power
                    entry = (mask-.01,mark.real-.01*slope.real,axis+mark.imag-.01*slope.imag)
                    exit_point = (guide+.01,mark.real+.06*slope.real,axis+mark.imag+.06*slope.imag)
                    assert not foil(entry,exit_point)
                    for fold in (False,True):
                        path = view_path(mark,pupil,fold)
                        for first,last in zip(path,path[1:]):
                            obstruction = hit(first,last)
                            assert not obstruction,(name,fold,mark,obstruction)
                    count += 1
    return count


def check_patch(parts,extension):
    opaque = [shape for name,(shape,*_) in parts.items() if name.startswith("C_") and
              name not in ("C_L11744","C_L14340","C_cube","C_mirror")]
    hit = frame_check.locator(opaque)
    theta = angle(extension)
    for pupil in np.exp(2j*math.pi*np.arange(48)/48)*gain*rf.pupil_diameter/2:
        start = (shift[0]+brightfinder.far_face+.001,pupil.real,axis+pupil.imag)
        pivot = (right+pupil.real/math.tan(math.pi/4+theta),pupil.real,axis+pupil.imag)
        face = (pivot[0]-(front-pupil.real)*math.tan(2*theta),front,axis+pupil.imag)
        assert not hit(start,pivot) and not hit(pivot,face)
    return 48


def external(parts):
    shapes = [shape for name,(shape,*_) in parts.items() if name[0] in "ACD" and
              shape.BoundingBox().ymax>front+head_shift.imag+.001]
    hit = frame_check.locator(shapes)
    report = {}
    for name in backs:
        corners = list(frame(name,0).corners())
        for label,first,last in (("left",0,1),("right",2,3),("bottom",0,2),("top",1,3)):
            blocked = 0
            for point in np.linspace(corners[first],corners[last],201):
                start = view_path(point,0,False)[-1]
                start[0] += move_x
                end = start+200*np.array([point.real/scale,1.,point.imag/scale])
                blocked += hit(start,end) is not None
            report[name+"_"+label] = blocked
    return report


def framing_error(extension):
    distance = subject(extension)
    factor = (distance-entrance)*(lens.f+extension)/(distance-lens.front_H_at_infinity-extension)
    origin = complex(left+head_shift.real+move_x,axis)
    result = {}
    for name in backs:
        offset = -origin*factor/(distance-entrance)+gate_centers[name]*(factor/lens.f-1)
        result[name] = {"center_miss_film_XZ_mm":[offset.real,offset.imag],"width_ratio":factor/lens.f}
    return result


def tooling():
    marks = geom.union_all([profile for name in backs for profile in artwork(name)])
    assert len(marks.geoms)==12
    designs = {
        "foil":([geom.box(-11.2,-9,11.2,9),*marks.geoms],spec.patch_port/2),
        "vane":([cam_outline(),groove()],2)}
    for label,(profiles,bore) in designs.items():
        drawing = ezdxf.new("R2010",units=ezdxf.units.MM)
        space = drawing.modelspace()
        for profile in profiles:
            space.add_lwpolyline(list(profile.exterior.coords)[:-1],close=True)
        space.add_circle((0,0),bore)
        output = folder/(label+".dxf")
        drawing.saveas(output)
        loaded = ezdxf.readfile(output)
        assert len(loaded.modelspace())==len(profiles)+1 and not loaded.audit().has_errors


def generate(cameras=False):
    assert __debug__
    folder.mkdir(parents=True,exist_ok=True)
    tooling()
    report = {"drive":check_drive(),"size_mm":[high-low,front-rear,ceiling-floor],
              "physical_base_mm":base,"effective_base_mm":base*gain,
              "fixed_frame_errors":{str(ext):framing_error(ext) for ext in (1,5,travel)}}
    parts = camera()
    close = pose(parts,travel)
    head = {name:item for name,item in parts.items() if name.startswith(("C_","A_pushrod"))}
    local = {name:(part.translate((-move_x,0,0)),kind,color)
             for name,(part,kind,color) in head.items() if name!="C_saddle"}
    report["rays_per_frame_channel"] = check_frames(local)
    print("Frame channels",report["rays_per_frame_channel"],flush=True)
    for extension in (0,3.5,7,10.5,travel):
        positioned = pose(head,extension)
        checks = build.overlap_check(positioned,0)
        aligned = {name:(part.translate((-move_x,0,0)),kind,color)
                   for name,(part,kind,color) in positioned.items() if name!="C_saddle"}
        report[f"pose_{extension}"] = {"intersections_checked":checks,"patch_paths":check_patch(aligned,extension)}
        print(extension,checks,flush=True)
    for suffix,model in (("",parts),("_near",close)):
        report["scene_blocked_per_201"+suffix] = external(model)
        for name,include in (("Toyo","ABCD"),("Lomo","ACDL")):
            selected = {key:item for key,item in model.items() if key[0] in include}
            report[name+suffix] = build.overlap_check(selected,0,extra_only=name=="Lomo")
            print(name+suffix,report[name+suffix],flush=True)
        installed = {key:item for key,item in model.items() if key in head}
        build.assembly(installed,"compact"+suffix,folder=folder)
    (folder/"checks.json").write_text(json.dumps(report,indent=2,allow_nan=False)+"\n")
    if cameras:
        installed_models(folder,parts,close)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras",action="store_true")
    generate(parser.parse_args().cameras)
