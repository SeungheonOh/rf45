"""Removable seals for the Ø82 camera studies. All dimensions are millimetres."""
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
import trimesh

from body import BUY, block, sleeve, strap_root
from build import loading_check, loading_pose
from graflok import exit_check
from holder import slide_check
from mechanism import back, lomo_seat, mount
from printcheck import assess


def frame_outline(frame,side,free):
    width = side*frame.width/2
    lug = side*(frame.groove_width+(frame.tab_interference if free else 0))/2
    def edge(radius,length,station):
        points = [(-length-width,radius+width)]
        for center in (-station,station):
            points.extend([(center-4,radius+width),(center-2,radius+lug),
                           (center+2,radius+lug),(center+4,radius+width)])
        return points
    top = edge(frame.center_z,frame.center_x,40)
    right = [(high,-along) for along,high in edge(frame.center_x,frame.center_z,30)]
    half = top+right
    return half+[(-horizontal,-vertical) for horizontal,vertical in half]


def rear_seal(frame,seat,free=False):
    thick = frame.free if free else frame.depth
    path = cq.Workplane("XZ",origin=(0,seat+frame.depth,0))
    for side in (1,-1):
        path = path.polyline(frame_outline(frame,side,free)).close()
    return path.extrude(thick).val()


def spigot_end(layout):
    return layout.grip_face+layout.pattern.flange_thickness-layout.pattern.male_length


def mount_seals(layout):
    collar = layout.pattern.collar
    floor = layout.box_front+collar.height
    seal = sleeve(floor,spigot_end(layout),collar.pocket_radius,collar.ring_inner)
    band = sleeve(layout.grip_rear,layout.grip_face,layout.pattern.seal_outer_radius,33.25)
    root = strap_root(layout.grip_face,layout)
    sectors = band.cut(root,root.mirror("XY")).clean().Solids()
    assert len(sectors)==2 and all(piece.isValid() for piece in sectors)
    pieces = {"D_gap_seal_"+side:(piece,BUY,"seal") for side,piece in
              zip(("left","right"),sorted(sectors,key=lambda item:item.Center().x))}
    pieces["A_throat_seal"] = seal,BUY,"seal"
    return pieces


def back_seal(layout,instant):
    name,seat = ("L_gate_seal",lomo_seat) if instant else ("B_gate_seal",back.film_depth)
    return {name:(rear_seal(layout.pattern.rear_frame,seat),BUY,"seal")}


def air_test(box,ring,frame_seal,layout,seat):
    frame = layout.pattern.rear_frame
    end = spigot_end(layout)
    center = (0,(seat+end)/2,0)
    outside = (92,seat,0)
    boundary = block(-95,95,seat-20,end+8,-78,78)
    cover = block(-frame.center_x,frame.center_x,seat-.5,seat-.25,-frame.center_z,frame.center_z)
    contact = block(-frame.center_x,frame.center_x,seat-.25,seat,-frame.center_z,frame.center_z)
    band = contact.cut(block(-frame.center_x+.5,frame.center_x-.5,seat-1,seat+1,
                             -frame.center_z+.5,frame.center_z-.5))
    rear_cap = cover.fuse(band).clean()
    front_cap = cq.Solid.makeCylinder(layout.pattern.thread_OD/2,.5,(0,end,0),(0,1,0))
    air = boundary.cut(box,rear_cap,front_cap)
    def connected(domain):
        volumes = domain.Solids()
        assert all(part.isValid() for part in volumes)
        interior = [part for part in volumes if part.isInside(center)]
        assert len(interior)==1 and any(part.isInside(outside) for part in volumes)
        return interior[0].isInside(outside)
    split_ring = ring.cut(block(0,40,end-.10,end+1,-.05,.05))
    split_frame = frame_seal.cut(block(0,70,seat-1,seat+.10,-.05,.05))
    results = {"both_seals":connected(air.cut(ring,frame_seal)),
               "throat_notch_0.10":connected(air.cut(split_ring,frame_seal)),
               "back_notch_0.10":connected(air.cut(ring,split_frame))}
    assert not results["both_seals"] and results["throat_notch_0.10"] and results["back_notch_0.10"],results
    return results


def compression(free,seated):
    squeeze = 1-seated/free
    assert .10 <= squeeze <= .30,(free,seated)
    return round(100*squeeze,3)


