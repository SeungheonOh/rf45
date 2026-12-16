"""Uncoated loose parts and stock RF hardware, 15 December 2026; not a live repricer."""
import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas


OUT = Path(__file__).resolve().parent / "output"
DATE = "2026-12-15"
SOURCES = {
    "JLC3DP": "https://jlc3dp.com/3d-printing-quote",
    "JLCCNC": "https://jlccnc.com/cnc-machining-quote",
    "JLC sheet": "https://jlccnc.com/sheet-metal-quote",
    "SendCutSend": "https://app.sendcutsend.com/customer",
    "MISUMI": "https://us.misumi-ec.com/vona2/detail/110300255710/?HissuCode=MSHHM4-15",
    "Avid MR74": "https://www.avidrc.com/product/p/367/4x7x2-Open",
    "Avid RC": "https://www.avidrc.com/product/p/669/2x5x2-Open",
    "Bell Forest": "https://www.bellforestproducts.com/wood-dowels/selected/walnut-17719/",
    "Bend table": "https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines",
    "PA12-HP": "https://jlc3dp.com/help/article/pa12-hp-nylon",
    "3201PA-F": "https://jlc3dp.com/help/article/3201pa-f-nylon",
    "9600": "https://jlc3dp.com/help/article/photosensitive-9600-resin",
    "CNC limits": "https://jlccnc.com/help/article/cnc-machining-design-guideline",

    "NBK": "https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/lowsmallheadscrew/SECS/SECS-M4/SECS-M4-10/",
}
BUILDS = {"Toyo": ("Toyo",), "Lomo": ("Lomo",), "Both": ("Toyo", "Lomo")}


@dataclass(frozen=True)
class Line:
    scope: str
    part: str
    detail: str
    price: str
    source: str = ""
    capture: str = ""
    quantity: int = 1

    @property
    def basis(self):
        return "Historical instant" if self.capture else "Retail reference"

    def amount(self, build):
        copies = len(BUILDS[build]) if self.scope == "Each" else int(
            self.scope == "Shared" or self.scope in BUILDS[build])
        return Decimal(self.price) * copies


