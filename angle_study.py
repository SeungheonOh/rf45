"""Two straight-edge layouts in finder coordinates. Analysis only, not release geometry."""
from itertools import product
import json

import numpy as np
from scipy.optimize import brentq, least_squares, minimize

from mechanism import OUT, drive, lens, mirror, motion, spring, travel
from plain_check import focus_limits, longer, radius, register_error, setup
from sheet_check import cam_hook, fixed_eye, grid, image_extension, phase, position, projection

directory = OUT / "checks" / "low_angle"
end = travel + drive.park_extra
pad_x = 45.6
pad_width = 6.8
face_stations = (4.,18.5)
pickup = 47.-9j
tip_y = 13.9
forward_goal = 38.5
reverse_goal = 57.25
frictions = (.10,.20,.30,.40)


def cross(first, second):
    return (first.conjugate()*second).imag


def angle_deg(lever, span):
    return np.degrees(np.arccos(np.clip(lever/span,-1.,1.)))


def xy(site):
    return [site.real,site.imag]


def at_target(vector, swap, extension):
    axis_x,axis_y,input_x,input_y,pin_x,pin_y,slope = vector
    axis = complex(axis_x,axis_y)
    contact_pin = complex(pin_x,pin_y)
    reach = abs(complex(input_x,input_y)-axis)
    turn = phase(axis-1j*input_y,reach,extension)
    rotation = motion(extension).theta
    direction = np.exp(1j*slope)
    if swap:
        center = axis+(contact_pin-axis)*np.exp(1j*turn)
        normal = direction*np.exp(1j*rotation)
        depth = projection(direction,contact_pin-mirror)
        gap = projection(normal,center-mirror)-depth
        point = center-radius*normal
    else:
        center = mirror+(contact_pin-mirror)*np.exp(1j*rotation)
        normal = direction*np.exp(1j*turn)
        depth = projection(direction,contact_pin-axis)
        gap = projection(normal,center-axis)-depth
        point = center+radius*normal
    output = cross(point-mirror,normal)
    rocker = cross(point-axis,normal)
    return gap,output,rocker,output/abs(point-mirror),rocker/abs(point-axis),center,depth


def mirror_pin():
    def vector(unknown):
        axis_x,axis_y,pin_x,slope = unknown
        return [axis_x,axis_y,*xy(pickup),pin_x,tip_y,slope]

    def residual(unknown):
        gap,_,_,out_cos,in_cos,_,_ = at_target(vector(unknown),False,np.array([0.,7.,14.]))
        return [gap[1],gap[2],out_cos[0]-np.cos(np.radians(forward_goal)),
                in_cos[-1]-np.cos(np.radians(reverse_goal))]

    solution = least_squares(residual,[25,-5,24,-2.5],bounds=([15,-9,15,-2.8],[32,-1,32,-2.1]),
                             ftol=1e-14,xtol=1e-14,gtol=1e-14)
    assert np.max(abs(solution.fun))<1e-10
    values = vector(solution.x)
    axis = complex(*values[:2])
    tip = complex(*values[4:6])
    return axis,tip,values[-1],abs(pickup-axis),at_target(values,False,grid)[-1]


def swap_state(vector, extension):
    _,_,_,_,_,center,depth = at_target(vector,True,extension)
    axis = complex(*vector[:2])
    separation = center-mirror
    slope = vector[-1]
    turn = np.unwrap(np.angle(separation)+np.arccos(depth/abs(separation))-slope)
    turn -= 2*np.pi*np.round(turn[0]/(2*np.pi))
    normal = np.exp(1j*(slope+turn))
    point = center-radius*normal
    rise = extension+vector[3]-axis.imag
    reach = abs(complex(*vector[2:4])-axis)
    lateral = np.sqrt(reach**2-rise**2)
    return contact_state(axis,turn,normal,center,point,reach,lateral,rise)


