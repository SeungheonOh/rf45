"""Shop companions for the individual fabrication files; views are not templates."""
import csv
import json
import math
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED

import cadquery as cq
import ezdxf
from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from body import layout, support_sections, wall_sites
from infill import infill_report
from mechanism import CFG, OUT, drive, head_shift, mount, pivot
from mounting import return_point, sites, strip, strip_sections, top
from sourcing import budget


folder = OUT/"order"
individual = {"C_profile_cam":1,"C_rocker":.32,
              "C_flush_service_cover":1.6,"C_bearing_bridge":.75}
ink,blue,orange,muted = "#182F40","#376382","#AA551F","#4B6778"


def section(name,depth):
    solid = cq.importers.importStep(str(folder/"step"/(name+".step"))).val()
    section_plane = cq.Workplane("XY").newObject([solid]).section(depth)
    return [[(point.x,point.y) for point in wire.sample(.015)[0]] for wire in section_plane.wires().vals()]


def flat(name):
    doc = ezdxf.readfile(folder/"cut_mm"/(name+".dxf"))
    curves = []
    for entity in doc.modelspace():
        if entity.dxftype()=="CIRCLE":
            center = entity.dxf.center
            steps = (math.tau*index/100 for index in range(100))
            curves.append([(center.x+entity.dxf.radius*math.cos(angle),center.y+entity.dxf.radius*math.sin(angle))
                           for angle in steps])
        else:
            assert entity.closed
            curves.append(entity.get_points("xy"))
    return curves


