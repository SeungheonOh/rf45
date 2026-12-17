"""Planar, no-roller comparison only. No CAD or production files are generated."""
from itertools import product
import json

import numpy as np
from scipy.optimize import least_squares

from mechanism import CFG, OUT, arcmin, cam_hook, drive, fits, lens, mag, mirror, motion, spring, travel
from sheet_check import fixed_eye, follower, fulcrum, grid, image_extension, inclination, phase
from sheet_check import pickup, position, projection, rail_length


radius = drive.roller_pin/2
stations = np.array([0., travel/2, travel])
target = motion(grid).theta
input_drift = .035 + fits.axis_excursion
angular_error = (fits.mirror_arcmin + fits.observer_arcmin/(2*mag))*arcmin
register_error = fits.loaded_register_error + fits.lens_fit_error


def parameters(anchor, tip, slope):
    return anchor, tip, slope, abs(pickup-anchor), projection(np.exp(1j*slope), tip-anchor)


def longer(span):
    sample = grid[::100]
    angles = target[::100]

    def geometry(vector):
        horizontal, vertical, tip_y, angle = vector
        tip = mirror - np.sqrt(span**2-tip_y**2) + 1j*tip_y
        return parameters(complex(horizontal, vertical), tip, angle)

    def residual(vector):
        anchor, tip, angle, reach, depth = geometry(vector)
        normal = np.exp(1j*(angle+phase(anchor, reach, sample)))
        center = mirror+(tip-mirror)*np.exp(1j*angles)
        return projection(normal, center-anchor)-depth

    start = [fulcrum.real, fulcrum.imag, follower.imag, inclination]
    result = least_squares(residual, start, bounds=([-20,-9,-3,-3.8], [24,5,14,-1.9]),
                           gtol=1e-13, xtol=1e-13, ftol=1e-13, max_nfev=500)
    assert result.success
    return geometry(result.x)


def setup(geometry, adjustable, input_site=pickup, pad_x=drive.tab_x, pad_width=drive.tab_width):
    anchor, tip, angle, _, depth = geometry
    radial = (tip-mirror)/abs(tip-mirror)
    pattern = np.array(list(product((-1.,1.), repeat=11)))
    pattern = np.vstack([pattern, np.zeros(11)])
    scatter = .2*pattern
    pivot = anchor + scatter[:,0] + 1j*scatter[:,1]
    pin = tip + scatter[:,2] + 1j*scatter[:,3]
    arm = input_site-anchor + scatter[:,4] + 1j*scatter[:,5]
    length = abs(arm)
    slope = angle + np.arcsin(-pivot.imag/length) - np.angle(arm) + .05/rail_length*pattern[:,6]
    level = depth + .10*pattern[:,7]
    goals = motion(stations[:,None] + .010*pattern[:,8:].T).theta
    offset = np.zeros(len(pivot))
    slide = offset.copy()

    def raw(index, shift, advance):
        return position(pivot, pin+radial*advance, slope, length, level, stations[index]+shift+input_site.imag)

    def error(index, shift, advance):
        return raw(index,shift,advance)-raw(0,shift,advance)-goals[index]+goals[0]

    for iteration in range(7):
        end = error(2,offset,slide)
        gain = (error(2,offset+.00001,slide)-end)*1e5
        if adjustable:
            mid = error(1,offset,slide)
            rate = (error(1,offset+.00001,slide)-mid)*1e5
            end_slide = (error(2,offset,slide+.00001)-end)*1e5
            mid_slide = (error(1,offset,slide+.00001)-mid)*1e5
            change = (end*rate-mid*gain)/(mid_slide*gain-end_slide*rate)
            slide += change
            offset -= (end+change*end_slide)/gain
        else:
            offset -= end/gain
    assert np.max(abs(error(2,offset,slide))) < 1e-9
    if adjustable:
        assert np.max(abs(error(1,offset,slide))) < 1e-9
    shim = CFG.pickup
    offset = np.round(offset/shim.shim_step)*shim.shim_step
    if adjustable:
        for iteration in range(4):
            end = error(2,offset,slide)
            slide -= end/((error(2,offset,slide+.00001)-end)*1e5)
        assert np.max(abs(error(2,offset,slide))) < 1e-9
    zero = goals[0]-raw(0,offset,slide)
    params = (pivot, pin+radial*slide, slope, length, level, offset+input_site.imag, zero)

    def pad_margin(end):
        ends = np.asarray([[-input_drift],[end+input_drift]]) + offset + input_site.imag
        extreme = np.clip(pivot.imag,ends[0],ends[1])
        heights = np.vstack([ends,extreme])
        contact_x = pivot.real + np.sqrt(length**2-(heights-pivot.imag)**2)
        return pad_width/2 - np.max(abs(contact_x-pad_x))

    stacks = shim.shim-offset
    limits = dict(cases=len(pivot), max_pin_slide_mm=max(abs(slide)),
                  max_pickup_adjust_mm=max(abs(offset)), max_clock_deg=np.degrees(max(abs(zero))),
                  outside_shim_range=int(np.sum((stacks<shim.shim_min-1e-6)|(stacks>shim.shim_max+1e-6))),
                  pickup_margin_focus_mm=pad_margin(travel),
                  pickup_margin_park_mm=pad_margin(travel+drive.park_extra))
    return tuple(value[:,None] for value in params), limits


