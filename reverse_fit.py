"""Alternate RF module for both M65_nuts bodies. Not manufacturing masters."""
from functools import lru_cache
from dataclasses import replace
from types import SimpleNamespace
import math

import cadquery as cq
import numpy as np

import build
import cassette
import fasteners
import finder
import nut_fit
from pins import pins
from body import BUY, METAL, axial, block, pin, ring, rounded, sleeve
from mechanism import (cam_hook, cam_stations, drive, fits, fixed_bore, head_shift, lens,
                       mirror, mount, rf, setup_hole, travel)
from reverse_drive import (contour, folder, input_length, input_y, output, pivot,
                           front, rear, stop, stop_land, stroke, tab, width)
from trim import mirror_stage, trim


posts = [-11-9j,-21+7j,65-6j,82+6.8j]
bridge = [(-24.5,10.5),(-24.5,1),(-14,-12.6),(4,-12.6),(15,-.8),
          (53,-.8),(62,-9.5),(79,-9.5),(85,-3),(85,10.5)]
sites = [*finder.fasteners[:3],-26-5j,*finder.fasteners[4:]]
studs = [*finder.clamps[:3],-27-10.5j,*finder.clamps[4:]]
start = input_length+trim.eccentricity
rod_x = tab+head_shift.real
floor = 70.85
top = 72.9
cap_z = 76.95
relief_z = 77.35
lock_rotation = 23 if rear else 0
stock = pins
if rear:
    stock = pins|{"C_input_pin":replace(pins["C_input_pin"],datum_z=70.7)}
    posts = [-3-9j,-11+10j,70-9.65j,82+6.8j]
    bridge = [(-15,13.5),(-15,2),(-6,-12.6),(14,-12.6),(35,3.7),
              (58,3.7),(66,-13),(79,-13),(85,-3),(85,10.5),(23,10.5)]
    sites = [*finder.fasteners[:3],-26-5j,-24+15j,*finder.fasteners[5:]]
    studs[4] = 24+15.6j
if front:
    lock_rotation = 45
    posts[:2] = [-14-7j,3+15.5j]
    bridge = [(-17.5,-11),(-9,-11),(2,1),(30,4),(54,4),(66,-13),
              (79,-13),(85,-3),(85,10.5),(31,10.5),(18,18.3),(-17.5,18.3)]
    studs[4] = 52+14.6j


def opening():
    span = width/2+(1.1 if front else 2)
    return block(tab-span,tab+span,input_y-(3.05 if front else 3.6),rf.front+1,69,73.45)


def lock_axis(part):
    if not rear:
        return part
    return part.rotate((start,0,0),(start,0,1),lock_rotation)


def cavity(body,standard_support=True):
    bay = [-22-13.3j,34.7-13.3j,34.7-1.5j,53-1.5j,61-10j,85-10j,85+12j,72+18.55j,-22+18.55j]
    if rear:
        bay = [-20-13.3j,80-13.3j,85-10j,85+12j,72+18.8j,27.2+18.8j,27.2+12.4j,
               20.8+12.4j,20.8+18.8j,-20+18.8j]
    if front:
        bay = [-20-13.6j,80-13.6j,85-10j,85+12j,72+18.8j,-20+18.8j]
    body = body.cut(finder.planar(bay,72,79.15),opening())
    if standard_support:
        center = pivot+start*stroke(0).axis
        access = lock_axis(axial(start,74.35,4,35,1.15))
        body = body.cut(cassette.pocket(bridge,posts),pin(center,78,91,2.9),finder.swivel(access,pivot,stroke(0).phi))
    for xmin,xmax in [(-51,-19),(-16,20),(28 if rear else 23,48 if front else 53)]:
        body = body.cut(rounded(block(xmin,xmax,11.8,rf.front-2,83.5,108),"|Z",2.8))
    for xmin,xmax in [(-51,-41),(-23,20),(28,54)]:
        body = body.cut(rounded(block(xmin,xmax,rf.rear+1.8,-9,83.5,108),"|Z",1.8))
    return body


def vector(value):
    return cq.Vector(value.real,value.imag,75.9)


@lru_cache
def cam(outline=contour,solution=stroke):
    boundary = []
    for kind,points in outline():
        vertices = list(map(vector,points))
        if kind=="working":
            stations = cam_stations()[::5]
            edge = cq.Edge.makeSpline(list(map(vector,solution(stations).contact)),parameters=stations.tolist())
        elif kind=="bezier":
            edge = cq.Edge.makeBezier(vertices)
        elif kind=="arc":
            edge = cq.Edge.makeThreePointArc(*vertices)
        else:
            edge = cq.Edge.makeLine(*vertices)
        boundary.append(edge)
    wire = cq.Wire.assembleEdges(boundary)
    blank = cq.Solid.extrudeLinear(wire,[],(0,0,2.8))
    recess = block(19-mirror.real,36-mirror.real,-20,20,75,relief_z)
    drilled = blank.cut(pin(0,75,79,fixed_bore/2),pin(cam_hook,75,79,.65),pin(setup_hole,75,79,1.1))
    return drilled if rear else drilled.cut(recess)


