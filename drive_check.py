"""Qualify the assembled direct drive rather than the standalone study."""
import json
from types import SimpleNamespace

import numpy as np

import audit
import direct
import linkage
import mounting
from accuracy import pickup_adjustment
from angle_study import factors
from direct import stock
from left_check import calibrated_states, evaluate
from mechanism import CFG, OUT, csv_file, head_shift, mirror, pivot
from pin_accuracy import recover_parts
from pin_cam import balance, extensions
from sheet_check import grid
from short_arm import check_contour
from short_limits import qualify
from straight_loads import compliance

checks = OUT/"checks"


def mechanism(parts):
    aliases = {"C_profile_cam":"C_mirror_arm","C_spindle":"C_mirror_shaft",
               "C_output_pin":"C_contact_pin","C_fulcrum":"C_rocker_shaft",
               "C_shell_lower":"C_section","C_pivot_upper_thrust":"C_upper_thrust_0"}
    def members(group):
        return {aliases.get(name,name):(part,None) for name,part in parts.items()
                if linkage.group(name)==group}
    local = {aliases.get(name,name):part for name,part in parts.items()}
    def rotation(extension):
        path = direct.geometry.path(extension)
        return path.turn,path.target.theta
    trial = SimpleNamespace(geometry=direct.geometry,base=direct.base,hook=direct.cam_hole,
                            pivot=pivot,limit=direct.limit,rotation=rotation,direct_hooks=True,
                            spring_action=direct.action,strip=parts["A_pushrod"],
                            fixture=mounting.standard_pickup,short=members("rocker"),long=members("mirror"))
    return trial,local


def fit(parts):
    def box(name):
        return parts[name].BoundingBox()
    size = CFG.cassette
    clearance = size.bush_ID-stock.shaft
    assert .010 <= clearance <= .012
    assert (size.bush_ID,size.bush_OD,size.bush_length)==(4,6,4)
    assert size.bush_H7==.012 and size.bush_pilot==5.5
    spans = {}
    for axis,label,arm,shaft in [(pivot,"pivot","C_rocker","C_fulcrum"),(mirror,"mirror","C_profile_cam","C_spindle")]:
        lower,upper = [f"C_{label}_{side}_bush" for side in ("lower","upper")]
        for key,plate in [(lower,"C_flush_service_cover"),(upper,"C_bearing_bridge")]:
            assert abs(audit.center(parts,key)-axis)<1e-6
            assert np.allclose([box(key).xlen,box(key).zlen],[size.bush_OD,size.bush_length])
            assert parts[key].distance(parts[plate])<1e-6
            assert abs(parts[key].intersect(parts[plate]).Volume())<1e-6
            assert abs(parts[key].distance(parts[shaft])-clearance/2)<1e-5
            assert box(key).zmin < box(plate).zmin and box(key).zmax > box(plate).zmax
        pads = [f"C_{label}_lower_thrust",f"C_{label}_upper_thrust"]
        if label=="mirror":
            pads.insert(1,"C_mirror_trim_thrust")
        float_mm = box(upper).zmin-box(lower).zmax-box(arm).zlen-sum(box(part).zlen for part in pads)
        assert abs(float_mm-.10)<1e-5
        for key in pads:
            assert parts[key].distance(parts[shaft])>.005
        gaps = [parts[arm].distance(parts[key]) for key in (pads[-2],pads[-1])]
        assert np.allclose(gaps,[.05,.05],atol=1e-5)
        seats = []
        for key,pad in [(lower,pads[0]),(upper,pads[-1])]:
            assert parts[key].distance(parts[pad])<1e-6
            assert abs(audit.center(parts,pad)-axis)<1e-6
            pad_min = box(pad).zlen
            inner,outer = sorted(face._geomAdaptor().Cylinder().Radius() for face in parts[pad].Faces()
                                 if face.geomType()=="CYLINDER")
            assert abs(pad_min-(3. if outer<3.1 else .2))<1e-5
            radius = min(outer,size.bush_OD/2)
            offset = inner-3.988/2+.012/2
            assert inner+offset<2.20 and outer-offset>2.80
            assert radius-inner>.94
            seats.append(dict(pad=pad,radial_overlap_mm=radius-inner,
                              contact_area_mm2=np.pi*(radius**2-inner**2)))
        bottom,top = direct.inventory[shaft].full_land()
        lands = [min(box(key).zmax,top)-max(box(key).zmin,bottom) for key in (lower,upper)]
        assert min(lands)-.06-.02>1.25
        spans[label] = dict(total_float_mm=float_mm,thrust_gaps_mm=gaps,
                            full_diameter_min_engagement_mm=lands,
                            engagement_after_float_and_placement_mm=[length-.06-.02 for length in lands],
                            adjacent_thrust_contacts=seats,
                            installed_stack_mm=[box(key).zlen for key in pads])
    for key in ["C_pivot_upper_bush","C_mirror_upper_bush"]:
        assert parts[key].distance(parts["C_shell_lower"])>.3
    carrier_gap = parts["C_mirror_upper_bush"].distance(parts["C_yaw_carrier"])
    assert carrier_gap-.05>.09
    spindle = direct.inventory["C_spindle"]
    bottom,top = spindle.full_land()
    assert spindle.from_top and spindle.length==16 and spindle.ends()[1]==85.75
    assert top-parts["C_yaw_lock"].Center().z>.20
    assert box("C_first_surface").zmin-spindle.envelope()[1]>.19
    overlap = min(top,box("C_mirror_lower_bush").zmax)-max(bottom,box("C_mirror_lower_bush").zmin)
    assert overlap>2.7
    spindle_lengths = {spindle.sku:dict(ends_mm=spindle.ends(),lower_land_mm=overlap)}
    coupled = box("C_rocker")
    rail = min(parts["A_pushrod"].Faces(),key=lambda face:face.Center().y).BoundingBox()
    assert min(rail.zmin-coupled.zmin,coupled.zmax-rail.zmax)>.49
    follower = direct.inventory["C_output_pin"]
    cam = box("C_profile_cam")
    low,high = follower.full_land()
    engaged = min(cam.zmax,high-.10)-max(cam.zmin,low+.10)
    assert engaged>1.75
    return dict(axes=spans,spindles=spindle_lengths,carrier_gap_mm=carrier_gap,minimum_follower_band_mm=engaged,
                housing_mm=[size.bush_OD,size.bush_OD+size.bush_H7],
                sleeve_ID_OD_length_mm=[size.bush_ID,size.bush_OD,size.bush_length],
                measured_press_fit_required=True,shaft_selection_mm=[3.988,3.990],
                required_diametral_gap_mm=[.010,.012],nominal_diametral_gap_mm=clearance,
                minimum_flat_thrust_land_ID_OD_mm=[4.4,5.6],
                minimum_flat_thrust_area_mm2=np.pi*(2.8**2-2.2**2),
                installed_float_target_mm=[.08,.12])


