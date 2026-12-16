"""Print-size dry seal patterns and enlarged section through the actual joint."""
import cadquery as cq
import ezdxf
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from audit import read_parts
from dry_seals import frame_outline, throat_check
from mechanism import OUT


ink = "#193548"
muted = "#45647D"
accent = "#A4471C"


def sectors(joint):
    profiles = []
    for side in ("left","right"):
        part = joint["D_gap_seal_"+side]
        face = cq.Workplane(obj=part).faces(">Y").val()
        assert len(face.Wires())==1
        points = [(vertex.x,vertex.z) for vertex in face.outerWire().sample(.001)[0]]
        area = abs(sum(first[0]*last[1]-last[0]*first[1]
                       for first,last in zip(points,points[1:]+points[:1])))/2
        assert abs(area-face.Area())<.1
        profiles.append(points)
    return profiles


def write_dxf(name,profiles):
    target = OUT/"order"/"seal_templates"
    target.mkdir(exist_ok=True)
    path = target/(name+".dxf")
    doc = ezdxf.new("R2010",units=ezdxf.units.MM)
    for profile in profiles:
        doc.modelspace().add_lwpolyline(profile,close=True)
    doc.saveas(path)
    saved = ezdxf.readfile(path)
    assert saved.units==ezdxf.units.MM and len(saved.modelspace())==2
    assert all(item.closed for item in saved.modelspace())