def tangent_link(first,radius,second,other,low,high):
    direction = (second-first)/abs(second-first)
    angle = math.acos((radius-other)/abs(second-first))
    plus,minus = direction*np.exp(1j*angle),direction*np.exp(-1j*angle)
    belt = finder.planar([first+radius*plus,second+other*plus,second+other*minus,first+radius*minus],low,high)
    return belt.fuse(pin(first,low,high,radius),pin(second,low,high,other)).clean()


@lru_cache
def rocker():
    lower,upper = 73.1,75.6
    root = tangent_link(0,4.6,output,stop_land,lower,upper)
    beam = (cq.Workplane("XY",origin=(0,0,lower)).moveTo(0,4.6)
            .bezier([(8,4.6),(9,2.6),(16,2.6)],includeCurrent=True)
            .bezier([(24,2.6),(25,4.85),(start,4.85)],includeCurrent=True)
            .threePointArc((start+4.85,0),(start,-4.85))
            .bezier([(25,-4.85),(24,-2.6),(16,-2.6)],includeCurrent=True)
            .bezier([(9,-2.6),(8,-4.6),(0,-4.6)],includeCurrent=True)
            .close().extrude(upper-lower).val())
    if front:
        beam = tangent_link(0,4.6,start,4.05,lower,upper)
    elif rear:
        beam = (cq.Workplane("XY",origin=(0,0,lower)).moveTo(0,4.6)
                .bezier([(9,4.6),(14,7.8),(26,7.8)],includeCurrent=True)
                .bezier([(36,7.8),(39,4.05),(start,4.05)],includeCurrent=True)
                .threePointArc((start+4.05,0),(start,-4.05))
                .bezier([(38,-4.05),(36,2.3),(26,2.3)],includeCurrent=True)
                .bezier([(15,2.3),(9,-4.6),(0,-4.6)],includeCurrent=True)
                .close().extrude(upper-lower).val())
    return root.fuse(beam).clean().cut(pin(start,72,76,trim.eccentric_seat/2),
            pin(output,72,76,fits.pin_seat/2),pin(0,72,76,fixed_bore/2),lock_axis(axial(start,74.35,1.5,7,.8)))


def eccentric(length=input_length):
    center = length+trim.eccentricity
    cap = pin(center,73.2,75.6,trim.eccentric_shank/2).fuse(pin(center,75.6,cap_z,3.2))
    return cap.cut(pin(length,73,79,fits.pin_seat/2),
                   block(center-4,center+4,1.35,2.15,cap_z-.65,cap_z+.1))


