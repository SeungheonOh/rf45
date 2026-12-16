"""Intermediate roller and reversing arm on the front-pivot study's external mount."""
from functools import lru_cache
from types import SimpleNamespace
import math
import sys

import cadquery as cq
import numpy as np

import build
import cassette
import fasteners
import finder
import reverse_fit as direct
from body import BUY, METAL, axial, block, pin, ring, vertical_holes
from mechanism import (OUT, cam_stations, drive, fits, fixed_bore, head_shift, mirror,
                       motion, travel)
from pins import Dowel
from reverse_drive import front, front_contour, preload
from trim import mirror_stage, trim


folder = OUT/"RF_relay"
pivot = -17.7+12.6j
relay = 19-.55j
length = 62.7
boss = length+trim.eccentricity
rear_web,front_web = 2.70,2.05
reach = 14.05
tip = 11.27*np.exp(-27.55j*np.pi/180)
park = travel+.47
stock = direct.stock | {"C_relay_axle":Dowel(4,15,83.7,True),
                        "C_transfer_pin":Dowel(2,8,81.10,True),
                        "C_output_pin":Dowel(2,6,81.30,True)}


def transfer(phase):
    axis = np.exp(1j*phase)
    delta = (relay-pivot)/axis
    height = -drive.roller-rear_web-delta.imag
    adjacent = np.sqrt(reach**2-height**2)
    along = delta.real-adjacent
    assert np.all(along>6) and np.all(along<length-6)
    point = relay+axis*(-adjacent+1j*height)
    return point,along,adjacent


def stroke(extension):
    state = motion(extension)
    state.torque += preload-drive.preload_Nmm
    state.phi = np.arcsin((extension-pivot.imag)/length)
    state.axis = np.exp(1j*state.phi)
    state.pickup = pivot+length*state.axis
    state.transfer,state.along,state.adjacent = transfer(state.phi)
    state.beta = np.angle((state.transfer-relay)/(transfer(np.arcsin(-pivot.imag/length))[0]-relay))
    state.rocker_rate = 1/(state.pickup-pivot).real
    state.relay_rate = -state.rocker_rate*state.along/state.adjacent
    state.roller = relay+tip*np.exp(1j*state.beta)
    state.lever = state.roller-mirror
    state.velocity = 1j*(state.roller-relay)*state.relay_rate
    state.tangent = state.velocity-1j*state.slope*state.lever
    state.normal = 1j*state.tangent/abs(state.tangent)
    state.pitch = state.lever*np.exp(-1j*state.theta)
    state.contact = state.pitch-drive.roller*state.normal*np.exp(-1j*state.theta)
    state.arm = np.imag(state.normal*np.conj(state.lever))
    state.pressure = np.arccos(np.clip((state.normal*np.conj(state.velocity)).real/abs(state.velocity),-1,1))
    return state


def contour():
    profile = stroke(cam_stations()).contact
    stops = stroke(np.array([-drive.overrun,travel+drive.overrun]))
    heel,toe = stops.tangent/abs(stops.tangent)*np.exp(-1j*stops.theta)
    shared = front_contour(profile,toe,heel)
    first,last = profile[0]+mirror,profile[-1]+mirror
    def curve(*points):
        return "bezier",np.array(points)-mirror
    return [("working",profile),curve(last,last+1.4*toe,19+6j,27+6j),
            curve(27+6j,35+6j,36-4.2j,43-4.2j),
            *[(kind,points[::-1]) for kind,points in shared[5:1:-1]],
            curve(43-8.4j,39-8.4j,first-.95*heel,first)]


def stop():
    axis = stroke(park).axis
    return pivot+axis*(26+1j*(front_web+stock["C_park_stop"].reference_od/2))


def lock(part):
    return part.rotate((boss,0,0),(boss,0,1),51)


