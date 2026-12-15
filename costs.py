"""One-off price snapshot for the camera exported at b652dd0; not a live repricer."""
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
    "ServoCity": "https://www.servocity.com/4mm-shaft-stainless-steel-100mm-length/",
    "Avid RC": "https://www.avidrc.com/product/p/669/2x5x2-Open",
    "Bell Forest": "https://www.bellforestproducts.com/wood-dowels/selected/walnut-17719/",
    "Bend table": "https://jlccnc.com/help/article/sheet-metal-fabrication-guidelines",
    "CNC limits": "https://jlccnc.com/help/article/cnc-machining-design-guideline",
    "Precise": "https://www.precisemachiningco.com/pricing/",
    "Saber": "https://www.sabertool.com/pricing",
    "O'Hare": "https://www.shop.oharespring.com/shop",
    "NBK": "https://www.nbk1560.com/en-US/products/specialscrew/nedzicom/lowsmallheadscrew/SECS/SECS-M4/SECS-M4-8/",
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
        return "Instant" if self.capture else "Retail" if self.source else "Allowance"

    def amount(self, build, high=False):
        copies = len(BUILDS[build]) if self.scope == "Each" else int(
            self.scope == "Shared" or self.scope in BUILDS[build])
        return Decimal(self.price.split(":")[-1 if high else 0]) * copies


INSTANT = [
    Line("Shared", "C_shell_upper", "MJF PA12-HP, natural gray", "29.76", "JLC3DP", "upper2"),
    Line("Shared", "C_shell_lower", "MJF PA12-HP, natural gray", "26.48", "JLC3DP", "lower2"),
    Line("Shared", "C_saddle", '304 flat, 0.060" before forming', "13.92", "SendCutSend", "saddle"),
    Line("Shared", "C_rocker", '6061 flat, 0.100" pilot blank', "2.74", "SendCutSend", "rockerstock"),
    Line("Shared", "A_pickup_lensboard", "Q235 blank, no M65 thread", "35.05", "JLCCNC", "board"),
    Line("Shared", "A_pushrod", "6061, no M2 taps", "21.02", "JLCCNC", "pickup"),
    Line("Shared", "C_yaw_carrier", "6061, no lock thread", "19.79", "JLCCNC", "carrier"),
    Line("Shared", "C_flush_service_cover", "6061, revised hole pattern", "14.78", "JLCCNC", "cover"),
    Line("Shared", "C_bezel", "H59, 1.5 mm faceplate", "16.54", "JLCCNC", "brassplate"),
    Line("Shared", "C_eye_surround", "H59, 1.2 mm", "16.85", "JLCCNC", "brasseye"),
    Line("Shared", "C_window_surround", "H59, 1.2 mm", "15.00", "JLCCNC", "brasswindow"),
    Line("Shared", "C_profile_cam", "6061 stock, 37 x 26 x 3 only", "12.14", "JLCCNC", "camblank"),
    Line("Shared", "D_upper_arm", "304 CNC proxy, review required", "163.46", "JLCCNC", "strap"),
    Line("Shared", "D_lower_arm", "304 CNC proxy, review required", "163.75", "JLCCNC", "lowerstrap"),
    Line("Toyo", "B_dark_chamber", "MJF PA12-HP, natural gray", "117.75", "JLC3DP", "toyo"),
    Line("Toyo", "B_pressure_frame", "6061, 3 mm", "8.38", "JLCCNC", "frame"),
    Line("Toyo", "B_pull_±1", "6061, pair of pull bars", "20.80", "JLCCNC", "pulls", 2),
    Line("Lomo", "L_short_chamber", "MJF PA12-HP, natural gray", "74.52", "JLC3DP", "lomo"),
    Line("Lomo", "L_keeper_±1", "304, pair of 1.5 mm keepers", "2.56", "JLC sheet", "keeperjl", 2),
]
RETAIL = [
    Line("Shared", "Mirror + rocker shafts", "Ground 4 x 100 mm stock", "2.79", "ServoCity"),
    Line("Shared", "Rollers", "MR52 open, 2 x 5 x 2; screen pair", "2.00", "Avid RC", quantity=2),
    Line("Shared", "D_cylindrical_grip", 'Walnut blank, 1.5" diameter', "10.48", "Bell Forest"),
]
ALLOWANCES = [
    Line("Shared", "Flange hardware", "Four M4 x 8, special low heads; fit unconfirmed", "15:45"),
    Line("Shared", "Head, pickup and grip", "M1.6 to M6 screws, fork, brass and wood inserts", "28:65"),
    Line("Shared", "Pivot hardware", "Two sleeves, pins, spacers, stop, shim stock", "12:35"),
    Line("Shared", "Cut spacers + supplies", "PET, foam, flock, adhesive and retaining compound", "22:55"),
    Line("Shared", "Mirror return spring", "One wound sample plus preload/rate check", "75:220"),
    Line("Shared", "Turn walnut grip", "Bore and groove; 0.5-1 h at $75-100/h", "37.50:100"),
    Line("Shared", "Form fork", "Bend test, forming and sinks; 0.5-1.5 h at $75-100/h", "37.50:150"),
    Line("Shared", "Board and taps", "M65, M2, yaw lock, deburr; 0.75-1.5 h at $75-100/h", "56.25:150"),
    Line("Shared", "Rocker and head fits", "Jig bores, shafts, journals, measure; 1.5-3 h at $95-150/h", "142.50:450"),
    Line("Shared", "Cam finish + trace", "Fit measured geometry and inspect; 2-4 h at $100-150/h", "200:600"),
    Line("Shared", "Surface finishing", "Mask, slate finish, satin metal and sealed grip", "45:130"),
    Line("Each", "Box hardware", "Four short inserts and opaque front/rear seals", "8:20"),
    Line("Each", "Box finishing", "Seat, holes, mask, ivory finish; 0.5-1.25 h at $75-100/h", "37.50:125"),
    Line("Toyo", "Pressure frame kit", "Four each: shoulder screws, inserts, springs and pads", "22:55"),
    Line("Lomo", "Keeper hardware", "Four M3 screws and four inserts", "5:15"),
]
OTHER = [
    Line("Excluded", "D_upper_arm", "304 formed route", "Manual", "JLC sheet", "upperformed"),
    Line("Excluded", "D_lower_arm", "304 formed route", "Manual", "JLC sheet", "lowerformed"),
    Line("Excluded", "C_saddle", "304 formed, bend not confirmed", "7.43", "JLC sheet", "fork"),
    Line("Excluded", "C_profile_cam", "6061, commercial accuracy only", "11.93", "JLCCNC", "cam"),
    Line("Excluded", "C_rocker", "6061, nominal bores only", "12.10", "JLCCNC", "rocker"),
]
LINES = INSTANT + RETAIL + ALLOWANCES


