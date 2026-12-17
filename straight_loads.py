"""Compare both drives with the same spring rating, connector and force conventions."""
import json
import numpy as np

from accuracy import tab_flex
from angle_study import factors, frictions, spring_action, sweep
from mechanism import CFG, OUT, cam_hook, drive, foot_hook, lens, mirror, motion, mount
from mounting import pickup as hardware, standard_pickup
from sheet_check import grid, image_extension, pickup
from straight_parts import Straight
from straight_track import folder, pad_width, pad_x, setup


def compliance(board,rod,fixture=standard_pickup):
    thickness = mount.strap-.05
    height = rod.BoundingBox().zmax-mount.strap/2
    leg = height-max(fixture.levels)+2
    inertia = (drive.tab_width-CFG.pickup.slot_width-.3)*thickness**3/12
    section = (CFG.pickup.rail_width-.2)*thickness
    _,bending,twist = tab_flex(board,1.,mount.plate-.05,0.,rail_height=height,fixture=fixture)
    upright = leg**3/(3*drive.steel_modulus*inertia)
    compression = (rod.BoundingBox().ylen+1)/(drive.steel_modulus*section)
    return bending+twist+upright+compression


def gravity(group,center):
    total = 0.
    for name,(solid,_) in group.items():
        density = {'C_rocker':2.70,'C_mirror_arm':2.70,'C_pin_slide':2.70,
                   'C_first_surface':2.50,'C_yaw_carrier':1.05}.get(name,7.85)
        centroid = solid.Center()
        radius = abs(complex(centroid.x,centroid.y)-center)
        total += density*9.81e-6*solid.Volume()*radius
    return total


def rolling(state):
    spin_in = -np.tan(state.phi)/drive.roller-state.rate
    spin_out = abs(state.tangent)/drive.roller-state.rate+state.slope
    loss = .05*(2*(state.rate+state.slope)+abs(spin_in)+abs(spin_out))
    drag = drive.friction_Nmm*state.slope+loss
    ideal = state.torque*state.slope
    return ideal+drag,ideal-drag


def sliding(state,base,hook,coefficient,weights=(0.,0.)):
    torque,tension,_ = spring_action(state['turn'],base,hook)
    drag = drive.friction_Nmm+.10*drive.shaft/2*tension+weights[0]
    def effort(sign):
        lever,effective,length = factors(state,coefficient,sign)
        normal = (torque-sign*drag)/lever
        return (normal*effective-sign*weights[1])/length
    return effort(-1)[0],effort(1)[0]


def summarize(forces,flex,velocity):
    push,returned = forces
    spread = flex*(push-returned)
    assert min(spread)>0
    target = motion(grid).theta
    angles = velocity*spread
    mismatch = image_extension(target+angles)
    equivalent = 1000*lens.pupil_f4_diameter*abs(mismatch-grid)/(lens.pupil_at_infinity+mismatch)
    return dict(peak_push_N=push.max(),minimum_return_N=returned.min(),peak_connector_flex_um=1000*flex*push.max(),
                connector_reversal_um=1000*spread.max(),full_split_blur_equivalent_um=equivalent.max())


def calculate():
    trial = Straight()
    original = hardware()
    board = original['A_pickup_plate'][0]
    old = compliance(board,original['A_pushrod'][0])
    new = compliance(board,trial.strip)
    params,_ = setup(trial.geometry,True,pickup,pad_x,pad_width)
    direct = sweep(tuple(array[-1:] for array in params),grid)
    weights = gravity(trial.long,mirror),gravity(trial.short,trial.pivot)
    state = motion(grid)
    curve = summarize(rolling(state),old,state.slope)
    control = sliding(direct,mirror+foot_hook,mirror+cam_hook,.2)
    torque = spring_action(direct['turn'],trial.base,trial.hook)[0]
    plain = {}
    for coeff in frictions:
        loads = sliding(direct,trial.base,trial.hook,coeff)
        entry = summarize(loads,new,direct['velocity'][0])
        adverse = sliding(direct,trial.base,trial.hook,coeff,weights)
        entry.update(adverse_gravity_push_N=adverse[0].max(),adverse_gravity_return_N=adverse[1].min())
        plain[str(coeff)] = entry
    prior = json.loads((OUT/'checks'/'accuracy.json').read_text())
    assert curve['minimum_return_N']>prior['loads']['return_with_extra_0.05_Nmm_N']
    return dict(status='Connector contribution only; nominal springs and gravity-neutral reversal.',
                compliance_mm_per_N=dict(curved=old,straight=new),straight_gravity_Nmm=weights,
                curved=curve,straight=plain,original_post_control_02=summarize(control,new,direct['velocity'][0]),
                torque_infinity_Nmm=dict(curved=state.torque[0],straight=torque[0,0]))


if __name__=='__main__':
    (folder/'loads.json').write_text(json.dumps(calculate(),indent=2,allow_nan=False)+'\n')
