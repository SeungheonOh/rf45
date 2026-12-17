"""Straight mirror cam and input rocker. XY in the finder frame."""
import math
from functools import lru_cache

import cadquery as cq
import numpy as np

import cassette
import handle
from body import BUY, METAL, axial, block, pin, ring, rounded
from finder import dowel, planar, swivel, rear_clear, front_clear
from mechanism import (CFG, cam_hook, cam_stations, drive, fits, fixed_bore, head_shift,
                       mirror, motion, output, pivot, rf, setup_hole, travel)
from pins import pins
from trim import mirror_stage, trim


length = drive.input_arm
boss = length+trim.eccentricity
web = drive.rocker_width/2
bottom,top = 77.05,79.20
cap = 76.68
park = travel+drive.park_extra
profile_grid = cam_stations(.2)


def stop():
    return pivot+motion(park).axis*(14+1j*(web+pins["C_park_stop"].reference_od/2))


def lock(part):
    return part.rotate((boss,0,0),(boss,0,1),51)


def extrude(contour,low,high):
    def vector(point):
        return cq.Vector(point.real,point.imag,low)
    edges = []
    for kind,points in contour:
        if kind=="profile":
            stations,contact = points or (profile_grid,motion(profile_grid).contact)
            edge = cq.Edge.makeSpline(list(map(vector,contact)),parameters=stations.tolist())
        elif kind=="offset":
            path,entry,exit_axis = points
            tangents = [cq.Vector(axis.real,axis.imag,0) for axis in (entry,exit_axis)]
            edge = cq.Edge.makeSpline(list(map(vector,path)),tangents=tangents)
        elif kind=="nose":
            center,axis,radius,depth = points
            edge = cq.Edge.makeEllipse(radius,depth,vector(center),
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


def roller_bend(width):
    state = motion(profile_grid)
    direction = state.tangent*np.exp(-1j*state.theta)/abs(state.tangent)
    first,last = state.contact[[0,-1]]
    start,end = direction[[0,-1]]
    outside = state.contact+1j*width*direction
    tip_edges = [
        ("offset",[outside[::-1],-end,-start]),
        ("nose",[first+1j*start*width/2,1j*start,width/2,.30*width]),
        ("profile",[])]
    return last,end,tip_edges


def blade_edges(width):
    radius = 4.6
    base = radius*np.exp(-2.55j)
    turn = radius*np.exp(.52j)
    crown = -9.5+13.45j
    throat,axis,bend = roller_bend(width)
    shoulder = throat+1j*width*axis
    heel_x = -26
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


@lru_cache
def blade():
    plate = extrude(blade_edges(drive.blade_width),bottom,top)
    holes = [(0,fixed_bore/2),(cam_hook,fits.pin_seat/2),(setup_hole,1.1)]
    return plate.cut(*[pin(site,76,80,radius) for site,radius in holes])


def tangent_link(first,radius,second,other,low,high):
    direction = (second-first)/abs(second-first)
    angle = math.acos((radius-other)/abs(second-first))
    plus,minus = direction*np.exp(1j*angle),direction*np.exp(-1j*angle)
    belt = planar([first+radius*plus,second+other*plus,second+other*minus,first+radius*minus],low,high)
    return belt.fuse(pin(first,low,high,radius),pin(second,low,high,other)).clean()


@lru_cache
def rocker():
    low,high = 73.1,75.6
    blank = pin(0,low,high,4.15)
    for center,radius in [(boss,4.05),(output,3.)]:
        bar = tangent_link(0,web,center,web,low,high)
        blank = blank.fuse(bar,pin(center,low,high,radius))
    rounded = cq.Workplane(obj=blank.clean()).edges("|Z").fillet(3.5).val()
    return rounded.cut(pin(output,72,76,fits.pin_seat/2),pin(0,72,76,fixed_bore/2),
                       pin(boss,72,76,trim.eccentric_seat/2),lock(axial(boss,74.35,1.5,7,.8)))


def eccentric():
    body = pin(boss,73.2,75.6,trim.eccentric_shank/2).fuse(pin(boss,75.6,cap,3.2))
    return body.cut(pin(length,73,79,fits.pin_seat/2),
                    block(boss-4,boss+4,1.35,2.15,cap-.60,79))


def linkage(add):
    state = motion(0)
    def rotated(part):
        return swivel(part,pivot,state.phi)
    add("C_rocker",rotated(rocker()),METAL,"arm")
    add("C_input_eccentric",rotated(eccentric()),METAL,"sleeve")
    side = trim.eccentric_shank/2
    screw = axial(boss,74.35,side,side+3,.8)
    key = cq.Workplane("XZ",origin=(boss,side+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",rotated(lock(screw.cut(key.extrude(.8).val()))),BUY,"brass")
    for label,center,low in [("input",state.pickup,70.85),("output",state.roller,77.10)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"metal")
        dowel(add,"C_"+label+"_pin",center)
    add("C_profile_cam",swivel(blade(),mirror,state.theta),METAL,"cam")
    dowel(add,"C_spindle",mirror)
    dowel(add,"C_spring_base_pin",mirror+cassette.foot_hook)
    dowel(add,"C_spring_cam_pin",mirror+cam_hook)
    add("C_extension_return",cassette.return_spring(state.theta),BUY,"spring")
    mirror_stage(add,state.theta)


def opening():
    span = drive.tab_width/2+1.1
    return block(drive.tab_x-span,drive.tab_x+span,drive.input_y-3.05,rf.front+1,69,73.45)


def cavity(body,pickup_slot=None):
    bay = [-20-13.6j,80-13.6j,85-10j,85+12j,72+18.8j,-20+18.8j]
    body = body.cut(planar(bay,72,79.15),opening() if pickup_slot is None else pickup_slot)
    for xmin,xmax in [(-51,-19),(-10,20),(23,48)]:
        bottom = max(84.50 if xmin==-10 else 83.5,cassette.roof+2.05)
        if xmin<pivot.real<xmax:
            bottom = max(bottom,CFG.cassette.rocker_pocket_top+1.65)
        body = body.cut(rounded(block(xmin,xmax,11.8,front_clear,bottom,108),"|Z",2.1))
    for xmin,xmax in [(-51,-41),(-23,20),(28,54)]:
        bottom = max(84.85 if xmin==28 else 83.5,cassette.roof+2.05)
        body = body.cut(rounded(block(xmin,xmax,rear_clear,-9,bottom,108),"|Z",1.05))
    if pickup_slot is not None:
        chamber = body.cut(block(-24,80,-13.6,18.75,72,79.66),cassette.pocket(),
                           pin(pivot,79,CFG.cassette.rocker_pocket_top,4.1),pin(mirror,79,82.65,4))
        return chamber.fuse(block(54.5,57,11.8,19.5,72.9,80)).clean()
    state = motion(0)
    driver = lock(axial(boss,74.35,4,35,.80))
    return body.cut(block(-24,80,-13.6,18.75,72,79.66),cassette.pocket(),
                    pin(pivot+boss*state.axis,78,91,2.35),swivel(driver,pivot,state.phi))


def group(name):
    if name=="D_release_loop":
        return "cable"
    if name=="C_extension_return":
        return "spring"
    if name=="C_spindle":
        return "mirror"
    if name.startswith(("A_pickup","A_M65_adapter","A_pushrod","A_translating","A_shutter","A_rear","A_front","A_filter")):
        return "linear"
    if name in ("C_rocker","C_output_pin","C_fulcrum"):
        return "rocker"
    if name.startswith("C_yaw_") or name in ("C_first_surface","C_profile_cam"):
        return "mirror"
    return "static"


def pose(parts,extension):
    import direct
    state = direct.geometry.path(extension)
    result = {}
    for name,part in parts.items():
        kind = group(name)
        if kind in ("rocker","mirror"):
            center = head_shift+(pivot if kind=="rocker" else mirror)
            angle = state.turn if kind=="rocker" else state.target.theta
            part = part.rotate((center.real,center.imag,0),(center.real,center.imag,1),np.degrees(angle))
        elif kind=="linear":
            if extension>travel:
                continue
            part = part.translate((0,extension,0))
        elif kind=="spring":
            part = direct.return_spring(state.target.theta).translate((head_shift.real,head_shift.imag,0))
        elif kind=="cable":
            if extension>travel:
                continue
            part = handle.loop(extension)
        result[name] = part
    return result
