import argparse
import csv
import math
import subprocess
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from vtk.util.numpy_support import vtk_to_numpy

from audit import read_parts
from linkage import group
from handle import outlet
from mechanism import CFG, OUT, back, head_shift, lomo, mirror, motion, pivot, travel
from direct import eye_tail, geometry, spring_eyes, tail
from render import aim, capture_frame, stage

FPS = 24
VIEW = (1216,900)
CHAPTERS = [
    (7,"Field camera","4 × 5    /    65 mm f4","20° drop-in release","M6 through-bolt"),
    (6,"Split mount","Exploded assembly","4 × M3   /   lens flange","4 × M4   /   chamber"),
    (6,"Front cell","Ø37 negative","Compliant gasket","Four M2 screws"),
    (4,"Coupling","Push-only pickup","Infinity pushes in","Spring follows out"),
    (8,"Focus track","Sliding pin cam","Lens extension","Mirror rotation"),
    (7,"Sheet film","Double dark slide","Lift  /  slide  /  seat","Pull slide to the left"),
    (6,"Instax Wide","Swap the chamber","19.4 mm shorter","Same lens register"),
    (7,"Side entry","Upper strip rides in slot","Seat rib, fit lower strip","Four M3 × 6 screws"),
    (4,"LomoGraflok","Instax Wide back","99 × 62 mm gate","Exit facing down")]
TOTAL = sum(item[0] for item in CHAPTERS)


@lru_cache(None)
def font(size,bold=False):
    avenir = Path("/System/Library/Fonts/Avenir Next.ttc")
    if avenir.exists():
        return ImageFont.truetype(str(avenir),size,index=2 if bold else 5)
    return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",size)


def layout(view,index,elapsed,ext):
    image = Image.new("RGB",(1600,900),"#182E3E")
    image.paste(view,(384,0))
    pen = ImageDraw.Draw(image)
    gold,white,soft = "#ECBE75","#FCF9F1","#BCD1DC"
    def label(height,content,size,color=white,bold=False):
        pen.text((38,height),content,font=font(size,bold),fill=color)
    label(48,"TOYO   /   65",31,white,True)
    label(98,"R A N G E F I N D E R",15,soft)
    pen.line((38,155,345,155),fill="#40596A",width=2)
    duration,title,caption,first,second = CHAPTERS[index]
    label(297,f"{index+1:02}   /   {len(CHAPTERS):02}",22,gold,True)
    label(345,title,42,white,True)
    label(414,caption,24,soft)
    pen.line((38,495,91,495),fill=gold,width=4)
    if index in [3,4]:
        label(538,f"{ext:05.2f} mm",34,white,True)
        label(587,"Lens extension",20,soft)
        label(649,f"{math.degrees(motion(ext).theta):05.2f}°",34,white,True)
        label(698,"Mirror rotation",20,soft)
    else:
        label(551,first,23)
        label(595,second,23)
    label(809,"NOMINAL   /   CAD MODEL",16,soft,True)
    pen.rectangle((38,852,345,856),fill="#40596A")
    pen.rectangle((38,852,38+307*elapsed/TOTAL,856),fill=gold)
    return image


def ease(value,start,end):
    phase = max(0,min(1,(value-start)/(end-start)))
    return phase**2*(3-2*phase)


