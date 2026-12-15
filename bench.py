"""Estimate an input eccentric correction from two locked bench readings."""
import argparse
import math

from scipy.optimize import brentq

from mechanism import CFG, drive, motion, travel


trim = CFG.trim
gap_default = trim.eccentric_seat-trim.eccentric_shank
limit = trim.eccentric_limit_deg


def rotation(extension,cap,gap,bias):
    angle = math.radians(cap)
    radius_x = drive.input_arm+trim.eccentricity*(1-math.cos(angle))
    radius_y = trim.eccentricity*math.sin(angle)-gap/2
    height = drive.pivot_y-drive.input_y
    def phase(stroke):
        phi = math.asin((height-stroke-bias)/math.hypot(radius_x,radius_y))+math.atan2(radius_y,radius_x)
        equivalent = height-drive.input_arm*math.sin(phi)
        if not -drive.overrun<=equivalent<=travel+drive.overrun:
            raise ValueError("Reading outside cam support.")
        return motion(equivalent).theta
    return phase(extension)-phase(0.)


def estimate(gg,rf,cap,gap):
    if not (8<=gg<travel and 0<rf<travel and abs(cap)<=limit and .004<=gap<=.020):
        raise ValueError("Use 8 to <14 mm ground glass, an unstopped RF reading, ±20° cap and 0.004–0.020 mm gap.")
    target = motion(gg).theta
    try:
        bias = brentq(lambda displacement: rotation(rf,cap,gap,displacement)-target,-.05,.05)
        corrected = brentq(lambda angle: rotation(gg,angle,gap,bias)-target,-limit,limit)
    except ValueError as error:
        raise ValueError("No supported correction. Recheck the pickup, lens curve, register and loaded play.") from error
    return bias,corrected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gg",type=float,required=True,help="best ground-glass focus extension in mm")
    parser.add_argument("--rf",type=float,required=True,help="coincidence extension at the same target in mm")
    parser.add_argument("--cap",type=float,required=True,help="locked cap degrees CCW from offset toward pivot, viewed from above")
    parser.add_argument("--gap",type=float,default=gap_default,help="measured diametral gap, mm (default 0.012)")
    args = parser.parse_args()
    try:
        bias,corrected = estimate(**vars(args))
    except ValueError as error:
        parser.error(str(error))
    print(f"Equivalent pickup bias {bias:+.4f} mm (single-error hypothesis, not a measurement).")
    print(f"Trial cap {corrected:+.2f}°, change {corrected-args.cap:+.2f}° (+ CCW from above).")
    print("Return to infinity, adjust, lock, re-zero hub yaw. Check independent distances both ways.")
    print("Do not chase scatter, override stops or accept a part based on this calculation.")


if __name__=="__main__":
    main()
