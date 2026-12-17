"""Cross-check delivered camera solids, order files and dependence on calibration."""
from collections import Counter
import csv
from hashlib import sha256
import json
from zipfile import ZipFile

import cadquery as cq
import ezdxf
import numpy as np
import trimesh

import audit
from build import solid_size, solid_volume
from drive_check import mechanism
from mechanism import CFG, OUT, head_shift, lens, travel
from pin_accuracy import elastic_response
from sheet_check import grid
from short_limits import friction, placements, sweep


order = OUT/"order"
checks = OUT/"checks"


def records(path, key):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    indexed = {row[key]: row for row in rows}
    assert len(indexed)==len(rows), path
    return indexed


def check_camera():
    parts = records(OUT/"parts.csv", "name")
    report = {}
    for back in ("Toyo","Lomo"):
        expected = {name for name,row in parts.items() if row["system"] in (back,"common")}
        for suffix in ("","_near"):
            name = back+suffix
            model = audit.read_parts(name+".step")
            assert set(model)==expected, (name,set(model)^expected)
            for key,shape in model.items():
                assert len(shape.Solids())==1 and shape.isValid(), (name,key)
                volume = solid_volume(shape)/1000
                assert volume>0, (name,key)
                if not suffix:
                    row = parts[key]
                    sizes = [float(row[field]) for field in ("width_mm","depth_mm","height_mm")]
                    assert np.allclose(solid_size(shape),sizes,atol=.00051,rtol=0), (name,key)
                    assert np.isclose(volume,float(row["solid_cm3"]),atol=.000006,rtol=.000001), (name,key)
            report[name] = len(model)
    report["unique_parts"] = len(parts)
    report["shared"] = sum(row["system"]=="common" for row in parts.values())
    review = json.loads((checks/"review.json").read_text())
    screws = {name for name in parts if "_screw_" in name or name.startswith(("B_guide_","D_grip_bolt"))}
    screws.update(("C_yaw_lock","C_yaw_V"))
    separate = {"C_yaw_lock","C_yaw_V",*(f"A_M3_screw_{index}" for index in range(4))}
    assert screws==set(review["head_approaches"])|separate
    report["screw_and_bolt_sites"] = len(screws)
    inserts = records(order/"heatsets.csv","site")
    assert set(inserts)=={name for name in parts if "_insert_" in name}
    assert all(row["screw"] in screws for row in inserts.values())
    report["inserts"] = dict(Counter(row["thread"] for row in inserts.values()))
    report["reduced_supports"] = sum(row["full_boss"]=="False" for row in inserts.values())
    return report


def check_orders():
    manifest = records(order/"manifest.csv","part")
    assets = {row[field] for row in manifest.values() for field in ("quote_file","reference_not_second_order")
              if row[field]}
    formats = Counter()
    with ZipFile(OUT/"production.zip") as archive:
        assert archive.testzip() is None
        for row in manifest.values():
            assert sha256(archive.read(row["quote_file"])).hexdigest()==row["sha256"]
        for asset in sorted(assets):
            path = order/asset
            assert archive.read(asset)==path.read_bytes(),asset
            formats[path.suffix] += 1
            if path.suffix==".dxf":
                drawing = ezdxf.readfile(path)
                assert drawing.units==ezdxf.units.MM and not drawing.audit().has_errors,asset
                assert all(item.dxftype()=="CIRCLE" or item.closed for item in drawing.modelspace()),asset
            elif path.suffix==".step":
                shape = cq.importers.importStep(str(path)).val()
                assert len(shape.Solids())==1 and shape.isValid(),asset
            else:
                assert path.suffix==".stl",asset
                mesh = trimesh.load_mesh(path)
                assert mesh.is_volume and mesh.is_watertight and mesh.body_count==1,asset
                if asset!="00_heatset_coupon.stl":
                    shape = cq.importers.importStep(str(order/"step"/(path.stem+".step"))).val()
                    assert np.allclose(mesh.extents,solid_size(shape),atol=.01,rtol=0),asset
                    assert abs(mesh.volume/solid_volume(shape)-1)<.005,asset
    files = {path.name:path for path in order.rglob("*") if path.is_file()}
    sources = records(OUT.parent/"prices.csv","part")
    packages = {}
    for key,supplier in (("sheet","JLC sheet"),("prints","JLC3DP"),("B6_plates",None)):
        names = {name for name in manifest if sources[name]["source"]==supplier}
        if key=="B6_plates":
            names = {"C_bearing_bridge","C_flush_service_cover"}
        with ZipFile(OUT/("RFQ_"+key+".zip")) as pack:
            assert pack.testzip() is None
            included = set(pack.namelist())
            assert "DO NOT MANUFACTURE" in pack.read("00_REQUEST.txt").decode()
            for asset in included-{"00_REQUEST.txt"}:
                assert pack.read(asset)==files[asset].read_bytes(),asset
            expected = {"00_heatset_coupon.stl" if name=="heatset_coupon" else name+".step" for name in names}
            assert expected=={asset for asset in included if asset.endswith((".step",".stl"))}
            packages[key] = sum(int(manifest[name]["qty"]) for name in names)
    return dict(order_rows=len(manifest),pieces=sum(int(row["qty"]) for row in manifest.values()),
                validated_files=dict(formats),pieces_per_package_not_additive=packages)


