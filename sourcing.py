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
    "Metric stock":"https://jlcmc.com/product/E02/screws-%26-bolts/",
    "Fix Supply":"https://www.fixsupply.com/bulk-nut-1641-hex-nut-18-8-stainless-steel-m1-6-x-0-35-mm-thread-x-3-2-mm-width",
    "JD Industrial":"https://www.jdindustrialsupply.com/collections/vibra-tite-vc-series-threadlockers",
    "Silmid":"https://www.silmid.com/us/adhesives/Retaining-Compounds/loctite-641-10ml-bottle/",
    "MISUMI":"https://us.misumi-ec.com/pdf/fa/2019/2019_US_2452.pdf",
    "Yokomo":"https://www.teamyokomo.com/en/collections/vintage-parts/products/zc-s350a",
}


def records(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    assert all(None not in row and None not in row.values() for row in rows),path
    return rows


def source_link(source,row):
    if source.startswith("Bolt Depot "):
        return "https://boltdepot.com/Product-Details?product="+source.split()[-1]
    if source=="Yokomo" and row["part"]=="pickup reach shim nominal":
        return URLS[source]
    found = re.search(r"https://[^ ]+",row.get("procurement_and_check",""))
    if source in ("Fix Supply","JD Industrial","Silmid") or not found:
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
    parts = [row["name"] for row in records(OUT/"parts.csv")]
    for label,prefix in [("axis bushing","_bush"),("bridge spacer","C_bridge_spacer"),
                         ("return spring","C_extension_return"),("follower axle","C_output_pin"),("guide shoulder screw","B_guide_"),
                         ("compression spring","B_spring_"),("pressure pads","B_pad_"),
                         ("keeper screw","L_lip_screw_"),("pickup reach shim nominal","A_pickup_shim_"),
                         ("grip through bolt","D_grip_bolt"),("grip collars","_collar"),("grip tube","D_core_tube"),
                         ("release clamp screw","D_release_screw"),("release clamp nut","D_release_nut")]:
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
    comparison = {"axis bushing":Decimal("13.08"),"pickup trim shim selection":Decimal("7.47"),
                  "thrust shim":Decimal("9.00"),"return spring":Decimal("8.00"),
                  "RF retention compound":Decimal("13.66")}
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
            assert basis=="RFQ" or (basis=="Preview")==source.startswith("JLC")
            assert bool(price["line_usd"])==(basis!="RFQ"),name
            amount = Decimal(price["line_usd"] or 0)
            assert amount>0 or basis in ("Included","RFQ")
            if "heat-set" in row.get("nominal_spec_mm",""):
                assert source=="Owned" and not amount
            quantity = int(row["qty"])
            both_count = 2 if system=="per chamber" else 1
            costs = []
            for build,subtotal in totals.items():
                count = both_count if build=="Both" else 1
                if system in ("Lomo","Toyo") and build not in (system,"Both"):
                    count = 0
                if count and basis=="RFQ":
                    costs.append("RFQ")
                    subtotal["holds"] += 1
                    if name in comparison:
                        subtotal["planning"] += count*comparison[name]
                    else:
                        subtotal["unknown"] += 1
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
                             file,source_link(source,row),price["check"]])
    lines = ["# One camera · USD before shipping and tax","",
             "**Partial costs only.** RFQ means unpriced, not free. No parts are routed to billet CNC. The laser-cut plates require shop hole finishing.",
             "See [line items](budget.csv), [release checks](readiness.md) and [hardware](hardware.csv).","",
             "| Scope | Black prints | Sheet | Retail | Prior + allowances | Priced subtotal | RFQ rows |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for build,subtotal in totals.items():
        columns = [subtotal[source] for source in ("JLC3DP","JLC sheet","Retail")]
        columns.append(subtotal["Prior"]+subtotal["Allowance"])
        assert sum(columns)==subtotal["total"]
        values = " | ".join(f"${value:.2f}" for value in [*columns,subtotal["total"]])
        lines.append(f'| {build} | {values} | {subtotal["holds"]} |')
    holds = [row["part"] for row in prices if row["basis"]=="RFQ"]
    lines += ["","## Working estimate, not a supplier total","",
              "| Scope | JLC previews | Other priced rows | Provisional hardware | Estimate before unquoted extras |",
              "|---|---:|---:|---:|---:|"]
    for build,subtotal in totals.items():
        preview = subtotal["JLC3DP"]+subtotal["JLC sheet"]
        estimate = subtotal["total"]+subtotal["planning"]
        amount = "Incomplete" if subtotal["unknown"] else f"${estimate:.2f}"
        lines.append(f'| {build} | ${preview:.2f} | ${subtotal["total"]-preview:.2f} | ${subtotal["planning"]:.2f} | {amount} |')
    lines += ["","The estimate adds placeholders only for otherwise unpriced items: six trial Oilite sleeves "
              "($13.08 including two test pieces), pickup shims ($7.47), thrust shims ($9), spring ($8) and "
              "retaining compound ($13.66). Shim, spring and adhesive figures are comparators, not approved "
              "substitutes. No matching spring quote yet. Replace allowances rather than adding them twice.","",
              "## Supplier checks","",
              "December 17: individual [JLC sheet](https://jlccnc.com/sheet-metal-quote) STEP previews for one bare "
              "304 cover and bridge, and [JLC3DP](https://jlc3dp.com/3d-printing-quote) black SLA sleeve STL. "
              "No order submitted. The plate previews do not confirm the technical drawings: get a finished price "
              "for all six taps, eleven countersinks and four matched H7 bores. Check for any extra cam finishing, "
              "connected-print fees, sleeve wall approval and pack minimums. These extras are not priced.","",
              "## Replace outstanding hardware estimates","",", ".join(holds)+".","",
              "Shared parts are counted once. Do not add the Toyo and Lomo columns. Buy each blank once, "
              "not both STEP and DXF. If a supplier quotes finished arms, do not add separate blanks. "
              "Include inspection or finishing and any extra lots needed to match the journals.","",
              "The $17.99 mixed pin kit is counted once. The [alternative bronze sleeves](rf_sourcing.md#amazon-bronze-fit) "
              "are not included: if approved, add $8.72 for four plus $4.36 for two test pieces instead of Bowman. "
              "The PA12 spacer tree is one quote; do not add a second charge for individual posts or collars.","",
              "Preview = JLC estimator, not purchase approval. Dec 17 indicates a refreshed line; other previews carried over. Retail = catalog; "
              "Prior = previous price; Allowance = unconfirmed estimate. No freight, tax, tools, labor, "
              "owned inserts, lens, RF optics, helicoid, adapter, flange or backs. Check minimums and pack sizes.","",
              stock_springs()]
    (ORDER/"budget.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines[7:10]))


if __name__=="__main__":
    budget()