def loading():
    path = direct.geometry.path(grid)
    state = direct.geometry.state(grid)
    action = direct.action(state["turn"],direct.base,direct.cam_hole)
    torque,tension,pitch = action
    anchor = mirror+(direct.cam_hole-mirror)*np.exp(1j*state["turn"])
    spring_force = tension*(direct.base-anchor)/abs(direct.base-anchor)
    results = {}
    def seats(loads,label,shaft):
        low_end,high_end = direct.inventory[shaft].full_land()
        length = CFG.cassette.bush_length
        lower_face = direct.lower_face
        upper_face = direct.upper_faces[label]
        bottom = (max(lower_face-length,low_end)+lower_face)/2
        upper = (min(upper_face+length,high_end)+upper_face)/2
        total = sum(force for force,level in loads)
        high = sum(force*(level-bottom)/(upper-bottom) for force,level in loads)
        low = total-high
        assert min(abs(low))>0 and min(abs(high))>0
        def offset(level):
            weight = (level-bottom)/(upper-bottom)
            return (1-weight)*low/abs(low)+weight*high/abs(high)
        return offset,max(abs(low).max(),abs(high).max())
    for sign,label in [(-1,"push"),(1,"return")]:
        normal,force = balance(action,factors(state,.20,sign),sign,weights=(0.,0.),scale=1)
        assert min(normal)>0 and min(force)>0
        contact = normal*state["normal"]*(1-sign*.20j)
        input_force = force*(-1j-sign*.20)
        rocker,rocker_peak = seats([(contact,78.05),(input_force,75.10)],"pivot","C_fulcrum")
        blade,blade_peak = seats([(-contact,78.05),(spring_force,78.05)],"mirror","C_spindle")
        tip = rocker(78.05)-1j*(path.follower-pivot)*rocker(75.10).imag/path.lateral
        projected = ((tip-blade(78.05))*state["normal"].conjugate()).real
        results[label] = normal,force,projected,max(rocker_peak,blade_peak)
    csv_file("checks/motion.csv",
             "extension_mm mirror_deg rocker_deg mirror_pressure_deg rocker_pressure_deg spring_pitch_mm "
             "spring_N torque_Nmm pin_push_N rod_push_N pin_return_N rod_return_N",
             zip(grid,np.degrees(state["turn"]),np.degrees(path.turn),state["forward"],state["reverse"],
                 pitch,tension,torque,*results["push"][:2],*results["return"][:2]))
    projected = np.stack([entry[2] for entry in results.values()])
    zero = projected[:,0].mean()*state["lever"]/state["lever"][0]
    excursion = np.max(abs(projected-zero))
    return dict(seating_model="Planar journal seating in load direction, nominal gravity-neutral; not a bore tolerance",
                peak_journal_reaction_N=max(record[3] for record in results.values()),
                projected_after_zero_um={str(gap):float(gap*excursion/2) for gap in [10,12,17,24]},
                spring_pitch_mm=[pitch.min(),pitch.max()],spring_force_N=[tension.min(),tension.max()],
                return_torque_Nmm=[torque.min(),torque.max()])


