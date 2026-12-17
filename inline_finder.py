"""Enclosed real-image finder and translating three-track cam on the stock RF datums."""
import argparse
import json
import math

import cadquery as cq
import ezdxf
import numpy as np
import shapely as geom

import build
import finder
import frame_check
import real_image as optics
from body import BUY, CUT, METAL, PRINT, axial, block, cross, pin, rounded
from build_framelines import installed_models
from finder import axis, left
from mechanism import cube_x, cube_y, cube_z, drive, head_shift, travel
from mounting import top


screen = optics.image_two
front_eye = screen-optics.eye_gap-optics.plate_correction
rear_eye = front_eye-optics.eye_space
aux_shift = (cube_y-cube_x)/2*(1/optics.index-1)
stroke = .64
peg = .7
play = .035
guide_x = left-11.5
transfer = left+15
feed = -5.
grid = np.linspace(0,travel,57)


def lens_blank(position,diameter,focal):
    radius = diameter/2
    curve = abs(focal)*1.24
    sag = curve-math.sqrt(curve**2-radius**2)
    half = sag+.38 if focal>0 else .65
    def height(distance):
        return half-math.copysign(curve-math.sqrt(curve**2-distance**2),focal)
    rim = height(radius)
    mid = height(radius/2)
    return (cq.Workplane("XY",origin=(left,position,axis)).moveTo(0,-half)
            .threePointArc((radius/2,-mid),(radius,-rim)).lineTo(radius,rim)
            .threePointArc((radius/2,mid),(0,half)).close().revolve(360,(0,0),(0,1)).val())


def channel(add,patch):
    def place(name,shape,kind,finish):
        if patch:
            shape = shape.rotate((left,0,0),(left,0,1),-90).translate((aux_shift,0,0))
        add(("C_patch_" if patch else "C_scene_")+name,shape,kind,finish)
    start = optics.image_one+optics.back_focus
    nose = optics.front_face
    stock = axial(left,axis,start,nose,7)
    lens = axial(left,axis,start-.1,nose+.1,optics.front_radius)
    place("LN013_barrel",stock.cut(lens),BUY,"lens")
    place("LN013_core",axial(left,axis,start,nose,optics.front_radius),BUY,"glass")
    spacer = axial(left,axis,start+.1,nose-.1,7.14).cut(axial(left,axis,start,nose,7.01))
    place("objective_wrap",spacer,CUT,"seal")
    station = optics.image_one-optics.field_gap
    place("L13903",lens_blank(station,9.6,optics.field),BUY,"glass")
    sleeve = axial(left,axis,station-1,station+1,5.34).cut(axial(left,axis,station-2,station+2,4.83))
    place("field_sleeve",sleeve,METAL,"sleeve")
    if patch:
        hole = optics.image_one
        aperture = block(left-.12,left+.12,hole-.2,hole+.2,axis-.066,axis+.066)
        place("field_stop",axial(left,axis,hole-.025,hole+.025,5.2).cut(aperture),CUT,"seal")


def barrels(add):
    add("C_cube",block(left-cube_x/2,left+cube_x/2,-cube_y/2,cube_y/2,axis-cube_z/2,axis+cube_z/2),BUY,"glass")
    channel(add,False)
    channel(add,True)
    state = optics.zoom(0)
    for group,code,station,diameter,focal in [
            ("variator","L13551",state.front,16,optics.first),
            ("compensator","L5922",state.rear,15.5,optics.second)]:
        prefix = "C_"+group+"_"
        add(prefix+code,lens_blank(station,diameter,focal),BUY,"glass")
        ring = axial(left,axis,station-3.1,station+3.1,9.5)
        stem = block(left-1.35,left+1.35,station-1.35,station+1.35,axis+8.5,102.6)
        plunger = pin(complex(left,station),102.6,105.5,peg)
        bore = axial(left,axis,station-4,station+4,diameter/2+.05)
        add(prefix+"cell",ring.fuse(stem,plunger).cut(bore).clean(),METAL,"sleeve")
    add("C_eye_L10992",lens_blank(front_eye,25,optics.eye_front),BUY,"glass")
    add("C_eye_L6711",lens_blank(rear_eye,22.8,optics.eye_rear),BUY,"glass")


def track(profile):
    return geom.LineString(profile).buffer(peg+play,quad_segs=24).simplify(.0006)