def focus_limits(params, report):
    pupil = lens.pupil_at_infinity
    diameter = lens.pupil_f4_diameter
    allowance = lens.blur_limit/diameter
    focal_sq = lens.f**2
    factors = (0., .005, .010, .015, .020, .050)
    curves = {gap: np.zeros_like(grid) for gap in factors}
    reserve = np.full_like(grid, np.inf)
    for sign in (-1,1):
        image_limit = (grid+sign*(pupil*allowance-register_error))/(1-sign*allowance)
        scale = focal_sq+grid*image_limit
        focus = 2*focal_sq*image_limit/(scale+np.sqrt(scale**2-4*focal_sq*image_limit**2))
        exact = motion(focus).theta
        np.testing.assert_allclose(image_extension(exact), image_limit, atol=1e-10)
        for start in range(0,len(params[0]),128):
            anchor, tip, angle, reach, level, offset, zero = (item[start:start+128] for item in params)
            normal = angle+phase(anchor,reach,grid+offset+sign*input_drift)
            axis = np.exp(1j*normal)
            limit = mirror+(tip-mirror)*np.exp(1j*(exact-zero-sign*angular_error))
            margin = sign*(projection(axis,limit-anchor)-level)
            reserve = np.minimum(reserve,margin.min(axis=0))
            amount = level-projection(axis,mirror-anchor)
            length = abs(tip-mirror)
            base = normal-np.angle(tip-mirror)+2*np.pi+zero+sign*angular_error
            for gap in factors:
                rotation = base-np.arccos((amount+sign*gap)/length)
                image = image_extension(rotation)
                blur = diameter*(abs(image-grid)+register_error)/(pupil+image)
                curves[gap] = np.maximum(curves[gap],blur.max(axis=0))
    report.update(remaining_normal_um=1000*reserve.min(), limiting_extension_mm=grid[reserve.argmin()],
                  peak_blur_um_by_total_normal_um={str(round(1000*gap)):1000*max(values)
                                                 for gap,values in curves.items()})
    for gap, values in curves.items():
        assert (max(values) <= lens.blur_limit) == (reserve.min() >= gap)
    return reserve*1000


