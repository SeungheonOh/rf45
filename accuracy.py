"""Reconstruct the link from measured STEP axes, straight pickup and machined edge."""
import csv
import json
import math

import cadquery as cq
import numpy as np
from OCP.gp import gp_Pnt, gp_Vec
from scipy.interpolate import PchipInterpolator

import audit
import linkage
from body import pin, support_sections
from mechanism import OUT, arcmin, drive, fits, head_shift, lens, mag, mirror, motion, mount, output, pivot, return_load, rf, spring, travel
from mounting import pickup, return_point, standard_pickup, strip, strip_sections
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
    key_parts = {"C_saddle","C_rocker","C_shell_lower","C_flush_service_cover"}
    targets = {name:part for name,part in parts.items() if name.startswith("C_") and name!="C_input_roller"
               and (name in key_parts or not rail.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped))}
    moving = {name:part for name,part in parts.items() if linkage.group(name)=="rocker" and name!="C_input_roller"}
    gaps = {}
    for extension in np.linspace(0,travel,15):
        tube = gauge(nose+extension-.10)
        obstacles = linkage.pose(moving,extension) if extension else targets|moving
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
    nose = head_shift.imag+drive.input_y+drive.roller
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
    setting = np.radians(trim.eccentric_limit_deg)
    axis = motion(0).axis
    fine = min(abs((.095*axis*(1-np.exp(sign*1j*setting))).imag) for sign in [-1,1])
    stroke = (strip.slot_length-strip.slot_width)/2
    shift = np.max(abs(target_z-raw_z))
    assert shift<stroke-.1 and coarse<fine,(shift,stroke,coarse,fine)
    drift = travel*(1-math.cos(pitch))
    center_error = .08+(middle+coarse)*math.sin(pitch)
    half = (mount.strap+.05)/2/math.cos(angle+pitch)
    run = (head_shift.imag+rf.front-nose+.1)*math.tan(angle+pitch)
    wheel = 1-half-center_error
    lower = height-70.5-half-center_error-run
    upper = 73.45-height-half-center_error-run
    assert min(wheel,lower,upper)>.05,(wheel,lower,upper)
    corridor = pickup_corridor(nose,math.tan(angle+pitch),half+center_error+.03)
    return {"cases":required.size,"bracket_pitch_limit_deg":np.degrees(pitch),"pickup_pitch_limit_deg":1,
            "corridor_clearances_mm":corridor,"corridor_half_width_allowance_mm":.50,
            "bracket_position_bound_mm":.30,"pickup_reach_bound_mm":.40,"pickup_height_bound_mm":.30,
            "gauge_bound_mm":.05,"mid_travel_center_setting_mm":.08,"slot_half_stroke_mm":stroke,
            "max_vertical_adjustment_mm":shift,"ideal_matched_shim_range_mm":[required.min(),required.max()],
            "coarse_residual_mm":coarse,"min_eccentric_authority_mm":fine,"tilt_travel_error_mm":drift,
            "outer_race_height_margin_mm":wheel,"pad_gap_bound_mm":lower,"opening_roof_gap_bound_mm":upper}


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


