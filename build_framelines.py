"""Build the alternate head without touching the production quote or camera outputs."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

import cadquery as cq
import trimesh

import audit
import brightfinder as head
import build
import fastener_check
import frame_cards
import frame_check
import framelines
import insert_check
import printcheck
from mechanism import OUT, head_shift, lomo, lomo_gate, travel
from render import render


folder = OUT/"framelines"


def solids(parts):
    return {key:item[0] for key,item in parts.items()}


def print_shell(name,solid):
    path = folder/(name+".stl")
    bounds = solid.BoundingBox()
    part = solid.translate((-bounds.center.x,-bounds.center.y,-bounds.zmin))
    assert part.exportStl(str(path),tolerance=.008,angularTolerance=.07,relative=False)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.body_count==1 and mesh.is_watertight
    assert abs(mesh.volume/build.solid_volume(solid)-1)<.005
    result = printcheck.assess(mesh,fdm=True)
    assert result["opposed_hits_under_1mm"]==0,result
    return result


def installation(parts,close):
    gate, = [face.BoundingBox() for face in parts["L_Graflok_case"].Faces()
             if face.BoundingBox().ylen<1e-5 and abs(face.Center().y)<1e-5]
    assert abs(complex(gate.center.x,gate.center.z)-lomo_gate)<1e-5
    assert abs(gate.xlen-lomo.frame_width)<1e-5 and abs(gate.zlen-lomo.frame_height)<1e-5
    boxes = {name:part.BoundingBox() for name,part in parts.items()}
    screws = []
    for joint in fastener_check.joints:
        names = [name for name in parts if name.startswith(joint.prefix)]
        assert len(names)==joint.count,joint.prefix
        screws.extend(fastener_check.check(joint,name,parts,boxes) for name in names)
    gauges = insert_check.check(parts)
    delta = (head_shift.real,head_shift.imag,0)
    shell = cq.Compound.makeCompound([parts["C_shell_"+side] for side in ("upper","lower")])
    sweep = head.block(head.mask,head.end,-head.half_width,head.half_width,head.bottom,head.top+35)
    swept = sweep.fuse(head.panel(head.mask,head.end)).translate(delta)
    assert shell.intersect(swept).Volume()<1e-6
    flipped = head.panel(head.mask,head.end).rotate((head.mask,0,0),(head.mask,0,1),180)
    flipped = flipped.translate((head.end-head.mask,0,0)).translate(delta)
    assert shell.intersect(flipped).Volume()>1
    for optic in ("C_frame_foil","C_frame_guide","C_L11737_gauge","C_L3857_gauge"):
        assert shell.distance(parts[optic])<1e-6,optic
    for step in (.1,1,3,5,10,15):
        assert shell.intersect(parts["C_L11737_gauge"].translate((0,step,0))).Volume()<1e-6
    return {"Lomo_film_face_XZ_mm":[gate.center.x,gate.center.z],
            "insert_gauges":len(gauges),"screw_access":len(screws),"vertical_exchange":True,
            "reverse_card_blocked":True,"objective_loads_from_front":True,
            "external_blocked_per_201_edge_rays":frame_check.occlusion({0:parts,travel:close})}


def pose(camera):
    close = build.pose(camera,travel)
    foil,_ = head.card(travel)
    name = "C_frame_foil"
    close[name] = (foil.translate((head_shift.real,head_shift.imag,0)),*camera[name][1:])
    return close


def installed_models(destination,camera,close):
    with TemporaryDirectory() as temporary, ZipFile(destination/"cameras.zip","w",ZIP_DEFLATED) as archive:
        for suffix,parts in (("",camera),("_near",close)):
            for label,include in (("Toyo","ABCD"),("Lomo","ACDL")):
                name = label+suffix
                build.assembly(parts,name,include,folder=Path(temporary))
                archive.write(Path(temporary)/(name+".step"),name+".step")
                print("Packed",name,flush=True)


def generate(cameras=False):
    assert __debug__, "Run with assertions enabled"
    folder.mkdir(exist_ok=True,parents=True)
    report = {"optics":framelines.verify()}
    camera = build.scene(head.optics,head.platforms)
    close = pose(camera)
    print("Solids",len(camera),flush=True)
    report["installation"] = installation(solids(camera),solids(close))
    print(report["installation"],flush=True)
    gasket = camera["C_main_gasket"][0].translate((-head_shift.real,-head_shift.imag,0))
    report["foil_rays"] = frame_cards.export(folder,solids(camera),solids(close),gasket)
    overlaps = {}
    for suffix,parts in (("",camera),("_near",close)):
        for label,include in (("Toyo","ABCD"),("Lomo","ACDL")):
            selection = {key:item for key,item in parts.items() if key[0] in include}
            overlaps[label+suffix] = build.overlap_check(selection,0,extra_only=label=="Lomo")
        finder = {name:item for name,item in parts.items() if name.startswith("C_")
                  and not name.startswith(("C_saddle","C_fork_screw"))}
        build.assembly(finder,"finder"+suffix,folder=folder)
    report["overlap_pairs_checked"] = overlaps
    loaded = audit.read_parts(folder/"finder.step")
    report["rays"] = frame_check.path_check(loaded)
    print(report["rays"],flush=True)
    report["shells"] = {name:print_shell(name,loaded[name]) for name in ("C_shell_upper","C_shell_lower")}
    report["drive"] = frame_check.focus(loaded)
    print(report["drive"],flush=True)
    (folder/"verification.json").write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")
    installed = {name:item for name,item in camera.items() if not name.startswith("L_")}
    render(installed,"framelines/installed.png",(-.66,1,.42),(-26,0,77),145,(1560,1050))
    detail = {name:item for name,item in camera.items() if name.startswith(("C_shell_lower","C_L1","C_cube",
              "C_frame_","C_patch_spider","C_bezel","C_main_gasket"))}
    render(detail,"framelines/open.png",(.65,-1,.83),(-54,-10,94),52,(1550,1070))
    cards = {name:item for name,item in camera.items() if name.startswith("C_frame_")}
    render(cards,"framelines/card.png",(-1,.38,.27),(-41,-10,98.5),44,(1040,1180))
    if cameras:
        installed_models(folder,camera,close)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cameras",action="store_true",help="Also export both complete cameras at both stops")
    generate(parser.parse_args().cameras)
