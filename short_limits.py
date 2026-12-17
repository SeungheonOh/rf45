"""Check mixed placement errors after two independent three-point calibrations."""
from itertools import product
import json

import numpy as np

from angle_parts import stop_range
from mechanism import lens, pivot, travel
from pin_accuracy import blur, calibrated_layout, elastic_response, pin_center, pitch_lookup
from pin_cam import end
from plain_check import angular_error, input_drift, register_error
from sheet_check import grid

placement = .10
residual = .010
friction = .20


def sweep(trial,layouts,bias,split,*,shim_choices=None):
    geometry = trial.geometry
    peaks = {}
    stop_shift = 0.
    smallest_trim,largest_trim = np.inf,-np.inf
    minimum_gap = np.inf
    slide = 1j*(geometry.pickup-pivot)*np.exp(1j*trial.rotation(end)[0])/geometry.reach
    for batch in np.array_split(layouts,int(np.ceil(len(layouts)/96))):
        axis,arm,tip,shift,zero,_ = calibrated_layout(geometry,placement,True,bias,offsets=batch,
                                                     shim_choices=shim_choices)
        smallest_trim = min(smallest_trim,-shift.max())
        largest_trim = max(largest_trim,-shift.min())

        def normal(station):
            rise = geometry.pickup.imag+station+shift-axis.imag
            return 1j*np.exp(1j*np.arcsin(rise/abs(arm)))

        park = normal(end).conjugate()
        offset = (2.90-((trial.limit-axis)*park).real)/(slide*park).real
        gap = ((trial.limit+offset*slide-axis)*normal(travel).conjugate()).real-2.90
        minimum_gap = min(minimum_gap,gap.min())
        stop_shift = max(stop_shift,abs(offset).max())
        for sign in (-1,1):
            center = pin_center(geometry,axis,arm,tip,grid+shift+sign*input_drift)
            for error in (-residual,residual):
                rotation = pitch_lookup(geometry,error)(center)-zero+sign*angular_error
                loads = [('reversal',sign*split)] if bias is None else [('push',bias[0]),('return',bias[1])]
                for label,load in loads:
                    values = blur(rotation+load)
                    assert np.isfinite(values).all()
                    row,column = np.unravel_index(np.argmax(values),values.shape)
                    peak = values[row,column]
                    if label not in peaks or peak>peaks[label]['blur_um']:
                        peaks[label] = dict(blur_um=peak,extension_mm=grid[column],
                                            placement_mm=batch[row].tolist(),shim_shift_mm=shift[row,0],
                                            residual_mm=error,drift_sign=sign)
    assert stop_shift<.35*stop_range and minimum_gap>.10
    return dict(peaks=peaks,stop_shift_mm=stop_shift,minimum_close_gap_mm=minimum_gap,
                shim_trim_mm=[smallest_trim,largest_trim])


def placements():
    corners = np.array(list(product((-placement,placement),repeat=6)))
    grid_cases = np.array(list(product((-placement,0.,placement),repeat=6)))
    rng = np.random.default_rng(5678)
    edges = np.repeat(corners,12,axis=0)
    cases = [grid_cases]
    for distance in (.003,.01,.03,.06,.10):
        cases.append(edges-np.sign(edges)*rng.uniform(0,distance,edges.shape))
    return np.vstack(cases)


def qualify(trial,primary):
    geometry = trial.geometry
    bias,split,_ = elastic_response(trial,friction)
    assert primary['close_calibration_weight']==geometry.close_weight
    assert primary['contour']['offset']['drop_mm']==0 and primary['max_contact_overlap_mm3']<1e-6
    force = primary['performance']['post_and_link_scatter'][str(friction)]
    assert min(force['min_return_gf'],force['park_gf'])>=10
    limit = lens.blur_limit*1000
    cases = placements()
    loaded = sweep(trial,cases,bias,split)
    reversal = sweep(trial,cases,None,split)
    peaks = loaded['peaks']|reversal['peaks']
    estimates = primary['performance']['nominal_flex'][str(friction)]
    worst = max(*(record['blur_um'] for record in peaks.values()),
                *(row['peak_blur_um'] for row in estimates['loaded_midpoint_10um']),
                estimates['full_reversal_blur_um_per_residual_um']['10'])
    assert worst<=limit,peaks
    report = dict(placement_mm=placement,residual_mm=residual,friction=friction,
                  register_mm=register_error,input_drift_mm=input_drift,angular_error_rad=angular_error,
                  mixed_layouts=len(cases),positions=len(grid),loaded=loaded,full_reversal=reversal,
                  target_um=limit,maximum_um=worst,margin_um=limit-worst)
    return report


def verify():
    from short_arm import ShortTrial, directory
    report = qualify(ShortTrial(),json.loads((directory/'checks.json').read_text()))
    (directory/'limits.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    verify()
