"""Urban scale cues, damp roof metals, utility masts, ducts, vent grills and passing street illumination."""
from joinery import *
def traffic(s):
    # A practical beam parented to each car passing under the observer. Other lanes stay in the distance.
    total=0
    for o in list(s.objects):
        if not o.name.startswith('Traffic / lane '):continue
        side=-1 if '0.' in o.name else 1
        verts=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',verts.ravel())
        blocks=verts.reshape(-1,8,3).mean(axis=1)
        lane=int(o.name.split('.')[-1])
        for i,(x,y,z) in enumerate(blocks[::7]):
            if abs(z+119.356)>.1:raise ValueError(o.name)
            if not (-93. if side>0 else 197.)<y<(418. if side>0 else 467.):continue
            if lane==2 and i%2:continue
            pos=(x,y+side*2.46,-119.18)
            l=light('12 / Displaced headlamp',pos,(x,y+side*10.52,-120.41),[44.,77.,52.,94.][(lane+i)%4],(.731,.816,1.),.31,'SPOT')
            l.data.shadow_soft_size=.287;l.data.spot_blend=.83;l.data.spot_size=1.122
            l.parent=o;l.visible_glossy=True;total+=1
            l=light('12 / Tail bleed',(x,y-side*2.71,-119.484),None,2.15,(1.,.038,.003),.374,'POINT',shadow=False)
            l.parent=o;l.visible_glossy=True
    stamp('Practical headlamp pairs',total)
    for l in bpy.data.lights:
        if l.name.startswith('Road pool'):l.energy*=1.628
def hawser(p,r,b,c,w,d,z,lod):
    """Steel corner plant, rain cap hoods and access ladders on a subset of roof spaces."""
    x,y=c
    if w<23. or d<21.:return
    u=x+.318*w;v=y+.321*d
    if r.random()<.37:
        height=r.uniform(4.3,10.46)
        for i in (-1.,1.):
            for h in (-1.,1.):
                b.add((u+.734*i,v+.664*h,z+.482*height),(.142,.156,height),p.zinc)
        for m in range(2):
            h=z+height*(.51+.258*m)
            b.add((u,v,h),(1.832,1.828,.164),p.al)
            for dx in (-.992,.992):b.add((u+dx,v,h-.393),(.232,.617,1.184),p.white)
        b.add((u,v,z+height+.331),(.132,.122,3.236),p.zinc)
    else:
        for k in range(3):
            cx=u-2.07*k
            h=r.uniform(1.46,3.63)
            b.add((cx,v,z+h*.5),(1.448,1.763,h),p.zinc)
            b.add((cx,v,z+h),(1.64,1.934,.117),p.al)
            if lod:
                b.add((cx,v-.905,z+h*.418),(1.35,.139,.643),p.dark)
                for j in range(3):b.add((cx,v-1.01,z+h*.418-.25+j*.246),(1.346,.138,.093),p.al)
    u=x-w*.423;v=y-.123*d
    box=b.add
    if r.random()<.584:
        for i in range(2):
            z1=z+.753+i*.61
            box((u+i*1.241,v,z1),(.931,.876,1.3+i*1.272),p.zinc)
            box((u+i*1.241,v+4.012,z1*2-z-.271),(.932,7.14,.711),p.zinc)
            box((u+i*1.241,v+7.344,z1),(.96,.877,1.3+i*1.272),p.al)
            if lod:
                for k in range(5):box((u+i*1.241,v+1.636+k*1.168,z1*2-z-.271),(.997,.069,.761),p.al)
    if lod>=2:
        # Roof hatches and the warning cage at the back of the stair.
        u=x+.192*w;v=y-.293*d
        for j in range(2):
            box((u+2.221*j,v,z+.292),(1.965,3.265,.579),p.zinc)
            box((u+2.221*j,v,z+.604),(2.136,3.406,.112),p.al)
            box((u+2.221*j,v,z+.661),(1.896,2.962,.114),p.sealed[0])
            box((u+2.221*j,v,z+.742),(1.893,.181,.13),p.zinc)
