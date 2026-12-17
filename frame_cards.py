"""Matched optical artwork, card blanks and calibration sheet for the bright finder."""
import csv
import math
import shutil
import subprocess

import cadquery as cq
import ezdxf
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

import brightfinder as head
from frame_check import external_probe, verify_foil
from framelines import backs, frame, spec, stations, strokes
from mechanism import OUT, rf, subject, travel


ink = "#162F40"
teal = "#146C71"
gold = "#FFCF65"
white = "#FFFFFF"


def flat(path,part,axis,expected):
    assert part.isValid() and len(part.Solids())==1
    if axis=="X":
        part = part.rotate((0,0,0),(1,1,1),-120).translate((0,-rf.axis_z,0))
    else:
        part = part.rotate((0,0,0),(1,0,0),90).translate((-head.left,-rf.axis_z,0))
    face, = cq.Workplane(obj=part).faces(">Z").vals()
    doc = ezdxf.new("R2010",units=ezdxf.units.MM)
    model = doc.modelspace()
    for wire in face.Wires():
        edges = wire.Edges()
        assert wire.IsClosed()
        if len(edges)==1 and edges[0].geomType()=="CIRCLE":
            center = edges[0].arcCenter()
            model.add_circle((center.x,center.y),edges[0].radius())
        else:
            vertices = wire.Vertices() if all(edge.geomType()=="LINE" for edge in edges) else wire.sample(.0001)[0]
            points = [point.toTuple()[:2] for point in vertices]
            model.add_lwpolyline(points,close=True)
    doc.saveas(path)
    loaded = ezdxf.readfile(path)
    assert loaded.units==ezdxf.units.MM and len(loaded.modelspace())==expected
    areas = []
    for entity in loaded.modelspace():
        if entity.dxftype()=="CIRCLE":
            areas.append(math.pi*entity.dxf.radius**2)
        else:
            assert entity.closed
            points = list(entity.get_points("xy"))
            areas.append(abs(ezdxf.math.area(points)))
    assert abs(2*max(areas)-sum(areas)-face.Area())<.001


def label(page,xpos,ypos,text,size=10,color=ink,font="Helvetica"):
    page.setFont(font,size)
    page.setFillColor(HexColor(color))
    page.drawString(xpos,ypos,text)


def header(page,number,title):
    label(page,38,553,f"TOYO  /  65      +      COUPLED FINDER                                   {number}   /   02",
          10,teal,"Helvetica-Bold")
    label(page,38,511,title,26,ink,"Helvetica-Bold")
    page.setStrokeColor(HexColor("#AFC3C9"))
    page.setLineWidth(.6)
    page.line(38,492,804,492)


def marks(page,extension,colors):
    page.setLineCap(2)
    page.setLineWidth(spec.line)
    for name,color in zip(backs,colors):
        page.setStrokeColor(HexColor(color))
        for start,stop in strokes(name,extension):
            page.line(start.real,start.imag,stop.real,stop.imag)


def view(page,extension,center,parts):
    blocked = external_probe(parts,"Toyo")
    page.saveState()
    page.translate(center,304)
    page.scale(15,15)
    page.setFillColor(HexColor(ink))
    page.rect(-12.2,-9.5,24.4,19,fill=1,stroke=0)
    page.setStrokeColor(HexColor("#385462"))
    page.setLineWidth(.03)
    for column in range(-10,11,2):
        page.line(column,-9.5,column,9.5)
    for row in range(-8,9,2):
        page.line(-12.2,row,12.2,row)
    page.setFillColor(HexColor("#091821"))
    for row in range(-95,95):
        start = None
        for column in range(-122,123):
            covered = column<122 and blocked(complex(column+.5,row+.5)/10)
            if start is None and covered:
                start = column
            if start is not None and not covered:
                page.rect(start/10,row/10,(column-start)/10,.105,fill=1,stroke=0)
                start = None
    page.setFillColor(HexColor("#477E82"))
    page.circle(0,0,.62,fill=1,stroke=0)
    page.setStrokeColor(HexColor("#A0CDD0"))
    page.setLineWidth(.05)
    page.line(-.32,0,.32,0)
    page.line(0,-.32,0,.32)
    marks(page,extension,(gold,white))
    page.restoreState()
    distance = "Infinity" if not extension else f"{subject(extension):.1f} mm from film"
    label(page,center-183,458,f"{extension:02d}     /     {distance}",13,ink,"Helvetica-Bold")
    positions = [frame(name,extension).center for name in backs]
    centers = "      ".join(f"{name}  ({pos.real:+.2f}, {pos.imag:+.2f})" for name,pos in zip(backs,positions))
    label(page,center-183,142,"X / Z mm     "+centers,10,teal)


