"""One-piece mirror flexure; +Y is the reflective normal, dimensions in mm."""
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


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def compliance(thickness=trim.neck_thickness,width=trim.neck_width):
    length = trim.neck_length
    increment = length/1200
    stations = (np.arange(1200)+.5)*increment
    edge = np.maximum(trim.blend-np.minimum(stations,length-stations),0)
    depth = thickness+2*(trim.blend-np.sqrt(trim.blend**2-edge**2))
    moment = width*depth**3/12
    torsion = width*depth**3*(1/3-.21*depth/width*(1-depth**4/(12*width**4)))
    reach = trim.screw_z-trim.root_z-stations
    shear = trim.modulus/(2*(1+trim.poisson))
    axial = np.sum(reach**2/(trim.modulus*moment)+1.2/(shear*width*depth))*increment
    angular = np.sum(reach/(trim.modulus*moment))*increment
    twist = np.sum(1/(shear*torsion))*increment
    return axial,angular,twist


def carrier(free):
    axial_rate,angle_rate,_ = compliance()
    slope = trim.preload*angle_rate/axial_rate if free else 0.
    def displacement(level):
        return trim.preload+slope*(level-trim.screw_z) if free else 0.
    top = 98.7
    root = trim.root_z
    shoulder = root+trim.neck_length
    body = pin(0,82.7,root,8).fuse(block(-8.5,8.5,rear,-3,82.7,root),
                                   block(-8.5,8.5,rear,face,root,top)).clean()
    half = trim.neck_width/2
    neck = block(-half,half,trim.neck_y-trim.neck_thickness/2,trim.neck_y+trim.neck_thickness/2,root,shoulder)
    section = [(position-displacement(level),level) for position,level in
               [(back,shoulder),(-rf.mirror_thickness,shoulder),(-rf.mirror_thickness,top),(back,top)]]
    pad = cq.Workplane("YZ",origin=(-12,0,0)).polyline(section).close().extrude(24).val()
    body = body.fuse(neck,pad).clean()
    transitions = [edge for edge in body.Edges() if abs(edge.Length()-trim.neck_width)<1e-6
                   and abs(edge.Center().y-trim.neck_y)<trim.neck_thickness]
    assert len(transitions)==4
    body = body.fillet(trim.blend,transitions)
    tap = axial(0,cassette.lock_height,0,9,.8).rotate((0,0,0),(0,0,1),-45)
    body = body.cut(pin(0,82,85.6,fixed_bore/2),tap)
    return body.cut(axial(0,trim.screw_z,rear-1,face+.25,.8))


def mirror_stage(add,theta):
    def mount(name,shape,kind=BUY,colour="hardware"):
        add(name,place(shape,theta),kind,colour)
    mount("C_yaw_carrier",carrier(False),METAL,"sleeve")
    mount("C_yaw_lock",lock_screw().rotate((0,0,0),(0,0,1),-45))
    screw = lock_screw().rotate((0,0,0),(0,0,1),180)
    mount("C_yaw_V",screw.translate((0,back+drive.shaft/2-.003,trim.screw_z-cassette.lock_height)),BUY,"brass")
    width,height = rf.mirror_width/2,rf.mirror_height/2
    glass = block(-width,width,-rf.mirror_thickness,0,rf.axis_z-height,rf.axis_z+height)
    mount("C_first_surface",glass,BUY,"mirror")


def bending(length,reach,thickness,width):
    inertia = width*thickness**3/12
    shear = trim.modulus/(2*(1+trim.poisson))
    return ((reach**3-(reach-length)**3)/(3*trim.modulus*inertia)
            +1.2*length/(shear*width*thickness))


