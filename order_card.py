"""Print the current quote and a bench key for the insert test piece."""
import csv
from decimal import Decimal

from reportlab.lib.colors import HexColor
from reportlab.pdfgen.canvas import Canvas

from mechanism import OUT


folder = OUT/"order"
ink = "#183448"
blue = "#2D566B"
dim = "#496577"
light = "#EBF2F3"
accent = "#984620"


def card():
    with (folder/"jlc_quotes.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    with (folder/"coupon.csv").open() as stream:
        sizes = list(csv.DictReader(stream))
    page = Canvas(str(folder/"order_card.pdf"),pagesize=(612,792),invariant=True)
    page.setTitle("TOYO / 65   Parts only and pilot coupon")
    def line(left,top,content,size=10,color=ink,strong=False,right=False):
        face = "Helvetica-Bold" if strong else "Helvetica"
        width = page.stringWidth(content,face,size)
        assert 29<=(left-width if right else left)<=582-width,content
        page.setFillColor(HexColor(color))
        page.setFont(face,size)
        draw = page.drawRightString if right else page.drawString
        draw(left,792-top,content)
    def band(top,height,colour=light):
        page.setFillColor(HexColor(colour))
        page.rect(35,792-top-height,542,height,stroke=0,fill=1)
    def heading(number,title,desc):
        line(36,43,"TOYO    /    65      +      HOME ASSEMBLY",10,blue,True)
        line(576,43,"15 DEC 2026       /       "+number,10,dim,True,True)
        line(35,83,title,25,ink,True)
        line(36,107,desc,10,dim)
        band(744,1,dim)
        line(36,764,"HOLD   /   Both chambers, fork, grip straps, front and flange screws: see M65_fit.pdf before ordering.",9,accent,True)
    def amount(row,kind="standard"):
        return Decimal(row[kind+"_USD"])
    prints = [row for row in rows if row["site"]=="JLC3DP"]
    metal = [row for row in rows if row["site"]=="JLCCNC"]
    assert len(prints)==5 and len(metal)==6
    values = {row["part"]:amount(row) for row in prints}
    total = sum(amount(row,"economy") for row in metal)
    standard = sum(amount(row) for row in metal)
    heading("1 / 2","Individual parts  /  USD","Instant prices, quantity one. No labour allowance, extra finish, freight or tax. Not a complete camera price.")
    band(128,25,ink)
    line(44,145,"01     JLC3DP    /    SLS 3201PA-F    /    untapped",11,"#FFFFFF",True)
    line(566,145,"Standard",10,"#FFFFFF",True,True)
    names = {"00_heatset_coupon":"Pilot coupon only","B_dark_chamber_relieved":"Toyo chamber, relieved",
             "L_short_chamber_relieved":"Lomo chamber, relieved","C_shell_upper":"Upper finder","C_shell_lower":"Lower finder"}
    for index,row in enumerate(prints):
        top = 171+index*21
        if index%2==0:
            band(top-14,20)
        line(44,top,names[row["part"]],10,ink,True)
        line(271,top,row["status"].split(";")[0].replace("cm3","cm³"),10,dim)
        line(566,top,"$"+row["standard_USD"],10,blue,True,True)
    band(272,25,ink)
    line(44,289,"02     JLCCNC    /    six loose drive parts",11,"#FFFFFF",True)
    for pos,title in [(488,"Standard"),(566,"Economy")]:
        line(pos,289,title,10,"#FFFFFF",True,True)
    def cost(top,label,details,normal,slow):
        line(44,top,label,10,ink,True)
        line(250,top,details,10,dim)
        line(488,top,"$"+str(normal),10,dim,False,True)
        line(566,top,"$"+str(slow),10,blue,True,True)
    for index,row in enumerate(metal):
        top = 315+index*21
        if index%2==0:
            band(top-14,20)
        cost(top,row["part"],row["material"]+"    /    "+row["selected_tolerance_mm"]+" selected",amount(row),amount(row,"economy"))
    band(429,24)
    cost(445,"Drive subtotal","6 days   /   11 days",standard,total)
    line(36,476,"HOLD FOR DRAWING REVIEW",11,accent,True)
    line(36,494,"JLC accepted file uploads, not the fits. Verify H7, bearing shoulders, M1.6 taps and the mirror lands.",10,dim)
    line(36,510,"The cam needs ±0.003 mm on its working flank; the eccentric shank needs ±0.002. Neither is a menu fit.",10,dim)
    band(535,25,ink)
    line(44,552,"03     Pick one configuration",11,"#FFFFFF",True)
    line(417,552,"Housings only",10,"#FFFFFF",True,True)
    line(566,552,"+ drive and coupon",10,"#FFFFFF",True,True)
    common = values["C_shell_lower"]+values["C_shell_upper"]
    toyo = values["B_dark_chamber_relieved"]
    lomo = values["L_short_chamber_relieved"]
    for index,(label,back) in enumerate([("Toyo",toyo),("Lomo",lomo),("Both, shared finder once",toyo+lomo)]):
        top = 578+index*22
        if index%2==0:
            band(top-15,21)
        line(44,top,label,10,ink,True)
        line(417,top,"$"+str(common+back),10,dim,False,True)
        line(566,top,"$"+str(common+back+total+values["00_heatset_coupon"]),10,blue,True,True)
    line(36,660,"Partial only. Right column uses economy CNC. Do not add the older budget tables.",11,ink,True)
    line(36,682,"Excluded: front board, pickup, fork, laser grip arms, wood, trim, receiver hardware, pins, bearings,",10,dim)
    line(36,699,"fasteners, spring, seals, adhesives, tools and owned equipment. Actual tolerance review may change prices.",10,dim)
    line(36,720,"Use upload_list.csv for quantities, jlc_quotes.csv for options and hardware.csv for purchased parts.",10,dim)
    page.showPage()
    heading("2 / 2","Heat-set coupon  /  mm","Use the same nylon process as the housings. Verify your kit against the table before committing the main prints.")
    line(36,144,"01     HOLES UP     /     notch at upper left",12,blue,True)
    left,top,scale = 38,191,5.4
    page.setFillColor(HexColor(light))
    page.rect(left,792-top-36*scale,48*scale,36*scale,stroke=0,fill=1)
    page.setFillColor(HexColor("#FFFFFF"))
    page.circle(left,792-top,3*scale,stroke=0,fill=1)
    for index,size in enumerate(sizes):
        xpos = left+(6+12*index)*scale
        line(xpos-11,top-12,size["thread"],10,blue,True)
        for level,key in enumerate(["top","middle","bottom"]):
            centre = top+(6+12*level)*scale
            page.setFillColor(HexColor(blue if level==1 else dim))
            page.circle(xpos,792-centre,float(size[key])*scale/2,stroke=0,fill=1)
            line(xpos-10,centre+26,size[key],10,ink,True)
    for offset,value in enumerate(["48 × 36 × 9     /     diagram not to scale","Top row: pilot minus 0.10","Middle: design size, try this first","Bottom: pilot plus 0.10","Clean powder out before setting.","Start square. Stop flush. Let it cool.","Test pullout, spin and screw depth.","If nominal fails, revise pilot diameters.","Never scale the entire housing."]):
        line(322,206+offset*21,value,10,blue if offset in (0,2) else dim,offset in (0,2))
    band(409,25,ink)
    for xpos,title in [(44,"Size"),(103,"Length × OD"),(214,"Pilot"),(279,"Depth in part"),(422,"Count installed")]:
        line(xpos,426,title,10,"#FFFFFF",True)
    for index,size in enumerate(sizes):
        high = 454+index*24
        if index%2==0:
            band(high-15,22)
        depth = size["depth"] if index else "4 / 4.65 / 5.90"
        count = ["18 RF + 4 Toyo","4 RF fork","4 Lomo","4 per chamber"][index]
        for xpos,value in zip((44,103,214,279,422),(size["thread"],size["length"]+" × "+size["knurl_OD"],size["middle"],depth,count)):
            line(xpos,high,value,10,ink,xpos==44)
    line(36,562,"02     Before you order the housings",13,blue,True)
    for index,value in enumerate([
        "M2 depth: cover / bezel 4.00, Toyo guide 4.65, upper clamps 5.90. Coupon uses 4.00.",
        "Require no proud metal, no flash, a free screw tail and at least 0.30 floor clearance after setting.",
        "The coupon does not qualify chamber strength. Proof-test the grip and Lomo keeper seats separately.",
        "Chamber = 70.80 minus loaded film setback, fork, one grip sheet and flange-face to shutter shoulder.",
        "Measure the four-hole pattern and both stops. Check 14 mm translation without front rotation.",
        "Confirm the actual spring, roller contact and film-plane focus. Set locked H and infinity yaw together",
        "using a second near target. Recheck after closing, from both directions. See DIY.md for the full sequence."]):
        line(36,590+index*20,value,10,dim)
    page.showPage()
    page.save()


if __name__=="__main__":
    card()
