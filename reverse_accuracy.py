"""Read back the functional cam edge, then screen preload, flex and calibrated trim."""
import csv
import math

import numpy as np
from OCP.gp import gp_Pnt, gp_Vec
from scipy.interpolate import PchipInterpolator

import adjusted
import audit
from build import group
from mechanism import (arcmin, drive, fits, head_shift, lens, mag, mirror, motion, mount, travel)
from reverse_drive import (back_lane, checks, crossed, folder, pivot, stop_land, stroke, tab, front, rear, selected,
                           rear_contour, front_contour,
                           width as rod_width)
from reverse_fit import floor, top, pickup, layout, cap_z
from body import pin, ring
from reverse_review import read, rim
from sleeve_review import save
from trim import trim


def loads(parts,fulcrum=pivot,intermediate=None):
    torques = {"mirror":0.,"rocker":0.}
    axes = {"mirror":mirror,"rocker":fulcrum}
    if intermediate is not None:
        torques["relay"] = 0.
        axes["relay"] = intermediate.relay
    densities = {"C_profile_cam":2.7,"C_yaw_carrier":2.81,"C_first_surface":2.5,
                 "C_rocker":2.81,"C_input_eccentric":2.81}
    for name,shape in parts.items():
        kind = group(name) if intermediate is None else intermediate.group(name)
        if kind not in torques:
            continue
        mass = shape.Volume()*densities.get(name,7.85)*1e-6
        anchor = axes[kind]
        torques[kind] += mass*9.81*abs(audit.center(parts,name)-head_shift-anchor)
    return torques


def rolling(parts,geometry):
    state = stroke(np.linspace(0,travel,1401),geometry)
    gravity = loads(parts,geometry[0])
    rocker_rate = 1/(geometry[1]*np.cos(state.phi))
    input_spin = -np.tan(state.phi)/drive.roller-rocker_rate
    sense = np.sign(geometry[3].imag)
    output_spin = state.slope-sense*abs(state.tangent)/drive.roller-rocker_rate
    rates = abs(input_spin)+abs(output_spin)+2*rocker_rate+2*state.slope
    drag = drive.friction_Nmm+gravity["mirror"]
    resisted = state.torque+drag
    normal = resisted/state.arm
    adverse = gravity["rocker"]*rocker_rate
    returned = (state.torque-drag)*state.slope-adverse
    assert min(returned)>0
    tangent = np.gradient(state.pitch)
    curvature = np.gradient(np.unwrap(np.angle(tangent)))/abs(tangent)
    direction = np.degrees(np.angle(state.tangent/1j)-state.theta)
    slope = np.degrees(np.arcsin(abs(np.cos(np.radians(direction)))))
    return {"close_preload_Nmm":geometry[-1],"pressure_max_deg":np.degrees(max(state.pressure)),
            "working_face_from_horizontal_deg_at_stops":list(slope[[0,-1]]),
            "min_return_with_extra_0.05_Nmm_per_bearing_N":min(returned-.05*rates),
            "mean_pressure_deg":np.mean(np.degrees(state.pressure)),
            "working_flank_min_radius_mm":min(abs(1/curvature+sense*drive.roller)),
            "flank_from_local_forward_deg_at_stops":list(direction[[0,-1]]),
            "peak_roller_normal_N":max(normal),"peak_roller_transverse_N":max(normal*np.sin(state.pressure)),
            "peak_push_N":max(resisted*state.slope+adverse),"min_return_N":min(returned),
            "additional_equal_drag_per_bearing_at_stall_Nmm":min(returned/rates),
            "min_pitch_speed_mm_per_mm":min(abs(state.tangent)),
            "input_bearing_reversals":int(np.count_nonzero(np.diff(np.sign(input_spin[abs(input_spin)>1e-9])))),
            "output_bearing_reversals":int(np.count_nonzero(np.diff(np.sign(output_spin[abs(output_spin)>1e-9]))))}


def rise_angle(geometry,outline):
    points = stroke(np.array([0.,travel]),geometry).contact
    controls, = [data for kind,data in outline(points,1,1) if kind=="bezier" and
                 len(data)==4 and min(data.real)>-35 and abs(data[-1].imag-data[0].imag)>18]
    first,middle,last = np.diff(controls)
    fraction = np.linspace(0.,1.,1001)
    tangent = first*(1-fraction)**2+2*middle*fraction*(1-fraction)+last*fraction**2
    return max(np.degrees(np.arctan2(abs(tangent.imag),abs(tangent.real))))