def pickup_screen(force):
    pieces = pickup()
    board = pieces["A_pickup_plate"][0]
    adjustment = pickup_adjustment()
    gauge = mount.strap-adjustment["gauge_bound_mm"]
    section = (strip.rail_width-.2)*gauge
    rod_inertia = section*gauge**2/12
    upright_inertia = (drive.tab_width-strip.slot_width-.3)*gauge**3/12
    leg = strip.center_z-max(strip.levels)+2
    rod = pieces["A_pushrod"][0]
    run = rod.BoundingBox().ylen+1
    buckling = math.pi**2*drive.steel_modulus*rod_inertia/(2*run)**2
    compression = force*run/(drive.steel_modulus*section)
    weight = rod.Volume()*7.93e-6*9.81
    moment = weight*(lens.register-rod.Center().y)
    width,bending,twisting = tab_flex(board,force,mount.plate-.05,moment)
    samples = {}
    for thickness,folded in [(1,False),(mount.plate,False),(mount.plate,True)]:
        _,flex,twist = tab_flex(board,force,thickness,0,folded)
        samples[f"{thickness:g} mm {'folded' if folded else 'flat'}"] = flex+twist
    upright = ((force+weight)*leg**3/3+moment*leg**2/2)/(drive.steel_modulus*upright_inertia)
    available = fits.input_error-bending-twisting-compression-upright-adjustment["tilt_travel_error_mm"]
    return {"connector_force_only_mm":samples,"connector_min_sheet_mm":mount.plate-.05,
            "connector_root_radius_mm":20,"strip_gravity_moment_Nmm":moment,
            "tab_width_proxy_mm":width,"board_bend_mm":bending,"board_twist_at_tip_mm":twisting,
            "rail_buckling_proxy_N":buckling,"straight_compression_mm":compression,
            "upright_bending_proxy_mm":upright,"sheet_mass_g":weight/9.81*1000,"adjustment":adjustment,
            "input_budget_left_for_elbow_and_other_drift_mm":available}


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


def recover(parts,grid):
    def axis(name):
        return audit.center(parts,"C_"+name)
    fulcrum,shaft = axis("fulcrum"),axis("spindle")
    pickup = axis("input_roller")-fulcrum
    initial = pickup/abs(pickup)
    assert abs(fulcrum-head_shift-pivot)<1e-6 and abs(shaft-head_shift-mirror)<1e-6
    roller = axis("output_roller")
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    origin = audit.center(parts,"C_spindle")
    face = top_face(parts["C_profile_cam"])
    edges = segments(face.outerWire(),origin)
    angle = np.arcsin((pickup.imag+grid)/abs(pickup))
    output = (roller-fulcrum)/initial
    measured = [audit.first_contact(fulcrum-shaft+output*rotation,edges,radius)
                for rotation in np.exp(1j*angle)]
    measured = np.asarray(measured)
    peak = max(abs(measured-motion(grid).theta))*60/arcmin
    assert peak<.05 and min(np.diff(measured))>0,peak
    profile, = [edge._geomAdaptor() for edge in face.outerWire().Edges() if edge._geomAdaptor().FirstParameter()<-.5]
    point,derivative = gp_Pnt(),gp_Vec()
    parameters = np.linspace(profile.FirstParameter(),profile.LastParameter(),12001)
    values = []
    for parameter in parameters:
        profile.D1(float(parameter),point,derivative)
        values.append((complex(point.X(),point.Y())-origin,complex(derivative.X(),derivative.Y())))
    flank,tangent = np.array(values).T
    state = motion(parameters)
    deviation = max(abs(flank-state.contact))
    assert deviation<5e-6,deviation
    starts,ends = edges.T
    paths = ends-starts
    def error(center):
        relative = center-starts
        fraction = np.clip((relative/paths).real,0.,1.)
        return abs(min(abs(relative-paths*fraction))-radius)
    residual = max(error(center) for center in state.pitch[::4])
    assert residual<.0001,residual
    curvature = np.gradient(np.unwrap(np.angle(tangent)))/abs(np.gradient(flank))
    assert min(1+radius*curvature)>0
    arc_length = np.r_[0.,np.cumsum(abs(np.diff(flank)))]
    def curve(error):
        pitch = flank-1j*(radius+error)*tangent/abs(tangent)
        baseline = shaft-fulcrum
        assert max(np.diff(abs(pitch)))<0
        polar = PchipInterpolator(abs(pitch)[::-1],np.unwrap(np.angle(pitch))[::-1],extrapolate=False)
        def solve(phase,face_distance=False):
            vector = output*np.exp(1j*phase)-baseline
            if face_distance:
                return np.interp(abs(vector),polar.x,arc_length[::-1],left=np.nan,right=np.nan)
            return np.angle(vector*np.exp(-1j*polar(abs(vector))))
        return solve
    nominal = curve(0.)
    assert max(abs(nominal(angle)-motion(grid).theta))<1e-6
    checks = {"first_contact_error_arcsec":peak,"edge_error_mm":deviation,
              "runout_stations":len(state.pitch[::4]),"full_runout_gap_error_mm":residual,
              "minimum_flank_radius_mm":min(1/abs(curvature))}
    checks["roller_bend"] = bend_width(face,origin,flank,tangent)
    reserve = nominal(angle[0],face_distance=True)
    assert abs(reserve-.88)<.005,reserve
    checks["infinity_face_mm"] = reserve
    return curve,measured,checks


