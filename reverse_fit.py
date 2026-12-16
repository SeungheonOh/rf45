"""Alternate RF module for both M65_nuts bodies. Not manufacturing masters."""
from functools import lru_cache
from types import SimpleNamespace
import math

import cadquery as cq
import numpy as np

import build
import cassette
import fasteners
import finder
import nut_fit
from body import BUY, METAL, axial, block, pin, ring, rounded, sleeve
from mechanism import (cam_hook, cam_stations, drive, fits, fixed_bore, head_shift, lens,
                       mirror, mount, rf, setup_hole, travel)
from reverse_drive import (contour, folder, input_length, input_y, output, pivot,
                           stop, stop_land, stroke, tab)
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


def opening():
    return block(tab-6,tab+6,input_y-3.6,rf.front+1,69,73.45)


def cavity(body):
    bay = [-22-13.3j,34.7-13.3j,34.7-1.5j,53-1.5j,61-10j,85-10j,85+12j,72+18.55j,-22+18.55j]
    body = body.cut(finder.planar(bay,72,79.15),cassette.pocket(bridge,posts),opening())
    center = pivot+start*stroke(0).axis
    access = axial(start,74.35,4,35,1.15)
    body = body.cut(pin(center,78,91,2.9),finder.swivel(access,pivot,stroke(0).phi))
    for xmin,xmax in [(-51,-19),(-16,20),(23,53)]:
        body = body.cut(rounded(block(xmin,xmax,11.8,rf.front-2,83.5,108),"|Z",2.8))
    for xmin,xmax in [(-51,-41),(-23,20),(28,54)]:
        body = body.cut(rounded(block(xmin,xmax,rf.rear+1.8,-9,83.5,108),"|Z",1.8))
    return body


def vector(value):
    return cq.Vector(value.real,value.imag,75.9)


@lru_cache
def cam():
    boundary = []
    for kind,points in contour():
        vertices = list(map(vector,points))
        if kind=="working":
            stations = cam_stations()[::5]
            edge = cq.Edge.makeSpline(list(map(vector,stroke(stations).contact)),parameters=stations.tolist())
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
    return blank.cut(pin(0,75,79,fixed_bore/2),pin(cam_hook,75,79,.65),
                     pin(setup_hole,75,79,1.1),recess)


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
    return root.fuse(beam).clean().cut(pin(start,72,76,trim.eccentric_seat/2),
            pin(output,72,76,fits.pin_seat/2),pin(0,72,76,fixed_bore/2),axial(start,74.35,1.5,6,.8))


def eccentric():
    cap = pin(start,73.2,75.6,trim.eccentric_shank/2).fuse(pin(start,75.6,cap_z,3.2))
    return cap.cut(pin(input_length,73,79,fits.pin_seat/2),
                   block(start-4,start+4,1.35,2.15,cap_z-.65,cap_z+.1))


def linkage(add,ext):
    state = stroke(ext)
    add("C_rocker",finder.swivel(rocker(),pivot,state.phi),METAL,"arm")
    add("C_input_eccentric",finder.swivel(eccentric(),pivot,state.phi),METAL,"sleeve")
    side = trim.eccentric_shank/2
    screw = axial(start,74.35,side,side+3,.8)
    key = cq.Workplane("XZ",origin=(start,side+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",finder.swivel(screw.cut(key.extrude(.8).val()),pivot,state.phi),BUY,"brass")
    for label,center,low in [("input",state.pickup,70.75),("output",state.roller,76.25)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"metal")
        finder.dowel(add,"C_"+label+"_pin",center)
    add("C_profile_cam",finder.swivel(cam(),mirror,state.theta),METAL,"cam")
    finder.dowel(add,"C_spindle",mirror)
    add("C_torsion_return",cassette.return_spring(state.theta),BUY,"spring")
    mirror_stage(add,state.theta)


layout = SimpleNamespace(pivot=pivot,sites=sites,studs=studs,posts=posts,bridge=bridge,
                         opening=opening,cavity=cavity,linkage=linkage,stop=stop)


def pickup():
    face = lens.register
    plate = face-mount.plate
    width = drive.tab_width/2
    left,right = rod_x-width,rod_x+width
    root = (cq.Workplane("XZ",origin=(0,face,0)).moveTo(8,31)
            .bezier([(23,31),(left,43),(left,51)],includeCurrent=True)
            .lineTo(left,52).threePointArc((rod_x,56),(right,52)).lineTo(right,43)
            .bezier([(right,34),(33,23),(30,10)],includeCurrent=True)
            .lineTo(8,31).close().extrude(mount.plate).val())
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
           .lineTo(nose,floor).close().extrude(drive.tab_width).val())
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
