"""Plan view and pressure / return curves for the sliding-pin trials."""
import json

from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon
import numpy as np

from angle_study import (directory, end, face_stations, factors, forces, grid, longer, mirror, mirror_pin,
                         pad_width, pad_x, pickup, setup, spring_action, swap_state, sweep, travel, xy)
from sheet_check import cam_hook, fixed_eye

paper = '#faf9f5'
ink = '#142e41'
grey = '#506878'
blue = '#235c89'
teal = '#007968'
copper = '#b45829'
gold = '#e9b751'
red = '#ad4238'


def line(axis,points,color,weight,**kwargs):
    axis.plot(*zip(*map(xy,points)),color=color,lw=weight,solid_capstyle='round',**kwargs)


def disk(axis,position,size,fill):
    axis.add_patch(Circle(xy(position),size,facecolor=fill,edgecolor=ink,lw=1.1,zorder=5))


def label(axis,site,location,title):
    axis.annotate(title,xy(site),xy(location),color=ink,fontsize=10,ha='center',va='center',
                  arrowprops=dict(arrowstyle='-',color=grey,shrinkA=3,shrinkB=5),zorder=7)


def layout(axis,trial,swap,base,hook):
    axis.set(xlim=(10,84),ylim=(-17,25),aspect='equal')
    axis.axis('off')
    center = complex(*trial['pivot'])
    tip = complex(*trial['pin'])
    drive = complex(*trial['pickup'])
    direction = np.exp(1j*trial['normal_rad' if swap else 'slope_rad'])
    contact = tip-direction if swap else tip+direction
    if swap:
        vector = [*trial['pivot'],*trial['pickup'],*trial['pin'],trial['normal_rad']]
        state = swap_state(vector,grid)
        trace = mirror+(state['contact']-mirror)*np.exp(-1j*state['turn'])
        projected = ((trace-contact).conj()*(-1j*direction)).real
        first = contact-1j*direction*(min(projected)-2)
        last = contact-1j*direction*(max(projected)+1.5)
        line(axis,[tip,center,drive],gold,16)
        line(axis,[contact-3*direction,mirror],copper,17)
        corners = [first,last,last-5*direction,first-5*direction]
        axis.add_patch(Polygon(list(map(xy,corners)),color=copper,zorder=3))
        label(axis,contact,23+22j,'Pin on short arm')
        label(axis,center,21+1j,'Short pivot')
        label(axis,drive,48-13j,'Input pin')
    else:
        first,last = [center+(trial['edge_normal_offset_mm']-1j*station)*direction
                      for station in face_stations]
        corners = [center,first,last,last+4.6*direction,center-3.1]
        axis.add_patch(Polygon(list(map(xy,corners)),color=gold))
        line(axis,[center,34.5,40,44.6-1.7j,drive],gold,15)
        line(axis,[tip,mirror],copper,18)
        label(axis,contact,24+22j,'Pin on mirror arm')
        label(axis,center,23-13j,'Short pivot')
        label(axis,drive,51-14j,'Input pin')
    line(axis,[first,last],teal,3.5,zorder=4)
    line(axis,[pad_x+1j*(drive.imag+1),pad_x+22j],'#97a7b1',17,zorder=1)
    line(axis,[pad_x-pad_width/2+1j*(drive.imag+1),pad_x+pad_width/2+1j*(drive.imag+1)],ink,2)
    line(axis,[mirror,hook],copper,14)
    line(axis,[base,hook],grey,2.8,ls='--')
    for site in [center,mirror]:
        disk(axis,site,2.85,ink)
        disk(axis,site,1.9,paper)
    for site in [tip,drive]:
        disk(axis,site,1.08,paper)
    for site in [base,hook]:
        disk(axis,site,.95,grey)
    axis.text(49,20,'Rod',color=grey,fontsize=10,va='center')
    label(axis,mirror,75-8j,'Mirror pivot')
    label(axis,.25*base+.75*hook,66+20j,'Return spring')


