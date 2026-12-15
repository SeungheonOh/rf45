import math
import cadquery as cq
from body import (PRINT, BUY, METAL, block, pin, ring, axial, cross, wall_sites, vertical_holes)
from mechanism import (drive, mount, rf, pivot, mirror, motion, outline, main_y, aux_x,
                       projected_sight, cube_x, cube_y, cube_z, travel)

axis = rf.axis_z
left = -mirror.real
right = mirror.real
beam = mirror.imag
floor = 74 + mount.strap
top = axis + 22
posts = [complex(xpos,ypos) for xpos,ypos in [
    (left-14,-12),(left-14,33),(-44,29),(9,-11),(12,56),(right+14,-10),(right+14,54)]]
case_screws = [complex(left+offset,station) for offset in [-20.5,20.5] for station in [-16,30]]
case_screws += [complex(right+offset,station) for offset in [-20,20] for station in [beam-19,beam+20]]
sight_bolts = [complex(xpos,beam) for xpos in [-13,13]]


def swivel(shape, center, radians):
    return shape.rotate((0,0,0),(0,0,1),math.degrees(radians)).translate((center.real,center.imag,0))


def planar(points, low, high):
    return (cq.Workplane("XY",origin=(0,0,low)).polyline([(float(item.real),float(item.imag))
            for item in points]).close().extrude(high-low).val())


def platforms(add):
    perimeter = [complex(xpos,ypos) for xpos,ypos in [
        (left-25,-21),(left-25,40),(-34,50),(-9,62),(right+24,62),(right+24,-21)]]
    for label,low,high in [("bottom",floor,80.5),("top",96,axis-22)]:
        deck = planar(perimeter,low,high)
        deck = vertical_holes(deck,posts,low-1,high+1,1.65)
        deck = deck.cut(pin(mirror,low-1,high+1,4))
        if label == "bottom":
            deck = deck.cut(block(drive.tab_x-10,drive.tab_x+10,13,65,low-1,high+1))
            deck = deck.cut(pin(pivot,low-1,high+1,2.05),pin(mirror+11j,low-1,high+1,.65))
            deck = vertical_holes(deck,wall_sites(),low-1,high+1,2.05)
            deck = vertical_holes(deck,posts,low-1,low+2.5,3.15)
        else:
            deck = vertical_holes(deck,case_screws,low-1,high+1,1.65)
            deck = vertical_holes(deck,posts,high-2.5,high+1,3.15)
            deck = deck.cut(pin(pivot,low-1,high+1,2.05))
        add("C_deck_"+label,deck,PRINT,"rail")
        add("C_bush_"+label,ring(mirror,low,high,4,drive.shaft/2),BUY,"hardware")
    for index,center in enumerate(posts):
        add("C_standoff_%02d"%index,ring(center,80.5,96,4,1.5),BUY,"metal")
    add("C_fulcrum",pin(pivot,floor,axis-22,2),BUY,"metal")
    add("C_pivot_lower_spacer",ring(pivot,80.5,82,3.8,2.05),BUY,"metal")
    add("C_pivot_upper_spacer",ring(pivot,86,96,3.8,2.05),BUY,"metal")


def linkage(add, ext):
    state = motion(ext)
    beam_arm = block(-drive.input_arm,drive.output_arm,-5,5,82,86)
    for xpos in [-drive.input_arm,drive.output_arm]:
        beam_arm = beam_arm.fuse(pin(xpos,82,86,5)).cut(pin(xpos,81,87,drive.roller_pin/2))
    beam_arm = beam_arm.cut(pin(0,81,87,2.025)).clean()
    add("C_rocker",swivel(beam_arm,pivot,state.phi),METAL,"arm")
    for label,center,low,bottom,upper in [
            ("input",state.pickup,78.25,77.8,86),("output",state.roller,87.75,82,90.9)]:
        add("C_"+label+"_roller",ring(center,low,low+2.5,drive.roller,drive.roller_pin/2),BUY,"metal")
        add("C_"+label+"_pin",pin(center,bottom,upper,drive.roller_pin/2),BUY,"hardware")
    cam = planar(outline(),87,91).cut(pin(0,86,92,drive.shaft/2),pin(-5+10j,86,92,.65))
    add("C_profile_cam",swivel(cam,mirror,state.theta),METAL,"cam")
    add("C_spindle",pin(mirror,floor,108,drive.shaft/2),BUY,"hardware")
    add("C_torsion_envelope",ring(mirror,81.5,85.5,4.75,3.1),BUY,"spring")
    add("C_upper_spacer",ring(mirror,91,96,4,drive.shaft/2+.05),BUY,"metal")
    yaw = math.pi/4 + state.theta
    thick = rf.mirror_thickness
    glass = block(-rf.mirror_width/2,rf.mirror_width/2,-thick,0,axis-rf.mirror_height/2,axis+rf.mirror_height/2)
    saddle = pin(0,axis-21.5,108.5,10).fuse(block(-14,14,-6,-thick,108.5,axis+11))
    saddle = saddle.cut(pin(0,100,108.5,drive.shaft/2+.025),axial(0,105,-11,0,0.825))
    add("C_yaw_carrier",swivel(saddle,mirror,yaw),METAL,"sleeve")
    add("C_first_surface",swivel(glass,mirror,yaw),BUY,"mirror")


