"""Ø82 flange, two bolt circles, dry sleeve and clocked pickup."""
import math
from dataclasses import dataclass

import cadquery as cq

import fasteners
from body import BUY, METAL, PRINT, axial, block, bolt_sites, bolts, layout, sheet_bend, shoulder, sleeve
from mechanism import CFG, drive, head_shift, lens, mount, travel
from nikkor import nikkor


spec = layout.retention
pattern = layout.pattern
seat = layout.insert_face
sites = tuple(bolt_sites(pattern))
rod_x = drive.tab_x+head_shift.real
width = drive.tab_width
strip = CFG.pickup
contact_y = CFG.direct.input[1]+CFG.direct.radius
floor,top = strip.center_z-mount.strap/2,strip.center_z+mount.strap/2


@dataclass(frozen=True)
class PickupLayout:
    levels: tuple = tuple(strip.levels)
    bottom: float = strip.bottom
    angle: float = mount.return_angle
    start: float = mount.return_start
    end: float = mount.return_end


standard_pickup = PickupLayout()


def spigot_end(layout):
    return layout.grip_face+layout.pattern.flange_thickness-layout.pattern.male_length


def flange(spec):
    rear = shoulder-spec.flange_thickness
    assert spec.thread_OD+spec.clearance_hole < spec.bolt_PCD < spec.flange_OD-spec.clearance_hole
    plate = sleeve(rear,shoulder,spec.flange_OD/2,spec.thread_OD/2)
    return plate.cut(*[axial(xpos,zpos,rear-1,shoulder+1,spec.clearance_hole/2)
                       for xpos,zpos in bolt_sites(spec)])


def knurl(start,end,radius):
    points = []
    for index in range(240):
        angle = math.tau*index/240
        depth = .65 if index%4 in (1,2) else 0
        points.append(((radius-depth)*math.cos(angle),(radius-depth)*math.sin(angle)))
    return cq.Workplane("XZ",origin=(0,end,0)).polyline(points).close().extrude(end-start).val()


def helicoid(spec):
    base = shoulder+spec.rear_land_height
    end = shoulder+mount.collapsed
    radius = spec.barrel_OD/2
    assert spec.male_bore < spec.thread_OD < spec.rear_land_OD < spec.barrel_OD
    assert spec.male_length>0 and 0<spec.rear_land_height<mount.collapsed-8
    spigot = axial(0,0,shoulder-spec.male_length,shoulder,spec.thread_OD/2)
    land = axial(0,0,shoulder,base,spec.rear_land_OD/2)
    shell = axial(0,0,base,end,radius-1)
    outside = spigot.fuse(land,shell,knurl(base+.4,base+5,radius),knurl(base+6,end-1,radius))
    return outside.cut(axial(0,0,shoulder-spec.male_length-1,shoulder+1,spec.male_bore/2),
                       axial(0,0,shoulder+1,end+1,mount.moving_OD/2+.25)).clean()


def flare():
    collar = pattern.collar
    face = layout.box_front
    step,lip = face+collar.ledge_height,face+collar.height
    nose = spigot_end(layout)+layout.baffle.engagement
    inner,outer = layout.baffle.tube_ID/2,layout.baffle.tube_OD/2
    transition = lip-layout.baffle.bore_lead
    profile = [(spec.mouth_radius,seat),(spec.rim_radius,seat),(spec.rim_radius,face),
               (collar.outer_radius,face),(collar.outer_radius,step),(collar.tip_radius,step),
               (collar.tip_radius,lip),(outer,lip),(outer,nose),(inner,nose),(inner,transition)]
    part = cq.Workplane("XY").polyline(profile).close().revolve(360,(0,0,0),(0,1,0)).val()
    for station,radius in ((face,collar.outer_radius),(step,collar.tip_radius),(lip,outer)):
        edge, = [item for item in part.Edges() if item.geomType()=="CIRCLE" and
                 abs(item.Center().y-station)<1e-5 and abs(item.radius()-radius)<1e-5]
        part = part.fillet(.2,[edge])
    height = transition-seat
    radial = spec.mouth_radius-inner
    root_wall = ((outer+.2-inner)*height+(.2+lip-transition)*radial)/math.hypot(height,radial)-.2
    assert root_wall>=outer-inner
    return bolts(part,seat-1,face+1,spec.sleeve_bore,pattern)


