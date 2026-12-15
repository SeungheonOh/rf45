"""Individual quote drawing for the one-piece shutter carrier. No assembly or customer data."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
import cadquery as cq

from mechanism import OUT, mount, drive, head_shift, lens


def drawing():
    order = OUT/"order"
    raw = cq.importers.importStep(str(order/"01_blanks/A_pickup_lensboard_stock.step")).val()
    page = Canvas(str(order/"A_pickup_lensboard_thread.pdf"),pagesize=(820,550),invariant=True)
    page.setTitle("A_pickup_lensboard  /  thread requirement")
    def text(left,bottom,content,size=11,bold=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(content,font,size)<806
        page.setFont(font,size)
        page.setFillColor(HexColor("#193348"))
        page.drawString(left,bottom,content)
    text(29,511,"A_pickup_lensboard   /   external thread",21,True)
    text(30,488,"1 pc    /    Q235 steel    /    mm    /    no coating    /    RFQ only, verify mating sample before release")
    page.setStrokeColor(HexColor("#245771"))
    page.line(29,473,790,473)
    face = raw.BoundingBox().ymax
    center = raw.BoundingBox().zmin+lens.front_diameter/2
    def section(plane,offset,map_point):
        view = cq.Workplane(plane).newObject([raw]).section(offset)
        path = page.beginPath()
        for wire in view.wires().vals():
            for index,point in enumerate(wire.sample(.01)[0]):
                draw = path.moveTo if index==0 else path.lineTo
                draw(*map_point(point))
            path.close()
        page.setFillColor(HexColor("#DFE8EE"))
        page.drawPath(path,stroke=1,fill=1,fillMode=0)
    section("XZ",mount.plate/2-face,lambda point:(177+3.7*point.x,244+3.7*(point.z-center)))
    section("XY",center,lambda point:(399+3.7*(point.y-face),244+3.7*point.x))
    page.setDash(4,3)
    page.line(28,244,429,244)
    page.line(177,91,177,397)
    page.setDash()
    page.line(383,364,400,402)
    page.line(400,402,439,402)
    text(445,410,"M65 x 1 - 6g   /   external RH",16,True)
    text(445,390,"Thread only the cylindrical skirt, not the disc.",11)
    text(445,372,f"Ø65.2 raw stock; skirt length {mount.skirt_height:.2f} from seating face.")
    text(445,354,f"Clear ID Ø{mount.skirt_ID:.2f}. Chamfer start; agree runout at shoulder.")
    text(445,336,"Confirm fit, usable engagement and angular index on sample.")
    text(445,318,"Quote thread separately if not included. No cosmetic finish.")
    text(445,277,"Front mounting face",14,True)
    text(445,256,f"Ø{mount.copal_bore:.2f} through; shoulder thickness {mount.plate:.2f} ±0.01.")
    text(445,238,"Hold seat flatness and parallelism to rear land within 0.01.")
    text(445,220,"2 x Ø2.20 through, Ø4.30 x 90° front countersinks.")
    text(445,202,f"X={head_shift.real+drive.tab_x:.2f}; Z=+44 and +52 from bore axis.")
    text(445,184,"No tapping in the tab. Keep tab square; remove all burrs.")
    text(30,60,"Front convention: X right when viewed from the rear. Cross-section through the bore. Views not to scale.")
    text(30,36,"The smooth stock STEP is not the thread major diameter. Do not manufacture without dimensional approval.",11,True)
    page.save()


if __name__=="__main__":
    drawing()
