import math
import cadquery as cq
import fasteners as stock
import heatsets as heat
from body import PRINT, BUY, METAL, CUT, block, pin, ring, axial, cross, rounded, wall_sites, vertical_holes, bevel
from mechanism import (drive, rf, pivot, mirror, motion, outline, eye_plane, aux_start, cube_x, cube_y, cube_z, park_pin)
from mechanism import fits, fixed_bore, cam_hook, setup_hole
from cassette import seats, supports, pocket, foot_z, upper_z, return_spring
from trim import mirror_stage, trim
from pins import pins

axis = rf.axis_z
left = -mirror.real
right = mirror.real
beam = mirror.imag
main_front = beam+rf.main_front
main_radius = rf.main_OD/2+rf.main_radial_clearance
eye_rim = eye_plane-rf.eye_thickness+rf.eye_sag
aux_end = aux_start+rf.aux_thickness
plate_y = rf.front-rf.retainer_thickness
retainer_sites = [(left+side*rf.retainer_pitch/2,axis+level*rf.retainer_pitch/2)
                  for side in [-1,1] for level in [-1,1]]
bay = [-27.5-8j,3-8j,32-1j,53-1j,61-10j,85-10j,85+12j,70+18.4j,-27.5+18.4j]
cover_right = 91.80
fasteners = [-43+6j,-32-3j,-32+16j,10-10j,47-8j,83.5+16.2j,89+9j,89-10j]
clamps = [left-13-10.2j,left+13-10.2j,-37-10.5j,24-10.5j,58-10.5j,89.30+15.25j]


def swivel(shape, center, radians):
    return shape.rotate((0,0,0),(0,0,1),math.degrees(radians)).translate((center.real,center.imag,0))


def planar(points, low, high):
    return (cq.Workplane("XY",origin=(0,0,low)).polyline([(float(item.real),float(item.imag))
            for item in points]).close().extrude(high-low).val())


def skin(bottom,top,extra=0):
    return rounded(block(-47-extra,cover_right+extra,rf.rear+1.4-extra,rf.front-1.25+extra,bottom,top),"|Z",3+extra)


def dowel(add, name, center,stock=pins):
    spec = stock[name]
    shape = pin(center,*spec.ends(),spec.reference_od/2)
    add(name,bevel(shape,"%Circle",.30),BUY,"hardware")


def platforms(add,layout=None):
    lift = getattr(layout,"mirror_lift",0)
    if layout is None:
        sites,studs,fulcrum,stop = fasteners,clamps,pivot,park_pin()
    else:
        sites,studs,fulcrum,stop = layout.sites,layout.studs,layout.pivot,layout.stop()
    access = skin(70.5,72.5)
    if layout is None:
        opening = block(drive.tab_x-6,drive.tab_x+6,drive.input_y-4,rf.front+1,69,74)
        access = seats(access.cut(opening))
        supports(add)
    elif hasattr(layout,"support"):
        access = layout.support(add,access.cut(layout.opening()))
    else:
        access = seats(access.cut(layout.opening()),(fulcrum,mirror),layout.posts)
        supports(add,(fulcrum,mirror),layout.posts,layout.bridge,lift)
    access = vertical_holes(access,sites,69,74,1.12)
    tapped = getattr(layout,"tapped",())
    access = vertical_holes(access,[site for site in wall_sites() if site not in tapped],69,74,1.35)
    for site in tapped:
        access = access.fuse(pin(site,72.4,75.4,2.6)).clean().cut(pin(site,70,76,1.25))
    access = vertical_holes(access,studs,69,74,1.15)
    for center in sites+studs[2:]:
        access = access.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    add("C_flush_service_cover",access.cut(pin(stop,69,74,fits.pin_seat/2)),METAL,"body")
    for label,pattern,length,base in [("cover",sites,5,72.5),("clamp",studs,25,axis)]:
        for index,site in enumerate(pattern):
            insert = heat.installed(heat.kit.M2,heat.vertical(site,base),heat.below)
            add(f"C_{label}_insert_{index}",insert,BUY,"brass")
            screw = stock.countersunk(2,length,2.1)
            add(f"C_{label}_screw_{index}",screw.translate((site.real,site.imag,70.5)),BUY,"hardware")
    dowel(add,"C_park_stop",stop,getattr(layout,"stock",pins))
    for label,center in [("pivot",fulcrum),("mirror",mirror)]:
        for side,start in [("foot",foot_z),("upper",upper_z+(lift if label=="mirror" else 0))]:
            add(f"C_{label}_{side}_MR74",ring(center,start,start+2,3.5,drive.shaft/2),BUY,"hardware")
    dowel(add,"C_fulcrum",fulcrum)
    for index,site in enumerate(wall_sites()):
        if site not in tapped:
            base = 70.5 if site.real < -47 else 72.5
            insert = heat.installed(heat.kit.M25,heat.vertical(site,base),heat.below)
            add(f"C_fork_insert_{index}",insert,BUY,"brass")
        screw = stock.countersunk(2.5,6 if site.real < -47 or site in tapped else 8,2.55)
        add(f"C_fork_screw_{index}",screw.translate((site.real,site.imag,69)),BUY,"metal")


