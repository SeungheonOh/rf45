"""One upload candidate per order line. Never mix rough and finished alternatives."""
import csv
from collections import Counter
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED

from mechanism import OUT


directory = OUT/"order"
paired = {"D_upper_arm":"D_lower_arm","B_pull_1":"B_pull_-1","L_keeper_1":"L_keeper_-1"}
flange_hold = {"A_pickup_lensboard","A_pushrod","B_dark_chamber","L_short_chamber","C_saddle","D_upper_arm"}
assignments = {
    "D_upper_arm":("cut_DXF","Laser only","Verify flange, hand form opposite twists"),
    "C_saddle":("cut_DXF","Flat + four countersinks","Check swept outline, drawing p3, gauge and bend coupon"),
    "L_keeper_1":("cut_DXF","Laser only","Verify physical slots and seating"),
    "C_main_gasket":("cut_DXF","Soft sheet","Check actual glass rim and stock compression"),
    "C_aux_shim_low":("cut_DXF","PET film","Verify splitter and RF glass"),
    "C_eye_surround":("cut_DXF","Flat brass","Check eye relief and glass"),
    "C_window_surround":("cut_DXF","Flat brass","Check window opening"),
    "D_cylindrical_grip":("finished_STEP","Wood","Confirm end fasteners and formed spacing"),
    "A_pickup_lensboard":("blank_STEP","Threaded metal","Require thread PDF and actual helicoid dimensions"),
    "C_profile_cam":("finished_STEP","RF hold","Reference only; refit with actual lens and roller data"),
}


def main():
    with (directory/"hardware.csv").open() as stream:
        purchased = Counter()
        for item in csv.DictReader(stream):
            if "heat-set" in item["nominal_spec_mm"]:
                count = 2 if item["system"]=="per chamber" else 1
                purchased[item["nominal_spec_mm"].split()[0]] += count*int(item["qty"])
    with (directory/"heatsets.csv").open() as stream:
        assert purchased==Counter(item["thread"] for item in csv.DictReader(stream))
    lines = []
    sources = {}
    def add(name,system,quantity,process,stock,path,check,notes):
        upload = str(path.relative_to(directory)) if path.is_relative_to(directory) else str(path.relative_to(OUT))
        assert upload not in sources and path.stat().st_size>0
        sources[upload] = path
        drawing = directory/"drawings"/(name+".pdf")
        callout = str(drawing.relative_to(directory)) if drawing.exists() else ""
        if name=="A_pickup_lensboard":
            callout = "A_pickup_lensboard_thread.pdf"
        lines.append([system,quantity,name,process,stock,upload,callout,check,notes,sha256(path.read_bytes()).hexdigest()])
    add("coupon","test",1,"Print first","same nylon as parts",directory/"00_heatset_coupon.stl",
        "Check kit size","Use coupon.csv with notch top left")
    with (directory/"routes.csv").open() as stream:
        routes = {row["part"]:row for row in csv.DictReader(stream)}
    for name,other in paired.items():
        assert routes[name]["material"]==routes[other]["material"]
        assert routes[name]["system"]==routes[other]["system"]
    for name,row in routes.items():
        if name in paired.values():
            continue
        stock = row["material"]
        notes = row["operations_after_verification"]
        if stock=="PA12":
            source = OUT/"stl"/(name+".stl") if name.startswith("C_") else OUT/"alternatives"/(name+"_relieved.stl")
            process = "Nylon"
            stock = "SLS 3201PA-F or MJF PA12-HP"
            check = "Pilot coupon, physical hardware and register"
        else:
            key,process,check = assignments.get(name,("finished_STEP","Loose metal","Confirm fits, heads and threads"))
            source = directory/row[key]
            if process=="Loose metal" and name.startswith("C_") and name!="C_bezel":
                check = "Hold for critical_fits.pdf approval and stock bearing checks"
        if name in flange_hold:
            check = "HOLD - M65_fit.pdf; old flange model. "+check
        add(name,row["system"],2 if name in paired else 1,process,stock,source,check,notes)
    assert sum(line[1] for line in lines)==len(routes)+1
    assert sum(path.suffix==".stl" for path in sources.values())==5
    lines.sort(key=lambda line: (line[0]!="test",line[0]!="common",line[0],line[3],line[2]))
    manifest = directory/"upload_list.csv"
    with manifest.open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["use","quantity","part","process","material","file_in_zip","drawing","before_order","route","sha256"])
        writer.writerows(lines)
    notes = ["DIY.md","order_card.pdf","M65_fit.pdf","M65_fit.json","upload_list.csv","coupon.csv","heatsets.csv","hardware.csv","screw_stacks.csv","fasteners.md",
             "pin_card.pdf","adjustment.pdf","adjustment.json","stock_drive.md","critical_fits.pdf",
             "grip_stations.csv","A_pickup_lensboard_thread.pdf","inspection_template.csv","cam_setup.csv",
             "adjusted_sweep.json","adjusted_sweep.csv","retention.json","jlc_quotes.csv"]
    path = OUT/"DIY_JLC.zip"
    patterns = ["dry_seals.pdf","seal_templates/rear_frame.dxf","seal_templates/grip_sectors.dxf",
                "seal_templates/throat_ring.dxf"]
    notes.extend(patterns)
    with ZipFile(OUT/"Dry_seals.zip","w",ZIP_DEFLATED) as kit:
        for name in patterns+["M65_fit.pdf","M65_fit.json"]:
            kit.write(directory/name,name)
    notes.extend(line[6] for line in lines if line[6].startswith("drawings/"))
    assert sum(bool(line[6]) for line in lines)==7
    with ZipFile(path,"w",ZIP_DEFLATED) as bundle:
        for name in notes:
            bundle.write(directory/name,name)
        for name,source in sources.items():
            bundle.write(source,name)
        bundle.write(OUT/"cam_profile.csv","cam_profile.csv")
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None
        for row in lines:
            assert sha256(bundle.read(row[5])).hexdigest()==row[-1]
    print(len(lines),"distinct files, including coupon.",path)


if __name__=="__main__":
    main()
