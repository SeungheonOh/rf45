import math
import cadquery as cq
import fasteners as stock
import heatsets as heat
from body import PRINT, BUY, METAL, CUT, block, pin, ring, axial, cross, rounded, wall_sites, vertical_holes, bevel
from mechanism import cassette, drive, rf, pivot, mirror, mirror_top, eye_plane, aux_start, cube_x, cube_y, cube_z, fits
from cassette import supports
from pins import pins

axis = rf.axis_z
left = -mirror.real
right = mirror.real
beam = mirror.imag
mirror_bay_half_width = 13.5
mirror_bay_front = beam+13
relay_radius = 6.5
window_reach = relay_radius+.5
rear_clear = rf.rear+2*rf.lap_wall+rf.lap_gap+.05
front_clear = rf.front-2*rf.lap_wall-rf.lap_gap-.05
split_level = axis-rf.lap_height
eye_mouth_radius = 8.9
eye_recess_radius = 12.45
eye_recess_depth = .15
main_front = beam+rf.main_front
main_radius = rf.main_OD/2+rf.main_radial_clearance
eye_rim = eye_plane-rf.eye_thickness+rf.eye_sag
aux_end = aux_start+rf.aux_thickness
plate_y = rf.front-rf.retainer_thickness
retainer_sites = [(left+side*rf.retainer_pitch/2,axis+level*rf.retainer_pitch/2)
                  for side in [-1,1] for level in [-1,1]]
bay = [-27.5-8j,3-8j,32-1j,53-1j,61-10j,85-10j,85+12j,70+18.4j,-27.5+18.4j]
cover_right = 91.80
fasteners = [complex(xpos,ypos) for xpos in (-42,89) for ypos in (-6.5,6.5)]
clamps = [left-13-10.2j,left+13-10.2j,-32-10.5j,52+14.6j,89.30+15.25j]


def swivel(shape, center, radians):
    return shape.rotate((0,0,0),(0,0,1),math.degrees(radians)).translate((center.real,center.imag,0))


def planar(points, low, high):
    return (cq.Workplane("XY",origin=(0,0,low)).polyline([(float(item.real),float(item.imag))
            for item in points]).close().extrude(high-low).val())


def skin(bottom,top,extra=0):
    return rounded(block(-47-extra,cover_right+extra,rf.rear+1.4-extra,rf.front-1.5+extra,bottom,top),"|Z",3+extra)


def dowel(add, name, center,stock=pins):
    spec = stock[name]
    shape = pin(center,*spec.ends(),spec.reference_od/2)
    add(name,bevel(shape,"%Circle",.30),BUY,"hardware")


def service_cover(*,pilots=False,laser=False):
    from cassette import journal_holes, posts
    from direct import stop_slot
    sites,studs = fasteners,clamps
    access = skin(70.5,70.5+cassette.cover_thickness).cut(stop_slot())
    access = journal_holes(access,70.5,70.5+cassette.cover_thickness,laser)
    access = vertical_holes(access,posts,70,73,1.12)
    access = vertical_holes(access,sites,69,74,1.12)
    tapped = wall_sites()[2:]
    access = vertical_holes(access,[site for site in wall_sites() if site not in tapped],69,74,1.35)
    access = vertical_holes(access,studs,69,74,1.15)
    if laser:
        return access
    access = vertical_holes(access,tapped,70,73,1.025 if pilots else 1.25)
    for center in sites+studs[2:]+posts:
        access = access.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    return access


def platforms(add):
    sites,studs = fasteners,clamps
    tapped = wall_sites()[2:]
    supports(add)
    add("C_flush_service_cover",service_cover(),METAL,"body")
    for label,pattern,length,base in [("cover",sites,5,72.5),("clamp",studs,25,axis)]:
        for index,site in enumerate(pattern):
            insert = heat.installed(heat.kit.M2,heat.vertical(site,base),heat.below)
            add(f"C_{label}_insert_{index}",insert,BUY,"brass")
            screw = stock.countersunk(2,length,2.1)
            add(f"C_{label}_screw_{index}",screw.translate((site.real,site.imag,70.5)),BUY,"hardware")
    for index,site in enumerate(wall_sites()):
        if site not in tapped:
            base = 70.5 if site.real < -47 else 72.5
            insert = heat.installed(heat.kit.M25,heat.vertical(site,base),heat.below)
            add(f"C_fork_insert_{index}",insert,BUY,"brass")
        screw = stock.countersunk(2.5,6 if site.real < -47 or site in tapped else 8,2.55)
        add(f"C_fork_screw_{index}",screw.translate((site.real,site.imag,69)),BUY,"metal")