def eccentric():
    disc = pin(0,73.2,75.6,trim.eccentric_shank/2).fuse(pin(0,75.6,78.1,3.2))
    return disc.cut(pin(trim.eccentricity,73,79,fits.pin_seat/2),block(-4,4,-.4,.4,77.3,79))


def rocker():
    start = -drive.input_arm-trim.eccentricity
    lead = math.radians(drive.output_lead_deg)
    nose = drive.output_arm*complex(math.cos(lead),math.sin(lead))
    beam_arm = (cq.Workplane("XY",origin=(0,0,73.1)).moveTo(start,5)
                .bezier([(start+4,5),(-55,3.15),(-52,3.15)],includeCurrent=True)
                .lineTo(-40,3.15)
                .bezier([(-24,3.15),(-15,1.6),(-6,4)],includeCurrent=True)
                .bezier([(-1,5.4),(4,5),(nose.real,nose.imag+3.45)],includeCurrent=True)
                .threePointArc((nose.real+3.45,nose.imag),(nose.real,nose.imag-3.45))
                .bezier([(6,nose.imag-3.45),(4,-4.6),(0,-4.6)],includeCurrent=True)
                .bezier([(-10,-4.6),(-20,-.65),(-40,-1.6)],includeCurrent=True)
                .bezier([(-51,-2.1),(-55,-5),(start,-5)],includeCurrent=True)
                .threePointArc((start-5,0),(start,5)).close().extrude(2.5).val())
    return beam_arm.cut(pin(start,72,76,trim.eccentric_seat/2),pin(nose,72,76,fits.pin_seat/2),
                        pin(0,72,76,fixed_bore/2),axial(start,74.35,1.5,6,.8))