def grooves():
    return [track([(left-stroke*ext,getattr(optics.zoom(ext),name)) for ext in grid])
            for name in ("front","rear")]+[
            track([(transfer-stroke*ext,feed+ext) for ext in grid]),
            track([(guide_x+optics.shift(ext).real,screen-ext) for ext in grid])]


def check_tracks():
    profiles = grooves()
    clearances = dict.fromkeys(("variator","compensator","input","reticle"),math.inf)
    for extension in optics.stations:
        current = optics.zoom(extension)
        slide = stroke*extension
        centers = [(left-slide,current.front),(left-slide,current.rear),(transfer-slide,feed+extension),
                   (guide_x+optics.shift(extension).real,screen-extension)]
        for name,path,center in zip(clearances,profiles,centers):
            point = geom.Point(center)
            assert path.contains(point)
            clearance = point.distance(path.boundary)-peg
            assert clearance>.03,(extension,name,clearance)
            clearances[name] = min(clearances[name],clearance)
    outer = geom.box(-89,-36,-57,12)
    web = min(path.distance(outer.boundary) for path in profiles[:3])
    assert web>2 and all(outer.contains(path) for path in profiles[:3])
    for index,path in enumerate(profiles[:3]):
        for earlier in profiles[:index]:
            assert path.distance(earlier)>2
    return clearances


def tooling(folder):
    document = ezdxf.new("R2010",units=ezdxf.units.MM)
    space = document.modelspace()
    document.layers.add("Slide",color=7)
    space.add_lwpolyline([(-89,-36),(-57,-36),(-57,12),(-89,12)],close=True,dxfattribs={"layer":"Slide"})
    for index,(name,path) in enumerate(zip(("Variator","Compensator","Input","FocusLink"),grooves())):
        document.layers.add(name,color=index+1)
        space.add_lwpolyline(list(path.exterior.coords)[:-1],close=True,dxfattribs={"layer":name})
    document.saveas(folder/"cam_slots.dxf")
    plate = ezdxf.new("R2010",units=ezdxf.units.MM)
    space = plate.modelspace()
    plate.layers.add("Glass",color=7)
    space.add_lwpolyline([(-9,-7),(9,-7),(9,7),(-9,7)],close=True,dxfattribs={"layer":"Glass"})
    for index,name in enumerate(optics.backs):
        plate.layers.add(name,color=index+1)
        for start,stop in optics.marks(name,0):
            space.add_lwpolyline([(start.real,start.imag),(stop.real,stop.imag)],
                                 dxfattribs={"layer":name,"const_width":.08})
    plate.saveas(folder/"reticle.dxf")
    for file,count in (("reticle",17),("cam_slots",5)):
        loaded = ezdxf.readfile(folder/(file+".dxf"))
        assert loaded.units==ezdxf.units.MM and len(loaded.modelspace())==count and not loaded.audit().has_errors


def die(profile,level):
    return (cq.Workplane("XY",origin=(0,0,level)).polyline(list(profile.exterior.coords)[:-1])
            .close().extrude(4).val())


def cams(add):
    front,rear,conversion,parallax = grooves()
    blank = block(-89,-57,-36,12,103,105)
    slider = blank.cut(*[die(path,102) for path in (front,rear,conversion)])
    add("C_zoom_slide",slider,METAL,"cam")
    center = drive.tab_x
    tie = block(-89,center+2.5,feed-1.6,feed+1.6,107,109)
    spine = block(-89,-82.5,screen-16,feed,107,109)
    return_arm = block(center-2.5,center+2.5,feed,26,107,109)
    foot = block(center-2.5,center+2.5,23,26,top,108)
    drive_pin = pin(complex(transfer,feed),102.8,107,peg)
    link = tie.fuse(spine,return_arm,foot,drive_pin).clean().cut(die(parallax,106))
    add("C_focus_link",link,METAL,"arm")


