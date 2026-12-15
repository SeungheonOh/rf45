"""Generate the inspection traveler, or check measured lots. No results are assumed."""
import argparse
import csv
import math
from pathlib import Path

from mechanism import OUT, lens, fits, mount, back, lomo, motion, travel, neck_y


def limits(system):
    rows = {}
    def add(name,lower,upper,procedure):
        rows[name] = (lower,upper,procedure)
    def maximum(name,upper,procedure):
        add(name,0,upper,procedure)
    add("flange_face_to_shutter_infinity",1,50,"Body-facing flange surface to Copal shoulder; complete seated stack")
    add("flange_face_to_shutter_near",1,70,"Same datum; fully extended")
    add("compressed_fork",1.45,1.56,"Measure loaded thickness at lands; grip arms outside optical stack")
    add("grip_sheet",1.45,1.56,"Measure actual cut stock")
    maximum("front_rotation_or_drift",.005,"Trace pickup face wander referred to Y; must translate without clocking")
    maximum("pickup_error",fits.input_error,"Combined tip bending, play, runout and input drift under load both ways")
    maximum("M65_board_face_parallelism",.01,"Check shutter seating land relative to helicoid seating land")
    maximum("flange_bolt_head_OD",mount.head_OD,"Check full footprint after forming")
    maximum("flange_bolt_head_height",mount.head_height,"Check drive style and ring access")
    add("M4_engagement",3,mount.insert_depth-.1,"Check shortest effective thread AND longest screw for bottoming")
    for key in ("input","output"):
        add(key+"_pin_OD",1.990,2.000,"Ground to selected bearing; measure smallest and largest sections")
        add(key+"_pin_length",4.98 if key=="input" else 5.43,5.02 if key=="input" else 5.47,"Square ends, remove burrs")
        add(key+"_seat_gap",.005,.011,"Rocker seat ID minus matched pin OD before retention")
        add(key+"_race_gap",.002,.006,"Inner-race ID minus matched pin OD before retention")
        maximum(key+"_pin_location",.010,"Maximum abs XY error at loaded roller plane from rocker datum jig")
        maximum(key+"_pin_squareness",.003,"Axis offset across seated roller height after cure")
        add(key+"_axial_overlap",1.90,2.05,"Measure usable contact band on mating surface at both ends")
        add(key+"_roller_face_gap",.30 if key=="input" else .60,.40 if key=="input" else .70,
            "Roller to rocker face; no end rubbing")
    maximum("output_roller_residual",fits.follower_error,
            "Effective loaded radius, play and pin creep combined after refit; includes runout")
    maximum("cam_flank",fits.cam_error,"Max normal error to refitted curve, registered to mounted shaft; both band edges")
    for key in ("rocker","foot_bush","upper_bush"):
        add(key+"_running_gap",fits.running_min,fits.running_max,"Installed bore minus its actual shaft; diametral, check extremes")
    for key in ("pivot","foot_bush","cam","park_pin","yaw_hub"):
        add(key+"_bond_gap",.005,.011,"Metal fixed joint: ID minus OD before retention; no slip after cure")
    for key in ("rocker","mirror"):
        add(key+"_axial_play",.03,.05,"After selected thrust stack, full travel, no rubbing")
        maximum(key+"_axis_excursion",fits.running_max/2,"Max radial change from fitted reference under loaded reversal")
    add("park_margin",.18,.36,"At 14 mm before rod removal; check hard stop also catches after removal")
    maximum("mirror_play_arcmin",fits.mirror_arcmin,"Mirror yaw zero plus residual wobble, arcmin, not reflected-ray angle")
    maximum("loaded_lens_curve_error",fits.lens_fit_error,"Hold-out best focus against actual calibration, equivalent extension")
    add("return_min_N",.03,.5,"Minimum force along rod on return, N; all orientations and full stroke")
    maximum("drive_max_N",.35,"Peak along rod, N; verify real spring and both legs")
    add("main_passage_clearance",.10,.30,"Measured radial clearance of front-loaded lens; verify gasket contact on rim")
    maximum("cube_to_PCX_gap_error",.03,"Absolute deviation from 0.25 measured at flat")
    maximum("cube_to_aux_gap_error",.03,"Absolute deviation from 0.50 measured at edge spacer")
    for variant in (["Toyo","Lomo"] if system=="both" else [system]):
        add(variant+"_seated_depth",1,40,"Loaded film to holder seating face; for Lomo INCLUDE the spacer equivalent once")
        add(variant+"_body_depth",10,60,"Finished shoulder spacing, excluding fork")
        for label in ("infinity","near"):
            maximum(variant+"_"+label+"_loaded_error",fits.loaded_register_error,
                    "Max absolute axial error at centre and four corners, all re-seats, grip loaded")
        maximum(variant+"_f4_blur",lens.blur_limit,"Worst additional on-axis blur over full bidirectional range on film")
    for step in range(int(travel)+1):
        state = motion(step)
        angle = math.degrees(state.theta)
        allowed = math.degrees(fits.input_error*state.slope+fits.mirror_arcmin*math.pi/10800+
                               (fits.cam_error+fits.follower_error+fits.running_max*(1+abs(state.velocity)/2))/state.arm)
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
    if span is not None and abs(span-travel)>.02:
        errors.append("helicoid stroke")
    for variant in ("Toyo","Lomo"):
        depth = variant+"_seated_depth"
        body = variant+"_body_depth"
        if depth not in targets or any(key in errors for key in (depth,"compressed_fork","flange_face_to_shutter_infinity")):
            continue
        required = lens.register-values[depth]-values["compressed_fork"]-values["flange_face_to_shutter_infinity"]
        print(f"{variant}: required body {required:.4f} mm, CAD {neck_y-back.film_depth-(lomo.film_shift if variant=='Lomo' else 0):.4f} mm")
        if body not in errors:
            bias = values[body]-required
            if max(abs(bias),abs(bias+(span-travel if span is not None else 0)))>fits.loaded_register_error:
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