def linkage(add,ext):
    state = stroke(ext)
    add("C_rocker",finder.swivel(rocker(),pivot,state.phi),METAL,"arm")
    add("C_input_eccentric",finder.swivel(eccentric(),pivot,state.phi),METAL,"sleeve")
    side = trim.eccentric_shank/2
    screw = axial(start,74.35,side,side+3,.8)
    key = cq.Workplane("XZ",origin=(start,side+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",finder.swivel(lock_axis(screw.cut(key.extrude(.8).val())),pivot,state.phi),BUY,"brass")
    for label,center,low in [("input",state.pickup,70.85 if rear else 70.75),("output",state.roller,76.25)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"metal")
        finder.dowel(add,"C_"+label+"_pin",center,stock)
    add("C_profile_cam",finder.swivel(cam(),mirror,state.theta),METAL,"cam")
    finder.dowel(add,"C_spindle",mirror)
    add("C_torsion_return",cassette.return_spring(state.theta),BUY,"spring")
    mirror_stage(add,state.theta)


layout = SimpleNamespace(pivot=pivot,sites=sites,studs=studs,posts=posts,bridge=bridge,
                         opening=opening,cavity=cavity,linkage=linkage,stop=stop,
                         tapped=finder.wall_sites()[2:] if rear else ())


def pickup():
    face = lens.register
    plate = face-mount.plate
    left,right = rod_x-width/2,rod_x+width/2
    root = (cq.Workplane("XZ",origin=(0,face,0)).moveTo(8,31)
            .bezier([(23,31),(left,43),(left,51)],includeCurrent=True)
            .lineTo(left,52).threePointArc((rod_x,56),(right,52)).lineTo(right,43)
            .bezier([(right,34),(33,23),(30,10)],includeCurrent=True)
            .lineTo(8,31).close().extrude(mount.plate).val())
    if rear:
        root = (cq.Workplane("XZ",origin=(0,face,0)).moveTo(6,30)
                .bezier([(30,32),(44,56),(rod_x,56)],includeCurrent=True)
                .threePointArc((rod_x+width/2**1.5,56-width/2+width/2**1.5),(right,56-width/2)).lineTo(right,43)
                .bezier([(right,34),(44,29),(31,8)],includeCurrent=True)
                .lineTo(6,30).close().extrude(mount.plate).val())
    board = axial(0,0,plate,face,35).fuse(root).clean()
    board = board.cut(axial(0,0,plate-1,face+1,mount.copal_bore/2))
    board = board.fuse(sleeve(plate-mount.skirt_height,plate,mount.moving_ID/2,mount.skirt_ID/2))
    nose = input_y+drive.roller+head_shift.imag
    radius = drive.pickup_radius
    knee = plate-radius
    base = top-radius
    foot = plate-drive.pickup_root
    rod = (cq.Workplane("YZ",origin=(left,0,0)).moveTo(nose,top).lineTo(knee,top)
           .threePointArc((knee+radius/math.sqrt(2),base+radius/math.sqrt(2)),(plate,base))
           .lineTo(plate,40.5).lineTo(foot,40.5).lineTo(foot,base-3)
           .bezier([(foot,base+7),(knee+6,floor),(knee-3,floor)],includeCurrent=True)
           .lineTo(nose,floor).close().extrude(width).val())
    rod = rod.fillet(.4,[edge for edge in rod.Edges() if edge.Length()>30])
    parts = {}
    for level in [44,52]:
        seat = cq.Solid.makeCone(1.1,2.15,1.05,(rod_x,face-1.05,level),(0,1,0))
        board = board.cut(axial(rod_x,level,plate-1,face+1,1.1),seat)
        rod = rod.cut(axial(rod_x,level,foot-1,plate+1,.825))
        screw = fasteners.countersunk(2,6,2.15,mount.plate)
        parts[f"A_pickup_screw_{level}"] = fasteners.along_y(screw,rod_x,face,level,-1),BUY,"metal"
    parts["A_pickup_lensboard"] = board.clean(),METAL,"sleeve"
    parts["A_pushrod"] = rod.clean(),METAL,"metal"
    return parts


def base():
    _,fronts,_ = nut_fit.trial_fronts(export=False)
    front = fronts[0]|nut_fit.fittings()|nut_fit.split_fit.buttons()|pickup()
    del front["A_trial_pickup"]
    return front


def camera(front,instant):
    body = nut_fit.layout
    assembly = build.scene(0,instant=instant,layout=body,front_parts=front,finder_layout=layout)
    return assembly|nut_fit.mount_seals(body)|nut_fit.back_seal(body,instant)


def pose(parts,extension):
    if not extension:
        return parts
    front = {}
    for name,(shape,kind,color) in parts.items():
        if not name.startswith("A_"):
            continue
        if build.group(name)=="linear":
            if extension>travel:
                continue
            shape = shape.translate((0,extension,0))
        front[name] = shape,kind,color
    return build.scene(extension,parts,front_parts=front,finder_layout=layout)


def generate(variant):
    from render import render
    folder.mkdir(exist_ok=True)
    parts = camera(base(),variant=="Lomo")
    print(variant,"solids",len(parts))
    build.assembly(parts,folder.name+"/"+variant)
    render(parts,folder/(variant+".png"),(-.65,1,.33),(13,30,23),240,(1750,1350))
    if variant=="Toyo":
        drive_parts = {name:item for name,item in parts.items() if name.startswith(
            ("C_flush_service","C_rocker","C_input","C_output","C_park","C_profile","C_spindle","C_torsion",
             "C_bearing","C_pivot","C_mirror","C_fulcrum","C_bridge","C_yaw","C_first_surface"))}
        build.assembly(drive_parts,folder.name+"/cassette")
        exposed = {name:item for name,item in drive_parts.items() if name!="C_bearing_bridge"}
        exposed["A_pushrod"] = parts["A_pushrod"]
        render(exposed,folder/"open.png",(.12,-.53,1),(47,-8,76),65,(1890,940))
        close = pose(parts,travel)
        build.assembly({name:item for name,item in close.items() if name in drive_parts},folder.name+"/cassette_near")
        render({name:close[name] for name in exposed},folder/"near.png",(.12,-.53,1),(47,-8,76),65,(1890,940))
        render(parts,folder/"pickup.png",(-.5,1,.46),(27,38,54),117,(1770,1330))


if __name__=="__main__":
    for back in ("Toyo","Lomo"):
        generate(back)
