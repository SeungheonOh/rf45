"""Individual RF callout sheets for quoting, with sections from finished STEP files."""
import math
import cadquery as cq
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from mechanism import cam_stations, motion, park_pin, mirror, drive
from quote import ORDER, FINISH


def sheet(name,material,sections,groups):
    target = ORDER/"drawings"
    target.mkdir(exist_ok=True)
    part = cq.importers.importStep(str(FINISH/(name+".step"))).val()
    page = Canvas(str(target/(name+".pdf")),pagesize=(842,595),invariant=True)
    page.setTitle(name+" / Critical dimensions")
    ink,mid,accent = "#183448","#466476","#A63A13"
    def label(left,base,value,width,size=11,colour=ink,strong=False):
        font = "Helvetica-Bold" if strong else "Helvetica"
        assert page.stringWidth(value,font,size)<width,value
        page.setFillColor(HexColor(colour))
        page.setFont(font,size)
        page.drawString(left,base,value)
    label(35,553,"TOYO   /   65      +      SINGLE PART RFQ",460,11,mid,True)
    label(35,515,name+".step",560,24,ink,True)
    label(610,518,material,210,14,ink,True)
    label(35,484,"QTY 1      /      mm      /      NTS      /      Uncoated, deburred. Supply loose. Request exceptions before machining.",780,12,mid)
    page.setStrokeColor(HexColor("#9AAFB9"))
    for level in [460,63]:
        page.line(35,level,807,level)
    label(35,35,"Use paired STEP for remaining geometry. Callouts govern fits and threads. Quote only; do not manufacture without approval.",775,11,accent,True)
    for index,(height,caption) in enumerate(sections):
        wires = cq.Workplane("XY").newObject([part]).section(height).wires().vals()
        bounds = cq.Compound.makeCompound(wires).BoundingBox()
        spacing = 382/len(sections)
        top = 444-index*spacing
        scale = min(343/bounds.xlen,(spacing-46)/bounds.ylen)
        label(35,top-12,f"XY at Z {height:.2f}     /     {caption}",365,11,mid,True)
        def point(site):
            return (216+(site.real-bounds.center.x)*scale,top-spacing/2-10+(site.imag-bounds.center.y)*scale)
        path = page.beginPath()
        for wire in wires:
            for pos,vertex in enumerate(wire.sample(.002)[0]):
                draw = path.moveTo if pos==0 else path.lineTo
                draw(*point(complex(vertex.x,vertex.y)))
            path.close()
        page.setStrokeColor(HexColor(ink))
        page.setFillColor(HexColor("#DFEBEF"))
        page.drawPath(path,fill=1,stroke=1,fillMode=0)
        if name=="C_profile_cam":
            path = page.beginPath()
            for pos,location in enumerate(motion(cam_stations()).contact):
                draw = path.moveTo if pos==0 else path.lineTo
                draw(*point(location))
            page.setStrokeColor(HexColor(accent))
            page.setLineWidth(3)
            page.drawPath(path)
    base = 429
    for title,details in groups:
        label(425,base,title,390,14,ink,True)
        base -= 23
        for line in details:
            label(425,base,line,390,11.5,mid)
            base -= 18
        base -= 16
    assert base>40
    page.showPage()
    page.save()


