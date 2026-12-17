"""Create supplier-only ZIPs for manual RFQs. Does not contact any vendor."""
from hashlib import sha256
from zipfile import ZIP_DEFLATED, ZipFile

from mechanism import cassette
from sourcing import ORDER, OUT, ROOT, records


print_options = {
    "C_shell_upper": "Black PA12 HP MJF; compare JLC Black SLA and black PLA-P if feasible",
    "C_shell_lower": "Black PA12 HP MJF; compare JLC Black SLA and black PLA-P if feasible",
    "D_cylindrical_grip": "Black ASA or ABS; compare black PLA-P for dimensional prototype only",
    "B_dark_chamber": "Black PLA-P; compare black ASA and JLC Black SLA",
    "L_short_chamber": "Black PLA-P; compare black ASA and JLC Black SLA",
}

requests = {
    "prints": (
        "Opaque black. Quote the alternatives separately, not additional copies. No inserts, tapping, "
        "assembly, paint or presentation finishing. Report material, opacity, achievable flatness, shrinkage "
        "and smallest reliable walls, holes and slots. Flag trapped supports and connected-part charges. "
        "FDM: standard economical infill; advise on local solid lands around insert pilots, grip bolt and strap "
        "seats. Confirm the 0.80 sleeve, finder lap, rod baffle and nut slots before quoting. "
        "State whether the spacer tree and coupon are acceptable. Prefer lowest-cost viable processes."
    ),
    "sheet": (
        "Raw sheet, laser cut and deburr. No cosmetic finishes, hardware or assembly. Quote required bends, "
        "counterseats, tapped holes, bore finishing and checks separately from laser blanks. See individual PDFs. "
        "REV B6 supersedes the prior bearing bridge and service cover only. "
        f"Laser pilots {cassette.bush_pilot:.2f} mm; finish the four seats to "
        f"{cassette.bush_OD:.3f}-{cassette.bush_OD+cassette.bush_H7:.3f} mm H7. "
        "Report actual diameters and matched locations. Hold for measured sleeve fit approval. "
        "For the cam and rocker state achievable edge error, taper, roughness and any economical finishing cost. "
        "The calibrated mechanism permits only 0.010 mm combined residual normal error; standard laser tolerance "
        "is not approval. No substitution or billet CNC without separate review. Grip straps are flat blanks only."
    ),
}


def build():
    sources = {row["part"]: row["source"] for row in records(ROOT/"prices.csv")}
    manifest = records(ORDER/"manifest.csv")
    assert len(manifest) == len({row["part"] for row in manifest})
    for key, supplier in (("prints", "JLC3DP"), ("sheet", "JLC sheet")):
        paths = []
        lines = ["TOYO 65 | FIT PENDING | NONBINDING QUOTE ONLY | DO NOT MANUFACTURE",
                 "One shared camera and both backs. Dimensions mm, quantities below. USD before shipping and tax.",
                 requests[key], ""]
        count = 0
        for row in manifest:
            name = row["part"]
            if sources[name] != supplier:
                continue
            source = ORDER/row["quote_file"]
            assert sha256(source.read_bytes()).hexdigest() == row["sha256"]
            model = ORDER/"step"/(name+".step")
            if not model.is_file():
                assert name == "heatset_coupon"
                model = source
            paths.append(model)
            option = print_options.get(name, row["stock"])
            lines.append(f"{row['qty']} x {model.name} | {option}")
            notes = row["instructions"].replace("step/", "")
            notes = notes.replace(" DXF reference only.", "").replace(" per assembly.md", "")
            notes = notes.replace("Print first; match walls and infill; see coupon.csv.", "Match chamber walls and infill.")
            if name in ("C_bearing_bridge", "C_flush_service_cover"):
                paths.append(ORDER/row["reference_not_second_order"])
                notes += " DXF and STEP describe one part, not two."
            lines.extend([notes, ""])
            count += int(row["qty"])
            if model.with_suffix(".pdf").exists():
                paths.append(model.with_suffix(".pdf"))
            if name == "C_profile_cam":
                paths.append(ORDER/"cam_profile.csv")
        assert count == {"prints": 11, "sheet": 13}[key]
        package(key,count,lines,paths)
        if key=="sheet":
            names = {"C_bearing_bridge","C_flush_service_cover"}
            plates = [path for path in paths if path.stem in names]
            assert {(path.stem,path.suffix) for path in plates}=={
                (name,suffix) for name in names for suffix in (".step",".dxf",".pdf")}
            summary = [lines[0],"B6 | REPLACEMENT PAIR ONLY | Do not duplicate parts in the full sheet package.",
                       "One each in raw 304. Quote in USD before freight and tax. Use STEP and PDF for finished holes.",
                       "The DXF is a rough blank only. Match both plates. Report actual bore diameters and centers.",
                       "Hold for sleeve sample approval. No assembly, coating or hardware.",""]
            for index, line in enumerate(lines):
                if any(line.startswith(f"1 x {name}.step |") for name in names):
                    summary.extend([line, lines[index+1], ""])
            assert sum("Ø6 H7" in line for line in summary) == len(names)
            package("B6_plates",2,summary,plates)


def package(key,count,lines,paths):
    target = OUT/("RFQ_"+key+".zip")
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        archive.writestr("00_REQUEST.txt", "\n".join(lines))
        for path in paths:
            archive.write(path,path.name)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert len(archive.namelist()) == len(set(archive.namelist())) == len(paths)+1
        assert all(archive.read(path.name) == path.read_bytes() for path in paths)
    assert target.stat().st_size < 10_000_000
    print(target.name,count,"pieces",target.stat().st_size,"bytes")


if __name__ == "__main__":
    build()