def shot(actors,display,index,phase,ext):
    spread = ease(phase,.03,.42)-ease(phase,.64,.99)
    focus = motion(ext)
    opening = 1-ease(phase,.41,.54)
    lift = back.frame_lift*opening
    load = 1-ease(phase,.04,.41)
    draw = ease(phase,.56,.76)-ease(phase,.8,.99)
    entry = 1-ease(phase,.07,.45)
    held = 1-ease(phase,.45,.54)
    for name,actor in actors.items():
        visible = not name.startswith("L_")
        shift = np.zeros(3)
        origin = np.zeros(3)
        angle = 0
        scale = 1
        if index==0 and name=="D_release_button":
            shift[:] = np.array(outlet)*CFG.grip.release.stroke*(ease(phase,.65,.7)-ease(phase,.74,.79))
        elif index==1:
            if name in ("D_release_loop","A_shutter_release_plug"):
                visible = spread<.001
            if name.startswith("A_outer_screw"):
                shift[1] = 150
            elif name.startswith("A_M3_screw"):
                shift[1] = 122
            elif name.startswith("A_M3_nut"):
                shift[1] = -39
            elif name=="A_light_sleeve":
                shift[1] = -20
            elif name=="A_female_M65x1_envelope":
                shift[1] = 52
            elif name.startswith("A_"):
                shift[1] = 92
            elif name.startswith("B_"):
                shift[1] = -71 if name.startswith(("B_dark","B_rail","B_flange")) else -125
            elif name.startswith("D_"):
                shift[1] = 25
                if name in ("D_upper_washer","D_grip_bolt"):
                    shift[2] = 50 if name=="D_grip_bolt" else 26
                if name in ("D_lower_washer","D_standoff","D_locknut"):
                    shift[2] = {"D_lower_washer":-14,"D_standoff":-24,"D_locknut":-35}[name]
                if name in ("D_release_barrel","D_release_lock","D_release_button"):
                    shift -= np.array(outlet)*38
            elif not name.startswith(("C_saddle","C_fork_screw")):
                shift[2] = 80
            shift *= spread
        elif index==2:
            visible = name.startswith("C_") and not name.startswith(("C_saddle","C_fork_screw"))
            for prefix,distance,start,end in [("C_L6008",21,.08,.34),("C_main_gasket",38,.22,.54),
                                               ("C_bezel_screw",74,.55,.95)]:
                if name.startswith(prefix):
                    shift[1] = distance*(1-ease(phase,start,end))
            if name=="C_bezel":
                shift[1] = 56*(1-ease(phase,.38,.78))
        elif index in [3,4]:
            moving = group(name)
            visible = moving in ("rocker","mirror") or name.startswith(("C_spindle","C_park","C_fulcrum",
                      "C_pivot","C_mirror","C_bridge_spacer_0","C_bridge_screw_0","C_extension","A_pushrod"))
            if index==3:
                visible |= moving=="linear" or name.startswith(("A_female","A_male","C_cube","C_NMN","C_L11191","C_L6008"))
                if name=="A_shutter_release_plug":
                    visible = False
            if moving=="linear":
                shift[1] = ext
            if moving in ("rocker","mirror"):
                center = head_shift+(pivot if moving=="rocker" else mirror)
                origin = (center.real,center.imag,0)
                angle = geometry.path(ext).turn if moving=="rocker" else focus.theta
            if name=="C_spindle":
                origin = ((head_shift+mirror).real,(head_shift+mirror).imag,0)
                angle = focus.theta
        elif index==5:
            if name.startswith("B_Toyo_"):
                shift[0] = -172*load-(157*draw if name.startswith("B_Toyo_A_slide") else 0)
                shift[1] = -(back.frame_lift+back.rib_height)/2*opening
            elif name.startswith(("B_pressure","B_pull","B_pad")):
                shift[1] = -lift
            elif name.startswith("B_spring"):
                origin = (0,back.film_depth-back.holder_thickness-4-back.spring_length,0)
                scale = 1-lift/back.spring_length
        elif index==6:
            if name in ("A_shutter_release_plug","D_release_loop"):
                visible = False
            if name.startswith("B_"):
                visible = phase<.49
                shift[1] = -133*ease(phase,.12,.42)
                shift[2] = -260*ease(phase,.26,.49)
            elif name.startswith("L_"):
                visible = phase>=.49 and not name.startswith(("L_Graflok_","L_lip_screw_","L_keeper_"))
                shift[1] = -133*(1-ease(phase,.58,.88))
                shift[2] = -260*(1-ease(phase,.49,.72))
            elif name.startswith("A_outer_screw"):
                shift[1] = 96*(ease(phase,0,.12)-ease(phase,.88,1))
        elif index==7:
            visible = not name.startswith("B_")
            if name.startswith("L_Graflok_") or name=="L_keeper_-1":
                shift[0] = -(lomo.width/2-back.left_edge+5)*entry
                shift[1] = -lomo.loading_lift*held
            elif name=="L_keeper_1":
                visible = phase>=.54
                shift[2] = -48*(1-ease(phase,.54,.74))
            elif name.startswith("L_lip_screw_"):
                visible = phase>=.74
                shift[1] = -35*(1-ease(phase,.74,.93))
        elif index==8:
            visible = not name.startswith("B_")
        actor.SetVisibility(bool(visible))
        if visible:
            actor.SetOrigin(*origin)
            actor.SetScale(1,scale,1)
            actor.SetOrientation(0,0,math.degrees(angle))
            actor.SetPosition(*shift)
    if index==0:
        swing = .57+math.tau*(.25*phase+.75*ease(phase,0,1))
        detail = ease(phase,.5,.625)-ease(phase,.79,.96)
        target = (36+58*detail,55+30*detail,20+25*detail)
        aim(display,(math.sin(swing),math.cos(swing),.34+.12*math.sin(swing)),target,323-210*detail)
    elif index==1:
        aim(display,(1,.66-.34*phase,.52),(26,24,26+35*spread),262+181*spread)
    elif index==2:
        aim(display,(-1,.72+.58*phase,.45),(-60,30-25*ease(phase,.23,.87),91),110-24*phase)
    elif index==3:
        aim(display,(-1,.52,.41),(5,38,32),211)
    elif index==4:
        reveal = ease(phase,.08,.34)
        aim(display,(.03,-.22,1),(10+34*reveal,-9,78),18+77*reveal)
    elif index==5:
        aim(display,(-.22,-1,.41),(7-85*load-77*draw,25,12),260+110*load+90*draw)
    elif index==6:
        aim(display,(-1,-.29,.21),(0,27-39*spread,11-45*spread),260+92*spread)
    elif index==7:
        detail = ease(phase,.38,.62)
        aim(display,(-.25,-1,.24-.66*detail),(4-90*entry,14,9-37*detail),250+95*entry-32*detail)
    else:
        swing = -1.85+2.38*ease(phase,-.09,1.09)
        aim(display,(math.sin(swing),math.cos(swing),.35),(36,55,20),323)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--proof",action="store_true")
    args = parser.parse_args()
    assembled = read_parts("Toyo.step")
    assembled.update({name:shape for name,shape in read_parts("Lomo_chamber.step").items() if name.startswith("L_")})
    with (OUT/"parts.csv").open() as stream:
        palette = {row["name"]:row["finish"] for row in csv.DictReader(stream)}
    parts = {name:(shape,None,palette[name]) for name,shape in assembled.items()}
    actors,display,window = stage(parts,VIEW,True)
    wire = actors["C_extension_return"].GetMapper().GetInput().GetPoints()
    vertices = vtk_to_numpy(wire.GetData())
    foot,tip = spring_eyes(0)
    offsets = vertices[:,0]+1j*vertices[:,1]-(head_shift+foot)
    fractions = np.clip(((offsets/(tip-foot)).real*abs(tip-foot)-eye_tail)/(abs(tip-foot)-eye_tail-tail),0,1)
    if args.proof:
        sheet = Image.new("RGB",(1200,math.ceil(len(CHAPTERS)/2)*338))
    else:
        encoder = subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                    "-s","1600x900","-r",str(FPS),"-i","-","-c:v","libx264","-threads","6","-preset","fast",
                    "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(OUT/"toyo65.mp4")],stdin=subprocess.PIPE)
    elapsed = 0
    for index,(duration,title,*rest) in enumerate(CHAPTERS):
        print(title,flush=True)
        times = [[.12,.5,.12,.57,.55,.18,.28,.21,.87][index]] if args.proof else np.linspace(0,1,duration*FPS)
        for phase in times:
            ext = travel*(ease(phase,.14 if index==4 else .05,.53)-ease(phase,.61,.99))
            if index in (3,4,5):
                first,last = spring_eyes(motion(ext).theta if index!=5 else 0)
                rotation = np.exp(1j*np.angle((last-first)/(tip-foot)))
                stretch = last-first-rotation*(tip-foot)
                position = head_shift+first+offsets*rotation+fractions*stretch
                vertices[:,0],vertices[:,1] = position.real,position.imag
                wire.Modified()
            shot(actors,display,index,phase,ext)
            frame = layout(capture_frame(window,VIEW),index,elapsed+duration*phase,ext)
            if args.proof:
                sheet.paste(frame.resize((600,338),Image.Resampling.LANCZOS),(index%2*600,index//2*338))
            else:
                encoder.stdin.write(frame.tobytes())
        elapsed += duration
    window.Finalize()
    if args.proof:
        sheet.save("/tmp/toyo65-proof.png")
    else:
        encoder.stdin.close()
        assert encoder.wait()==0


if __name__=="__main__":
    main()
