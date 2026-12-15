"""Three-point mirror trim in local coordinates: +Y is the reflective normal."""
import math

import cadquery as cq
import numpy as np

from body import BUY, METAL, axial, block, pin
from cassette import lock_screw
from mechanism import CFG, cassette, drive, fixed_bore, mirror, motion, park_pin, pivot, rf, travel
from pins import pins


trim = CFG.trim
back = -rf.mirror_thickness-trim.backing
face = back-trim.gap
rear = face-trim.web
ball = (-trim.span/2, back-trim.gap/2, trim.datum_z)
draw = (-trim.span/6, trim.datum_z+trim.rise/3)
adjusters = {"V":(ball[0],ball[2]+trim.rise), "H":(-ball[0],ball[2])}


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def socket(diameter,length,head=0):
    size = .7 if diameter==1.6 else 1.5
    part = axial(0,0,-length,0,diameter/2)
    if head:
        part = part.fuse(axial(0,0,-length-head,-length,1.9))
    tool = cq.Workplane("XZ",origin=(0,-length-head-.1,0)).polygon(6,2*size/math.sqrt(3))
    return part.cut(tool.extrude(-(.8 if diameter==1.6 else 1.1)).val())


def seat(sign):
    radius = trim.ball/math.sqrt(2)-trim.gap/2
    apex = (ball[0],ball[1]-sign*trim.ball/math.sqrt(2),ball[2])
    return cq.Solid.makeCone(0,radius+.1,radius+.1,apex,(0,sign,0))


def bias_spring():
    radius = (trim.spring_od-trim.spring_wire)/2
    length = trim.spring_length-trim.spring_wire
    helix = cq.Wire.makeHelix(length/5,radius,length)
    wire = cq.Wire.makeCircle(trim.spring_wire/2,(radius,0,0),(0,1,0))
    coil = cq.Solid.sweep(wire,[],helix,True,True).rotate((0,0,0),(1,0,0),90)
    return coil.translate((draw[0],rear-trim.spring_wire/2,draw[1]))


def mirror_stage(add,theta):
    def mount(name,shape,kind=BUY,colour="hardware"):
        add(name,place(shape,theta),kind,colour)
    hub = pin(0,82.7,85.3,8).fuse(block(-8.5,8.5,rear,face,85.3,99.6))
    tap = axial(0,cassette.lock_height,0,9,.8).rotate((0,0,0),(0,0,1),-45)
    hub = hub.cut(pin(0,82,85.6,fixed_bore/2),tap,seat(1),axial(*draw,rear-1,face+1,1.1))
    for tag,(pos,height) in adjusters.items():
        hub = hub.cut(axial(pos,height,rear-1,face+1,.8))
        mount("C_yaw_"+tag,socket(1.6,3).translate((pos,back,height)),BUY,"brass")
    mount("C_yaw_carrier",hub,METAL,"sleeve")
    mount("C_yaw_lock",lock_screw().rotate((0,0,0),(0,0,1),-45))
    mount("C_yaw_ball",cq.Solid.makeSphere(trim.ball/2,ball,angleDegrees1=-90))
    mount("C_yaw_spring",bias_spring(),BUY,"spring")
    tip = rear-trim.spring_length+8
    assert back+1.2<tip<-rf.mirror_thickness-.4
    mount("C_yaw_draw",socket(2,8,2).translate((draw[0],tip,draw[1])))
    plate = block(-12,12,back,-rf.mirror_thickness,86.1,99.6)
    plate = plate.cut(seat(-1),axial(*draw,back-1,0,1))
    mount("C_yaw_plate",plate,METAL,"metal")
    width,height = rf.mirror_width/2,rf.mirror_height/2
    glass = block(-width,width,-rf.mirror_thickness,0,rf.axis_z-height,rf.axis_z+height)
    mount("C_first_surface",glass,BUY,"mirror")


def support_normal(horizontal,vertical):
    offset = trim.gap/2
    normal = np.array([0.,1.,0.])
    for iteration in range(6):
        lateral = (offset-normal[1]*(offset+horizontal*trim.pitch))/trim.span
        upright = (offset-normal[1]*(offset+vertical*trim.pitch))/trim.rise
        normal = np.array([lateral,math.sqrt(1-lateral**2-upright**2),upright])
    return normal


def reflected(normal,theta):
    angle = math.pi/4+theta
    lateral = normal[0]*math.cos(angle)-normal[1]*math.sin(angle)
    forward = normal[0]*math.sin(angle)+normal[1]*math.cos(angle)
    return np.degrees([math.atan2(-2*lateral*forward,1-2*lateral**2)-math.pi/2-2*theta,
                       math.asin(-2*lateral*normal[2])])*60


