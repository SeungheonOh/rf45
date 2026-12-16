import json
import math
from zipfile import ZipFile, ZIP_DEFLATED

import cadquery as cq
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from mechanism import OUT, rf, drive, mount, cam_stations, motion, neck_y, head_shift
from body import wall_sites
from cassette import posts
from finder import fasteners, clamps, cover_right
from pins import pins
from quote import ORDER, FINISH, BLANKS
from rf_drawings import drawings as individual_drawings
from order_card import card

INK = "#183448"
DIM = "#466476"
ACCENT = "#B64D21"


def pin_card():
    page = Canvas(str(ORDER/"pin_card.pdf"),pagesize=(900,550),invariant=True)
    page.setTitle("Toyo 65 / Stock pivot assembly")
    def label(left,high,content,size=11,color=INK):
        page.setFillColor(HexColor(color))
        page.setFont("Helvetica-Bold" if size>=13 else "Helvetica",size)
        page.drawString(left,high,content)
    label(32,509,"TOYO   /   65      +      STOCK PIVOTS",13,DIM)
    label(32,469,"Pin placement   /   underside of cover = 0",25)
    label(32,442,"In mm, schematic sections. Each column is a separate axis. Bronze = moving member. Blue = bearing. Grey = cover and bridge.",12)
    scale = 15
    def level(height):
        return 138+height*scale
    page.setStrokeColor(HexColor("#DFE7EB"))
    for height in range(0,17,2):
        page.line(28,level(height),868,level(height))
        label(9,level(height)-4,str(height),9,DIM)
    for index,(key,title) in enumerate([("C_input_pin","Input"),("C_output_pin","Output"),
                                         ("C_fulcrum","Rocker"),("C_spindle","Mirror"),("C_park_stop","Stop")]):
        spec = pins[key]
        middle = 114+index*168
        radius = spec.diameter/2
        def band(inner,outer,low,high,colour):
            page.setFillColor(HexColor(colour))
            for start in (-outer,inner):
                page.rect(middle+start*scale,level(low),(outer-inner)*scale,(high-low)*scale,fill=1,stroke=0)
        def bearing(start,outer):
            band(radius,radius+.33,start,start+2,"#235774")
            band(radius+.40,outer-.40,start+.2,start+1.8,"#A0C2CF")
            band(outer-.33,outer,start,start+2,"#235774")
        label(middle-71,404,title,15)
        label(middle-71,387,spec.sku,11,DIM)
        if index==0:
            band(2.50,4.15,2.6,5.1,"#D2954C")
            band(radius,2.49,2.7,5.1,"#587577")
            band(radius,3.2,5.1,7.6,"#587577")
        if index in (1,2):
            band(radius,4.15,2.6,5.1,"#D2954C")
        if index in (0,1):
            bearing(.25 if index==0 else 5.75,2.5)
        if index in (2,3):
            band(3.5,4.7,0,2,"#8997A0")
            band(3.1,3.5,0,.30,"#8997A0")
            band(3.54,4.7,9,11,"#8997A0")
            band(3.1,3.54,10.6,11,"#8997A0")
            bearing(.30,3.5)
            bearing(8.50,3.5)
        if index==3:
            band(radius,4.5,5.4,8.2,"#D2954C")
            band(radius,4.5,12.2,15,"#D2954C")
            band(3.25,4.3,2.3,5.1,"#D4B875")
        if index==4:
            band(radius,4.7,0,2,"#8997A0")
        bottom,top = spec.ends()
        band(0,radius,bottom-70.5,top-70.5,INK)
        end = "Top" if spec.from_top else "Bottom"
        label(middle-71,103,f"{end} +{spec.datum_z-70.5:.2f} ±0.05",12,ACCENT)
        label(middle-71,83,["Pin in eccentric","MR52 above","Turns with arm","Turns with cam","Fixed in cover"][index],11)
    label(32,48,"MR52: inner ring fixed to pin; outer rolls freely.  MR74: inner turns with shaft; outer fixed in support.  Do not glue rolling surfaces.",12)
    label(32,25,"Set roller gaps 0.35 / 0.65. Both lower bearing faces at +0.30; both upper at +8.50. Mirror shaft projects 0.10-0.60 below cover.",11,DIM)
    page.showPage()
    label(32,510,"TOYO   /   65      +      REMOVABLE DRIVE",13,DIM)
    label(32,474,"Build on the cover, outside the finder",23)
    page.drawImage(str(OUT/"cassette.png"),18,80,width=555,height=380,preserveAspectRatio=True)
    for index,(title,first,second) in enumerate([
        ("01   Dry-fit","Four 7 mm spacers. Check the shoulders","touch outer rings only. No force."),
        ("02   Set fixed heights","Use feeler strips and page 1. Keep","retaining compound off open tracks."),
        ("03   Load spring","Tails in cover and cam; check bearing gap.","Hold with a spare Ø2 pin from below."),
        ("04   Close bridge","Four M2 x 12 screws enter from below.","Check free rotation before final cure."),
        ("05   Test and mount","Control arm before pulling setup pin.","Slide cassette in, mirror hub last."),
        ("06   Set both ends","Lock H, then set spindle yaw at infinity.","Set V. Test near and recheck both ways.")]):
        high = 424-index*64
        label(590,high,title,14,ACCENT)
        label(590,high-19,first,11)
        label(590,high-34,second,11)
    label(32,49,"Start yaw screw OFF camera, one turn clear of bore. Lower hub from above. Only the key passes through the window.",11,DIM)
    label(32,27,"For service remove fork and shell lid, loosen yaw lock and lift mirror carrier first. Keep bridge screws installed.",11,DIM)
    page.showPage()
    label(32,509,"TOYO   /   65      +      INSTALLATION",13,DIM)
    label(32,468,"Finder underside    /    screw map",25)
    label(32,442,"Look up at the finder with the lens side toward you. X increases right; the mirror end is on the right.",12,DIM)
    scale = 4.25
    def xy(point):
        return 450+scale*point.real,331-scale*point.imag
    label(43,408,"EYEPIECE END",10,DIM)
    label(694,408,"MIRROR END",10,DIM)
    page.setFillColor(HexColor("#E9EFF2"))
    page.roundRect(*xy(complex(-96,rf.front)),192*scale,(rf.front-rf.rear)*scale,rf.case_radius*scale,fill=1,stroke=0)
    page.setFillColor(HexColor("#CFDDE3"))
    page.roundRect(*xy(complex(-47,rf.front-1.25)),(cover_right+47)*scale,(rf.front-rf.rear-2.65)*scale,3*scale,fill=1,stroke=0)
    page.setFillColor(HexColor("#FFFFFF"))
    page.rect(*xy(complex(drive.tab_x-6,rf.front)),12*scale,(rf.front-drive.input_y+4)*scale,fill=1,stroke=0)
    label(340,229,"PICKUP",10,DIM)
    label(550,229,"FRONT    /    LENS SIDE",10,DIM)
    for index,(letter,points,tint,title,note) in enumerate([
        ("A",posts,"#962E1B","4 × M2 x 12    /    bridge","Through cover and spacers. Leave in for service."),
        ("B",fasteners,"#184D70","8 × M2 x 5    /    cover","Attach cassette to lower housing."),
        ("C",clamps,"#246359","6 × M2 x 25    /    shell","Fit after adjustment. Long screws only at C."),
        ("D",wall_sites()[:2],"#714687","2 × M2.5 x 6    /    fork","Glass end. Fit after A, B and C."),
        ("E",wall_sites()[2:],"#985B17","2 × M2.5 x 8    /    fork","Cover end. Fit through the saddle and cover.")]):
        def badge(left,high):
            page.setFillColor(HexColor(tint))
            page.circle(left,high,9,fill=1,stroke=0)
            label(left-3.7,high-4,letter,11,"#FFFFFF")
        for point in points:
            badge(*xy(point))
        left = 48+index//3*421
        high = 186-index%3*56
        badge(left,high)
        label(left+19,high-4,title,14,INK)
        label(left+19,high-21,note,11,DIM)
    label(488,69,"All 22 enter from this side, flush.",13,ACCENT)
    label(32,24,"Centres from CAD. Outlines schematic, not a drilling template. Remove the setup pin before mounting the fork.",11,DIM)
    page.showPage()
    page.save()


