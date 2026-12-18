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
import pano_lever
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
    deck, cuts = pano_drive.gearbox(add, pano_lever)
    pano_drive.winding(add)
    pano35.frame_parts(add, deck, cuts)
    pano_lever.mechanism(add)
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
        if name == "return_leaf":
            solid = pano_drive.return_leaf(-.6)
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


def drawings(camera, parts, rewind):
    def draw(name, data, view, target, width, size):
        render(data, Path("pano35")/(name+".png"), view, target, width, size)
    draw("mounted", camera | parts, (.48, 1, .41), (7, 31, 0), 294, (1750, 1680))
    draw("back", parts, (.42, -1, .48), (11, 0, 5), 148, (1800, 1050))
    unlocked = pano_check.door_open(parts)
    draw("unlocked", unlocked, (0, -1, .02), (10, -1, 7), 129, (1800, 980))
    door_group = {name: part for name, part in unlocked.items()
                  if name.startswith(("door", "platen", "key_", "turn_", "float_"))}
    draw("door", door_group, (-.15, 1, .36), (9, -9, 0), 99, (1650, 660))
    opened = {name: part for name, part in parts.items() if name not in door_group}
    draw("loaded", opened, (.13, -1, .19), (10, 1, 4), 139, (1800, 1010))
    empty = {name: part for name, part in opened.items() if not name.startswith(("film", "roll", "cassette"))}
    draw("gate", empty, (0, -1, .02), (10, 0, 3), 136, (1800, 940))
    draw("advance", parts, (.66, -.7, .83), (81, -1, 37), 83, (1650, 950))
    draw("rewind", rewind, (.4, -1, .85), (80, 0, 40), 85, (1650, 950))
    exposed = {name: part for name, part in empty.items()
               if not name.startswith(("housing", "wind_cap", "wind_M3", "clutch"))}
    draw("gears", exposed, (0, -.43, 1), (68, 2, 35), 82, (1600, 1010))
    def section(height):
        cut = pano35.block(10, 130, -40, 40, 30, height)
        view = exposed.copy()
        for name in ("lever", "wind_knob", "wind_drive"):
            solid, role, color = view[name]
            view[name] = solid.intersect(cut), role, color
        return view
    draw("pawls", section(42), (0, -.08, 1), (99, 9, 40), 55, (1100, 1050))
    draw("stop", section(39.18), (0, -.08, 1), (80, 0, 40), 61, (1600, 1000))
    draw("platen", {"platen": (pano35.platen(free=True), PRINT, "rail")}, (.32, -1, .45),
         (0, -3, 0), 56, (1650, 606))


def main():
    FOLDER.mkdir(exist_ok=True)
    raw = model()
    parts = pano_check.installed(raw)
    print("Checking movement and print meshes", flush=True)
    report = dict(size=pano_check.package_size(parts), timing=pano_check.timing(parts), film=pano_check.transport(parts),
                  lever=pano_check.lever_sweep(parts), stop=pano_check.advance_lock(parts),
                  enclosure=pano_check.enclosure(parts), meshes=meshes(raw))
    camera = reference()
    print("Testing the supplied front at both stops", flush=True)
    report["infinity"] = pano_check.fit(parts, camera, 0)
    report["close"] = pano_check.fit(parts, reference("_near"), lens.travel)
    rewind = pano_check.rewind(parts)
    print("Sweeping captive catches, cassette and rewind clutch", flush=True)
    report["reload"] = pano_check.reload_check(parts, camera)
    report["clutch"] = pano_check.clutch_check(parts, rewind)
    report["rewind_pairs"] = pano_check.interference(rewind, camera)
    print("Reimporting STEP assemblies", flush=True)
    report["step_solids"] = {"back": export(parts, "Pano35"), "mounted": export(camera | parts, "Mounted"),
                             "rewind": export(rewind, "Rewind")}
    print("Tracing light paths and rendering", flush=True)
    report["pupil"] = pano_light.coverage(FOLDER)
    drawings(camera, parts, rewind)
    (FOLDER/"checks.json").write_text(json.dumps(report, indent=2)+"\n")
    print("Verified", len(report["meshes"]), "print files")


if __name__ == "__main__":
    main()