def swapped(base,moving):
    samples = grid[::100]
    sensitivity = motion(samples).slope

    def residual(vector):
        axis_x,axis_y,input_x,input_y = vector[:4]
        reach = np.hypot(input_x-axis_x,input_y-axis_y)
        diff = samples+input_y-axis_y
        safe = np.minimum(np.maximum(diff,-reach+.001),reach-.001)
        gap,out,rocker,out_cos,in_cos,center,_ = at_target(vector,True,safe-input_y+axis_y)
        lateral = np.sqrt(reach**2-safe**2)
        pad = axis_x+lateral
        bounds = [out-30,rocker-5,20*(out_cos-np.cos(np.radians(39.8))),
                  20*(in_cos-np.cos(np.radians(reverse_goal))),
                  lateral-reach*np.cos(np.radians(45)),2*(3.1-abs(pad-pad_x)),
                  center.imag+10,14.5-center.imag,reach-abs(diff)-1]
        return np.r_[gap/(np.maximum(out,20)*sensitivity), np.minimum(bounds,0).flatten()*3]

    bounds = ([-12,-9,42.5,-9.2,-14,-10,-3.05],[32,14,48.7,.5,40,14.5,-.35])
    starts = [[axis,depth,43,-6,pin,12,slope] for axis,depth,pin,slope in
              product((16,29),(-5,9),(1,18),(-2.52,-1.4))]
    best = min((least_squares(residual,start,bounds=bounds,max_nfev=350)
                for start in starts),key=lambda fit:fit.cost)
    def errors(state):
        actual = image_extension(state['turn'])
        multiplier = 1000*lens.pupil_f4_diameter/(lens.pupil_at_infinity+actual)
        return multiplier*abs(actual-grid),multiplier*register_error

    def constraints(trial):
        vector = trial[:-1]
        state = swap_state(vector,grid)
        face = vector[0]+state['lateral']
        limits = [trial[-1]-errors(state)[0],39.8-state['forward'],reverse_goal-state['reverse'],
                  45-state['input_angle'],3.1-abs(face-pad_x),state['lever']-30,state['along']-5]
        return np.asarray(limits)[:,::10].flatten()

    refined = minimize(lambda trial:trial[-1],np.r_[best.x,60.],method='SLSQP',
                       bounds=list(zip(*bounds))+[(0,100)],constraints=dict(type='ineq',fun=constraints),
                       options=dict(ftol=1e-8,maxiter=300))
    assert refined.success and min(constraints(refined.x))>-.00001
    vector = refined.x[:-1]
    state = swap_state(vector,grid)
    np.testing.assert_allclose(np.gradient(state['turn'],grid,edge_order=2),state['velocity'],atol=1e-7)
    blur,register = errors(state)
    parked = swap_state(vector,np.linspace(0,end,1450))
    action = spring_action(parked['turn'],base,moving)
    loads = {str(mu):load_bounds(action,parked,mu) for mu in frictions}
    return dict(starts=len(starts),pivot=vector[:2].tolist(),pickup=vector[2:4].tolist(),
                pin=vector[4:6].tolist(),normal_rad=vector[-1],friction=loads,
                peak_push_angle_deg=max(state['forward']),peak_return_angle_deg=max(state['reverse']),
                peak_nominal_blur_um=max(blur),with_register_and_lens_fit_um=max(blur+register))


def sweep(params, extension):
    axis,tip,angle,reach,depth,offset,zero = params
    lift = extension+offset
    rotation = position(axis,tip,angle,reach,depth,lift)
    normal = np.exp(1j*(angle+phase(axis,reach,lift)))
    center = mirror+(tip-mirror)*np.exp(1j*rotation)
    point = center+radius*normal
    lateral = np.sqrt(reach**2-(lift-axis.imag)**2)
    return contact_state(axis,rotation,normal,center,point,reach,lateral,lift-axis.imag)


def contact_state(axis,rotation,normal,center,point,reach,lateral,rise):
    arm = cross(point-mirror,normal)
    rocker = cross(point-axis,normal)
    assert arm.min()>0 and rocker.min()>0 and lateral.min()>0
    speed = rocker/arm/lateral
    slip = projection(-1j*normal,1j*(point-mirror)*speed-1j*(point-axis)/lateral)
    return dict(turn=rotation,normal=normal,contact=point,slip=slip,velocity=speed,lever=arm,along=rocker,
                forward=angle_deg(arm,abs(point-mirror)),pin_center=angle_deg(arm,abs(center-mirror)),
                reverse=angle_deg(rocker,abs(point-axis)),input_angle=angle_deg(lateral,reach),
                side=rise+radius,lateral=lateral,pivot=axis)