def fittings():
    radius = spec.head_diameter/2
    edge = spec.head_height-radius+1.5
    mouth = radius+edge+spec.inset
    depth = mouth-pattern.clearance_hole/2
    assert .0<edge<.5 and 0<depth<pattern.flange_thickness
    assert (pattern.bolt_PCD-pattern.thread_OD)/2-mouth>.3
    ring = flange(pattern)
    bolt = fasteners.cylinder(radius,0,edge).fuse(
        cq.Solid.makeCone(radius,1.5,radius-1.5,(0,0,edge)),fasteners.cylinder(1.5,spec.head_height,spec.screw))
    bolt = fasteners.recess(bolt,0,"hex",2,1.2)
    nut = (cq.Workplane("XZ",origin=(0,seat,0)).polygon(6,2*spec.nut_AF/math.sqrt(3))
           .extrude(spec.nut_height).val().cut(axial(0,0,seat-spec.nut_height-1,seat+1,1.5)))
    parts = {"A_light_sleeve":(flare(),PRINT,"graphite")}
    for index,(xpos,zpos) in enumerate(sites):
        sink = cq.Solid.makeCone(mouth,mouth-depth,depth,(xpos,shoulder,zpos),(0,-1,0))
        ring = ring.cut(sink)
        screw = fasteners.along_y(bolt,xpos,shoulder-spec.inset,zpos,-1)
        rotation = -math.degrees(math.atan2(zpos,xpos))-30
        clocked = nut.rotate((0,0,0),(0,1,0),rotation).translate((xpos,0,zpos))
        parts[f"A_M3_screw_{index}"] = screw,BUY,"hardware"
        parts[f"A_M3_nut_{index}"] = clocked,BUY,"trim"
    parts["A_female_M65x1_envelope"] = ring,BUY,"metal"
    assert all(solid.isValid() and len(solid.Solids())==1 for solid,_,_ in parts.values())
    return parts


def buttons():
    gauge = fasteners.button(4,layout.outer.button_length)
    return {f"A_outer_screw_{index}":(fasteners.along_y(gauge,xpos,layout.fork_front,zpos,-1),BUY,"trim")
            for index,(xpos,zpos) in enumerate(layout.receiver_sites())}


def strip_sections(rail_floor=floor,tip=contact_y,fixture=standard_pickup):
    front = lens.register-mount.plate-strip.shim
    bend_y = front-mount.strap-mount.bend_radius
    bend_z = rail_floor-mount.bend_radius
    nose = tip+head_shift.imag
    assert strip.slot_width<strip.slot_length<=fixture.levels[1]-fixture.levels[0]-1
    assert min(bend_z-max(fixture.levels),min(fixture.levels)-fixture.bottom)>strip.slot_length/2+1
    root = (cq.Workplane("XZ",origin=(rod_x,front,0)).moveTo(0,(bend_z+fixture.bottom)/2)
            .rect(width,bend_z-fixture.bottom).extrude(mount.strap).edges("|Y and <Z").fillet(1))
    for level in fixture.levels:
        tool = (cq.Workplane("XZ",origin=(rod_x,front+1,level))
                .slot2D(strip.slot_length,strip.slot_width,90).extrude(mount.strap+2))
        root = root.cut(tool)
    half = strip.rail_width/2
    wide = width/2
    middle = bend_y-14
    rail = (cq.Workplane("XY",origin=(rod_x,0,rail_floor)).moveTo(wide,bend_y).lineTo(wide,middle+5)
            .bezier([(wide,middle),(half,middle),(half,middle-5)],includeCurrent=True)
            .lineTo(half,nose).lineTo(-half,nose).lineTo(-half,middle-5)
            .bezier([(-half,middle),(-wide,middle),(-wide,middle+5)],includeCurrent=True)
            .lineTo(-wide,bend_y).close().extrude(mount.strap))
    return root.val(),rail.val(),bend_y,bend_z


def pickup_blank(rail_floor=floor,tip=contact_y,fixture=standard_pickup):
    root,rail,bend_y,bend_z = strip_sections(rail_floor,tip,fixture)
    allowance = math.pi/2*(mount.bend_radius+mount.bend_k*mount.strap)
    back = bend_y+mount.bend_radius
    base = root.rotate((0,0,0),(1,0,0),90).translate((-rod_x,0,-back))
    link = (cq.Workplane("XY").center(0,-bend_z-allowance/2)
            .rect(width,allowance).extrude(mount.strap).val())
    flat = rail.translate((-rod_x,-bend_z-allowance-bend_y,-rail_floor))
    return base.fuse(link,flat).clean(),allowance