def focus_cases():
    model = audit.read_parts("Toyo.step")
    parts = {name:part.Solids()[0].translate((-head_shift.real,-head_shift.imag,0))
             for name,part in model.items() if name.startswith("C_") or name=="A_pushrod"}
    trial,_ = mechanism(parts)
    cases = placements()
    spring = trial.spring_action
    report = {}

    def run(label,layouts,choices=None,scale=1.):
        def scaled(angle,anchor,hook):
            torque,force,length = spring(angle,anchor,hook)
            return scale*torque,scale*force,length
        trial.spring_action = scaled
        bias,split,_ = elastic_response(trial,friction)
        result = sweep(trial,layouts,bias,split,shim_choices=choices)
        peaks = {direction:record["blur_um"] for direction,record in result["peaks"].items()}
        stacks = CFG.pickup.shim+np.array(result["shim_trim_mm"])
        report[label] = dict(layouts=len(layouts),spring_scale=scale,loaded_peaks_um=peaks,
                             within_target=bool(max(peaks.values())<=lens.blur_limit*1000),
                             selected_stack_range_mm=stacks.round(5).tolist())
        print(label,max(peaks.values()),flush=True)

    run("fixed_nominal",np.zeros((1,6)),[CFG.pickup.shim])
    run("fine_nominal",np.zeros((1,6)))
    for step in (.05,.02):
        choices = np.round(np.arange(CFG.pickup.shim_min,CFG.pickup.shim_max+.001,step),6)
        run(f"step_{step}",cases,choices)
    for scale in (.95,1.,1.05):
        run(f"fine_{scale}",cases,scale=scale)
    accuracy = json.loads((checks/"accuracy.json").read_text())
    for direction,peak in report["fine_1.0"]["loaded_peaks_um"].items():
        expected = accuracy["limits"]["loaded"]["peaks"][direction]["blur_um"]
        assert abs(peak-expected)<1e-6
    return dict(stations=len(grid),target_um=lens.blur_limit*1000,results=report,
                scope="Loaded push/return with infinity zero. Each adjustable case re-optimizes at half and full stroke. Nominal folds, no stock tolerance guarantee.")


def main():
    assert __debug__
    report = dict(cameras=check_camera(),manufacturing=check_orders(),focus=focus_cases())
    register = json.loads((checks/"register.json").read_text())
    for back in ("Toyo","Lomo"):
        for stop,extension in (("infinity",0),("close",travel)):
            stack = register[back][stop]["stack_mm"]
            assert abs(sum(stack.values())-lens.register-extension)<1e-6
    report["infinity_defocus_only_um"] = {str(offset):1000*offset*lens.pupil_f4_diameter/lens.pupil_at_infinity
                                           for offset in (.06,.30,.40,1.,2.)}
    (checks/"release.json").write_text(json.dumps(report,indent=2,allow_nan=False,default=float)+"\n")


if __name__=="__main__":
    main()