def load_screen(parts,state):
    gravity = {"mirror":0.,"rocker":0.}
    for name,part in parts.items():
        group = linkage.group(name)
        if group not in gravity:
            continue
        center = mirror if group=="mirror" else pivot
        density = {"C_profile_cam":2.7,"C_rocker":2.81,"C_first_surface":2.5,
                   "C_input_eccentric":2.81,"C_yaw_carrier":trim.density}.get(name,7.85)
        gravity[group] += 9.81e-6*part.Volume()*density*abs(audit.center(parts,name)-head_shift-center)
    drag = drive.friction_Nmm+gravity["mirror"]
    adverse = gravity["rocker"]*state.rate
    normal = (state.torque+drag)/state.arm
    returned = (state.torque-drag)*state.slope-adverse
    push = (state.torque+drag)*state.slope+adverse
    pressure = np.arccos(np.clip(state.arm/abs(state.lever),-1,1))
    roller_angle = state.pressure
    input_spin = -np.tan(state.phi)/drive.roller-state.rate
    output_spin = abs(state.tangent)/drive.roller+(state.rate-state.slope)*(-1)
    rates = 2*(state.rate+state.slope)+abs(input_spin)+abs(output_spin)
    stress = returned-.05*rates
    assert min(stress)>0 and min(output_spin)>0 and min(state.arm)>0
    assert max(abs((state.normal*state.velocity.conjugate()).real-state.slope*state.arm))<1e-12
    return normal,{"gravity_Nmm":gravity,"cam_length_mm":sum(abs(np.diff(state.contact))),
        "arm_mm":[min(state.arm),max(state.arm)],"peak_normal_N":max(normal),
        "peak_rocker_angle_deg":np.degrees(max(state.pressure)),
        "peak_mirror_angle_to_normal_deg":np.degrees(max(pressure)),
        "peak_roller_pressure_deg":np.degrees(max(roller_angle)),
        "peak_roller_side_N":max(normal*np.sin(roller_angle)),
        "peak_push_N":max(push),"minimum_return_N":min(returned),"min_output_spin_rad_per_mm":min(output_spin),
        "extra_equal_bearing_drag_at_stall_Nmm":min(returned/rates),"return_with_extra_0.05_Nmm_N":min(stress)}


def compliance(parts,state,force):
    def beam(name,axis,rotation,load_point,normal):
        face = top_face(parts[name])
        lines = np.concatenate([segments(wire,axis) for wire in face.Wires()])*rotation
        first,last = lines.T
        deflection = np.zeros_like(force)
        thickness = parts[name].BoundingBox().zlen
        for station in np.arange(min(load_point.real)+.05,-2.,.1):
            active = (first.real<station)!=(last.real<station)
            start = first[active]
            delta = (last-first)[active]
            heights = np.sort((start+delta*(station-start.real)/delta.real).imag)
            low,high = heights[::2],heights[1::2]
            width = sum(high-low)
            assert width>0
            mid = sum(high**2-low**2)/(2*width)
            inertia = thickness*sum((high-mid)**3-(low-mid)**3)/3
            distance = ((load_point-complex(station,mid))*normal.conjugate()).imag
            compliance = distance**2/inertia+normal.real**2/(thickness*width)
            deflection += force*(load_point.real<station)*compliance*.1/69000
        return deflection
    blade_point = state.contact
    blade = beam("C_profile_cam",audit.center(parts,"C_spindle"),1,blade_point,state.normal*np.exp(-1j*state.theta))
    rotation = -1j/motion(0).axis
    end = np.full(len(force),output)
    rocker = beam("C_rocker",audit.center(parts,"C_fulcrum"),rotation,-1j*end,-1j*state.normal/state.axis)
    roller = parts["C_output_roller"].Center().z
    cantilever = roller-75.6
    pin_inertia = math.pi*linkage.pins["C_output_pin"].min_od**4/64
    axle = force*cantilever**3/(3*drive.steel_modulus*pin_inertia)
    return {"blade_mm":max(blade),"rocker_output_mm":max(rocker),"axle_mm":max(axle),
            "combined_mm":max(blade+rocker+axle)}


