"""Illustrate the two contact mechanisms at a common scale, with their force and angle sweeps."""
import json

from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon
import numpy as np

from accuracy import top_face
from angle_study import angle_deg, sweep, xy
from finder import swivel
from linkage import blade, rocker
from mechanism import drive, mirror, motion, pivot
from sheet_check import grid, pickup
from straight_loads import rolling, sliding
from straight_parts import Straight
from straight_track import folder, pad_width, pad_x, setup

paper = '#fcfbf7'
ink = '#173248'
muted = '#486174'
teal = '#00786c'
blue = '#305798'
gold = '#f1c16d'
bronze = '#c9773c'


def disk(axis,center,radius,fill):
    axis.add_patch(Circle(xy(center),radius,fc=fill,ec=ink,lw=1.2,zorder=5))


def shape(axis,body,fill,depth):
    points = top_face(body).outerWire().sample(.009)[0]
    path = [(point.x,point.y) for point in points]
    axis.add_patch(Polygon(path,fc=fill,ec=ink,lw=1.1,zorder=depth))


def note(axis,site,location,label):
    axis.annotate(label,xy(site),xy(location),ha='center',va='center',fontsize=10.4,color=ink,zorder=8,
                  arrowprops=dict(arrowstyle='-',color=muted,lw=1,shrinkB=4))


def draw(axis,trial=None):
    state = motion(0)
    origin = -13 if trial is None else 4
    axis.set(xlim=(origin,origin+96),ylim=(-21,26),aspect='equal')
    axis.axis('off')
    if trial is None:
        center = pivot
        roller = state.roller
        input_pin = state.pickup
        shape(axis,swivel(rocker(),pivot,state.phi),gold,2)
        shape(axis,swivel(blade(),mirror,0),bronze,3)
        for site in [roller,input_pin]:
            disk(axis,site,drive.roller,'#a9c1ce')
        note(axis,roller,1-13j,'Roller')
        note(axis,-5.5+6j,-2+14j,'Curved cam')
        note(axis,input_pin,47-13j,'Input roller')
        tab,width,nose = drive.tab_x,drive.tab_width,drive.roller
    else:
        center = trial.pivot
        roller = trial.geometry[1]
        input_pin = pickup
        shape(axis,trial.long['C_mirror_arm'][0],bronze,2)
        shape(axis,trial.short['C_rocker'][0],gold,3)
        note(axis,roller,28+23j,'Fixed pin')
        _,_,slope,_,level = trial.geometry
        rail = center+np.exp(1j*slope)*(level+1-1j*np.array([5.42,16.67]))
        axis.plot(rail.real,rail.imag,color=teal,lw=2.25,zorder=4)
        note(axis,23.6+8.4j,33+4.6j,'Edge')
        note(axis,input_pin,55-12j,'Input pin')
        tab,width,nose = pad_x,pad_width,1
    axis.add_patch(Polygon([(tab-width/2,nose),(tab+width/2,nose),(tab+width/2,19),
                            (tab-width/2,19)],facecolor='#cdd8df',edgecolor=muted,zorder=1))
    for site in [center,mirror]:
        disk(axis,site,2,'#617989')
        disk(axis,site,.83,paper)
    for site in [roller,input_pin]:
        disk(axis,site,1,paper)
    if trial is not None:
        note(axis,center,20-15j,'New pivot')
    else:
        note(axis,center,23+23j,'Pivot')
    note(axis,mirror,73-13j,'Mirror axis')


def grid_style(axis,limits,ticks):
    axis.set_facecolor(paper)
    axis.set(xlim=(0,14),ylim=limits,xticks=[0,3.5,7,10.5,14],xticklabels=['0  ∞','3.5','7','10.5','14'],yticks=ticks)
    axis.set_axisbelow(True)
    axis.grid(axis='y',color='#d0d9e1',lw=.8)
    axis.tick_params(length=0,pad=7,colors=muted,labelsize=10)
    axis.spines[:].set_visible(False)
    axis.set_xlabel('Lens extension  /  mm',fontsize=10,color=muted,labelpad=9)


def plot():
    trial = Straight()
    data = json.loads((folder/'comparison.json').read_text())
    load = json.loads((folder/'loads.json').read_text())
    figure = Figure(figsize=(13.3,8.7),facecolor=paper)
    def text(left,top,message,size=11,color=ink,weight='normal'):
        figure.text(left,top,message,fontsize=size,color=color,weight=weight,va='center')

    text(.045,.943,'Curved cam vs. straight cut edge',24,ink,'bold')
    text(.046,.896,'Same scale at infinity   /   gold = input arm    •    copper = mirror arm    •    spring and clamps hidden',12,muted)
    for index,assembly in enumerate((None,trial)):
        left = .045+index*.494
        name = 'Straight edge  /  fixed pins' if index else 'Original curved cam  /  rollers'
        text(left,.831,name,16,teal if index else blue,'bold')
        draw(figure.add_axes([left-.012,.491,.45,.292]),assembly)
        summary = data['selected'] if index else data['curve']
        effort = load['straight']['0.2'] if index else load['curved']
        text(left,.478,f"Peak angles   {summary['push_deg']:.1f}° / {summary['return_deg']:.1f}°       Peak push   {effort['peak_push_N']:.2f} N",12,ink,'bold')

    pressure = figure.add_axes([.074,.15,.390,.217])
    force = figure.add_axes([.565,.15,.390,.217])
    text(.045,.407,'Pressure angle  /  degrees',13,ink,'bold')
    text(.539,.407,'Rod force toward infinity  /  N',13,ink,'bold')
    grid_style(pressure,(0,65),[0,15,30,45,60])
    grid_style(force,(0,1.55),[0,.3,.6,.9,1.2,1.5])
    params,_ = setup(trial.geometry,True,pickup,pad_x,pad_width)
    state = sweep(tuple(column[-1:] for column in params),grid)
    curve = motion(grid)
    angle = angle_deg(curve.arm,abs(curve.roller-drive.roller*curve.normal-mirror))
    for color,forward,reverse in [(blue,angle,np.degrees(curve.pressure)),
                                  (teal,state['forward'][0],state['reverse'][0])]:
        pressure.plot(grid,forward,color=color,lw=2.4)
        pressure.plot(grid,reverse,color=color,lw=2.4,ls='--')
    lower,expected,upper = [sliding(state,trial.base,trial.hook,coeff)[0] for coeff in (.1,.2,.4)]
    force.fill_between(grid,lower,upper,color=teal,alpha=.12,lw=0)
    force.plot(grid,rolling(curve)[0],color=blue,lw=2.5)
    force.plot(grid,expected,color=teal,lw=2.5)
    text(.047,.039,'Solid: rod pushes    /    Dashed: spring returns',10.5,muted)
    text(.538,.039,'Pins: μ 0.20, shaded 0.10–0.40. Model, not bench data.',10.5,muted)
    figure.savefig(folder/'comparison.png',dpi=160)


if __name__=='__main__':
    plot()