def total(lines, build, high=False):
    return sum(line.amount(build, high) for line in lines)


def dollars(amount):
    return f"${amount:,.2f}"


def interval(lines, build):
    return " - ".join(dollars(total(lines, build, high)) for high in (False, True))


def ledger():
    with (OUT / "costs.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["as_of", "basis", "scope", "part_or_lot", "qty_per_scope", "specification",
                         "source", "line_low_USD", "line_high_USD",
                         *(f"{build}_{bound}_USD" for build in BUILDS for bound in ("low", "high")),
                         "capture", "url"])
        for line in LINES:
            amounts = [line.amount(build, high) for build in BUILDS for high in (False, True)]
            writer.writerow([DATE, line.basis, line.scope, line.part, line.quantity, line.detail, line.source,
                             line.price.split(":")[0], line.price.split(":")[-1], *amounts, line.capture,
                             SOURCES.get(line.source, "")])
    for build in BUILDS:
        print(build, "instant", dollars(total(INSTANT, build)), "retail", dollars(total(RETAIL, build)),
              "allowances", interval(ALLOWANCES, build), "budget", interval(LINES, build))


WIDTH, HEIGHT = 612, 864
INK, MUTED, BLUE, GOLD, LIGHT = "#152D3E", "#465B6B", "#285876", "#925318", "#EEF2F5"


