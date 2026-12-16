"""Nikon SW 65/4 mechanical reference. Local +Y is forward from the shutter seating shoulder."""
import math

import cadquery as cq

from mechanism import lens, mount


def turned(points):
    return cq.Workplane("XY").polyline(points).close().revolve(360,(0,0),(0,1)).val()


def band(low,high,inside,outside):
    return turned([(inside,low),(outside,low),(outside,high),(inside,high)])


def crown(vertex,edge,diameter,base):
    radius = diameter/2
    sag = vertex-edge
    sphere = (radius**2+sag**2)/(2*sag)
    mid = vertex-sphere+math.copysign(math.sqrt(sphere**2-(radius/2)**2),sphere)
    return (cq.Workplane("XY").moveTo(0,base).lineTo(radius,base).lineTo(radius,edge)
            .threePointArc((radius/2,mid),(0,vertex)).close().revolve(360,(0,0),(0,1)).val())


def nikkor(add,face):
    def part(name,shape,color):
        add("A_"+name,shape.translate((0,face,0)),"reference",color)

    rear = -lens.rear_projection
    front = lens.front_projection
    assert abs(front-rear-67)<1e-6
    assert abs(lens.register+rear+.5-lens.rear_vertex)<1e-6
    web = mount.plate+mount.adapter.web
    assert web+2.2 < 5.7
    part("shutter_stem",turned([(13,-5.7),(16.25,-5.7),(16.25,-.8),(17.3,-.8),(17.3,0),(13,0)]),"metal")
    part("shutter_retainer",band(-web-2.2,-web,16.3,20.5),"notch")
    part("shutter",turned([(12,0),(20,0),(20,.7),(28.6,.7),(29.3,1.4),(29.3,12.7),
                           (30.5,12.7),(30.5,14.35),(30,14.85),(24,14.85),(24,16.0),
                           (16,16.0),(16,18.3),(12,18.3)]),"sleeve")
    part("shutter_aperture",band(4.2,4.8,8.3,12),"notch")
    part("shutter_index",band(5.7,6.15,29.3,29.8),"saddle")
    teeth = []
    for index in range(240):
        angle = 2*math.pi*index/240
        radius = 30.5 if index%3 else 30.05
        teeth.append((radius*math.cos(angle),radius*math.sin(angle)))
    dial = cq.Workplane("XZ",origin=(0,12.7,0)).polyline(teeth).close().extrude(3.6).val()
    part("shutter_dial",dial.cut(cq.Solid.makeCylinder(29.3,5,(0,8.6,0),(0,1,0))),"lens")
    for index,(angle,station,length) in enumerate([(5,7.6,37),(152,3.2,36),(222,7.6,39),(310,3.2,34)]):
        lever = (cq.Workplane("XY").box(length-29.35,2.5,4.5).edges("|Y").fillet(.7)
                 .translate(((29.35+length)/2,station,0)).val().rotate((0,0,0),(0,1,0),angle))
        part(f"shutter_lever_{index}",lever,"metal" if index!=2 else "lens")
    port = cq.Solid.makeCylinder(2.35,5.5,(29.35,3.3,0),(1,0,0))
    port = port.cut(cq.Solid.makeCylinder(1.5,6,(29,3.3,0),(1,0,0)))
    part("shutter_sync",port.rotate((0,0,0),(0,1,0),65),"saddle")
    outer = lens.front_diameter/2
    cell = turned([(12,18.3),(21.4,18.3),(21.4,19),(22,19),(22,19.8),(outer,31.9),
                   (outer,front-.3),(outer-.3,front),(33.5,front),(33.5,front-4.3),
                   (31.5,front-4.3),(29,front-6.8),(29,32.3),(25.2,32.3),(13,22.8),(12,22.8)])
    part("front_cell",cell,"lens")
    part("filter_rim",band(front-4.3,front-3.85,32.9,33.5),"metal")
    part("front_glass",crown(front-lens.front_recess,front-7.4,57.8,32.3),"coating")
    outer = lens.rear_cell_diameter/2
    part("rear_cell",turned([(outer-.3,rear),(outer,rear+.3),(outer,-17.0),(17.35,-7.6),
                             (17.35,-5.7),(13,-5.7),(13,-9),(21.6,-17.25),
                             (23.4,-17.25),(23.4,-22.9),(24.7,rear)]),"lens")
    part("rear_glass",crown(rear+.5,-19.6,46.5,-17.25),"coating")