def linkage(add, ext):
    state = motion(ext)
    add("C_rocker",swivel(rocker(),pivot,state.phi),METAL,"arm")
    start = -drive.input_arm-trim.eccentricity
    add("C_input_eccentric",swivel(eccentric().translate((start,0,0)),pivot,state.phi),METAL,"sleeve")
    contact = trim.eccentric_shank/2
    trim_screw = axial(start,74.35,contact,contact+3,.8)
    key = cq.Workplane("XZ",origin=(start,contact+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",swivel(trim_screw.cut(key.extrude(.8).val()),pivot,state.phi),BUY,"brass")
    for label,center,low in [("input",state.pickup,70.75),("output",state.roller,76.25)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"metal")
        dowel(add,"C_"+label+"_pin",center)
    cam = planar(outline(),75.9,78.7).cut(pin(0,75,79,fixed_bore/2),pin(cam_hook,75,79,.65),
                                         pin(setup_hole,75,79,1.1))
    add("C_profile_cam",swivel(cam,mirror,state.theta),METAL,"cam")
    dowel(add,"C_spindle",mirror)
    add("C_torsion_return",return_spring(state.theta),BUY,"spring")
    mirror_stage(add,state.theta)


def main_profile(pocket):
    def sphere(radius):
        return rf.main_seat_center + math.sqrt(rf.main_seat_R**2-radius**2)

    origin = (left,beam+(0 if pocket else rf.main_relief),axis)
    join = rf.main_cone_start
    land = rf.main_seat_land
    end = rf.front+1 if pocket else rf.main_front-rf.main_relief
    outside = main_radius if pocket else rf.main_OD/2
    assert outside>rf.main_cone_end and rf.main_cone_y<end
    start = math.sqrt(rf.main_seat_R**2-(land-rf.main_seat_center)**2) if pocket else 0
    mid = (start+join)/2
    path = cq.Workplane("XY",origin=origin).moveTo(0,sphere(start))
    if pocket:
        path = path.lineTo(start,land)
    path = path.threePointArc((mid,sphere(mid)),(join,sphere(join))).lineTo(rf.main_cone_end,rf.main_cone_y)
    shelf = rf.main_cone_y+(rf.main_relief if pocket else 0)
    if pocket:
        path = path.lineTo(rf.main_cone_end,shelf)
    return (path.lineTo(outside,shelf).lineTo(outside,end).lineTo(0,end)
            .close().revolve(360,(0,0),(0,1)).val())


def faceplate(add):
    plate = block(-96,left+20.9,plate_y,rf.front,70.5,110.5)
    plate = rounded(plate,"|Y and <X",rf.case_radius)
    plate = plate.cut(axial(left,axis,plate_y-1,rf.front+1,16.4))
    for index,(xpos,zpos) in enumerate(retainer_sites):
        recess = cq.Solid.makeCone(1.1,2.15,1.05,(xpos,rf.front-1.05,zpos),(0,1,0))
        plate = plate.cut(axial(xpos,zpos,plate_y-1,rf.front+1,1.1),recess)
        foot = (xpos,plate_y,zpos)
        insert = heat.installed(heat.kit.M2,foot,heat.front)
        add(f"C_bezel_insert_{index}",insert,BUY,"brass")
        screw = stock.along_y(stock.countersunk(2,4,2.15),xpos,rf.front,zpos,-1)
        add(f"C_bezel_screw_{index}",screw,BUY,"sleeve")
    add("C_bezel",plate,METAL,"brass")
    seal = axial(left,axis,main_front,plate_y,rf.gasket_OD/2)
    seal = seal.cut(axial(left,axis,main_front-1,plate_y+1,rf.gasket_ID/2))
    add("C_main_gasket",seal,CUT,"seal")


def pcx():
    radius = rf.eye_OD/2
    curvature = (radius**2+rf.eye_sag**2)/(2*rf.eye_sag)
    center = curvature-rf.eye_thickness
    mid = center-math.sqrt(curvature**2-(radius/2)**2)
    return (cq.Workplane("XY",origin=(left,eye_plane,axis)).moveTo(0,-rf.eye_thickness)
            .threePointArc((radius/2,mid),(radius,rf.eye_sag-rf.eye_thickness))
            .lineTo(radius,0).lineTo(0,0).close().revolve(360,(0,0),(0,1)).val())


def patch_window(low,high,offset=0):
    return rounded(block(right-19-offset,right+11+offset,low,high,
                         axis-7-offset,axis+7+offset),"|Y",rf.window_radius+offset)


def surrounds(add):
    patch = patch_window(rf.front-1.5,rf.front-.3,2.15)
    patch = patch.cut(patch_window(rf.front-2,rf.front+1,.15))
    add("C_window_surround",patch,METAL,"brass")
    ocular = axial(left,axis,rf.rear+.15,rf.rear+1.35,12.3)
    ocular = ocular.cut(axial(left,axis,rf.rear-1,rf.rear+2,8.9))
    add("C_eye_surround",ocular,METAL,"brass")


def finder_blank():
    case = block(-96,96,rf.rear,rf.front,70.5,110.5)
    case = rounded(case,"|Y",rf.case_radius)
    return rounded(case,">Y or <Y",rf.edge_radius)


def standard_bay(body):
    body = body.cut(planar(bay,72,79),pocket())
    body = body.cut(block(drive.tab_x-6,drive.tab_x+6,17,rf.front+1,69,73.35))
    body = body.cut(block(-21.8,-19.2,17,rf.front+1,72,74.35),
                    axial(-20.5,74.35,17,rf.front+1,1.30))
    center = pivot-(drive.input_arm+trim.eccentricity)*complex(math.cos(motion(0).phi),math.sin(motion(0).phi))
    body = body.cut(pin(center,78.5,axis,2.7))
    for xmin,xmax in [(-51,-19),(-16,20),(23,53)]:
        near_edge = max(9,pivot.imag+3.5+fits.pocket_relief+1.8) if xmin<pivot.real<xmax else 9
        radius = min(3,(rf.front-2-near_edge)/2-.1)
        body = body.cut(rounded(block(xmin,xmax,near_edge,rf.front-2,81.5,108),"|Z",radius))
    for xmin,xmax in [(-51,-41),(-33,20),(28,54)]:
        body = body.cut(rounded(block(xmin,xmax,rf.rear+1.8,-9,81.5,108),"|Z",1.8))
    return body


def housing(layout=None):
    body = finder_blank().cut(skin(69,72.5,.12),pin(mirror,77,83,3.5+fits.pocket_relief))
    body = standard_bay(body) if layout is None else layout.cavity(body)
    sites,studs = (fasteners,clamps) if layout is None else (layout.sites,layout.studs)
    for site in wall_sites():
        if site in getattr(layout,"tapped",()):
            continue
        base = 70.5 if site.real < -47 else 72.5
        body = body.cut(heat.pilot(heat.kit.M25,heat.vertical(site,base),heat.below))
    body = body.cut(*[heat.pilot(heat.kit.M2,heat.vertical(site,72.5),heat.below) for site in sites])
    body = vertical_holes(body,studs,64,axis,1.15)
    body = body.cut(*[heat.pilot(heat.kit.M2,heat.vertical(site,axis),heat.below,heat.clamp_depth) for site in studs])
    for center in studs[:2]:
        body = body.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    body = body.cut(block(left-cube_x/2-.05,left+cube_x/2+.05,eye_plane,beam+cube_y/2+.25,
                          axis-cube_z/2-.1,axis+cube_z/2+.1))
    body = body.cut(axial(left,axis,-17,eye_rim,8.75),
                    axial(left,axis,eye_rim-.2,eye_plane,rf.eye_OD/2+.2))
    throat = block(left-cube_x/2-.05,left+cube_x/2+.05,beam+cube_y/2,
                   beam+rf.main_seat_land+.1,axis-cube_z/2-.1,axis+cube_z/2+.1)
    body = body.cut(throat,main_profile(True),block(-97,left+21.15,plate_y,rf.front+1,69,112))
    for xpos,zpos in retainer_sites:
        body = body.cut(heat.pilot(heat.kit.M2,(xpos,plate_y,zpos),heat.front))
    body = body.cut(cross(beam,axis,left+7,aux_end,rf.aux_OD/2+.2),
                    cross(beam,axis,aux_end-.1,left+29,6),cross(beam,axis,left+29,right-10,6.5))
    mirror_space = block(right-13.5,right+13.5,beam-13.25,beam+13,81.3,axis+10.5)
    corner = max((edge for edge in mirror_space.Edges() if edge.BoundingBox().zlen>1),
                 key=lambda edge:edge.Center().x+edge.Center().y)
    body = body.cut(mirror_space.fillet(2.5,[corner]),
                    patch_window(10,rf.front+1),patch_window(rf.front-1.55,rf.front+1,2.3),
                    axial(left,axis,rf.rear-1,rf.rear+1.4,12.45))
    return body.clean()


def optics(add,layout=None):
    splitter = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",splitter,BUY,"glass")
    add("C_L6008_blank",main_profile(False),BUY,"glass")
    add("C_L11191_blank",pcx(),BUY,"glass")
    add("C_NMN_blank",cross(beam,axis,aux_start,aux_end,rf.aux_OD/2),BUY,"glass")
    faceplate(add)
    surrounds(add)
    body = housing(layout)
    for label,low,high in [("lower",65,axis),("upper",axis,112)]:
        half = body.intersect(block(left-26,right+26,-37,45,low,high))
        add("C_shell_"+label,half,PRINT,"body")
    start = left+cube_x/2
    shim = cross(beam,axis,start,aux_start,6.5).cut(cross(beam,axis,start-1,aux_start+1,5.7))
    add("C_aux_shim_low",shim,CUT,"seal")