def report(captures):
    document = Canvas(str(OUT / "costs.pdf"), pagesize=(WIDTH, HEIGHT))
    document.setTitle("TOYO / 65   |   One-off fabrication budget   |   " + DATE)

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
        label(38, 841, "b652dd0    /    Before freight and tax    /    Prototype only. Confirm fits and written exceptions before release.",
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

    heading("What one camera costs")
    label(38, 102, "Same optical head, lens pickup, support and grip. The two-back option includes a second chamber.", 10, MUTED)
    for index, name in enumerate(["camera", "lomo_rear"]):
        document.drawImage(str(OUT / (name+".png")), 38+index*272, HEIGHT-312,
                           width=264, height=192, preserveAspectRatio=True)
    label(38, 331, "01    /    TOYO   4 x 5", 9, BLUE, True)
    label(310, 331, "02    /    LOMOGRAFLOK   INSTAX WIDE", 9, BLUE, True)
    band(354, 25, INK)
    for pos, title in [(44, "BUILD"), (207, "INSTANT"), (278, "RETAIL"), (404, "ALLOWANCES"), (565, "TOTAL BUDGET")]:
        label(pos, 371, title, 9, "#FFFFFF", True, pos != 44)
    prints = [line for line in INSTANT if line.source == "JLC3DP"]
    for index, build in enumerate(BUILDS):
        top = 400+index*32
        if index == 2:
            band(top-20, 31)
        label(44, top, build, 12, INK, True)
        label(207, top, dollars(total(INSTANT, build)), 10, BLUE, True, True)
        label(278, top, dollars(total(RETAIL, build)), 10, MUTED, right=True)
        label(404, top, interval(ALLOWANCES, build), 9.5, MUTED, right=True)
        label(565, top, interval(LINES, build), 10.5, INK, True, True)
    note(512, "What the prices cover", [
        "Instant = one set of uploaded parts at the displayed configuration, not a binding quote or shop approval.",
        "Retail = three listed stock items. Allowances = unquoted hardware, forming, finishing and inspection.",
        "Includes one shared mechanism. Existing optics (including mirror), helicoid, flange and backs are excluded.",
        "Owner assembly and calibration. No rework, extra tooling, film, freight, duties, tax or discounts included.",
    ])
    note(613, "If ordering only the PA12 housings", [
        "    /    ".join(f"{build}   {dollars(total(prints, build))}" for build in BUILDS),
        "These are included above. The natural-gray prints are not painted, threaded or optically registered.",
    ])
    arms = [line for line in INSTANT if line.part.endswith("_arm")]
    note(689, "First request for a written price: the grip straps", [
        f"The twisted pair accounts for {dollars(total(arms, 'Both'))} of every build. CNC is a cost proxy; the sheet route needs review.",
        "Ask a local shop for both hands formed on one jig. Replace the pair price, do not add it to the CNC cost.",
        "Next, request the measured cam and rocker work on the critical-fits drawing. Keep the precision budget.",
    ])
    links(784, ["JLC3DP", "JLCCNC", "JLC sheet", "SendCutSend", "Bend table", "CNC limits"])
    document.showPage()

    heading("Parts priced individually")
    label(38, 100, "Line amounts include the stated quantity. Click a vendor name to reopen its site. Evidence starts on page 4.", 10, MUTED)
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
        label(519, top, str(4+index//2) if line.capture else "-", 9, MUTED)
        label(571, top, dollars(Decimal(line.price)), 9, BLUE, True, True)
    note(594, "How to read the captures", [
        "Use the open dialog price, not the cart behind it. R2 identifies revised holes. CNC selections are standard",
        "ISO 2768 medium, unfinished and untapped. Geometry alone does not specify fit. A price is not acceptance.",
        "The pilot rocker blank leaves stock for its three bores. Measure actual gauge before cutting: nominal 0.100 in",
        "is 2.54 mm, not 2.50. Check flatness and finish stock. Likewise confirm 0.060 in sheet and the flange stack.",
    ])
    note(690, "Not counted: alternative routes on pages 13-15", [
        "Both grip straps returned manual review as sheet parts. The fork returned $7.43 formed, but the published",
        "outer bend for 1.5 mm is 2.75 mm, not 14 mm. Use the flat price plus forming until a shop confirms R12.5 inside.",
        "The $11.93 cam and $12.10 rocker quotes use nominal final geometry, not the required precision or pilots.",
        "Do not order both blank and final geometry. Confirm gauge before cutting, then finish in a common fixture.",
    ])
    links(792, ["Bend table", "CNC limits"])
    document.showPage()

    heading("What still needs a quote")
    label(38, 101, "Planning assumptions per lot, not vendor commitments. Each = once per chamber, twice for the two-back build.", 10, MUTED)
    band(117, 21, INK)
    for pos, title in [(41, "SET"), (93, "LOT"), (217, "ASSUMPTION"), (518, "LOW"), (571, "HIGH")]:
        label(pos, 131, title, 8, "#FFFFFF", True, pos >= 518)
    for index, line in enumerate(ALLOWANCES):
        top = 155+index*21
        if index % 2 == 0:
            band(top-14, 21)
        label(41, top, line.scope, 9, MUTED)
        label(93, top, line.part, 9, INK, True)
        label(217, top, line.detail, 9, MUTED)
        low, high = line.price.split(":")
        label(518, top, dollars(Decimal(low)), 9, BLUE, right=True)
        label(571, top, dollars(Decimal(high)), 9, BLUE, True, True)
    note(493, "Shop time and uncertainty", [
        "Precise lists $75/h contract labor, $95/h basic shop and $150/h five-axis; Saber lists $90/h manual machining.",
        "Hours are estimates for grouped work with existing tools. Separate minimums and custom fixtures can exceed",
        "these ranges. A spring house may require a run: O'Hare lists $600 for custom torsion springs, not this design.",
        "If a $600 run replaces the one-sample allowance, add $525 to each low total and $380 to each high total.",
    ])
    links(578, ["Precise", "Saber", "O'Hare"])
    note(615, "Hardware is fit-dependent", [
        "Use order/hardware.csv for counts. NBK SECS-M4-8 illustrates the risk: its 8 mm head exceeds the assumed",
        "7.5 mm seat envelope. Confirm full bearing and head clearance before committing the straps or inserts.",
        "The retail bearings are screening candidates, not rated for this error budget. Cut both pivots from one shaft.",
        "Select under load and measure the return spring through the sweep before ordering final cam work.",
    ])
    links(700, ["NBK", "Avid RC", "ServoCity", "Bell Forest"])
    note(736, "Release sequence", [
        "Verify the physical optics and loaded registers. Fit the actual helicoid, back and hardware on coupons first.",
        "Measure rocker centres to the ±0.01 mm requirement. Refit the cam to the measured arm and roller geometry.",
        "Request a ±0.003 mm normal trace on the working flank and reserve 0.003 mm for the roller. Then verify",
        "both directions on film. The nominal simulation alone does not establish the 0.05 mm f/4 blur target.",
    ])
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
        label(477, top, "INCLUDED" if line in INSTANT else "EXCLUDED", 8, GOLD, True)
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