def adjusted_loads(grid,phase,arm,turn,gravity):
    rotation = np.exp(1j*phase)
    rate = 1/(arm*rotation).real
    slope = np.gradient(turn,grid,edge_order=2)
    lever = pivot+output*rotation-mirror
    velocity = 1j*output*rotation*rate
    tangent = velocity-1j*lever*slope
    normal = -1j*tangent/abs(tangent)
    reach = (normal*lever.conjugate()).imag
    cosine = (velocity*normal.conjugate()).real/abs(velocity)
    assert min(reach)>0 and min(cosine)>0
    torque = return_load(turn).torque
    drag = drive.friction_Nmm+gravity["mirror"]
    force = (torque+drag)/reach
    rocker = gravity["rocker"]*rate
    push = (torque+drag)*slope+rocker
    returned = (torque-drag)*slope-rocker
    input_spin = -(arm*rotation).imag*rate/drive.roller-rate
    output_spin = abs(tangent)/drive.roller-rate+slope
    rates = 2*(rate+slope)+abs(input_spin)+abs(output_spin)
    assert min(output_spin)>0 and min(returned-.05*rates)>0
    envelope = .05*torque*slope
    return (max(force),np.degrees(np.arccos(min(cosine))),max(push),min(returned),min(returned-.05*rates),
            min(returned-envelope-.05*rates),max(push+envelope))


def trim_screen(parts,grid,curve,flex,gravity=None,*,trial_cam_error=None):
    shaft = audit.center(parts,"C_spindle")
    fulcrum = audit.center(parts,"C_fulcrum")
    center = audit.bush_axis(parts)-fulcrum
    axis = center/abs(center)
    horizontal = audit.front_normal(parts)
    boss = audit.center(parts,"C_park_stop")-fulcrum
    radius = parts["C_park_stop"].BoundingBox().xlen/2
    cam_error = fits.cam_error if trial_cam_error is None else trial_cam_error
    normal = cam_error+fits.follower_error+2*fits.axis_excursion+flex
    zero_curve = curve(0.)
    variations = [curve(-normal),curve(normal)]
    drift = fits.input_error+fits.axis_excursion
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    worst = [0.,0.]
    clearance,margin = np.inf,np.inf
    minimum_face = np.inf
    adjusted_cases = []
    count = 0
    for eccentric in (.095,.100,.105):
        for setting in np.linspace(-trim.eccentric_limit_deg,trim.eccentric_limit_deg,9):
            for play in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
                arm = abs(center)-eccentric*np.exp(1j*np.radians(setting))-1j*play/2
                for residual in (0.,-.008,.008):
                    height = (arm*axis).imag+residual
                    zero = zero_curve(np.arcsin(height/abs(arm))-np.angle(arm))
                    for sign in (-1,1):
                        phase = np.arcsin((height+grid+sign*drift)/abs(arm))-np.angle(arm)
                        forward = np.exp(1j*phase)
                        gap = (boss/forward).imag-radius-linkage.web
                        offset = abs((arm*forward+fulcrum-head_shift).real-drive.tab_x)
                        clearance = min(clearance,min(gap))
                        margin = min(margin,strip.rail_width/2-max(offset))
                        for solve in variations:
                            turn = solve(phase)
                            reserve = solve(phase[0],face_distance=True)
                            assert reserve>0,reserve
                            minimum_face = min(minimum_face,reserve)
                            if gravity is not None:
                                adjusted_cases.append(adjusted_loads(grid,phase,arm,turn,gravity))
                            actual = turn-zero+sign*angular
                            for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                predicted,_ = reflection(horizontal*np.exp(1j*actual),advance,shaft.imag,rf.base)
                                assert np.isfinite(predicted).all() and np.all(np.diff(predicted)>0)
                                image = lens.f**2*predicted/(lens.f**2+predicted*(predicted-grid))
                                miss = abs(grid-image)+fits.loaded_register_error+fits.lens_fit_error
                                blur = max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
                                index = int(residual!=0)
                                worst[index] = max(worst[index],blur)
                                count += 1
    assert clearance>.10 and margin>1
    if trial_cam_error is None:
        assert minimum_face>.66,minimum_face
    result = {"neutral_mm":worst[0],"residual_mm":worst[1],"cases":count,"normal_allowance_mm":normal,
              "minimum_infinity_face_mm":minimum_face,
              "min_park_gap_mm":clearance,"min_rod_edge_mm":margin,"within_limit":bool(max(worst)<lens.blur_limit)}
    if adjusted_cases:
        force,pressure,push,returned,reserve,low_return,high_push = np.array(adjusted_cases).T
        assert min(low_return)>0
        result["adjusted_drive"] = {"cases":len(force),"peak_normal_N":max(force),
            "peak_roller_pressure_deg":max(pressure),"peak_push_N":max(push),
            "return_95_percent_spring_with_extra_drag_N":min(low_return),
            "push_105_percent_spring_N":max(high_push),
            "minimum_return_N":min(returned),"return_with_extra_0.05_Nmm_N":min(reserve)}
        result["adjusted_drive"]["minimum_infinity_face_mm"] = minimum_face
    return result


