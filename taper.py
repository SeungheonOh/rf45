"""Front-pivot drives with interchangeable study geometries, not interchangeable parts."""
from functools import lru_cache
from types import SimpleNamespace
import math
import sys

import cadquery as cq
import numpy as np

import build
import cassette
import finder
import reverse_fit as direct
from body import BUY, METAL, axial, block, pin, ring
from mechanism import (OUT, cam_hook, cam_stations, drive, fits, fixed_bore, head_shift,
                       mirror, setup_hole, travel)
from pins import Dowel
from reverse_drive import front, stroke as rocker_stroke
from trim import mirror_stage, trim


swapped = "--swap" in sys.argv
straight = "--straight" in sys.argv
short = "--short" in sys.argv
slim = "--slim" in sys.argv or short or straight
variants = {"--slim":"RF_slim","--straight":"RF_straight","--short":"RF_short","--swap":"RF_blade"}
chosen = [name for flag,name in variants.items() if flag in sys.argv]
if len(chosen)>1:
    raise ValueError("Select one blade geometry")
folder = OUT/(chosen[0] if chosen else "RF_taper")
reference = (4.5+13.25j,40.5,0.,22.8*np.exp(230j*np.pi/180),12.)
slim_pivot,slim_length,slim_origin = 7.25+13.5j,38.,-9.5+1.4j
pivot,length,roller_origin = slim_pivot,slim_length,slim_origin
if straight:
    pivot,length,roller_origin = 14.75+13.75j,30.75,-4.5-.6j
elif not slim:
    pivot,length = reference[:2]
boss = length+trim.eccentricity
output = (roller_origin-pivot)*np.exp(1j*np.arcsin(pivot.imag/length)) if slim else reference[3]
preload = 10.75 if slim else reference[4]
tip = -2+3.25j
park = travel+.49
infinity_overrun = .80 if straight else drive.overrun
profile_grid = cam_stations(infinity_overrun)[::5]
web = 1.9 if slim else 2.1
stem_width = 4.75
spring_tip = 78.65
bottom,top = 77.05,79.20
cap = 76.68
lift = .5
stock = direct.stock|{"C_output_pin":Dowel(2,6,79.12 if swapped else 79.29,True)}
if straight:
    stock["C_park_stop"] = Dowel(2,8,70.80)
profile_part = "C_rocker" if swapped else "C_profile_cam"
shaft_part = "C_fulcrum" if swapped else "C_spindle"
posts = [-25+5j,-5+15.8j,70-9.65j,82+6.8j]
bridge = [(-28.3,.5),(17.5,.5),(33,4),(54,4),(66,-13),(79,-13),
          (85,-3),(85,10.5),(29,10.5),(17,18.25),(-9.5,18.25),(-28.3,8.8)]
sites = [*direct.sites[:3],-27-5j,-27+15j,*direct.sites[5:]]
if slim:
    posts[1] = -14+15.8j
    bridge[-2] = (-17,18.25)


def stroke(extension,exchange=swapped):
    state = rocker_stroke(extension,(pivot,length,0.,output,preload))
    state.rate = 1/(length*np.cos(state.phi))
    if exchange:
        state.lever = (tip-mirror)*np.exp(1j*state.theta)
        state.roller = mirror+state.lever
        state.velocity = 1j*(state.roller-pivot)*state.rate
        state.tangent = 1j*state.lever*state.slope-state.velocity
        state.normal = 1j*state.tangent/abs(state.tangent)
        state.pitch = (state.roller-pivot)/state.axis
        state.contact = state.pitch+drive.roller*state.normal/state.axis
        state.arm = (state.normal*state.lever.conjugate()).imag
        state.pressure = np.arccos((state.normal*state.velocity.conjugate()).real/abs(state.velocity))
        state.load = (state.torque+drive.friction_Nmm)/state.arm
    return state


def stop():
    land = 14. if slim else 16.6
    return pivot+stroke(park).axis*(land+1j*(web+stock["C_park_stop"].reference_od/2))


