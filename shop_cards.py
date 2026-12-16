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

from body import fork_sections
from mechanism import OUT, mount, output, pivot


folder = OUT/"order"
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
    page = Canvas(str(folder/"shop_cards.pdf"),pagesize=(840,595),invariant=True)
    page.setTitle("TOYO / 65    |    Matched parts")
    def label(left,top,text,size=11,color=ink,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(text,face,size)<826,text
        page.setFillColor(HexColor(color))
        page.setFont(face,size)
        page.drawString(left,595-top,text)
    def heading(index,title):
        label(30,36,"TOYO   /   65       +       STRAIGHT DRIVE",10,blue,True)
        label(661,36,f"RFQ     /     MM     /     {index:02d}   OF   03",10,orange,True)
        label(30,75,title,25,ink,True)
        page.setStrokeColor(HexColor("#B7CFDA"))
        page.line(30,506,810,506)
        page.line(30,44,810,44)
        label(30,573,"QUOTE ONLY     /     Check mating samples before manufacture.   STEP and DXF control; these views are not to scale.",10,muted)
    def notes(left,top,title,lines):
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

    heading(1,"Rolling contact   /   three loose parts")
    plot(section("C_profile_cam",1),35,115,475,104,"#EFB280")
    plot(section("C_rocker",.32),35,276,306,179,"#F1D18E")
    plot(section("C_input_eccentric",2.99),371,292,103,103,"#B5CEDF")
    label(36,241,"CAM    /    underside of hook is the working face",10,orange,True)
    label(36,479,"ROCKER    /    pivot at local zero",10,orange,True)
    label(372,421,"H BUSH    /    slot",10,orange,True)
    notes(535,121,"C_profile_cam   /   6061-T6",[
        "2.15 thick. Spindle Ø4 H7 at local (0, 0).",
        "Setup Ø2.20 (-10, 11). Spring Ø1.30 (-5, 10).",
        "Hold working flank normal error within ±0.003",
        "after datum registration. Inspect cam_profile.csv.",
        "Continuous smooth edge; no rounding onto track.",
        "No laser finish. Require explicit shop acceptance."])
    notes(535,269,"C_rocker   /   7075-T651",[
        "2.50 thick. Pivot Ø4 H7. Bush Ø5 H7 at (30.85, 0).",
        f"Wheel Ø2 H7 at ({output.real:.5f}, {output.imag:.5f}).",
        "Tap radially M1.6 x 0.35 from side into Ø5 bore.",
        "Axis at 51° from +Y toward -X, mid-thickness."])
    notes(535,383,"C_input_eccentric   /   7075-T651",[
        "Ø4.994 shank nominal; match to Ø5 H7 bore.",
        "Select 0.004-0.020 total diametral clearance.",
        "Ø2 H7 center displaced -0.100 ±0.005 along X.",
        "Offset top slot 0.80 wide x 0.60 deep. Keep dry."])
    label(30,528,"Finished bore limits:   2.000-2.010      /      4.000-4.012      /      5.000-5.012      /      7.000-7.015.    Dimensions in mm.",10,muted)
    page.showPage()

    heading(2,"Bearing supports   /   do not swap counterbore depths")
    plot(section("C_flush_service_cover",1.6),30,120,475,122,"#C4DBE9")
    plot(section("C_bearing_bridge",.75),35,293,470,140,"#CAD4DA")
    label(31,262,"SERVICE COVER    /    section 1.60 above underside",10,blue,True)
    label(31,454,"BEARING BRIDGE    /    section 0.75 above underside",10,blue,True)
    notes(524,117,"C_flush_service_cover   /   6061-T6",[
        "2.00 floor. Keep two bosses up to 4.90 overall.",
        "Tap bosses M2.5 x 0.45 through. Check end relief.",
        "From above: Ø7 H7 x 1.70 deep; leave Ø6.20 ID lip.",
        "Stop Ø2 H7 (28.67622, 16.98357). Do not tap.",
        "Setup Ø2.20 (65, 11). Foot Ø1.30 (72, -7.5).",
        "Countersinks from below per finished STEP."])
    notes(524,269,"C_bearing_bridge   /   304 stainless",[
        "2.50 thick. Four M2 x 0.40 through taps.",
        "Both Ø7.08 reliefs enter from the underside.",
        "Rocker depth 1.60; mirror depth 2.10.",
        "Leave Ø6.20 ID shoulders. Four 7.00 spacers.",
        "Hold 0.10 nominal axial relief above each bearing;",
        "locate to actual shaft axes before retaining ODs."])
    notes(524,426,"C_yaw_carrier   /   7075-T651",[
        "Unloaded geometry. Ø4 H7 spindle. Two separate",
        "M1.6 x 0.35 taps: radial lock and vertical trim.",
        "Preserve both narrow mirror lands and open gap.",
        "Keep lock and V threads free of retaining compound."])
    label(31,502,f"Finder XY: rocker ({pivot.real:g}, {pivot.imag:g})  /  mirror (75, 0).",11,ink,True)
    label(31,525,"Assembled axis excursion allocation: 0.002 per pivot, under load.",10,muted)
    page.showPage()

    heading(3,"Hand forming   /   laser blanks, no cosmetic finish")
    report = json.loads((OUT/"checks"/"fabrication.json").read_text())["forming"]
    allowance = report["fork_bend_allowance_mm"]
    bend_z = fork_sections()[-1]
    origin,datum,scale = plot(flat("C_saddle"),32,108,342,246,"#C4DBE9")
    page.setStrokeColor(HexColor(orange))
    page.setDash(4,2)
    for offset in [bend_z,bend_z+allowance]:
        page.line(origin-48*scale,datum-offset*scale,origin+48*scale,datum-offset*scale)
    page.setDash()
    plot(flat("D_upper_arm"),32,387,342,135,"#E7D5B6")
    notes(399,123,"C_saddle   /   one fork   /   annealed 304",[
        "1.50 stock. DXF contains only cut geometry. Datum = main bore.",
        "Inner 4 x Ø3.40 on Ø72.50. Outer 4 x Ø4.50 on Ø92.00.",
        "Four pad bores Ø2.70: shop countersink Ø5.10 x 90° on the",
        "underside as formed. Confirm face with formed STEP before bending.",
        f"Bend 90° to rear; inside R{mount.bend_radius:.2f}, K {mount.bend_k:g}. Allowance {allowance:.3f}.",
        f"Flat tangent lines Y {-bend_z:.3f} and {-bend_z-allowance:.3f}.",
        "Orange lines are references, not etch or cut paths.",
        "Prove springback and pad seating on same-gauge stock."])
    notes(399,367,"D_upper_arm   /   two identical blanks   /   annealed 304",[
        "Laser only, 1.50 stock. Reverse the second blank. No CNC grip arms.",
        "Root pair Ø4.50. End Ø6.60. Twist opposite hands 90° on fixture.",
        "Use grip_stations.csv: upper strap and its width direction.",
        "Reflect Z for lower arm. Grip axis X 111, Y 66.60. Ends Z ±54.",
        "Neutral development is approximate: qualify a trial before cutting",
        "the pair. Keep the root plane flat and the screw heads clear."])
    page.save()


def rows(name):
    with (folder/name).open() as stream:
        return list(csv.DictReader(stream))


def package():
    manifest = rows("manifest.csv")
    parts = rows("hardware.csv")
    checks = OUT/"checks"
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
    assert focus["conditional_f4"]["within_limit"] and focus["residual_at_1.5x_flex_mm"]<.050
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
