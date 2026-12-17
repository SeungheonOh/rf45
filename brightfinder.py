"""Interchangeable bright-frame head. All solids use the original finder datums."""
import math

import cadquery as cq

import finder
import heatsets as heat
from body import BUY, CUT, PRINT, axial, block, cross
from finder import axis, beam, left, right
from framelines import mask, patch, spec, strokes
from mechanism import cube_x, cube_y, cube_z, eye_plane, rf


studs = [finder.clamps[0],left+11.8-11.95j,*finder.clamps[2:]]
seat = spec.bezel_front-rf.retainer_thickness
rim = seat-spec.gasket_seated
guide = mask+spec.mask_thickness
end = guide+spec.guide_thickness
half_width = 11.7
bottom = axis-10
top = 116.5
key = 13.3
key_z = 106.5
web = .8
shoulder = 9.5
near_face = patch-spec.patch_CT/2
far_face = patch+spec.patch_CT/2


def platforms(add):
    finder.platforms(add,studs)


def panel(start,stop,clearance=0):
    width = half_width+clearance
    outline = block(start,stop,-width,width,bottom,top)
    tab = block(start,stop,-key-clearance,0,key_z-clearance,top)
    return outline.fuse(tab).clean()


def card(extension):
    bore = cross(beam,axis,mask-1,end+1,spec.patch_port/2)
    foil = panel(mask,guide).cut(bore)
    windows = []
    for name in ("Toyo","Lomo"):
        for start,stop in strokes(name,extension):
            pad = spec.line/2
            windows.append(block(mask-1,guide+1,min(start.real,stop.real)-pad,max(start.real,stop.real)+pad,
                                 axis+min(start.imag,stop.imag)-pad,axis+max(start.imag,stop.imag)+pad))
    for window in windows:
        foil = foil.cut(window)
    return foil.clean(),panel(guide,end).cut(bore)


def ocular():
    radius = spec.eye_OD/2
    curvature = spec.positive*(spec.eye_index-1)
    def sag(height):
        return math.sqrt(curvature**2-height**2)-curvature
    return (cq.Workplane("XY",origin=(left,eye_plane,axis)).moveTo(0,0)
            .threePointArc((radius/2,sag(radius/2)),(radius,sag(radius)))
            .lineTo(radius,-spec.eye_CT).lineTo(0,-spec.eye_CT).close().revolve(360,(0,0),(0,1)).val())


def side_light(extra=0):
    def section(station,width,height):
        return cq.Workplane("YZ",origin=(left+station,beam,axis)).rect(2*width,2*height).val()
    return cq.Solid.makeLoft([section(7.6,7.7+extra,6.35+extra),
                              section(20.4,10.55+extra,8.45+extra)],ruled=True)


def objective():
    stock = axial(left,axis,spec.objective_rear,rim,spec.objective_OD/2)
    return stock.cut(side_light(.18))


def spider():
    collar = cross(beam,axis,near_face,far_face,spec.spider_OD/2)
    bar = block(near_face,far_face,-web/2,web/2,axis-shoulder,axis+shoulder)
    return collar.fuse(bar).clean().cut(cross(beam,axis,near_face-1,far_face+1,spec.patch_OD/2))


def housing(relay=None):
    body = finder.case_with_drive(studs)
    body = body.cut(axial(left,axis,rf.rear-1,eye_plane-spec.eye_CT,7.5),
                    axial(left,axis,eye_plane-spec.eye_CT,eye_plane, spec.eye_OD/2+.15),
                    axial(left,axis,spec.objective_rear,seat+1,spec.objective_OD/2+rf.main_radial_clearance),
                    block(left-22,left+21.15,seat,rf.front+1,69,112),
                    block(left-7.9,left+7.9,beam+cube_y/2,spec.objective_rear+.1,axis-7.6,axis+7.6))
    for xpos,zpos in finder.retainer_sites:
        body = body.cut(heat.pilot(heat.kit.M2,(xpos,seat,zpos),heat.front))
    slot = panel(mask-.08,end+.08,.12) if relay is None else relay.pocket()
    tunnel = end if relay is None else relay.tunnel
    body = body.cut(side_light(),slot,
                    block(left+7.55,left+18.6,6,11,axis-8.3,axis+8.3),
                    block(left+5.2,left+8.85,-8.6,-6,axis-6.6,axis+6.6),
                    block(left+7.55,far_face,-.6,.6,axis-7.6,axis+7.6),
                    block(near_face-.1,far_face+.1,-.5,.5,axis-shoulder-.1,axis+shoulder+.1),
                    cross(beam,axis,tunnel,right-10,1.85),
                    cross(beam,axis,tunnel+2,right-10,6.5))
    return finder.mirror_opening(body,.3)


def optics(add,relay=None):
    cube = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",cube,BUY,"glass")
    add("C_L11737_gauge",objective(),BUY,"glass")
    add("C_L3857_gauge",ocular(),BUY,"glass")
    add("C_L11744_core",cross(beam,axis,near_face,far_face,spec.patch_OD/2),BUY,"glass")
    add("C_patch_spider",spider(),CUT,"seal")
    if relay is None:
        foil,light = card(0)
        add("C_frame_foil",foil,CUT,"graphite")
        add("C_frame_guide",light,CUT,"trim")
        finder.faceplate(add,spec.bezel_front,rim,35.8)
    else:
        relay.add_parts(add)
        finder.faceplate(add,spec.bezel_front,rim,35.8,19.15)
    body = housing(relay)
    if relay is not None:
        body = relay.service_lid(body,add)
    for label,low,high in [("lower",65,axis),("upper",axis,112)]:
        half = body.intersect(block(left-26,right+26,-37,45,low,high))
        add("C_shell_"+label,half,PRINT,"body")