def bright_frame(add):
    glass = block(left-9,left+9,screen-optics.plate_thickness,screen,axis-7,axis+7)
    add("C_reticle_glass",glass,CUT,"glass")
    frame = block(left-14,left+14,screen-.75,screen+.75,axis-9,axis+10)
    opening = block(left-9.02,left+9.02,screen-1,screen+1,axis-7.02,axis+7.02)
    frame = frame.cut(opening)
    motion = optics.shift(travel)
    for index,offset in enumerate((-11.5,11.5)):
        origin = left+offset
        length = abs(motion)+2*(peg+play)
        tilt = math.degrees(math.atan2(motion.imag,motion.real))
        cut = (cq.Workplane("XZ",origin=(origin-motion.real/2,screen+2,axis-motion.imag/2))
               .slot2D(length,2*(peg+play),tilt).extrude(4).val())
        frame = frame.cut(cut)
        add(f"C_mask_guide_{index}",axial(origin,axis,screen-1.6,screen+1.6,peg),METAL,"hardware")
    follower = pin(complex(guide_x,screen),axis+9,111.1,peg)
    collector = block(left-6,left+6,screen-.25,screen+.25,axis+7,110)
    add("C_reticle_frame",frame.cut(collector).fuse(follower).clean(),METAL,"graphite")
    add("C_reticle_collector",collector,CUT,"trim")
    for name in optics.backs:
        for index,(start,stop) in enumerate(optics.marks(name,0)):
            pad = .04
            low = min(start.real,stop.real)-pad
            high = max(start.real,stop.real)+pad
            bottom = min(start.imag,stop.imag)-pad
            upper = max(start.imag,stop.imag)+pad
            if index%2==1 and name=="Toyo":
                if start.imag<stop.imag:
                    bottom += 2*pad
                else:
                    upper -= 2*pad
            piece = block(left+low,left+high,screen,screen+.015,axis+bottom,axis+upper)
            add(f"C_reticle_{name}_{index}",piece,CUT,"label" if name=="Toyo" else "trim")


def enclosure(add):
    body = finder.mirror_opening(finder.case_with_drive(finder.clamps))
    blank = finder.finder_blank()
    extension = rounded(block(-102,-44,rear_eye-6,-8,70.5,110.5),"|Y",4).cut(blank)
    nose = rounded(block(-94,-56,15,31.1,73,109),"|Y",4).cut(blank)
    shoulder = rounded(block(37,51,15,42,70.5,110.5),"|Y",2).cut(blank)
    body = body.fuse(extension,nose,shoulder).clean()
    body = body.cut(axial(left,axis,7.99,33,5.35),axial(left,axis,14.86,33,7.15),
                    cross(0,axis,left+7.74,65,5.35),cross(0,axis,left+14.76,left+30.75,7.15))
    body = body.cut(axial(left,axis,screen+.8,-7.99,9.6),
                    block(left-1.48,left+1.48,-36,-10,axis+8,106),
                    axial(left,axis,rear_eye-7,rear_eye+4,11.48),
                    axial(left,axis,rear_eye+4,screen-1.9,12.62),
                    axial(left,axis,screen-2,screen-.8,10.4),
                    block(left-14.2,left+15.45,screen-.86,screen+.86,axis-11.1,axis+10.2),
                    block(guide_x-.85,guide_x+2.1,screen-.9,screen+.9,axis+7,111),
                    block(left-6.2,left+7.5,screen-.45,screen+.45,axis+7,111))
    for offset in (-11.5,11.5):
        body = body.cut(axial(left+offset,axis,screen-1.7,screen+1.7,peg+.02))
    body = body.cut(block(-89.4,-47.65,-36.12,12.12,102.9,105.8),
                    block(-89.3,47,-7,11,106.65,111),
                    block(-89.3,-82.2,screen-16.3,-5,106.65,111),
                    block(41,47,-6,40.5,106.65,111),
                    block(41,47,22.5,40.5,71,109),
                    block(40.7,47.3,18,43,71,73.1),
                    block(-61,-59,-6,10,102.65,108))
    split = [(69,axis,"base"),(axis,102.9,"barrel"),(102.9,106.65,"race"),(106.65,111,"cover")]
    for low,high,label in split:
        stock = block(-110,105,-90,50,low,high)
        solids = body.intersect(stock).Solids()
        for index,solid in enumerate(solids):
            add(f"C_inline_{label}_{index}",solid,PRINT,"body")
    roof = block(-102,-44,rear_eye-6,-8,110.5,113.5).fuse(
        block(-96,96,-15,20,110.5,113.5),block(37,51,15,42,110.5,113.5)).clean()
    window = block(left-8,left+9,screen-1.75,screen+1.75,110.5,113.5)
    roof = roof.cut(block(guide_x-.9,guide_x+2.2,screen-1,screen+1,110,111.4),window)
    add("C_inline_lid",roof,PRINT,"body")
    add("C_daylight",window,BUY,"glass")


def optics_head(add):
    barrels(add)
    cams(add)
    bright_frame(add)
    enclosure(add)


