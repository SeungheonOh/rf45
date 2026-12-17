"""Check the clean L rocker in its own partial finder. The production assemblies stay unchanged."""
import json
import numpy as np

from angle_parts import (Trial, blade_parts, clearance, high, low, pickup_strip, preview,
                         shell_section, stop_range, supports)
from angle_study import end
from body import block, pin
from build import assembly
from linkage import tangent_link
from mechanism import drive, travel
from sheet_check import phase, position
from straight_track import (cross, face_limits, folder, offset, pad_width, pad_x, pickup,
                            setup, solve, web)

outline = [(-28,0),(-11,-2),(16,-12.6),(79,-12.6),(85,-3),(85,10.5),
           (63,10.5),(47,1.65),(13,1.65),(13,18.25),(-17,18.25),(-28,8.8)]
pad_radius = 2.7


def opening():
    return block(pad_x-pad_width/2-.6,pad_x+pad_width/2+.6,-2.45,21,69,73.5)


def rocker(axis,slope,level):
    normal = np.exp(1j*slope)
    direction = (pickup-axis)/abs(pickup-axis)
    start = axis+1j*offset*direction
    corner = pickup+1j*offset*direction
    contact_half = 2.3
    foot = axis+(level+1+contact_half)*normal
    run = cross(direction,start-foot)/cross(direction,-1j*normal)
    node = foot-1j*normal*run
    assert run<face_limits[0]
    head = foot-1j*normal*face_limits[1]
    link = tangent_link(start,web/2,corner,web/2,low,high)
    edge = tangent_link(node,contact_half,head,contact_half,low,high)
    hub = tangent_link(axis,4.15,node,contact_half,low,high)
    blank = link.fuse(edge,hub,pin(pickup,low,high,pad_radius)).clean()
    upright = [item for item in blank.Edges() if item.BoundingBox().zlen>high-low-.01]
    roots = []
    for item in upright:
        center = complex(item.Center().x,item.Center().y)
        on_web = abs(abs(cross(center-start,direction))-web/2)<1e-6
        hub_joint = abs(center-axis)<abs(node-axis) and abs(cross(center-node,-1j*normal)+contact_half)<1e-6
        if on_web or hub_joint:
            roots.append(item)
    assert len(roots)==5
    blank = blank.fillet(2,roots)
    return blank.cut(pin(axis,72,77,drive.shaft/2),pin(pickup,72,77,1))


class Straight(Trial):
    def __init__(self):
        data = json.loads((folder/'comparison.json').read_text())
        choice = data['selected']
        self.geometry = solve(choice['push_deg'],choice['return_deg'])
        self.pivot,tip,slope,self.reach,level = self.geometry
        np.testing.assert_allclose([self.pivot,tip],[complex(*choice['pivot']),complex(*choice['pin'])])
        self.base = complex(*data['fixed_post'])
        self.hook = complex(*data['moving_post'])
        self.stop_normal = 1j*np.exp(1j*np.arcsin((end-self.pivot.imag)/self.reach))
        self.limit = self.pivot+self.stop_normal*(offset+web/2+1-.59j*self.reach)
        self.static = supports(self.base,self.pivot,outline,opening,self.limit,self.stop_normal)
        self.long = blade_parts(self.hook,tip)
        self.short = dict(C_rocker=(rocker(self.pivot,slope,level),'arm'),
                          C_input_pin=(pin(pickup,70.85,76.85,1),'hardware'),
                          C_rocker_shaft=(pin(self.pivot,70.95,80.95,2),'hardware'))
        self.strip = pickup_strip(pickup,pad_x,pad_width)

    def rotation(self,extension):
        return phase(self.pivot,self.reach,extension),position(*self.geometry,extension)

    def check_stop(self):
        params,_ = setup(self.geometry,True,pickup,pad_x,pad_width)
        pivots,_,slopes,lengths,_,shifts,_ = params
        base_angle = np.angle(pickup-self.pivot)-self.geometry[2]+slopes
        def line(extension):
            return np.exp(1j*(base_angle+phase(pivots,lengths,extension+shifts)))
        limit = self.limit-pivots
        parked = line(end)
        close = line(travel)
        gaps = []
        shifts_needed = []
        for error in (-.2,0,.2):
            gap = offset+web/2+1+error
            shift = (gap-cross(parked,limit))/cross(parked,self.stop_normal)
            shifts_needed.append(shift)
            gaps.append(cross(close,limit+shift*self.stop_normal)-gap)
        assert np.max(np.abs(shifts_needed))<stop_range and np.min(gaps)>0
        return dict(adjustment_mm=[np.min(shifts_needed),np.max(shifts_needed)],
                    adjusted_full_focus_gap_mm=np.min(gaps))


def main():
    trial = Straight()
    shell = shell_section(outline,opening,18.45)
    parts = trial.pose(0)
    parts['C_section'] = shell,'study','body'
    assembly(parts,'checks/straight_track/straight_trial')
    preview(trial,folder)
    result = clearance(trial,shell)
    (folder/'clearance.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main()