def verify():
    assert __debug__
    model = audit.read_parts("Toyo.step")
    parts = {name:part.Solids()[0].translate((-head_shift.real,-head_shift.imag,0))
             for name,part in model.items() if name.startswith("C_") or name=="A_pushrod"}
    trial,local = mechanism(parts)
    assert not any("MR74" in key or "eccentric" in key or "roller" in key for key in parts)
    report = dict(step=recover_parts(local,trial.geometry),fits=fit(parts),loads=loading(),
                  close_calibration_weight=trial.geometry.close_weight)
    print(report,flush=True)
    stressed = calibrated_states(trial.geometry)
    report["contour"] = check_contour(local,trial.geometry,stressed["turn"])
    radial_slip = (CFG.cassette.thrust_ID-stock.shaft)/2
    worst = min(row["washer_mm"] for row in report["contour"]["sampled_extremes"])-radial_slip
    assert worst>.30
    report["contour"]["collar_gap_after_radial_slip_mm"] = worst
    report["pickup"] = pickup_adjustment()
    report["pickup"]["compliance_mm_per_N"] = compliance(model["A_pickup_plate"],trial.strip)
    report["performance"] = evaluate(trial,stressed)
    report["performance"]["force_stations"] = len(extensions)
    report["max_contact_overlap_mm3"] = max(abs(parts[first].intersect(parts[last]).Volume())
                                            for first,last in [("C_rocker","A_pushrod"),("C_output_pin","C_profile_cam")])
    envelope = report["performance"]["post_and_link_scatter"]["0.2"]
    assert min(envelope["length_mm"])>direct.free
    report["spring"] = dict(spacer_index=stock.post_index,eye_ID_mm=direct.eye_id,
                            wire_mm=direct.wire,coil_OD_mm=direct.outside,turns=direct.turns,
                            leg_height_mm=direct.reach,free_pitch_mm=direct.free,
                            initial_N=direct.initial,rate_N_per_mm=direct.rate)
    print(envelope,flush=True)
    report["limits"] = qualify(trial,report)
    trim = np.array([report["limits"][mode]["shim_trim_mm"] for mode in ("loaded","full_reversal")])
    correction = np.array([trim.min(),trim.max()])
    hardware = np.array([CFG.pickup.shim_min,CFG.pickup.shim_max])
    reserve = hardware-correction
    assert reserve[0]<CFG.pickup.shim<reserve[1]
    report["pickup"].update(
        trim_envelope_mm=correction.tolist(),
        combined_required_mm=(report["pickup"]["ideal_matched_shim_range_mm"]+correction).tolist(),
        before_trim_for_full_reserve_mm=reserve.tolist(),
        fit_condition="Combined bend and trim must stay within physical shim range. Square and dry-fit first.")
    print(report["limits"]["maximum_um"],flush=True)
    (checks/"accuracy.json").write_text(json.dumps(report,indent=2,default=float,allow_nan=False)+"\n")


if __name__=="__main__":
    verify()
