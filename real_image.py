"""First-order upright finder. Distances are between principal planes, in mm."""
import json
import math
from dataclasses import dataclass

import numpy as np

from framelines import Frame, backs, gate_centers, origin
from mechanism import OUT, cube_y, head_shift, lens, rf, subject, travel


folder = OUT/"framelines"/"inline"
objective = 2.8
f_number = 2.8
entrance = 17.5
back_focus = 2.6
barrel_length = 15.6
front_radius = 5.3
field = 10.
field_gap = 2.2
first = 12.
second = -20.
length = 57.
nominal = 1.68
eye_front = 18.
eye_rear = 22.
eye_space = 12.
plate_thickness = .4
plate_index = 1.52
plate_correction = plate_thickness*(1-1/plate_index)
eye = eye_front*eye_rear/(eye_front+eye_rear-eye_space)
eye_gap = eye*(1-eye_space/eye_rear)
relief = eye*(1-eye_space/eye_front)+eye**2*.04
exit_distance = 13.
radius = .5
factor = 1-field_gap/field
equivalent = field_gap/factor
index = rf.splitter_index
cube_gap = 2.15
image_one = cube_y/2+cube_gap+field_gap
front_face = image_one+back_focus+barrel_length
image_two = image_one-field_gap+equivalent-length-cube_y*(1-1/index)
scale = objective*nominal/factor
stations = np.linspace(0,travel,1401)


@dataclass(frozen=True)
class Zoom:
    magnification: float
    front: float
    rear: float
    power: float


def zoom(extension):
    mag = nominal*(1+extension*(lens.front_H_at_infinity+lens.f-entrance+extension)/lens.f**2)
    discriminant = length**2-4*(length*(first+second)-first*second*(2+mag+1/mag))
    assert discriminant>0
    separation = (length-math.sqrt(discriminant))/2
    power = (first+second-separation)/(first*second)
    start = (1+1/mag-separation/second)/power
    return Zoom(mag,image_two+length-start,image_two+length-start-separation,power)


def shift(extension):
    return -origin*scale*extension/lens.f**2


def target(name,extension):
    gate = backs[name]
    center = shift(extension)-gate_centers[name]*scale/lens.f
    half = complex(gate.frame_width,gate.frame_height)*scale/(2*lens.f)
    return Frame(center,half)


def marks(name,extension):
    outline = target(name,extension)
    for corner in outline.corners():
        direction = outline.center-corner
        across = math.copysign(1,direction.real)
        vertical = math.copysign(1,direction.imag)*1j
        if name=="Toyo":
            yield corner,corner+1.5*across
            yield corner,corner+1.1*vertical
        else:
            yield corner+across*.13,corner+across*.88
            yield corner+vertical*.13,corner+vertical*.62


def reverse(state,point,pupil):
    slope = (pupil+(relief/eye-1+eye_space/eye_front)*point)/eye
    height = point+eye_gap*slope
    yield "eye_field",height
    height += eye_space*(slope-height/eye_front)
    yield "eye_lens",height
    assert abs(height-relief*point/eye-pupil)<1e-8
    height = point-(state.rear-image_two)*slope
    yield "compensator",height
    slope += height/second
    height -= (state.front-state.rear)*slope
    yield "variator",height
    slope += height/first
    height -= (-state.front-cube_y/2)*slope
    yield "cube_back",height
    height -= cube_y/index*slope
    yield "cube_front",height
    height -= cube_gap*slope
    yield "condenser",height
    slope += height/field
    height -= field_gap*slope
    assert abs(height+point*factor/state.magnification)<1e-8
    yield "first_image",height
    yield "cone_slope",slope-height/exit_distance


def trace():
    limits = {"eye_field":12.5,"eye_lens":11.4,"compensator":7.75,"variator":8.,
              "cube_back":7.5,"cube_front":7.5,"condenser":4.8,"first_image":3.4,
              "cone_slope":.5/f_number,"objective_face":front_radius}
    peak = dict.fromkeys(limits,0.)
    error = 0.
    count = 0
    for ext in stations:
        state = zoom(ext)
        assert state.power>0 and state.front< -cube_y/2 and state.front>state.rear>image_two
        for name,gate in backs.items():
            for point in target(name,ext).corners():
                angle = point*factor/(state.magnification*objective)
                beam = abs(angle)*(front_face+head_shift.imag-entrance)+objective/(2*f_number)
                peak["objective_face"] = max(peak["objective_face"],beam)
                if ext:
                    distance = subject(ext)
                    location = origin+angle*(distance-entrance)
                    film = -location*(lens.f+ext)/(distance-lens.front_H_at_infinity-ext)
                else:
                    film = -angle*lens.f
                delta = film-gate_centers[name]
                error = max(error,abs(abs(delta.real)-gate.frame_width/2),abs(abs(delta.imag)-gate.frame_height/2))
                for pupil in (-radius,radius):
                    for label,height in reverse(state,abs(point),pupil):
                        peak[label] = max(peak[label],abs(height))
                    count += 1
    assert error<1e-7
    margin = {key:limits[key]-value for key,value in peak.items()}
    assert min(margin.values())>0,margin
    return {"stations":len(stations),"corner_rays":count,"nominal_reprojection_error_mm":error,
            "pupil_diameter_mm":radius*2,"relief_mm":relief,"required_radius_or_slope":peak,
            "reserve_radius_or_slope":margin,"conjugates_mm":[image_one,image_two],
            "plate_to_eye_mm":eye_gap+plate_correction,
            "stroke":[{"extension_mm":ext,"angular_gain":zoom(ext).magnification*objective/(factor*eye),
                       "variator_Y":zoom(ext).front,"compensator_Y":zoom(ext).rear,
                       "mask_XZ":[shift(ext).real,shift(ext).imag]} for ext in (0,2,5,7,10,travel)]}


if __name__=="__main__":
    assert __debug__
    folder.mkdir(parents=True,exist_ok=True)
    result = json.dumps(trace(),indent=2,allow_nan=False)
    print(result)
    (folder/"rays.json").write_text(result+"\n")
