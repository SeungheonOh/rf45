"""Reconcile single-camera purchases against the current manufacturing pack."""
from collections import Counter
import csv
from decimal import Decimal
import json
import re

from mechanism import OUT, ROOT, back

ORDER = OUT/"order"
OWNED = {"taking lens and shutter","focusing unit","shutter adapter","flange","main glass","eyepiece",
         "RF negative","beam splitter","first surface mirror","double dark slide holder","instant back"}
TOOLS = {"pickup setting tools","V and lock driver","input trim tool"}
URLS = {
    "JLC3DP":"https://jlc3dp.com/3d-printing-quote",
    "JLC sheet":"https://jlccnc.com/sheet-metal-quote",
    "JLCCNC":"https://jlccnc.com/cnc-machining-quote",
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
    stock = Counter(row["stock"] for row in records(ORDER/"pins.csv"))
    stock["MSHHM2-10"] += 1
    purchases = Counter()
    for row in hardware:
        if "MSHHM" in row["nominal_spec_mm"]:
            purchases[row["nominal_spec_mm"].split()[1]] += int(row["qty"])
    assert purchases==stock,(purchases,stock)
    parts = [row["name"] for row in records(OUT/"parts.csv")]
    for label,prefix in [("axis bearing","MR74"),("follower bearing","_roller"),("bridge spacer","C_bridge_spacer"),
                         ("extension anchors","C_spring_"),("guide shoulder screw","B_guide_"),
                         ("compression spring","B_spring_"),("pressure pads","B_pad_"),
                         ("keeper screw","L_lip_screw_"),("pickup reach shim nominal","A_pickup_shim_"),
                         ("grip through bolt","D_grip_bolt"),("grip collars","_collar"),("grip tube","D_core_tube"),
                         ("release clamp screw","D_release_screw"),("release clamp nut","D_release_nut")]:
        matches = [name for name in parts if prefix in name]
        assert len(matches)==requirements[label],(label,matches)
    heads = records(ORDER/"screw_stacks.csv")
    extra = {"inner flange screw","yaw lock","mirror vertical screw","input eccentric lock"}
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


def quote_limits(prices,total):
    amounts = {price["part"]:Decimal(price["line_usd"]) for price in prices}
    arms = amounts["C_profile_cam"]+amounts["C_rocker"]
    drive = arms+amounts["C_input_eccentric"]+amounts["C_flush_service_cover"]+amounts["C_bearing_bridge"]
    lines = ["## Replace an estimate, do not add it twice","",
             f"- Both backs: ${total-arms:.2f} plus the confirmed cam and rocker quote (replaces ${arms:.2f}).",
             f"- If one shop supplies all five precision parts: ${total-drive:.2f} plus its quote (replaces ${drive:.2f}).",
             "- These are alternative calculations. All remaining web estimates and allowances still apply.","",
             "## Effect of cam error at f/4","",
             "Only the cam normal error bound changes. This uses the same nominal flex, other fit errors and trim grid "
             "as the production check. These are modeled bounds, not predictions of a particular shop's accuracy.","",
             "| Cam error ±mm | Peak blur mm | Minimum face beyond infinity mm | Blur and reserve |",
             "|---:|---:|---:|---|"]
    screen = json.loads((OUT/"checks"/"accuracy.json").read_text())
    for trial in screen["cam_tolerance_at_nominal_flex"]:
        status = "pass" if trial["blur_ok"] and trial["reserve_ok"] else "fail"
        lines.append(f'| {trial["normal_error_mm"]:.3f} | {trial["peak_blur_mm"]:.5f} | '
                     f'{trial["infinity_face_mm"]:.3f} | {status} |')
    lines += ["",f'At 1.5× estimated flex the drawing specification gives {screen["residual_at_1.5x_flex_mm"]:.5f} mm '
              "blur against 0.050 mm. Keep the ±0.003 mm drawing until an actual supplier process is qualified. "
              "This screen does not model laser taper, local roughness, burrs or shaft location errors outside the fit budget."]
    return lines


def budget():
    manifest = records(ORDER/"manifest.csv")
    hardware = records(ORDER/"hardware.csv")
    validate(hardware)
    all_parts = {row["part"]:row for row in manifest+hardware}
    prices = records(ROOT/"prices.csv")
    assert len(all_parts)==len(manifest)+len(hardware)==len(prices)+len(OWNED)+len(TOOLS)
    expected = set(all_parts)-OWNED-TOOLS
    assert {row["part"] for row in prices}==expected
    totals = {build:Counter() for build in ("Toyo","Lomo","Both")}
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
            assert (basis=="Preview")==source.startswith("JLC")
            amount = Decimal(price["line_usd"])
            assert amount>0 or basis=="Included"
            if "heat-set" in row.get("nominal_spec_mm",""):
                assert source=="Owned" and not amount
            quantity = int(row["qty"])
            both_count = 2 if system=="per chamber" else 1
            costs = []
            for build,subtotal in totals.items():
                count = both_count if build=="Both" else 1
                if system in ("Lomo","Toyo") and build not in (system,"Both"):
                    count = 0
                value = count*amount
                costs.append(f"{value:.2f}")
                subtotal["total"] += value
                subtotal[source if basis=="Preview" else basis] += value
            file = row.get("quote_file","")
            if (source in ("JLC sheet","JLCCNC") and file.endswith(".dxf")) or (
                    source=="JLC3DP" and file.startswith(("FDM/","PA12/"))):
                file = row["reference_not_second_order"]
                assert file.endswith(".step") and (ORDER/file).is_file()
            spec = row.get("nominal_spec_mm",row.get("stock"))
            writer.writerow([name,system,quantity,both_count*quantity,spec,source,basis,*costs,
                             file,source_link(source,row),price["check"]])
    lines = ["# One camera · USD before shipping and tax","",
             "2026-12-16 · [Every priced item](budget.csv) · [Order holds](readiness.md) · [Hardware dimensions](hardware.csv)","",
             "| Scope | Black prints | Sheet | CNC | JLC subtotal | Retail | Prior + allowances | Planning total |",
             "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for build,subtotal in totals.items():
        services = [subtotal[source] for source in ("JLC3DP","JLC sheet","JLCCNC")]
        columns = [*services,sum(services),subtotal["Retail"],subtotal["Prior"]+subtotal["Allowance"],subtotal["total"]]
        assert sum(columns[3:6])==subtotal["total"]
        lines.append("| "+build+" | "+" | ".join(f"${value:.2f}" for value in columns)+" |")
    both = totals["Both"]["total"]
    lines += ["", "## Which back adds what?", "",
              f"- Adding Toyo to Lomo: **${both-totals['Lomo']['total']:.2f}**. "
              f"Adding Lomo to Toyo: **${both-totals['Toyo']['total']:.2f}**. No second finder, grip or M65 assembly.",
              f"- Both cost **${Decimal('787.83')-both:.2f} less** than the previous $787.83 plan. "
              "The previous $191.34 Toyo increment was $102.52 for nylon, $43.82 for the machined frame and pulls, "
              "$42 for hardware and pads, and $3 for inserts. It was not a single print price.",
              "- See [core infill vs hollowing](infill.md) and the [CNC changes and print holds](readiness.md#fabrication-changes). "
              "Heat-set inserts are on hand ($0); no shop installation or labor is included.", "",
              stock_springs(),"","One shared front, grip, cable, finder and coupon. Both means two complete chambers, one fitted at a time. "
              "Includes stock hardware, eight dowels including setup, trim shims, adhesives and DIY seals. "
              "Excludes all optics including the 26 × 10 mirror, lens/shutter, adapter, helicoid, flange, holders, tools, film, labor, "
              "freight, tax, spare builds and cosmetic finishes. If the mirror is missing, source it separately before assembly.","",
              "Preview = individual web estimator, not an accepted drawing. Threads were selected on the rocker, cover and bridge. "
              "The PDFs were attached but nobody has confirmed the critical fits. "
              "Retail = catalog reference, not a checked cart. Prior = earlier price on the same shaft. "
              "Allowance = unconfirmed purchasing estimate; check pack quantities, minimum orders and availability. "
              "The planning total does not include an unknown precision-shop premium. Do not add a second set of blanks "
              "if the shop quotes finished parts instead. See [holds and cost sensitivity](readiness.md).","",
              "Prices in budget.csv are per complete configuration, not per piece. qty_per_scope applies once per system "
              "(twice only for per chamber in the Both configuration). qty_both is the physical total. "
              "Use the column for your build, not the sum of the three columns. "
              "The quote_input is the actual file type tested; do not buy a STEP and a DXF for the same part."]
    lines += ["",*quote_limits(prices,totals["Both"]["total"])]
    (ORDER/"budget.md").write_text("\n".join(lines)+"\n")
    print("\n".join(lines[6:9]))


if __name__=="__main__":
    budget()
