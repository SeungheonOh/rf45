"""Cut the actual Ø82 assembly at a strap gap and through an inner fastener."""
import cadquery as cq
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from mechanism import CFG


def section_sheet(parts,path):
    spec = CFG.flange_study
    study = CFG.sleeve_study
    nuts = "A_M3_nut_0" in parts
    dark,accent = "#193548","#A84919"
    page = Canvas(str(path),pagesize=A4,invariant=True)
    page.setTitle("TOYO / 65   |   Four-hole light sleeve")

    def label(left,down,text,size=9,color=dark,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(text,face,size)/mm<200,text
        page.setFont(face,size)
        page.setFillColor(HexColor(color))
        page.drawString(left*mm,A4[1]-down*mm,text)

    def cut(top,height,scale,start,lower,angle):
        page.saveState()
        window = page.beginPath()
        window.rect(15*mm,A4[1]-(top+height)*mm,180*mm,height*mm)
        page.clipPath(window,stroke=0)
        page.setFillColor(HexColor("#F2F6F8"))
        page.drawPath(window,stroke=0,fill=1)
        fills = {"B_dark_chamber":"#F0DFBE","C_saddle":"#A4B7C3","D_gap_seal_right":"#D4DFE5",
                 "D_upper_arm":"#96A9B9","A_female_M65x1_envelope":"#BACAD5",
                 "A_male_M65x1_envelope":"#40586B","A_rear_cell":"#647A8C","A_light_sleeve":"#E48A47"}
        if angle:
            fills.update({name:"#C8A463" for name in parts if name.startswith("B_flange_insert_")})
            if nuts:
                fills.update({"A_M3_nut_0":"#F2C469","A_M3_screw_0":"#7793A9"})
        for name,fill in fills.items():
            solid = parts[name][0].rotate((0,0,0),(0,1,0),angle)
            if solid.BoundingBox().zmin>0 or solid.BoundingBox().zmax<0:
                continue
            wires = cq.Workplane("XY").newObject([solid]).section(.001).wires().vals()
            if not wires:
                continue
            outline = page.beginPath()
            for wire in wires:
                for index,vertex in enumerate(wire.sample(.002)[0]):
                    trace = outline.lineTo if index else outline.moveTo
                    trace((15+scale*(vertex.y-start))*mm,A4[1]-(top+height-scale*(vertex.x-lower))*mm)
                outline.close()
            page.setStrokeColor(HexColor(dark))
            page.setFillColor(HexColor(fill))
            page.setLineWidth(.45)
            page.drawPath(outline,stroke=1,fill=1,fillMode=0)
        page.restoreState()

    title = "FLARED SLEEVE + M3 NUTS" if nuts else "FOUR-HOLE SLEEVE"
    label(15,15,f"TOYO   /   65      +      {title}     /     Ø82 STUDY",9,dark,True)
    label(15,27,"Inside the M65 mount",19,dark,True)
    label(15,35,"Film at left, lens at right. Orange: one removable metal part. Smooth thread envelopes. Not a cutting template.")
    label(15,46,"01    /    Through a grip gap",11,accent,True)
    cut(50,82,4.8 if nuts else 10.5,25 if nuts else 38,26,0)
    nose = f"Ø{study.tube_OD:g} outside, Ø{study.tube_ID:g} clear. The nose enters the fixed bore by {study.engagement:.2f} mm."
    label(15,140,nose+(" Dry seat outside the nuts." if nuts else " No foam or additional screws."),10,dark,True)
    label(15,147,f"Nominal radial gaps: {(spec.male_bore-study.tube_OD)/2:.2f} to the assumed Ø{spec.male_bore:g} bore and {(study.tube_ID-CFG.taking.rear_cell_diameter)/2:.2f} to the rear cell. Check rotation, runout and both focus stops.")
    label(15,159,"02    /    Through the bolt circle",11,accent,True)
    if nuts:
        cut(163,99,8,35,30,spec.clock_deg)
        label(15,270,"Gold: M3 full nut. Orange: flared sleeve. Blue: M3 x 12 screw. The fork and grip are each 1.5 mm.",10,dark,True)
        label(15,277,"Assumed 90 degree seat, 0.10 mm below the front face. Check the purchased flange before buying screws.")
    else:
        cut(163,99,6.4,31,26,spec.clock_deg)
        label(15,270,f"Seat the Ø{study.rim_radius*2:g} rim in its {study.rim_thickness:.2f} mm pocket. The fork, grip and flange keep their original positions.",10,dark,True)
        label(15,277,"Gold: blind M4 insert. The head seat is unresolved. Do not pick screws from this section or the old order files.")
    label(15,287,"HOLD    /    Verify register, actual thread reach, near-focus corners and fog on film before release.",9,accent,True)
    page.save()