def factors(state, coefficient, sign):
    journal = .10*drive.shaft/2
    direction = state['normal']*(1-sign*coefficient*np.sign(state['slip'])*1j)
    point = state['contact']
    lever = cross(point-mirror,direction)+sign*journal*abs(direction)
    effective = cross(point-state['pivot'],direction)-sign*journal*abs(direction)
    length = state['lateral']+sign*(coefficient*abs(state['side'])+journal*np.hypot(1,coefficient))
    assert np.min(lever)>0 and np.min(length)>0
    return lever,effective,length


def spring_action(turn, base, moving):
    eye = (moving-mirror)*np.exp(1j*turn)
    axis = base-mirror-eye
    span = abs(axis)+drive.roller_pin
    tension = spring.initial+spring.rate*(span-spring.free)
    torque = tension*cross(eye,axis)/abs(axis)
    return torque,tension,span


def forces(action, factors_at_load, sign):
    torque,tension,span = action
    lever,effective,length = factors_at_load
    journal = .10*drive.shaft/2
    load_scale = 1-sign*.05
    drag = drive.friction_Nmm+1.10+journal*load_scale*tension
    reaction = (load_scale*torque-sign*drag)/lever
    return reaction,(reaction*effective-sign*.50)/length


def load_bounds(action,state,coefficient):
    _,returned = forces(action,factors(state,coefficient,1),1)
    reaction,pushed = forces(action,factors(state,coefficient,-1),-1)
    return dict(return_N=returned.min(),push_N=pushed.max(),pin_N=reaction.max())


def post_offsets():
    for base_x,base_y,hook_x,hook_y in product((-.2,.2),repeat=4):
        yield complex(base_x,base_y),complex(hook_x,hook_y)


def select_spring(params):
    ends = sweep(params,np.array([0.,end]))
    returning = factors(ends,.40,1)
    pushing = factors(ends,.20,-1)
    choices = []
    for horizontal,vertical,hook_x,hook_y in product((56.5,57,57.5,58),(-10.75,-10.25,-9.75),
                                                      (67,68,69,70),(10.5,11,11.5,12)):
        base = complex(horizontal,vertical)
        moving = complex(hook_x,hook_y)
        actions = [spring_action(ends['turn'],base+fixed,moving+mobile) for fixed,mobile in post_offsets()]
        if any(1.05*force.max()>=spring.max_load or span.max()>spring.max_length for _,force,span in actions):
            continue
        minimum = min(forces(action,returning,1)[1].min() for action in actions)
        peak = max(forces(action,pushing,-1)[1].max() for action in actions)
        if minimum>=.010:
            choices.append((peak,base,moving))
    _,base,moving = min(choices,key=lambda entry:entry[0])
    return base,moving,len(choices)


def return_limit(params,base,moving,extension):
    state = sweep(params,np.array([extension]))
    actions = [spring_action(state['turn'],base+fixed,moving+mobile) for fixed,mobile in post_offsets()]
    def margin(coefficient):
        resistance = factors(state,coefficient,1)
        return min(forces(action,resistance,1)[1].min() for action in actions)
    return dict(extension_mm=extension,minimum_N={str(mu):margin(mu) for mu in (*frictions,.50)},
                zero_return_mu=brentq(margin,.40,.65))