def cover_check(parts):
    driver = pin(audit.bush_axis(parts),cap_z+.01,91.,2.8)
    near = [part.distance(driver) for name,part in parts.items() if name.startswith("C_")
            and name!="C_shell_upper" and not driver.BoundingBox().wrapped.IsOut(part.BoundingBox().wrapped)]
    assert min(near)>.05
    checks = []
    for index,site in enumerate(layout.tapped,2):
        solid = parts["C_flush_service_cover"]
        screw = parts[f"C_fork_screw_{index}"]
        center = site+head_shift
        land = ring(center,70.51,75.39,2.5,1.255)
        assert abs(land.cut(solid).Volume())<1e-5
        assert abs(pin(center,70.5,75.4,1.249).intersect(solid).Volume())<1e-5
        assert screw.distance(solid)<1e-5
        end = screw.BoundingBox().zmax
        assert 4.5<end-70.5<4.6 and 75.4-end>.30
        checks.append({"site":index,"nominal_reach_mm":end-70.5,"tip_to_land_end_mm":75.4-end})
    return {"thread_envelopes":checks,"eccentric_tool_diameter_mm":5.6,"tool_radial_gap_mm":min(near)}


def pickup_screen(force):
    width = 6.
    thickness = mount.plate
    axis = complex(tab+head_shift.real,48.)
    reach = abs(axis)-35.
    overhang = (71.75-axis.imag)*axis/abs(axis)
    inertia = width*thickness**3/12
    twist = width*thickness**3/3*(1-.63*thickness/width)
    bending = force*((reach+overhang.imag)**3-overhang.imag**3)/(3*drive.steel_modulus*inertia)
    twisting = force*(overhang.real+1.6)**2*reach/(75000*twist)
    if rear:
        board = pickup()["A_pickup_lensboard"][0]
        front = max((face for face in board.Faces() if abs(face.Center().y-lens.register)<.01),key=lambda part:part.Area())
        direction = axis/abs(axis)
        outline = np.array([complex(point.x,point.z)/direction for point in front.outerWire().sample(.002)[0]])
        right = np.roll(outline,-1)
        widths,bend,shear = [],[],[]
        for station in np.arange(35.125,abs(axis),.25):
            active = (outline.real<station)!=(right.real<station)
            left = outline[active]
            line = right[active]-left
            span = (left+line*(station-left.real)/line.real).imag
            assert len(span)==2
            holes = sum(2*math.sqrt(max(0,2.15**2-(station-(complex(tab+head_shift.real,level)/direction).real)**2))
                        for level in (44,52))
            net = np.ptp(span)-holes
            widths.append(net)
            arm = complex(tab+head_shift.real,71.85)/direction-station-1j*np.mean(span)
            bend.append((arm.real+2.7*direction.real)**2/(net*thickness**3/12))
            shear.append((abs(arm.imag)+2.7*direction.imag)**2/((net-.63*thickness)*thickness**3/3))
        width = min(widths)
        bending = force*sum(bend)*.25/drive.steel_modulus
        twisting = force*sum(shear)*.25/75000
    section = (rod_width-.8)*(top-floor)
    rod_inertia = section*(top-floor)**2/12
    buckling = math.pi**2*drive.pickup_modulus*rod_inertia/(2*70)**2
    compression = force*70/(drive.pickup_modulus*section)
    return {"tab_width_proxy_mm":width,"board_bend_mm":bending,"board_twist_at_tip_mm":twisting,
            "rail_buckling_proxy_N":buckling,"straight_compression_mm":compression,
            "input_budget_left_for_elbow_and_other_drift_mm":fits.input_error-bending-twisting-compression}


def section_screen(parts,state,normal_force,start=None):
    boundary = rim(parts)
    modulus = 69000.
    moment = []
    sections = []
    if start is None:
        start = -77. if front else -69. if rear else -80.
    for station in np.arange(start,-2.,.25):
        first,second = boundary.T
        active = (first.real<=station)!=(second.real<=station)
        left = first[active]
        line = (second-first)[active]
        heights = np.sort((left+line*(station-left.real)/line.real).imag)
        assert len(heights)==2
        width = np.ptp(heights)
        thickness = 1.35 if not rear and -56<=station<=-39 else 2.8
        for center,radius in ((-10,1.1),(-5,.65)):
            width -= 2*math.sqrt(max(0,radius**2-(station-center)**2))
        sections.append(width)
        assert width>0
        inertia = thickness*width**3/12
        arm = state.contact-complex(station,np.mean(heights))
        normal = state.normal*np.exp(-1j*state.theta)
        lever = (arm*normal.conjugate()).imag
        moment.append((lever**2/inertia+normal.real**2/(thickness*width))*.25/modulus)
    deflection = np.sum(moment,axis=0)*normal_force
    return deflection,min(sections)