def artwork(page):
    header(page,"02","Mask positives   /   actual size")
    label(page,38,473,"View from the light guide. Key left = camera rear. White is open. Print at 100% and check the 50 mm bar.")
    for index,extension in enumerate(stations):
        center = 97+159*(index%5)
        level = 373-133*(index//5)
        page.saveState()
        page.translate(center,level)
        page.scale(mm,mm)
        page.setFillColor(HexColor("#000000"))
        low,high = head.bottom-rf.axis_z,head.top-rf.axis_z
        page.rect(-head.half_width,low,2*head.half_width,high-low,fill=1,stroke=0)
        page.rect(-head.key,head.key_z-rf.axis_z,head.key,head.top-head.key_z,fill=1,stroke=0)
        page.setFillColor(HexColor(white))
        page.circle(0,0,spec.patch_port/2,fill=1,stroke=0)
        marks(page,extension,(white,white))
        page.restoreState()
        distance = "infinity" if not extension else f"{subject(extension)/1000:.3f} m"
        label(page,center-34,level-43,f"{extension:02d}   /   {distance}",9,ink,"Helvetica-Bold")
    page.setStrokeColor(HexColor(ink))
    page.setLineWidth(.8)
    page.line(38,34,38+50*mm,34)
    for edge in (38,38+50*mm):
        page.line(edge,31,edge,37)
    label(page,190,31,"50 mm",9)
    label(page,324,31,"Label each tab after etching. Use the corresponding DXFs for cutting.",10,teal)


def export(folder,parts,close,gasket):
    cuts = folder/"cut_mm"
    cuts.mkdir(exist_ok=True)
    tested = 0
    with (folder/"calibration.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["extension_mm","subject_from_film_mm",*[f"{name}_{field}_mm"
                         for name in backs for field in ("right","up","width","height")]])
        for extension in stations:
            foil,guide = head.card(extension)
            tested += verify_foil(foil,extension)
            flat(cuts/f"mask_{extension:02d}.dxf",foil,"X",14)
            if not extension:
                flat(cuts/"guide.dxf",guide,"X",2)
            row = []
            for name in backs:
                outline = frame(name,extension)
                row.extend([outline.center.real,outline.center.imag,2*outline.half.real,2*outline.half.imag])
            writer.writerow([extension,round(subject(extension),3),*[round(value,5) for value in row]])
    flat(cuts/"spider.dxf",head.spider(),"X",2)
    flat(cuts/"gasket.dxf",gasket,"Y",2)
    pdf = OUT/"pdf"/"framelines.pdf"
    pdf.parent.mkdir(exist_ok=True)
    page = Canvas(str(pdf),pagesize=landscape(A4),invariant=1)
    page.setTitle("Toyo / 65     Dual bright frames")
    header(page,"01","Two frames, one rangefinder patch")
    view(page,0,221,parts)
    view(page,travel,621,close)
    label(page,38,110,"Long corners   /   Toyo 120 x 95",13,ink,"Helvetica-Bold")
    label(page,438,110,"Split corners   /   Lomo 99 x 62",13,ink,"Helvetica-Bold")
    label(page,38,82,"Select the tab nearest the measured lens extension in mm. Both frames shrink and shift right and down as focus comes closer.",11)
    label(page,38,62,"Dark area: scene hidden by the camera in the CAD chief-ray test. The mask light takes a separate path. The central patch is schematic.",11)
    label(page,38,31,"FIRST-ORDER MODEL     /     Lomo gate offset estimated from the factory mask drawing. Check both centers on ground glass before cutting.",9,teal)
    page.showPage()
    artwork(page)
    page.save()
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm","-png","-scale-to","1550","-singlefile",str(pdf),str(folder/"sight")],check=True)
    return tested