def qualify(params, base, moving, tests, step, scatter=False):
    result = {str(mu):dict(return_N=np.inf,push_N=0.,pin_N=0.) for mu in tests}
    limits = dict(forward=0.,reverse=0.,pin_center=0.,input_angle=0.,low=np.inf,high=0.,
                  spring_min=np.inf,spring_max=0.,spring_peak_N=0.)
    for first in range(0,len(params[0]),64):
        sample = tuple(values[first:first+64] for values in params)
        state = sweep(sample,np.linspace(0,end,step))
        for name in ('forward','reverse','pin_center','input_angle'):
            limits[name] = max(limits[name],state[name].max())
        limits['low'] = min(limits['low'],state['along'].min())
        limits['high'] = max(limits['high'],state['along'].max())
        offsets = post_offsets() if scatter else [(0,0)]
        actions = [spring_action(state['turn'],base+fixed,moving+mobile) for fixed,mobile in offsets]
        limits['spring_min'] = min(limits['spring_min'],min(span.min() for _,_,span in actions))
        limits['spring_max'] = max(limits['spring_max'],max(span.max() for _,_,span in actions))
        limits['spring_peak_N'] = max(limits['spring_peak_N'],1.05*max(force.max() for _,force,_ in actions))
        assert state['slip'].max()<0
        for coeff in tests:
            data = result[str(coeff)]
            returning = factors(state,coeff,1)
            pushing = factors(state,coeff,-1)
            for action in actions:
                reaction,load = forces(action,returning,1)
                data['return_N'] = min(data['return_N'],load.min())
                reaction,load = forces(action,pushing,-1)
                data['push_N'] = max(data['push_N'],load.max())
                data['pin_N'] = max(data['pin_N'],reaction.max())
    return dict(bounds=limits,friction=result)


def study():
    geometry = mirror_pin()
    axis,tip,slope,reach,level = geometry
    params,fit = setup(geometry,True,pickup,pad_x,pad_width)
    focus_limits(params,fit)
    nominal = tuple(array[-1:] for array in params)
    base,moving,count = select_spring(params)
    data = qualify(params,base,moving,frictions,1450,True)
    direct = sweep(nominal,grid)
    np.testing.assert_allclose(np.gradient(direct['turn'][0],grid,edge_order=2),direct['velocity'][0],atol=1e-7)
    station = ['forward','reverse','input_angle','pin_center','lever']
    rows = {key:direct[key][0,::700].tolist() for key in station}
    limits = data['bounds']
    assert limits['forward']<40 and face_stations[0]<limits['low']<limits['high']<face_stations[1]
    assert fit['outside_shim_range']==0 and fit['pickup_margin_park_mm']>0
    assert fit['peak_blur_um_by_total_normal_um']['15']<1000*lens.blur_limit
    assert limits['spring_min']>spring.free and limits['spring_max']<spring.max_length
    assert limits['spring_peak_N']<spring.max_load
    assert min(row['return_N'] for row in data['friction'].values())>=.010
    at_close = return_limit(params,base,moving,travel)
    at_park = return_limit(params,base,moving,end)
    np.testing.assert_allclose(at_park['minimum_N']['0.4'],data['friction']['0.4']['return_N'])
    previous,_ = setup(longer(62),True)
    previous = tuple(array[-1:] for array in previous)
    old_posts = mirror+fixed_eye,mirror+cam_hook
    actual = image_extension(direct['turn'][0])
    blur = 1000*lens.pupil_f4_diameter*abs(actual-grid)/(lens.pupil_at_infinity+actual)
    return dict(status='Comparison only. No manufacturing files.',pivot=xy(axis),pin=xy(tip),pickup=xy(pickup),
                slope_rad=slope,edge_normal_offset_mm=level+radius,edge_stations_mm=face_stations,
                pad_center_x=pad_x,pad_width=pad_width,span_mm=abs(tip-mirror),optical=fit,
                spring_tested=192,spring_accepted=count,fixed_post=xy(base),moving_post=xy(moving),
                close_return=at_close,park_return=at_park,
                peak_nominal_blur_um=max(blur),old_62=qualify(previous,*old_posts,frictions,1450),
                old_62_reverse_in_focus_deg=sweep(previous,grid)['reverse'].max(),
                previous_posts=qualify(nominal,*old_posts,frictions,1450),
                stations_0_7_14=rows,nominal=qualify(nominal,base,moving,frictions,1450),
                stress=data,swapped=swapped(base,moving))


if __name__=='__main__':
    directory.mkdir(exist_ok=True)
    (directory/'motion.json').write_text(json.dumps(study(),indent=2,allow_nan=False)+'\n')