def pitch_fits(parts,solution=stroke,sense=np.sign(selected[3].imag)):
    top = max(parts["C_profile_cam"].Faces(),key=lambda item:item.Center().z)
    working, = [edge for edge in top.outerWire().Edges() if edge._geomAdaptor().FirstParameter()<-.5]
    profile = working._geomAdaptor()
    position,derivative = gp_Pnt(),gp_Vec()
    origin = audit.center(parts,"C_spindle")
    parameters = np.linspace(profile.FirstParameter(),profile.LastParameter(),12001)
    values = []
    for parameter in parameters:
        profile.D1(float(parameter),position,derivative)
        values.append((complex(position.X(),position.Y())-origin,complex(derivative.X(),derivative.Y())))
    flank,tangent = np.array(values).T
    direction = sense*1j*tangent/abs(tangent)
    radius = parts["C_output_roller"].BoundingBox().xlen/2
    def pitch(delta):
        locus = flank+(radius+delta)*direction
        if abs(locus[-1])<abs(locus[0]):
            locus = locus[::-1]
        assert min(np.diff(abs(locus)))>0
        return PchipInterpolator(abs(locus),np.unwrap(np.angle(locus)),extrapolate=False)
    discrepancy = max(abs(flank-solution(parameters).contact))
    assert discrepancy<.000005,discrepancy
    return pitch,discrepancy


def adjusted_loads(parts,geometry):
    result = {"close_preload_Nmm":geometry[-1]}
    torques = loads(parts)
    grid = np.linspace(0,travel,1401)
    ideal = stroke(grid,geometry)
    drag = torques["mirror"]+drive.friction_Nmm
    force = (ideal.torque+drag)/ideal.arm
    flex,minimum_span = section_screen(parts,ideal,force)
    pitch,discrepancy = pitch_fits(parts)
    hub = audit.center(parts,"C_spindle")
    bearing = audit.center(parts,"C_fulcrum")
    center = audit.bush_axis(parts)
    neutral = (center-bearing)/abs(center-bearing)
    length = abs(center-bearing)
    secondary = (audit.center(parts,"C_output_pin")-bearing)/neutral
    boss = audit.center(parts,"C_park_stop")-bearing
    stop_radius = parts["C_park_stop"].BoundingBox().xlen/2
    horizontal = audit.front_normal(parts)
    def solve(arm,height,curve):
        axis = (np.sqrt(abs(arm)**2-height**2)+1j*height)/arm
        output = bearing-hub+secondary*axis
        angle = np.angle(output*np.exp(-1j*curve(abs(output))))
        assert np.isfinite(angle).all()
        return angle,axis
    nominal = pitch(0)
    installed = (audit.center(parts,"C_input_pin")-bearing)/neutral
    nominal_angles,_ = solve(installed,(installed*neutral).imag+grid,nominal)
    assert max(abs(nominal_angles-ideal.theta))<5e-6
    normal = fits.cam_error+fits.follower_error+2*fits.axis_excursion+max(flex)
    curves = [pitch(normal),pitch(-normal)]
    drift = fits.input_error+fits.axis_excursion
    angular = (fits.mirror_arcmin+fits.observer_arcmin/(2*mag))*arcmin
    worst = [0.,0.]
    minimum_return,maximum_push = np.inf,0.
    stop_gap,edge_gap = np.inf,np.inf
    samples = 0
    blade = 0.
    for eccentric in (.095,.100,.105):
        for setting in np.linspace(-trim.eccentric_limit_deg,trim.eccentric_limit_deg,9):
            for clearance in (.004,trim.eccentric_seat-trim.eccentric_shank,.020):
                arm = length-eccentric*np.exp(1j*math.radians(setting))-1j*clearance/2
                blade = max(blade,abs(((arm-installed)*neutral).imag))
                for residual in (0.,-.008,.008):
                    datum = (arm*neutral).imag+residual
                    zero,_ = solve(arm,datum,nominal)
                    for sign in (-1,1):
                        height = datum+grid+sign*drift
                        for curve in curves:
                            angles,axis = solve(arm,height,curve)
                            gain = np.gradient(angles,grid)
                            torque = ideal.torque+(ideal.theta-angles)*drive.rate_Nmm_per_rad
                            rocker = torques["rocker"]/(arm*axis).real
                            minimum_return = min(minimum_return,min((torque-drag)*gain-rocker))
                            maximum_push = max(maximum_push,max((torque+drag)*gain+rocker))
                            stop_gap = min(stop_gap,min(abs(secondary*axis-boss))-stop_land-stop_radius)
                            edge_gap = min(edge_gap,rod_width/2-max(abs((pivot+arm*axis).real-tab)))
                            actual = angles-zero+sign*angular
                            for advance in (trim.preload-trim.adjust,trim.preload,trim.preload+trim.adjust):
                                predicted,_ = adjusted.reflection(horizontal*np.exp(1j*actual),advance,hub.imag,150.)
                                assert np.isfinite(predicted).all() and np.all(np.diff(predicted)>0)
                                image = lens.f**2*predicted/(lens.f**2+predicted*(predicted-grid))
                                miss = abs(grid-image)+fits.loaded_register_error+fits.lens_fit_error
                                blur = max(lens.pupil_f4_diameter*miss/(lens.pupil_at_infinity+image))
                                index = int(residual!=0)
                                worst[index] = max(worst[index],blur)
                                samples += 1
    result["pickup_proxy"] = pickup_screen(maximum_push)
    result["loaded"] = {"gravity_bounds_Nmm":torques,"worst_normal_load_N":max(force),
        "min_return_N":minimum_return,"max_push_N":maximum_push,"min_beam_section_Y_mm":minimum_span,
        "peak_cam_beam_estimate_mm":max(flex),"peak_cam_beam_equivalent_extension_mm":max(flex/(ideal.slope*ideal.arm)),
        "STEP_flank_error_mm":discrepancy,"normal_budget_including_flex_mm":normal,
        "nominal_spline_error_arcsec":max(abs(nominal_angles-ideal.theta))*60/arcmin,
        "min_stop_gap_mm":stop_gap,"min_rod_edge_mm":edge_gap,
        "largest_trim_datum_change_mm":blade,"calibrated_cases":samples,"positions_per_case":len(grid),
        "matched_conditional_f4_mm":worst[0],"residual_conditional_f4_mm":worst[1]}
    print(result["loaded"],result["pickup_proxy"])
    assert max(worst)<lens.blur_limit and minimum_return>.03 and edge_gap>1 and stop_gap>.1
    return result,grid,nominal_angles,ideal,force,flex


