"""Independent STEP contact solution, plus a first-order drag and trim comparison."""
import json
import math

import numpy as np

import adjusted
import audit
import relay
import reverse_accuracy as direct
from mechanism import arcmin, drive, fits, head_shift, lens, mag, motion, rf, travel
from reverse_review import rim
from sleeve_review import save
from trim import trim


def transmission(parts):
    def center(key):
        return audit.center(parts,"C_"+key)
    pivot = center("fulcrum")
    secondary = center("relay_axle")
    spindle = center("spindle")
    arm = center("input_pin")-pivot
    axis = arm/abs(arm)
    incoming = center("transfer_roller")-secondary
    outgoing = center("output_roller")-secondary
    roller = parts["C_transfer_roller"]
    radius = roller.BoundingBox().xlen/2
    straight = max((edge for edge in parts["C_rocker"].Edges() if edge.geomType()=="LINE" and
                    ((audit.xy(edge.Center())-pivot)/axis).imag<0),key=lambda edge:edge.Length())
    offset = ((audit.xy(straight.Center())-pivot)/axis).imag-radius
    assert abs(((center("transfer_pin")-pivot)/axis).imag-offset)<1e-6
    assert abs(((audit.xy(straight.endPoint())-audit.xy(straight.startPoint()))/axis).imag)<1e-6
    assert abs(axis-(audit.bush_axis(parts)-pivot)/abs(audit.bush_axis(parts)-pivot))<1e-6
    def solve(angle,error=0.):
        forward = np.exp(1j*angle)
        shift = (secondary-pivot)/forward
        height = offset+error-shift.imag
        along = np.sqrt(abs(incoming)**2-height**2)
        rotation = forward*(-along+1j*height)/incoming
        return secondary-spindle+rotation*outgoing
    return solve,axis,arm


def effort(parts,state):
    gravity = direct.loads(parts,relay.pivot,relay)
    primary = state.rocker_rate
    middle = state.relay_rate
    final = state.slope
    velocity = 1j*((state.transfer-relay.relay)*middle-(state.transfer-relay.pivot)*primary)
    transfer_spin = primary-middle+(velocity/state.axis).real/drive.roller
    output_spin = final-abs(state.tangent)/drive.roller-middle
    input_spin = -np.tan(state.phi)/drive.roller-primary
    rates = abs(input_spin)+abs(transfer_spin)+abs(output_spin)+2*(primary-middle+final)
    loss = gravity["mirror"]+drive.friction_Nmm
    resisting = state.torque+loss
    adverse = gravity["rocker"]*primary-gravity["relay"]*middle
    returned = (state.torque-loss)*final-adverse
    normal = resisting/state.arm
    transfer = (resisting*final-gravity["relay"]*middle)/(primary*state.along)
    tangent = state.tangent*np.exp(-1j*state.theta)
    curvature = np.gradient(np.unwrap(np.angle(tangent)))/abs(np.gradient(state.pitch))
    assert min(1+drive.roller*curvature)>0 and min(state.arm)>0 and min(returned)>0
    assert max(abs((state.velocity*state.normal.conjugate()).real-final*state.arm))<1e-12
    def reversals(spin):
        return int(np.count_nonzero(np.diff(np.sign(spin[abs(spin)>1e-9]))))
    return normal,{"gravity_bounds_Nmm":gravity,"peak_roller_normal_N":max(normal),
            "peak_roller_transverse_N":max(normal*np.sin(state.pressure)),
            "pressure_max_deg":np.degrees(max(state.pressure)),
            "peak_transfer_normal_N":max(transfer),
            "transfer_pressure_max_deg":np.degrees(max(np.arccos(state.adjacent/relay.reach))),
            "working_face_from_horizontal_deg_at_stops":list(np.degrees(np.arcsin(abs(tangent.imag)/abs(tangent)))[[0,-1]]),
            "effective_arm_range_mm":[min(state.arm),max(state.arm)],
            "working_flank_min_radius_mm":min(abs(1/curvature+drive.roller)),
            "working_flank_length_mm":sum(abs(np.diff(state.contact))),
            "peak_push_N":max(resisting*final+adverse),"min_return_N":min(returned),
            "additional_equal_drag_per_bearing_at_stall_Nmm":min(returned/rates),
            "min_return_with_extra_0.05_Nmm_per_bearing_N":min(returned-.05*rates),
            "input_bearing_reversals":reversals(input_spin),"transfer_bearing_reversals":reversals(transfer_spin),
            "output_bearing_reversals":reversals(output_spin),
            "input_error_per_0.01mm_transfer_mm":max(.01/(primary*state.along))}