def draw(layout):
    spec = layout.pattern
    collar,frame = spec.collar,spec.rear_frame
    joint = read_parts("M65_grip_stack.step")
    throat = throat_check(layout)["mm"]
    assert "A_throat_seal" not in joint
    assert abs(joint["B_dark_chamber"].BoundingBox().ymax-throat["tip_y"])<1e-5
    profiles = {"rear_frame":[frame_outline(frame,side,True) for side in (1,-1)],
                "grip_sectors":sectors(joint)}
    fixed = ezdxf.options.write_fixed_meta_data_for_testing
    try:
        ezdxf.options.write_fixed_meta_data_for_testing = True
        for name,profile in profiles.items():
            write_dxf(name,profile)
    finally:
        ezdxf.options.write_fixed_meta_data_for_testing = fixed
    page = Canvas(str(OUT/"order"/"dry_seals.pdf"),pagesize=A4,invariant=True)
    page.setTitle("Toyo / 65   |   Dry light seals   |   Ø82 fit study")
    def label(left,top,text,size=9,color=ink,bold=False,center=False):
        font = "Helvetica-Bold" if bold else "Helvetica"
        width = page.stringWidth(text,font,size)/mm
        start = left-width/2 if center else left
        assert start>9 and start+width<201,text
        page.setFillColor(HexColor(color))
        page.setFont(font,size)
        page.drawString(start*mm,A4[1]-top*mm,text)
    def line(left,top,right,bottom,color=muted):
        page.setLineWidth(.55)
        page.setStrokeColor(HexColor(color))
        page.line(left*mm,A4[1]-top*mm,right*mm,A4[1]-bottom*mm)
    def header(title,index):
        label(14,15,"TOYO   /   65      +      Ø82 MOUNT STUDY",9,muted,True)
        label(175,15,f"0{index}    /    02",9,muted,True)
        label(14,27,title,19,ink,True)
    def pattern(name,left,top):
        page.setStrokeColor(HexColor(ink))
        page.setLineWidth(.28)
        for profile in profiles[name]:
            path = page.beginPath()
            for index,(horizontal,vertical) in enumerate(profile):
                method = path.lineTo if index else path.moveTo
                method((left+horizontal)*mm,A4[1]-(top-vertical)*mm)
            path.close()
            page.drawPath(path)
    header("Dry seals   /   full-size patterns",1)
    label(14,35,"A4, 100%, no scaling. Check both axes. Cut opaque, soft, non-shedding foam. No adhesive. All sizes in mm.",9,accent)
    pattern("rear_frame",105,98)
    label(105,90,"01     REAR FRAME",11,muted,True,True)
    label(105,99,f"One per back   /   {frame.free:.2f} sheet   /   {frame.depth:.2f} seated",10,ink,False,True)
    label(105,107,"Keep all eight wider tabs. Cut the inner contour first.",9,ink,False,True)
    label(105,114,"Do not splice four strips at the corners.",9,ink,False,True)
    pattern("grip_sectors",152,208)
    label(16,192,"M65    /    No ring to cut",12,ink,True)
    line(16,198,91,198)
    label(16,207,f"The printed wall stands {collar.height:.2f} above the seat.")
    label(16,214,"Keep the tip clear of the helicoid and flange.")
    label(16,221,"Do not put foam under a metal seating face.")
    label(16,232,"See the section and fit checks on page 2.",9,accent,True)
    label(152,201,"02     GRIP",10,muted,True,True)
    label(152,210,f"{spec.sector_free:.2f} sheet   /   one pair",9,ink,False,True)
    label(152,217,"Secondary shields only",8.5,ink,False,True)
    for left,top,right,bottom in [(16,267,66,267),(17,72,17,122)]:
        line(left,top,right,bottom)
        across,down = (0,2) if top==bottom else (2,0)
        for horizontal,vertical in ((left,top),(right,bottom)):
            line(horizontal-across,vertical-down,horizontal+across,vertical+down)
    label(16,275,"50 mm check, both bars",9,muted,True)
    label(83,267,"Check the mating surfaces before cutting.",10,accent,True)
    label(83,275,"The STEP shows seated seals. This page shows free cuts.")
    page.showPage()

    header("M65   /   non-contact light trap",2)
    label(14,36,"Enlarged axial section through a strap gap. Chamber at left, lens at right. Not a cutting template.",9,muted)
    page.saveState()
    window = page.beginPath()
    window.rect(14*mm,A4[1]-142*mm,182*mm,97*mm)
    page.clipPath(window,stroke=0)
    def point(axial,radius):
        return (14+18*(axial-layout.box_front+1.2))*mm,A4[1]-(142-18*(radius-29))*mm
    for name,fill in [("B_dark_chamber","#F0DFBE"),("C_saddle","#A8BDC9"),("D_gap_seal_right","#D5DEE2"),
                      ("A_female_M65x1_envelope","#B5C7D5"),("A_male_M65x1_envelope","#344E63")]:
        wires = cq.Workplane("XY").newObject([joint[name]]).section(.001).wires().vals()
        assert wires,name
        path = page.beginPath()
        for wire in wires:
            for index,vertex in enumerate(wire.sample(.002)[0]):
                method = path.lineTo if index else path.moveTo
                method(*point(vertex.y,vertex.x))
            path.close()
        page.setStrokeColor(HexColor(ink))
        page.setFillColor(HexColor(fill))
        page.setLineWidth(.55)
        page.drawPath(path,stroke=1,fill=1,fillMode=0)
    page.setDash(4,3)
    page.setStrokeColor(HexColor(accent))
    behind = (throat["ledge_y"]+layout.grip_face)/2
    ahead = (throat["tip_y"]+throat["spigot_end_y"])/2
    between = (collar.tip_radius+collar.thread_clear_diameter/2)/2
    path = page.beginPath()
    path.moveTo(*point(behind,33.2))
    for station,radius in [(behind,between),(ahead,between),(ahead,spec.male_bore/2)]:
        path.lineTo(*point(station,radius))
    page.setLineWidth(1.25)
    page.drawPath(path)
    page.restoreState()
    for name,station,radius,color in [("Fork",layout.box_front+.75,33.8,ink),
                                      ("Filler",layout.grip_rear+.75,33.8,ink),
                                      ("M65 flange",layout.grip_face+2.5,33.8,ink),
                                      ("Lip",layout.box_front+1.15,31.9,ink),
                                      ("Tip",(throat["ledge_y"]+throat["tip_y"])/2,30.85,ink),
                                      ("Fixed spigot",throat["spigot_end_y"]+1.9,31.1,"#FFFFFF")]:
        horizontal,vertical = point(station,radius)
        label(horizontal/mm,(A4[1]-vertical)/mm+1,name,9,color,True,True)
    label(14,154,"Orange: the clearance turns twice. This is an air path, not a light ray.",11,accent,True)
    label(14,162,"Smooth Ø65 thread envelopes shown. A direct shadow does not rule out reflections or light through the print.")
    label(14,177,"01     /     Measure the entire circumference before assembly",11,muted,True)
    label(14,185,f"Trial: {throat['flange_overlap']:.2f} overlap inside the flange, {throat['tip_to_spigot']:.2f} gap to the spigot, {throat['ledge_to_flange']:.2f} ledge clearance. Check the lead-in and runout.")
    label(14,192,f"Tip Ø{2*collar.tip_radius:.2f} inside assumed Ø{collar.thread_clear_diameter:.2f} thread crests: {throat['tip_to_thread_crest']:.2f} radial. Verify clearance with the grip loaded and through focus.")
    label(14,199,"Gap = fork + grip + flange - male reach - lip height. A 4 mm flange with 4 mm reach hits the lip. Do not force.")
    label(14,214,"02     /     Fit dry, never shim the hard faces",11,muted,True)
    label(14,222,"Set the two shields in the grip gaps. Leave the printed lip bare. The metal stack sets register, never the lip.")
    label(14,229,"Hand-seat the helicoid without glass. Stop for any rubbing, loss of overlap, increased seating height or loose insert.")
    label(14,236,"Seat the rear frame in its groove. Confirm a continuous witness on both faces, free loading and unchanged register.")
    label(14,251,"03     /     Test with film before use",11,muted,True)
    label(14,259,"Use a capped lens and a dark control. Illuminate each seam with the slide out; vary focus and grip load.")
    label(14,266,"Test both Toyo faces and the Lomo back separately. Reject any localized fog or change after reseating.")
    line(14,275,196,275)
    label(14,284,"FIT STUDY ONLY     /     No guarantee of foam force, opacity, hardware fit or full-frame coverage.",9,accent,True)
    page.save()


if __name__=="__main__":
    from flange_fit import trial_layout
    draw(trial_layout())