def stress_screen(parts,grid,curve,results):
    loads = results["loads"]
    angles = motion(np.linspace(0,linkage.park,1450)).theta
    load = return_load(angles)
    assert min(load.arm)>0 and min(load.length)>spring.free and max(load.length)<spring.max_length
    assert max(load.tension)<spring.max_load
    error = max(abs(np.gradient(load.length,angles,edge_order=2)+load.arm))
    assert error<1e-5
    loads["spring"] = {"part":spring.part,"through_park":True,"length_mm":[min(load.length),max(load.length)],
                       "force_N":[min(load.tension),max(load.tension)],"torque_Nmm":[min(load.torque),max(load.torque)],
                       "arm_mm":[min(load.arm),max(load.arm)],"virtual_work_arm_error_mm":error}
    trim_results = results["conditional_f4"]
    peak = trim_results["adjusted_drive"]["peak_push_N"]
    pickup = pickup_screen(peak)
    inertia = parts["C_rocker"].BoundingBox().zlen*(2*linkage.web)**3/12
    bend = peak*linkage.length**3/(3*69000*inertia)
    pickup["rocker_input_beam_mm"] = bend
    pickup["input_budget_left_for_elbow_and_other_drift_mm"] -= bend
    high = trim_results["adjusted_drive"]["push_105_percent_spring_N"]
    leftover = pickup_screen(high)["input_budget_left_for_elbow_and_other_drift_mm"]-bend*high/peak
    assert leftover>0
    pickup["input_budget_left_at_105_percent_spring_mm"] = leftover
    results["pickup"] = pickup
    stress = trim_screen(parts,grid,curve,1.5*results["flex"]["combined_mm"])
    assert trim_results["within_limit"] and stress["within_limit"]
    results["residual_at_1.5x_flex_mm"] = stress["residual_mm"]
    trials = []
    for error in sorted({fits.cam_error,.005,.010,.020,.100}):
        case = trim_results if error==fits.cam_error else trim_screen(
            parts,grid,curve,results["flex"]["combined_mm"],trial_cam_error=error)
        trials.append({"normal_error_mm":error,"peak_blur_mm":max(case["neutral_mm"],case["residual_mm"]),
                       "infinity_face_mm":case["minimum_infinity_face_mm"],"blur_ok":case["within_limit"],
                       "reserve_ok":bool(case["minimum_infinity_face_mm"]>.66)})
    results["cam_tolerance_at_nominal_flex"] = trials