INSTANT = [
    Line("Shared", "C_shell_upper", "MJF, pre-trim cavity", "30.15", "JLC3DP", "newupperPA12"),
    Line("Shared", "C_shell_lower", "MJF, pre-bridge cavity", "24.02", "JLC3DP", "newlowerPA12"),
    Line("Shared", "C_saddle", '304 flat, 0.060" before forming', "13.92", "SendCutSend", "saddle"),
    Line("Shared", "C_rocker", '6061 flat, 0.100" pilot blank', "2.74", "SendCutSend", "rockerstock"),
    Line("Shared", "A_pickup_lensboard", "Q235, threads on; PDF attached", "35.05", "JLCCNC", "threadprice"),
    Line("Shared", "A_pushrod", "6061, blank, no M2 taps", "21.02", "JLCCNC", "pickup"),
    Line("Shared", "C_yaw_carrier", "6061, before trim and taps", "19.79", "JLCCNC", "fityaw"),
    Line("Shared", "C_flush_service_cover", "6061, prior bearing seats", "14.78", "JLCCNC", "fitcover"),
    Line("Shared", "C_bezel", "H59, 1.5 mm faceplate", "16.54", "JLCCNC", "brassplate"),
    Line("Shared", "C_eye_surround", "H59, 1.2 mm", "16.85", "JLCCNC", "brasseye"),
    Line("Shared", "C_window_surround", "H59, 1.2 mm", "15.00", "JLCCNC", "brasswindow"),
    Line("Shared", "C_profile_cam", "6061 stock, 37 x 26 x 3 only", "12.14", "JLCCNC", "camblank"),
    Line("Shared", "D_upper + lower arm", '304 laser, 0.060" pair, flip one', "8.02", "SendCutSend", "gripflat", 2),
    Line("Toyo", "B_dark_chamber", "MJF PA12-HP, natural gray", "117.75", "JLC3DP", "toyorecheck"),
    Line("Toyo", "B_pressure_frame", "6061, 3 mm", "8.38", "JLCCNC", "frame"),
    Line("Toyo", "B_pull_±1", "6061, pair of pull bars", "20.80", "JLCCNC", "pulls", 2),
    Line("Lomo", "L_short_chamber", "MJF PA12-HP, natural gray", "74.52", "JLC3DP", "lomo"),
    Line("Lomo", "L_keeper_±1", "304, pair of 1.5 mm keepers", "2.56", "JLC sheet", "keeperjl", 2),
]
RETAIL = [
    Line("Shared", "Mirror shaft", "MSHHM4-15, 4 h7 x 15", "2.54", "MISUMI"),
    Line("Shared", "Axis bearings", "MR74 open, 4 x 7 x 2; screen", "4.00", "Avid MR74", quantity=4),
    Line("Shared", "Rollers", "MR52 open, 2 x 5 x 2; screen pair", "2.00", "Avid RC", quantity=2),
    Line("Shared", "D_cylindrical_grip", 'Walnut blank, 1.5" diameter', "10.48", "Bell Forest"),
]
UNPRICED = [
    ("Shared","Drive","Final cam, rocker, cover, bridge, eccentric and carrier, including specified fits."),
    ("Shared","Return","Torsion spring or proven equivalent; verify travel, torque, hook shape and coil clearance."),
    ("Shared","Hardware","Remaining dowels, setup pin, four spacers, screws, inserts, retention and locking supplies."),
    ("Shared","Optical mounts","Gasket, PET edge spacer, mirror adhesive, light seals and packing."),
    ("Shared","Front","Current pickup, M65 thread fit, low-profile flange screws and grip-end inserts."),
    ("Shared","Printed parts","Changed inlet holes, shell geometry and pilot coupon need a fresh upload."),
    ("Toyo","Spring frame","Four shoulder screws, springs and pads. Verify real holder before cutting."),
    ("Lomo","Back","Four M3 button screws and seal stock. Verify actual slots and clearance."),
]
OTHER = [
    Line("Toyo","B_dark_chamber","MJF, relieved","65.95","JLC3DP","liteTPA12"),
    Line("Lomo","L_short_chamber","MJF, relieved","50.95","JLC3DP","liteLPA12"),
    Line("Toyo","B_dark_chamber","3201PA-F, original","85.72","JLC3DP","sls3201"),
    Line("Lomo","L_short_chamber","3201PA-F, original","54.25","JLC3DP","fullLSLS"),
    Line("Toyo","B_dark_chamber","3201PA-F, relieved","48.01","JLC3DP","liteTSLS"),
    Line("Lomo","L_short_chamber","3201PA-F, relieved","37.09","JLC3DP","liteLSLS"),
    Line("Toyo","B_dark_chamber","9600 SLA, relieved","15.16","JLC3DP","liteTSLA"),
    Line("Lomo","L_short_chamber","9600 SLA, relieved","11.71","JLC3DP","liteLSLA"),
    Line("Toyo","B_dark_chamber","Black SLA, relieved","40.43","JLC3DP","liteTblack"),
    Line("Lomo","L_short_chamber","Black SLA, relieved","31.24","JLC3DP","liteLblack"),
    Line("Shared","C_shell_upper","3201PA-F, upper","21.95","JLC3DP","newupperSLS"),
    Line("Shared","C_shell_lower","3201PA-F, lower","17.49","JLC3DP","newlowerSLS"),
    Line("Toyo","B_dark_chamber","9600 SLA, original","27.07","JLC3DP","fullTSLA"),
    Line("Lomo","L_short_chamber","9600 SLA, original","17.13","JLC3DP","fullLSLA"),
    Line("Excluded","A_pickup_lensboard","Q235, no thread selected","35.05","JLCCNC","board"),
    Line("Excluded","C_saddle","304, superseded fork layout","7.43","JLC sheet","fork"),
]
LINES = INSTANT + RETAIL
OPTIONS = {
    "Original PA12": [],
    "Relieved PA12": OTHER[:2],
    "Relieved SLS box, MJF head": OTHER[4:6],
    "Relieved SLS box + SLS head": OTHER[4:6]+OTHER[10:12],
}


def replace_parts(alternates):
    names = {line.part for line in alternates}
    return [line for line in INSTANT if line.part not in names]+alternates


def total(lines, build):
    return sum(line.amount(build) for line in lines)


def dollars(amount):
    return f"${amount:,.2f}"


