"""Cnscope M65 fit study. Do not mix the trial and camera hole patterns."""
import json
import math

import cadquery as cq
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from body import BUY, MountLayout, axial, block, bolt_sites, front, reference, sleeve
from build import assembly, overlap_check
from mechanism import CFG, OUT, back, lens, lomo_seat, mount, ray_radius, travel
from render import render
from mount_study import fit_cameras
from seal_drawings import draw as seal_templates


trial = CFG.flange_study
shoulder = lens.register-mount.plate-mount.collapsed


def flange(spec):
    rear = shoulder-spec.flange_thickness
    assert spec.thread_OD+spec.clearance_hole < spec.bolt_PCD < spec.flange_OD-spec.clearance_hole
    plate = sleeve(rear,shoulder,spec.flange_OD/2,spec.thread_OD/2)
    return plate.cut(*[axial(xpos,zpos,rear-1,shoulder+1,spec.clearance_hole/2)
                       for xpos,zpos in bolt_sites(spec)])


def knurl(start,end,radius):
    points = []
    for index in range(240):
        angle = math.tau*index/240
        depth = .65 if index%4 in (1,2) else 0
        points.append(((radius-depth)*math.cos(angle),(radius-depth)*math.sin(angle)))
    return cq.Workplane("XZ",origin=(0,end,0)).polyline(points).close().extrude(end-start).val()


def helicoid(spec):
    base = shoulder+spec.rear_land_height
    end = shoulder+mount.collapsed
    radius = spec.barrel_OD/2
    assert spec.male_bore < spec.thread_OD < spec.rear_land_OD < spec.barrel_OD
    assert spec.male_length>0 and 0<spec.rear_land_height<mount.collapsed-8
    spigot = axial(0,0,shoulder-spec.male_length,shoulder,spec.thread_OD/2)
    land = axial(0,0,shoulder,base,spec.rear_land_OD/2)
    shell = axial(0,0,base,end,radius-1)
    outside = spigot.fuse(land,shell,knurl(base+.4,base+5,radius),knurl(base+6,end-1,radius))
    return outside.cut(axial(0,0,shoulder-spec.male_length-1,shoulder+1,spec.male_bore/2),
                       axial(0,0,shoulder+1,end+1,mount.moving_OD/2+.25)).clean()


def stack(thickness):
    rear = shoulder-thickness
    grip_rear = rear-CFG.grip.arm_thickness
    neck = grip_rear-mount.strap
    return {"flange_thickness":thickness,"flange_rear_y":rear,"grip_rear_y":grip_rear,"chamber_front_y":neck,
            "assumed_flange_to_shutter":lens.register-rear,
            "Toyo_box":neck-back.film_depth,"Lomo_box":neck-lomo_seat,
            "old_screw_reach":mount.bolt_length-thickness-mount.strap-CFG.grip.arm_thickness,
            "old_throat_f16_radial_margin_near":mount.throat/2-ray_radius(neck,travel)}


def trial_layout():
    positions = stack(trial.flange_thickness)
    root = positions["grip_rear_y"]
    axis = reference.grip_axis+(root-reference.grip_rear)
    return MountLayout(trial,positions["chamber_front_y"],root,trial.grip_inner_radius,trial.twist_start,axis)


def screen(spec):
    assert spec.thread_OD==65 and spec.pitch==1
    assert spec.barrel_OD >= spec.bolt_PCD+spec.clearance_hole
    ring = flange(spec)
    barrel = helicoid(spec)
    assert ring.distance(barrel)<1e-6 and abs(ring.intersect(barrel).Volume())<1e-6
    holes = list(bolt_sites(spec))
    offsets = [min(math.dist(site,old) for old in bolt_sites()) for site in holes]
    heads = [axial(xpos,zpos,shoulder,shoulder+mount.head_height,mount.head_OD/2)
             for xpos,zpos in holes]
    checks = {"units":"mm except volume (mm3) and clock angle (degrees)","status":"FIT STUDY ONLY - mounting hardware unresolved",
              "study":vars(spec),"centers_xz":holes,
              "hole_center_offset_from_camera":offsets,
              "old_pattern_edge_margin_on_new_ring":(spec.flange_OD-mount.bolt_PCD-mount.clearance_hole)/2,
              "barrel_radial_cover_over_hole":(spec.barrel_OD-spec.bolt_PCD-spec.clearance_hole)/2,
              "head_to_land_radial_margin":(spec.bolt_PCD-mount.head_OD-spec.rear_land_OD)/2,
              "old_head_intersection_at_new_sites_mm3":[item.intersect(barrel).Volume() for item in heads],
              "old_grip_inner_edge_margin":(spec.bolt_PCD-spec.clearance_hole-mount.base_land_OD)/2-CFG.grip.land_clearance,
              "thread_envelope_engagement":min(spec.male_length,spec.flange_thickness),
              "male_projection_past_ring":max(0,spec.male_length-spec.flange_thickness),
              "assumed_rear_bore_f16_margin_near":spec.male_bore/2-ray_radius(shoulder-spec.male_length,travel),
              "axial_cases":[stack(value) for value in dict.fromkeys([4.,spec.flange_thickness])]}
    return ring,barrel,checks