def pickup_screen():
    rows = []
    assert trim.pickup_min<trim.pickup_pack<trim.pickup_max
    for pack in [trim.pickup_min,trim.pickup_pack,trim.pickup_max]:
        offset = trim.pickup_pack-pack
        state = motion(np.linspace(0,travel,1401)+offset)
        gap = np.imag((park_pin()-pivot)*np.exp(-1j*state.phi))-3.15-pins["C_park_stop"].reference_od/2
        assert np.all(np.diff(state.theta)>0) and min(gap)>.18
        assert -drive.overrun<offset<drive.park_extra
        assert min(drive.tab_width/2-abs(state.pickup.real-drive.tab_x)-drive.roller)>0
        rows.append({"pair_each_mm":pack,"input_shift_mm":offset,"park_clearance_mm":min(gap),
                     "raw_zero_error_mirror_arcmin":math.degrees(state.theta[0])*60,
                     "near_error_after_horizontal_rezero_arcmin":
                         math.degrees(state.theta[-1]-state.theta[0]-motion(travel).theta)*60})
    return rows


def screen():
    span = trim.limit_turns
    projections = []
    gaps = []
    bottom = []
    shifts = {}
    angles = np.asarray(motion(np.linspace(0,travel+drive.park_extra,1436)).theta)
    for horizontal in np.linspace(-span,span,9):
        for vertical in np.linspace(-span,span,9):
            normal = support_normal(horizontal,vertical)
            cosine = normal[1]
            axis = np.cross([0,1,0],normal)
            cross = np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
            rotation = np.eye(3)+cross+cross@cross/(1+cosine)
            for width,depth,front,low,high in [(12,back,-rf.mirror_thickness,86.1,99.6),
                                              (rf.mirror_width/2,-rf.mirror_thickness,0,85.5,95.5)]:
                for xpos in (-width,width):
                    for level in (low,high):
                        for ypos in (depth,front):
                            point = ball+rotation@(np.array([xpos,ypos,level])-ball)
                            bottom.append(point[2]-85.3)
                            gaps.append(point[1]-face)
                            track = complex(*point[:2])*np.exp(1j*(angles+math.pi/4))
                            assert np.max(abs(track.real))<13.5 and min(track.imag)>-13.25 and max(track.imag)<13
            start = np.array([draw[0],rear-trim.spring_length,draw[1]])
            head = ball+rotation@(start-ball)
            projections.append(rear-head[1])
            centre = head+normal*((rear-head[1])/cosine)
            assert np.linalg.norm(centre[[0,2]]-draw)<.1
    for tag,turns in (("H",(span,0)),("V",(0,span)),("both",(span,span))):
        normal = support_normal(*turns)
        shifts[tag] = {label:reflected(normal,angle).tolist()
                       for label,angle in (("infinity",0),("near",motion(travel).theta))}
    assert min(gaps)>.60 and min(bottom)>.09
    assert trim.spring_solid<min(projections)<max(projections)<trim.spring_free
    assert abs(shifts["H"]["infinity"][1])<.1 and abs(shifts["V"]["infinity"][0])<1
    return {
        "scope":"Ideal centre contacts and minimum rotation about ball, no pad indentation, screw-end error, play or optics.",
        "fixed_rocker_input_output_mm":[CFG.drive.input_arm,CFG.drive.output_arm],
        "pickup_if_no_build_error_to_correct":pickup_screen(),
        "turn_limits_each":[-span,span],"pitch_mm":trim.pitch,
        "sampled_combinations":len(projections),"cam_positions_through_park":len(angles),
        "positive_limit_ray_shift_arcmin_H_V":shifts,
        "infinity_ray_arcmin_per_5deg_H_V":[reflected(support_normal(5/360,0),0)[0],
                                             reflected(support_normal(0,5/360),0)[1]],
        "minimum_glass_or_plate_gap_to_disc_mm":min(bottom),
        "minimum_plate_to_web_plane_mm":min(gaps),
        "draw_length_mm":[min(projections),max(projections)],
        "spring_centre_force_N":[(trim.spring_free-value)*trim.spring_rate
                                 for value in (max(projections),min(projections))],
        "nominal_force_per_contact_N":(trim.spring_free-trim.spring_length)*trim.spring_rate/3,
        "minimum_clearance_to_solid_centre_mm":min(projections)-trim.spring_solid
    }
