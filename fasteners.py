"""Stock screw envelopes. All lengths in mm; positive local Z points into the joint."""
import math
import cadquery as cq


def cylinder(radius,low,high):
    return cq.Solid.makeCylinder(radius,high-low,(0,0,low))


def recess(head,top,style,size,depth):
    tool = cq.Workplane("XY",origin=(0,0,top-.1))
    if style=="hex":
        key = tool.polygon(6,2*size/math.sqrt(3)).extrude(depth+.1).val()
    else:
        bar = tool.rect(size,size/4).extrude(depth+.1).val()
        key = bar.fuse(bar.rotate((0,0,0),(0,0,1),90))
    return head.cut(key)


def countersunk(diameter,length,seat,thin_at=None):
    radius = diameter/2
    outside = {2:1.90,2.5:2.35}[diameter]
    edge = .15
    inset = round(seat-outside-edge,5)
    assert 0<=inset<=.11
    stem = seat-radius
    head = cylinder(outside,inset,inset+edge).fuse(
        cq.Solid.makeCone(outside,radius,outside-radius,(0,0,inset+edge)))
    shaft = cylinder(radius,stem,inset+length if thin_at is None else thin_at)
    if thin_at is not None:
        shaft = shaft.fuse(cylinder(.81,thin_at,inset+length))
    return recess(head.fuse(shaft),inset,"cross",2.35 if diameter==2 else 2.7,.70)


def button(diameter,length):
    radius,height,key = {2:(2,1.3,1.5),3:(2.85,1.65,2),4:(3.8,2.2,2.5),6:(5.25,3.3,4)}[diameter]
    cap = cq.Workplane(obj=cylinder(radius,-height,0)).edges("<Z").fillet(.28*diameter).val()
    return recess(cap.fuse(cylinder(diameter/2,0,length)),-height,"hex",key,.35*diameter)


def guide():
    bolt = cylinder(2.5,-2,0).fuse(cylinder(1.5,0,14),cylinder(1,14,17.8))
    return recess(bolt,-2,"hex",1.5,1)


def flange(length):
    return recess(cylinder(4,-.9,0).fuse(cylinder(2,0,length)),-.9,"cross",3.8,.65)


def along_y(part,xpos,ypos,zpos,sign=1):
    return part.rotate((0,0,0),(1,0,0),-90*sign).translate((xpos,ypos,zpos))
