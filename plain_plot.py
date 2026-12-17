"""Draw the direct-contact comparison with Matplotlib. Not a manufacturing drawing."""
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon
import numpy as np

from plain_check import OUT, focus_limits, grid, longer, mirror, parameters, pickup, setup
from sheet_check import follower, fulcrum, inclination


paper = '#fcfbf7'
ink = '#173349'
teal = '#007569'
blue = '#3976a0'
bronze = '#e6a062'
muted = '#506577'


def coords(point):
    return point.real, point.imag


def disk(axis, point, radius, fill):
    axis.add_patch(Circle(coords(point), radius, facecolor=fill, edgecolor=ink, lw=1.05, zorder=2))


def plate(axis, points, fill):
    axis.add_patch(Polygon([coords(point) for point in points], facecolor=fill, edgecolor=ink, lw=1))


def beam(axis, start, end, radius, fill):
    normal = 1j*(end-start)/abs(end-start)
    plate(axis, [start+radius*normal,end+radius*normal,end-radius*normal,start-radius*normal], fill)


def tag(axis, point, at, description, align='center'):
    axis.annotate(description, coords(point), coords(at), ha=align, va='center', color=ink, fontsize=10,
                  arrowprops=dict(arrowstyle='-', color=muted, shrinkA=3, shrinkB=1, lw=1))


def schematic(axis, geometry):
    anchor, tip, angle, _, depth = geometry
    normal = np.exp(1j*angle)
    first = anchor+normal*(depth+1-6j)
    last = first-14j*normal
    axis.set(xlim=(-2,85), ylim=(-18,24), aspect='equal')
    axis.set_axis_off()
    beam(axis,anchor,pickup,2.30,blue)
    plate(axis,[anchor-2.3, first, last, last+4.6*normal, anchor-3.7], blue)
    axis.plot(*zip(coords(first),coords(last)),color=teal,linewidth=3)
    disk(axis,anchor,4.15,blue)
    disk(axis,anchor,2.95,'#ebc478')
    disk(axis,anchor,2,'#c5d2d6')
    disk(axis,pickup,3.15,blue)
    beam(axis,pickup+1j,pickup+11j,3.1,'#c5d2d6')
    disk(axis,pickup,1,paper)
    beam(axis,tip,mirror,2.75,bronze)
    disk(axis,mirror,4.35,bronze)
    disk(axis,mirror,2.95,'#ebc478')
    disk(axis,mirror,2,'#c5d2d6')
    disk(axis,tip,3.55,bronze)
    direction = (tip-mirror)/abs(tip-mirror)
    axis.plot(*zip(coords(tip+.8*direction),coords(tip-.8*direction)),lw=9,color=ink,solid_capstyle='round')
    disk(axis,tip,1,paper)
    tag(axis,tip,tip+7j,'Ø2 pin on mirror arm')
    tag(axis,first+(last-first)*.49,-2+7j,'Finished\nedge','left')
    tag(axis,(tip+mirror)/2,36+18j,'62 mm span')
    tag(axis,pickup,pickup+15+14j,'Pin under pushrod')
    tag(axis,anchor,anchor-9j,'Brass sleeve')
    tag(axis,(pickup+anchor)/2,32-12j,'Short arm')
    tag(axis,mirror,mirror-12j,'Mirror shaft')
    axis.annotate('',coords(pickup+1.6j),coords(pickup+6j),arrowprops=dict(arrowstyle='->',color=ink))


def plot():
    figure = Figure(figsize=(10,8.5),facecolor=paper)
    figure.text(.055,.942,'Fixed pins on a straight cut edge',fontsize=22,weight='bold',color=ink)
    figure.text(.056,.902,'62 mm trial at infinity   /   Top view, pins exposed   /   No rollers or separate track',
                fontsize=11,color=muted)
    schematic(figure.add_axes([.025,.519,.665,.36]),longer(62))
    detail = figure.add_axes([.703,.552,.268,.294])
    detail.set(xlim=(-7,10),ylim=(-8,8),aspect='equal')
    detail.set_axis_off()
    plate(detail,[-6-6j,-1-6j,-1+6j,-6+6j],blue)
    detail.plot([-1,-1],[-6,6],lw=3,color=teal)
    plate(detail,[-.95+3j,8+3j,8-3j,-.95-3j],bronze)
    detail.plot([0,1.5],[0,0],solid_capstyle='round',lw=20,color=ink)
    disk(detail,0j,1,paper)
    detail.annotate('',(7,0),(2.8,0),arrowprops=dict(arrowstyle='<->',color=ink,lw=1.6))
    tag(detail,0j,2+6.65j,'Pin touches the edge')
    tag(detail,5+.1j,4.1-5.7j,'Adjust along arm,\nthen lock')
    figure.text(.055,.477,'How much unevenness and play can the mechanism tolerate?',fontsize=14,weight='bold',color=ink)
    figure.text(.055,.443,'Combined displacement perpendicular to the edge, after calibration · µm',fontsize=10.5,color=muted)
    axis=figure.add_axes([.094,.159,.75,.245],facecolor=paper)
    axis.set(xlim=(0,14),ylim=(10,36),xticks=np.arange(0,15,2),yticks=[10,15,20,25,30,35])
    axis.spines[:].set_visible(False)
    axis.tick_params(colors=muted,length=0,pad=5)
    axis.grid(axis='y',lw=.65,color='#cbd5d8')
    axis.set_xlabel('Lens extension from infinity (mm)',labelpad=6,color=ink)
    curves=[(parameters(fulcrum,follower,inclination),blue,':','59.8 mm',3.6),
            (longer(62),teal,'-','62 mm',-.1),(longer(70),'#a34d20','--','70 mm',-1.2)]
    for geometry,color,style,name,offset in curves:
        calibration,_=setup(geometry,True)
        reserve=focus_limits(calibration,{})
        axis.plot(grid,reserve,style,lw=2.6,color=color)
        axis.annotate(name,(14,reserve[-1]),(14.35,reserve[-1]+offset),
                      color=color,weight='bold',va='center',arrowprops=dict(arrowstyle='-',color=color))
    figure.text(.055,.056,'Higher is better. At 62 mm the smallest allowance is 17.7 µm for the 50 µm f/4 film-blur target.',
                color=ink,fontsize=10.5)
    figure.text(.055,.029,'Planar simulation only. The clamp, spring and supports are omitted. The 59.8 mm pin can miss the pushrod.',
                color=muted,fontsize=10)
    figure.savefig(OUT/'checks'/'plain_drive.png',dpi=165)


if __name__=='__main__':
    plot()
