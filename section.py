from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas
import cadquery as cq

from audit import OUT, read_parts


def draw_section():
    parts = read_parts("finder.step")
    cube = parts["C_cube"]
    origin = cube.Center()
    small = cube.distance(parts["C_NMN_blank"])
    rear = cube.distance(parts["C_L11191_blank"])
    page = Canvas(str(OUT/"optical_section.pdf"),pagesize=(960,598),invariant=True)
    page.setTitle("Toyo / 65   -   Rangefinder optical section")
    ink = "#193348"
    muted = "#445F74"
    accent = "#B74B20"
    def label(left,bottom,value,size=12,color=ink,bold=False):
        page.setFont("Helvetica-Bold" if bold else "Helvetica",size)
        page.setFillColor(HexColor(color))
        page.drawString(left,bottom,value)

    def coord(xpos,ypos):
        return 298+12.5*xpos,264+12.5*ypos

    def section(name,fill,stroke):
        view = cq.Workplane("XY").newObject([parts[name]]).section(origin.z+.001)
        path = page.beginPath()
        for wire in view.wires().vals():
            points = wire.sample(.001)[0]
            for index,point in enumerate(points):
                method = path.moveTo if index==0 else path.lineTo
                method(*coord(point.x-origin.x,point.y-origin.y))
            path.close()
        page.setFillColor(HexColor(fill))
        page.setStrokeColor(HexColor(stroke))
        page.setLineWidth(.85)
        page.drawPath(path,stroke=1,fill=1,fillMode=0)

    def note(height,xpos,ypos,title,lines):
        start = coord(xpos,ypos)
        page.setStrokeColor(HexColor(accent))
        page.setFillColor(HexColor(accent))
        page.setLineWidth(1.1)
        page.circle(*start,2.45,stroke=0,fill=1)
        page.line(*start,550,height)
        page.line(550,height,586,height)
        label(596,height-5,title,16,ink,True)
        for index,line in enumerate(lines):
            label(596,height-29-index*17,line,12,muted)

    label(36,553,"TOYO  /  65",13,muted,True)
    label(148,551,"Optical section",23,ink,True)
    label(596,553,"TOP VIEW    /    SCENE UP    /    MILLIMETRES",11,muted,True)
    page.saveState()
    clip = page.beginPath()
    clip.rect(36,52,530,462)
    page.clipPath(clip,stroke=0)
    section("C_shell_upper","#DFE7EF","#65839A")
    section("C_eye_surround","#D6AD6A","#956530")
    section("C_bezel","#BA7939","#BA7939")
    section("C_L6008_blank","#FFE8C6","#BA7939")
    for name in ["C_NMN_blank","C_L11191_blank","C_cube"]:
        section(name,"#ADE1E3","#34757D")
    for name in ["C_aux_shim_low","C_main_shim_low","C_main_shim_high"]:
        section(name,"#465F74","#32485B")
    page.setStrokeColor(HexColor("#366E7D"))
    page.setDash(5,4)
    page.line(*coord(-7.75,-7.75),*coord(7.75,7.75))
    page.line(*coord(0,-17),*coord(0,21))
    page.line(*coord(0,0),*coord(24,0))
    page.restoreState()
    label(210,444,"Ø37   /   MAIN PROXY",10,ink,True)
    label(215,318,"SPLITTER",10,ink,True)
    label(445,242,"TO MIRROR",10,muted,True)
    label(223,130,"PCX",10,ink,True)
    note(452,12.4,8.55,"Main negative   /   seat only",[
        "R23.025 seat and adjoining cone retained.",
        "Ø37.50 pocket for nominal Ø37 glass.",
        "The source has no main lens solid. Amber is",
        "a fit envelope, not a measured surface."])
    note(318,7.75+small/2,1.6,f"{small:.2f} mm   /   RF negative",[
        "Splitter side face to Ø13 blank.",
        "The edge ring fills this gap without the",
        "original 0.40 mm overlap."])
    note(183,3.2,-8-rear/2,f"{rear:.2f} mm   /   eyepiece",[
        "Splitter rear face to the flat PCX face.",
        "Curved side faces the eye."])
    label(596,80,"Teal: source-matched solids",12,"#34757D",True)
    label(596,59,"CAD dimensions, not measured optical performance.",11,muted)
    label(36,26,"Section through exported finder.step, 0.001 mm above the shell split. Dashed lines show optical axes and assumed diagonal.",10,muted)
    page.showPage()
    page.save()


if __name__=="__main__":
    draw_section()
