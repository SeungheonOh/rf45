"""Generate the inspection traveler, or check measured lots. No results are assumed."""
import argparse
import csv
import math
from pathlib import Path

from mechanism import CFG, OUT, lens, fits, mount, motion, travel
from pins import pins


def limits(system):
    rows = {}
    def add(name,lower,upper,procedure):
        rows[name] = (lower,upper,procedure)
    def maximum(name,upper,procedure):
        add(name,0,upper,procedure)
    add("flange_face_to_shutter_infinity",1,50,"Body-facing flange surface to Copal shoulder; complete seated stack")
    add("flange_face_to_shutter_near",1,70,"Same datum; fully extended")
    add("compressed_fork",1.45,1.56,"Loaded RF fork thickness at the flange bolts, excluding grip roots")
    add("grip_sheet",1.45,1.56,"One clamped grip layer between flange and fork; check both roots, do not sum")
    maximum("front_rotation_or_drift",.005,"Trace pickup face wander referred to Y; must translate without clocking")
    maximum("pickup_error",fits.input_error,"Combined tip bending, play, runout and input drift under load both ways")
    maximum("M65_board_face_parallelism",.01,"Check shutter seating land relative to helicoid seating land")
    maximum("flange_bolt_head_OD",mount.head_OD,"Check full footprint after forming")
    maximum("flange_bolt_head_height",mount.head_height,"Check drive style and ring access")
    maximum("covered_head_interference",0,"Worst overlap with helicoid at all four installed heads; verify full seating against bare flange datum")
    add("M4_penetration",4.7,5.3,"Actual length minus stack. Verify useful thread, floor clearance and pullout")
    for key,spec in vars(CFG.heatsets).items():
        if (key=="M3" and system=="Toyo"):
            continue
        add(key+"_insert_od",round(spec.od-.05,10),round(spec.od+.05,10),"Measure actual brass over knurls before making coupons")
        add(key+"_insert_length",round(spec.length-.05,10),round(spec.length+.05,10),"Confirm hardware length against CAD")
        maximum(key+"_installed_proud",0,"After coupon validation check all mouths for raised metal or flash")
        maximum(key+"_installed_sink",.10,"Maximum distance below mating face; no optical or register distortion")
    add("heatset_screw_floor",.3,2,"Minimum remaining screw tip clearance after setting and checking all blind holes")
    for name,stock in pins.items():
        key = name.removeprefix("C_")
        add(key+"_OD",stock.min_od,stock.diameter,stock.sku+" h7; inspect on parallel land, not chamfer")
        add(key+"_length",stock.length-stock.length_tol,stock.length+stock.length_tol,
            stock.sku+" as purchased; no cutting or filing")
        datum = stock.datum_z-70.5
        add(key+"_placement",round(datum-.05,3),round(datum+.05,3),
            ("Upper" if stock.from_top else "Lower")+" end above service cover underside")
    for key in ("input","output"):
        add(key+"_seat_gap",.002,.020,"2 H7 seat (input bush or output rocker) minus stock pin OD; fixed joint")
        add(key+"_race_gap",.001,.010,"MR52 ID minus pin OD; slip only, retain inner race")
        maximum(key+"_pin_location",.010,"Maximum abs XY error at loaded roller plane from jig; input at locked neutral before H trim")
        maximum(key+"_pin_squareness",.003,"Axis offset across seated roller height after cure")
        add(key+"_axial_overlap",1.90,2.05,"Measure usable contact band on mating surface at both ends")
        add(key+"_roller_face_gap",.30 if key=="input" else .60,.40 if key=="input" else .70,
            "Roller to rocker face; no end rubbing")
    maximum("output_roller_residual",fits.follower_error,
            "Effective loaded radius, play and pin creep combined after refit; includes runout")
    maximum("cam_flank",fits.cam_error,"Max normal error to refitted curve, registered to mounted shaft; both band edges")
    maximum("cam_blend_contact",0,"Enter 0 only after checking that neither end blend lifts the follower off the working flank through park")
    for key in ("rocker","cam","park_stop","yaw_hub"):
        add(key+"_seat_gap",.002,.020,"H7 hole minus dowel OD; retain without slip, yaw screw after alignment")
    for key in ("rocker","mirror"):
        for end in ("foot","upper"):
            add(key+"_"+end+"_race_gap",.001,.012,"MR74 bore minus same stock shaft OD; hand slip, no forcing")
        add(key+"_foot_seat_gap",.002,.023,"7 H7 cover seat minus MR74 OD; fixed outer ring")
        add(key+"_upper_seat_gap",.06,.11,"Metal bridge counterbore minus MR74 OD, not nylon")
        add(key+"_upper_axial_relief",.04,.16,"Upper outer ring face to lip after tightening; no axial clamp")
        add(key+"_foot_recess",.28,.32,"Lower shoulder above cover underside; contact outer ring only")
        maximum(key+"_axial_play",.05,"Total loaded axial change; no binding, preload or end rubbing")
        maximum(key+"_axis_excursion",fits.axis_excursion,"Radial shift at contact from calibrated reference under loaded reversal")
    add("bridge_height",6.95,7.05,"Gap from top of cover to underside of bridge over four spacers")
    maximum("spacer_spread",.02,"Tallest less shortest at final torque; no rocking")
    add("bridge_screw_projection",.5,1.35,"Past bridge; check shell clearance and full tap engagement")
    maximum("countersink_proud",0,"Largest positive projection of all countersunk heads; enter zero if all flush or recessed")
    add("spring_tail_engagement",1,2,"Minimum engagement of both bent tails at all angles")
    add("spring_coil_clearance",.015,.5,"Smallest interturn or face clearance under working load")
    add("spring_bearing_clearance",.05,.5,"Minimum wire to lower mirror bearing, including legs, from infinity through park")
    add("lock_screw_recess",.5,1.5,"Measure after tightening from front; verify no creep at infinity")
    add("spindle_projection",.10,.60,"Shaft below cover; check clearance with actual back installed")
    add("rocker_lower_clearance",.20,.55,"Rocker underside to pivot foot MR74; no rub over travel")
    add("carrier_bridge_clearance",1.10,1.30,"Mirror carrier underside to top of bridge")
    add("vertical_wall",1.48,1.52,"Minimum thickness across the full 24 mm wall excluding lands and fillets")
    add("V_advance",.007,.023,"Advance from dry contact in mm; check loaded return and mirror flatness")
    add("eccentric_od",4.992,4.996,"Measure smooth shank; no adhesive here")
    add("eccentric_clearance",.004,.020,"Rocker 5 H7 minus shank diameter; verify rotation before locking")
    add("eccentric_offset",.095,.105,"Radial distance from shank centre to input pin bore")
    maximum("H_angle_deg",CFG.trim.eccentric_limit_deg,"Absolute setting from neutral, offset toward pivot at zero")
    maximum("H_unmatched_mm",.008,"Max absolute pushrod error left at the locked eccentric relative to designed rocker zero. Do not hide this by rotating hub")
    maximum("H_drift",.005,"Input travel equivalent after locking, cycling and reinstalling lid; included in pickup_error")
    maximum("V_tap_offset",.02,"Absolute lateral displacement of vertical trim screw axis from centre")
    add("trim_disc_clearance",.10,.35,"Minimum mirror lower edge to hub over used trim and travel")
    add("park_margin",.18,.36,"At 14 mm before rod removal; check hard stop also catches after removal")
    maximum("mirror_play_arcmin",fits.mirror_arcmin,"Mirror yaw zero plus residual wobble, arcmin, not reflected-ray angle")
    maximum("loaded_lens_curve_error",fits.lens_fit_error,"Hold-out best focus against actual calibration, equivalent extension")
    add("return_min_N",.03,.5,"Minimum force along rod on return, N; all orientations and full stroke")
    maximum("drive_max_N",.35,"Peak along rod, N; verify real spring and both legs")
    add("main_passage_clearance",.10,.30,"Measured radial clearance of front-loaded lens; verify gasket contact on rim")
    maximum("cube_to_PCX_gap_error",.03,"Absolute deviation from 0.25 measured at flat")
    maximum("cube_to_aux_gap_error",.03,"Absolute deviation from 0.50 measured at edge spacer")
    for variant in (["Toyo","Lomo"] if system=="both" else [system]):
        if variant=="Toyo":
            maximum("Toyo_seal_preload_fraction",.5,"Measured rear gasket force at seated depth divided by measured available spring force")
            maximum("Toyo_slide_binding",0,"Enter 0 only after both slides fully withdraw left and holder enters left, seats against right stop and releases freely")
        else:
            maximum("Lomo_exit_blocked",0,"Enter 0 only after checking 100 mm clear below actual exit, including support; detach before ejection per manual")
            maximum("Lomo_seat_failure",0,"Enter 0 only after testing rib, keeper engagement, loaded retention, left pull and controls")
        spec = CFG.flange_study
        collar = spec.collar
        plates = mount.strap+CFG.grip.arm_thickness
        overlap = collar.height-plates
        for feature,target,allowance,note in [
                ("lip_overlap",overlap,collar.axial_allowance,"Effective flange overlap after entry chamfer"),
                ("spigot_gap",spec.flange_thickness-spec.male_length-overlap,collar.axial_allowance,"Tip to closest spigot end"),
                ("ledge_gap",plates-collar.ledge_height,collar.axial_allowance,"Printed ledge to flange rear face"),
                ("crest_gap",collar.thread_clear_diameter/2-collar.tip_radius,collar.radial_allowance,"Tip to female crest, radial"),
                ("grip_gap",spec.grip_inner_radius-collar.outer_radius,collar.radial_allowance,"Lip base to grip opening, radial")]:
            add(variant+"_"+feature,round(target-allowance,4),round(target+allowance,4),
                note+"; worst value around seated joint including runout and grip load")
        maximum(variant+"_front_trap_failure",0,"0 only after checking uninterrupted shadow, thread exit, blind pilots, no rub, unchanged metal seating and full focus sweep")
        add(variant+"_gate_compression_pct",10,30,"100 x (1 - seated gap / free thickness); check every point and continuous contact")
        maximum(variant+"_light_leak",0,"0 only after capped-lens fog test vs dark control, loaded grip, focus sweep, reseat and repeat; both Toyo faces")
        maximum(variant+"_seal_lift",0,"0 only if rear witness is continuous without lifting the hard lands; test repeated seating with seals")
        add(variant+"_seated_depth",1,40,"Loaded film to holder seating face; for Lomo INCLUDE the spacer equivalent once")
        add(variant+"_body_depth",10,60,"Finished shoulder spacing, excluding fork and grip sheet")
        for label in ("infinity","near"):
            maximum(variant+"_"+label+"_loaded_error",fits.loaded_register_error,
                    "Max absolute axial error at centre and four corners, all re-seats, grip loaded")
        maximum(variant+"_f4_blur",lens.blur_limit,"Worst additional on-axis blur over full bidirectional range on film")
    for step in range(int(travel)+1):
        state = motion(step)
        angle = math.degrees(state.theta)
        allowed = math.degrees(fits.input_error*state.slope+fits.mirror_arcmin*math.pi/10800+
                               (fits.cam_error+fits.follower_error+fits.axis_excursion*(2+abs(state.velocity)))/state.arm)
        for direction in ("out","in"):
            add(f"mirror_{step:02d}_{direction}_deg",angle-allowed,angle+allowed,
                f"Mirror degrees relative to one fixed zero, not ray; {step} mm extension")
    return rows