def drawings():
    alloy = "7075-T651"
    plate = "6061-T6"
    step = park_pin()-mirror
    short = drive.output_arm*complex(math.cos(math.radians(drive.output_lead_deg)),math.sin(math.radians(drive.output_lead_deg)))
    sheet("C_input_eccentric",alloy,[(1.20,"Shank and offset bore"),(4.50,"Slot, cap side")],[
        ("01   /   Turn about the shank axis",[
            "Shank Ø4.994 ±0.002; length 2.40 from shoulder.",
            "Cap Ø6.40 x 2.50 thick. Total height 4.90.",
            "Keep the cylindrical lock surface smooth and uninterrupted."]),
        ("02   /   Pin seat, not a central bore",[
            "Ø2 H7 through (2.000-2.010). No thread.",
            "Bore centre displaced 0.100 ±0.005 in +X from shank.",
            "Slot along X. Identify offset side on packaging.",
            "Slot width 0.80, depth 0.80 from top. Clean bore exit."]),
        ("03   /   Return measurements",[
            "State achieved OD, ID and centre distance.",
            "Do not round shoulder or apply a surface coating."])])
    sheet("C_bearing_bridge","304 stainless",[(.80,"Seats from below"),(1.80,"Upper retaining lips")],[
        ("01   /   Plate and centres",[
            "Thickness 2.00 ±0.02. Seat flatness 0.02.",
            "S = right centre (75,0) in STEP. Relative to S:",
            "left bearing P at (-33,+7); measure centres."]),
        ("02   /   Two opposed outer-ring pockets",[
            "Ø6.20 through both. Open Ø7.08 ±0.01 from Z0.",
            "Leave 0.40 ±0.02 lip at top. Seat corner R0.08 max.",
            "Do not substitute Ø7 H7 for these relieved pockets."]),
        ("03   /   Four M2 x 0.40 tapped THROUGH",[
            "STEP Ø2 is nominal thread, NOT drill diameter.",
            "XY relative to S, ±0.03 per coordinate:",
            "(-36,+14.8), (-20,+4.5), (-10,-6), (+7,+6.8).",
            "Gauge threads. Do not countersink."])])
    sheet("C_flush_service_cover",plate,[(1.50,"Top seat section"),(.15,"Bottom / screw entries")],[
        ("01   /   Plate and seats",[
            "Thickness 2.00 ±0.02. Seat flatness 0.02. S = (75,0).",
            "P = (-33,+7) from S, ±0.01 per coordinate.",
            "At S and P: Ø6.20 through, Ø7 H7 from TOP (+Z).",
            "Leave 0.30 ±0.02 bottom lip. Corner R0.08 max."]),
        ("02   /   Through bores relative to S",[
            f"Park Ø2 H7 at ({step.real:+.4f},{step.imag:+.4f}).",
            "Setup Ø2.20 at (-10,+11) ±0.03.",
            "Spring Ø1.30 at (-3,-7.5) ±0.05."]),
        ("03   /   Flush head seats",[
            "Countersink 90° from underside only, per STEP.",
            "Match DIN 965 M2 heads Ø3.80; flush to 0.10 below.",
            "No taps in this part. Keep fork clearance holes plain."])])
    sheet("C_rocker",alloy,[(.25,"Bearing centres"),(1.25,"Radial thread, left end")],[
        ("01   /   Plate",[
            "Thickness 2.50 ±0.03. Keep flat. Finish bores together.",
            "A at origin, Ø4 H7 (4.000-4.012).",
            "B (-60.10,0), Ø5 H7 (5.000-5.012).",
            f"C ({short.real:+.5f},{short.imag:+.5f}), Ø2 H7 (2.000-2.010)."]),
        ("02   /   Input lock",[
            "M1.6 x 0.35 from +Y through near wall into B only.",
            "X -60.10, Z1.25 ±0.02 from underside.",
            "Clean exit. STEP Ø1.6 is thread, NOT tap drill."]),
        ("03   /   Inspect",[
            "B and C: ±0.01 per coordinate relative to A.",
            "Report actual post-machining centres and bore sizes."])])
    sheet("C_yaw_carrier",alloy,[(1.50,"Radial thread"),(14.60,"Vertical trim screw axis")],[
        ("01   /   Free state, one piece",[
            "Wall width 24; thickness 1.50 ±0.02. Roots R0.40.",
            "Two lands 0.90 high centred Z3.95 and 11.65.",
            "Upper land further back by 0.0073 nominal.",
            "Report actual step and flatness. Do not blend the lands."]),
        ("02   /   Shaft clamp",[
            "Hub Ø4 H7. Radial M1.6 x 0.35 at Z1.50 from base.",
            "Tap inward from (+X,+Y) at 45° into bore only.",
            "Deburr thread exit to clear shaft."]),
        ("03   /   Adjustment",[
            "M1.6 x 0.35 from -Y at X0, Z14.60 ±0.02.",
            "Tap rear post only. Preserve open gap behind wall.",
            "Both thread cylinders are proxies, not tap drills."])])
    sheet("C_profile_cam",plate,[(1.40,"Working flank highlighted")],[
        ("01   /   Hold for calibrated master",[
            "Thickness 2.80. Ø4 H7 through at origin.",
            "Spring Ø1.30 at (-5,+10) ±0.05.",
            "Setup Ø2.20 at (-10,+11) ±0.03. No threads."]),
        ("02   /   Selective profile requirement",[
            "Use STEP spline, not pitch curve, DXF or STL.",
            "±0.003 normal deviation on highlighted contact band.",
            "Reference actual bore. Allow one clocking rotation only.",
            "No scaling. Keep edge breaks outside working contact."]),
        ("03   /   Inspection",[
            "Request a profile trace after deburring.",
            "No proud runouts at either end. Roll through park.",
            "If not feasible, state exceptions; do not cut a substitute."])])


if __name__=="__main__":
    drawings()
