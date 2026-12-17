"""Reconstruct the link from measured STEP axes, straight pickup and machined edge."""
import math

import cadquery as cq
import numpy as np

import audit
import linkage
from body import support_sections
from mechanism import OUT, arcmin, drive, head_shift, lens, mount, rf, travel
from mounting import return_point, standard_pickup, strip, strip_sections
from trim import compliance as carrier_compliance, trim


def reflection(horizontal,advance,position,base):
    wall,post,lands = carrier_compliance()
    motion_at_lands = (advance-trim.preload)*lands/(wall+post)
    tilt = math.atan((motion_at_lands[1]-motion_at_lands[0])/np.ptp(trim.land_z))
    shift = np.interp(rf.axis_z,trim.land_z,motion_at_lands)
    normal = horizontal*math.cos(tilt)
    lateral = 1-2*normal.real**2
    forward = -2*normal.real*normal.imag
    vertical = -2*normal.real*math.sin(tilt)
    assert min(forward)>0 and np.allclose(lateral**2+forward**2+vertical**2,1)
    intercept = shift/horizontal.real
    inverse = -lateral/((base+intercept)*forward)
    reduced = inverse/(1+(position-lens.front_H_at_infinity-lens.f)*inverse)
    extension = 2*lens.f**2*reduced/(1+np.sqrt(1-(2*lens.f*reduced)**2))
    return extension,np.arcsin(vertical)/arcmin


def pickup_corridor(nose,spread,half_height):
    parts = audit.read_parts(OUT/"Toyo.step")
    reach = head_shift.imag+rf.front+.1
    span = strip.rail_width/2+.5
    center = strip.center_z
    def gauge(start):
        end = half_height+(reach-start)*spread
        corners = [(start,center-half_height),(start,center+half_height),(reach,center+end),(reach,center-end)]
        return (cq.Workplane("YZ",origin=(drive.tab_x+head_shift.real-span,0,0))
                .polyline(corners).close().extrude(2*span).val())
    rail = gauge(nose-.10)
    key_parts = {"C_saddle","C_shell_lower","C_flush_service_cover"}
    targets = {name:part for name,part in parts.items() if name.startswith("C_") and linkage.group(name)=="static"
               and (name in key_parts or not rail.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped))}
    moving = {name:part for name,part in parts.items()
              if linkage.group(name) in ("rocker","mirror","spring") and name!="C_rocker"}
    gaps = {}
    for extension in np.linspace(0,travel,15):
        tube = gauge(nose+extension-.10)
        obstacles = targets|linkage.pose(moving,extension)
        for name,part in obstacles.items():
            if name in key_parts or not tube.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped):
                gap = tube.distance(part)
                assert gap>.02,(name,extension,gap)
                gaps[name] = round(min(gap,gaps.get(name,np.inf)),4)
    assert key_parts<=gaps.keys()
    return gaps


def pickup_adjustment():
    _,_,bend_y,bend_z = support_sections()
    _,_,leg_y,leg_z = strip_sections()
    from mounting import contact_y
    nose = head_shift.imag+contact_y
    height = strip.center_z
    pitch = np.arctan(.25/50)
    angle = np.radians(1)
    middle = travel/2
    support,rail,seat_y,seat_z,cut_y,cut_z,gauge = np.meshgrid(
        np.linspace(-pitch,pitch,11),np.linspace(-angle,angle,21),[-.30,.30],[-.30,.30],
        [-.40,.40],[-.30,.30],[mount.strap-.05,mount.strap+.05],indexing="ij")
    edge = gauge/2*abs(np.sin(rail-support))
    station = nose+middle+edge-bend_y
    target_y = bend_y+seat_y+station*np.cos(support)-(height-bend_z)*np.sin(support)
    target_z = bend_z+seat_z+station*np.sin(support)+(height-bend_z)*np.cos(support)
    raw_y = leg_y+middle+cut_y+(nose-leg_y)*np.cos(rail)-(height-leg_z)*np.sin(rail)
    raw_z = leg_z+cut_z+(nose-leg_y)*np.sin(rail)+(height-leg_z)*np.cos(rail)
    required = strip.shim+raw_y-target_y
    selected = np.clip(np.round(required/strip.shim_step)*strip.shim_step,strip.shim_min,strip.shim_max)
    coarse = max(strip.shim_step/2,np.max(abs(required-selected)))
    stroke = (strip.slot_length-strip.slot_width)/2
    shift = np.max(abs(target_z-raw_z))
    assert shift<stroke-.1 and coarse<.006,(shift,stroke,coarse)
    drift = travel*(1-math.cos(pitch))
    center_error = .08+(middle+coarse)*math.sin(pitch)
    half = (mount.strap+.05)/2/math.cos(angle+pitch)
    run = (head_shift.imag+rf.front-nose+.1)*math.tan(angle+pitch)
    wheel = 1.25-half-center_error
    lower = height-73.65-half-center_error-run
    upper = 76.80-height-half-center_error-run
    assert min(wheel,lower,upper)>.05,(wheel,lower,upper)
    corridor = pickup_corridor(nose,math.tan(angle+pitch),half+center_error+.03)
    return {"cases":required.size,"bracket_pitch_limit_deg":np.degrees(pitch),"pickup_pitch_limit_deg":1,
            "corridor_clearances_mm":corridor,"corridor_half_width_allowance_mm":.50,
            "bracket_position_bound_mm":.30,"pickup_reach_bound_mm":.40,"pickup_height_bound_mm":.30,
            "gauge_bound_mm":.05,"mid_travel_center_setting_mm":.08,"slot_half_stroke_mm":stroke,
            "max_vertical_adjustment_mm":shift,"ideal_matched_shim_range_mm":[required.min(),required.max()],
            "coarse_residual_mm":coarse,"tilt_travel_error_mm":drift,
            "rocker_height_margin_mm":wheel,"window_lower_gap_bound_mm":lower,"opening_roof_gap_bound_mm":upper}