def evaluate():
    parts = read("cassette")
    result,grid,nominal_angles,ideal,force,flex = adjusted_loads(parts,selected)
    result.update(checks(rim(parts)))
    if rear:
        baseline = audit.read_parts(folder.parent/"RF_reverse/cassette.step")
        same_spring = selected[:-1]+(drive.preload_Nmm,)
        result["original_preload"] = adjusted_loads(parts,same_spring)[0]
        result["rolling"] = {"crossed":rolling(baseline,crossed),
                             "original_spring":rolling(parts,same_spring),
                             "lighter_preload":rolling(parts,selected)}
        if front:
            earlier = rolling(audit.read_parts(folder.parent/"RF_rear/cassette.step"),back_lane)
            current = result["rolling"]["lighter_preload"]
            result["rolling"]["rear"] = earlier
            current["passive_rise_peak_deg"] = rise_angle(selected,front_contour)
            earlier["passive_rise_peak_deg"] = rise_angle(back_lane,rear_contour)
            assert current["passive_rise_peak_deg"]<earlier["passive_rise_peak_deg"]
            assert current["min_return_with_extra_0.05_Nmm_per_bearing_N"]>0
            assert current["peak_roller_transverse_N"]<.20 and current["output_bearing_reversals"]==0
            assert current["additional_equal_drag_per_bearing_at_stall_Nmm"]>earlier["additional_equal_drag_per_bearing_at_stall_Nmm"]
        result["cover"] = cover_check(read("Toyo"))
    save("accuracy.json",result,folder)
    original = stroke(grid,back_lane if front else crossed) if rear else motion(grid)
    with (folder/"motion.csv").open("w",newline="") as stream:
        writer = csv.writer(stream,lineterminator="\n")
        writer.writerow("extension_mm mirror_deg rocker_deg input_camera_x input_camera_y output_camera_x output_camera_y old_effective_mm new_effective_mm pressure_deg normal_N cam_flex_proxy_mm".split())
        for row in zip(grid,np.degrees(nominal_angles),np.degrees(ideal.phi),
                       (ideal.pickup+head_shift).real,(ideal.pickup+head_shift).imag,
                       (ideal.roller+head_shift).real,(ideal.roller+head_shift).imag,
                       original.arm,ideal.arm,np.degrees(ideal.pressure),force,flex):
            writer.writerow([round(value,9) for value in row])


if __name__=="__main__":
    evaluate()
