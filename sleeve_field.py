"""Screen the light path in the sleeve STEP files, outside the taking lens only."""
import csv
import itertools
import math

import vtk

from audit import read_parts
from mechanism import OUT, back, lens, lomo, travel


folder = OUT/"M65_sleeve"
samples = 257
signs = list(itertools.product((-1,1),repeat=2))


class Obstruction:
    def __init__(self,solid):
        self.locator = vtk.vtkStaticCellLocator()
        self.locator.SetDataSet(solid.Solids()[0].toVtkPolyData(.003,.07,True))
        self.locator.BuildLocator()
        self.result = [vtk.mutable(0.),[0.]*3,[0.]*3,vtk.mutable(0),vtk.mutable(0)]

    def hit(self,film,end):
        return self.locator.IntersectWithLine(film,end,1e-7,*self.result)


def trace(blocks,film,extension,stop):
    radius = lens.pupil_f4_diameter*2/stop
    limit = lens.register-lens.rear_projection+extension
    ratio = limit/(lens.pupil_at_infinity+extension)
    hits = dict.fromkeys(blocks,0)
    clear = 0
    for index in range(samples):
        angle = index*math.pi*(3-math.sqrt(5))
        offset = radius*math.sqrt(index/(samples-1))*ratio
        end = (film[0]*(1-ratio)+offset*math.cos(angle),limit,
               film[2]*(1-ratio)+offset*math.sin(angle))
        begin = tuple(start+(finish-start)*.001/limit for start,finish in zip(film,end))
        blocked = False
        for name,block in blocks.items():
            if block.hit(begin,end):
                hits[name] += 1
                blocked = True
        clear += not blocked
    return {"clear":clear,"samples":samples,**hits}


def survey(variant):
    parts = read_parts("M65_sleeve/"+variant+".step")
    if variant=="Toyo":
        frame,holder,box = back,"B_Toyo_frame","B_dark_chamber"
    else:
        frame,holder,box = lomo,"L_Graflok_case","L_short_chamber"
    layers = {"holder":holder,"chamber":box,"sleeve":"A_light_sleeve",
              "flange":"A_female_M65x1_envelope","spigot":"A_male_M65x1_envelope"}
    blocks = {key:Obstruction(parts[name]) for key,name in layers.items()}
    corner = (frame.frame_width/2-.05,frame.frame_height/2-.05)
    for index in range(15):
        extension = travel*index/14
        for stop,scale in ((4,0),(16,.9),(16,1)):
            for horizontal,vertical in signs if scale else [(0,0)]:
                film = (horizontal*scale*corner[0],0.,vertical*scale*corner[1])
                result = trace(blocks,film,extension,stop)
                if not scale:
                    assert result["clear"]==samples,(variant,extension,result)
                yield {"back":variant,"extension_mm":extension,"f_number":stop,
                       "x_mm":round(film[0],4),"z_mm":round(film[2],4),**result}


def main():
    rows = []
    for variant in ("Toyo","Lomo"):
        readings = list(survey(variant))
        blocked = [row for row in readings if not row["clear"]]
        print(variant,len(blocked),"fields with zero sampled rays;",min(row["clear"] for row in readings),
              "minimum clear of",samples)
        rows.extend(readings)
    with (folder/"field.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    main()
