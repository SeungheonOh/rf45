"""Mirror-side pickup experiment. Coordinates are in the finder frame unless noted."""
import math
import sys
import numpy as np
from mechanism import (OUT, CFG, head_shift, mirror, motion, travel, drive, clearance,
                       cam_stations, error_terms, worst_defocus, arcmin)
from pins import pins


rear = "--rear" in sys.argv[1:]
folder = OUT/("RF_rear" if rear else "RF_reverse")
crossed = (-1.5-7.5j,31.,-8.,14*np.exp(1j*np.radians(121)),drive.preload_Nmm)
back_lane = (8-8j,46.,0.,14.4*np.exp(1j*np.radians(100)),12.)
selected = back_lane if rear else crossed
pivot,input_length,input_y,output,preload = selected
tab = 51. if rear else 28.
width = 10. if rear else drive.tab_width
park_extra = .47 if rear else drive.park_extra
stop_land = 3.45


def stroke(extension,geometry=selected):
    pivot,input_length,input_y,output,preload = geometry
    state = motion(extension)
    state.torque = state.torque+preload-drive.preload_Nmm
    state.force = (state.torque+drive.friction_Nmm)*state.slope
    state.phi = np.arcsin((input_y+extension-pivot.imag)/input_length)
    state.axis = np.exp(1j*state.phi)
    state.pickup = pivot+input_length*state.axis
    state.roller = pivot+output*state.axis
    state.lever = state.roller-mirror
    state.velocity = 1j*output*state.axis/(input_length*np.cos(state.phi))
    state.tangent = state.velocity-1j*state.slope*state.lever
    state.normal = 1j*state.tangent/abs(state.tangent)
    state.pitch = state.lever*np.exp(-1j*state.theta)
    state.contact = (state.lever-drive.roller*state.normal)*np.exp(-1j*state.theta)
    state.arm = -np.imag(np.conj(state.normal)*state.lever)
    state.pressure = np.arccos(np.clip((state.normal*np.conj(state.velocity)).real/abs(state.velocity),-1,1))
    state.load = (state.torque+drive.friction_Nmm)/state.arm
    return state


def stop():
    park = stroke(travel+park_extra)
    assert 0<park_extra<drive.overrun
    radius = pins["C_park_stop"].reference_od/2
    return park.roller+(stop_land+radius)*park.velocity/abs(park.velocity)*np.exp(-1j*np.radians(12))


def contour():
    profile = stroke(cam_stations()).contact
    toe = (profile[-1]-profile[-2])/abs(profile[-1]-profile[-2])
    heel = (profile[1]-profile[0])/abs(profile[1]-profile[0])
    if rear:
        return rear_contour(profile,toe,heel)
    crown = -84+17.95j
    back = -35+17.95j
    top = 5.6*np.exp(1j*np.radians(32))
    base = 5.6*np.exp(1j*np.radians(-164))
    entry = -74+9.5j
    return [
        ("working", profile),
        ("bezier", [profile[-1],profile[-1]+2.1*toe,-90+17.95j,crown]),
        ("line", [crown,back]),
        ("bezier", [back,-13+17.95j,top+11j*top/abs(top),top]),
        ("arc", [top,-5.6j,base]),
        ("bezier", [base,base-9j*base/abs(base),-40+10.2j,entry]),
        ("bezier", [entry,-79+9.4j,profile[0]-3*heel,profile[0]])]


def rear_contour(profile,toe,heel):
    def curve(*controls):
        return ("bezier",np.array(controls)-mirror)
    last,first = profile[-1]+mirror,profile[0]+mirror
    blade = 5+17.95j
    shoulder = 53-4.25j
    crown = 66+14.1j
    outside = mirror+5.6*np.exp(1j*np.radians(30))
    base = mirror-5.6j
    root = 49-8.55j
    seat = 9+5.45j
    return [
        ("working",profile),
        curve(last,last+2*toe,-1+17.95j,blade),
        curve(blade,21+17.95j,31-4.25j,shoulder),
        curve(shoulder,60-4.25j,59+14.1j,crown),
        curve(crown,72+14.1j,outside+1.7j*(outside-mirror),outside),
        ("arc",np.array([outside-mirror,5.6+0j,base-mirror])),
        curve(base,63-5.6j,56-8.55j,root),
        curve(root,35-8.55j,21+5.45j,seat),
        curve(seat,6+5.45j,first-.8*heel,first)]


def compare(solution):
    grid = np.linspace(0,travel,1401)
    live = solution(grid)
    force = live.load
    gain = live.slope*live.arm
    return {
        "pickup_x_inf_near_mm":list(live.pickup.real[[0,-1]]+head_shift.real),
        "contact_radius_range_mm":[min(abs(live.contact)),max(abs(live.contact))],
        "effective_arm_range_mm":[min(live.arm),max(live.arm)],
        "working_flank_length_mm":sum(abs(np.diff(live.contact))),
        "peak_pressure_deg":np.degrees(max(live.pressure)),
        "peak_normal_load_N_excluding_gravity":max(force),
        "worst_mirror_arcsec_per_0.01mm_normal":.01/min(live.arm)/arcmin*60,
        "worst_extension_per_0.01mm_normal_mm":.01/min(gain),
        "conditional_blur_excluding_trim_mm":worst_defocus(grid,sum(error_terms(live,0).values()))}


def checks(boundary):
    grid = np.linspace(-drive.overrun,travel+drive.overrun,3041)
    state = stroke(grid)
    tangent = np.gradient(state.pitch)
    curvature = np.gradient(np.unwrap(np.angle(tangent)))/abs(tangent)
    assert min(1+drive.roller*curvature)>0
    assert max(state.pressure)<math.radians(30) and min(state.arm)>0
    assert max(abs(state.pickup.real-tab))<width/2-1
    assert max(abs((state.velocity*np.conj(state.normal)).real-state.slope*state.arm))<1e-12
    residual = max(abs(clearance(point,boundary)) for point in state.pitch)
    assert residual<.0001,residual
    return {"current":compare(motion),"rear" if rear else "reversed":compare(stroke),
            "minimum_profile_radius_mm":min(abs(1/curvature+drive.roller)),
            "full_runout_closure_error_mm":residual,"pivot_camera_mm":[(pivot+head_shift).real,(pivot+head_shift).imag],
            "pickup_center_x_mm":tab+head_shift.real,"preload_close_Nmm":preload}
