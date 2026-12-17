"""Make the two sliding transparencies and a full-stroke reference from the mask outlines."""
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

import reticle
from frame_cards import gold, header, ink, label, teal, white
from framelines import frame


def paint(page,shape,color):
    path = page.beginPath()
    first,*rest = shape.exterior.coords
    path.moveTo(*first)
    for point in rest:
        path.lineTo(*point)
    path.close()
    page.setFillColor(HexColor(color))
    page.drawPath(path,fill=1,stroke=0)


def sample(page,xpos,ext,title):
    label(page,xpos-120,460,title,15,ink,"Helvetica-Bold")
    label(page,xpos-120,441,f"Extension {ext} mm    /    Drop {reticle.drop(ext):.3f} mm",10,teal)
    page.saveState()
    page.translate(xpos,314)
    page.scale(10,10)
    page.setFillColor(HexColor(ink))
    page.rect(-12,-10.2,24,20.4,stroke=0,fill=1)
    page.setStrokeColor(HexColor("#587280"))
    page.setLineWidth(.05)
    page.setDash(.28,.25)
    for name in ("Toyo","Lomo"):
        outline = frame(name,ext)
        corner = outline.center-outline.half
        page.rect(corner.real,corner.imag,2*outline.half.real,2*outline.half.imag,stroke=1,fill=0)
    page.setDash()
    page.circle(0,0,.95,fill=0,stroke=1)
    for index,patch in enumerate(reticle.visible(ext)):
        paint(page,patch,white if index<8 else gold)
    page.restoreState()


def transparency(page,center,plate):
    page.saveState()
    page.translate(center,186)
    page.scale(4*mm,4*mm)
    page.setFillColor(HexColor("#000000"))
    page.rect(-11.55,-9.1,23.1,plate[0].bounds[3]+9.1,stroke=0,fill=1)
    for cut in plate[1]:
        paint(page,cut,white)
    page.restoreState()


def export(folder,plates):
    page = Canvas(str(folder/"proof.pdf"),pagesize=landscape(A4),invariant=True)
    page.setTitle("Toyo 65 | Sliding bright-frame test")
    header(page,"01","Two gates, one sliding mask")
    for xpos,ext,title in [(158,0,"Infinity"),(421,5,"1.007 m"),(684,14,"0.472 m")]:
        sample(page,xpos,ext,title)
    label(page,38,186,"TOYO   /   8 outer marks                    LOMO   /   6 inner marks",12,teal,"Helvetica-Bold")
    label(page,38,165,"Dashed gate references and patch ring are not printed. Color identifies each format here; bare masks give one color.")
    label(page,38,129,"Try it on a light table",14,ink,"Helvetica-Bold")
    label(page,38,110,"Print page 2 on clear film at 100%. Cut the rectangles apart and align their sides and bottom edges, ink to the viewer.")
    label(page,38,94,"Keep the round hole fixed. Slide the long hole down 11.80 mm. The two sets of marks should shrink and shift down and right.")
    label(page,38,78,"Test drops at 4x scale: 0 mm for infinity, 2.39 mm at 2.27 m, 5.43 mm at 1.007 m and 11.80 mm at the near stop.")
    label(page,38,45,"This is an enlarged motion proof, not an optical part. Use the 1:1 DXFs for phototooling.",10,teal)
    page.showPage()
    label(page,81,546,"A    /    FIXED TRACKS     +     4:1",11,teal,"Helvetica-Bold")
    label(page,499,546,"B    /    MOVING SELECTOR     +     4:1",11,teal,"Helvetica-Bold")
    for center,plate in zip((212,630),plates):
        transparency(page,center,plate)
    page.setStrokeColor(HexColor(ink))
    page.setLineWidth(.7)
    page.line(49,40,49+50*mm,40)
    for xpos in (49,49+50*mm):
        page.line(xpos,36,xpos,44)
    label(page,204,37,"50 mm print check",10,ink)
    label(page,499,37,"Align bottom edges, then slide B down 11.80 mm.",10,ink)
    page.save()
