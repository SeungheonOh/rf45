"""Reconstruct the link from measured STEP axes, straight pickup and machined edge."""
import csv
import json
import math

import cadquery as cq
import numpy as np
from OCP.gp import gp_Pnt, gp_Vec
from scipy.interpolate import PchipInterpolator

import adjusted
import audit
import reverse_accuracy
import taper
from body import pin
from mechanism import arcmin, drive, fits, head_shift, lens, mag, mirror, motion, rf, travel
from sleeve_review import save
from taper import folder, profile_part, shaft_part, stroke, swapped
from trim import trim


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


def bend_width(face,origin,flank,tangent):
    boundary = face.outerWire().Edges()
    target = origin+flank+1j*taper.stem_width*tangent/abs(tangent)
    probes = [cq.Vertex.makeVertex(point.real,point.imag,face.Center().z) for point in target[::20]]
    rim = min(boundary,key=lambda edge:probes[len(probes)//2].distance(edge))
    deviation = max(probe.distance(rim) for probe in probes)
    arcs = [edge for edge in boundary if edge.geomType()=="CIRCLE"]
    widths = [abs(edge.radius()-other.radius()) for index,edge in enumerate(arcs)
              for other in arcs[:index] if (edge.arcCenter()-other.arcCenter()).Length<1e-6]
    if taper.straight:
        assert not widths
        sides = [edge for edge in boundary if edge.geomType()=="LINE"]
        assert len(sides)==2 and abs(sides[0].distance(sides[1])-taper.stem_width)<1e-6
    else:
        assert len(widths)==2 and max(abs(width-taper.stem_width) for width in widths)<1e-6
    assert deviation<.001,deviation
    return {"width_mm":taper.stem_width,"arc_widths_mm":widths,"samples":len(probes),
            "max_outer_offset_error_mm":deviation}


def recover(parts,grid):
    def axis(name):
        return audit.center(parts,"C_"+name)
    fulcrum,shaft = axis("fulcrum"),axis("spindle")
    pickup = axis("input_roller")-fulcrum
    initial = pickup/abs(pickup)
    assert abs(fulcrum-head_shift-taper.pivot)<1e-6 and abs(shaft-head_shift-mirror)<1e-6
    roller = axis("output_roller")
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    origin = audit.center(parts,shaft_part)
    orientation = initial if swapped else 1.
    face = top_face(parts[profile_part])
    edges = segments(face.outerWire(),origin)/orientation
    angle = np.arcsin((pickup.imag+grid)/abs(pickup))
    output = roller-shaft if swapped else (roller-fulcrum)/initial
    if swapped:
        measured = [audit.first_contact(output.conjugate(),np.conj(fulcrum-shaft+edges*rotation),radius)
                    for rotation in np.exp(1j*angle)]
    else:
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
    flank,tangent = np.array(values).T/orientation
    state = stroke(parameters)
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
        if swapped:
            cosine = (abs(pitch)**2+abs(baseline)**2-abs(output)**2)/(2*abs(pitch)*abs(baseline))
            assert max(abs(cosine))<1
            phase = np.angle(baseline)-np.arccos(cosine)-np.unwrap(np.angle(pitch))
            turn = np.angle((pitch*np.exp(1j*phase)-baseline)/output)
            assert min(np.diff(phase))>0 and min(np.diff(turn))>0
            return PchipInterpolator(phase,turn,extrapolate=False)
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
    if taper.slim:
        checks["roller_bend"] = bend_width(face,origin,flank,tangent)
    if taper.straight:
        reserve = nominal(angle[0],face_distance=True)
        assert abs(reserve-.88)<.005,reserve
        checks["infinity_face_mm"] = reserve
    return curve,measured,checks


def load_screen(parts,state):
    gravity = {"mirror":0.,"rocker":0.}
    for name,part in parts.items():
        group = taper.group(name)
        if group not in gravity:
            continue
        center = mirror if group=="mirror" else taper.pivot
        density = {"C_profile_cam":2.7,"C_rocker":2.81,"C_first_surface":2.5,
                   "C_input_eccentric":2.81,"C_yaw_carrier":2.81}.get(name,7.85)
        gravity[group] += 9.81e-6*part.Volume()*density*abs(audit.center(parts,name)-head_shift-center)
    drag = drive.friction_Nmm+gravity["mirror"]
    adverse = gravity["rocker"]*state.rate
    normal = (state.torque+drag)/state.arm
    returned = (state.torque-drag)*state.slope-adverse
    push = (state.torque+drag)*state.slope+adverse
    pressure = np.arccos(np.clip(state.arm/abs(state.lever),-1,1))
    roller_angle = pressure if swapped else state.pressure
    input_spin = -np.tan(state.phi)/drive.roller-state.rate
    output_spin = abs(state.tangent)/drive.roller+(state.rate-state.slope)*(1 if swapped else -1)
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
    blade_point = state.lever*np.exp(-1j*state.theta) if swapped else state.contact
    blade = beam("C_profile_cam",audit.center(parts,"C_spindle"),1,blade_point,state.normal*np.exp(-1j*state.theta))
    rotation = -1j/stroke(0).axis
    end = state.contact if swapped else np.full(len(force),taper.output)
    rocker = beam("C_rocker",audit.center(parts,"C_fulcrum"),rotation,-1j*end,-1j*state.normal/state.axis)
    roller = parts["C_output_roller"].Center().z
    cantilever = taper.bottom-roller if swapped else roller-75.6
    pin_inertia = math.pi*taper.stock["C_output_pin"].min_od**4/64
    axle = force*cantilever**3/(3*drive.steel_modulus*pin_inertia)
    return {"blade_mm":max(blade),"rocker_output_mm":max(rocker),"axle_mm":max(axle),
            "combined_mm":max(blade+rocker+axle)}


def adjusted_loads(grid,phase,arm,turn,gravity):
    rotation = np.exp(1j*phase)
    rate = 1/(arm*rotation).real
    slope = np.gradient(turn,grid,edge_order=2)
    lever = taper.pivot+taper.output*rotation-mirror
    velocity = 1j*taper.output*rotation*rate
    tangent = velocity-1j*lever*slope
    normal = -1j*tangent/abs(tangent)
    reach = (normal*lever.conjugate()).imag
    cosine = (velocity*normal.conjugate()).real/abs(velocity)
    assert min(reach)>0 and min(cosine)>0
    spring = taper.preload+drive.rate_Nmm_per_rad*(stroke(travel).theta-turn)
    drag = drive.friction_Nmm+gravity["mirror"]
    force = (spring+drag)/reach
    rocker = gravity["rocker"]*rate
    push = (spring+drag)*slope+rocker
    returned = (spring-drag)*slope-rocker
    input_spin = -(arm*rotation).imag*rate/drive.roller-rate
    output_spin = abs(tangent)/drive.roller-rate+slope
    rates = 2*(rate+slope)+abs(input_spin)+abs(output_spin)
    assert min(output_spin)>0 and min(returned-.05*rates)>0
    return (max(force),np.degrees(np.arccos(min(cosine))),max(push),min(returned),min(returned-.05*rates))


def trim_screen(parts,grid,curve,flex,gravity=None):
    shaft = audit.center(parts,"C_spindle")
    pivot = audit.center(parts,"C_fulcrum")
    center = audit.bush_axis(parts)-pivot
    axis = center/abs(center)
    horizontal = audit.front_normal(parts)
    boss = audit.center(parts,"C_park_stop")-pivot
    radius = parts["C_park_stop"].BoundingBox().xlen/2
    normal = fits.cam_error+fits.follower_error+2*fits.axis_excursion+flex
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
                        gap = (boss/forward).imag-radius-taper.web
                        offset = abs((arm*forward+taper.pivot).real-taper.direct.tab)
                        clearance = min(clearance,min(gap))
                        margin = min(margin,taper.direct.width/2-max(offset))
                        for solve in variations:
                            turn = solve(phase)
                            if taper.straight:
                                reserve = solve(phase[0],face_distance=True)
                                assert reserve>.66,reserve
                                minimum_face = min(minimum_face,reserve)
                            if gravity is not None:
                                adjusted_cases.append(adjusted_loads(grid,phase,arm,turn,gravity))
                            actual = turn-zero+sign*angular
                            for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                predicted,_ = adjusted.reflection(horizontal*np.exp(1j*actual),advance,shaft.imag,rf.base)
                                assert np.isfinite(predicted).all() and np.all(np.diff(predicted)>0)
                                image = lens.f**2*predicted/(lens.f**2+predicted*(predicted-grid))
                                miss = abs(grid-image)+fits.loaded_register_error+fits.lens_fit_error
                                blur = max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
                                index = int(residual!=0)
                                worst[index] = max(worst[index],blur)
                                count += 1
    assert clearance>.10 and margin>1
    result = {"neutral_mm":worst[0],"residual_mm":worst[1],"cases":count,"normal_allowance_mm":normal,
              "min_park_gap_mm":clearance,"min_rod_edge_mm":margin,"within_limit":bool(max(worst)<lens.blur_limit)}
    if adjusted_cases:
        force,pressure,push,returned,reserve = np.array(adjusted_cases).T
        result["adjusted_drive"] = {"cases":len(force),"peak_normal_N":max(force),
            "peak_roller_pressure_deg":max(pressure),"peak_push_N":max(push),
            "minimum_return_N":min(returned),"return_with_extra_0.05_Nmm_N":min(reserve)}
        if taper.straight:
            result["adjusted_drive"]["minimum_infinity_face_mm"] = minimum_face
    return result


def slim_screen(parts,grid,state,curve,results):
    loads = results["loads"]
    loads["preload_Nmm"] = taper.preload
    loads["peak_normal_at_reference_preload_N"] = max(
        (state.torque+taper.reference[4]-taper.preload+drive.friction_Nmm+loads["gravity_Nmm"]["mirror"])/state.arm)
    trim_results = results["conditional_f4"]
    peak = trim_results["adjusted_drive"]["peak_push_N"]
    pickup = reverse_accuracy.pickup_screen(peak)
    inertia = parts["C_rocker"].BoundingBox().zlen*(2*taper.web)**3/12
    bend = peak*taper.length**3/(3*69000*inertia)
    pickup["rocker_input_beam_mm"] = bend
    pickup["input_budget_left_for_elbow_and_other_drift_mm"] -= bend
    assert pickup["input_budget_left_for_elbow_and_other_drift_mm"]>0
    results["pickup"] = pickup
    trials = []
    for width in (taper.stem_width-.25,taper.stem_width):
        sample = parts if width==taper.stem_width else parts|{
            "C_profile_cam":taper.blade(width).translate(((mirror+head_shift).real,(mirror+head_shift).imag,0))}
        force,_ = load_screen(sample,state)
        flex = compliance(sample,state,force)["combined_mm"]
        stress = trim_screen(sample,grid,curve,1.5*flex)
        trials.append({"width_mm":width,"flex_mm":flex,"residual_at_1.5x_flex_mm":stress["residual_mm"]})
    assert trim_results["within_limit"] and trials[-1]["residual_at_1.5x_flex_mm"]<lens.blur_limit
    results["blade_width_trials"] = trials


def fit_screen(parts):
    cover = parts["C_flush_service_cover"]
    bridge = parts["C_bearing_bridge"]
    access = pin(audit.bush_axis(parts),76.9,91,2.8)
    tool_gap = min(parts[name].distance(access) for name in ("C_profile_cam","C_bearing_bridge"))
    lands = {}
    for name,seat in [("C_output_pin","C_profile_cam" if swapped else "C_rocker"),
                      ("C_output_pin","C_output_roller"),("C_spindle","C_profile_cam"),
                      ("C_spindle","C_mirror_upper_MR74"),("C_fulcrum","C_pivot_upper_MR74")]:
        low,high = taper.stock[name].full_land()
        bounds = parts[seat].BoundingBox()
        lands[name+" / "+seat] = min(high,bounds.zmax)-max(low,bounds.zmin)
    surface = parts[profile_part].BoundingBox()
    wheel = parts["C_output_roller"].BoundingBox()
    overlap = min(surface.zmax,wheel.zmax)-max(surface.zmin,wheel.zmin)
    for index in range(4):
        spacer = parts[f"C_bridge_spacer_{index}"]
        screw = parts[f"C_bridge_screw_{index}"]
        assert abs(spacer.BoundingBox().zlen-7)<1e-6
        assert max(cover.distance(spacer),bridge.distance(spacer))<1e-6
        assert abs(screw.BoundingBox().zmax-bridge.BoundingBox().zmax-.55)<1e-6
    for site,radius,bore in [(taper.cam_hook,1.7,.65),(taper.setup_hole,2.2,1.1)]:
        land = pin(site+head_shift+mirror,taper.bottom,taper.top,radius)
        target = math.pi*(radius**2-bore**2)*(taper.top-taper.bottom)
        assert abs(land.intersect(parts["C_profile_cam"]).Volume()-target)<1e-5
    assert overlap>1.99 and min(lands.values())>=1.399 and tool_gap>.1
    return {"tool_radial_gap_mm":tool_gap,"output_overlap_mm":overlap,"minimum_full_diameter_mm":lands,
            "bridge_thickness_mm":bridge.BoundingBox().zlen,"bridge_spacer_mm":spacer.BoundingBox().zlen,
            "raised_land_to_bridge_mm":bridge.BoundingBox().zmin-cover.BoundingBox().zmax}


def evaluate():
    assert taper.front
    parts = audit.read_parts(folder/"cassette.step")
    grid = np.linspace(0,travel,1401)
    state = stroke(grid)
    force,loads = load_screen(parts,state)
    flex = compliance(parts,state,force)
    print(loads,flex,flush=True)
    curve,angles,checks = recover(parts,grid)
    trim_results = trim_screen(parts,grid,curve,flex["combined_mm"],loads["gravity_Nmm"] if taper.slim else None)
    results = {"positions":len(grid),"roller_on_mirror":swapped,"kinematics":checks,"loads":loads,
               "flex":flex,"conditional_f4":trim_results,"fits":fit_screen(parts),
               "pickup":reverse_accuracy.pickup_screen(loads["peak_push_N"])}
    if taper.slim:
        slim_screen(parts,grid,state,curve,results)
    print(json.dumps(trim_results,default=float))
    save("accuracy.json",results,folder)
    with (folder/"motion.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow("extension_mm mirror_deg rocker_deg effective_arm_mm normal_N rocker_pressure_deg mirror_pressure_deg".split())
        for row in zip(grid,np.degrees(angles),np.degrees(state.phi),state.arm,force,np.degrees(state.pressure),
                       np.degrees(np.arccos(np.clip(state.arm/abs(state.lever),-1,1)))):
            writer.writerow([round(value,9) for value in row])


if __name__=="__main__":
    evaluate()
