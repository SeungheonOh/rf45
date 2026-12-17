"""Straight-edge, single-span input arm. Isolated comparison with the production roller cam."""
import json
import numpy as np
from scipy.optimize import least_squares

from angle_study import (angle_deg, at_target, cross, frictions, load_bounds,
                         qualify, select_spring, spring_action, sweep, xy)
from mechanism import OUT, drive, lens, mirror, motion, pivot, travel
from plain_check import focus_limits, longer, parameters, setup, stations
from sheet_check import follower, fulcrum, grid, image_extension, inclination, pickup, position

folder = OUT/'checks'/'straight_track'
tip_height = 14.65
pad_x,pad_width = 43.35,10.2
web,offset = 3.8,.70
face_limits = (3.65,18.4)
reserve_goal = 17.5


def pivot_only(rear):
    def geometry(unknown):
        return parameters(complex(unknown[0],rear),follower,unknown[1])

    def error(unknown):
        return position(*geometry(unknown),stations[1:])-motion(stations[1:]).theta

    result = least_squares(error,[15,inclination],gtol=1e-13,xtol=1e-13,ftol=1e-13)
    assert max(abs(result.fun))<1e-10
    return geometry(result.x)


def solve(push,back):
    def residual(values):
        axis_x,axis_y,pin_x,slope = values
        vector = [axis_x,axis_y,*xy(pickup),pin_x,tip_height,slope]
        gap,_,_,out_cos,in_cos,_,_ = at_target(vector,False,stations)
        return [gap[1],gap[2],out_cos[0]-np.cos(np.radians(push)),in_cos[-1]-np.cos(np.radians(back))]

    fit = least_squares(residual,[21,-4,22,-2.73],bounds=([8,-9,9,-3.1],[30,5,30,-2.3]),
                        ftol=1e-13,xtol=1e-13,gtol=1e-13)
    assert max(abs(fit.fun))<1e-10
    return parameters(complex(*fit.x[:2]),complex(fit.x[2],tip_height),fit.x[3])


def measure(geometry,check_focus=True):
    axis,tip,slope,reach,level = geometry
    params,fit = setup(geometry,True,pickup,pad_x,pad_width)
    pivots,_,_,lengths,_,shifts,_ = params
    direction = np.exp(1j*np.arcsin((shifts-pivots.imag)/lengths))
    gap = cross(39-6j-pivots,direction)+offset-web/2-2.6
    nominal = tuple(values[-1:] for values in params)
    direct = sweep(nominal,grid)
    actual = image_extension(direct['turn'][0])
    blur = 1000*lens.pupil_f4_diameter*abs(actual-grid)/(lens.pupil_at_infinity+actual)
    if check_focus:
        focus_limits(params,fit)
    return dict(pivot=xy(axis),pin=xy(tip),push_deg=direct['forward'].max(),return_deg=direct['reverse'].max(),
                input_deg=direct['input_angle'].max(),post_clearance_mm=gap.min(),
                included_deg=np.degrees(slope-np.angle(pickup-axis))+270,
                peak_nominal_um=max(blur),pad_margin_mm=fit['pickup_margin_park_mm'],
                error_allowance_um=fit.get('remaining_normal_um'),
                at_15_um=fit.get('peak_blur_um_by_total_normal_um',{}).get('15'))


def curved():
    check = json.loads((OUT/'checks'/'accuracy.json').read_text())
    state = motion(grid)
    point = state.roller-drive.roller*state.normal
    push = angle_deg(state.arm,abs(point-mirror))
    returned = np.degrees(state.pressure)
    assert abs(max(returned)-check['loads']['peak_roller_pressure_deg'])<1e-6
    assert abs(max(state.arm)-check['loads']['arm_mm'][1])<1e-6
    np.testing.assert_allclose(cross(point-mirror,state.normal),state.arm,atol=1e-10)
    simulated = check['conditional_f4']
    return dict(pivot=xy(pivot),push_deg=max(push),return_deg=max(returned),
                input_deg=max(abs(np.degrees(state.phi))),min_lever_mm=min(state.arm),
                max_lever_mm=max(state.arm),peak_nominal_push_N=check['loads']['peak_push_N'],
                push_105_N=simulated['adjusted_drive']['push_105_percent_spring_N'],
                return_with_bearing_drag_N=simulated['adjusted_drive']['return_95_percent_spring_with_extra_drag_N'],
                conditional_blur_um=simulated['residual_mm']*1000,
                peak_per_10um_arcsec=np.degrees(.010/min(state.arm))*3600,
                cam_error_at_10um_blur_um=1000*next(item['peak_blur_mm'] for item in
                    check['cam_tolerance_at_nominal_flex'] if item['normal_error_mm']==.010))


def compare():
    fixed = [measure(pivot_only(rear),False) for rear in np.arange(-8,-1.99,.25)]
    original = measure(parameters(fulcrum,follower,inclination))
    rows = [measure(solve(target,target)) for target in np.arange(48,54.1,.5)]
    feasible = [row for row in rows if row['error_allowance_um']>=reserve_goal and
                row['post_clearance_mm']>=.35 and row['pad_margin_mm']>=.5]
    best = min(feasible,key=lambda row:max(row['push_deg'],row['return_deg']))
    geometry = solve(best['push_deg'],best['return_deg'])
    axis,tip,slope,reach,level = geometry
    params,fit = setup(geometry,True,pickup,pad_x,pad_width)
    focus_limits(params,fit)
    fixed_post,hook,count = select_spring(params)
    full = qualify(params,fixed_post,hook,frictions,1450,True)
    nominal = tuple(values[-1:] for values in params)
    direct = sweep(nominal,grid)
    np.testing.assert_allclose(direct['turn'][0,::700],motion(stations).theta,atol=1e-10)
    np.testing.assert_allclose(np.gradient(direct['turn'][0],grid,edge_order=2),direct['velocity'][0],atol=1e-7)
    assert fit['outside_shim_range']==0 and fit['max_pin_slide_mm']<.85
    assert face_limits[0]<full['bounds']['low']<full['bounds']['high']<face_limits[1]
    assert full['friction']['0.4']['return_N']>.010
    action = spring_action(direct['turn'],fixed_post,hook)
    loads = {str(mu):load_bounds(action,direct,mu) for mu in frictions}
    slide = -np.trapezoid(direct['slip'][0],grid)
    limit = np.degrees(.010/direct['lever'].min())*3600
    return dict(status='Comparison only. No order files.',original_track_with_pins=original,
                fixed_pin_sweep=fixed,earlier_62=measure(longer(62),False),balanced_sweep=rows,
                selected=best,calibration=fit,curve=curved(),slope_rad=slope,face_level_mm=level+1,
                min_lever_mm=direct['lever'].min(),max_lever_mm=direct['lever'].max(),
                peak_per_10um_arcsec=limit,slide_mm=slide,span_mm=abs(tip-mirror),
                pickup=xy(pickup),fixed_post=xy(fixed_post),moving_post=xy(hook),
                spring_accepted=count,nominal_loads=loads,stress_through_park=full)


if __name__=='__main__':
    folder.mkdir(exist_ok=True)
    (folder/'comparison.json').write_text(json.dumps(compare(),indent=2,allow_nan=False)+'\n')