def adapter():
    stock = mount.adapter
    face = lens.register-mount.plate
    seat = face-stock.rise
    assert 0<stock.web<stock.rise and lens.rear_cell_diameter<stock.skirt_ID<mount.moving_ID
    rim = sleeve(seat,face,stock.outside/2,stock.bore/2)
    thread = axial(0,0,seat-stock.skirt_height,seat,mount.moving_ID/2)
    return rim.fuse(thread).cut(axial(0,0,seat-stock.skirt_height-1,face-stock.web,stock.skirt_ID/2)).clean()


def return_point(along,across,fixture=standard_pickup):
    angle = math.radians(fixture.angle)
    return complex(along,-across)*complex(math.cos(angle),math.sin(angle))


def connector(flat=False,fixture=standard_pickup):
    start,end = fixture.start,fixture.end
    tangent = mount.return_tangent
    radius = mount.bend_radius
    face = lens.register
    gauge = mount.plate
    back = face-gauge
    base = (cq.Workplane("XZ",origin=(0,face,0)).moveTo(0,tangent)
            .lineTo(start-3,tangent).lineTo(start-3,tangent-1.5)
            .threePointArc((start-1.5,tangent-3),(start,tangent-1.5))
            .lineTo(start,tangent).lineTo(end,tangent).lineTo(end,25)
            .threePointArc((end-7+math.sqrt(24.5),25-math.sqrt(24.5)),(end-7,18))
            .bezier([(54,18),(tangent,3),(tangent,0)],includeCurrent=True)
            .threePointArc((0,-tangent),(0,tangent)).close().extrude(gauge).val())
    if flat:
        allowance = math.pi/2*(radius+mount.bend_k*gauge)
        span = mount.return_height-radius+allowance
        edge = block(start,end,back,face,tangent,tangent+span)
    else:
        turn = sheet_bend(face+radius,tangent,radius,gauge,start,end).mirror("XZ",(0,face+radius,0))
        lip = block(start,end,face+radius,face+mount.return_height,tangent+radius,tangent+radius+gauge)
        edge = turn.fuse(lip)
    plate = base.fuse(edge).clean().mirror("XY").rotate((0,0,0),(0,1,0),-fixture.angle)
    cutters = [axial(0,0,back-1,face+1,mount.copal_bore/2)]
    cutters.extend(axial(rod_x,level,back-1,face+1,1.1) for level in fixture.levels)
    plate = plate.cut(*cutters)
    return plate.rotate((0,0,0),(1,0,0),90).translate((0,0,-back)) if flat else plate


def pickup(rail_floor=floor,tip=contact_y,fixture=standard_pickup):
    face = lens.register
    plate = face-mount.plate
    right = rod_x+width/2
    foot,rail,bend_y,bend_z = strip_sections(rail_floor,tip,fixture)
    corner = sheet_bend(bend_y,bend_z,mount.bend_radius,mount.strap,rod_x-width/2,right)
    rod = foot.fuse(corner,rail).clean()
    back = plate-strip.shim-mount.strap
    nut_face = back-strip.washer
    count = round(strip.shim/.5)
    assert abs(count*.5-strip.shim)<1e-6
    parts = {}
    for level in fixture.levels:
        for index in range(count):
            high = plate-index*.5
            shim = sleeve(high-.5,high,2.5,1.55).translate((rod_x,0,level))
            parts[f"A_pickup_shim_{level}_{index}"] = shim,BUY,"hardware"
        washer = sleeve(nut_face,back,2.5,1.1).translate((rod_x,0,level))
        nut = (cq.Workplane("XZ",origin=(rod_x,nut_face,level)).polygon(6,2*strip.nut_af/math.sqrt(3))
               .extrude(strip.nut_depth).val().cut(axial(rod_x,level,nut_face-strip.nut_depth-1,nut_face+1,1)))
        parts[f"A_pickup_washer_{level}"] = washer,BUY,"metal"
        parts[f"A_pickup_nut_{level}"] = nut,BUY,"hardware"
        screw = fasteners.cylinder(1.9,-2,0).fuse(fasteners.cylinder(1,0,strip.screw))
        screw = fasteners.recess(screw,-2,"hex",1.5,1)
        parts[f"A_pickup_screw_{level}"] = fasteners.along_y(screw,rod_x,face,level,-1),BUY,"metal"
    parts["A_pickup_plate"] = connector(fixture=fixture),METAL,"sleeve"
    parts["A_pushrod"] = rod.clean(),METAL,"metal"
    return parts


