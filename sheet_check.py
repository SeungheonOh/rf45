"""Isolated sheet-drive comparison. Does not write production geometry or purchasing rows."""
from itertools import product
import json
import numpy as np
from mechanism import OUT, arcmin, cam_hook, drive, fits, head_shift, lens, mag, mirror, motion, return_load, rf, spring, travel
from pins import pins

fulcrum = 14.84877-6.28639j
pickup = 47.20+0j
follower = 16.72036+13.42414j
inclination = -2.814173
grid = np.linspace(0,travel,1401)
contact_radius = 3.5
rail_length = 14
rail_center = 12.5
fixed_eye = -22.4-3.35j


def projection(axis,vector):
    return (axis.conjugate()*vector).real


def phase(anchor,reach,extension):
    return np.arcsin((extension-anchor.imag)/reach)-np.arcsin(-anchor.imag/reach)


def position(anchor,roller,slope,reach,level,extension):
    normal = slope+phase(anchor,reach,extension)
    fraction = (level-projection(np.exp(1j*normal),mirror-anchor))/abs(roller-mirror)
    assert np.max(abs(fraction))<1
    return normal-np.arccos(fraction)-np.angle(roller-mirror)+2*np.pi


def calibrate(count,reading_error):
    patterns = np.asarray(list(product((-1.,1.),repeat=6)))
    readings = np.asarray(list(product((-1.,1.),repeat=3))) if reading_error else np.zeros((1,3))
    errors = np.repeat(patterns,len(readings),axis=0)*.20
    targets = motion(np.array([0.,travel/2,travel])+np.tile(readings,(len(patterns),1))*reading_error).theta
    errors = np.vstack([errors,np.zeros(6)])
    targets = np.vstack([targets,motion(np.array([0.,travel/2,travel])).theta])
    anchor = fulcrum+errors[:,0]+1j*errors[:,1]
    roller = follower+errors[:,2]+1j*errors[:,3]
    arm = pickup-fulcrum+errors[:,4]+1j*errors[:,5]
    reach = abs(arm)
    initial = inclination+np.arcsin(-anchor.imag/reach)-np.angle(arm)
    slope = initial.copy()
    slide = np.zeros_like(slope)

    def height(angle,shift):
        start = mirror+(roller+1j*shift-mirror)*np.exp(1j*targets[:,0])
        return projection(np.exp(1j*angle),start-anchor)

    def residual(index,angle,shift):
        predicted = position(anchor,roller+1j*shift,angle,reach,height(angle,shift),index*travel/2)
        return predicted-targets[:,index]

    for iteration in range(7):
        end = residual(2,slope,slide)
        yaw = (residual(2,slope+1e-6,slide)-end)*1e6
        if count==2:
            slope = slope-end/yaw
        elif count==3:
            mid = residual(1,slope,slide)
            mid_yaw = (residual(1,slope+1e-6,slide)-mid)*1e6
            end_gain = (residual(2,slope,slide+.0001)-end)*1e4
            mid_gain = (residual(1,slope,slide+.0001)-mid)*1e4
            correction = (end*mid_yaw-mid*yaw)/(mid_gain*yaw-end_gain*mid_yaw)
            slide = slide+correction
            slope = slope-(end+end_gain*correction)/yaw
    if count>=2:
        assert max(abs(residual(2,slope,slide)))<1e-9
    if count==3:
        assert max(abs(residual(1,slope,slide)))<1e-9
    level = height(slope,slide)
    reference = projection(np.exp(1j*inclination),follower-fulcrum)
    offsets = []
    for end in (rail_center-rail_length/2,rail_center+rail_length/2):
        rail = (level+contact_radius-1j*end)*np.exp(1j*(slope-initial))
        offsets.append(1+reference+contact_radius-rail.real)
    limits = dict(slot_mm=max(abs(slide)),angle_deg=np.degrees(max(abs(slope-initial))),
                  level_mm=max(abs(level-reference)),shim_gaps_mm=[np.min(offsets),np.max(offsets)])
    return tuple(value[:,None] for value in (anchor,roller+1j*slide,slope,reach,level)),limits


def image_extension(turns):
    inverse = np.tan(2*turns)/rf.base
    reduced = inverse/(1+(mirror.imag+head_shift.imag-lens.front_H_at_infinity-lens.f)*inverse)
    focus = 2*lens.f**2*reduced/(1+np.sqrt(1-(2*lens.f*reduced)**2))
    return lens.f**2*focus/(lens.f**2+focus*(focus-grid))


def blur_envelope(params,input_error,normal):
    anchor,roller,slope,reach,level = params
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    drift = input_error+fits.axis_excursion
    worst = np.zeros_like(grid)
    for sign in (-1,1):
        theta = position(anchor,roller,slope,reach,level+sign*normal,grid+sign*drift)
        image = image_extension(theta+sign*angular)
        error = abs(image-grid)+fits.loaded_register_error+fits.lens_fit_error
        blur = lens.pupil_f4_diameter*error/(lens.pupil_at_infinity+image)
        worst = np.maximum(worst,blur.max(axis=0))
    return worst


