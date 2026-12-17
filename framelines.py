"""First-order bright-frame optics. Complex coordinates are right and up in the view."""
import math
from dataclasses import dataclass

import numpy as np

from mechanism import (CFG, back, cube_x, cube_y, cube_z, eye_plane, head_shift, lens,
                       lomo, lomo_gate, mirror, reduction, rf, subject, travel)


spec = CFG.brightline
power = spec.positive
scale = -spec.negative
gain = scale/power
spacing = power-scale
front = eye_plane+spacing+cube_y*reduction
fold_offset = eye_plane+(cube_x+cube_y)*reduction/2-mirror.imag
patch = -mirror.real+fold_offset+spacing
mask = patch+scale
origin = complex(head_shift.real-mirror.real,rf.axis_z)
backs = {"Toyo":back,"Lomo":lomo}
gate_centers = {"Toyo":0j,"Lomo":lomo_gate}
stations = range(0,travel+1,spec.step_mm)


def lever(distance):
    return distance+spec.relief*(1-distance/power)


entrance = head_shift.imag+front-gain*lever(spacing)


@dataclass(frozen=True)
class Frame:
    center: complex
    half: complex

    def corners(self):
        for horizontal in (-1,1):
            for vertical in (-1,1):
                yield self.center+complex(horizontal*self.half.real,vertical*self.half.imag)


def frame(name,extension):
    assert 0<=extension<=travel
    gate = backs[name]
    distance = subject(extension)
    inverse = 1/(distance-entrance)
    field = 1-(lens.front_H_at_infinity+extension-entrance)*inverse
    ratio = scale*field/(lens.f+extension)
    center = -origin*scale*inverse-gate_centers[name]*ratio
    half = complex(gate.frame_width,gate.frame_height)*ratio/2
    return Frame(center,half)


def strokes(name,extension):
    """Return centerline start/end pairs on the foil, +Y towards the camera front."""
    outline = frame(name,extension)
    for corner in outline.corners():
        delta = outline.center-corner
        inward = math.copysign(1,delta.real)
        down = math.copysign(1,delta.imag)*1j
        if name=="Toyo":
            yield corner,corner+inward*min(3.,outline.half.real*.4)
            yield corner,corner+down*min(2.3,outline.half.imag*.4)
        else:
            yield corner-inward*.12,corner-inward*.43
            yield corner+down*.22,corner+down*1.25


def bundle(mark,distance,pupil):
    return mark*lever(distance)/power+pupil*(1-distance/power)


def verify():
    assert power>scale>0 and stations[-1]==travel
    assert abs(front-eye_plane-cube_y*reduction-spacing)<1e-9
    assert abs(mask+mirror.real-fold_offset-power)<1e-9
    assert abs(patch+mirror.real-fold_offset-spacing)<1e-9
    for name,gate in backs.items():
        infinity = frame(name,0)
        assert abs(infinity.center*lens.f/scale+gate_centers[name])<1e-9
        assert abs(infinity.half*2*lens.f/scale-complex(gate.frame_width,gate.frame_height))<1e-9
        shift = frame(name,travel).center-infinity.center
        assert shift.real>0>shift.imag
    half_pupil = spec.full_field_pupil/2
    radius = spec.line/2
    clearances = {}
    def reserve(key,value):
        clearances[key] = min(value,clearances.get(key,math.inf))

    for label,extent in (("direct",cube_y),("folded",(cube_x+cube_y)/2)):
        distance = rf.eye_gap+extent/rf.splitter_index
        limit = (cube_x if label=="direct" else cube_y)/2
        for point in frame("Toyo",0).corners():
            width = bundle(abs(point.real)+radius,distance,half_pupil)
            height = bundle(abs(point.imag)+radius,distance,half_pupil)
            reserve(label+"_cube_horizontal",limit-width)
            reserve(label+"_cube_vertical",cube_z/2-height)
            reserve("ocular",spec.eye_OD/2-bundle(abs(point)+radius,0,half_pupil))
            outer = bundle(abs(point),spacing,half_pupil)+(spec.bezel_front-front)*abs(point)/scale
            reserve("bezel",16.4-outer)
    reserve("RF_glass",spec.patch_OD/2-gain*rf.pupil_diameter/2)
    reserve("RF_port",spec.patch_port/2-gain*rf.pupil_diameter/2)
    worst = {}
    residual = 0.
    for name,gate in backs.items():
        error = 0.
        for extension in np.linspace(0,travel,1401):
            outline = frame(name,extension)
            if name=="Lomo":
                outer = frame("Toyo",extension)
                delta = outline.center-outer.center
                reserve("between_frame_marks",min(outer.half.real-outline.half.real-abs(delta.real)-.43,
                        outer.half.imag-outline.half.imag-abs(delta.imag))-spec.line)
            chosen = min(stations,key=lambda item:abs(extension-item))
            marks = frame(name,chosen)
            for point,manual in zip(outline.corners(),marks.corners()):
                error = max(error,abs((manual-point).real)/(2*outline.half.real),
                            abs((manual-point).imag)/(2*outline.half.imag))
                if extension:
                    distance = subject(extension)
                    ray = point/scale
                    hit = origin+gain*lever(spacing)*ray+(distance-head_shift.imag-front)*ray
                    image = -hit*(lens.f+extension)/(distance-lens.front_H_at_infinity-extension)
                    expected = gate_centers[name]-complex(math.copysign(gate.frame_width/2,(point-outline.center).real),
                                                           math.copysign(gate.frame_height/2,(point-outline.center).imag))
                    residual = max(residual,abs(image-expected))
            for start,end in strokes(name,extension):
                for point in (start,end):
                    reserve("RF_port_to_line",abs(point)-radius-spec.patch_port/2)
                    for face in (patch-spec.patch_CT/2,patch+spec.patch_CT/2):
                        distance = face+mirror.real-fold_offset
                        closest = bundle(abs(point)-radius,distance,-half_pupil)
                        reserve("spider_ring",closest-spec.spider_OD/2)
                        reserve("spider_web",bundle(abs(point.real)-radius,distance,-half_pupil)-.4)
        worst[name] = 100*error
    assert min(clearances.values())>0,clearances
    assert residual<1e-8 and max(worst.values())<3, (residual,worst)
    return {"angular_gain":gain,"reduced_spacing_mm":spacing,"entrance_film_y_mm":entrance,
            "estimated_Lomo_gate_from_rear_XZ_mm":[lomo_gate.real,lomo_gate.imag],
            "field_deg":{name:[math.degrees(math.atan2(center+span/2,lens.f)-math.atan2(center-span/2,lens.f))
                               for center,span in ((gate_centers[name].real,gate.frame_width),
                                                   (gate_centers[name].imag,gate.frame_height))]
                         for name,gate in backs.items()},
            "H_local_Y_mm":front,"RF_H_local_X_mm":patch,"foil_local_X_mm":mask,
            "full_field_pupil_diameter_mm":spec.full_field_pupil,"clearance_mm":clearances,
            "continuous_stations":1401,"ideal_projection_residual_mm":residual,
            "nearest_card_worst_edge_error_percent_of_axis":worst}


if __name__=="__main__":
    print(verify())