def main_taper(radius):
    return rf.main_cone_y+rf.main_cone_slope*(radius-rf.main_cone_reference_radius)


def main_join(relief):
    rise = main_taper(0)-rf.main_seat_center-relief
    factor = 1+rf.main_cone_slope**2
    return (math.sqrt(factor*rf.main_seat_R**2-rise**2)-rise*rf.main_cone_slope)/factor


def main_profile(pocket):
    relief = 0 if pocket else rf.main_relief

    def sphere(radius):
        return rf.main_seat_center+relief+math.sqrt(rf.main_seat_R**2-radius**2)

    origin = (left,beam,axis)
    join = main_join(relief)
    land = rf.main_seat_land
    end = rf.front+1 if pocket else rf.main_front
    outside = main_radius if pocket else rf.main_OD/2
    start = math.sqrt(rf.main_seat_R**2-(land-rf.main_seat_center)**2) if pocket else 0
    assert start<join<outside and main_taper(outside)<end
    assert abs(sphere(join)-main_taper(join))<1e-8
    mid = (start+join)/2
    path = cq.Workplane("XY",origin=origin).moveTo(0,sphere(start))
    if pocket:
        path = path.lineTo(start,land)
    path = path.threePointArc((mid,sphere(mid)),(join,sphere(join)))
    return (path.lineTo(outside,main_taper(outside)).lineTo(outside,end).lineTo(0,end)
            .close().revolve(360,(0,0),(0,1)).val())


def faceplate(add):
    plate = block(-96,left+20.9,plate_y,rf.front,70.5,110.5)
    plate = rounded(plate,"|Y and <X",rf.case_radius)
    plate = plate.cut(axial(left,axis,plate_y-1,rf.front+1,16.4))
    for index,(xpos,zpos) in enumerate(retainer_sites):
        recess = cq.Solid.makeCone(1.1,2.15,1.05,(xpos,rf.front-1.05,zpos),(0,1,0))
        plate = plate.cut(axial(xpos,zpos,plate_y-1,rf.front+1,1.1),recess)
        foot = (xpos,plate_y,zpos)
        insert = heat.installed(heat.kit.M2,foot,heat.front)
        add(f"C_bezel_insert_{index}",insert,BUY,"brass")
        screw = stock.along_y(stock.countersunk(2,4,2.15),xpos,rf.front,zpos,-1)
        add(f"C_bezel_screw_{index}",screw,BUY,"sleeve")
    add("C_bezel",plate,METAL,"brass")
    seal = axial(left,axis,main_front,plate_y,rf.gasket_OD/2)
    seal = seal.cut(axial(left,axis,main_front-1,plate_y+1,rf.gasket_ID/2))
    add("C_main_gasket",seal,CUT,"seal")


def pcx():
    radius = rf.eye_OD/2
    curvature = (radius**2+rf.eye_sag**2)/(2*rf.eye_sag)
    center = curvature-rf.eye_thickness
    mid = center-math.sqrt(curvature**2-(radius/2)**2)
    return (cq.Workplane("XY",origin=(left,eye_plane,axis)).moveTo(0,-rf.eye_thickness)
            .threePointArc((radius/2,mid),(radius,rf.eye_sag-rf.eye_thickness))
            .lineTo(radius,0).lineTo(0,0).close().revolve(360,(0,0),(0,1)).val())


def patch_window():
    opening = block(right-mirror_bay_half_width,right+window_reach,mirror_bay_front-.5,rf.front+1,
                    axis-window_reach,axis+window_reach)
    return rounded(opening,"|Y",rf.window_radius)


def finder_blank():
    case = block(-96,96,rf.rear,rf.front,70.5,110.5)
    case = rounded(case,"|Y",rf.case_radius)
    return rounded(case,">Y or <Y",rf.edge_radius)