def ledger():
    with (OUT/"costs.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["as_of","basis","scope","part_or_lot","quantity","historical_spec","source",
                         "line_USD","Toyo_USD","Lomo_USD","Both_USD","capture","url"])
        for line in LINES:
            writer.writerow([DATE,line.basis,line.scope,line.part,line.quantity,line.detail,line.source,
                             line.price,*(line.amount(build) for build in BUILDS),line.capture,SOURCES[line.source]])
        for scope,name,detail in UNPRICED:
            writer.writerow([DATE,"Requote / missing",scope,name,"",detail,*[""]*7])
    with (OUT/"options.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["route","build","historical_prints_USD","historical_other_lines_USD",
                         "retail_reference_USD","partial_reference_USD"])
        for route,alternates in OPTIONS.items():
            lines = replace_parts(alternates)
            for build in BUILDS:
                prints = total([line for line in lines if line.source=="JLC3DP"],build)
                writer.writerow([route,build,prints,total(lines,build)-prints,total(RETAIL,build),total(lines+RETAIL,build)])
                print(route,build,"reference only",dollars(total(lines+RETAIL,build)))


WIDTH, HEIGHT = 612, 864
INK, MUTED, BLUE, GOLD, LIGHT = "#152D3E", "#465B6B", "#285876", "#925318", "#EEF2F5"