def contact_screen():
    from audit import first_contact
    from mechanism import outline
    reach = trim.finger_reach
    length = reach-trim.finger_boss
    rib = bending(reach,reach,2.2,2.5)
    finger = bending(length,reach,trim.finger_thickness,2.5)
    transfer = finger/(finger+rib)
    ext = np.linspace(0,travel,1401)
    state = motion(ext)
    pressure = state.force*np.cos(state.phi)
    neutral = trim.finger_preload/transfer-rib*pressure[0]
    contour = outline()
    edges = np.column_stack([contour,np.roll(contour,-1)])
    samples = np.linspace(-drive.overrun,travel+drive.overrun,30001)
    ideal = motion(samples).theta
    results = []
    for stroke in [-trim.finger_adjust,0.,trim.finger_adjust]:
        advance = neutral+stroke
        bend = transfer*(advance+rib*pressure)
        force = bend/finger-pressure
        offset = trim.finger_preload-bend
        arm = np.hypot(drive.input_arm,offset)
        phi = np.arcsin((pivot.imag-drive.input_y-ext)/arm)+np.arctan2(offset,drive.input_arm)
        roller = pivot+drive.output_arm*np.exp(1j*(phi+np.radians(drive.output_lead_deg)))
        theta = np.array([first_contact(value-mirror,edges,drive.roller) for value in roller])
        error = np.interp(theta,ideal,samples)-ext
        park_gap = np.imag((park_pin()-pivot)*np.exp(-1j*phi))-3.15-pins["C_park_stop"].reference_od/2
        assert min(force)>.15 and min(park_gap)>.18 and min(np.diff(theta))>0
        if not stroke:
            assert max(abs(error))<.003
        results.append({"advance_from_unloaded_touch_mm":advance,"relative_turn_deg":stroke*360/trim.pitch,
                        "loaded_contact_force_N":[min(force),max(force)],"min_park_gap_mm":min(park_gap),
                        "max_arm_length_change_mm":max(abs(arm-drive.input_arm)),
                        "mirror_at_infinity_arcmin":math.degrees(theta[0])*60,
                        "near_equivalent_input_error_mm":error[-1],"max_abs_equivalent_input_error_mm":max(abs(error))})
    return {"stations_per_setting":len(ext),"finger_mm_per_N":finger,"rib_mm_per_N":rib,
            "predicted_transfer":transfer,"settings_without_initial_error":results}


def screen():
    axial_rate,angle_rate,twist = compliance()
    nominal = trim.preload/axial_rate
    angle = trim.adjust*angle_rate/axial_rate
    pitch = trim.pitch/360
    table = []
    for angle_cam in (0,motion(travel).theta):
        coefficient = 2*math.sin(math.pi/4+angle_cam)
        table.append(math.degrees(math.asin(coefficient*math.sin(angle)*math.cos(angle)))*60)
    risks = []
    for variation in (-.02,0,.02):
        thick = trim.neck_thickness+variation
        vertical = compliance(thick)[0]
        lateral = trim.finger_thickness+variation
        reach = trim.finger_reach
        finger = bending(reach-trim.finger_boss,reach,lateral,2.5)
        stress_v = 6*(trim.preload+trim.adjust)*(trim.screw_z-trim.root_z)/(vertical*trim.neck_width*thick**2)
        stress_h = 6*(trim.finger_preload+trim.finger_adjust)*reach/(finger*2.5*lateral**2)
        minimum = (trim.finger_preload-trim.finger_adjust)/finger-.35
        assert minimum>.15 and max(stress_v,stress_h)*3<503
        risks.append({"thickness_delta_mm":variation,"V_nominal_bending_MPa":stress_v,
                      "H_nominal_bending_MPa":stress_h,"H_reserve_at_0_35_N":minimum})
    return {"scope":"Elastic estimates. V variable rectangular section, H two cantilevers and nominal roller load. No joint slip, indentation, temperature, dynamic or fatigue qualification.",
            "inputs":"7075-T651; E 71 GPa; Poisson 0.33 assumed. 503 MPa typical yield, not a design allowable.",
            "V_flexure_mm_per_N":axial_rate,"V_flexure_rad_per_N":angle_rate,
            "V_effective_lever_mm":axial_rate/angle_rate,"V_rest_angle_deg":math.degrees(nominal*angle_rate),
            "V_preload_N":nominal,"V_preload_deg_from_touch":trim.preload/pitch,
            "V_limit_either_side_deg":trim.adjust/pitch,
            "V_limit_reflected_arcmin_infinity_near":table,
            "V_parasitic_yaw_arcmin_0_02mm_off_axis":math.degrees(.02*(trim.preload+trim.adjust)/axial_rate*twist)*60,
            "H":contact_screen(),"bending_screen":risks}
