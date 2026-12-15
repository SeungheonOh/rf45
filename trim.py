"""Full-width mirror carrier and input roller adjustment. +Y faces glass; mm."""
import math

import cadquery as cq
import numpy as np

from body import BUY, METAL, axial, block, pin
from cassette import lock_screw
from mechanism import CFG, cassette, drive, fixed_bore, mirror, motion, park_pin, pivot, rf, travel
from pins import pins


trim = CFG.trim
front = -rf.mirror_thickness-trim.pad
back = front-trim.wall
face = back-trim.gap
rear = face-trim.web


def place(shape, angle=0):
    return shape.rotate((0,0,0),(0,0,1),45+math.degrees(angle)).translate((mirror.real,mirror.imag,0))


def compliance(thickness=trim.wall):
    length = trim.screw_z-trim.root_z
    step = length/1200
    stations = (np.arange(1200)+.5)*step
    edge = np.maximum(trim.blend-stations,0)
    depth = thickness+2*(trim.blend-np.sqrt(trim.blend**2-edge**2))
    for location in trim.land_z:
        depth += trim.pad*(abs(stations+trim.root_z-location)<.45)
    curvature = 12*(length-stations)/(trim.modulus*trim.width*depth**3)
    shear = 2.4*(1+trim.poisson)/(trim.modulus*trim.width*depth)
    def travel_at(height):
        reach = height-trim.root_z-stations
        return np.sum(np.maximum(reach,0)*curvature+shear*(reach>0))*step
    lands = np.array([travel_at(level) for level in trim.land_z])
    post = 4*length**3/(trim.modulus*17*trim.web**3)
    return travel_at(trim.screw_z),post,lands


def carrier(free):
    blade,post,lands = compliance()
    shifts = trim.preload*lands/(blade+post) if free else [0.,0.]
    top = 98.7
    root = trim.root_z
    half = trim.width/2
    body = pin(0,82.7,root,8).fuse(block(-8.5,8.5,rear,-3,82.7,root),
            block(-half,half,back-.6,front+.6,82.7,root),block(-8.5,8.5,rear,face,root,top),
            block(-half,half,back,front,root,top)).clean()
    roots = [edge for edge in body.Edges() if edge.BoundingBox().xlen>23.9
             and abs(edge.Center().z-root)<1e-5 and min(abs(edge.Center().y-side) for side in (front,back))<1e-6]
    assert len(roots)==2
    body = body.fillet(trim.blend,roots)
    for level,shift in zip(trim.land_z,shifts):
        body = body.fuse(block(-half,half,front,-rf.mirror_thickness-shift,level-.45,level+.45))
    tap = axial(0,cassette.lock_height,0,9,.8).rotate((0,0,0),(0,0,1),-45)
    body = body.clean().cut(pin(0,82,85.6,fixed_bore/2),tap)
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


def contact_screen():
    from audit import first_contact
    from mechanism import outline
    ext = np.linspace(0,travel,1401)
    contour = outline()
    edges = np.column_stack([contour,np.roll(contour,-1)])
    samples = np.linspace(-drive.overrun,travel+drive.overrun,30001)
    ideal = motion(samples).theta

    def sweep(setting,settling):
        offset = trim.eccentricity*np.exp(1j*math.radians(setting))-(drive.input_arm+trim.eccentricity)-1j*settling
        phi = np.arcsin((pivot.imag-drive.input_y-ext)/abs(offset))+math.atan2(offset.imag,-offset.real)
        pickup = pivot+offset*np.exp(1j*phi)
        assert np.allclose(pickup.imag,drive.input_y+ext)
        roller = pivot+drive.output_arm*np.exp(1j*(phi+np.radians(drive.output_lead_deg)))
        theta = np.array([first_contact(value-mirror,edges,drive.roller) for value in roller])
        error = np.interp(theta,ideal,samples)-ext
        park_gap = np.imag((park_pin()-pivot)*np.exp(-1j*phi))-3.15-pins["C_park_stop"].reference_od/2
        assert min(park_gap)>.18 and min(np.diff(theta))>0
        if not setting and not settling:
            assert max(abs(error))<.003
        return {"eccentric_deg":setting,"lock_settling_mm":settling,"min_park_gap_mm":min(park_gap),
                        "arm_length_change_mm":abs(offset)-drive.input_arm,
                        "mirror_at_infinity_arcmin":math.degrees(theta[0])*60,
                        "infinity_equivalent_input_error_mm":error[0],
                        "near_equivalent_input_error_mm":error[-1],
                        "max_residual_after_constant_offset_mm":max(abs(error-error[0])),
                        "max_abs_equivalent_input_error_mm":max(abs(error))}
    end = trim.eccentric_limit_deg
    results = [sweep(setting,0.) for setting in (-end,0.,end)]
    seated = []
    angle = motion(0).phi
    for clearance in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
        shift = clearance/2
        neutral = math.asin(math.sin(angle)+shift*math.cos(angle)/trim.eccentricity)-angle
        zero = sweep(math.degrees(neutral),shift)
        assert abs(neutral)<math.radians(end) and zero["max_abs_equivalent_input_error_mm"]<.001
        seated.append({"diameter_gap_mm":clearance,"negative_Y_settling_after_lock":shift,
                       "uncompensated":sweep(0.,shift),"re_zeroed":zero})
    return {"stations_per_setting":len(ext),"settings_without_initial_error":results,
            "lock_screen":"Shank settles against opposite wall in local -Y. Excludes axial tilt, indentation and slip.",
            "lock_cases":seated}


def screen():
    blade,post,lands = compliance()
    nominal = trim.preload/(blade+post)
    tilt = (lands[1]-lands[0])/(trim.land_z[1]-trim.land_z[0])
    angle = trim.adjust*tilt/(blade+post)
    table = []
    for angle_cam in (0,motion(travel).theta):
        coefficient = 2*math.sin(math.pi/4+angle_cam)
        table.append(math.degrees(math.asin(coefficient*math.sin(angle)*math.cos(angle)))*60)
    risks = []
    for variation in (-.02,0,.02):
        thick = trim.wall+variation
        wall,base,_ = compliance(thick)
        force = (trim.preload+trim.adjust)/(wall+base)
        moment = force*(trim.screw_z-trim.root_z)
        stress = 6*moment/(trim.width*thick**2)
        post_stress = 6*moment/(17*trim.web**2)
        assert max(stress,post_stress)*3<503
        risks.append({"thickness_delta_mm":variation,"V_peak_force_N":force,
                      "wall_nominal_bending_MPa":stress,"post_nominal_bending_MPa":post_stress})
    return {"scope":"Small displacement screen: uniform-width wall with two lands, rigid base, beam load spread across width. Excludes local screw pressure, adhesive, twist, tolerance, wear and fatigue. Verify by test.",
            "inputs":"7075-T651; E 71 GPa; Poisson 0.33 assumed. 503 MPa typical yield, not a design allowable.",
            "V_wall_mm_per_N":blade,"V_post_mm_per_N":post,"V_rad_per_N":tilt,
            "V_land_offsets_free_mm":list(nominal*lands),
            "V_preload_N":nominal,"V_preload_deg_from_touch":trim.preload*360/trim.pitch,
            "V_limit_either_side_deg":trim.adjust*360/trim.pitch,
            "V_limit_reflected_arcmin_infinity_near":table,
            "H":contact_screen(),"bending_screen":risks}
