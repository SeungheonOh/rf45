"""Compare one spring on the cam span with the original single spring by the spindle."""
from itertools import product
import json

import numpy as np
from scipy.interpolate import PchipInterpolator

from angle_study import contact_state, factors, post_offsets, spring_action, xy
from left_spring import directory, model
from mechanism import mirror, spring, travel
from pin_accuracy import blur, calibrated_layout, calibration, elastic_response, pin_center, pitch_lookup
from pin_cam import balance, extensions, gravity, pin_radius, profile
from pin_parts import Trial
from plain_check import angular_error, input_drift
from sheet_check import grid
from straight_loads import gravity as weight_moment

newton_per_gf = .00980665
scatter = (.025,.05,.10)
coefficients = (.10,.20,.40)


def calibrated_states(geometry):
    axis,arm,tip,shift = (np.vstack(group) for group in zip(
        *(calibrated_layout(geometry,tolerance,True)[:4] for tolerance in scatter)))
    parameter = np.linspace(profile[0],profile[-1],4097)
    path = geometry.path(parameter)
    radius = abs(path.pitch)[::-1]
    direction = PchipInterpolator(radius,np.unwrap(np.angle(path.direction))[::-1])
    phase = PchipInterpolator(radius,np.unwrap(np.angle(path.pitch))[::-1])
    position = extensions+shift
    center = pin_center(geometry,axis,arm,tip,position)
    offset = center-mirror
    assert abs(offset).min()>radius[0] and abs(offset).max()<radius[-1]
    rotation = np.angle(offset*np.exp(-1j*phase(abs(offset))))
    normal = -1j*np.exp(1j*(direction(abs(offset))+rotation))
    point = center-pin_radius*normal
    rise = geometry.pickup.imag+position-axis.imag
    lateral = np.sqrt(abs(arm)**2-rise**2)
    state = contact_state(axis,rotation,normal,center,point,abs(arm),lateral,rise)
    assert state['slip'].min()>0
    return state


def force_screen(trial,state,coefficient):
    returned = factors(state,coefficient,1)
    pressed = factors(state,coefficient,-1)
    envelope = np.full(len(extensions),np.inf)
    peak = np.zeros(len(extensions))
    shortest,longest,maximum = np.inf,0.,0.
    for fixed,moving in post_offsets():
        action = spring_action(state['turn'],trial.base+fixed,trial.hook+moving)
        _,tension,length = action
        shortest = min(shortest,length.min())
        longest = max(longest,length.max())
        maximum = max(maximum,1.05*tension.max())
        force = balance(action,returned,1)[1].reshape(-1,len(extensions))
        push = balance(action,pressed,-1)[1].reshape(force.shape)
        envelope = np.minimum(envelope,force.min(axis=0))
        peak = np.maximum(peak,push.max(axis=0))
    assert shortest>spring.free and longest<spring.max_length and maximum<spring.max_load
    focus = extensions<=travel
    contact = envelope/newton_per_gf
    return dict(min_return_gf=contact[focus].min(),weakest_mm=extensions[focus][contact[focus].argmin()],
                park_gf=contact[-1],max_push_N=peak[focus].max(),hardest_mm=extensions[focus][peak[focus].argmax()],
                length_mm=[shortest,longest],peak_spring_N=maximum)


def midpoint_screen(geometry,bias,tolerance):
    axis,arm,tip,shifts,zero,_ = calibrated_layout(geometry,tolerance,True,bias)
    peak = 0.
    for edge,sign in product((-.01,.01),(-1,1)):
        center = pin_center(geometry,axis,arm,tip,grid+shifts+sign*input_drift)
        rotation = pitch_lookup(geometry,edge)(center)-zero+sign*angular_error
        assert np.isfinite(rotation).all()
        peak = max(peak,*(blur(rotation+load).max() for load in bias))
    return dict(relative_coordinate_mm=tolerance,peak_blur_um=peak,
                shim_delta_mm=[-shifts.max(),-shifts.min()])


def reversal(trial,coefficient):
    bias,split,raw = elastic_response(trial,coefficient)
    cases = [calibration(trial,tolerance,split,True) for tolerance in scatter]
    peaks = {key:max(case['peak_blur_um_per_residual_um'][key]['with_reversal'] for case in cases)
             for key in ('0','5','10','15','20')}
    return dict(peak_push_N=raw['peak_push_N'],connector_split_um=raw['reversal_connector_um'],
                blade_split_um=raw['reversal_blade_um'],split_blur_um=raw['full_reversal_blur_equivalent_um'],
                loaded_midpoint_10um=[midpoint_screen(trial.geometry,bias,value) for value in scatter],
                full_reversal_blur_um_per_residual_um=peaks)


def evaluate(trial,stressed):
    assert weight_moment(trial.long,mirror)<gravity[0]
    assert weight_moment(trial.short,trial.pivot)<gravity[1]
    state = trial.geometry.state(extensions)
    return dict(cover=xy(trial.base),arm=xy(trial.hook),
                peak_return_angle_deg=max(state['reverse'][extensions<=travel]),
                post_scatter={str(mu):force_screen(trial,state,mu) for mu in coefficients},
                post_and_link_scatter=force_screen(trial,stressed,.4),
                nominal_flex={str(mu):reversal(trial,mu) for mu in coefficients})


def main():
    previous,trial = Trial(),model()
    assert previous.geometry==trial.geometry
    stressed = calibrated_states(trial.geometry)
    result = dict(stations=len(extensions),layouts=len(stressed['turn']),post_combinations=len(list(post_offsets())),
                  existing=evaluate(previous,stressed),left=evaluate(trial,stressed))
    (directory/'comparison.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