def lock(part):
    return part.rotate((boss,0,0),(boss,0,1),51)


def working():
    samples = stroke(np.array([-infinity_overrun,travel+drive.overrun]))
    angles = samples.phi if swapped else samples.theta
    first,last = samples.contact
    start,end = samples.tangent*np.exp(-1j*angles)/abs(samples.tangent)
    return first,last,start,end


def extrude(contour,low,high):
    def vector(point):
        return cq.Vector(point.real,point.imag,low)
    edges = []
    for kind,points in contour:
        if kind=="profile":
            vertices = list(map(vector,stroke(profile_grid).contact))
            edge = cq.Edge.makeSpline(vertices,parameters=profile_grid.tolist())
        elif kind=="offset":
            path,entry,exit_axis = points
            tangents = [cq.Vector(axis.real,axis.imag,0) for axis in (entry,exit_axis)]
            edge = cq.Edge.makeSpline(list(map(vector,path)),tangents=tangents)
        elif kind=="nose":
            center,axis,radius = points
            edge = cq.Edge.makeEllipse(radius,.60*radius,vector(center),
                xdir=(axis.real,axis.imag,0),angle1=0,angle2=180)
        elif kind=="arc":
            edge = cq.Edge.makeThreePointArc(*map(vector,points))
        elif kind=="line":
            edge = cq.Edge.makeLine(*map(vector,points))
        else:
            edge = cq.Edge.makeBezier(list(map(vector,points)))
        edges.append(edge)
    wire = cq.Wire.assembleEdges(edges)
    return cq.Solid.extrudeLinear(wire,[],(0,0,high-low))


def roller_bend(width,lower):
    first,last,start,end = working()
    state = stroke(profile_grid)
    direction = state.tangent*np.exp(-1j*state.theta)/abs(state.tangent)
    outside = state.contact+1j*width*direction
    tip_edges = [
        ("offset",[outside[::-1],-end,-start]),
        ("nose",[first+1j*start*width/2,1j*start,width/2]),
        ("profile",[])]
    if straight:
        return last,end,tip_edges
    hook_radius,return_radius = 3.25,6.75 if short else 9.5
    hook = last-1j*hook_radius*end
    span = hook_radius+return_radius
    join = np.exp(-1j*math.acos((lower.imag+return_radius-hook.imag)/span))
    root = hook+1j*span*join
    throat = root-1j*return_radius
    def arc(center,initial,final):
        middle = center+(initial-center)*np.exp(.5j*np.angle((final-center)/(initial-center)))
        return ("arc",[initial,middle,final])
    outer_join = hook+1j*(hook_radius+width)*join
    inner_join = hook+1j*hook_radius*join
    bend = [
        arc(root,throat+1j*width,outer_join),
        arc(hook,outer_join,outside[-1]),
        *tip_edges,
        arc(hook,last,inner_join),
        arc(root,inner_join,throat)]
    return throat,1+0j,bend


def narrow_blade(width):
    lower = 3.3j
    radius = 4.6
    base = radius*np.exp(-2.55j)
    turn = radius*np.exp(.52j)
    crown = -9.5+13.45j
    throat,axis,bend = roller_bend(width,lower)
    shoulder = throat+1j*width*axis
    heel_x = -26 if straight else -15
    heel = throat+(heel_x-throat.real)*axis/axis.real
    neck = shoulder+(-20-shoulder.real)*axis/axis.real
    return [
        ("line",[throat,heel]),
        ("curve",[heel,heel+6*axis,base-.95j*base,base]),
        ("arc",[base,-1j*radius,turn]),
        ("curve",[turn,turn+5j*turn/radius,crown+7,crown]),
        ("curve",[crown,crown-4,neck+5*axis,neck]),
        ("line",[neck,shoulder]),
        *bend]


