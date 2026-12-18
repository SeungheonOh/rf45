"""Build only the alternate back. Reuse the checked-in camera, not a regenerated front."""
import csv
import json
from pathlib import Path

import cadquery as cq
import trimesh

from body import COLORS, PRINT
from mechanism import OUT, lens
import pano35
import pano_check
import pano_drive
import pano_light
from render import render

FOLDER = OUT/"pano35"


def reference(suffix=""):
    with (OUT/"parts.csv").open() as stream:
        colors = {row["name"]: row["finish"] for row in csv.DictReader(stream)}
    stock = cq.Assembly.importStep(str(OUT/f"Toyo{suffix}.step"))
    camera = {}
    for shape, path, location, _ in stock:
        name = path.split("/")[-1]
        if name.startswith(("A_", "C_", "D_")):
            camera[name] = shape.moved(location), "stock", colors[name]
    assert len(camera) > 100
    return camera


def model():
    parts = {}
    def add(name, solid, role, color):
        assert name not in parts and len(solid.Solids()) == 1 and solid.isValid(), name
        parts[name] = solid.Solids()[0], role, color
    deck = pano_drive.gearbox(add)
    pano_drive.winding(add)
    pano35.frame_parts(add, deck)
    pano_check.film_parts(add)
    return parts


def export(parts, filename):
    assembly = cq.Assembly(name=filename)
    for name, (solid, _, color) in parts.items():
        rgb = COLORS[color]
        channels = [int(rgb[start:start+2], 16)/255 for start in (1, 3, 5)]
        linear = [value/12.92 if value <= .04045 else ((value+.055)/1.055)**2.4 for value in channels]
        assembly.add(solid, name=name, color=cq.Color(*linear, .52 if color == "glass" else 1.))
    path = str(FOLDER/(filename+".step"))
    assembly.export(path)
    loaded = cq.importers.importStep(path).solids().vals()
    assert len(loaded) == len(parts) and all(solid.isValid() for solid in loaded), filename
    return len(loaded)


def meshes(parts):
    folder = FOLDER/"print"
    folder.mkdir(exist_ok=True)
    reports = {}
    for name, (solid, role, _) in parts.items():
        if role != PRINT:
            continue
        if name == "platen":
            solid = pano35.platen(free=True)
        assert solid.isValid() and len(solid.Solids()) == 1
        bounds = solid.BoundingBox()
        offset = (-bounds.center.x, -bounds.center.y, -bounds.zmin)
        path = folder/(name+".stl")
        solid.translate(offset).exportStl(str(path), tolerance=.008, angularTolerance=.08, relative=False)
        mesh = trimesh.load_mesh(path)
        assert mesh.is_volume and mesh.body_count == 1, name
        error = abs(mesh.volume/solid.Volume()-1)
        assert error < .003, (name, error)
        reports[name] = {"file": str(path.relative_to(FOLDER)), "extents_mm": mesh.extents.round(3).tolist(),
                         "volume_cm3": round(solid.Volume()/1000, 3), "volume_error": round(float(error), 6)}
    return reports


def drawings(camera, parts):
    def draw(name, data, view, target, width, size):
        render(data, Path("pano35")/(name+".png"), view, target, width, size)
    draw("mounted", camera | parts, (.48, 1, .41), (4, 30, 0), 294, (1800, 1510))
    draw("back", parts, (-.27, -1, .58), (4, -2, 6), 146, (1900, 930))
    opened = {name: part for name, part in parts.items()
              if not name.startswith(("door", "platen", "housing", "park"))}
    draw("loaded", opened, (.18, -1, .34), (4, 1, 7), 137, (1900, 900))
    exposed = {name: part for name, part in opened.items()
               if not name.startswith(("film", "roll", "cassette"))}
    draw("gears", exposed, (0, -.38, 1), (77, -5, 40), 91, (1600, 1010))
    draw("gate", exposed, (0, -1, .02), (6, 0, 6), 130, (1900, 860))
    draw("platen", {"platen": (pano35.platen(free=True), PRINT, "rail")}, (.32, -1, .45),
         (0, -3, 0), 67, (1650, 606))
    draw("door", {"door": parts["door"]}, (-.15, 1, .36), (3, -9, 0), 105, (1650, 606))


def main():
    FOLDER.mkdir(exist_ok=True)
    raw = model()
    parts = pano_check.installed(raw)
    print("Checking movement and print meshes", flush=True)
    report = dict(timing=pano_check.timing(parts), film=pano_check.transport(parts),
                  enclosure=pano_check.enclosure(parts), meshes=meshes(raw))
    camera = reference()
    print("Testing the supplied front at both stops", flush=True)
    report["infinity"] = pano_check.fit(parts, camera, 0)
    report["close"] = pano_check.fit(parts, reference("_near"), lens.travel)
    print("Reimporting STEP assemblies", flush=True)
    report["step_solids"] = {"back": export(parts, "Pano35"), "mounted": export(camera | parts, "Mounted")}
    print("Tracing light paths and rendering", flush=True)
    report["pupil"] = pano_light.coverage(FOLDER)
    drawings(camera, parts)
    (FOLDER/"checks.json").write_text(json.dumps(report, indent=2)+"\n")
    print("Verified", len(report["meshes"]), "print files")


if __name__ == "__main__":
    main()