def fit_sheet(spec,checks):
    page = Canvas(str(OUT/"order"/"M65_fit.pdf"),pagesize=A4,invariant=True)
    page.setTitle("Toyo / 65   M65 fit check   |   Print 1:1")
    ink,slate,orange,light = (HexColor(code) for code in ("#172F43","#426785","#A14318","#D8E3EA"))

    def label(left,top,text,size=9,color=ink,bold=False):
        face = "Helvetica-Bold" if bold else "Helvetica"
        assert left+page.stringWidth(text,face,size)/mm<202,text
        page.setFont(face,size)
        page.setFillColor(color)
        page.drawString(left*mm,A4[1]-top*mm,text)

    def line(left,top,right,bottom,color=light,width=.45):
        page.setLineWidth(width)
        page.setStrokeColor(color)
        page.line(left*mm,A4[1]-top*mm,right*mm,A4[1]-bottom*mm)

    def circle(horizontal,vertical,diameter,color,width=.65):
        page.setStrokeColor(color)
        page.setLineWidth(width)
        page.circle((61+horizontal)*mm,A4[1]-(94-vertical)*mm,diameter*mm/2)

    label(13,14,"TOYO    /    65        +        BENCH CHECK                              M65 × 1     /     ALL DIMENSIONS IN mm",9,slate,True)
    label(13,26,"Rear flange   /   check before cutting",20,ink,True)
    label(13,34,"FIT STUDY ONLY     Do not drill from this page. Hold both chambers, the fork, grip straps, pickup and flange screws.",9,orange,True)
    line(13,40,197,40,slate)
    label(13,47,"01    /    Face view, actual size",10,slate,True)
    line(15,94,107,94)
    line(61,48,61,140)
    circle(0,0,spec.flange_OD,ink,1)
    circle(0,0,spec.thread_OD,ink)
    page.setDash(3,2)
    circle(0,0,spec.bolt_PCD,slate)
    for xpos,zpos in bolt_sites():
        circle(xpos,zpos,mount.clearance_hole,orange)
    page.setDash()
    for xpos,zpos in bolt_sites(spec):
        circle(xpos,zpos,spec.clearance_hole,slate,1)
        line(58+xpos,94-zpos,64+xpos,94-zpos,slate)
        line(61+xpos,91-zpos,61+xpos,97-zpos,slate)
    label(42,89,f"Ø{spec.flange_OD:g}  /  {spec.flange_thickness:g} thick",12,ink,True)
    label(40,101,f"Ø{spec.bolt_PCD:g} PCD   /   estimate",10,slate,True)
    label(13,145,f"Blue: trial Ø{spec.clearance_hole:g} holes. Orange: old Ø{mount.bolt_PCD:g} PCD.",8.7)
    label(115,47,"02    /    Measure the hardware",10,slate,True)
    rows = ["Flange OD  /  thickness","Opposite centres, both pairs","M4 holes: bore Ø  /  thread?",
            "Head recess Ø  /  depth  /  side","Largest rotating OD","Rear shoulder OD  /  height",
            "Male thread length  /  bore Ø","H at infinity  /  full extension","Compressed fork  /  grip sheet"]
    for index,name in enumerate(rows):
        high = 56+index*9
        label(115,high,name,8.7)
        line(164,high+1,197,high+1,slate)
    label(115,136,"Measure the same edge of opposite holes.",8.5,slate)
    label(115,141,"Check both diagonals, crest ID and lead-in.",8.5,slate)
    line(13,151,197,151,slate)
    label(13,160,"03    /    Register sensitivity   +   not cut dimensions",11,slate,True)
    label(13,168,"H = rear flange face to shutter seating shoulder with the board installed. Measure at both stops, not to the lens rim.")
    label(13,174,"Body depth = 70.80 minus seated film depth, fork, ONE grip sheet and H at infinity. The two roots sit side by side.")
    label(13,180,f"Lens to back: helicoid, M65 flange, {CFG.grip.arm_thickness:g} mm grip layer, {mount.strap:g} mm RF fork, chamber. Measure compressed metal at each bolt.",9,orange)
    columns = (13,46,74,106,139,171)
    for index,row in enumerate([("Flange","H infinity","Toyo box","Lomo box","M4×10 reach","Throat gap")]+[
            tuple(f"{case[key]:.2f}" for key in ("flange_thickness","assumed_flange_to_shutter","Toyo_box","Lomo_box",
                                                  "old_screw_reach","old_throat_f16_radial_margin_near"))
            for case in checks["axial_cases"]]):
        top = 190+index*7
        for left,value in zip(columns,row):
            label(left,top,value,9,ink if index else slate,index==0)
        line(13,top+2,197,top+2)
    label(13,212,f"Assumed: {mount.collapsed:g} mm helicoid, {mount.plate:g} mm board, no extra shim. No screw selected: the old heads foul the helicoid shoulder.",8.6,orange)
    label(13,220,"Throat gap: old chamber radius minus estimated f/16 corner-ray radius at close focus. Negative means possible clipping.",8.6)
    label(13,232,"04    /    Check the covered fasteners with the helicoid off",11,slate,True)
    label(13,240,"Verify the head seat and thread engagement first. Then screw the helicoid on by hand; check full seating and free rotation.")
    label(13,246,"The study uses smooth thread envelopes. Hole positions, screw seats, helicoid steps, bore and actual travel are unverified.")
    label(13,252,"A 4 mm flange with 4 mm male reach hits the printed lip. Measure both and check the lead-in. See dry_seals.pdf.",9,orange)
    line(13,263,197,263,slate)
    line(13,278,63,278,ink,.9)
    for xpos in (13,63):
        line(xpos,276,xpos,280,ink,.9)
    label(13,285,"50 mm scale check",9,slate,True)
    label(76,277,"Print on A4 at 100%. Disable fit-to-page.",10,ink,True)
    label(76,284,"If the bar is not 50 mm, do not compare the overlay.",9,slate)
    page.save()


