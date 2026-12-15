import json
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
        text(764,571,f"0{number}   /   06",12,DIM,True)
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
    mark(point,0,"A   Ø4.008 ref.",-17-76j)
    mark(point,-5+10j,"B   Ø1.30",36+105j)
    text(49,89,"Orange = inspection flank, not the entire perimeter.",12,ACCENT,True)
    notes([
        ("01   /   Rough separately",["37 × 26 × 3 rectangular stock. Ø3.40 starter only.",
        "Alternatively omit starter; locate in one setup.",
        "Do not order the rectangular DXF as a finished cam."]),
        ("02   /   Finish from A",["A at (0, 0); second hole B at (-5, +10), ±0.05.",
        "B is the spring anchor, NOT a precision index.",
        "Fit A to ground spindle: 0.005-0.011 diametral bond gap.",
        "Fixture coaxially and inspect AFTER locking. Set zero."]),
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
    mark(point,-drive.input_arm,"B   Ø2.004 ref.",12+71j)
    mark(point,0,"A   Ø4.0035 ref.",-87-68j)
    mark(point,output,"C   Ø2.004 ref.",-28+106j)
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
        ("03   /   Buy pins and rollers first",["Match A to its ground pivot: 0.003-0.004 running gap.",
        "Fixed B/C pins. Lock inner races; only outer races turn.",
        "Reference sizes only. Measured fits on p.5 govern.",
        "Measure reversal under load, not just nominal diameters."]),
        ("04   /   Assembly",["Line-ream the Ø7 bearing seats and finish the fulcrum",
        "from the same fixture. Select shims for end play.",
        "Combined input drift and lost motion: 0.025 maximum.",
        "Check at infinity, mid travel and 14 mm extension."])])
    page.showPage()
    header(3,"Fork   /   common four-hole flange","C_saddle_stock.dxf     /     304 stainless     /     1.50 sheet     /     shop to countersink flat pads away from bend")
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
        ("03   /   Shop before hand forming",["Transfer actual head pattern through the bend layout.",
        "4 × Ø2.70; countersink underside Ø5.10 × 90°.",
        "Keep heads flush. Check pad coplanarity and level",
        "under load; trim or shim before zeroing range."]),
        ("04   /   Stack control",["Gauge thickness at clamped lands and measure assembled",
        "register. Thickness error enters register directly.",
        "No independent grip load on the finder. Verify rod",
        "passage and freedom through the entire focus stroke."])])
    page.showPage()
    grip = json.loads((ORDER/"audit.json").read_text())["grip"]
    header(4,"Grip   /   cut two, flip one","D_upper_arm_stock.dxf    /    1.50 annealed 304    /    laser cut through only    /    no CNC or cosmetic treatment")
    point = profile(BLANKS/"D_upper_arm_stock.step",.75,2.67,(143,176))
    mark(point,complex(*grip["flat_tip_bore_mm"]),"Ø6.60", -54+62j)
    mark(point,40+29j,"start",26-54j)
    mark(point,-mount.bolt_PCD/2**1.5*(1-1j),"Ø4.50 x 2",2-72j)
    text(39,110,f"Neutral track  {grip['neutral_length_mm']:.3f}   /   provisional preform",13,INK,True)
    text(39,82,f"Peak calculated edge strain  {grip['peak_edge_strain_percent']:.2f}%   /   not pure bending",12,ACCENT)
    notes([
        ("01   /   Order a single pattern twice",["DXF in mm, all holes through. Opposite-hand DXF is",
        "an alternative, not a second pair. Match the four-bolt",
        "map and head bearing first. Require burr-free edges."]),
        ("02   /   Fixture, do not freehand the holes",["Support the root on the flange pattern. Pin the end",
        "at X111, Y73.10, inside face Z±54. Start twist at X40.",
        "Use grip_stations.csv for section centres and width",
        "directions. Negate Z for the lower arm. Bend forward."]),
        ("03   /   First article",["Compound twist requires local stretch. Allow springback.",
        "The flat preserves centreline length and in-plane turn;",
        "it is not an exact unfolding. Inspect for cracks and",
        "warp. Prove one pair before cutting more."]),
        ("04   /   Release",["Both flange lands flat, grip bores aligned without force.",
        "Check actual head seat, knuckle space, screw purchase",
        "and full grip load before attaching any optics."])])
    page.showPage()
    def columns(items):
        for index,(title,lines) in enumerate(items):
            xpos = 36+index%2*427
            ypos = 451-index//2*140
            text(xpos,ypos,title,14,INK,True)
            for offset,line in enumerate(lines):
                assert page.stringWidth(line,"Helvetica",11)<400,line
                text(xpos,ypos-22-17*offset,line,11,DIM)
    header(5,"Drive   /   matched shop assembly","All fits diametral in mm, stabilized at 20 °C. Numbers on STEP are references. Return measured mating sizes.")
    columns([
        ("01   /   Follower pins and inner races",[
            "Two Ø2 x Ø5 x 2 rolling bearings. Measure IDs before pins.",
            "Ground stainless pins Ø1.996 ref.; ID minus pin = 0.002-0.006.",
            "Rocker seat minus same pin = 0.005-0.011. Fixture and retain",
            "the pin in the arm and the inner ring only. Mask rolling elements.",
            "Check cure, bond strength and free outer rotation; no adhesive wick."]),
        ("02   /   Axial layout from underside of cover",[
            "Rocker faces +2.60 and +5.10. Roller centre heights +1.25",
            "and +6.75. Input pin spans +0.10 to +5.10; output +2.60",
            "to +8.05. Pin lengths 5.00 and 5.45 ±0.02. Face clearance",
            "0.35 / 0.65 ±0.05. Hold pin squareness within 0.003 over 2.",
            "Proof-test retention. No lock or spacer may rub a rolling ring."]),
        ("03   /   Running fits",[
            "Separate Ø4 shafts: fixed rocker pin 9.80; spindle 14.80 long.",
            "Finish installed Ø7 OD bushes and rocker bore to measured",
            "shaft +0.003 to +0.004. Select by gauging, not nominal reaming.",
            "Match the two spindle bores in line. Verify loaded axis change",
            "at the contact plane <=0.002 from fitted datum through reversal."]),
        ("04   /   Fixed fits and upper support",[
            "ID minus OD = 0.005-0.011 at cover pivot, foot bush, stop,",
            "cam and carrier. Locate cover in final clamped condition.",
            "Fixture the upper bush and fixed pivot tip in oversize nylon",
            "pockets with qualified bedding. Keep out of running surfaces.",
            "Finish after cure. Match-mark and never mix covers or shells."]),
        ("05   /   Control thrust and spring return",[
            "Rocker thrust spacers 0.60 / 3.36. Mirror thrust rings 0.28",
            "below upper bush, 0.18 above. Select each stack for total",
            "axial float 0.03-0.05, not zero. Rate 15 N mm/rad, preload",
            "14 N mm close. Verify the actual wire legs clear at both ends.",
            "Check minimum return 0.03 N, maximum input 0.35 N."]),
        ("06   /   Acceptance after fitting",[
            "Refit the working curve to measured axes, pin centres and loaded",
            "radii. Trace installed cam. Use inspection_template.csv and",
            "verify all stations from both directions under gravity reversal.",
            "Guard-band for instrument uncertainty. Reject binding or creep.",
            "No default CNC, laser or PA12 tolerances on these interfaces."])])
    page.showPage()
    header(6,"Register   /   check the actual hardware","Datum = emulsion centre. Nikon SW 65/4 on Copal 0. Use one front assembly, never stack both adapters.")
    columns([
        ("01   /   Nikon mechanical datums",[
            "From film, +Y forward: rear rim 45.80; rear glass vertex 46.30;",
            "shutter mounting shoulder 70.80; front glass vertex 111.30;",
            "front rim 112.80. Overall 67.00. Add 14 at full extension.",
            "Ø54 rear cell, Ø70 front, M67 x 0.75 filter, M32.5 x 0.5 stem.",
            "The rear glass vertex is NOT the shutter register."]),
        ("02   /   Measure, do not add overlapping threads",[
            "H = back face of four-hole flange to Copal shoulder with chosen",
            "board seated. Nominal H = 2 + 17 + 2 = 21.00, then 35.00.",
            "Measure H at both stops, verify true translation and no clocking.",
            "The two grip roots are on the front side, outside the optical sum.",
            "Gauge compressed fork thickness S on the actual bolts."]),
        ("03   /   Chamber depth",[
            "D = 70.80 - seated film depth - H at infinity - S.",
            "Toyo: 4.82 + 43.48 + 1.50 + 21.00 = 70.80.",
            "Lomo: 24.22 + 24.08 + 1.50 + 21.00 = 70.80.",
            "No second 19.40 spacer. Check at five points, both stops, both",
            "Toyo faces. Loaded error ±0.040 total, not per part."]),
        ("04   /   Critical order",[
            "Confirm register, retainer purchase, shutter controls and flange",
            "holes on the physical hardware first. Select print and compensate",
            "with a shop coupon; leave stock on datums. Shop fits all pilots,",
            "inserts, screws and seal lands. No customer drilling or lapping.",
            "Proof-test grip and fork, measure register again after clamping."]),
        ("05   /   The two fronts",[
            "Use A_pickup_lensboard_thread.pdf with the integral 2 mm plate.",
            "Alternative stock 34.6 mm adapter is for fit study only; actual",
            "face step, thread engagement and anti-rotation are unknown.",
            "Do not sandwich a second plate under the Copal shoulder.",
            "The stock ring alone has no indexed pickup for the rangefinder."]),
        ("06   /   Film check",[
            "Zero on collimated infinity. Verify the measured lens curve and",
            "compare the finder to a film-referenced screen at both ends",
            "and intermediate distances. Verify with exposed film at f/4.",
            "Limit 0.050 additional on-axis defocus diameter. Check corner",
            "illumination separately stopped down and test light tightness."])])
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