def front(add):
    for name,part in (fittings()|buttons()|pickup()).items():
        add(name,*part)
    add("A_male_M65x1_envelope",helicoid(pattern),BUY,"lens")
    add("A_M65_adapter",adapter(),BUY,"graphite")
    plate = lens.register-mount.plate-mount.adapter.rise
    add("A_translating_sleeve",sleeve(plate-16,plate,mount.moving_OD/2,mount.moving_ID/2),BUY,"sleeve")
    nikkor(add,lens.register)


def outer_access(parts,layout,translating):
    fork = parts["C_saddle"][0]
    plane = layout.fork_front
    radius = layout.outer.clearance_hole/2
    tool_radius = 3.8
    approach = 100
    reach_limit = plane+approach
    plate = parts["A_pickup_plate"][0]
    assert plate.BoundingBox().ymax+travel<reach_limit
    sites = []
    for index,(xpos,zpos) in enumerate(layout.receiver_sites()):
        button = parts[f"A_outer_screw_{index}"][0]
        arm = parts["D_upper_arm" if zpos>0 else "D_lower_arm"][0]
        bore = axial(xpos,zpos,layout.box_front,plane,radius)
        bearing = axial(xpos,zpos,layout.box_front,plane,4.9).cut(bore)
        assert abs(bore.intersect(fork).Volume())<1e-5 and abs(bearing.cut(fork).Volume())<1e-5
        assert button.distance(fork)<1e-5
        head = axial(xpos,zpos,plane,plane+2.2,tool_radius)
        path = axial(xpos,zpos,plane+.001,reach_limit,tool_radius)
        swept = axial(xpos,zpos,plane+.001-travel,reach_limit,tool_radius)
        bounds = [probe.BoundingBox().wrapped for probe in (path,swept)]
        for bound in bounds:
            bound.Enlarge(2)
        assert path.distance(fork)>0
        plate_gap = swept.distance(plate)
        assert plate_gap>1,(index,plate_gap)
        gaps = {}
        for name,(solid,_,_) in parts.items():
            if solid is button or solid is fork:
                continue
            moving = name in translating
            if bounds[moving].IsOut(solid.BoundingBox().wrapped):
                continue
            probe = swept if moving else path
            gaps[name] = probe.distance(solid)
            assert gaps[name]>.5,(index,name,gaps[name])
        nearest = min(gaps,key=gaps.get)
        assert gaps[nearest]<2
        gap = head.distance(arm)
        assert gap>.5
        sites.append({"xz_mm":[xpos,zpos],"head_to_strap_mm":round(gap,4),
                      "path_to_plate_mm":round(plate_gap,4),"path_to_strap_mm":round(path.distance(arm),4),
                      "nearest_obstacle":nearest,"clearance_mm":round(gaps[nearest],4),
                      "barrel_radial_margin_mm":round(layout.outer.bolt_PCD/2-tool_radius-layout.pattern.barrel_OD/2,4)})
    reach = layout.outer.button_length-mount.strap
    return {"outer":sites,"access_stage":"Lens, adapter, helicoid and pushrod installed.",
            "clear_approach_diameter_mm":2*tool_radius,"approach_length_mm":approach,
            "axial_focus_sweep_mm":travel,
            "reach_mm":reach,"pilot_floor_gap_mm":CFG.heatsets.M4.depth-reach}