def evaluate(values,system):
    targets = limits(system)
    errors = [name for name,(low,high,_) in targets.items()
              if values.get(name) is None or not low<=values[name]<=high]
    def difference(first,second):
        if first not in errors and second not in errors:
            return values[first]-values[second]
    span = difference("flange_face_to_shutter_near","flange_face_to_shutter_infinity")
    if span is not None and round(abs(span-travel),10)>.02:
        errors.append("helicoid stroke")
    for variant in ("Toyo","Lomo"):
        depth = variant+"_seated_depth"
        body = variant+"_body_depth"
        stack = (depth,"compressed_fork","grip_sheet","flange_face_to_shutter_infinity")
        if depth not in targets or any(key in errors for key in stack):
            continue
        required = lens.register-sum(values[key] for key in stack)
        print(f"{variant}: required body {required:.4f} mm with one grip layer and one fork")
        if body not in errors:
            bias = values[body]-required
            peak = max(abs(bias),abs(bias+(span-travel if span is not None else 0)))
            if round(peak,10)>fits.loaded_register_error:
                errors.append(variant+" register stack")
    for direction in ("out","in"):
        names = [f"mirror_{step:02d}_{direction}_deg" for step in range(int(travel)+1)]
        if not any(key in errors for key in names) and any(values[first]>=values[second] for first,second in zip(names,names[1:])):
            errors.append(direction+" monotonicity")
    return errors


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--system",choices=["both","Toyo","Lomo"],default="both")
    parser.add_argument("measured",nargs="?",type=Path)
    args = parser.parse_args()
    if args.measured:
        with args.measured.open(newline="") as stream:
            values = {}
            for row in csv.DictReader(stream):
                key = row["check"]
                if key in values:
                    raise SystemExit("Duplicate measurement: "+key)
                values[key] = float(row["measured"]) if row["measured"].strip() else None
        failures = evaluate(values,args.system)
        if failures:
            raise SystemExit("HOLD: "+", ".join(failures))
        print("Measured numeric checks pass. Require shop trace, coupon, preload, fog and retention sign-off separately.")
    else:
        with (OUT/"order/inspection_template.csv").open("w",newline="") as stream:
            table = csv.writer(stream,lineterminator="\n")
            table.writerow(["check","measured","min","max","procedure_mm_unless_marked"])
            for name,(lower,upper,note) in limits(args.system).items():
                table.writerow([name,"",lower,upper,note])
