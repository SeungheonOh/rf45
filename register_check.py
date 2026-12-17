"""Independent axial stack from the four exported camera files. All lengths in mm."""
import argparse
import json
from math import isclose

from audit import OUT, read_parts


def same(first, second):
    assert isclose(first, second, abs_tol=.0001), (first, second)


def plane(shape, sign, near=None):
    faces = [face for face in shape.Faces()
             if face.geomType() == "PLANE" and face.normalAt().y * sign > .99999]
    if near is not None:
        return min(faces, key=lambda face: abs(face.Center().y - near)).Center().y
    return max(faces, key=lambda face: face.Area()).Center().y


def inspect(back, extension):
    parts = read_parts(back + ("_near" if extension else "") + ".step")
    instant = back == "Lomo"
    chamber = parts["L_short_chamber" if instant else "B_dark_chamber"]
    receiver = parts["L_Graflok_case" if instant else "B_Toyo_frame"]
    seat = plane(chamber, -1)
    same(plane(receiver, 1, seat), seat)
    film = plane(receiver if instant else parts["B_Toyo_A_film"], 1, 0)
    land = plane(chamber, 1)
    support = parts["C_saddle"]
    grip = parts["D_upper_arm"]
    flange = parts["A_female_M65x1_envelope"]
    rear = plane(flange, -1)
    base = plane(flange, 1)
    fixed = parts["A_male_M65x1_envelope"]
    sleeve = parts["A_light_sleeve"]
    moving = parts["A_translating_sleeve"]
    adapter = parts["A_M65_adapter"]
    pickup = parts["A_pickup_plate"]
    shutter = parts["A_shutter"].BoundingBox().ymin
    retainer = parts["A_shutter_retainer"]
    cell = parts["A_rear_cell"]
    same(plane(support, -1), land)
    same(plane(sleeve, 1), land)
    for strap in (grip, parts["D_lower_arm"]):
        same(plane(support, 1), plane(strap, -1))
        same(plane(strap, 1), rear)
    same(plane(fixed, -1, base), base)
    face = plane(moving, 1)
    same(plane(adapter, -1, face), face)
    same(plane(adapter, 1), plane(pickup, -1))
    same(plane(pickup, 1), shutter)
    same(plane(adapter, -1), plane(retainer, 1))
    same(plane(cell, 1), parts["A_shutter_stem"].BoundingBox().ymin)
    same(shutter - film, 70.80 + extension)
    same(shutter - cell.BoundingBox().ymin, 25)
    same(parts["A_front_cell"].BoundingBox().ymax - shutter, 42)
    same(parts["A_rear_glass"].BoundingBox().ymin - film, 46.3 + extension)
    spigot_end = fixed.BoundingBox().ymin
    lip = plane(sleeve, 1, spigot_end)
    stack = dict(back_offset=seat-film, chamber=land-seat, support=plane(support, 1)-land,
                 strap=rear-plane(grip, -1), flange=base-rear, helicoid=face-base,
                 adapter_rise=plane(adapter, 1)-face, pickup=shutter-plane(pickup, -1))
    same(sum(stack.values()), shutter - film)
    gaps = dict(retainer_cell=retainer.distance(cell), cell_dry_sleeve=cell.distance(sleeve),
                lip_spigot=spigot_end-lip, sleeve_male=fixed.distance(sleeve),
                cell_board=cell.distance(adapter), cell_moving=cell.distance(moving),
                pickup_boss=pickup.distance(parts["A_shutter_stem"]))
    assert min(gaps.values()) > .001, gaps
    return dict(stack_mm=stack, register_mm=shutter-film, rear_flange_to_shutter_mm=shutter-rear,
                adapter_web_mm=plane(adapter, 1)-plane(adapter, -1),
                ring_mm=retainer.BoundingBox().ylen, clearances_mm=gaps,
                fixed_male_projection_mm=base-spigot_end,
                minimum_flange_minus_projection_mm=lip-rear)


def measured(height, offset, metal):
    return 70.80 - height - offset - metal


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stops", type=float, nargs=2, metavar=("COLLAPSED", "EXTENDED"),
                        help="Rear of female flange to shutter, including pickup and seated hardware")
    parser.add_argument("--metal", type=float, help="Total grip layer plus RF bracket; excludes flange")
    parser.add_argument("--backs", type=float, nargs=2, metavar=("TOYO", "LOMO"),
                        help="Measured distance from each back's mounting face to emulsion")
    args = parser.parse_args()
    if any(value is not None for value in vars(args).values()):
        if not args.stops or not args.backs or not args.metal or not 0 < args.stops[0] < args.stops[1]:
            parser.error("Supply both --stops, both --backs and --metal together")
        travel = args.stops[1]-args.stops[0]
        print(f"Travel {travel:.3f}; difference from the 14 mm cam range: {travel-14:+.3f}")
        for name, offset in zip(("Toyo", "Lomo"), args.backs):
            depth = measured(args.stops[0], offset, args.metal)
            if min(offset, args.metal, depth) <= 0:
                parser.error("Nonpositive back, metal or chamber depth")
            print(f"{name}: required seat-to-land depth {depth:.3f}; optical check still required")
        return
    report = {"basis": "STEP geometry only. Lomo uses the modeled case recess, not a measured pack."}
    for back in ("Toyo", "Lomo"):
        stops = [inspect(back, extension) for extension in (0, 14)]
        same(stops[1]["rear_flange_to_shutter_mm"]-stops[0]["rear_flange_to_shutter_mm"], 14)
        stack = stops[0]["stack_mm"]
        same(measured(stops[0]["rear_flange_to_shutter_mm"], stack["back_offset"],
                      stack["support"]+stack["strap"]), stack["chamber"])
        report[back] = dict(infinity=stops[0], close=stops[1])
    result = json.loads(json.dumps(report), parse_float=lambda value: round(float(value), 6))
    (OUT/"checks"/"register.json").write_text(json.dumps(result, indent=2)+"\n")


if __name__ == "__main__":
    main()