def optics(add):
    main = main_y - rf.main_H_offset
    eye = rf.eye_y - rf.eye_H_offset
    aux = aux_x - rf.aux_H_offset
    splitter = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",splitter,BUY,"glass")
    add("C_L6008_blank",axial(left,axis,main-rf.main_thickness/2,main+rf.main_thickness/2,rf.main_OD/2),BUY,"glass")
    add("C_L11191_blank",axial(left,axis,eye-rf.eye_thickness/2,eye+rf.eye_thickness/2,rf.eye_OD/2),BUY,"glass")
    add("C_NMN_blank",cross(beam,axis,aux-rf.aux_thickness/2,aux+rf.aux_thickness/2,rf.aux_OD/2),BUY,"glass")
    body = block(left-24.5,left+24.5,-21,34,axis-22,top)
    body = body.fuse(block(left+24.5,right-24,beam-12,beam+12,axis-22,top),
                     block(right-24,right+24,beam-22,beam+23,axis-22,top))
    body = body.cut(block(left-cube_x/2-.2,left+cube_x/2+.2,beam-cube_y/2-.2,beam+cube_y/2+.2,
                          axis-cube_z/2-.2,axis+cube_z/2+.2))
    body = body.cut(axial(left,axis,-22,35,7.2),axial(left,axis,17,31.5,rf.main_OD/2+.25),
                    axial(left,axis,31,35,17.25),axial(left,axis,-18.5,-1,rf.eye_OD/2+.2),
                    axial(left,axis,-22,-18,8.65))
    body = body.cut(cross(beam,axis,left+7,right-16,5.8),
                    cross(beam,axis,left+11,left+21,rf.aux_OD/2+.2),
                    cross(beam,axis,left+24,right-17,9))
    body = body.cut(block(right-17,right+17,beam-16,beam+16,axis-23,axis+17),
                    block(right-17,right+16,beam+15,beam+24,axis-12,axis+12))
    body = vertical_holes(body,case_screws,axis-23,top+1,1.7)
    body = vertical_holes(body,sight_bolts,top-6,top+1,2.1).clean()
    for label,low,high in [("lower",axis-23,axis),("upper",axis,top+1)]:
        half = body.intersect(block(left-26,right+26,-22,35,low,high)).clean()
        add("C_shell_"+label,half,PRINT,"body")
    for label,center,thick,where,start,end,outside,inside in [
            ("main",main,rf.main_thickness,axial,17,31.5,rf.main_OD/2,17.3),
            ("eye",eye,rf.eye_thickness,axial,-18.5,-1,rf.eye_OD/2,8.7),
            ("aux",aux,rf.aux_thickness,cross,left+11,left+21,rf.aux_OD/2,5.8)]:
        origin = beam if where == cross else left
        for suffix,low,high in [("low",start,center-thick/2),("high",center+thick/2,end)]:
            assert high-low > .25
            shim = where(origin,axis,low,high,outside).cut(where(origin,axis,low-1,high+1,inside))
            add("C_"+label+"_shim_"+suffix,shim,PRINT,"seal")


def sight(add, ext=0):
    width, height, drop = projected_sight(ext)
    rear = rf.sight_peep_y
    face = rear + rf.sight_length
    center = rf.sight_height-drop
    half = width/2
    base = top+3
    low = center-height/2
    high = center+height/2
    assert low > base+3
    platform = block(-19,19,rear-3,face,top,base)
    platform = vertical_holes(platform,sight_bolts,top-1,base+1,1.7)
    eye = block(-6,6,rear-3,rear,base,rf.sight_height+6).cut(axial(0,rf.sight_height,rear-4,rear+1,1.25))
    frame = block(-half-2.4,half+2.4,face-2.4,face,low-2.4,high+2.4)
    frame = frame.cut(block(-half,half,face-3,face+1,low,high))
    for xpos in [-15,15]:
        frame = frame.fuse(block(xpos-2,xpos+2,face-2.4,face,base,low-2.4))
    name = "D_sport_near" if ext else "D_sport_infinity"
    add(name,platform.fuse(eye,frame).clean(),PRINT,"sight")