def fit_screen(parts):
    cover = parts["C_flush_service_cover"]
    bridge = parts["C_bearing_bridge"]
    access = pin(audit.bush_axis(parts),76.9,91,2.8)
    tool_gap = min(parts[name].distance(access) for name in ("C_profile_cam","C_bearing_bridge"))
    lands = {}
    for name,seat in [("C_output_pin","C_rocker"),
                      ("C_output_pin","C_output_roller"),("C_spindle","C_profile_cam"),
                      ("C_spindle","C_mirror_upper_MR74"),("C_fulcrum","C_pivot_upper_MR74")]:
        low,high = linkage.pins[name].full_land()
        bounds = parts[seat].BoundingBox()
        lands[name+" / "+seat] = min(high,bounds.zmax)-max(low,bounds.zmin)
    surface = parts["C_profile_cam"].BoundingBox()
    wheel = parts["C_output_roller"].BoundingBox()
    overlap = min(surface.zmax,wheel.zmax)-max(surface.zmin,wheel.zmin)
    for index in range(4):
        spacer = parts[f"C_bridge_spacer_{index}"]
        screw = parts[f"C_bridge_screw_{index}"]
        assert abs(spacer.BoundingBox().zlen-7)<1e-6
        assert max(cover.distance(spacer),bridge.distance(spacer))<1e-6
        assert abs(screw.BoundingBox().zmax-bridge.BoundingBox().zmax-.55)<1e-6
    for site,radius,bore in [(linkage.cam_hook,2.1,fits.pin_seat/2),(linkage.setup_hole,2.2,1.1)]:
        land = pin(site+head_shift+mirror,linkage.bottom,linkage.top,radius)
        target = math.pi*(radius**2-bore**2)*(linkage.top-linkage.bottom)
        assert abs(land.intersect(parts["C_profile_cam"]).Volume()-target)<1e-5
    assert overlap>1.99 and min(lands.values())>=1.399 and tool_gap>.1
    return {"tool_radial_gap_mm":tool_gap,"output_overlap_mm":overlap,"minimum_full_diameter_mm":lands,
            "bridge_thickness_mm":bridge.BoundingBox().zlen,"bridge_spacer_mm":spacer.BoundingBox().zlen,
            "raised_land_to_bridge_mm":bridge.BoundingBox().zmin-cover.BoundingBox().zmax}


def evaluate():
    parts = audit.read_parts(OUT/"cassette.step")
    grid = np.linspace(0,travel,1401)
    state = motion(grid)
    force,loads = load_screen(parts,state)
    flex = compliance(parts,state,force)
    print(loads,flex,flush=True)
    curve,angles,checks = recover(parts,grid)
    trim_results = trim_screen(parts,grid,curve,flex["combined_mm"],loads["gravity_Nmm"])
    results = {"positions":len(grid),"kinematics":checks,"loads":loads,
               "flex":flex,"conditional_f4":trim_results,"fits":fit_screen(parts)}
    stress_screen(parts,grid,curve,results)
    print(json.dumps(trim_results,default=float))
    (OUT/"checks"/"accuracy.json").write_text(json.dumps(results,indent=2,default=float,allow_nan=False)+"\n")
    with (OUT/"checks"/"motion.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        payload = return_load(state.theta)
        writer.writerow(("extension_mm mirror_deg rocker_deg effective_arm_mm normal_N rocker_pressure_deg mirror_pressure_deg "
                         "spring_length_mm spring_force_N spring_arm_mm spring_torque_Nmm").split())
        for row in zip(grid,np.degrees(angles),np.degrees(state.phi),state.arm,force,np.degrees(state.pressure),
                       np.degrees(np.arccos(np.clip(state.arm/abs(state.lever),-1,1))),
                       payload.length,payload.tension,payload.arm,payload.torque):
            writer.writerow([round(value,9) for value in row])


if __name__=="__main__":
    evaluate()
