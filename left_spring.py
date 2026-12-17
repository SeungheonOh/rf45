"""Left-side spring hooked directly into the curved cam and service cover."""
import json

import numpy as np

from build import assembly
from fabricate import single_step
from hook_arm import DirectTrial
from mechanism import mirror, pivot, travel
from pin_accuracy import recover
from pin_cam import folder
from pin_parts import clearances, shell
from render import render
from straight_loads import gravity as weight_moment

directory = folder/'left_spring'
cover_hole = 38-11.50j
cam_hole = 14.25+6.25j


def model():
    return DirectTrial((cover_hole,cam_hole))


def underside(trial,extension,name):
    parts = trial.pose(extension)
    hook = mirror+(trial.hook-mirror)*np.exp(1j*trial.rotation(extension)[1])
    parts['C_trial_spring'] = trial.spring_model(trial.base,hook,True),'study','spring'
    visible = {key:value for key,value in parts.items()
               if not key.startswith(('C_trial_cover','C_lower','C_shell_clamp','C_fork_screw'))}
    render(visible,directory/name,(0,-.43,-1),(34,1,76),54,(2048,896))


def top_view(trial):
    parts = trial.pose(0)
    parts['C_trial_spring'] = trial.spring_model(trial.base,trial.hook,True),'study','spring'
    visible = {key:value for key,value in parts.items()
               if not key.startswith(('C_trial_bridge','C_upper','C_shell_clamp'))}
    render(visible,directory/'arm.png',(0,-.42,1),(32,4,77),39,(2160,756))
    render({'arm':parts['C_mirror_arm']},directory/'profile.png',(0,-.40,1),(30,3.3,78),
           23,(1980,414))


def export():
    directory.mkdir(exist_ok=True)
    trial,section = model(),shell()
    parts = trial.pose(0)
    parts['C_section'] = section,'study','body'
    assembly(parts,'checks/pin_cam/left_spring/curved_pin_trial')
    for name,key in [('cam_2mm','C_mirror_arm'),('cover','C_trial_cover')]:
        single_step(name,parts[key][0],directory)
    underside(trial,0,'infinity.png')
    underside(trial,travel,'close.png')
    top_view(trial)
    result = dict(step=recover(directory),gravity_Nmm=[weight_moment(trial.long,mirror),
                                                       weight_moment(trial.short,pivot)])
    result.update(clearances(trial,section))
    (directory/'clearance.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    export()
