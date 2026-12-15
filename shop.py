import math
from zipfile import ZipFile, ZIP_DEFLATED

import cadquery as cq
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from mechanism import OUT, drive, mount, cam_stations, motion
from quote import ORDER, FINISH, BLANKS

INK = "#183448"
DIM = "#466476"
ACCENT = "#B64D21"


def drawings():
    page = Canvas(str(ORDER/"critical_fits.pdf"),pagesize=(900,610),invariant=True)
    page.setTitle("Toyo 65 / Selective finishing and inspection")
    def text(left,high,content,size=12,color=INK,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(content,face,size)<884,content
        page.setFillColor(HexColor(color))
        page.setFont(face,size)
        page.drawString(left,high,content)

    def header(number,name,detail):
        text(36,571,"TOYO  /  65      +      FINISHING RFQ",12,DIM,True)
        text(764,571,f"0{number}   /   03",12,DIM,True)
        text(36,528,name,26,INK,True)
        text(36,503,detail,13,DIM)
        text(36,26,"mm    /    NTS    /    One per camera. Inspection targets, not achieved tolerances. Hold production for measurements.",11,ACCENT,True)
        page.setStrokeColor(HexColor("#9AAFB9"))
        for level in [486,49]:
            page.line(36,level,860,level)

    def notes(items):
        high = 444
        for title,lines in items:
            text(477,high,title,15,INK,True)
            high -= 25
            for line in lines:
                text(477,high,line,11.5,DIM)
                high -= 18
            high -= 8
        assert high+26>64

    def profile(path,height,scale,origin):
        part = cq.importers.importStep(str(path)).val()
        wires = cq.Workplane("XY").newObject([part]).section(height).wires().vals()
        def point(value):
            return origin[0]+scale*value.real,origin[1]+scale*value.imag
        path = page.beginPath()
        for wire in wires:
            for index,position in enumerate(wire.sample(.003)[0]):
                draw = path.moveTo if index==0 else path.lineTo
                draw(*point(complex(position.x,position.y)))
            path.close()
        page.setFillColor(HexColor("#E0E9ED"))
        page.setStrokeColor(HexColor(INK))
        page.setLineWidth(1)
        page.drawPath(path,fill=1,stroke=1,fillMode=0)
        return point

    def mark(point,where,label,offset):
        xpos,ypos = point(where)
        page.setStrokeColor(HexColor(ACCENT))
        page.setLineWidth(.9)
        page.line(xpos-5,ypos,xpos+5,ypos)
        page.line(xpos,ypos-5,xpos,ypos+5)
        page.line(xpos,ypos,xpos+offset.real,ypos+offset.imag)
        text(xpos+offset.real+3,ypos+offset.imag,label,11,ACCENT,True)

    header(1,"Mirror cam   /   working flank","C_profile_cam.step     +     cam_profile.csv     /     6061-T6     /     3 stock to 2.80 ±0.03")
    point = profile(FINISH/"C_profile_cam.step",1.4,11,(357,202))
    path = page.beginPath()
    for index,contact in enumerate(motion(cam_stations()).contact):
        draw = path.moveTo if index==0 else path.lineTo
        draw(*point(contact))
    page.setStrokeColor(HexColor(ACCENT))
    page.setLineWidth(3.5)
    page.drawPath(path)
    mark(point,0,"A   Ø4",-17-76j)
    mark(point,-5+10j,"B   Ø1.30",36+105j)
    text(49,89,"Orange = inspection flank, not the entire perimeter.",12,ACCENT,True)
    notes([
        ("01   /   Rough separately",["37 × 26 × 3 rectangular stock. Ø3.40 starter only.",
        "Alternatively omit starter; locate in one setup.",
        "Do not order the rectangular DXF as a finished cam."]),
        ("02   /   Finish from A",["A at (0, 0); second hole B at (-5, +10), ±0.05.",
        "B is the spring anchor, NOT a precision index.",
        "Fit A to measured spindle for a locked joint; agree",
        "bond clearance first. Set angular zero on the camera."]),
        ("03   /   Selective profile inspection",["Use the STEP spline, not a faceted STL. Reference the",
        "actual bore; permit one rotation about A, no scaling.",
        "Report normal deviation ±0.003 target over the flank.",
        "Reserve 0.003 for roller radius / runout. If unachievable,",
        "quote blank only and price precision finishing separately."]),
        ("04   /   Verification",["Inspect after deburring. Supply profile trace, measured",
        "roller OD and installed contact sweep. No edge rounding",
        "on the contact band. Check wear and both directions."])])
    page.showPage()
    header(2,"Rocker   /   input and output centres","C_rocker.step     /     6061-T6     /     2.50 ±0.03 plate     /     blank has reduced pilot holes")
    point = profile(FINISH/"C_rocker.step",1.25,5.25,(369,270))
    output = drive.output_arm*complex(math.cos(math.radians(drive.output_lead_deg)),math.sin(math.radians(drive.output_lead_deg)))
    mark(point,-drive.input_arm,"B   Ø2",12+71j)
    mark(point,0,"A   Ø4.03 nominal",-87-68j)
    mark(point,output,"C   Ø2",-28+106j)
    text(45,142,"B to A    60.000",13,INK,True)
    text(45,117,"A to C      9.250    /    19° from +X",13,INK,True)
    text(45,91,"Top view. A to B defines the negative X direction.",11,DIM)
    notes([
        ("01   /   Flat blank",["Ø3.50 and two Ø1.50 pilots. Deburr the perimeter.",
        "Allow no twist. Finish all three bores in one jig."]),
        ("02   /   Bore centres relative to pivot A",["A (0, 0); B (-60, 0). Use A to B to set orientation.",
        f"C (+{output.real:.5f}, +{output.imag:.5f}) from A. Report as-built centres.",
        "Request ±0.01 per coordinate; measure actual geometry",
        "before cutting the cam. Refit the profile to measured",
        "arm lengths and lead. This is not a backlash allowance."]),
        ("03   /   Buy pins and rollers first",["Match A to the ground pivot with a free, preloaded fit.",
        "B and C: retain Ø2 pins; rollers turn on the pins.",
        "Select actual bore fits with supplier before finishing.",
        "Measure reversal under load, not just nominal diameters."]),
        ("04   /   Assembly",["Line-ream the Ø7 bearing seats and finish the fulcrum",
        "from the same fixture. Select shims for end play.",
        "Combined input drift and lost motion: 0.025 maximum.",
        "Check at infinity, mid travel and 14 mm extension."])])
    page.showPage()
    header(3,"Fork   /   common four-hole flange","C_saddle_stock.dxf     /     304 stainless     /     1.50 sheet     /     form before countersinking")
    point = profile(BLANKS/"C_saddle_stock.step",.75,1.91,(242,377))
    flat = math.pi/2*(mount.bend_radius+mount.bend_k*mount.strap)
    bend = -69+mount.bend_radius-flat/2
    page.setStrokeColor(HexColor(ACCENT))
    page.setDash(5,3)
    for side in [-1,1]:
        page.line(*point(complex(side*mount.fork_inner,bend)),*point(complex(side*46,bend)))
    page.setDash()
    mark(point,0,"Ø66.50",71+43j)
    text(41,65,"Dashed = bend centre. No etch or bend entities in DXF.",11,ACCENT,True)
    notes([
        ("01   /   One blank, one bend line",["Verify real flange. Ø4.50 through, four on Ø78.50 PCD",
        "at 45° + n × 90°. Deburr both sides. No welds.",
        "Bend both legs rearward together, 90° inside R12.50."]),
        ("02   /   Development is provisional",[f"K = {mount.bend_k:.2f}, allowance {flat:.3f}. Bend centre {-bend:.3f}",
        "from optical centre towards the pads. Use the shop's",
        "actual coupon deduction, not two separate corrections.",
        "Re-develop the legs if material or tooling changes."]),
        ("03   /   Fixture after forming",["Match pad holes to actual RF head before final sizing.",
        "4 × Ø2.70; countersink underside Ø5.10 × 90°.",
        "Keep heads flush. Check pad coplanarity and level",
        "under load; trim or shim before zeroing range."]),
        ("04   /   Stack control",["Gauge thickness at clamped lands and measure assembled",
        "register. Thickness error enters register directly.",
        "No independent grip load on the finder. Verify rod",
        "passage and freedom through the entire focus stroke."])])
    page.showPage()
    page.save()


if __name__=="__main__":
    drawings()
    with ZipFile(OUT/"Quote_pack.zip","w",ZIP_DEFLATED) as pack:
        for path in sorted(ORDER.rglob("*")):
            if path.is_file() and not path.name.startswith("."):
                pack.write(path,path.relative_to(ORDER))
        for name in ["cam_profile.csv","pa12_audit.json"]:
            pack.write(OUT/name,name)
