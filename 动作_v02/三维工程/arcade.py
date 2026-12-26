"""Street datum below the visible apartment row. Wet pavement, shutters, lobby lights and taxi bays.
Only tiny scale cues at the bottom of the wide view. None of this is a flat background.
"""
from joinery import *
import base
def street(p,film):
    r=random.Random(91517)
    b=Blocks();q=Strip()
    ground=-120.
    floor=ground+.273
    def low(x,y,z,w,d,h,material):
        b.add((x,y,ground+z),(w,d,h),material)
    # Road-edge paving follows the boulevard, below the kerb and above the asphalt.
    edge=67.142
    for k in range(65):
        low(edge+5.92,163.+k*3.84,.074,11.84,3.815,.375,p.wall[1 if k%3 else 5])
    # Edge of the vehicle lane. A dashed reflector and one inset crossing in the gap between two blocks.
    for k in range(32):
        low(53.94,161.1+k*8.02,.084,.173,3.76,.041,p.white)
        low(54.05,161.1+k*8.02,.114,.119,.19,.091,p.shade[1])
    for k in range(22):
        low(43.25+k*1.015,288.51,.091,.473,3.731,.051,p.white)
    for side in [-1,1]:
        low(54.+side*5.921,288.51-side*3.724,.082,10.96,.456,.063,p.white)
        for j in range(7):
            low(54.+side*12.61,285.7+j*.92,.917,.116,.117,1.34,p.zinc)
            low(54.+side*12.61,285.7+j*.92,1.46,.167,.178,.132,p.shade[1])
    # A recessed taxi entrance, a closed row of units, a service gallery and a pharmacy canopy.
    active=[(180.8,12.5,5.83,1,0),(232.44,22.81,5.2,0,2),(255.21,17.2,5.18,2,1),
            (331.14,16.295,5.89,1,1),(350.19,21.47,5.23,0,2),(389.5,26.51,4.01,2,0)]
    for index,(center,span,rise,mode,temp) in enumerate(active):
        depth=17.61 if index in (1,2,3,4) else 6.58
        line=68.91+(.88 if index>2 else 0.)+.81*mode
        side=Front(b,q,(line+.5*depth,center),3,depth,span)
        def slab(u,y,z,w,d,h,mat):side.box(u,y,ground+z,w,d,h,mat)
        slab(0.,-depth*.5,.38+rise*.46,span,depth,rise*.92,p.vista[mode])
        slab(0.,-depth*.5+.7,rise,span+.56,depth+1.57,.42,p.slate)
        slab(0.,-depth*.5+.67,rise+.217,span+.576,depth+1.56,.041,p.deck)
        slab(0.,1.552,rise+.074,span+.59,.119,.394,p.al)
        slab(0.,1.551,rise-.223,span+.59,.157,.123,p.zinc)
        n=round(span/2.781)
        width=span/n
        for k in range(n):
            u=-span*.5+width*(k+.5)
            tint=r.choice([3,4,4,5]) if not mode else r.choice([0,1,2,2,3]) if mode==1 else 0
            slab(u,.08,1.892,width-.22,.187,3.129,p.dark)
            side.plane(u,.211,ground+1.957,width-.264,2.86,p.room[tint],uv(r.choice([0,1,3,10,14]),r.random()<.5))
            side.plane(u,.279,ground+1.957,width-.264,2.87,p.glass[temp%2])
            slab(u-width*.46,.137,2.48,.194,.914,4.42,p.wall[(index+2)%6])
            slab(u,.314,2.77,width,.088,.118,p.zinc)
            if mode==2:
                for j in range(8):
                    slab(u,.376,1.313+.277*j,width-.24,.107,.229,p.al)
            if k%2==0:
                slab(u,1.321,.118+rise*.5,.248,.252,rise-.236,p.zinc)
                slab(u,1.324,rise-.38,.453,.434,.303,p.zinc)
            if mode==1:
                slab(u,.359,2.011,.108,.147,2.81,p.al)
            if k>0 and k<n-1 and mode!=2:
                slab(u,1.638,rise-.089,width+.016,.048,.071,p.luma[temp])
            if (k+index)%3==0:
                slab(u,1.141,rise-.277,1.48,.214,.111,p.luma[temp])
                source=side.pt(u,1.133,ground+rise-.408)
                target=side.pt(u,2.44,floor)
                l=light('13 / Vestibule',source,target,230. if mode==0 else 101. if mode==1 else 66.,
                     [(1.,.586,.28),(.608,.809,1.),(1.,.728,.5)][temp],2.498,rect=.54)
                l.visible_glossy=True
        for j in range(2):
            low(line+1.85+j*.86,center-span*.15,rise+.663,.755,1.49,.882,p.zinc)
            low(line+1.75+j*.86,center-span*.15,rise+1.113,.864,1.54,.131,p.al)
    # Street shelters and a pair of underlit panels. No readable text or figures in the frame.
    for i,y in enumerate([206.17,272.44,314.91]):
        length=r.uniform(5.1,8.6)
        low(68.547,y,3.071,2.61,length,.295,p.zinc)
        low(68.412,y,3.224,2.14,length*.81,.037,p.sealed[0])
        low(69.34,y,1.704,.121,length-.31,2.612,p.glass[1])
        for side in [-1,1]:
            low(68.547,y+side*(length*.5-.22),1.484,2.179,.142,2.97,p.zinc)
            low(68.647,y+side*length*.5,1.544,1.485,.014,1.853,p.shade[3+((i+1)%3)])
        low(68.65,y,.711,.696,length*.81,.162,p.rust)
        low(67.42,y,2.924,.118,length*.971,.096,p.luma[2 if i!=1 else 0])
        l=light('13 / Bus stand',(67.542,y,ground+2.84),(66.21,y,floor),116.,(.731,.813,1.),length,rect=.422)
        l.visible_glossy=True
    # The pools that reach the main visible section of road fade away into the city.
    for l in bpy.data.lights:
        if l.name.startswith('Road pool'):
            l.energy*=1.428
            l.shadow_soft_size=1.301
    for k in range(6,13):
        for side in [-1,1]:
            if k%2==0:continue
            y=16+k*30.6+(14.31 if side==1 else 0.)
            x=54.+side*(11.4-1.43)
            l=light('13 / Road spill',(x,y,ground+8.23),(x-side*1.1,y-.86,ground),251. if k!=9 else 172.,(1.,.543,.296),1.631,rect=.797)
            l.visible_glossy=True
    b.bake('13 / Covered taxi bays',None,.016);q.bake('13 / Glazing under the arcade')
    stamp('Canopies, road and glazed shelter',len(b.mat))
