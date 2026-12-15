import math
import cadquery as cq
from mechanism import back, mount, neck_y, flange_y, lens, drive, rf, mirror, pivot, travel, ray_radius

PRINT = "print"
METAL = "metal"
BUY = "reference"
COLORS = {"body":"#354B60", "rail":"#507389", "metal":"#9EACB6", "pickup":"#EC9855",
          "cam":"#CA663A", "arm":"#E5AE4D", "sleeve":"#456A7A", "lens":"#28313D",
          "glass":"#6CC3D1", "film":"#718D87", "hardware":"#AEC4C7", "seal":"#1B2A38",
          "sight":"#168378", "mirror":"#77D3EB", "spring":"#DCAE72"}


def block(xmin, xmax, ymin, ymax, zmin, zmax):
    assert xmin < xmax and ymin < ymax and zmin < zmax
    return cq.Solid.makeBox(xmax-xmin, ymax-ymin, zmax-zmin, (xmin, ymin, zmin))


def pin(center, low, high, radius):
    return cq.Solid.makeCylinder(float(radius), high-low, (float(center.real), float(center.imag), low))


def axial(xpos, zpos, low, high, radius):
    return cq.Solid.makeCylinder(radius, high-low, (xpos,low,zpos),(0,1,0))


def cross(ypos, zpos, low, high, radius):
    return cq.Solid.makeCylinder(radius, high-low, (low,ypos,zpos),(1,0,0))


def ring(center, low, high, outside, inside):
    return pin(center,low,high,outside).cut(pin(center,low-1,high+1,inside))


def sleeve(low, high, outside, inside):
    return axial(0,0,low,high,outside).cut(axial(0,0,low-1,high+1,inside))


def taper(start, end, first, last):
    sections = [cq.Workplane("XZ", origin=(0,station,0)).rect(width,height).val()
                for station,(width,height) in [(start,first),(end,last)]]
    return cq.Solid.makeLoft(sections, ruled=True)


def bolt_sites():
    for index in range(4):
        angle = math.radians(mount.clock_deg + 90*index)
        yield mount.bolt_PCD/2 * math.cos(angle), mount.bolt_PCD/2 * math.sin(angle)


def bolts(shape, low, high, diameter):
    return shape.cut(*[axial(xpos,zpos,low,high,diameter/2) for xpos,zpos in bolt_sites()])


def wall_sites():
    return [complex(xpos,ypos) for xpos in [-40,40] for ypos in [-5,40]]


def vertical_holes(shape, centers, bottom, top, radius):
    return shape.cut(*[pin(center,bottom,top,radius) for center in centers])


def lightbox(add):
    depth = back.film_depth
    rear = depth - back.holder_thickness
    rail = back.rail_gap/2
    clamp = rear - 2
    rear_end = depth+8
    body = block(-83,83,depth,rear_end,-71,71).fuse(taper(rear_end,neck_y,(139,118),(92,92)))
    start = depth-1
    end = neck_y+1
    entry_radius = ray_radius(depth,travel)+1.0
    slope = (mount.throat/2-entry_radius)/(neck_y-depth)
    assert (mount.bolt_PCD-mount.insert_pilot-mount.throat)/2+slope*mount.insert_depth > 1
    assert mount.bolt_length-mount.flange_thickness-mount.strap < mount.insert_depth
    cone = cq.Solid.makeCone(entry_radius-slope,mount.throat/2+slope,end-start,(0,start,0),(0,1,0))
    start_dims = (back.frame_width+4,back.frame_height+4)
    aperture = taper(start,end,start_dims,(69,69)).intersect(cone)
    body = body.cut(aperture, block(back.rib_x-back.groove_width/2,back.rib_x+back.groove_width/2,
                                     depth-1,depth+back.groove_depth,-rail,rail))
    seal = block(-65.5,65.5,depth-1,depth+1.1,-53,53).cut(block(-63,63,depth-2,depth+2,-50.5,50.5))
    body = body.cut(seal, sleeve(neck_y-.8,neck_y+1,35.3,33.9))
    body = bolts(body,neck_y-mount.insert_depth,neck_y+1,mount.insert_pilot)
    for side in [-1,1]:
        zlow, zhigh = sorted((side*rail,side*71))
        body = body.fuse(block(-83,67,clamp,depth,zlow,zhigh))
    for xpos in [-55,55]:
        bridge = block(xpos-6,xpos+6,clamp-5,clamp,-70,70)
        for side in [-1,1]:
            zpos = side*(rail+71)/2
            body = body.cut(axial(xpos,zpos,clamp-1,clamp+5,2.1))
            bridge = bridge.cut(axial(xpos,zpos,clamp-6,clamp+1,1.7))
            pad_low,pad_high = sorted((side*39,side*56))
            add("B_pad_%d_%d"%(xpos,side),block(xpos-5,xpos+5,clamp,rear,pad_low,pad_high),BUY,"seal")
        add("B_clamp_%d"%xpos,bridge,PRINT,"rail")
    add("B_dark_chamber",body.clean(),PRINT,"body")
    dummy = block(back.holder_left,back.holder_left+back.holder_length,rear,depth,
                  -back.holder_width/2,back.holder_width/2)
    dummy = dummy.cut(block(-back.frame_width/2,back.frame_width/2,0,depth+1,
                            -back.frame_height/2,back.frame_height/2))
    add("B_Toyo_envelope",dummy,BUY,"film")