def chart(axis,limit,ticks):
    axis.set_facecolor(paper)
    axis.spines[:].set_visible(False)
    axis.set(xlim=(0,end),ylim=limit,xticks=[0,3.5,7,10.5,14],
             xticklabels=['0  ∞','3.5','7','10.5','14'],yticks=ticks)
    axis.tick_params(colors=grey,labelsize=9,length=0,pad=7)
    axis.set_xlabel('Lens extension  /  mm',color=grey,fontsize=10,labelpad=10)
    axis.grid(axis='y',color='#d9e0df',linewidth=.9)
    axis.axvspan(travel,end,color='#e0e4e4',lw=0)
    axis.set_axisbelow(True)


def plot():
    data = json.loads((directory/'motion.json').read_text())
    fixed,moving = complex(*data['fixed_post']),complex(*data['moving_post'])
    figure = Figure(figsize=(13.2,8.6),facecolor=paper)
    def text(horizontal,vertical,title,color=ink,size=12,weight='normal'):
        figure.text(horizontal,vertical,title,color=color,fontsize=size,weight=weight,va='center')

    text(.046,.944,'Straight edge or pin on the mirror arm?',size=23,weight='bold')
    text(.047,.899,'Plan view at infinity   /   gold = short arm      copper = mirror arm      teal = sliding edge      dashed = spring',grey,12)
    for left,swap in [(.047,False),(.536,True)]:
        trial = data['swapped'] if swap else data
        title = 'B    Pin on short arm' if swap else 'A    Pin on mirror arm'
        text(left,.829,title,ink,15,'bold')
        text(left,.791,f"Peak nominal f/4 blur   {trial['peak_nominal_blur_um']:.1f} µm",red if swap else teal,11,'bold')
        layout(figure.add_axes([left-.012,.48,.447,.298]),trial,swap,fixed,moving)

    text(.047,.451,'A    Pressure angle  /  degrees',size=14,weight='bold')
    text(.536,.451,'A    Spring return at the rod  /  N',size=14,weight='bold')
    angles = figure.add_axes([.075,.16,.388,.235])
    load = figure.add_axes([.566,.16,.388,.235])
    chart(angles,(0,70),[0,20,40,60])
    chart(load,(-.023,.405),[0,.1,.2,.3,.4])
    extension = np.linspace(0,end,1450)
    params,_ = setup(mirror_pin(),True,pickup,pad_x,pad_width)
    previous,_ = setup(longer(62),True)
    direct = sweep(tuple(item[-1:] for item in params),extension)
    old = sweep(tuple(item[-1:] for item in previous),extension)
    for state,key,color,title,style in [(old,'forward',grey,'Old push','--'),
                                         (direct,'forward',blue,'Push','-'),(direct,'reverse',copper,'Return','-')]:
        angles.plot(extension,state[key][0],lw=2.6,color=color,ls=style,label=title)
    angles.legend(loc='lower left',ncol=3,frameon=False,labelcolor='linecolor',fontsize=9)
    load.axhline(0,color=ink,lw=1)
    for base,hook,coeff,color,title in [(fixed,moving,.2,teal,'New · μ 0.2'),(fixed,moving,.4,blue,'New · μ 0.4'),
                                       (mirror+fixed_eye,mirror+cam_hook,.4,red,'Old posts · μ 0.4')]:
        action = spring_action(direct['turn'],base,hook)
        _,force = forces(action,factors(direct,coeff,1),1)
        load.plot(extension,force[0],lw=2.5,ls='--' if color==red else '-',color=color,label=title)
    load.legend(loc='upper right',frameon=False,labelcolor='linecolor',fontsize=9)
    text(.047,.047,'Nominal geometry, simulated friction. Below zero = possible sticking. Shaded end = detached park. Not production CAD.',grey,10.5)
    figure.savefig(directory/'comparison.png',dpi=160)


if __name__=='__main__':
    plot()
