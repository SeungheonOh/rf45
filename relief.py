"""Alternate open-backed internal relief for powder-bed printing only."""
import json
from zipfile import ZipFile, ZIP_DEFLATED
import cadquery as cq
import numpy as np
import trimesh

from body import bell, block, lightbox, instant_back, flange_bosses
from build import solid_volume
from mechanism import OUT, CFG, back, lomo, lomo_seat, mount, neck_y
from printcheck import assess
from render import render

folder = OUT/"alternatives"
spec = CFG.relief


def relieved(stock, depth, interface):
    start = depth+spec.rear_web
    end = neck_y-spec.front_web
    assert start < end and spec.axial_inset < spec.front_web
    assert mount.boss_depth>spec.front_web
    assert spec.rear_web-interface.groove_depth >= 2
    assert spec.rear_web-(5.5-lomo.slot_setback) >= 2
    inner = bell(depth,spec.side_inset).translate((0,-spec.axial_inset,0))
    pocket = inner.intersect(block(-100,100,start,end,-100,100))
    assert pocket.isValid() and len(pocket.Solids()) == 1
    skin = max((face for face in stock.Faces() if face.geomType()=="BSPLINE"),key=lambda face:face.Area())
    distance = pocket.distance(skin)
    assert distance>2.4,distance
    result = stock.cut(pocket.cut(*flange_bosses())).clean()
    assert result.isValid() and len(result.Solids()) == 1
    assert abs(result.BoundingBox().ylen-stock.BoundingBox().ylen)<.001
    return result,distance


def export(name, stock, depth, interface):
    result,distance = relieved(stock,depth,interface)
    label = name+"_relieved"
    step = folder/(label+".step")
    cq.exporters.export(result.Solids()[0],str(step))
    loaded = cq.importers.importStep(str(step)).solids().vals()
    assert len(loaded)==1 and loaded[0].isValid()
    volume = solid_volume(result)
    assert abs(solid_volume(loaded[0])/volume-1)<.001
    bounds = result.BoundingBox()
    local = result.translate((-bounds.center.x,-bounds.center.y,-bounds.zmin))
    path = folder/(label+".stl")
    assert local.exportStl(str(path),tolerance=.008,angularTolerance=.07,relative=False)
    mesh = trimesh.load_mesh(path)
    original = trimesh.load_mesh(OUT/"stl"/(name+".stl"))
    assert mesh.is_volume and mesh.body_count==1 and np.max(abs(mesh.extents-original.extents))<.02
    assert len(mesh.split(only_watertight=False))==1 and abs(mesh.volume/volume-1)<.002
    audit = assess(mesh)
    assert audit["opposed_hits_under_1mm"]==0,audit
    section = block(-100,100,-25,55,-85,0)
    render({"section":(result.intersect(section),"print","ivory")},label+".png",
           (.26,-.82,1),(0,depth+8,-26),159,(1520,1030))
    system = "Toyo" if name.startswith("B_") else "Lomo"
    with ZipFile(OUT/(system+"_relieved.zip"),"w",ZIP_DEFLATED) as pack:
        pack.write(path,path.name)
        for half in ("upper","lower"):
            shell = OUT/"stl"/("C_shell_"+half+".stl")
            pack.write(shell,shell.name)
    audit.update({"original_cm3":original.volume/1000,"alternate_cm3":mesh.volume/1000,
                  "savings_percent":100*(1-mesh.volume/original.volume),
                  "pocket_to_outer_skin_mm":distance,"bounds_mm":mesh.extents.tolist(),
                  "pocket_y_mm":[depth+spec.rear_web,neck_y-spec.front_web],
                  "front_insert_floor_mm":mount.boss_depth-CFG.heatsets.M4.depth,
                  "rear_rib_floor_mm":spec.rear_web-interface.groove_depth})
    print(label,audit)
    return audit


if __name__=="__main__":
    folder.mkdir(exist_ok=True)
    parts = {}
    def collect(name,solid,*rest):
        parts[name] = solid
    report = {}
    for factory,key,depth,interface in [(lightbox,"B_dark_chamber",back.film_depth,back),
                                        (instant_back,"L_short_chamber",lomo_seat,lomo)]:
        factory(collect)
        report[key] = export(key,parts[key],depth,interface)
    (folder/"chambers.json").write_text(json.dumps(report,indent=2)+"\n")