def adjustment_card():
    page = Canvas(str(ORDER/"adjustment.pdf"),pagesize=(900,610),invariant=True)
    page.setTitle("Toyo 65 / Bench adjustment")
    def label(left,high,content,size=11,colour=INK,bold=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(content,font,size)<880,content
        page.setFillColor(HexColor(colour))
        page.setFont(font,size)
        page.drawString(left,high,content)
    label(30,573,"TOYO   /   65      +      SERVICE",12,DIM,True)
    label(30,531,"Vertical at the mirror. Horizontal at the input roller.",26,INK,True)
    label(30,502,"Bench only    /    top shell off    /    support the optics at their working seats    /    loaded at true infinity",13,DIM)
    for left,name,title,lines in [
        (30,"mirror_trim","V    /    Rear of carrier",[
         "The single central screw bears on metal, never glass.",
         "Start at light touch +15.4° (0.015 mm). Use a straight",
         "0.7 hex and mark the key. Work in 1-2° increments.",
         "Stay between 7.2° and 23.6° from touch. No forcing.",
         "Align a horizontal edge. Check for tilt after release."]),
        (462,"lever_trim","H    /    Pushrod roller",[
         "Lock near neutral. Set hub yaw on true infinity.",
         "At infinity, ease the 0.7 side lock. Turn the slotted",
         "cap from above with a 4 x 0.6 blade, ±20° from neutral.",
         "Use near error to refine H. Hold cap down to lock.",
         "Re-zero hub yaw at infinity after each H change."])]:
        page.drawImage(str(OUT/(name+".png")),left,221,width=400,height=267,preserveAspectRatio=True)
        label(left,194,title,17,ACCENT,True)
        for index,line in enumerate(lines):
            label(left,165-index*20,line,12,DIM)
    label(30,44,"Remove tools before moving. Check infinity, mid travel and close both ways with the shell on. Never change arm length.",12,INK,True)
    page.showPage()
    page.save()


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
        text(764,571,f"0{number}   /   08",12,DIM,True)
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
    mark(point,0,"A   Ø4 H7",-17-76j)
    mark(point,-5+10j,"B   Ø1.30",36+105j)
    mark(point,-10+11j,"C   Ø2.20",-90-110j)
    text(49,89,"Orange = inspection flank, not the entire perimeter.",12,ACCENT,True)
    notes([
        ("01   /   Rough separately",["37 × 26 × 3 rectangular stock. Ø3.40 starter only.",
        "Alternatively omit starter; locate in one setup.",
        "Do not order the rectangular DXF as a finished cam."]),
        ("02   /   Finish from A",["A at (0, 0); second hole B at (-5, +10), ±0.05.",
        "C (-10,+11) ±0.03, temporary setup pin only.",
        "A: Ø4.000-4.012 through. No custom shaft or fitting.",
        "B takes the upper spring tail. Deburr both holes."]),
        ("03   /   Selective profile inspection",["Use the STEP spline, not a faceted STL. Reference the",
        "actual bore; permit one rotation about A, no scaling.",
        "Report normal deviation ±0.003 target over the flank.",
        "Reserve 0.003 for roller radius / runout. If unachievable,",
        "quote blank only and price precision finishing separately."]),
        ("04   /   Verification",["Inspect after deburring. Supply profile trace, measured",
        "roller OD. No edge rounding on band or proud runouts.",
        "Check first contact both ways through the park stop."])])
    page.showPage()
    header(2,"Rocker   /   input and output centres","C_rocker.step     /     7075-T651     /     2.50 ±0.03 plate     /     blank has reduced pilot holes")
    point = profile(FINISH/"C_rocker.step",0.25,5.25,(369,270))
    output = drive.output_arm*complex(math.cos(math.radians(drive.output_lead_deg)),math.sin(math.radians(drive.output_lead_deg)))
    mark(point,-drive.input_arm-.10,"B   Ø5 H7",12+71j)
    mark(point,0,"A   Ø4 H7",-87-68j)
    mark(point,output,"C   Ø2 H7",-28+106j)
    text(45,142,"B to A    60.100    /    pin 60.000 at neutral",13,INK,True)
    text(45,117,"A to C      9.250    /    19° from +X",13,INK,True)
    text(45,91,"Top view. A to B defines the negative X direction.",11,DIM)
    notes([
        ("01   /   Flat blank",["Pilots A Ø3.50 / B Ø4.50 / C Ø1.50. Deburr both faces.",
        "Allow no twist. Finish all three bores in one jig."]),
        ("02   /   Bore centres relative to pivot A",["A (0, 0); B (-60.10, 0). Use A to B to set orientation.",
        f"C (+{output.real:.5f}, +{output.imag:.5f}) from A. Report as-built centres.",
        "Request ±0.01 per coordinate; measure actual geometry",
        "before cutting the cam. Refit the profile to measured",
        "arm lengths and lead. This is not a backlash allowance."]),
        ("03   /   Supply loose parts only",["A: Ø4.000-4.012; B: Ø5.000-5.012; C: Ø2.000-2.010.",
        "Fix pins at A and C. B takes the eccentric (see p.8).",
        "B and C: only the MR52 outer rings roll. See p.5.",
        "Owner installs catalog hardware. No shop assembly."]),
        ("04   /   Service cover and checks",["Two Ø7 H7 seats, spacing (+33,-7) ±0.01 per axis",
        "from pivot to mirror. Ø2 H7 stop. Deburr both faces.",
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
        "Bend both legs rearward together, 90° inside R12.50.",
        f"Straight legs: {mount.fork_offset:g} out over {neck_y-mount.bend_radius-head_shift.imag:.2f} to each pad."]),
        ("02   /   Development is provisional",[f"K = {mount.bend_k:.2f}, allowance {flat:.3f}. Bend centre {-bend:.3f}",
        "from optical centre towards the pads. Use the shop's",
        "actual coupon deduction, not two separate corrections.",
        "Re-develop the legs if material or tooling changes."]),
        ("03   /   Shop before hand forming",["Transfer actual head pattern through the bend layout.",
        "4 × Ø2.70; countersink underside Ø5.10 × 90°.",
        "Keep heads flush. Check pad coplanarity and level",
        "under load; trim or shim before zeroing range."]),
        ("04   /   Stack control",["Measure clamped gauge and assembled register.",
        "Keep grip loads off the finder. Verify rod clearance",
        "through the entire focus stroke."])])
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
    header(5,"Drive   /   stock pins and bearings","Supply loose parts only. All fits diametral, mm at 20 °C. Heights from underside of cover. Owner dry-fits before retention.")
    columns([
        ("01   /   Follower pins and inner races",[
            "2 x MISUMI MSHHM2-6, Ø2 h7 x 6; 2 x open MR52 (2 x 5 x 2).",
            "Fixed hole minus pin 0.002-0.020; race minus pin 0.001-0.010.",
            "Dry-fit spare combinations. No force, sanding or custom pins.",
            "Pin fixed to input bush or output arm and inner race only.",
            "Check free outer rotation and retention after cure."]),
        ("02   /   Axial layout from underside of cover",[
            "Arm +2.60 to +5.10. Rollers centred +1.25 / +6.75.",
            "Input pin bottom +0.10; output pin top +8.30 (both ±0.05).",
            "Roller face gaps 0.35 / 0.65 ±0.05. Check 0.003 square over 2.",
            "Fixed stop MSHHM2-8, bottom +0.05 ±0.05 in Ø2 H7 cover hole.",
            "End chamfers C0.30 max; do not locate off pin tips."]),
        ("03   /   Both shafts turn",[
            "4 x open MR74 (4 x 7 x 2). MSHHM4-10 locked in arm, bottom",
            "+0.45 ±0.05; MSHHM4-15 locked to cam, top +14.65 ±0.05.",
            "The mirror shaft projects 0.10-0.60 below cover, outside fork.",
            "Select slip fit: race ID minus shaft 0.001-0.012. Lock inner races.",
            "Cam, arm and yaw hub Ø4 H7. Fixed gaps 0.002-0.020."]),
        ("04   /   Outer rings stationary",[
            "Both lower MR74 bottom faces +0.30; both upper +8.50.",
            "Cover and bridge have opposed lips (see p.7). 0.10 reserve",
            "at upper side. Centre the bridge on shafts before cure.",
            "Retain outer rings to metal only. No adhesive in nylon pockets.",
            "Do not preload the bearings. Prove free travel after cure."]),
        ("05   /   Axial and spring checks",[
            "No journal spacers or thrust washers. Limit total axial play to",
            "0.05 per axis; no clamping across races. Rate 15 N mm/rad,",
            "preload 14 N mm close. Check spring legs throughout sweep.",
            "Minimum return 0.03 N, maximum input 0.35 N. Reject rubbing.",
            "Lock yaw with M1.6 x 5 flat point, front access, 0.7 hex."]),
        ("06   /   Owner acceptance",[
            "Use actual centres and loaded radii before final cam order.",
            "Check loaded axis excursion <=0.002 each at contact plane.",
            "Check output roller residual <=0.003, including play and runout.",
            "Catalog dimensions do not guarantee either. Test forward and",
            "reverse; see inspection_template.csv and stock_drive.md."])])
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
            "with the insert coupon. Owner heat-sets brass before optics.",
            "Check the M4 x 10 stack, floor gap and seal lands on receipt.",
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
    header(7,"Bearing bridge   /   cover and locks","View from above. Finder XY; datum S = mirror shaft (75, 0). Plate thickness 2.00 ±0.02 each. No pin machining or assembly.")
    point = profile(FINISH/"C_bearing_bridge.step",.8,6.5,(-146,272))
    mark(point,42+7j,"P",0+68j)
    mark(point,75,"S",0-90j)
    text(37,433,"Bridge      /      304 stainless",14,INK,True)
    text(37,136,"Posts relative to S    /    M2 x 0.4 through",13,INK,True)
    text(37,115,"(-36, 14.8)      (-20, 4.5)      (-10, -6)      (+7, 6.8)",11,DIM)
    text(37,87,"Cylindrical thread envelopes are NOT tap drill sizes.",11,ACCENT,True)
    notes([
        ("01   /   Opposed seats at S and P",[
            "P = (-33, +7) from S. Cover centres ±0.01 per axis.",
            "Both plates: Ø6.20 through, seat corner R0.08 max.",
            "Cover: Ø7 H7 from TOP, leave 0.30 ±0.02 bottom lip.",
            "Bridge: Ø7.08 ±0.01 from BELOW, leave 0.40 ±0.02."]),
        ("02   /   Clamp on four equal spacers",[
            "Bridge posts: ±0.03. Cover Ø2.24; countersink 90°",
            "from bottom to fit actual M2 x 12 heads flush.",
            "Seat flatness 0.02. Confirm 7 mm spacer spread <=0.02.",
            "Keep 0.04-0.16 upper axial relief. No thrust squeeze."]),
        ("03   /   Holes through cover, relative to S",[
            "Spring Ø1.30 at (-3,-7.5) ±0.05. Setup Ø2.20 at",
            "(-10,+11) ±0.03, used only while winding at infinity.",
            "Check Ø2 H7 parking stop before retaining."]),
        ("04   /   Carrier tapped from front at infinity",[
            "Local direction (+1,+1,0) from shaft toward rim.",
            "M1.6 x 0.35 through radial wall 1.50 above hub base.",
            "5 long flat point; deburr into Ø4 H7. No projection."])])
    page.showPage()
    header(8,"Vertical wall   /   input eccentric","C_yaw_carrier + C_input_eccentric     /     7075-T651     /     unassembled, free state. No hand fitting or custom pins.")
    page.drawImage(str(OUT/"mirror_stack.png"),34,197,width=427,height=285,preserveAspectRatio=True)
    text(39,179,"One piece    /    local +Y toward glass, Z0 underside",13,INK,True)
    text(39,151,"Disc top Z2.60. Centre glass 26 x 10 on X; lower edge Z2.80.",11,DIM)
    text(39,131,"Full-width 24 wall; two 0.90 high lands at Z3.95 and 11.65.",11,DIM)
    text(39,111,"Free land step 0.0073 nominal; upper land further from glass.",11,DIM)
    text(39,91,"Check loaded flatness before bonding. No pressure on glass.",11,ACCENT,True)
    notes([
        ("01   /   One-piece carrier, not a thin hinge",[
            "Ø4 H7 at origin. Radial lock per p.7. R0.4 roots.",
            "Wall 1.50 ±0.02; through-side gap 1.50; post 2.80.",
            "Tap V from rear M1.6 x 0.35 at X0 Z14.60 ±0.02.",
            "Through post only. Flat point x 5 reaches wall."]),
        ("02   /   H eccentric, shank datum",[
            "Ø4.994 ±0.002 x 2.40 under Ø6.40 x 2.50 cap.",
            "Ø2 H7 through, offset 0.100 ±0.005 along +X.",
            "Slot along X through cap top, 0.80 wide x 0.80 deep.",
            "Identify +X end; aim toward pivot at neutral."]),
        ("03   /   H lock in rocker, p.2",[
            "From +Y into B, X -60.10, Z1.25 ±0.02 from bottom.",
            "Tap M1.6 x 0.35 through near wall only; clean exit.",
            "Flat point x 3. Free cap rotation before locking."]),
        ("04   /   Verify in the fixture",[
            "All threads are envelopes. Check set screw contact.",
            "Gauge actual parts; see inspection_template.csv."])])
    page.showPage()
    page.save()


if __name__=="__main__":
    individual_drawings()
    card()
    drawings()
    pin_card()
    adjustment_card()
    with ZipFile(OUT/"Quote_pack.zip","w",ZIP_DEFLATED) as pack:
        for path in sorted(ORDER.rglob("*")):
            if path.is_file() and not path.name.startswith("."):
                pack.write(path,path.relative_to(ORDER))
        for name in ["cam_profile.csv","pa12_audit.json"]:
            pack.write(OUT/name,name)
