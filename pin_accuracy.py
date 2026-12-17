"""Reconstruct the fixed-pin STEP, then apply independent geometry and load screens."""
from itertools import product
import json

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import brentq

import audit
from accuracy import segments, top_face
from angle_parts import stop_range
from angle_study import factors
from mechanism import CFG, lens, mirror, motion, pivot, travel
from mounting import connector
from pin_cam import (Geometry, balance, end, extensions, folder, gravity, pad_width, pad_x, pin_radius,
                     profile, selected)
from pin_parts import Trial
from plain_check import angular_error, input_drift, register_error
from sheet_check import grid, image_extension
from straight_loads import compliance, gravity as weight_moment


def blur(turn,register=register_error):
    actual = image_extension(turn)
    return 1000*lens.pupil_f4_diameter*(abs(actual-grid)+register)/(lens.pupil_at_infinity+actual)


def recover(directory=folder,geometry=None):
    return recover_parts(audit.read_parts(directory/'curved_pin_trial.step'),geometry)


def recover_parts(parts,geometry):
    axis,shaft,last = (audit.center(parts,key) for key in
                       ('C_rocker_shaft','C_mirror_shaft','C_contact_pin'))
    expected = pin_radius
    if geometry is not None and geometry.direct_input:
        assert 'C_input_pin' not in parts
        expected = geometry.input_radius
        face = top_face(parts['C_rocker'])
        arcs = [edge for edge in face.outerWire().Edges() if edge.geomType()=='CIRCLE'
                and abs(edge.radius()-expected)<1e-6]
        assert arcs and len(face.innerWires())==2
        first = audit.xy(arcs[0].arcCenter())
        input_radius = arcs[0].radius()
        np.testing.assert_allclose([first,last],[geometry.pickup,geometry.tip],atol=1e-6,rtol=0)
    else:
        first = audit.center(parts,'C_input_pin')
        input_radius = parts['C_input_pin'].BoundingBox().xlen/2
    arm = first-axis
    rod = parts['A_pushrod']
    nose = rod.BoundingBox().ymin
    tip = min(rod.Faces(),key=lambda face:face.Center().y).BoundingBox()
    np.testing.assert_allclose([tip.xlen,tip.ylen,tip.xmin+tip.xlen/2],[pad_width,0,pad_x],atol=1e-6)
    sides = [edge.BoundingBox() for edge in rod.Edges() if edge.geomType()=='LINE'
             and abs(edge.BoundingBox().ymin-nose)<1e-6 and edge.BoundingBox().ylen>travel]
    assert len(sides)==4 and all(edge.xlen<1e-6 for edge in sides)
    output_radius = parts['C_contact_pin'].BoundingBox().xlen/2
    np.testing.assert_allclose([axis,shaft,input_radius,output_radius,nose-first.imag],
                               [pivot,mirror,expected,pin_radius,expected],atol=1e-6)
    rocker_angle = np.arcsin((grid+nose-input_radius-axis.imag)/abs(arm))-np.angle(arm)
    vectors = axis-shaft+(last-axis)*np.exp(1j*rocker_angle)
    rim = segments(top_face(parts['C_mirror_arm']).outerWire(),shaft)
    angles = np.array([audit.first_contact(vector,rim,output_radius) for vector in vectors])
    delta = abs(angles-motion(grid).theta)
    assert max(delta)<1e-6 and min(np.diff(angles))>0
    return dict(solids=len(parts),points=len(grid),peak_arcsec=np.degrees(max(delta))*3600,
                straight_pickup_length_mm=min(edge.ylen for edge in sides),pickup_width_mm=tip.xlen,
                peak_ideal_blur_um=blur(angles,0).max(),full_rotation_deg=np.degrees(angles[-1]))


def pitch_lookup(geometry,error):
    data = geometry.path(np.linspace(profile[0],profile[-1],4097))
    path = data.flank-1j*(pin_radius+error)*data.direction
    assert np.max(np.diff(abs(path)))<0
    angle = PchipInterpolator(abs(path)[::-1],np.unwrap(np.angle(path))[::-1],extrapolate=False)
    def turn(follower):
        offset = follower-mirror
        return np.angle(offset*np.exp(-1j*angle(abs(offset))))
    return turn


