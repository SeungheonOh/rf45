import math
import cadquery as cq
from body import PRINT, BUY, METAL, block, pin, ring, axial, cross, rounded, wall_sites, vertical_holes, bevel
from mechanism import (drive, rf, pivot, mirror, motion, outline, eye_plane, aux_start, cube_x, cube_y, cube_z, park_pin)

axis = rf.axis_z
left = -mirror.real
right = mirror.real
beam = mirror.imag
main_front = beam+rf.main_front
main_radius = rf.main_OD/2+rf.main_radial_clearance
eye_rim = eye_plane-rf.eye_thickness+rf.eye_sag
aux_end = aux_start+rf.aux_thickness
bay = [-27.5-8j,3-8j,32-1j,53-1j,61-10j,85-10j,85+12j,70+18.4j,-27.5+18.4j]
fasteners = [-43+6j,-32-3j,-32+16j,10-10j,47-8j,83+16j,88+9j,88-10j]
clamps = [left-13-10.5j,left+13-10.5j,-37-10.5j,24-10.5j,58-10.5j,90+1j]


def swivel(shape, center, radians):
    return shape.rotate((0,0,0),(0,0,1),math.degrees(radians)).translate((center.real,center.imag,0))


def planar(points, low, high):
    return (cq.Workplane("XY",origin=(0,0,low)).polyline([(float(item.real),float(item.imag))
            for item in points]).close().extrude(high-low).val())


def skin(bottom,top,extra=0):
    return rounded(block(-47-extra,92+extra,rf.rear+1.4-extra,rf.front-1.25+extra,bottom,top),"|Z",3+extra)


def platforms(add):
    access = skin(70.5,72.5)
    opening = block(drive.tab_x-6,drive.tab_x+6,drive.input_y-4,rf.front+1,69,74)
    access = access.cut(opening,pin(mirror,69,74,3.5),pin(pivot,69,74,2.025),pin(mirror+9j,69,74,.5))
    access = vertical_holes(access,fasteners,69,74,1.12)
    access = vertical_holes(access,wall_sites(),69,74,1.35)
    access = vertical_holes(access,clamps,69,74,1.15)
    for center in fasteners+clamps[2:]:
        access = access.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    add("C_flush_service_cover",access.cut(pin(park_pin(),69,74,1)),METAL,"body")
    add("C_park_stop",pin(park_pin(),70.5,78,1),BUY,"hardware")
    for label,low,high in [("foot",70.5,72.5),("upper",79,82.5)]:
        add("C_bush_"+label,ring(mirror,low,high,3.5,drive.shaft/2),BUY,"hardware")
    add("C_fulcrum",pin(pivot,70.5,80.3,2),BUY,"metal")
    add("C_pivot_lower_spacer",ring(pivot,72.5,73.1,3.4,2.05),BUY,"metal")
    add("C_pivot_upper_spacer",ring(pivot,75.6,79,2.8,2.05),BUY,"metal")


