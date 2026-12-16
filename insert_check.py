"""Heat-setting coupon and assembly-space inspection of virgin PA12 pilots."""
import csv

import cadquery as cq
import trimesh

import heatsets as heat
from audit import OUT, read_parts
from body import block
from fastener_check import joints
from printcheck import assess


folder = OUT/"order"
patterns = [
    ("C_cover_insert","C_cover_screw","C_shell_lower","M2",heat.below,heat.kit.M2.depth,8),
    ("C_clamp_insert","C_clamp_screw","C_shell_upper","M2",heat.below,heat.clamp_depth,6),
    ("C_bezel_insert","C_bezel_screw",None,"M2",heat.front,heat.kit.M2.depth,4),
    ("C_fork_insert","C_fork_screw","C_shell_lower","M25",heat.below,heat.kit.M25.depth,4),
    ("B_rail_insert","B_guide","B_dark_chamber","M2",heat.rear,heat.guide_depth,4),
    ("L_lip_insert","L_lip_screw","L_short_chamber","M3",heat.rear,heat.kit.M3.depth,4),
    ("B_flange_insert","A_bolt","B_dark_chamber","M4",heat.front,heat.kit.M4.depth,4),
    ("L_flange_insert","A_bolt","L_short_chamber","M4",heat.front,heat.kit.M4.depth,4),
]


def coupon():
    choices = list(vars(heat.kit).items())
    gauge = block(0,12*len(choices),0,36,0,9)
    gauge = gauge.cut(cq.Solid.makeCylinder(3,11,(0,36,-1)))
    with (folder/"coupon.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["column_from_left","thread","length","knurl_OD","top","middle","bottom","depth"])
        for index,(key,spec) in enumerate(choices):
            diameters = []
            for level,delta in enumerate((-.10,0.,.10)):
                site = (6+index*12,30-level*12,9.)
                gauge = gauge.cut(heat.pilot(spec,site,(0,0,-1),delta=delta))
                diameters.append(round(spec.pilot+delta,2))
            writer.writerow([index+1,key.replace("M25","M2.5"),spec.length,spec.od,*diameters,spec.depth])
    assert gauge.isValid() and len(gauge.Solids())==1
    path = folder/"00_heatset_coupon.stl"
    gauge.exportStl(str(path),tolerance=.006,angularTolerance=.06,relative=False)
    mesh = trimesh.load_mesh(path)
    assert mesh.is_volume and mesh.body_count==1 and assess(mesh)["opposed_hits_under_1mm"]==0
    print("Coupon, cm3:",round(mesh.volume/1000,3))


def gauge(name,parts,host,thread,vector,depth,screw,joint):
    spec = getattr(heat.kit,thread)
    metal = parts[name]
    direction = cq.Vector(vector)
    origin = metal.Center()-direction*(spec.length/2)
    if not host:
        host = "C_shell_lower" if origin.z<90.5 else "C_shell_upper"
    plastic = parts[host]
    def cylinder(radius,start,end):
        return cq.Solid.makeCylinder(radius,end-start,origin+direction*start,direction)
    assert abs(metal.BoundingBox().xlen-spec.pilot)<1e-5,name
    assert abs(plastic.intersect(cylinder(spec.pilot/2-.005,0,depth-.005)).Volume())<1e-5,name
    radius = spec.pilot/2+1
    corner = cq.Solid.makeCone(radius,radius-.30,.30,origin+direction*(depth+.70),direction)
    stock = cylinder(radius,.30,depth+.70).fuse(corner)
    wall = stock.cut(cylinder(spec.pilot/2+.002,0,depth+.002))
    lost = abs(wall.cut(plastic).Volume())
    assert lost<1e-5,(name,"1 mm wall or floor",lost)
    def surrounds(radius):
        band = cylinder(radius,.30,spec.length).cut(cylinder(spec.pilot/2+.002,0,depth))
        return abs(band.cut(plastic).Volume())<1e-5
    assert surrounds(spec.od/2+1.30),(name,"reserve beyond full knurl")
    full_boss = surrounds(spec.od)
    tip = spec.od/2+.50
    assert abs(cylinder(tip,-12,-.005).intersect(plastic).Volume())<1e-5,(name,"iron tip")
    screw_box = parts[screw].BoundingBox()
    reach = (screw_box.center-origin).dot(direction)+getattr(screw_box,joint.axis[1]+"len")/2
    assert spec.length-.50<=reach<=depth-.30,(name,reach)
    assert abs((screw_box.center-origin).cross(direction).Length)<1e-5,name
    return [name,host,screw,thread.replace("M25","M2.5"),spec.od,spec.length,spec.pilot,depth,
            *[round(value,4) for value in (reach,min(reach,spec.length),depth-reach,2*tip)],full_boss,
            *[round(value,4) for value in origin.toTuple()],*vector]


def check(parts,tapped_fork=()):
    rows = []
    for prefix,fastener,host,thread,vector,depth,qty in patterns:
        joint = next(item for item in joints if item.prefix==fastener)
        names = sorted(name for name in parts if name.startswith(prefix))
        screws = {key:solid.BoundingBox().center for key,solid in parts.items() if key.startswith(fastener)}
        if prefix=="C_fork_insert":
            for index in tapped_fork:
                del screws[f"C_fork_screw_{index}"]
                qty -= 1
        assert len(names)==len(screws)==qty,prefix
        direction = cq.Vector(vector)
        for name in names:
            site = parts[name].Center()
            screw, = [key for key,center in screws.items() if (center-site).cross(direction).Length<1e-5]
            del screws[screw]
            rows.append(gauge(name,parts,host,thread,vector,depth,screw,joint))
    return rows


def main():
    coupon()
    parts = read_parts("camera_infinity.step") | read_parts("lomo_lightbox.step")
    rows = check(parts)
    with (folder/"heatsets.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow(["site","print","screw","thread","knurl_OD","length","pilot","depth","reach",
                         "nominal_overlap","floor_gap","tool_OD_12mm","stock_twice_knurl_OD","X","Y","Z",
                         "press_X","press_Y","press_Z"])
        writer.writerows(rows)
    print(len(rows),"seats, including both mutually exclusive chambers")
    for name in ("B_dark_chamber","L_short_chamber"):
        shape = cq.importers.importStep(str(OUT/"alternatives"/(name+"_relieved.step"))).val()
        for row in rows:
            if row[1]==name:
                site,_,screw,thread = row[:4]
                joint = next(item for item in joints if screw.startswith(item.prefix))
                gauge(site,{**parts,name:shape},name,thread.replace(".",""),tuple(row[-3:]),row[7],screw,joint)
        print(name,"relief verified")


if __name__=="__main__":
    main()