def front(add, ext):
    face = lens.register+ext
    plate = face-mount.plate
    front = flange_y+mount.flange_thickness
    flange = bolts(sleeve(flange_y,front,mount.flange_OD/2,mount.flange_ID/2),flange_y-1,front+1,mount.clearance_hole)
    add("A_M65_flange",flange,BUY,"metal")
    shoulder = front + mount.base_land_height
    base = sleeve(front,shoulder,mount.base_land_OD/2,mount.fixed_ID/2)
    barrel = sleeve(shoulder,front+mount.collapsed,mount.fixed_OD/2,mount.fixed_ID/2)
    cavity = axial(0,0,front+1,front+mount.collapsed+1,mount.moving_OD/2+.25)
    add("A_fixed_helicoid",base.fuse(barrel).cut(cavity).clean(),BUY,"lens")
    for index,(xpos,zpos) in enumerate(bolt_sites()):
        screw = axial(xpos,zpos,front-mount.bolt_length,front,2).fuse(axial(xpos,zpos,front,front+mount.head_height,mount.head_OD/2))
        add("A_bolt_%d"%index,screw,BUY,"hardware")
    add("A_translating_sleeve",sleeve(plate-16,plate,mount.moving_OD/2,mount.moving_ID/2),BUY,"sleeve")
    add("A_rear_cell",axial(0,0,face-lens.rear_projection,face-6,lens.rear_cell_diameter/2),BUY,"lens")
    add("A_shutter_stem",axial(0,0,face-6,face,16.25),BUY,"metal")
    add("A_shutter",axial(0,0,face,face+21,32),BUY,"sleeve")
    add("A_front_cell",axial(0,0,face+21,face+lens.front_projection,lens.front_diameter/2),BUY,"lens")
    left = drive.tab_x-drive.tab_width/2
    right = drive.tab_x+drive.tab_width/2
    board = axial(0,0,plate,face,35).fuse(block(left,right,plate,face,15,75))
    board = board.cut(axial(0,0,plate-1,face+1,mount.copal_bore/2))
    board = board.fuse(sleeve(plate-mount.skirt_height,plate,mount.moving_ID/2,mount.skirt_ID/2))
    nose = drive.input_y-drive.roller+ext
    runner = block(left,right,nose-4,plate,67,75).fuse(block(left,right,nose-4,nose,75,81.5))
    for xpos in [left+3.5,right-3.5]:
        board = board.cut(axial(xpos,71,plate-1,face+1,1.65))
        runner = runner.cut(axial(xpos,71,plate-9,plate+1,1.25))
    add("A_pickup_lensboard",board.clean(),METAL,"pickup")
    add("A_return_bar",runner.clean(),METAL,"pickup")


def bracket(add):
    metal = block(-46,46,neck_y,flange_y,-46,74).fuse(block(-46,46,-12,flange_y,74,74+mount.strap))
    metal = metal.cut(axial(0,0,neck_y-1,flange_y+1,33.25))
    metal = bolts(metal,neck_y-1,flange_y+1,mount.clearance_hole)
    slot = block(drive.tab_x-10,drive.tab_x+10,13,flange_y+1,62,80)
    metal = vertical_holes(metal.cut(slot),wall_sites(),72,77,1.7)
    add("C_saddle",metal.clean(),METAL,"metal")
    for side in [-1,1]:
        web = (cq.Workplane("YZ",origin=(side*45-mount.strap/2,0,0))
               .polyline([(neck_y,49),(neck_y,74),(neck_y-29,74)]).close().extrude(mount.strap).val())
        add("C_gusset_%d"%side,web,METAL,"metal")