def linkage(add, ext):
    state = motion(ext)
    start = -drive.input_arm
    lead = math.radians(drive.output_lead_deg)
    nose = drive.output_arm*complex(math.cos(lead),math.sin(lead))
    beam_arm = (cq.Workplane("XY",origin=(0,0,73.1)).moveTo(start,3.6)
                .bezier([(start+4,3.6),(-55,3.15),(-52,3.15)],includeCurrent=True)
                .lineTo(-40,3.15)
                .bezier([(-24,3.15),(-15,1.6),(-6,4)],includeCurrent=True)
                .bezier([(-1,5.4),(4,5),(nose.real,nose.imag+3.45)],includeCurrent=True)
                .threePointArc((nose.real+3.45,nose.imag),(nose.real,nose.imag-3.45))
                .bezier([(6,nose.imag-3.45),(4,-4.6),(0,-4.6)],includeCurrent=True)
                .bezier([(-10,-4.6),(-20,-.65),(-40,-1.6)],includeCurrent=True)
                .bezier([(-51,-2.1),(-55,-3.6),(start,-3.6)],includeCurrent=True)
                .threePointArc((start-3.6,0),(start,3.6)).close().extrude(2.5).val())
    beam_arm = vertical_holes(beam_arm,[start,nose],72,76,drive.roller_pin/2).cut(pin(0,72,76,2.015))
    add("C_rocker",swivel(beam_arm,pivot,state.phi),METAL,"arm")
    for label,center,low,bottom,upper in [
            ("input",state.pickup,70.75,70.6,75.6),("output",state.roller,76.25,73.1,78.55)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,drive.roller_pin/2),BUY,"metal")
        add("C_"+label+"_pin",pin(center,bottom,upper,drive.roller_pin/2),BUY,"hardware")
    cam = planar(outline(),75.9,78.7).cut(pin(0,75,79,drive.shaft/2),pin(-5+10j,75,79,.65))
    add("C_profile_cam",swivel(cam,mirror,state.theta),METAL,"cam")
    add("C_spindle",pin(mirror,70.5,85.3,drive.shaft/2),BUY,"hardware")
    add("C_torsion_envelope",ring(mirror,72.8,75.6,4.3,3.25),BUY,"spring")
    yaw = math.pi/4 + state.theta
    thick = rf.mirror_thickness
    glass = block(-rf.mirror_width/2,rf.mirror_width/2,-thick,0,axis-rf.mirror_height/2,axis+rf.mirror_height/2)
    saddle = pin(0,82.7,85.5,8).fuse(block(-12,12,-4.5,-thick,85.5,axis+4))
    saddle = saddle.cut(pin(0,82,85.5,drive.shaft/2+.012),axial(0,84.1,-9,0,.65))
    add("C_yaw_carrier",swivel(saddle,mirror,yaw),METAL,"sleeve")
    add("C_first_surface",swivel(glass,mirror,yaw),BUY,"mirror")


def main_profile(pocket):
    def sphere(radius):
        return rf.main_seat_center + math.sqrt(rf.main_seat_R**2-radius**2)

    origin = (left,beam+(0 if pocket else rf.main_relief),axis)
    join = rf.main_cone_start
    land = rf.main_seat_land
    end = rf.main_front-(0 if pocket else rf.main_relief)
    outside = main_radius if pocket else rf.main_OD/2
    assert outside>rf.main_cone_end and rf.main_cone_y<end
    start = math.sqrt(rf.main_seat_R**2-(land-rf.main_seat_center)**2) if pocket else 0
    mid = (start+join)/2
    path = cq.Workplane("XY",origin=origin).moveTo(0,sphere(start))
    if pocket:
        path = path.lineTo(start,land)
    return (path.threePointArc((mid,sphere(mid)),(join,sphere(join)))
            .lineTo(rf.main_cone_end,rf.main_cone_y).lineTo(outside,rf.main_cone_y)
            .lineTo(outside,end).lineTo(0,end).close().revolve(360,(0,0),(0,1)).val())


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
    patch = patch_window(rf.front-1.5,rf.front-.15,2.15)
    patch = patch.cut(patch_window(rf.front-2,rf.front+1,.15))
    reveal = patch_window(rf.front-.58,rf.front+1,.9)
    patch = bevel(patch.cut(reveal),">Y",.18)
    add("C_window_surround",patch,METAL,"brass")
    ocular = axial(left,axis,rf.rear+.15,rf.rear+1.35,12.3)
    ocular = ocular.cut(axial(left,axis,rf.rear-1,rf.rear+2,8.9))
    ocular = rounded(ocular,"<Y",.55)
    groove = cq.Solid.makeTorus(11.05,.28,(left,rf.rear+.12,axis),(0,1,0))
    recess = axial(left,axis,rf.rear-1,rf.rear+.52,10)
    add("C_eye_surround",ocular.cut(groove,recess),METAL,"brass")


def finder_blank():
    case = block(-96,96,rf.rear,rf.front,70.5,110.5)
    case = rounded(case,"|Y and >Z",rf.crown_radius)
    case = rounded(case,"|Y and <Z",rf.heel_radius)
    return rounded(case,">Y or <Y",rf.edge_radius)


