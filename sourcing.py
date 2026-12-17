"""Reconcile single-camera purchases against the current manufacturing pack."""
from collections import Counter
import csv
from decimal import Decimal
import json
import re

from mechanism import OUT, ROOT, back, rf

ORDER = OUT/"order"
OWNED = {"taking lens and shutter","focusing unit","shutter adapter","flange","main glass","eyepiece",
         "RF negative","beam splitter","first surface mirror","double dark slide holder","instant back"}
TOOLS = {"pickup setting tools","V and lock driver","bushing fitting tools"}
URLS = {
    "JLC3DP":"https://jlc3dp.com/3d-printing-quote",
    "JLC sheet":"https://jlccnc.com/sheet-metal-quote",
    "Owned":"https://www.amazon.com/dp/B0D2KB8743",
    "Accu SPK-M2-25-A2":"https://accu-components.com/us/pozi-countersunk-screws/9504-SPK-M2-25-A2",
    "Accu SSH-M2-3-14-A2":"https://accu-components.com/us/metric-socket-shoulder-screws/436236-SSH-M2-3-14-A2",
    "Metric stock":"https://jlcmc.com/product/E02/screws-%26-bolts/",
    "JD Industrial":"https://www.jdindustrialsupply.com/collections/vibra-tite-vc-series-threadlockers",
    "Silmid":"https://www.silmid.com/us/adhesives/Retaining-Compounds/loctite-641-10ml-bottle/",
    "MISUMI":"https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf",
    "Super-G":"https://supergdrift.com/collections/turnbuckle-ballcup-rod-end-hardware/products/3-1x5-0x0-50mm-stainless-steel-shim-10pcs-yokomo-zc-s350a",
}