def blade_edges(width=stem_width):
    if slim:
        return narrow_blade(width)
    base = -6.45j
    crown = -7.3+13.55j
    common = [("arc",[base,6.45+0j,6.45j]),
              ("curve",[6.45j,-2.4+6.45j,-1.5+13.55j,crown])]
    if swapped:
        radius = 4.75
        nose = tip-mirror
        def tangent(point,sign):
            delta = point-nose
            return nose+radius*delta/abs(delta)*np.exp(sign*1j*math.acos(radius/abs(delta)))
        high = tangent(crown,1)
        low = tangent(base,-1)
        return common+[("line",[crown,high]),("arc",[high,nose-radius,low]),("line",[low,base])]
    first,last,start,end = working()
    shoulder = -71+9.5j
    back = -64-1.5j
    brow = -89+15.35j
    return common+[
        ("curve",[crown,-20+13.55j,-62+9.5j,shoulder]),
        ("curve",[shoulder,-79+9.5j,-81+15.35j,brow]),
        ("curve",[brow,-95+15.35j,-99+9j,-96+1j,first-1.05*start,first]),
        ("profile",[]),
        ("curve",[last,last+6*end,-80-.25j,back]),
        ("line",[back,base])]


@lru_cache
def blade(width=stem_width):
    plate = extrude(blade_edges(width),bottom,top)
    access = pivot+boss*stroke(0).axis-mirror
    holes = [(0,fixed_bore/2),(cam_hook,.65),(setup_hole,1.1)]
    if not slim:
        holes.append((access,2.95))
    if swapped:
        holes.append((tip-mirror,fits.pin_seat/2))
    return plate.cut(*[pin(site,76,80,radius) for site,radius in holes])


def narrow_rocker(low,high):
    blank = pin(0,low,high,4.15)
    for center,radius in [(boss,4.05),(output,3.)]:
        bar = direct.tangent_link(0,web,center,web,low,high)
        blank = blank.fuse(bar,pin(center,low,high,radius))
    rounded = cq.Workplane(obj=blank.clean()).edges("|Z").fillet(3.5).val()
    return rounded.cut(pin(output,72,76,fits.pin_seat/2))


@lru_cache
def rocker():
    low,high = 73.1,75.6
    if slim:
        blank = narrow_rocker(low,high)
    else:
        blank = block(0,boss,-3.5,web,low,high).fuse(pin(0,low,high,4.6),pin(boss,low,high,4.05))
    if swapped:
        first,last,start,end = working()
        flank = extrude([("profile",[]),
            ("curve",[last,last+1.35*end,-6-25.9j,-3-25.9j]),
            ("curve",[-3-25.9j,7-25.9j,4-8j,13-3j]),
            ("line",[13-3j,3-2j]),
            ("curve",[3-2j,-3-4j,first-3*start,first])],low,high)
        blank = blank.fuse(flank)
    elif not slim:
        blank = blank.fuse(direct.tangent_link(0,4.6,output,3.45,low,high))
        blank = blank.cut(pin(output,72,76,fits.pin_seat/2))
    return blank.clean().cut(pin(0,72,76,fixed_bore/2),pin(boss,72,76,trim.eccentric_seat/2),
                             lock(axial(boss,74.35,1.5,7,.8)))