def split_shell(body):
    end_wall = left-main_radius+96
    end_gap = .20
    assert end_wall>=2+end_gap
    def skirt(gap):
        side = -96+(end_wall-end_gap)/2+(end_gap if gap else 0)
        far = 96-rf.lap_wall-gap
        rear = rf.rear+rf.lap_wall+gap
        nose = rf.front-rf.lap_wall-gap
        shoulder = left+21.15-gap
        profile = [(side,rear-.3),(-57-gap,rear-.3),(-57-gap,rear),(far,rear),
                   (far,nose),(shoulder,nose),(shoulder,21),(side,21)]
        inset = cq.Workplane("XY",origin=(0,0,65)).polyline(profile).close().extrude(axis+1-65).val()
        return block(-97,97,-16,21,split_level,axis).cut(inset)
    lower = body.intersect(block(-97,97,-16,21,65,axis)).cut(skirt(rf.lap_gap))
    upper = body.intersect(block(-97,97,-16,21,axis,112).fuse(skirt(0)))
    return lower.clean(),upper.clean()


def housing(pickup_slot=None):
    from linkage import cavity
    body = finder_blank().cut(skin(69,72.5,.12),pin(mirror,77,83,3.5+fits.pocket_relief))
    body = cavity(body,pickup_slot)
    sites,studs = fasteners,clamps
    for site in wall_sites():
        if site in wall_sites()[2:]:
            continue
        base = 70.5 if site.real < -47 else 72.5
        body = body.cut(heat.pilot(heat.kit.M25,heat.vertical(site,base),heat.below))
    body = body.cut(*[heat.pilot(heat.kit.M2,heat.vertical(site,72.5),heat.below) for site in sites])
    body = vertical_holes(body,studs,64,axis,1.15)
    body = body.cut(*[heat.pilot(heat.kit.M2,heat.vertical(site,axis),heat.below,heat.clamp_depth) for site in studs])
    for center in studs[:2]:
        body = body.cut(cq.Solid.makeCone(2.1,1.1,1,(center.real,center.imag,70.5)))
    body = body.cut(block(left-cube_x/2-.05,left+cube_x/2+.05,eye_plane,beam+cube_y/2+.25,
                          axis-cube_z/2-.1,axis+cube_z/2+.1))
    body = body.cut(axial(left,axis,-17,eye_rim,8.75),
                    axial(left,axis,eye_rim-.2,eye_plane,rf.eye_OD/2+.2))
    throat = block(left-cube_x/2-.05,left+cube_x/2+.05,beam+cube_y/2,
                   beam+rf.main_seat_land+.1,axis-cube_z/2-.1,axis+cube_z/2+.1)
    body = body.cut(throat,main_profile(True),block(-97,left+21.15,plate_y,rf.front+1,69,112))
    for xpos,zpos in retainer_sites:
        body = body.cut(heat.pilot(heat.kit.M2,(xpos,plate_y,zpos),heat.front))
    body = body.cut(cross(beam,axis,left+7,aux_end,rf.aux_OD/2+.2),
                    cross(beam,axis,aux_end-.1,left+29,6),cross(beam,axis,left+29,right-10,relay_radius))
    mirror_space = block(right-mirror_bay_half_width,right+mirror_bay_half_width,
                         rear_clear,mirror_bay_front,81.3,mirror_top+.50)
    corner = max((edge for edge in mirror_space.Edges() if edge.BoundingBox().zlen>1),
                 key=lambda edge:edge.Center().x+edge.Center().y)
    body = body.cut(mirror_space.fillet(2.5,[corner]),patch_window(),
                    axial(left,axis,rf.rear-1,rf.rear+eye_recess_depth,eye_recess_radius),
                    axial(left,axis,rf.rear-1,rf.rear+1.4,eye_mouth_radius))
    return body.clean()


def optics(add,pickup_slot=None):
    splitter = block(left-cube_x/2,left+cube_x/2,beam-cube_y/2,beam+cube_y/2,axis-cube_z/2,axis+cube_z/2)
    add("C_cube",splitter,BUY,"glass")
    add("C_L6008_blank",main_profile(False),BUY,"glass")
    add("C_L11191_blank",pcx(),BUY,"glass")
    add("C_NMN_blank",cross(beam,axis,aux_start,aux_end,rf.aux_OD/2),BUY,"glass")
    faceplate(add)
    body = housing(pickup_slot)
    for label,half in zip(("lower","upper"),split_shell(body)):
        add("C_shell_"+label,half,PRINT,"body")
    start = left+cube_x/2
    shim = cross(beam,axis,start,aux_start,6.5).cut(cross(beam,axis,start-1,aux_start+1,5.7))
    add("C_aux_shim_low",shim,CUT,"seal")