def records(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert all(None not in row and None not in row.values() for row in rows),path
    return rows


def source_link(source,row):
    if source.startswith("Bolt Depot "):
        return "https://boltdepot.com/Product-Details?product="+source.split()[-1]
    found = re.search(r"https://[^ ]+",row.get("procurement_and_check",""))
    if source.startswith("Accu ") or source in ("JD Industrial","Silmid","Super-G") or not found:
        return URLS.get(source,"")
    return found.group()


def validate(hardware):
    requirements = {row["part"]:int(row["qty"]) for row in hardware}
    glass, = [row for row in hardware if row["part"]=="first surface mirror"]
    assert glass["nominal_spec_mm"]==f"{rf.mirror_width:g} x {rf.mirror_height:g} x {rf.mirror_thickness:g}"
    stock = Counter(row["stock"] for row in records(ORDER/"pins.csv"))
    purchases = Counter()
    for row in hardware:
        if row["part"] in ("mirror shaft","rocker pivot","park stop","follower axle"):
            purchases[row["nominal_spec_mm"].split()[1]] += int(row["qty"])
    assert purchases==stock,(purchases,stock)
    sleeve, = [row for row in hardware if row["part"]=="axis bushing"]
    assert int(sleeve["qty"])==4 and "B0FH24YQXG" in sleeve["nominal_spec_mm"]
    parts = [row["name"] for row in records(OUT/"parts.csv")]
    for label,prefix in [("axis bushing","_bush"),("bridge spacer","C_bridge_spacer"),
                         ("return spring","C_extension_return"),("follower axle","C_output_pin"),("guide shoulder screw","B_guide_"),
                         ("compression spring","B_spring_"),("pressure pads","B_pad_"),
                         ("keeper screw","L_lip_screw_"),("pickup reach shim nominal","A_pickup_shim_"),
                         ("grip through bolt","D_grip_bolt"),("grip standoff","D_standoff"),
                         ("grip top washer","D_upper_washer"),("grip bottom washer","D_lower_washer"),
                         ("cable release","D_release_barrel")]:
        matches = [name for name in parts if prefix in name]
        assert len(matches)==requirements[label],(label,matches)
    thrust = [name for name in parts if name.endswith("_thrust")]
    assert len(thrust)==requirements["thrust spacer"]+requirements["thrust shim"]==5
    assert not any("roller" in name or "eccentric" in name or name.startswith("C_spring_") for name in parts)
    heads = records(ORDER/"screw_stacks.csv")
    extra = {"inner flange screw","yaw lock","mirror vertical screw"}
    assert sum(count for name,count in requirements.items() if ("screw" in name or name=="grip through bolt")
               and name not in extra)==len(heads)
    report = json.loads((OUT/"checks"/"review.json").read_text())
    assert set(report["head_approaches"])=={row["part"] for row in heads}
    assert not set(parts).intersection({"D_upper_insert","D_lower_insert","D_upper_screw","D_lower_screw"})


def stock_springs():
    rate = 1.16*5/6
    lengths = (back.spring_length,back.spring_length-back.frame_lift)
    forces = [4*rate*(12.50-length) for length in lengths]
    assert 4.80 <= back.spring_mean+back.spring_wire
    assert 3.20 < min(lengths) and max(lengths) < 12.50
    assert max(forces)/4 < 10.80*5/6
    return (f"Toyo stock spring candidate: four Lee LCM045B 05S (302 stainless), {rate:.3f} N/mm each. "
            f"At {lengths[0]:.2f} mm seated / {lengths[1]:.2f} mm open: {forces[0]:.2f} / {forces[1]:.2f} N total; "
            f"{min(lengths)-3.20:.2f} mm nominal travel remaining to solid. "
            "Check [guide and head fit](readiness.md) before substituting for the CAD reference springs.")


def budget():
    manifest = records(ORDER/"manifest.csv")
    hardware = records(ORDER/"hardware.csv")
    validate(hardware)
    all_parts = {row["part"]:row for row in manifest+hardware}
    prices = records(ROOT/"prices.csv")
    assert len(all_parts)==len(manifest)+len(hardware)==len(prices)+len(OWNED)+len(TOOLS)
    expected = set(all_parts)-OWNED-TOOLS
    assert {row["part"] for row in prices}==expected
    suppliers = {price["part"]:price["source"] for price in prices}
    assert suppliers["A_light_sleeve"]=="JLC3DP"
    assert all(suppliers[name]=="JLC sheet" for name in ("C_flush_service_cover","C_bearing_bridge","C_rocker","C_profile_cam"))
    totals = {build:Counter() for build in ("Toyo","Lomo","Both")}
    purchases = []
    unpriced = []
    columns = ["part","system","qty_per_scope","qty_both","spec","source","basis","Toyo_USD","Lomo_USD",
               "Both_USD","quote_input","url","check"]
    with (ORDER/"budget.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(columns)
        for price in prices:
            name = price["part"]
            row = all_parts[name]
            system = row["system"]
            assert int(price["qty"])==int(row["qty"]),name
            source = price["source"]
            basis = price["basis"]
            assert basis in ("Preview","Retail","Prior","RFQ","Included")
            if basis!="RFQ":
                assert (basis=="Preview")==source.startswith("JLC")
            assert bool(price["line_usd"])==(basis!="RFQ"),name
            amount = Decimal(price["line_usd"] or 0)
            assert amount>0 or basis in ("Included","RFQ")
            if "heat-set" in row.get("nominal_spec_mm",""):
                assert source=="Owned" and not amount
            quantity = int(row["qty"])
            both_count = 2 if system=="per chamber" else 1
            url = source_link(source,row)
            if basis=="RFQ":
                item = f"[{name}]({url})" if url else name
                unpriced.append(f'| {system} | {both_count*quantity} | {item} | {price["check"]} |')
            if basis in ("Retail","Prior"):
                assert url,name
                purchases.append(f'| {system} | {both_count*quantity} | {name} | [{source}]({url}) | {basis} | ${amount*both_count:.2f} |')
            costs = []
            for build,subtotal in totals.items():
                count = both_count if build=="Both" else 1
                if system in ("Lomo","Toyo") and build not in (system,"Both"):
                    count = 0
                if count and basis=="RFQ":
                    costs.append("RFQ")
                    subtotal["holds"] += 1
                    continue
                value = count*amount
                costs.append(f"{value:.2f}")
                subtotal["total"] += value
                subtotal[source if basis=="Preview" else basis] += value
            file = row.get("quote_file","")
            if (source=="JLC sheet" and file.endswith(".dxf")) or (
                    source=="JLC3DP" and file.startswith(("FDM/","PA12/"))):
                file = row["reference_not_second_order"]
                assert file.endswith(".step") and (ORDER/file).is_file()
            spec = row.get("nominal_spec_mm",row.get("stock"))
            writer.writerow([name,system,quantity,both_count*quantity,spec,source,basis,*costs,
                             file,url,price["check"]])
    lines = ["# One camera · USD before shipping and tax","",
             "**Partial costs only.** RFQ means unpriced, not free. No parts are routed to billet CNC. The laser-cut plates require shop hole finishing.",
             "See [line items](budget.csv), [release checks](readiness.md) and [hardware](hardware.csv).",
             "Compare [JLC material options and submitted requests](quote_review.md), [single screws](screw_sources.md) "
             "and [B6 sleeve checks](rf_sourcing.md#amazon-bronze-fit). The PLA-P grip is a fit prototype only.","",
             "| Scope | JLC prints | JLC sheet | Catalog | Earlier listings | Partial subtotal | Unpriced lines |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for build,subtotal in totals.items():
        columns = [subtotal[source] for source in ("JLC3DP","JLC sheet","Retail","Prior")]
        assert sum(columns)==subtotal["total"]
        values = " | ".join(f"${value:.2f}" for value in [*columns,subtotal["total"]])
        lines.append(f'| {build} | {values} | {subtotal["holds"]} |')
    both = totals["Both"]
    assert len(unpriced)==both["holds"]
    lines += ["","## Purchases outside JLC · both backs","",
              f'**${both["Retail"]+both["Prior"]:.2f} listed** including the earlier pin assortment price. '
              "These rows are already in the subtotal. Quantity is the number needed; line price includes "
              "the whole pack where noted in [budget.csv](budget.csv). Check availability, pack minimums and fit.","",
              "| Scope | Qty | Part | Listing | Basis | Line USD |","|---|---:|---|---|---|---:|",*purchases,"",
              "## Still needed · excluded from subtotals","",
              "These are missing prices, not savings. Confirm the supplier and fit before ordering. "
              "Check supplies on hand first; only buy each compatible material once. "
              "Two mirror adjustments share a screw type. The two gap shields share one sheet.","",
              "| Scope | Qty | Item | Check |","|---|---:|---|---|",*unpriced,"",
              "## Supplier checks","",
              "December 17: [JLC sheet](https://jlccnc.com/sheet-metal-quote) plate prices are earlier previews, "
              "not finished B6 quotes. Use the current Ø6 H7 matched pair, not the previous inquiry. "
              "The [JLC3DP](https://jlc3dp.com/3d-printing-quote) black SLA sleeve is the M65 light trap. "
              "No order submitted. The plate previews do not confirm the technical drawings: get a finished price "
              "for all six taps, eleven countersinks and four matched H7 bores. Check for any extra cam finishing, "
              "connected-print fees, sleeve wall approval and pack minimums. These extras are not priced.","",
              "Shared parts are counted once. Do not add the Toyo and Lomo columns. Buy each blank once, "
              "not both STEP and DXF. If a supplier quotes finished arms, do not add separate blanks. "
              "Include inspection or finishing and any extra lots needed to match the journals.","",
              "The mixed pin kit and the [380-piece M3 kit](https://www.amazon.com/dp/B0CCPH974T) are each counted once. "
              "Use four 12 mm screws and four nuts from that kit after checking the flange seats. "
              "One 50-pack of [uxcell 4 × 6 × 4 sleeves](rf_sourcing.md#amazon-bronze-fit) covers both axes, "
              "press-test samples and spares. Verify this lot in both plate thicknesses before release. "
              "The PA12 spacer tree is one quote; do not add a second charge for individual posts or collars.","",
              "Preview = JLC estimator, not purchase approval. Dec 17 indicates a refreshed line; other previews carried over. Retail = catalog; "
              "Prior = earlier listing, not reverified. No freight, tax, tools, labor, "
              "owned release cable, inserts, M2 mirror screws and nuts, lens, RF optics, helicoid, adapter, flange or backs. Check minimums and pack sizes.","",
              stock_springs()]
    (ORDER/"budget.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines[7:10]))


if __name__=="__main__":
    budget()