def focus(geometry):
    def worst(error_um):
        curves = []
        for edge in (-error_um,error_um):
            solve = pitch_lookup(geometry,edge/1000)
            for sign in (-1,1):
                angles = solve(geometry.path(grid+sign*input_drift).follower)
                assert np.isfinite(angles).all()
                curves.append(blur(angles+sign*angular_error))
        return np.max(curves,axis=0)
    allowance = brentq(lambda value: max(worst(value))-1000*lens.blur_limit,0,100)
    return dict(peak_blur_um_per_normal_um={str(value):max(worst(value)) for value in (0,5,10,15,20,50,100)},
                normal_budget_um=allowance,limiting_extension_mm=grid[worst(allowance).argmax()])


def calibrated_layout(geometry,tolerance,three_point,bias=None,*,offsets=None,shim_choices=None):
    corners = np.array(list(product((-tolerance,tolerance),repeat=6))) if offsets is None else offsets
    assert corners.shape[1]==6 and np.max(abs(corners))<=tolerance
    axis,arm,tip = (corners[:,site,None]+1j*corners[:,site+1,None] for site in (0,2,4))
    axis += pivot
    arm += geometry.pickup-pivot
    tip += geometry.tip-pivot
    solve = pitch_lookup(geometry,0)
    def rotation(extension):
        return solve(pin_center(geometry,axis,arm,tip,extension))

    strip = CFG.pickup
    step = .01 if three_point else strip.shim_step
    if shim_choices is None:
        changes = np.arange(strip.shim_min,strip.shim_max+.001,step)-strip.shim
    else:
        shim_choices = np.asarray(shim_choices)
        assert shim_choices.ndim==1 and np.all((strip.shim_min<=shim_choices)&(shim_choices<=strip.shim_max))
        step = np.min(np.diff(shim_choices)) if len(shim_choices)>1 else 0.
        changes = strip.shim-shim_choices[::-1]
    center = 0. if bias is None else bias[:,0].mean()
    zero = rotation(changes)+center
    residual = np.zeros_like(zero)
    for index in ([len(grid)//2,-1] if three_point else [-1]):
        target = motion(grid[index])
        delta = rotation(grid[index]+changes)-zero-target.theta
        error = abs(delta) if bias is None else np.max(abs(delta[:,:,None]+bias[:,index]),axis=2)
        weight = geometry.close_weight if index==-1 else 1.
        residual = np.maximum(residual,weight*error/target.slope)
    valid = np.isfinite(residual) & np.isfinite(rotation(end+changes))
    score = np.where(valid,residual,np.inf)
    shifts = changes[np.argmin(score,axis=1),None]
    assert valid.any(axis=1).all()
    return axis,arm,tip,shifts,rotation(shifts)+center,step


def pin_center(geometry,axis,arm,tip,extension):
    angle = np.arcsin((geometry.pickup.imag+extension-axis.imag)/abs(arm))-np.angle(arm)
    return axis+tip*np.exp(1j*angle)


def calibration(trial,tolerance,spread,three_point=False):
    geometry = trial.geometry
    axis,arm,tip,shifts,zero,step = calibrated_layout(geometry,tolerance,three_point)
    def follower(extension):
        return pin_center(geometry,axis,arm,tip,extension)
    result = pitch_lookup(geometry,0)(follower(grid+shifts))-zero
    assert np.isfinite(result).all()
    slide = 1j*(geometry.pickup-pivot)*np.exp(1j*trial.rotation(end)[0])/geometry.reach
    def normal(extension):
        return 1j*np.exp(1j*np.arcsin((geometry.pickup.imag+extension+shifts-axis.imag)/abs(arm)))
    park = normal(end).conjugate()
    offset = (2.90-((trial.limit-axis)*park).real)/(slide*park).real
    gap = ((trial.limit+offset*slide-axis)*normal(travel).conjugate()).real-2.90
    assert abs(offset).max()<.35*stop_range and gap.min()>.10
    contact_x = axis.real+abs(arm)*normal(extensions).imag
    reserve = pad_width/2-abs(contact_x-pad_x).max()
    assert reserve>0
    stress = {}
    for error in (0,5,10,15,20,50):
        peaks = {'same_direction':0.,'with_reversal':0.}
        for edge,sign in product((-error,error),(-1,1)):
            displaced = pitch_lookup(geometry,edge/1000)
            angles = displaced(follower(grid+shifts+sign*input_drift))-zero+sign*angular_error
            assert np.isfinite(angles).all()
            for label,extra in [('same_direction',0.),('with_reversal',sign*spread)]:
                peaks[label] = max(peaks[label],blur(angles+extra).max())
        stress[str(error)] = peaks
    return dict(cases=len(axis),relative_coordinate_offsets_mm=tolerance,shim_step_mm=step,
                minimum_pickup_edge_reserve_mm=reserve,
                shim_delta_mm=[-shifts.max(),-shifts.min()],max_clocking_deg=np.degrees(abs(zero).max()),
                max_park_stop_adjustment_mm=abs(offset).max(),minimum_adjusted_close_gap_mm=gap.min(),
                worst_calibrated_link_alone_um=blur(result,0).max(),peak_blur_um_per_residual_um=stress)


def blade_deflection(solid,point,normal,force,site=None):
    if site is None:
        site = point
    lines = np.concatenate([segments(wire,mirror) for wire in top_face(solid).Wires()])
    first,last = lines.T
    thickness = solid.BoundingBox().zlen
    bend = np.zeros_like(grid)
    for station in np.arange(min(point.real)+.05,-2.,.1):
        active = (first.real<station)!=(last.real<station)
        start,delta = first[active],(last-first)[active]
        limits = np.sort((start+delta*(station-start.real)/delta.real).imag)
        low,high = limits[::2],limits[1::2]
        width = sum(high-low)
        assert width>0
        center = sum(high**2-low**2)/(2*width)
        inertia = thickness*sum((high-center)**3-(low-center)**3)/3
        def moment(vector,application):
            return (vector.conjugate()*(application-complex(station,center))).imag
        response = moment(force,site)*moment(normal,point)/inertia+force.real*normal.real/(thickness*width)
        bend += (np.maximum(point.real,site.real)<station)*response*.1/69000
    return bend


def elastic_response(trial,friction):
    geometry = trial.geometry
    data = geometry.path(grid)
    state = geometry.state(grid)
    action = trial.spring_action(state['turn'],trial.base,trial.hook)
    stiffness = compliance(connector(fixture=trial.fixture),trial.strip,trial.fixture)
    normal = data.normal*np.exp(-1j*data.target.theta)
    blade = trial.long['C_mirror_arm'][0]
    def direction(sign):
        load,push = balance(action,factors(state,friction,sign),sign,weights=(0.,0.),scale=1)
        assert min(push)>0
        deflection = blade_deflection(blade,data.flank,normal,normal*(1-sign*1j*friction)*load)
        return deflection,stiffness*push,push
    pressed,forward,push = direction(-1)
    released,back,returned = direction(1)
    spread = abs(pressed-released)/state['lever']+abs(forward-back)*data.target.slope
    hook = trial.hook-mirror
    line = (trial.base-mirror)*np.exp(-1j*data.target.theta)-hook
    spring_bend = blade_deflection(blade,data.flank,normal,action[1]*line/abs(line),hook)
    bias = (np.array([pressed,released])-spring_bend)/state['lever']
    bias += data.target.slope*np.array([forward,back])
    return bias,spread,dict(peak_push_N=push.max(),minimum_return_N=returned.min(),
                peak_blade_deflection_um=1000*abs(pressed).max(),peak_connector_um=1000*forward.max(),
                reversal_blade_um=1000*abs(pressed-released).max(),reversal_connector_um=1000*abs(forward-back).max(),
                full_reversal_blur_equivalent_um=max(blur(data.target.theta+sign*spread,0).max() for sign in (-1,1)))


def elastic(trial,friction):
    return elastic_response(trial,friction)[1:]


def main():
    trial = Trial()
    geometry = trial.geometry
    original = Geometry(motion(0).roller,motion(0).pickup)
    weights = weight_moment(trial.long,mirror),weight_moment(trial.short,pivot)
    assert np.all(np.array(weights)<gravity)
    ideal = pitch_lookup(geometry,0)(geometry.path(extensions).follower)
    np.testing.assert_allclose(ideal,motion(extensions).theta,atol=1e-9)
    reversal,nominal = elastic(trial,.2)
    scatter = (.025,.05,.10)
    result = dict(step=recover(),gravity_Nmm=weights,
                  normal_allowance_original=focus(original),normal_allowance_long=focus(geometry),
                  input_drift_mm=input_drift,angular_error_rad=angular_error,register_error_mm=register_error,
                  two_point=[calibration(trial,value,reversal) for value in scatter],
                  three_point=[calibration(trial,value,reversal,True) for value in scatter],
                  nominal_loads={'0.2':nominal,'0.4':elastic(trial,.4)[1]})
    (folder/'accuracy.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