def throat_check(layout):
    spec = layout.pattern
    collar = spec.collar
    start = layout.box_front
    floor = start+collar.height
    end = spigot_end(layout)
    seated = end-floor
    aperture = mount.throat/2
    spigot = spec.male_bore/2
    tangent = aperture+(spigot-aperture)*collar.height/(end-start)
    assert aperture>spigot and collar.ring_inner>collar.exit_radius>tangent
    assert collar.pocket_radius-collar.ring_inner>=1
    assert collar.outer_radius-max(aperture,collar.pocket_radius)>=1
    clearances = {"lip_to_flange_axial":layout.grip_face-floor-collar.rim_height,
                  "lip_to_grip_radial":layout.grip_inner-collar.outer_radius,
                  "spigot_inner_land":collar.ring_inner-spigot,
                  "spigot_outer_land":spec.thread_OD/2-collar.pocket_radius,
                  "lip_to_original_ray_envelope":collar.exit_radius-tangent,
                  "ring_to_original_ray_envelope":collar.ring_inner-tangent}
    assert min(clearances.values())>0,clearances
    return {"spigot_end_y":end,"seal_floor_y":floor,"seated_mm":round(seated,4),
            "rim_wall_mm":round(collar.outer_radius-collar.pocket_radius,4),
            "throat_squeeze_percent":compression(collar.ring_free,seated),
            "sector_squeeze_percent":compression(spec.sector_free,layout.grip_face-layout.grip_rear),
            "original_envelope_radius_at_floor":round(tangent,4),
            "clearances_mm":{key:round(value,4) for key,value in clearances.items()}}


def print_screen(box,instant):
    bounds = box.BoundingBox()
    center = bounds.center
    local = box.translate((-center.x,-center.y,-bounds.zmin))
    with TemporaryDirectory() as folder:
        path = Path(folder)/"chamber.stl"
        assert local.exportStl(str(path),tolerance=.008 if instant else .004,angularTolerance=.07,relative=False)
        mesh = trimesh.load_mesh(path)
        assert mesh.is_volume and mesh.is_watertight and mesh.body_count==1
        result = assess(mesh)
        assert result["opposed_hits_under_1mm"]==0,result
        return result | {"watertight":True,"triangles":len(mesh.faces),"shell_count":int(mesh.body_count)}


def seal_check(parts,layout,instant):
    seat = lomo_seat if instant else back.film_depth
    box = parts["L_short_chamber" if instant else "B_dark_chamber"][0]
    holder = parts["L_Graflok_case" if instant else "B_Toyo_frame"][0]
    frame = layout.pattern.rear_frame
    ring = parts["A_throat_seal"][0]
    gate = parts["L_gate_seal" if instant else "B_gate_seal"][0]
    spigot = parts["A_male_M65x1_envelope"][0]
    for seal in (ring,gate):
        assert seal.isValid() and len(seal.Solids())==1
    def supported(seal,face,low,high,shift):
        skin = seal.translate((0,shift,0)).intersect(block(-75,75,low,high,-65,65))
        assert skin.Volume()>1 and abs(skin.cut(face).Volume())<1e-5
    end = spigot_end(layout)
    floor = layout.box_front+layout.pattern.collar.height
    supported(ring,spigot,end,end+.05,.05)
    supported(ring,box,floor-.05,floor,-.05)
    supported(gate,holder,seat-.05,seat,-.05)
    supported(gate,box,seat+frame.depth,seat+frame.depth+.05,.05)
    area = gate.Volume()/frame.depth
    checks = {"connected_to_outside":air_test(box,ring,gate,layout,seat),
              "chamber_mesh":print_screen(box,instant),
              "full_footprints_supported":True,"gate_contact_mm2":round(area,3),
              "gate_squeeze_percent":compression(frame.free,frame.depth)}
    if instant:
        return checks | exit_check(parts)
    channel = {name:part for name,part in parts.items() if part[0].BoundingBox().zmin<68}
    opened = loading_pose(channel)
    opened["B_gate_seal"] = rear_seal(frame,seat,True),BUY,"seal"
    loading = loading_check(channel,opened)
    clearance = loading["sliding_gap_each_face_mm"]-(frame.free-frame.depth)
    assert clearance>0
    force = loading["total_seated_force_N"]/2
    return checks | slide_check(channel) | {"unloaded_rib_to_seal_mm":round(clearance,4),
            "spring_force_N":round(force*2,4),"seal_force_target_max_N":round(force,4),
            "average_pressure_target_max_kPa":round(force*1000/area,4)}