def contact(geometry, extension):
    anchor, tip, angle, reach, level = geometry
    rotation = position(*geometry, extension)
    normal = np.exp(1j*(angle+phase(anchor,reach,extension)))
    center = mirror+(tip-mirror)*np.exp(1j*rotation)
    tangent = -1j*normal
    lateral = np.sqrt(reach**2-(extension-anchor.imag)**2)
    output_lever = projection(tangent,center-mirror)
    input_lever = projection(tangent,center-anchor)
    assert min(output_lever)>0 and min(input_lever)>0
    np.testing.assert_allclose(projection(normal,center-anchor), level, atol=1e-10)
    np.testing.assert_allclose(np.gradient(rotation,extension,edge_order=2),
                               input_lever/output_lever/lateral,atol=1e-7)
    return rotation,normal,center,lateral,output_lever,input_lever


def friction(geometry):
    anchor, tip, angle, reach, level = geometry
    extension = np.arange(round((travel+drive.park_extra)*100)+1)/100
    rotation,normal,center,lateral,lever,along = contact(geometry,extension)
    point = center+radius*normal
    tangent = -1j*normal
    speed = along/lever/lateral
    slip = projection(tangent, 1j*(point-mirror)*speed-1j*(point-anchor)/lateral)
    assert slip.max()<0 and min(extension-anchor.imag+radius)>0
    hook = cam_hook*np.exp(1j*rotation)
    line = fixed_eye-hook
    length = abs(line)+drive.roller_pin
    tension = spring.initial+spring.rate*(length-spring.free)
    torque = tension*(hook.conjugate()*line).imag/abs(line)
    assert min(length)>spring.free and max(length)<spring.max_length and 1.05*max(tension)<spring.max_load
    journal = .10*drive.shaft/2
    results = {}
    for coeff in (.10,.20,.30,.40):
        row = {}
        for sign,label in ((1,'return'),(-1,'push')):
            pressure = normal+sign*coeff*np.sign(slip)*tangent
            moment = ((point-mirror).conjugate()*pressure).imag
            drive_arm = ((point-anchor).conjugate()*pressure).imag
            net = moment+sign*journal*abs(pressure)
            pickup_arm = lateral+sign*(coeff*(extension-anchor.imag+radius)+journal*np.hypot(1,coeff))
            if min(net)<=0 or min(pickup_arm)<=0:
                row[label+'_blocked'] = True
                continue
            spring_factor = 1-sign*.05
            loss = drive.friction_Nmm+1.10+journal*spring_factor*tension
            force = (spring_factor*torque-sign*loss)/net
            load = (force*(drive_arm-sign*journal*abs(pressure))-sign*.50)/pickup_arm
            if sign==1:
                row['min_return_N'] = min(load)
            else:
                row.update(max_push_N=max(load), max_pin_N=max(force))
        results[str(coeff)] = row
    return results


def evaluate(geometry):
    anchor, tip, angle, reach, level = geometry
    rotation,normal,center,lateral,lever,along = contact(geometry,grid)
    report = dict(span_mm=abs(tip-mirror), pivot_xy_mm=[anchor.real,anchor.imag],
                  pin_xy_mm=[tip.real,tip.imag], normal_rad=angle, face_offset_mm=level+radius,
                  effective_arm_mm=[min(lever),max(lever)], edge_run_mm=np.ptp(along),
                  peak_pressure_deg=np.degrees(np.arccos(min(lever)/abs(tip-mirror))),
                  pickup_x_mm=[min(lateral)+anchor.real,max(lateral)+anchor.real],
                  sliding=friction(geometry))
    plus = position(anchor,tip,angle,reach,level+.010,grid)
    report['peak_10um_mirror_change_arcsec'] = np.degrees(max(abs(plus-rotation)))*3600
    for adjustable,label in ((False,'fixed_hole'),(True,'radial_adjustment')):
        params, limits = setup(geometry,adjustable)
        focus_limits(params,limits)
        report[label] = limits
    return report


def main():
    assert travel==14 and radius==1
    report = {'status':'Planar sensitivity study only; hardware, friction and fits are not qualified.'}
    report['original_span'] = evaluate(parameters(fulcrum,follower,inclination))
    report['mid_span'] = evaluate(longer(62))
    report['longer_span'] = evaluate(longer(70))
    (OUT/'checks'/'plain_drive.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
