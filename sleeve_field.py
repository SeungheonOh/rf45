"""Screen the light path in the sleeve STEP files, outside the taking lens only."""
import csv
import itertools
import math

import cadquery as cq
import vtk
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas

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


def survey(variant,directory=folder):
    parts = read_parts(directory/(variant+".step"))
    if variant=="Toyo":
        frame,holder,box = back,"B_Toyo_frame","B_dark_chamber"
    else:
        frame,holder,box = lomo,"L_Graflok_case","L_short_chamber"
    layers = {"holder":holder,"chamber":box,"sleeve":"A_light_sleeve",
              "flange":"A_female_M65x1_envelope","spigot":"A_male_M65x1_envelope"}
    layers.update({name:name for name in parts if name.startswith("A_M3_")})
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


def section(rows,directory=folder):
    page = Canvas(str(directory/"field.pdf"),pagesize=A4,invariant=True)
    page.setTitle("TOYO / 65   |   Corner clearance")
    dark,red,teal = "#193548","#B12735","#007B76"
    def label(left,top,text,size=10,color=dark,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(text,face,size)<A4[0]-30,text
        page.setFont(face,size)
        page.setFillColor(HexColor(color))
        page.drawString(left,A4[1]-top,text)

    title = "Ø82 SLEEVE" if directory==folder else "SPLIT PATTERNS"
    if directory.name=="M65_nuts":
        title = "FLARED SLEEVE + M3"
    label(42,39,f"TOYO   /   65      +      {title}     /     FIT STUDY",10,dark,True)
    label(42,70,"Where the Toyo corner loses light",22,dark,True)
    label(42,92,"Diagonal section through the +X, +Z corner. Film at left. Both f/16 bundles aim at the same film point.")
    label(42,109,"Dashed centre lines continue through obstructions to show which parts would still clip the beam.")
    parts = read_parts(directory/"Toyo.step")
    corner = (back.frame_width/2-.05,back.frame_height/2-.05)
    radius = math.hypot(*corner)
    angle = math.degrees(math.atan2(corner[1],corner[0]))
    def project(station,height):
        return (96+6.4*station, A4[1]-132-6.4*(82-height))
    page.saveState()
    window = page.beginPath()
    window.rect(42,A4[1]-578,510,452)
    page.clipPath(window,stroke=0)
    page.setFillColor(HexColor("#EFF4F6"))
    page.drawPath(window,fill=1,stroke=0)
    fills = {"B_dark_chamber":"#ECD4A9","A_light_sleeve":"#F1974C",
             "A_male_M65x1_envelope":"#385268","A_female_M65x1_envelope":"#B4C5D0",
             "C_saddle":"#B4C5D0","D_upper_arm":"#B4C5D0"}
    for name,fill in fills.items():
        solid = parts[name].Solids()[0].rotate((0,0,0),(0,1,0),angle)
        wires = cq.Workplane("XY").newObject([solid]).section(.001).wires().vals()
        if not wires:
            continue
        outline = page.beginPath()
        for wire in wires:
            for index,vertex in enumerate(wire.sample(.005)[0]):
                trace_point = outline.lineTo if index else outline.moveTo
                trace_point(*project(vertex.y,vertex.x))
            outline.close()
        page.setStrokeColor(HexColor(dark))
        page.setFillColor(HexColor(fill))
        page.setLineWidth(.6)
        page.drawPath(outline,stroke=1,fill=1,fillMode=0)
    origin = project(0,radius)
    for extension,color in ((0,teal),(travel,red)):
        end = lens.register-lens.rear_projection+extension
        ratio = end/(lens.pupil_at_infinity+extension)
        centre = radius*(1-ratio)
        for side in (-1,0,1):
            point = project(end,centre+side*ratio*lens.pupil_f4_diameter/8)
            page.setStrokeColor(HexColor(color))
            page.setLineWidth(.9 if side else 1.6)
            page.setDash([] if side else [4,3])
            page.line(*origin,*point)
    page.setFillColor(HexColor(dark))
    page.circle(*origin,3,stroke=0,fill=1)
    page.restoreState()
    label(55,152,"FILM",9,dark,True)
    label(338,151,"CHAMBER",9,dark,True)
    label(338,167,"Ivory: printed wall and insert supports",9)
    label(338,181,"Orange: separate sleeve",9)
    label(338,195,"Slate: fixed helicoid",9)
    label(57,535,"Infinity",12,teal,True)
    label(57,551,"+14 mm extension",12,red,True)
    label(417,561,"LENS SIDE",9,dark,True)
    label(42,608,"Unblocked pupil samples per corner   /   out of 257",14,dark,True)
    for index,heading in enumerate(("Extension","0 mm","3 mm","5 mm","6 mm","7 mm","10 mm","14 mm")):
        left = 42+index*63
        label(left,634,heading,9,dark,True)
        if index:
            station = float(heading.split()[0])
            for variant,level,frame in (("Toyo",655,back),("Lomo",675,lomo)):
                values = [row["clear"] for row in rows if row["back"]==variant and row["extension_mm"]==station
                          and abs(row["x_mm"])>frame.frame_width*.48]
                assert len(values)==4
                span = str(min(values)) if min(values)==max(values) else f"{min(values)}-{max(values)}"
                label(left,level,span,10,red if not max(values) else dark,not max(values))
        else:
            label(left,655,"Toyo",10,dark,True)
            label(left,675,"Lomo",10,dark,True)
    label(42,705,"Each point is 0.05 mm inside both gate edges. Counts span all four corners; they are not exposure values.",9)
    if directory.name=="M65_nuts":
        label(42,720,"The sleeve clips the near corners. M3 hardware off this section is included in the pupil counts.",9)
    else:
        label(42,720,"The chamber and sleeve each block all sampled Toyo corner rays at full travel. The fixed bore clips some too.",9)
    label(42,735,"The f/4 centre clears on both backs at every tested position. This does not predict full-field sharpness.",9)
    label(42,764,"Estimate only. Check actual corner illumination at both stops before cutting any parts.",11,red,True)
    label(42,787,"Source: Nikon Large Format Lenses, SW 65 mm f/4 drawing, p. 8. Exit pupil scaled to Ø4.15 at f/16.",9)
    label(42,802,"No internal glass model, pupil aberration, film curvature or scattering. Section not a manufacturing drawing.",9)
    page.save()


def main(directory=folder):
    rows = []
    for variant in ("Toyo","Lomo"):
        readings = list(survey(variant,directory))
        blocked = [row for row in readings if not row["clear"]]
        print(variant,len(blocked),"fields with zero sampled rays;",min(row["clear"] for row in readings),
              "minimum clear of",samples)
        rows.extend(readings)
    section(rows,directory)
    with (directory/"field.csv").open("w",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__=="__main__":
    main()