def housing():
    body = finder_blank()
    body = body.cut(skin(69,72.5,.12),planar(bay,72,79),pin(pivot,78,80.3,2.025),pin(mirror,77,83,3.5))
    body = body.cut(block(drive.tab_x-6,drive.tab_x+6,17,rf.front+1,69,73.35))
    for xmin,xmax in [(-51,-19),(-16,20),(23,53)]:
        body = body.cut(rounded(block(xmin,xmax,9,rf.front-2,81.5,108),"|Z",3))
    for xmin,xmax in [(-51,-41),(-33,20),(28,54)]:
        body = body.cut(rounded(block(xmin,xmax,rf.rear+1.8,-9,81.5,108),"|Z",1.8))
    body = vertical_holes(body,wall_sites(),69,72.5,1.35)
    body = vertical_holes(body,wall_sites(),72.5,77,1.025)
    body = vertical_holes(body,fasteners,72,78,.825)
    body = vertical_holes(body,clamps,64,axis,1.15)
    body = vertical_holes(body,clamps,axis,axis+6,.825)
    for center in clamps[:2]:
        body = body.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    body = body.cut(block(left-cube_x/2-.05,left+cube_x/2+.05,eye_plane,beam+cube_y/2+.25,
                          axis-cube_z/2-.1,axis+cube_z/2+.1))
    body = body.cut(axial(left,axis,-17,eye_rim,8.75),
                    axial(left,axis,eye_rim-.2,eye_plane,rf.eye_OD/2+.2))
    throat = block(left-7.75,left+7.75,beam+cube_y/2,beam+rf.main_seat_land+.1,axis-6.5,axis+6.5)
    body = body.cut(throat,main_profile(True),axial(left,axis,main_front,main_front+1.4,main_radius),
                    cq.Solid.makeCone(15.5,18,rf.front-main_front-1.4,(left,main_front+1.4,axis),(0,1,0)),
                    axial(left,axis,rf.front-.95,rf.front+1,18.9))
    body = body.cut(cross(beam,axis,left+7,aux_end,rf.aux_OD/2+.2),
                    cross(beam,axis,aux_end-.1,left+29,6),cross(beam,axis,left+29,right-10,6.5))
    body = body.cut(block(right-13.5,right+13.5,beam-13.25,beam+13,82.5,axis+7.5),
                    patch_window(10,rf.front+1),patch_window(rf.front-1.55,rf.front+1,2.3),
                    axial(left,axis,rf.rear-1,rf.rear+1.4,12.45))
    return body.clean()


def optics(add):
    splitter = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",splitter,BUY,"glass")
    add("C_L6008_blank",main_profile(False),BUY,"glass")
    add("C_L11191_blank",pcx(),BUY,"glass")
    add("C_NMN_blank",cross(beam,axis,aux_start,aux_end,rf.aux_OD/2),BUY,"glass")
    bezel = (cq.Workplane("XY",origin=(left,rf.front,axis)).moveTo(17.4,-.9)
             .lineTo(18.85,-.9).lineTo(18.85,-.3).lineTo(18.65,-.1)
             .lineTo(17.95,-.1).lineTo(17.75,-.3).lineTo(17.75,-.48)
             .lineTo(17.4,-.48).close().revolve(360,(0,0),(0,1)).val())
    add("C_bezel",bezel,METAL,"brass")
    surrounds(add)
    body = housing()
    for label,low,high in [("lower",65,axis),("upper",axis,112)]:
        half = body.intersect(block(left-26,right+26,-37,45,low,high))
        add("C_shell_"+label,half,PRINT,"body")
    foot = beam+rf.main_cone_y
    for label,where,low,high,outside,inside in [
            ("main_shim_low",axial,foot,foot+rf.main_relief,rf.main_OD/2,rf.main_cone_end),
            ("main_shim_high",axial,main_front,main_front+1.4,rf.main_OD/2,15.5),
            ("aux_shim_low",cross,left+cube_x/2,aux_start,6.625,6)]:
        origin = beam if where == cross else left
        shim = where(origin,axis,low,high,outside).cut(where(origin,axis,low-1,high+1,inside))
        add("C_"+label,shim,PRINT,"seal")