def trial_fronts(export):
    ring,barrel,checks = screen(trial)
    pair = {"A_female_M65x1_envelope":(ring,BUY,"metal"),"A_male_M65x1_envelope":(barrel,BUY,"lens")}
    if export:
        assembly({"A_female_M65x1_envelope":(ring,BUY,"metal")},"M65_flange_fit")
        assembly(pair,"M65_seated_fit")
    envelope = axial(0,0,shoulder+trial.rear_land_height,shoulder+mount.collapsed,trial.barrel_OD/2)
    fronts = {}
    for extension,label in [(0,"infinity"),(travel,"near")]:
        parts = pair.copy()
        def add(name,shape,kind,color):
            if name not in ("A_M65_flange","A_fixed_helicoid") and not name.startswith("A_bolt"):
                parts[name] = shape,kind,color
        front(add,extension)
        rod,kind,color = parts.pop("A_pushrod")
        checks[label+"_original_pickup_intersection_mm3"] = rod.intersect(barrel).Volume()
        trimmed = rod.cut(block(-80,80,-80,120,0,trial.pickup_floor)).clean()
        assert len(trimmed.Solids())==1 and trimmed.isValid()
        parts["A_trial_pickup"] = trimmed,kind,color
        fronts[extension] = parts
        checks[label+"_trial_pickup_to_envelope"] = trimmed.distance(envelope)
        assert checks[label+"_trial_pickup_to_envelope"]>0
        if not extension:
            gaps = [trimmed.translate((0,station*travel/14,0)).distance(envelope) for station in range(15)]
            checks["pickup_gap_over_stroke"] = min(gaps)
            assert min(gaps)>0
        overlap_check(parts,0)
        if export:
            assembly(parts,"M65_front_fit_"+label)
    return pair,fronts,checks


def study():
    pair,fronts,checks = trial_fronts(export=True)
    ring = pair["A_female_M65x1_envelope"][0]
    layout = trial_layout()
    checks["rear_grip"] = fit_cameras(fronts,layout)
    checks["seal_test_scope"] = "Rigid front: direct paths from side seams and nominal thread exit to film only. Rear: capped throat and holder. Not a fog test."
    seal_templates(layout)
    fit_sheet(trial,checks)
    path = OUT/"order"/"M65_fit.json"
    path.write_text(json.dumps(checks,indent=2,default=vars)+"\n")
    render(fronts[0],"M65_front_fit.png",(.97,.42,.25),(0,62,18),139,(1490,1140))
    exploded = {name:(part.translate((0,-40 if part is ring else 0,0)),kind,color)
                for name,(part,kind,color) in pair.items()}
    render(exploded,"M65_exploded.png",(.97,-.82,.54),(0,35,0),105,(1450,980))
    render(pair,"M65_seated.png",(.92,1,.53),(0,57,0),98,(1200,960))
    return checks


if __name__=="__main__":
    print(study())
