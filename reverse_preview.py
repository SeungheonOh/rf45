"""Same-scale top view of both working linkages with covers and bridge removed."""
import math
import subprocess
import sys
from functools import partial

import numpy as np
from PIL import Image, ImageDraw

from animate import ease, font
from audit import read_parts
from body import block
from build import group
from mechanism import OUT, head_shift, mirror, motion, pivot, travel
from render import aim, capture_frame, stage
from reverse_drive import back_lane, crossed, folder, front, pivot as new_pivot, rear, stroke
import relay


view = (1280,450)


def exposed(path):
    parts = read_parts(path)
    selected = {}
    for name,solid in parts.items():
        if name in ("A_trial_pickup","A_pushrod"):
            selected["A_pushrod"] = solid.intersect(block(-50,80,-24,17,68,74)),None,"metal"
        elif name=="C_reverser":
            selected[name] = solid,None,"mirror"
        elif name.startswith(("C_transfer","C_relay_axle")):
            selected[name] = solid,None,"metal"
        elif group(name)=="rocker":
            selected[name] = solid,None,"arm" if name=="C_rocker" else "hardware"
        elif group(name)=="mirror":
            selected[name] = solid,None,{"C_profile_cam":"cam","C_first_surface":"mirror"}.get(name,"sleeve")
        elif name in ("C_park_stop","C_fulcrum","C_spindle","C_flush_service_cover"):
            selected[name] = solid,None,"body" if name=="C_flush_service_cover" else "metal"
    actors,display,window = stage(selected,view,True)
    if "C_reverser" in actors:
        actors["C_reverser"].GetProperty().SetOpacity(.56)
    aim(display,(0,-.4,1),(33,-6,76),53)
    return actors,window,display


def move(scene,solution,fulcrum,extension):
    actors,window,display = scene
    state = solution(extension)
    for name,actor in actors.items():
        moving = relay.group(name) if solution is relay.stroke else group(name)
        if moving=="linear":
            actor.SetPosition(0,extension,0)
        elif moving in ("rocker","mirror","relay"):
            origin = head_shift+{"rocker":fulcrum,"mirror":mirror,"relay":relay.relay}[moving]
            angle = state.theta if moving=="mirror" else state.beta if moving=="relay" else state.phi-solution(0).phi
            actor.SetOrigin(origin.real,origin.imag,0)
            actor.SetOrientation(0,0,math.degrees(angle))
    display.ResetCameraClippingRange()
    return capture_frame(window,view)


def main():
    sketch = "--relay" in sys.argv
    destination = relay.folder if sketch else folder
    baseline = "RF_rear" if front else "RF_reverse" if rear else "M65_nuts"
    if sketch:
        assert front,"Use --front --relay to compare the two front-pivot layouts"
        baseline = "RF_front"
    old,new = exposed(OUT/baseline/"Toyo.step"),exposed(destination/"Toyo.step")
    before = (old,partial(stroke,geometry=crossed),crossed[0],"Crossed") if rear else (old,motion,pivot,"Original")
    after = (new,stroke,new_pivot,"Rear cam" if rear else "Reversed")
    if front:
        before = (old,partial(stroke,geometry=back_lane),back_lane[0],"Rear pivot")
        after = (new,stroke,new_pivot,"Front pivot")
    if sketch:
        before = (old,stroke,new_pivot,"Two arms")
        after = (new,relay.stroke,relay.pivot,"Three arms")
    encoder = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
            "-s","1600x900","-r","24","-i","-","-c:v","libx264","-threads","4","-crf","17",
            "-pix_fmt","yuv420p","-movflags","+faststart",str(destination/"compare.mp4")],stdin=subprocess.PIPE)
    for frame,phase in enumerate(np.linspace(0,1,240)):
        extension = travel*(ease(phase,.06,.48)-ease(phase,.57,.97))
        canvas = Image.new("RGB",(1600,900),"#192F3F")
        pen = ImageDraw.Draw(canvas)
        for row,(scene,model,center,title) in enumerate([before,after]):
            offset = 450*row
            state = model(extension)
            canvas.paste(move(scene,model,center,extension),(320,offset))
            def label(level,text,size,color="#F4F4EC",bold=False):
                pen.text((32,level+offset),text,font=font(size,bold),fill=color)
            label(31,"TOYO   /   65      0"+str(row+1),17,"#B7CDDC",True)
            label(73,title,38,bold=True)
            label(146,f"{extension:05.2f} mm   /   {np.degrees(state.theta):05.2f}°",24)
            label(182,"Lens travel   /   Mirror turn",17,"#B7CDDC")
            if sketch:
                label(235,"Direct drive" if row==0 else "Reversing lever",24)
                label(270,"Contact left of pivot" if row==0 else "Teal   /   intermediate link",17,"#B7CDDC")
            else:
                label(235,f"X  {state.pickup.real+head_shift.real:+.2f} mm",25)
                label(270,"Input roller",17,"#B7CDDC")
            metric = f"{np.degrees(state.pressure):05.2f}°" if rear else f"{state.arm:05.2f} mm"
            caption = "Pressure angle" if rear else "Effective cam arm"
            if sketch:
                metric = f"{state.arm:05.2f} mm"
                caption = "Effective mirror arm"
            elif front:
                tangent = state.tangent*np.exp(-1j*state.theta)
                metric = f"{np.degrees(np.arcsin(abs(tangent.imag)/abs(tangent))):05.2f}°"
                caption = "Face slope   /   cam frame"
            label(324,metric,30,"#F4C079",True)
            label(365,caption,17,"#B7CDDC")
            pen.rectangle((32,offset+415,287,offset+419),fill="#476074")
            pen.rectangle((32,offset+415,32+255*extension/travel,offset+419),fill="#F4C079")
        pen.line((0,449,1600,449),fill="#648296",width=2)
        if frame==0:
            canvas.save(destination/"compare.png")
        if rear and frame==120:
            canvas.save(destination/"compare_near.png")
        if sketch and frame==65:
            canvas.save(destination/"compare_mid.png")
        encoder.stdin.write(canvas.tobytes())
    encoder.stdin.close()
    assert encoder.wait()==0
    for _,window,_ in (old,new):
        window.Finalize()


if __name__=="__main__":
    main()