def linkage(add,ext):
    state = stroke(ext)
    def rotated(part):
        return finder.swivel(part,pivot,state.phi)
    add("C_rocker",rotated(rocker()),METAL,"arm")
    bush = direct.eccentric(length).cut(block(boss-4,boss+4,-4,4,cap,79),
                                        block(boss-4,boss+4,1.35,2.15,cap-.60,79))
    add("C_input_eccentric",rotated(bush),METAL,"sleeve")
    side = trim.eccentric_shank/2
    screw = axial(boss,74.35,side,side+3,.8)
    key = cq.Workplane("XZ",origin=(boss,side+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",rotated(lock(screw.cut(key.extrude(.8).val()))),BUY,"brass")
    for label,center,low in [("input",state.pickup,70.85),("output",state.roller,73.4 if swapped else 77.10)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"metal")
        finder.dowel(add,"C_"+label+"_pin",center,stock)
    add("C_profile_cam",finder.swivel(blade(),mirror,state.theta),METAL,"cam")
    finder.dowel(add,"C_spindle",mirror)
    add("C_torsion_return",cassette.return_spring(state.theta,spring_tip),BUY,"spring")
    mirror_stage(add,state.theta)


def cavity(body):
    state = stroke(0)
    driver = lock(axial(boss,74.35,4,35,1.15))
    return direct.cavity(body,False).cut(block(-24,80,-13.6,18.75,72,79.66),
             cassette.pocket(bridge,posts,lift),pin(pivot+boss*state.axis,78,91,3.0),
             finder.swivel(driver,pivot,state.phi))


layout = SimpleNamespace(pivot=pivot,sites=sites,studs=direct.studs,posts=posts,bridge=bridge,mirror_lift=lift,stock=stock,
                         opening=direct.opening,cavity=cavity,linkage=linkage,stop=stop,tapped=direct.layout.tapped)


def group(name):
    if swapped and name.startswith("C_output_"):
        return "mirror"
    return build.group(name)


def pose(parts,extension):
    state = stroke(extension)
    result = {}
    for name,part in parts.items():
        kind = group(name)
        if kind in ("rocker","mirror"):
            center = head_shift+(pivot if kind=="rocker" else mirror)
            angle = state.phi-stroke(0).phi if kind=="rocker" else state.theta
            part = part.rotate((center.real,center.imag,0),(center.real,center.imag,1),np.degrees(angle))
        elif kind=="linear":
            if extension>travel:
                continue
            part = part.translate((0,extension,0))
        elif kind=="spring":
            part = cassette.return_spring(state.theta,spring_tip).translate((head_shift.real,head_shift.imag,0))
        result[name] = part
    return result


def generate():
    from render import render
    assert front,"Use python taper.py --front [--swap | --slim | --short | --straight]"
    folder.mkdir(exist_ok=True)
    front_parts = direct.base()
    body = direct.nut_fit
    for instant in (False,True):
        variant = "Lomo" if instant else "Toyo"
        parts = build.scene(0,instant=instant,layout=body.layout,front_parts=front_parts,finder_layout=layout)
        parts.update(body.mount_seals(body.layout)|body.back_seal(body.layout,instant))
        build.assembly(parts,folder.name+"/"+variant)
        print(variant,len(parts))
        if not instant:
            drive_parts = {name:item for name,item in parts.items() if name.startswith("C_") and
                           (name in stock or name.startswith(("C_flush_service","C_rocker","C_input","C_output",
                            "C_park","C_profile","C_spindle","C_torsion","C_bearing","C_pivot","C_mirror",
                            "C_fulcrum","C_bridge","C_yaw","C_first_surface")))}
            build.assembly(drive_parts,folder.name+"/cassette")
            near = pose({name:item[0] for name,item in drive_parts.items()},travel)
            build.assembly({name:(solid,*drive_parts[name][1:]) for name,solid in near.items()},
                           folder.name+"/cassette_near")
            exposed = {name:item for name,item in drive_parts.items() if name!="C_bearing_bridge"}
            exposed["A_pushrod"] = parts["A_pushrod"]
            render(exposed,folder/"open.png",(.12,-.53,1),(44,-8,76),65,(1890,940))
            if slim:
                detail = {name:item for name,item in exposed.items() if not name.startswith("C_bridge_")}
                if straight:
                    render(detail,folder/"infinity.png",(0,-.22,1),(9.6,-8.9,77.9),14.5,(1600,900))
                middle = pose({name:item[0] for name,item in detail.items()},travel/2)
                render({name:(solid,*detail[name][1:]) for name,solid in middle.items()},
                       folder/"roller.png",(0,-.29,1),(12,-7,76),27,(1600,900))
        render(parts,folder/(variant+".png"),(-.65,1,.33),(13,30,23),240,(1750,1350))


if __name__=="__main__":
    generate()