def cards():
    specifications = {}
    page = Canvas(str(folder/"shop_cards.pdf"),pagesize=(840,595),invariant=True)
    page.setTitle("TOYO / 65    |    Matched parts")
    def label(left,top,text,size=11,color=ink,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(text,face,size)<826,text
        page.setFillColor(HexColor(color))
        page.setFont(face,size)
        page.drawString(left,595-top,text)
    def heading(index,title):
        label(30,36,"TOYO   /   65       +       DIRECT DRIVE",10,blue,True)
        label(661,36,f"RFQ     /     MM     /     {index:02d}   OF   03",10,orange,True)
        label(30,75,title,25,ink,True)
        page.setStrokeColor(HexColor("#B7CFDA"))
        page.line(30,506,810,506)
        page.line(30,44,810,44)
        label(30,573,"QUOTE ONLY     /     Check mating samples before manufacture.   Follow the manifest; these views are not to scale.",10,muted)
    def notes(left,top,title,lines):
        name = title.split()[0]
        if name in individual:
            specifications[name] = (title,lines)
        label(left,top,title,13,blue,True)
        for index,line in enumerate(lines):
            label(left,top+22+16*index,line,10.5)
    def plot(curves,left,top,width,height,fill):
        horizontal,vertical = zip(*(point for curve in curves for point in curve))
        scale = min(width/(max(horizontal)-min(horizontal)),height/(max(vertical)-min(vertical)))
        origin = left+width/2-scale*(min(horizontal)+max(horizontal))/2
        datum = 595-top-height/2-scale*(min(vertical)+max(vertical))/2
        path = page.beginPath()
        for curve in curves:
            for index,(east,north) in enumerate(curve):
                command = path.moveTo if index==0 else path.lineTo
                command(origin+east*scale,datum+north*scale)
            path.close()
        page.setStrokeColor(HexColor(ink))
        page.setFillColor(HexColor(fill))
        page.setLineWidth(.82)
        page.drawPath(path,stroke=1,fill=1,fillMode=0)
        return origin,datum,scale

    def plate_view(name,depth,left,top,width,height,fill):
        origin,datum,scale = plot(section(name,depth),left,top,width,height,fill)
        if name not in ("C_bearing_bridge","C_flush_service_cover"):
            return
        sites = [complex(*site) for site in CFG.cassette.posts] if name=="C_bearing_bridge" else wall_sites()[2:]
        page.saveState()
        page.setStrokeColor(HexColor(orange))
        page.setLineWidth(1.45)
        for site in sites:
            page.circle(origin+scale*site.real,datum+scale*site.imag,scale*1.55)
        page.restoreState()

    heading(1,"Sliding contact   /   two flat blanks")
    plot(section("C_profile_cam",1),35,115,475,104,"#EFB280")
    plot(section("C_rocker",.32),35,276,455,179,"#F1D18E")
    label(36,241,"CAM    /    curved underside is the running face",10,orange,True)
    label(36,479,"ROCKER    /    pivot at local zero",10,orange,True)
    notes(535,121,"C_profile_cam   /   5052",[
        "2.00 sheet. Spindle bond hole Ø4.15 at (0, 0).",
        "Spring hook Ø2 at (-65.50, 7.35); no pin here.",
        "Keep pierce starts and tabs off the running face.",
        "Check cam_profile.csv against STEP, not facets.",
        "Deburr and preserve the full running band.",
        "Do not straighten or polish away the rise."])
    notes(535,269,"C_rocker   /   5052",[
        "2.50 sheet. Pivot bond hole Ø4.15. No threads.",
        "Pin Ø2.15 at (-18.04133, -13.63); bond to arm.",
        "Right end R3.50 centered at (28, -14.5).",
        "Preserve arc and deburr both faces. No roller."])
    notes(535,389,"Qualification after calibration",[
        "Fixture axes within ±0.10 per relative coordinate.",
        "Combined contact residual 0.010 maximum.",
        "Not a standard laser tolerance; inspect as built."])
    label(30,528,"Bond holes are not running fits. Reject taper or dross that spoils fit. No tapped arm holes.   /   mm",10,muted)
    page.showPage()

    post_xy = [f"({east:g}, {north:g})" for east,north in CFG.cassette.posts]
    sizes = CFG.cassette
    seat = f"Ø{sizes.bush_OD:g} H7"
    limits = f"{sizes.bush_OD:.3f}-{sizes.bush_OD+sizes.bush_H7:.3f}"
    heading(2,"B6   /   matched bronze sleeve seats")
    plate_view("C_flush_service_cover",1.6,30,120,475,122,"#C4DBE9")
    plate_view("C_bearing_bridge",.75,35,293,470,140,"#CAD4DA")
    label(31,262,"SERVICE COVER    /    section 1.60 above underside",10,blue,True)
    label(31,454,"BEARING BRIDGE    /    section 0.75 above underside",10,blue,True)
    notes(524,117,"C_flush_service_cover   /   304 stainless",[
        f"{CFG.cassette.cover_thickness:.2f} flat laser sheet. No bosses.",
        "2 x Ø2.05 pilots: tap M2.5 x 0.45 THRU.",
        "Tap XY: (39, -6) and (53, -8). Only these tap.",
        f"Two {seat} through. Stop slot 2.10 wide.",
        "Four bridge clearances Ø2.24: NO threads.",
        "11 sinks from below, 90° Ø4.20 per STEP."])
    notes(524,269,"C_bearing_bridge   /   304 stainless",[
        f"{CFG.cassette.bridge:.2f} laser sheet. 4 x Ø1.60 tap pilots.",
        "Tap all four M2 x 0.40 THRU.",
        f"XY: {post_xy[0]}, {post_xy[1]},",
        f"{post_xy[2]}, {post_xy[3]} in STEP axes.",
        f"Both {seat} through; finish to {limits}.",
        "Keep spring notch open. Match cover bore pitch."])
    notes(524,426,"C_yaw_carrier   /   HP PA12 MJF",[
        "Print unloaded. No taps. Open slots 4.35 x 2.10.",
        "Clear V seat, 2.50 bores and 4.60 lock recess.",
        "Two M2 x 6 buttons and nuts 4.00 AF x 1.60.",
        "Gauge before bonding. Spindle 4 x 16 only."])
    label(31,502,f"Finder XY: rocker ({pivot.real:g}, {pivot.imag:g})  /  mirror (75, 0).",11,ink,True)
    label(31,525,"Check both shafts for free movement with bridge tightened. Target 0.10 total axial float per shaft.",10,muted)
    page.showPage()

    heading(3,"One shop bend   /   hand-formed grip straps")
    report = json.loads((OUT/"checks"/"fabrication.json").read_text())["forming"]["support"]
    allowance = report["reference_only_allowance_mm"]
    bend_z = support_sections()[-1]
    origin,datum,scale = plot(flat("C_saddle"),32,108,342,246,"#C4DBE9")
    page.setStrokeColor(HexColor(orange))
    page.setDash(4,2)
    half = report["width_mm"]*scale/2
    for offset in [bend_z,bend_z+allowance]:
        page.line(origin-half,datum-offset*scale,origin+half,datum-offset*scale)
    page.setDash()
    for offset,name in [(32,"D_upper_arm"),(209,"D_lower_arm")]:
        plot(flat(name),offset,377,162,117,"#E7D5B6")
        label(offset+39,512,name,10,blue,True)
    notes(399,123,"C_saddle   /   one centered support   /   304 stainless",[
        "Order formed STEP with C_saddle.pdf. Do not order the flat.",
        f"One {mount.support_width:g} wide 90° rearward bend. Stock {mount.strap:.2f}. No coating.",
        f"Inside R{mount.bend_radius:.2f} / outside R{mount.bend_radius+mount.strap:.2f}. Shop to develop for tooling.",
        "Inner 4 x Ø3.40 on Ø72.50 at 12/3/6/9. Outer 4 x Ø4.50 on Ø92.",
        "Pad: 4 x Ø2.70 through; countersink Ø5.10 x 90° from below.",
        f"Retain R{CFG.cassette.bush_relief_radius:.2f} rocker clearance with R3 edge blends on pad.",
        f"Flat only: estimated K {mount.bend_k:g}, allowance {allowance:.3f}. Not cut data.",
        f"Orange tangent lines Y {-bend_z:.3f} and {-bend_z-allowance:.3f} from main bore.",
        "Bench: check square, both pad ends and back clearance before fitting."])
    notes(399,367,"Grip straps   /   one of EACH   /   annealed 304",[
        "Laser only, 1.50 sheet. Different roots. Do not mirror the DXFs.",
        "Rear view: upper at 12 and 3; lower at 6 and 9. Root bores Ø4.50.",
        "End Ø6.60. Hand twist 90° in opposite directions on fixture.",
        "Use grip_stations.csv. Reflect Z only for the lower forming path.",
        f"Grip axis X 111, Y {layout.grip_axis:.2f}. Ends Z ±{CFG.grip.length/2:g}. Keep both roots flat.",
        "Neutral development is approximate. Qualify on scrap first."])
    page.save()

    for name,depth in individual.items():
        title,lines = specifications[name]
        page = Canvas(str(folder/"step"/(name+".pdf")),pagesize=(840,595),invariant=True)
        page.setTitle(title)
        label(30,36,"TOYO   /   65       +       RANGEFINDER",10,blue,True)
        label(612,36,"RFQ    /    ONE PIECE    /    MM",10,orange,True)
        label(30,75,title,22,ink,True)
        page.setStrokeColor(HexColor("#B7CFDA"))
        page.line(30,506,810,506)
        page.line(30,80,810,80)
        plate_view(name,depth,35,120,433,245,"#C4DBE9")
        label(36,393,f"XY SECTION   /   Z +{depth:g} from bottom of STEP   /   not to scale",10,blue,True)
        notes(493,130,"Functional requirements",lines)
        if name in ("C_profile_cam","C_rocker"):
            notes(493,302,"Flat blank, no threads",[
                "Sheet cut; report flatness and hole size.",
                "Hold relative XY within ±0.10 per coordinate.",
                "STEP controls running edge. DXF is a reference."])
            label(32,449,"No coating. Validate after deburring and assembly.",12,blue,True)
            label(32,474,"Combined normal residual after calibration: 0.010 mm maximum, including journal seating.",11)
        else:
            notes(493,302,"Laser DXF + shop finish to STEP",[
                "No tap holes in DXF. Drill orange sites per STEP.",
                f"Tap through. Finish Ø{sizes.bush_pilot:.2f} pilots to {seat}.",
                "Check flatness and matched centers as a pair."])
            label(32,449,"REV B6   /   4 x 6 x 4 bronze sleeves   /   HOLD FOR LOT FIT CHECK",12,blue,True)
            label(32,474,f"{seat}: {limits} THRU. STEP XY: ({pivot.real:g}, {pivot.imag:g}) and (75, 0). Report actual bore sizes and centers.",11)
        label(32,538,"Confirm ability to meet critical geometry before manufacture. No assembly or cosmetic processing.",11,orange,True)
        label(32,565,f"Use with {name}.step"+(" and cam_profile.csv." if name=="C_profile_cam" else "."),10,muted)
        page.save()

    page = Canvas(str(folder/"step"/"C_saddle.pdf"),pagesize=(840,595),invariant=True)
    page.setTitle("C_saddle   /   304 stainless   /   formed bracket")
    label(30,36,"TOYO   /   65       +       RF SUPPORT",10,blue,True)
    label(661,36,"RFQ     /     MM     /     01   OF   01",10,orange,True)
    label(30,75,"C_saddle   /   formed bracket",25,ink,True)
    label(524,73,f"1 pc    /    304 stainless    /    {mount.strap:.2f} sheet    /    bare",12,blue,True)
    page.setStrokeColor(HexColor("#B7CFDA"))
    page.line(30,506,810,506)
    page.line(30,44,810,44)
    arm = cq.importers.importStep(str(folder/"step"/"C_saddle.step")).val()
    def cut(plane,depth):
        wires = cq.Workplane(plane).newObject([arm]).section(depth).wires().vals()
        return [[plane.toLocalCoords(point).toTuple()[:2] for point in wire.sample(.005)[0]] for wire in wires]
    label(30,119,"01    /    UPRIGHT   +   THROUGH BORES",10,blue,True)
    label(324,119,"02    /    CENTER SECTION",10,blue,True)
    label(550,119,"03    /    PAD FROM BELOW",10,blue,True)
    plot(cut(cq.Plane.XZ(),-layout.box_front-mount.strap/2),30,145,245,242,"#C4DBE9")
    plot(cut(cq.Plane.YZ(),0),308,145,188,242,"#C4DBE9")
    label(316,139,"REAR",9,muted,True)
    label(448,139,"FRONT",9,muted,True)
    label(332,246,"90°",17,orange,True)
    label(332,264,f"R{mount.bend_radius:.2f} inside",10,ink)
    label(332,280,f"R{mount.bend_radius+mount.strap:.2f} outside",10,ink)
    pad_section = arm.BoundingBox().zmax-.15
    underside = cq.Plane((0,0,0),xDir=(1,0,0),normal=(0,0,-1))
    origin,datum,scale = plot(cut(underside,-pad_section),546,145,263,128,"#C4DBE9")
    page.setStrokeColor(HexColor(orange))
    for site in wall_sites():
        hole = site+head_shift
        page.circle(origin+hole.real*scale,datum-hole.imag*scale,2.55*scale)
    label(550,307,"4 x Ø2.70 THRU",11,blue,True)
    label(550,327,"Ø5.10 x 90° countersink this face",11,orange,True)
    label(550,347,"1.20 depth, 0.30 land nominal.",10.5)
    label(550,365,"Opposite face seats flat on finder.",10.5)
    label(550,383,f"R{CFG.cassette.bush_relief_radius:.2f} edge relief at rocker, R3 blends.",10.5)
    notes(30,423,"Mount face",[
        f"Main aperture Ø66.50. Lower arc R{layout.web_radius:.2f}.",
        "4 x Ø3.40 on Ø72.50 at 12/3/6/9.",
        "4 x Ø4.50 through on Ø92.00 PCD.",
        "Do not tap. Clocking per STEP."])
    notes(307,423,"Form once toward rear",[
        f"Centered bend span {mount.support_width:.2f}.",
        f"Pad top {bend_z+mount.bend_radius+mount.strap:.2f} above bore axis.",
        "Keep both seating surfaces flat.",
        "Use standard bend tolerances."])
    notes(550,423,"Quote as a single part",[
        "Shop to unfold with actual tooling.",
        "No coating or surface treatment.",
        "Remove burrs. Confirm countersinks",
        "and sheet bend before release."])
    label(30,573,"C_saddle.step controls geometry and hole positions.   Sections not to scale.   No flat DXF required.",10,muted)
    page.save()

    page = Canvas(str(folder/"step"/"A_pushrod.pdf"),pagesize=(840,595),invariant=True)
    page.setTitle("A_pushrod   /   304 stainless   /   single bend")
    label(30,36,"TOYO   /   65       +       LENS PICKUP",10,blue,True)
    label(661,36,"RFQ     /     MM     /     01   OF   01",10,orange,True)
    label(30,75,"A_pushrod   /   formed strip",25,ink,True)
    label(510,73,f"1 pc    /    304 stainless    /    {mount.strap:.2f} sheet    /    bare",12,blue,True)
    page.setStrokeColor(HexColor("#B7CFDA"))
    page.line(30,506,810,506)
    page.line(30,44,810,44)
    arm = cq.importers.importStep(str(folder/"step"/"A_pushrod.step")).val()
    bounds = arm.BoundingBox()
    label(30,117,"01    /    SECTION THROUGH SLOT CENTERS",10,blue,True)
    plot(cut(cq.Plane.YZ(),bounds.center.x),33,147,405,185,"#C4DBE9")
    label(32,140,"CONTACT EDGE",10,orange,True)
    label(352,140,"TAB",10,blue,True)
    label(58,212,f"Overall reach {bounds.ylen:.2f}",12,ink,True)
    label(58,233,f"Overall height {bounds.zlen:.2f}",12,ink)
    label(58,254,f"One 90° bend     /     R{mount.bend_radius:.2f} in     /     R{mount.bend_radius+mount.strap:.2f} out",11,ink)
    notes(475,124,"Cut and form, no threads",[
        f"Bend across {drive.tab_width:.2f} full width. Confirm tooling.",
        f"Taper to {strip.rail_width:.2f} at the square contact end.",
        f"Two {strip.slot_width:.2f} wide x {strip.slot_length:.2f} long through slots.",
        f"Slot centers {strip.levels[0]-strip.bottom:.2f} and {strip.levels[1]-strip.bottom:.2f} above foot end.",
        "Keep both slots centered on the strip. No taps."])
    notes(475,261,"Functional edge",[
        "Keep laser starts and tabs off the contact edge.",
        "Remove dross; preserve a straight, square edge.",
        "Do not round the face or twist the rail.",
        "Confirm bend and contact finish before release."])
    label(30,378,"02    /    FLAT REFERENCE ONLY    +    BEND TANGENTS",10,blue,True)
    curves = [[(-along,across) for across,along in curve] for curve in flat("A_pushrod")]
    origin,datum,scale = plot(curves,34,393,770,81,"#C4DBE9")
    allowance = json.loads((OUT/"checks"/"fabrication.json").read_text())["forming"]["pickup"]["reference_only_allowance_mm"]
    tangent = strip_sections()[-1]
    assert abs(bounds.zlen-(top-strip.bottom))<1e-4
    page.setDash(4,2)
    page.setStrokeColor(HexColor(orange))
    for offset in (tangent,tangent+allowance):
        page.line(origin+offset*scale,datum-drive.tab_width/2*scale,origin+offset*scale,datum+drive.tab_width/2*scale)
    page.setDash()
    label(34,504,"SLOTTED FOOT",10,blue,True)
    label(709,504,"CONTACT EDGE",10,orange,True)
    label(34,530,"Develop from formed STEP using shop tooling. Do not cut or mark orange lines. No coating, welding or assembly.",10.5)
    label(30,573,"A_pushrod.step controls.   Sections not to scale.   Verify one formed sample on camera before acceptance.",10,muted)
    page.save()

    page = Canvas(str(folder/"step"/"A_pickup_plate.pdf"),pagesize=(840,595),invariant=True)
    page.setTitle("A_pickup_plate   /   shutter connector")
    label(30,36,"TOYO   /   65       +       SHUTTER CONNECTOR",10,blue,True)
    label(661,36,"RFQ     /     MM     /     01   OF   01",10,orange,True)
    label(30,75,"A_pickup_plate   /   formed tab",23,ink,True)
    label(511,73,f"1 pc    /    304 stainless    /    {mount.plate:.2f} sheet    /    bare",12,blue,True)
    page.setStrokeColor(HexColor("#B7CFDA"))
    page.line(30,506,810,506)
    page.line(30,44,810,44)
    label(30,120,"01   /   FROM REAR     +     FLAT REFERENCE",10,blue,True)
    curves = [[(east,-south) for east,south in curve] for curve in flat("A_pickup_plate")]
    origin,datum,scale = plot(curves,34,146,356,345,"#C4DBE9")
    allowance = math.pi/2*(mount.bend_radius+mount.bend_k*mount.plate)
    page.setDash(4,2)
    page.setStrokeColor(HexColor(orange))
    for height in (mount.return_tangent,mount.return_tangent+allowance):
        points = []
        for along in (mount.return_start,mount.return_end):
            point = return_point(along,height)
            points.extend([origin+scale*point.real,datum+scale*point.imag])
        page.line(*points)
    page.setDash()
    label(34,525,"Orange: tangent lines only. Bend away from viewer.",10,orange,True)
    label(425,120,"02   /   NORMAL TO BEND     +     FORMED",10,blue,True)
    arm = cq.importers.importStep(str(folder/"step"/"A_pickup_plate.step")).val()
    arm = arm.translate((0,0,-mount.return_tangent)).rotate((0,0,0),(0,1,0),mount.return_angle)
    section_curves = cut(cq.Plane.YZ(),(mount.return_start+mount.return_end)/2)
    plot(section_curves,424,144,103,140,"#C4DBE9")
    label(538,173,"Lower edge toward lens / shutter",12,orange,True)
    label(538,196,f"{mount.return_height:.2f} forward from front flat",11)
    label(538,216,f"90° inside R{mount.bend_radius:.2f}  /  bend length {mount.return_end-mount.return_start:.2f}",11)
    label(538,236,"No weld, taps or countersinks.",11)
    notes(425,323,"Datum: bore centre on rear seating face",[
        f"Ø{mount.copal_bore:.2f} through. Leave seating annulus flat, free of burrs.",
        f"2 x Ø2.20 through, X +{head_shift.real+drive.tab_x:.2f} from rear.",
        f"Z +{strip.levels[0]:.2f} and +{strip.levels[1]:.2f}. Preserve bend relief.",
        "Do not place laser starts on bore or hole walls.",
        f"Verify {mount.plate:.2f} ±0.05 sheet; report measured stock thickness.",
        "Check for rocking on bare adapter before acceptance.",
        "Confirm tooling and control clearance on first article."])
    label(30,573,"A_pickup_plate.step controls. Shop to unfold. This is not a threaded M65 board. Views not to scale.",10,muted)
    page.save()


def rows(name):
    with (folder/name).open() as stream:
        return list(csv.DictReader(stream))


def package():
    budget()
    infill_report()
    for guide in ("budget.csv","budget.md","assembly.md","readiness.md","rf_sourcing.md","infill.md","jlc_inquiry.txt",
                  "spring_section.png","quote_review.md","screw_sources.md","register_audit.md",
                  "camera_audit.md","fit_requirements.md"):
        assert (folder/guide).stat().st_size>0,guide
    manifest = rows("manifest.csv")
    parts = rows("hardware.csv")
    checks = OUT/"checks"
    for name,expected in (("D_upper_arm",sites[:2]),("D_lower_arm",sites[2:])):
        item, = [row for row in manifest if row["part"]==name]
        assert item["qty"]=="1" and item["quote_file"]==f"cut_mm/{name}.dxf"
        blank = ezdxf.readfile(folder/item["quote_file"])
        holes = blank.modelspace().query("CIRCLE")
        roots = {(round(hole.dxf.center.x,6),round(hole.dxf.center.y,6)) for hole in holes
                 if abs(2*hole.dxf.radius-layout.pattern.clearance_hole)<1e-5}
        assert len(holes)==3 and roots==set(expected),(name,roots,expected)
    assert all(len(row)==5 and None not in row for row in parts)
    actual = Counter(row["thread"] for row in rows("heatsets.csv"))
    required = Counter()
    for item in parts:
        if "heat-set" in item["nominal_spec_mm"]:
            count = int(item["qty"])*(2 if item["system"]=="per chamber" else 1)
            required[item["nominal_spec_mm"].split()[0]] += count
    assert actual==required,(actual,required)
    for row in manifest:
        reference = row["reference_not_second_order"]
        if reference:
            assert (folder/reference).is_file()
        assert sha256((folder/row["quote_file"]).read_bytes()).hexdigest()==row["sha256"]
    confirmed = {row[key] for row in manifest for key in ("quote_file","reference_not_second_order")}
    assert not [path for path in folder.rglob("*") if path.suffix in (".step",".stl",".dxf") and
                str(path.relative_to(folder)) not in confirmed]
    focus = json.loads((checks/"accuracy.json").read_text())
    assert focus["limits"]["maximum_um"]<=focus["limits"]["target_um"]==50
    assert focus["contour"]["offset"]["drop_mm"]==0
    assert focus["performance"]["post_and_link_scatter"]["0.2"]["min_return_gf"]>=10
    for name in ("C_saddle","A_pushrod","A_pickup_plate",*individual):
        formed, = [row for row in manifest if row["part"]==name]
        assert formed["quote_file"]==f"step/{name}.step" and formed["qty"]=="1"
        with ZipFile(OUT/(name+".zip"),"w",ZIP_DEFLATED) as bundle:
            for suffix in ("step","pdf"):
                part = folder/"step"/f"{name}.{suffix}"
                bundle.write(part,part.name)
            if name in individual:
                suffix = "_laser_blank" if name in ("C_bearing_bridge","C_flush_service_cover") else ""
                bundle.write(folder/formed["reference_not_second_order"],name+suffix+".dxf")
            if name=="C_profile_cam":
                bundle.write(folder/"cam_profile.csv","cam_profile.csv")
    archive = OUT/"production.zip"
    with ZipFile(archive,"w",ZIP_DEFLATED) as bundle:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and not path.name.startswith("."):
                bundle.write(path,path.relative_to(folder))
    with ZipFile(archive) as bundle:
        assert bundle.testzip() is None
        for row in manifest:
            assert sha256(bundle.read(row["quote_file"])).hexdigest()==row["sha256"]
    print(len(manifest),"quote rows;",actual,"in both builds combined")


if __name__=="__main__":
    cards()
    package()