@lru_cache
def rocker():
    low,high = 73.1,75.6
    rail = block(0,boss,-rear_web,front_web,low,high)
    body = rail.fuse(pin(0,low,high,4.6),pin(boss,low,high,4.05)).clean()
    return body.cut(pin(boss,72,76,trim.eccentric_seat/2),pin(0,72,76,fixed_bore/2),
                    lock(axial(boss,74.35,1.5,7,.8)))


@lru_cache
def reverser():
    low,high = 79.05,81.25
    first = stroke(0).transfer-relay
    halves = [direct.tangent_link(0,4.6,center,3.25,low,high) for center in (first,tip)]
    return halves[0].fuse(halves[1]).clean().cut(pin(0,78,82,fixed_bore/2),
            pin(first,78,82,fits.pin_seat/2),pin(tip,78,82,fits.pin_seat/2))


def linkage(add,extension):
    state = stroke(extension)
    add("C_rocker",finder.swivel(rocker(),pivot,state.phi),METAL,"arm")
    add("C_input_eccentric",finder.swivel(direct.eccentric(length),pivot,state.phi),METAL,"sleeve")
    side = trim.eccentric_shank/2
    screw = axial(boss,74.35,side,side+3,.8)
    key = cq.Workplane("XZ",origin=(boss,side+3.1,74.35)).polygon(6,1.4/math.sqrt(3))
    add("C_input_H",finder.swivel(lock(screw.cut(key.extrude(.8).val())),pivot,state.phi),BUY,"brass")
    add("C_reverser",finder.swivel(reverser(),relay,state.beta),METAL,"metal")
    for label,center,low in [("input",state.pickup,70.85),("transfer",state.transfer,73.45),
                             ("output",state.roller,76.25)]:
        add("C_"+label+"_roller",ring(center,low,low+2,drive.roller,fits.bearing_id/2),BUY,"hardware")
        finder.dowel(add,"C_"+label+"_pin",center,stock)
    add("C_profile_cam",finder.swivel(direct.cam(contour,stroke),mirror,state.theta),METAL,"cam")
    finder.dowel(add,"C_spindle",mirror)
    add("C_torsion_return",cassette.return_spring(state.theta),BUY,"spring")
    mirror_stage(add,state.theta)


left = [(-23,1),(-12,-10),(-6,-10),(-6,18.1),(-23,18.1)]
right = [(54,4),(66,-13),(79,-13),(85,-3),(85,10.5),(54,10.5)]
middle = [(-1.5,-12.5),(24,-12.5),(24,5),(11,5),(-1.5,-5)]
posts = [-10-7j,-18+3.8j,70-9.65j,82+6.8j,2-9j,17-9j]
sites = [*direct.sites[:3],-27-5j,-27+15j,*direct.sites[5:]]


def support(add,cover):
    cover = cassette.seats(cover,(pivot,mirror,relay),posts)
    for label,center,outline,offset,deck,roof in [
            ("left",pivot,left,0,79.5,81.5),("right",mirror,right,2,79.5,81.5),
            ("middle",relay,middle,4,81.5,83.95)]:
        raw = cassette.bridge(deck,roof,outline)
        plate = raw.cut(pin(center,deck-1,roof+1,3.1),pin(center,deck-1,deck+2.1,fits.bearing_seat/2))
        plate = vertical_holes(plate,posts[offset:offset+2],deck-1,roof+1,1.)
        add("C_bearing_bridge_"+label,plate,METAL,"metal")
        for index in (offset,offset+1):
            site = posts[index]
            add(f"C_bridge_spacer_{index}",ring(site,72.5,deck,2,1.05),BUY,"brass")
            screw = fasteners.countersunk(2,14 if offset==4 else 12,2.1)
            add(f"C_bridge_screw_{index}",screw.translate((site.real,site.imag,70.5)),BUY,"hardware")
    for label,low in (("foot",70.8),("upper",81.5)):
        add("C_relay_"+label+"_MR74",ring(relay,low,low+2,3.5,2),BUY,"hardware")
    finder.dowel(add,"C_relay_axle",relay,stock)
    return cover