def sweep(count,reading_error,input_error):
    params,limits = calibrate(count,reading_error)
    ideal = position(*params,grid)
    assert np.all(np.diff(ideal)>0)
    miss = abs(image_extension(ideal)-grid)
    limits.update(cases=len(ideal),nominal_mm=max(miss[-1]),lens_error_mm=miss.max())
    limits["blur_mm_by_normal_error_mm"] = {
        str(normal): blur_envelope(params,input_error,normal).max()
        for normal in (0,.010,.015,.02073344,.025,.10)
    }
    return limits


def engagement():
    params,_ = calibrate(3,0)
    anchor,roller,slope,reach,level = params
    distance = np.linspace(0,travel+drive.park_extra,1450)
    angle = position(*params,distance)
    rotation = phase(anchor,reach,distance)
    normal = np.exp(1j*(slope+rotation))
    center = mirror+(roller-mirror)*np.exp(1j*angle)
    along = projection(-1j*normal,center-anchor)
    arm = projection(-1j*normal,center-mirror)
    rail = anchor+normal*(level+contact_radius-1j*rail_center)
    contact_line = rail-1j*normal*(along-rail_center)
    force_direction = (center-contact_line)/contact_radius
    torque_sign = ((center-mirror).conjugate()*force_direction).imag
    assert np.max(abs(force_direction+normal))<1e-10 and np.max(torque_sign)<0
    assert np.min(((center-anchor).conjugate()*(-force_direction)).imag)>0
    assert np.min(arm)>0 and np.min(along)>0
    assert np.max(abs(projection(normal,center-anchor)-level))<1e-10
    lateral = np.sqrt(reach**2-(distance-anchor.imag)**2)
    travel_rate = along/(arm*lateral)
    assert np.max(abs(np.gradient(angle,distance,axis=1,edge_order=2)-travel_rate))<1e-6
    original = return_load(angle)
    hook = cam_hook*np.exp(1j*angle)
    line = fixed_eye-hook
    spacing = abs(line)+pins["C_spring_cam_pin"].reference_od
    force = spring.initial+spring.rate*(spacing-spring.free)
    torque = force*(hook.conjugate()*line).imag/abs(line)
    assert spacing.min()>spring.free and spacing.max()<spring.max_length and 1.05*force.max()<spring.max_load
    combined = drive.friction_Nmm+1.10
    resistance = .50/lateral
    rolling = (abs(np.gradient(along,distance,axis=1))/drive.roller+travel_rate+1/lateral+
               abs((distance-anchor.imag)/lateral)/drive.roller+1/lateral+2*(travel_rate+1/lateral))
    def return_force(moment):
        return ((.95*moment-combined)*travel_rate-resistance-.05*rolling).min()
    contact = (1.05*torque+combined)/arm
    push = (1.05*torque+combined)*travel_rate+resistance
    feed = anchor.real+lateral
    edge_margin = rail_length/2-np.max(abs(along-rail_center))
    span = abs(roller-mirror)
    blade_deflection = contact*(arm/span)**2*span**3/(3*69000*(2*5.5**3/12))
    assert edge_margin>1
    return dict(arm_mm=[arm.min(),arm.max()],usable_rail_margin_mm=edge_margin,
                signed_follower_torque_per_N_mm=[torque_sign.min(),torque_sign.max()],
                nominal_roller_sweep_mm=np.ptp(along[-1,:1401]),
                peak_pressure_deg=np.degrees(np.arccos(np.min(arm/span))),
                pickup_x_mm=[feed.min(),feed.max()],old_anchor_return_N=return_force(original.torque),
                min_return_N=return_force(torque),spring_length_mm=[spacing.min(),spacing.max()],
                spring_N=[force.min(),force.max()],
                peak_contact_N=contact.max(),peak_push_N=push.max(),
                uniform_mirror_beam_mm=blade_deflection.max())


def check():
    assert travel==14 and mirror==75+0j and drive.roller==2.5
    report = {"status":"comparison only, not a released assembly","motion":engagement(),
              "two_point":sweep(2,0,fits.input_error),"three_point":sweep(3,0,fits.input_error),
              "three_point_with_0.005mm_readout":sweep(3,.005,fits.input_error),
              "three_point_with_0.010mm_readout":sweep(3,.010,fits.input_error),
              "stress_0.010mm_readout_0.035mm_input":sweep(3,.010,.035)}
    data = json.dumps(report,indent=2,allow_nan=False)+"\n"
    (OUT/"checks"/"sheet_drive.json").write_text(data)
    print(data)


if __name__=="__main__":
    check()