def tab_flex(board,force,thickness,moment,folded=True,rail_height=strip.center_z,fixture=standard_pickup):
    axis = complex(drive.tab_x+head_shift.real,np.mean(fixture.levels))
    direction = axis/abs(axis)
    front = max((face for face in board.Faces() if face.geomType()=="PLANE" and abs(face.Center().y-lens.register)<.01),
                key=lambda part:part.Area())
    outline = np.array([complex(point.x,point.z)/direction for point in front.outerWire().sample(.002)[0]])
    right = np.roll(outline,-1)
    holes = [complex(axis.real,level)/direction for level in fixture.levels]
    fold = [(return_point(along,across,fixture)/direction).real for along in (fixture.start,fixture.end)
            for across in (mount.return_tangent,mount.return_tangent+mount.bend_radius+mount.plate)]
    low,high = max(fold[:2]),min(fold[2:])
    lip = mount.return_height-mount.bend_radius
    spacing = mount.bend_radius+(thickness+lip)/2
    widths,bend,shear = [],[],[]
    for station in np.arange(20.125,max(hole.real for hole in holes),.25):
        active = (outline.real<station)!=(right.real<station)
        left = outline[active]
        line = right[active]-left
        spans = np.sort((left+line*(station-left.real)/line.real).imag).reshape(-1,2)
        span = max(spans,key=np.ptp)
        removed = sum(2*math.sqrt(max(0,1.1**2-(station-hole.real)**2)) for hole in holes)
        net = np.ptp(span)-removed
        widths.append(net)
        arm = complex(axis.real,rail_height)/direction-station-1j*np.mean(span)
        inertia = net*thickness**3/12
        if folded and low<station<high:
            inertia += thickness*(lip**3/12+net*lip/(net+lip)*spacing**2)
        lever = arm.real+2.7*direction.real
        bend.append(lever*(force*lever+moment*direction.imag)/inertia)
        offset = abs(arm.imag)+2.7*direction.imag
        shear.append(offset*(force*offset+moment*direction.real)/((net-.63*thickness)*thickness**3/3))
    assert min(widths)>2
    return min(widths),sum(bend)*.25/drive.steel_modulus,sum(shear)*.25/75000


def top_face(solid):
    return max(solid.Faces(),key=lambda surface:surface.Center().z)


def segments(wire,origin):
    pieces = []
    for edge in wire.Edges():
        path = edge._geomAdaptor()
        last = path.LastParameter()
        count = 1 if edge.geomType()=="LINE" else 1520 if path.FirstParameter()<-.5 else 180
        fraction = np.linspace(0,1,count+1)
        if path.FirstParameter()>=0:
            fraction = .5*(1-np.cos(np.pi*fraction))
        grid = path.FirstParameter()+(last-path.FirstParameter())*fraction
        points = np.array([complex(value.X(),value.Y())-origin for value in map(path.Value,grid)])
        pieces.append(np.column_stack((points[:-1],points[1:])))
    return np.concatenate(pieces)


def bend_width(face,origin,flank,tangent,width=drive.blade_width):
    boundary = face.outerWire().Edges()
    target = origin+flank+1j*width*tangent/abs(tangent)
    probes = [cq.Vertex.makeVertex(point.real,point.imag,face.Center().z) for point in target[::20]]
    rim = min(boundary,key=lambda edge:probes[len(probes)//2].distance(edge))
    deviation = max(probe.distance(rim) for probe in probes)
    arcs = [edge for edge in boundary if edge.geomType()=="CIRCLE"]
    widths = [abs(edge.radius()-other.radius()) for index,edge in enumerate(arcs)
              for other in arcs[:index] if (edge.arcCenter()-other.arcCenter()).Length<1e-6]
    assert not widths
    sides = [edge for edge in boundary if edge.geomType()=="LINE"]
    assert len(sides)==2 and abs(sides[0].distance(sides[1])-width)<1e-6
    assert deviation<.001,deviation
    return {"width_mm":width,"arc_widths_mm":widths,"samples":len(probes),
            "max_outer_offset_error_mm":deviation}


if __name__=="__main__":
    from drive_check import verify
    verify()