def offset(name,extension):
    current = optics.zoom(extension)
    initial = optics.zoom(0)
    shift = optics.shift(extension)
    if name.startswith("C_reticle_"):
        return shift.real,0,shift.imag
    if name.startswith("C_variator_"):
        return 0,current.front-initial.front,0
    if name.startswith("C_compensator_"):
        return 0,current.rear-initial.rear,0
    if name=="C_focus_link":
        return 0,extension,0
    if name=="C_zoom_slide":
        return stroke*extension,0,0


def pose(camera,extension):
    result = build.pose(camera,extension)
    for name,(shape,kind,color) in camera.items():
        delta = offset(name,extension)
        if delta is not None:
            result[name] = shape.translate(delta),kind,color
    return result


def bore_check(parts,extension):
    fixed = [shape for name,(shape,_,color) in parts.items() if name.startswith("C_") and
             color!="glass" and not name.startswith(("C_reticle_Toyo","C_reticle_Lomo"))]
    hit = frame_check.locator(fixed)
    state = optics.zoom(extension)
    count = 0
    for name in optics.backs:
        for point in optics.target(name,extension).corners():
            for pupil in [0]+[optics.radius*np.exp(1j*angle) for angle in np.arange(8)*math.pi/4]:
                heights = dict(optics.reverse(state,point,pupil))
                path = [(rear_eye-optics.relief,pupil),(rear_eye,heights["eye_lens"]),
                        (front_eye,heights["eye_field"]),(screen,point),(state.rear,heights["compensator"]),
                        (state.front,heights["variator"]),(-cube_y/2,heights["cube_back"]),
                        (cube_y/2,heights["cube_front"]),(optics.image_one-optics.field_gap,heights["condenser"]),
                        (optics.image_one,heights["first_image"])]
                for (start,low),(end,high) in zip(path,path[1:]):
                    blockage = hit(frame_check.offset(low,start),frame_check.offset(high,end))
                    assert not blockage,(name,extension,start,end,blockage)
                count += 1
    return count


def obstruction(parts,extension):
    forward = optics.front_face+.001
    shapes = [shape for name,(shape,*_) in parts.items() if name[0] in "ACD"
              and shape.BoundingBox().ymax>forward+head_shift.imag]
    hit = frame_check.locator(shapes)
    report = {}
    for name in optics.backs:
        corners = list(optics.target(name,extension).corners())
        for label,first,last in (("left",0,1),("right",2,3),("bottom",0,2),("top",1,3)):
            blocked = 0
            for point in np.linspace(corners[first],corners[last],201):
                angle = point*optics.factor/(optics.zoom(extension).magnification*optics.objective)
                path = [frame_check.offset(angle*(station+head_shift.imag-optics.entrance),station)
                        for station in (forward,200)]
                blocked += hit(*path) is not None
            report[name+"_"+label] = blocked
    return report


def generate(cameras=False):
    assert __debug__
    folder = optics.folder
    folder.mkdir(parents=True,exist_ok=True)
    checks = {"minimum_slot_radial_clearance_mm":check_tracks()}
    tooling(folder)
    camera = build.scene(optics_head)
    assert camera["C_focus_link"][0].distance(camera["A_pushrod"][0])<1e-6
    print("Solids",len(camera),flush=True)
    close = pose(camera,travel)
    for suffix,parts in (("",camera),("_near",close)):
        checks["clear_corner_paths"+suffix] = bore_check(parts,travel if suffix else 0)
        checks["scene_blocked_per_201"+suffix] = obstruction(parts,travel if suffix else 0)
        for label,include in (("Toyo","ABCD"),("Lomo","ACDL")):
            selected = {key:item for key,item in parts.items() if key[0] in include}
            checks[label+suffix] = build.overlap_check(selected,0,extra_only=label=="Lomo")
            print(label+suffix,checks[label+suffix],flush=True)
        finder_parts = {name:item for name,item in parts.items() if name.startswith(("C_","A_pushrod"))}
        build.assembly(finder_parts,"inline"+suffix,folder=folder)
    middle = {name:item for name,item in pose(camera,travel/2).items() if name.startswith(("C_","A_pushrod"))}
    checks["clear_corner_paths_mid"] = bore_check(middle,travel/2)
    checks["mid_moving_head"] = build.overlap_check(middle,travel/2,grouping=lambda name:offset(name,travel/2) or "fixed")
    (folder/"geometry.json").write_text(json.dumps(checks,indent=2)+"\n")
    if cameras:
        installed_models(folder,camera,close)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras",action="store_true")
    generate(parser.parse_args().cameras)