def accuracy(parts):
    grid = np.linspace(0,travel,1401)
    ideal = relay.stroke(grid)
    force,rolling = effort(parts,ideal)
    solve,axis,installed = transmission(parts)
    edge = rim(parts)
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    nominal = solve(np.arcsin((installed.imag+grid)/abs(installed)))
    angles = np.asarray([audit.first_contact(lever,edge,radius) for lever in nominal])
    discrepancy = max(abs(angles-motion(grid).theta))*60/arcmin
    assert discrepancy<.05 and min(np.diff(angles))>0
    pitch,flank_error = direct.pitch_fits(parts,relay.stroke,1)
    base = pitch(0.)
    flex,web = direct.section_screen(parts,ideal,force,-51.)
    profile_error = fits.cam_error+fits.follower_error+2*fits.axis_excursion
    curves = [pitch(sign*(profile_error+max(flex))) for sign in (-1,1)]
    upstream = fits.axis_excursion+fits.input_error
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    spindle = audit.center(parts,"C_spindle")
    horizontal = audit.front_normal(parts)
    length = abs(audit.bush_axis(parts)-audit.center(parts,"C_fulcrum"))
    worst = [0.,0.]
    count = 0
    for eccentric in (.095,.100,.105):
        for setting in np.linspace(-trim.eccentric_limit_deg,trim.eccentric_limit_deg,9):
            for clearance in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
                arm = length-eccentric*np.exp(1j*math.radians(setting))-1j*clearance/2
                for residual in (0.,-.008,.008):
                    height = (arm*axis).imag+residual
                    lever = solve(np.arcsin(height/abs(arm))-np.angle(arm))
                    zero = np.angle(lever*np.exp(-1j*base(abs(lever))))
                    for sign in (-1,1):
                        phase = np.arcsin((height+grid+sign*upstream)/abs(arm))-np.angle(arm)
                        for offset in (-profile_error,profile_error):
                            output = solve(phase,offset)
                            for curve in curves:
                                turn = np.angle(output*np.exp(-1j*curve(abs(output))))-zero
                                for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                    predicted,_ = adjusted.reflection(horizontal*np.exp(1j*(turn+sign*angular)),
                                                                       advance,spindle.imag,rf.base)
                                    assert np.isfinite(predicted).all() and min(np.diff(predicted))>0
                                    image = lens.f**2*predicted/(lens.f**2+predicted*(predicted-grid))
                                    miss = abs(grid-image)+fits.loaded_register_error+fits.lens_fit_error
                                    blur = max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
                                    index = int(residual!=0)
                                    worst[index] = max(worst[index],blur)
                                    count += 1
    return {"rolling":rolling,"nominal_STEP_max_arcsec":discrepancy,"positions":len(grid),
            "STEP_flank_error_mm":flank_error,"working_web_min_mm":web,"peak_cam_flex_mm":max(flex),
            "calibrated_cases":count,"transfer_normal_allowance_mm":profile_error,
            "matched_conditional_f4_mm":worst[0],"residual_conditional_f4_mm":worst[1],
            "meets_conditional_limit":bool(max(worst)<lens.blur_limit)}


if __name__=="__main__":
    assert relay.front
    result = accuracy(audit.read_parts(relay.folder/"cassette.step"))
    print(json.dumps(result,indent=2,default=float))
    save("accuracy.json",result,relay.folder)