def recent(p,b,q,r,w,d,top,kind,lod,seed):
    hawser(p,r,b,(0,0),w,d,top,lod)
    if lod<1:return
    # Collective service risers on perpendicular walls.
    for side in [0,1,3]:
        s=Front(b,q,(0.,0.),side,w,d)
        a=1 if seed%3 else -1
        u=(.5*s.size-1.33)*a
        box=s.box
        if kind in [1,2,4]:
            for k in range(2):
                box(u-k*a*.35,.48,(top-120.)*.5,.197,.251,top+120.,p.al if not k else p.rust)
            if lod>=2:
                for i in range(2,int(top+120.),4):
                    box(u-.171*a,.497,top-i,.831,.418,.172,p.zinc)
        if side==0:continue
        # Narrow recessed stair and a stack of condenser units behind metal louvers.
        if (seed+side)%4==0 or kind==0:continue
        u=.274*s.size*(-a)
        ht=top+120.
        box(u,.633,top-ht*.5,2.379,.841,ht,p.wall[4])
        box(u+.892,1.079,top-ht*.5,.193,.18,ht,p.al)
        for h in np.arange(top-2.423,-118.,-3.48):
            box(u,1.109,h,1.463,.18,1.523,p.zinc)
            box(u,1.241,h,1.336,.113,1.037,p.dark)
            if lod>=2:
                for k in range(5):box(u,1.354,h-.427+.213*k,1.369,.148,.127,p.al)
            box(u,1.387,h-.729,2.143,.889,.143,p.wall[4])
def deck(p):
    z=-37.21
    # Cooling tank access ladder and handrail, stainless water pipes and stanchions.
    b=Blocks()
    tx=-19.8;ty=71.55
    for j in (-1,1):
        b.add((tx+.337*j,ty-1.934,z+3.643),(.089,.088,7.36),p.al)
        for k in range(5):
            b.add((tx+.337*j,ty-1.841,z+.468+1.344*k),(.121,.331,.153),p.zinc)
    for k in range(18):
        b.add((tx,ty-1.945,z+.316+k*.396),(.699,.075,.072),p.al)
    for j in range(2):
        x=tx+2.206+.471*j
        pts=[(tx,ty,z+6.754),(x-.411,ty,z+6.754),(x,ty,z+6.354),(x,ty,z+.872),(x+.522,ty-.331,z+.437),(x+4.549,ty-2.82,z+.437)]
        pipe('12 / Cooling return',pts,.129,p.al if j==0 else p.rust,sides=12,sub=3)
    for i in range(6):
        y=59.236+.517*i
        b.add((6.374,y,z+.236),(4.731,.409,.284),p.slate)
        b.add((6.374,y,z+.397),(4.789,.413,.078),p.al)
    for i in range(3):
        x=6.83+.537*i
        b.add((x,68.933,z+.408),(.349,11.56,.58),p.zinc)
        for k in range(8):
            b.add((x,64.581+1.32*k,z+.408),(.431,.079,.651),p.al)
    # A switchboard with two weather hoods near the east parapet.
    b.add((3.363,74.261,z+1.101),(2.159,1.122,2.202),p.zinc)
    b.add((3.363,74.261,z+2.267),(2.291,1.46,.116),p.al)
    b.add((3.363,73.687,z+1.16),(1.813,.053,1.83),p.slate)
    b.add((3.363,73.635,z+1.16),(.086,.064,1.849),p.al)
    for x in [2.77,3.95]:
        b.add((x,73.649,z+1.569),(.123,.186,.117),p.luma[0])
    b.bake('12 / Pump house • rain gutters and ducts',None,.009)
    # The saturated amber line is reflected in standing water. Surfaces, including the hand rail, occlude the lamp.
    col=(1.,.64,.324)
    o=light('12 / Switchboard salt hood',(3.51,73.564,z+1.35),(2.6,68.4,z),73.,col,.366,rect=.096)
    o.visible_glossy=True
    l=light('12 / Overcast slit',(-5.4,85.3,-31.731),(-6.9,66.,-37.02),489.,(.508,.687,1.),13.173,rect=3.23)
    l.visible_glossy=True