def cavity(body):
    state = stroke(0)
    driver = lock(axial(boss,74.35,4,35,1.15))
    return direct.cavity(body,False).cut(block(-23.5,34,-13.6,18.75,72,81.8),
             cassette.pocket(left,posts[:2]),cassette.pocket(right,posts[2:4]),
             block(-2,24.5,-13,5.5,72,84.4),*[pin(site,72,85,2.6) for site in posts[4:]],
             pin(pivot+boss*state.axis,78,91,2.9),finder.swivel(driver,pivot,state.phi))


layout = SimpleNamespace(pivot=pivot,sites=sites,studs=direct.studs,opening=direct.opening,
                         cavity=cavity,linkage=linkage,stop=stop,tapped=direct.layout.tapped,support=support)


def generate(views_only=False):
    from render import render
    assert front,"Use python relay.py --front"
    folder.mkdir(exist_ok=True)
    front_parts = direct.base()
    body = direct.nut_fit
    for instant in (False,True):
        variant = "Lomo" if instant else "Toyo"
        parts = build.scene(0,instant=instant,layout=body.layout,front_parts=front_parts,finder_layout=layout)
        parts.update(body.mount_seals(body.layout)|body.back_seal(body.layout,instant))
        if not views_only:
            build.assembly(parts,folder.name+"/"+variant)
        render(parts,folder/(variant+".png"),(-.65,1,.33),(13,30,23),240,(1750,1350))
        if not instant:
            drive_parts = {name:item for name,item in parts.items() if name.startswith("C_") and
                           (name in stock or name.startswith(("C_flush_service","C_rocker","C_input","C_transfer",
                            "C_output","C_relay","C_reverser","C_park","C_profile","C_spindle","C_torsion",
                            "C_bearing","C_pivot","C_mirror","C_fulcrum","C_bridge","C_yaw","C_first_surface")))}
            if not views_only:
                build.assembly(drive_parts,folder.name+"/cassette")
            near = pose({name:item[0] for name,item in drive_parts.items()},travel)
            build.assembly({name:(solid,*drive_parts[name][1:]) for name,solid in near.items()},
                           folder.name+"/cassette_near")
            exposed = {name:item for name,item in drive_parts.items() if not name.startswith("C_bearing_bridge")}
            exposed["A_pushrod"] = parts["A_pushrod"]
            render(exposed,folder/"open.png",(.12,-.53,1),(47,-8,76),65,(1890,940))
            layers = {}
            for name,(solid,kind,color) in drive_parts.items():
                height = {"rocker":8,"relay":25,"mirror":16,"spring":10}.get(group(name),0)
                if name.startswith("C_bearing_bridge") or "_upper_MR74" in name:
                    height = 40
                if name=="C_relay_axle":
                    height = 25
                if name.startswith(("C_yaw","C_first_surface")):
                    height = 56
                layers[name] = solid.translate((0,0,height)),kind,"mirror" if name=="C_reverser" else color
            render(layers,folder/"layers.png",(.18,-1,.68),(40,-8,108),108,(1920,1100))
        print(variant,len(parts))


def group(name):
    if name=="C_reverser" or name.startswith(("C_transfer_","C_output_")):
        return "relay"
    return build.group(name)


def pose(parts,extension):
    if not extension:
        return parts.copy()
    state = stroke(extension)
    rotated = {"relay":(relay,state.beta),"rocker":(pivot,state.phi-stroke(0).phi),
               "mirror":(mirror,state.theta)}
    result = {}
    for name,part in parts.items():
        kind = group(name)
        if kind in rotated:
            center,angle = rotated[kind]
            center += head_shift
            part = part.rotate((center.real,center.imag,0),(center.real,center.imag,1),np.degrees(angle))
        if kind=="linear":
            if extension>travel:
                continue
            part = part.translate((0,extension,0))
        if kind=="spring":
            part = cassette.return_spring(state.theta).translate((head_shift.real,head_shift.imag,0))
        result[name] = part
    return result


if __name__=="__main__":
    generate("--views" in sys.argv)
