import math
import cadquery as cq
from body import PRINT, BUY, METAL, block, pin, ring, axial, cross, rounded, wall_sites, vertical_holes
from mechanism import (drive, rf, pivot, mirror, motion, outline, main_y, aux_x, cube_x, cube_y, cube_z, park_pin)

axis = rf.axis_z
left = -mirror.real
right = mirror.real
beam = mirror.imag
bay = [-27.5+6.5j,28+6.5j,28+11j,35+11j,36+6.5j,53+6.5j,61-10j,
       85-10j,85+12j,71+31.5j,-27.5+31.5j]
fasteners = [-43+4j,-32+11j,-32+28j,16+3j,50-8j,78+28j,88+9j,88-10j]
clamps = [left-13-11j,left+13-11j,-37-11j,24-11j,58-11j,90+1j]


def swivel(shape, center, radians):
    return shape.rotate((0,0,0),(0,0,1),math.degrees(radians)).translate((center.real,center.imag,0))


def planar(points, low, high):
    return (cq.Workplane("XY",origin=(0,0,low)).polyline([(float(item.real),float(item.imag))
            for item in points]).close().extrude(high-low).val())


def skin(bottom,top,extra=0):
    return rounded(block(-47-extra,92+extra,-14.9-extra,32+extra,bottom,top),"|Z",3+extra)


def platforms(add):
    access = skin(70.5,72.5)
    opening = block(drive.tab_x-9.5,drive.tab_x+9.5,9,43,69,74)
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


def housing():
    body = rounded(block(-96,96,-16.5,33.5,70.5,110.5),"|Z",4)
    body = rounded(body,"#Z",1.25)
    body = body.cut(skin(69,72.5,.12),planar(bay,72,79),pin(pivot,78,80.3,2.025),pin(mirror,77,83,3.5))
    body = body.cut(block(drive.tab_x-9.5,drive.tab_x+9.5,30,36,69,73.35))
    for xmin,xmax in [(-51,-19),(-16,20),(23,53)]:
        body = body.cut(rounded(block(xmin,xmax,9,31,81.5,108),"|Z",3))
    for xmin,xmax in [(-51,-41),(-33,20),(28,54)]:
        body = body.cut(rounded(block(xmin,xmax,-14,-9,81.5,108),"|Z",2))
    body = vertical_holes(body,wall_sites(),72,77,1.025)
    body = vertical_holes(body,fasteners,72,78,.825)
    body = vertical_holes(body,clamps,64,axis,1.15)
    body = vertical_holes(body,clamps,axis,axis+6,.825)
    for center in clamps[:2]:
        body = body.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    body = body.cut(block(left-cube_x/2-.2,left+cube_x/2+.2,beam-cube_y/2-.2,beam+cube_y/2+.2,
                          axis-cube_z/2-.2,axis+cube_z/2+.2))
    body = body.cut(axial(left,axis,-17,34,7.2),axial(left,axis,18,30,rf.main_OD/2+.25),
                    axial(left,axis,29,34,17.5),axial(left,axis,-15.25,-9.35,rf.eye_OD/2+.2),
                    axial(left,axis,-17,-15,8.65),axial(left,axis,32.95,34,18.9))
    body = body.cut(cross(beam,axis,left+7,right-10,5.8),
                    cross(beam,axis,left+18,left+29,rf.aux_OD/2+.2),
                    cross(beam,axis,left+30,right-10,6.5))
    opening = rounded(block(right-19,right+11,10,43,axis-7,axis+7),"|Y",2.5)
    body = body.cut(block(right-13.5,right+13.5,beam-13.25,beam+13,82.5,axis+7.5),opening)
    return body.clean()


def optics(add):
    main = main_y - rf.main_H_offset
    eye = rf.eye_y - rf.eye_H_offset
    aux = aux_x - rf.aux_H_offset
    splitter = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",splitter,BUY,"glass")
    add("C_L6008_blank",axial(left,axis,main-rf.main_thickness/2,main+rf.main_thickness/2,rf.main_OD/2),BUY,"glass")
    add("C_L11191_blank",axial(left,axis,eye-rf.eye_thickness/2,eye+rf.eye_thickness/2,rf.eye_OD/2),BUY,"glass")
    add("C_NMN_blank",cross(beam,axis,aux-rf.aux_thickness/2,aux+rf.aux_thickness/2,rf.aux_OD/2),BUY,"glass")
    bezel = axial(left,axis,32.95,33.4,18.85).cut(axial(left,axis,32,34,18.35))
    add("C_bezel",bezel,METAL,"trim")
    body = housing()
    for label,low,high in [("lower",65,axis),("upper",axis,112)]:
        half = body.intersect(block(left-26,right+26,-37,45,low,high)).clean()
        add("C_shell_"+label,half,PRINT,"body" if label=="upper" else "rail")
    for label,center,thick,where,start,end,outside,inside in [
            ("main",main,rf.main_thickness,axial,18,30,rf.main_OD/2,17.3),
            ("eye",eye,rf.eye_thickness,axial,-15.25,-9.35,rf.eye_OD/2,8.7),
            ("aux",aux,rf.aux_thickness,cross,left+18,left+29,rf.aux_OD/2,5.8)]:
        origin = beam if where == cross else left
        for suffix,low,high in [("low",start,center-thick/2),("high",center+thick/2,end)]:
            assert high-low > .25
            shim = where(origin,axis,low,high,outside).cut(where(origin,axis,low-1,high+1,inside))
            add("C_"+label+"_shim_"+suffix,shim,PRINT,"seal")