def report(captures):
    document = Canvas(str(OUT / "costs.pdf"), pagesize=(WIDTH, HEIGHT))
    document.setTitle("TOYO / 65   |   Parts-only historical prices   |   " + DATE)

    def label(left, top, content, size=10, color=INK, bold=False, right=False, url=None):
        font = "Helvetica-Bold" if bold else "Helvetica"
        width = stringWidth(content, font, size)
        start = left-width if right else left
        assert start >= 28 and start+width <= WIDTH-28, content
        document.setFillColor(HexColor(color))
        document.setFont(font, size)
        document.drawString(start, HEIGHT-top, content)
        if url:
            document.linkURL(url, (start, HEIGHT-top-3, start+width, HEIGHT-top+size), relative=0)

    def band(top, height=19, color=LIGHT):
        document.setFillColor(HexColor(color))
        document.rect(35, HEIGHT-top-height, 542, height, stroke=0, fill=1)

    def heading(title):
        label(38, 33, "TOYO   /   65      +      ONE-OFF FABRICATION", 9, BLUE, True)
        label(574, 33, f"{DATE}     /     USD     /     {document.getPageNumber():02}", 9, MUTED, True, True)
        if title:
            label(38, 78, title, 26, INK, True)
        label(38, 841, "Loose parts + stock hardware    /    USD before freight and tax    /    No order placed. Confirm tolerances before release.",
              9, MUTED)

    def note(top, title, lines):
        label(38, top, title, 12, BLUE, True)
        for index, content in enumerate(lines):
            label(38, top+18+14*index, content, 10, MUTED)

    def links(top, keys):
        left = 38
        for key in keys:
            label(left, top, key, 10, GOLD, True, url=SOURCES[key])
            left += 20+stringWidth(key, "Helvetica-Bold", 10)

    heading("DIY parts    /    reference prices")
    label(38, 102, "Same optical head, lens pickup, support and grip. The two-back option includes a second chamber.", 10, MUTED)
    for index, name in enumerate(["camera", "lomo_rear"]):
        document.drawImage(str(OUT / (name+".png")), 38+index*272, HEIGHT-312,
                           width=264, height=192, preserveAspectRatio=True)
    label(38, 331, "01    /    TOYO   4 x 5", 9, BLUE, True)
    label(310, 331, "02    /    LOMOGRAFLOK   INSTAX WIDE", 9, BLUE, True)
    band(354, 25, INK)
    for pos,title in [(44,"BUILD"),(207,"SLS PRINTS"),(311,"OTHER PARTS"),(409,"RETAIL"),(565,"PARTIAL ONLY")]:
        label(pos,371,title,9,"#FFFFFF",True,pos!=44)
    parts = replace_parts(OPTIONS["Relieved SLS box + SLS head"])
    for index,build in enumerate(BUILDS):
        top = 400+index*32
        if index==2:
            band(top-20,31)
        prints = total([line for line in parts if line.source=="JLC3DP"],build)
        label(44,top,build,12,INK,True)
        for pos,value in [(207,prints),(311,total(parts,build)-prints),(409,total(RETAIL,build)),(565,total(parts+RETAIL,build))]:
            label(pos,top,dollars(value),11,BLUE,True,True)
    note(512,"Parts only    /    historical comparison, not a checkout total",[
        "Earlier submissions for relieved 3201PA-F chambers and SLS shells. Figures are not quotes for this revision.",
        "Other parts include alternative-vendor raw blanks. Some older parts changed material or geometry.",
        "One common head and front. Existing optics, helicoid, flange and backs excluded. No labor, freight or tax.",
        "Unpriced items on page 3 are missing, not zero. Do not buy a blank and a finished part for the same job.",
    ])
    note(613,"Print first only after checking your hardware",[
        "Use the kit coupon to select pilot sizes. Check the loaded back and your actual flange before ordering a box.",
        "Quote the current files individually. Never apply the insert process to a thermoset resin.",
    ])
    note(689, "Laser-cut grip pair: $8.02 total", [
        "Order the upper DXF twice at $4.01 each. Flip one and hand-form the pair. No paid bending or CNC grip arms.",
        "The 90-degree compound twist is not an exact flat development: use a fixture and verify one pair first.",
        "The board showed $35.05 with Threads = Yes and the PDF attached, unchanged from the unthreaded price.",
    ])
    links(784, ["JLC3DP", "JLCCNC", "JLC sheet", "SendCutSend", "Bend table", "CNC limits"])
    document.showPage()

    heading("Parts priced individually")
    label(38, 100, "Line amounts include the stated quantity. Click a vendor name to reopen its site. Evidence starts on page 5.", 10, MUTED)
    band(118, 21, INK)
    for pos, title in [(41, "SET"), (93, "PART"), (226, "QTY"), (254, "PROCESS / STOCK"), (412, "SOURCE"), (519, "P."), (571, "USD")]:
        label(pos, 132, title, 8, "#FFFFFF", True, pos == 571)
    for index, line in enumerate(INSTANT+RETAIL):
        top = 155+index*19
        if index % 2 == 0:
            band(top-13)
        label(41, top, line.scope, 9, MUTED)
        label(93, top, line.part, 9, INK, True)
        label(231, top, str(line.quantity), 9)
        label(254, top, line.detail, 9, MUTED)
        label(412, top, line.source, 9, GOLD, True, url=SOURCES[line.source])
        label(519, top, str(5+index//2) if line.capture else "-", 9, MUTED)
        label(571, top, dollars(Decimal(line.price)), 9, BLUE, True, True)
    note(594, "How to read the captures", [
        "Use the open dialog price, not the cart behind it. CNC is standard ISO 2768 medium. Only the board has",
        "threads selected. A calculator cannot verify a thread drawing, fit or shop capability. Get written confirmation.",
        "The pilot rocker blank leaves stock for its three bores. Measure actual gauge before cutting: nominal 0.100 in",
        "is 2.54 mm, not 2.50. Check flatness and finish stock. Likewise confirm 0.060 in sheet and the flange stack.",
    ])
    note(690, "Order by process, not by filename alone", [
        "Both fork prices are for the old layout. Requote the parallel-rail blank with four underside countersinks.",
        "The new 1.50 mm sheet folds to R1.25 inside, R2.75 outside. Confirm tooling and allowance on a coupon.",
        "The cam price covers blank stock only. Ask for H7 holes on individual parts, no fitting or pin grinding.",
        "Order one finished part OR a rough blank plus finishing. Remove overlapping charges in a final quote.",
    ])
    links(792, ["Bend table", "CNC limits"])
    document.showPage()

    heading("What still needs a price")
    note(116,"Do not add guesses",[
        "These are missing pieces or replacements for superseded prices, not an extra batch of parts.",
        "Use the actual line price for each part, including any specific features the supplier accepts.",
    ])
    for index,(scope,name,detail) in enumerate(UNPRICED):
        top = 198+index*51
        label(41,top,scope,10,MUTED)
        label(105,top,name,11,INK,True)
        label(41,top+18,detail,10,MUTED)
    note(620,"Home assembly",[
        "Install the inserts before the optics. Use a stock wood dowel and raw laser blanks for the grip.",
        "Only the tight fit parts need special dimensional acceptance. Standard online tolerance is not enough.",
        "Price the cam as a finished profile, not a rectangle. Request the bearing seats and tiny lock taps explicitly.",
        "No hourly rates, setup estimates or assumed spring prices are added.",
    ])
    links(732, ["NBK","Avid RC","Avid MR74","MISUMI","Bell Forest"])
    document.showPage()

    heading("Earlier chamber prices")
    note(110, "The 4 x 5 quote is for nylon volume, not an accidental solid block", [
        "The vendor reads 166 x 136 x 56.18 mm, 347.04 cubic cm, matching the mesh. $117.75 / 347.04 = $0.3393",
        "per cubic cm here. The independently uploaded lighter part, 194.38 cubic cm, returned $65.95 in PA12.",
        "Lomo falls from 219.62 to 150.17 cubic cm. Historical volumes; revised pilots need a new quote.",
    ])
    band(192,22,INK)
    for pos,title in [(42,"CHAMBER ONLY"),(288,"TOYO"),(389,"LOMO"),(564,"STATUS")]:
        label(pos,207,title,9,"#FFFFFF",True,pos!=42)
    for index,(name,pair,status) in enumerate([
            ("PA12 MJF original",[INSTANT[13],INSTANT[16]],"Baseline"),
            ("PA12 MJF relieved",OTHER[:2],"Validate loads / leaks"),
            ("3201PA-F SLS original",OTHER[2:4],"Material change"),
            ("3201PA-F SLS relieved",OTHER[4:6],"Material + wall change"),
            ("Black SLA relieved",OTHER[8:10],"Fit study"),
            ("9600 SLA original",OTHER[12:14],"Fit study"),
            ("9600 SLA relieved",OTHER[6:8],"Fit study")]):
        top = 232+index*21
        if index%2==0:
            band(top-14)
        label(42,top,name,10,INK,True)
        for pos,line in zip((288,389),pair):
            label(pos,top,dollars(Decimal(line.price)),10,BLUE,True,True)
        label(564,top,status,10,MUTED,right=True)
    band(396,22,INK)
    for pos,title in [(42,"ALL INSTANT LINE PRICES"),(340,"TOYO"),(452,"LOMO"),(564,"BOTH")]:
        label(pos,411,title,9,"#FFFFFF",True,pos!=42)
    for index,(name,alternates) in enumerate(OPTIONS.items()):
        top = 437+index*24
        label(42,top,name,10,INK,True)
        for pos,build in zip((340,452,564),BUILDS):
            label(pos,top,dollars(total(replace_parts(alternates),build)),10,BLUE,True,True)
    note(557,"What the cheaper print changes",[
        "Instant comparisons exclude retail and missing prices. See options.csv for parts-only subtotals.",
        "Both nylons list ±0.3 mm up to 100 mm and ±0.4% above. Neither delivers the ±0.040 loaded register as printed.",
        "The 9600 resin is unsuitable outdoors according to JLC. Do not assume a dark resin is opaque or stable.",
        "SLS 3201PA-F is a separate material selection, not a confirmed substitute for HP PA12.",
    ])
    note(681,"Test before ordering final hardware",[
        "The relief opens into the optical cavity for powder removal. Request a clean, raw print and inspect the ledges.",
        "Verify flange pullout, loaded register, dark-slide travel, fogging, internal reflections and stiffness under grip load.",
        "Choose one production material per part. Test the actual inserts and confirm supplier acceptance.",
    ])
    links(782,["JLC3DP","PA12-HP","3201PA-F","9600"])
    document.showPage()
    evidence = INSTANT+OTHER
    for index, line in enumerate(evidence):
        if index % 2 == 0:
            heading(None)
        top = 61+394*(index % 2)
        band(top-14, 22)
        label(41, top, line.source, 10, BLUE, True, url=SOURCES[line.source])
        label(125, top, line.part+"   x "+str(line.quantity), 10, INK, True)
        label(293, top, line.detail, 9, MUTED)
        label(477, top, "HISTORICAL", 8, GOLD, True)
        price = "Manual" if line.price == "Manual" else dollars(Decimal(line.price))
        label(571, top, price, 10, INK, True, True)
        image = captures / f"toyo-vendor-{line.capture}.png"
        if not image.exists():
            image = captures / f"evidence-{index:03d}.png"
        document.drawImage(str(image), 42, HEIGHT-top-368, width=528, height=354.52, preserveAspectRatio=True)
        if index % 2 == 1 or index == len(evidence)-1:
            document.showPage()
    document.save()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="Also render the PDF from the original individual quote screenshots")
    options = parser.parse_args()
    ledger()
    if options.captures:
        report(options.captures)