def check_inner_pattern(parts):
    radius = pattern.bolt_PCD/2
    assert sites==((radius,0),(0,radius),(-radius,0),(0,-radius))
    axes = {"A_light_sleeve":(spec.sleeve_bore,sites),"C_saddle":(spec.sleeve_bore,sites),
            "A_female_M65x1_envelope":(pattern.clearance_hole,sites),
            "D_upper_arm":(pattern.clearance_hole,sites[:2]),"D_lower_arm":(pattern.clearance_hole,sites[2:])}
    for name,(diameter,expected) in axes.items():
        found = set()
        for edge in parts[name][0].Edges():
            if edge.geomType()!="CIRCLE" or abs(edge.radius()*2-diameter)>1e-5:
                continue
            center = edge.arcCenter()
            if abs(math.hypot(center.x,center.z)-radius)<1e-5:
                found.add((round(center.x,6),round(center.z,6)))
        assert found==set(expected),(name,found,expected)
    return {"inner_M3_xz_mm":sites,"matched_inner_bores":list(axes),
            "grip_root_inner_ligament_mm":radius-layout.grip_inner-pattern.clearance_hole/2}


def joint_checks(parts,boxname):
    guard = parts["A_light_sleeve"][0]
    box = parts[boxname][0]
    fork = parts["C_saddle"][0]
    barrel = parts["A_male_M65x1_envelope"][0]
    ring = parts["A_female_M65x1_envelope"][0]
    land = sleeve(seat-.08,seat,spec.rim_radius-.03,spec.chamber_radius+.03)
    assert abs(land.cut(box).Volume())<1e-5
    assert abs(land.translate((0,.08,0)).cut(guard).Volume())<1e-5
    assert max(fork.distance(guard),fork.distance(box),guard.distance(box),ring.distance(barrel))<1e-5
    cell = axial(0,0,lens.register-lens.rear_projection,lens.register+travel,lens.rear_cell_diameter/2)
    assert guard.distance(cell)>1 and guard.distance(barrel)>pattern.collar.axial_allowance
    front = {key:shape for key,(shape,_,_) in parts.items() if key.startswith(
        ("A_female","A_light","A_M3","C_saddle","D_"))}
    report = check_inner_pattern(parts)
    closures = []
    for index,(xpos,zpos) in enumerate(sites):
        screw = parts[f"A_M3_screw_{index}"][0]
        nut = parts[f"A_M3_nut_{index}"][0]
        arm = parts["D_upper_arm" if index<2 else "D_lower_arm"][0]
        for piece in (screw,nut):
            center = piece.BoundingBox().center
            assert math.hypot(center.x-xpos,center.z-zpos)<1e-5
        support = sleeve(layout.grip_rear,layout.grip_face,pattern.clearance_hole/2+1,
                         pattern.clearance_hole/2).translate((xpos,0,zpos))
        assert abs(support.cut(arm).Volume())<1e-5
        assert max(screw.distance(ring),arm.distance(fork),arm.distance(ring),nut.distance(guard))<1e-5
        assert screw.distance(barrel)>spec.inset-.001
        assert nut.BoundingBox().ymin-screw.BoundingBox().ymin>=.5-1e-5
        tip = axial(xpos,zpos,seat-.15,seat,2.45)
        assert abs(tip.cut(nut,screw).Volume())<1e-5
        closures.append(tip)
        gauges = [axial(xpos,zpos,seat-65,seat-.001,spec.socket_OD/2),
                  axial(xpos,zpos,shoulder+.001,shoulder+65,spec.head_diameter/2)]
        for gauge in gauges:
            for name,solid in front.items():
                if solid is nut or solid is screw or gauge.BoundingBox().wrapped.IsOut(solid.BoundingBox().wrapped):
                    continue
                assert abs(gauge.intersect(solid).Volume())<1e-5,(index,name)
        sweep = axial(xpos,zpos,seat-spec.nut_height,seat,spec.nut_AF/math.sqrt(3))
        assert abs(sweep.intersect(box).Volume())<1e-5
    report |= {"socket_OD_before_box_mm":spec.socket_OD,"screw_projection_mm":round(seat-shoulder+spec.inset+spec.screw,4),
              "nut_height_mm":spec.nut_height,"head_recess_mm":spec.inset,
              "cell_radial_gap_mm":round(guard.distance(cell),4),
              "spigot_clearance_mm":round(guard.distance(barrel),4),
              "dry_contact_radial_width_mm":round(spec.rim_radius-spec.chamber_radius,4),
              "nut_corner_to_box_mm":round(spec.chamber_radius-pattern.bolt_PCD/2-spec.nut_AF/math.sqrt(3),4),
              "nut_corner_to_mouth_mm":round(pattern.bolt_PCD/2-spec.nut_AF/math.sqrt(3)-spec.mouth_radius,4)}
    return report,closures
