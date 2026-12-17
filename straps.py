"""Neutral-surface preform and fixture stations for the hand-twisted pair."""
import math
import cadquery as cq
import numpy as np
from scipy.integrate import cumulative_trapezoid

from body import grip, grip_path, twist_section, strap_roots, pin, layout
from mechanism import csv_file


def preform():
    start,end = grip_path()
    width = grip.strap_width/2
    gauge = grip.arm_thickness
    stations = [twist_section(start,end,index/3200) for index in range(3201)]
    centers,tangents,across = [np.array([row[index].toTuple() for row in stations]) for index in range(3)]
    distance = np.linalg.norm(np.gradient(centers,axis=0),axis=1)
    turn = np.sum(across*np.gradient(tangents,axis=0),axis=1)
    angle = cumulative_trapezoid(turn,initial=0)
    length = cumulative_trapezoid(distance,initial=0)
    unit = np.exp(1j*angle)
    track = complex(start.x,start.z)+cumulative_trapezoid(unit*distance,initial=0)
    side = 1j*unit*width
    upper,lower = track+side,track-side
    strains = []
    for offset in [-width,width]:
        formed = np.linalg.norm(np.gradient(centers+offset*across,axis=0),axis=1)
        flat = distance-offset*turn
        assert min(flat)>0
        strains.append(np.max(abs(formed/flat-1)))
    def pair(value):
        return float(value.real),float(value.imag)
    def terminal(along,lateral):
        return pair(track[-1]+unit[-1]*complex(along,lateral))
    reach = grip.center_x-end.x
    shift = end.y-layout.forming_axis
    span = (cq.Workplane("XY").moveTo(*pair(lower[0]))
            .spline([pair(value) for value in lower[25::25]],includeCurrent=True)
            .bezier([terminal(7,-width),terminal(reach-7,shift-width),
                     terminal(reach,shift-width)],includeCurrent=True)
            .threePointArc(terminal(reach+width,shift),terminal(reach,shift+width))
            .bezier([terminal(reach-7,shift+width),terminal(7,width),terminal(0,width)],includeCurrent=True)
            .spline([pair(value) for value in upper[-26::-25]],includeCurrent=True)
            .close().extrude(gauge).val())
    bore = complex(*terminal(reach,shift))
    span = span.cut(pin(bore,-1,gauge+1,3.3))
    blanks = {}
    for name,root in strap_roots(0).items():
        stock = root.rotate((0,0,0),(1,0,0),-90)
        flat = stock.fuse(span if name=="upper" else span.mirror("XZ")).clean()
        assert flat.isValid() and len(flat.Solids())==1
        assert len(cq.Workplane(obj=flat).faces(">Z").val().innerWires())==3
        blanks[f"D_{name}_arm"] = flat
    csv_file("order/grip_stations.csv","s_mm flat_x flat_z upper_x upper_y upper_z width_x width_y width_z",
             ([length[index],*pair(track[index]),centers[index,0],2*start.y-centers[index,1],
               centers[index,2],across[index,0],-across[index,1],across[index,2]]
              for index in range(0,len(stations),200)))
    return blanks,{"neutral_length_mm":length[-1],"flat_tip_bore_mm":pair(bore),
                 "peak_edge_strain_percent":100*max(strains),
                 "min_developed_radius_mm":float(np.min(distance/np.maximum(abs(turn),1e-12))),
                 "installed_bore_xyz_mm":[grip.center_x,layout.grip_axis,grip.length/2],
                 "flat_tip_deg":math.degrees(angle[-1])}
