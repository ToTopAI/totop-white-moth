"""Inhabited towers, planted on an actual ground plane. High LOD is used on the two supports,
the railway and the nearby residential blocks. Tiny windows on distant buildings use one quad.
"""
from joinery import *
GROUND=-120.
def opening(p,r,s,u,z,w,h,kind,token,lod,tint,bar,cut=False):
    """Windows in a masonry cut or a unit of a stick curtain wall. tok=(room, gain)."""
    home=kind in (1,2,4);stair=kind==5
    body=s.plane;box=s.box
    slat=bar
    if token is None:
        if lod==0:return
        body(u,-.074,z,w+.028,h+.024,p.sealed[tint])
        if lod>=3 and r.random()<.162:
            k=r.uniform(.24,.92)
            box(u,-.035,z+h*.5-k*h*.5,w-.12,.031,k*h,p.dark)
    else:
        idx,level=token
        cold=idx in (1,4,6,7,9,12,14)
        if lod<2:
            body(u,.03,z,w,h,p.room[level],uv(idx,r.random()<.51))
            return
        reach=r.uniform(.926,1.674) if home else r.uniform(1.12,1.939)
        back=-reach
        body(u,back,z,w+.03,h+.034,(p.powercut if cut else p.room)[level],uv(idx,r.random()<.51))
        lining=(2 if cold else 0)+(0 if level<=3 or cut else 1)
        s.reveal(u,z,w+.01,h+.01,-.043,back-.006,p.jamb[lining])
        body(u,-.06,z,w+.024,h+.021,p.glass[tint])
        # A few rooms have a half drawn roller blind, an open casement or a desk.
        if lod>=2:
            q=r.random()
            if q<.186 and idx!=10 and not cut:
                drop=h*r.uniform(.16,.781)
                box(u,-.234,z+h*.5-drop*.5,w-.016,.033,drop,p.shade[3*int(cold)+min(level//2,2)])
                box(u,-.198,z+h*.5-drop,w,.042,.037,p.zinc)
            elif q<.41 and not stair:
                cx=u+(.22 if r.random()<.5 else -.22)*w
                box(cx,-.396,z-.365*h,w*.44,.446,.117,p.dark)
                if not home or r.random()<.36:
                    box(cx,-.414,z-.209*h,w*.227,.086,.46,p.dark)
                    box(cx,-.421,z-.302*h,.045,.084,.35,p.slate)
            elif not cut and q<.66 and level>=4 and idx in (1,4,6,7,9,11,12,14):
                box(u,-.656,z+h*.46,w*r.uniform(.168,.607),.126,.063,p.luma[1 if cold else 2])
    if lod<=1:return
    # Shared jamb between adjacent panels. Slight setbacks catch a line of sky.
    if home or stair:
        t=.174*w if not stair and kind!=2 else -.112*w
        box(u+t,.012,z,.074,.131,h+.12,slat)
        if lod>=3 or kind==1:
            box(u,.012,z+.272*h,w,.145,.069,slat)
        if lod>=3:
            box(u,.025,z-h*.5,w+.18,.321,.091,p.al)
            if w>3.15:box(u-.238*w,.008,z,.069,.128,h+.05,slat)
    elif lod>=3 or (kind==0 and lod==2):
        box(u,.048,z,.081,.194,h+.13,slat)
        box(u,.066,z+h*.28,w,.156,.048,slat)
def terrace(p,r,s,u,bt,w,hs,ma,lav):
    box=s.box
    dep=1.16 if lav==1 else .791
    box(u,dep*.41,bt+.123,w+.207,dep+.33,.232,ma)
    box(u,dep*.94,bt+.988,w+.24,.089,.071,p.al)
    box(u,dep*.97,bt+.59,w+.211,.097,.598,ma if lav==1 else p.zinc)
    for side in (-1,1):
        x=u+side*w*.479
        box(x,dep*.48,bt+.604,.093,dep+.028,.992,p.zinc)
    for k in (-.19,.19):
        box(u+k*w,dep*.94,bt+.613,.063,.069,.838,p.al)
    if r.random()<.364:
        v=u+w*r.choice((-.36,.32))
        box(v,.347,bt+1.427,.7,.401,.683,p.white)
        box(v,.56,bt+1.427,.589,.058,.539,p.zinc)
        for j in range(4):
            box(v,.601,bt+1.223+.136*j,.551,.073,.045,p.al)
def elevation(p,r,s,top,kind,lod,hs,style,crown=False):
    GROUND=style.get('datum',-120.)
    home=kind in (1,2,4)
    split=kind in (0,3)
    q=s.size
    n=round((top-GROUND)/hs)
    floor=(top-GROUND)/n
    count=max(3,round((q-.53)/(style['pitch'] if not crown else 4.226)))
    pitch=(q-.456)/count
    ma=style['stone'];rail=style['rail'];tint=style['tint']
    if home:
        iso=style['pier']
        apron=style['apron'];lintel=.423
    else:
        iso=.207 if kind!=3 else .382
        apron=.73 if kind!=3 else .89;lintel=.377
    cell_height=floor-apron-lintel
    pane_width=pitch-iso
    box=s.box
    line=style['lines']
    off=r.randrange(line)
    plant=style['plant']
    stairs=style['stairs']%count
    outer=ma if home else (p.slate if kind!=3 else rail)
    coreface=-1.98 if lod>=2 else -.148
    if lod>=2:
        box(0,coreface-.019,(GROUND+top)*.5,q,.124,top-GROUND,p.dark)
    elif lod==1:
        box(0,-.193,(GROUND+top)*.5,q,.112,top-GROUND,p.dark)
    else:
        # The long night facade has subtle variation even where every room is dark.
        box(0,-.067,(GROUND+top)*.5,q,.122,top-GROUND,style['shade'])
    if lod>=1:
        for j in range(count+1):
            u=(j-.5*count)*pitch
            bold=(j==0 or j==count or (j+off)%line==0)
            if lod>=2:
                width=iso+.072 if bold else iso+.023
                front=.131 if not bold else (.376 if home else .341)
                box(u,front*.5-.53,(GROUND+top)*.5,width,1.226+front,top-GROUND,ma if home else rail)
                if bold and (crown or lod>=3):box(u,front+.095,(GROUND+top)*.5,min(width*.358,.161),.157,top-GROUND,p.al)
            elif bold:box(u,.074,(GROUND+top)*.5,max(.289,iso*.92),.287,top-GROUND,outer)
    season=r.random()
    activity=style['occupied']
    band0=r.randint(1,9)
    feature=style['podium']
    for i in range(n):
        bt=top-(i+1)*floor
        middle=bt+apron+.5*cell_height
        lower=n-i<=feature
        mechanical=(i+band0)%plant==0 or (i==0 and crown)
        if lower and not crown:mechanical=False
        feeder=crown and style.get('west') and s.dir==0 and i in (3,4,6,8)
        if mechanical and not feeder:
            box(0,.012,bt+floor*.5,q+.157,.64,floor+.113,p.zinc if split else ma)
            for h in (-.367,.366):
                box(0,.284,bt+floor*(h+.5),q+.71,.46,.176,p.al if h<0 else rail)
            if lod>=1:
                for u in range(4):box(0,.342,bt+floor*(.208+u*.163),q-.06,.192,.182,rail)
                if r.random()<.54:
                    x=r.uniform(-.391,.391)*q
                    box(x,.423,bt+.53*floor,1.87,.16,.73,p.dark)
                    box(x,.539,bt+.52*floor,1.59,.171,.261,r.choice(p.luma))
            continue
        if lod>=2:
            # Cast slab and waterproof edge, beam below the next floor. No luminous cards over solid walls.
            box(0,-.942,bt+apron*.5,q+.08,2.192,apron+.024,outer)
            box(0,-.953,bt+floor-.5*lintel,q+.04,2.144,lintel+.031,outer)
            box(0,.158,bt+.089,q+.19,.221,.167,rail)
            if crown or lod>=3:
                box(0,.074,bt+apron,q+.117,.256,.078,p.al)
        elif lod==1:
            box(0,.026,bt+.363*apron,q+.086,.31,apron+.313,outer)
            box(0,.057,bt+floor-.412*lintel,q+.036,.302,lintel,outer)
        else:
            s.plane(0,.005,middle,q-.262,cell_height*.975,p.sealed[tint])
            if i%style['ribs']==1:box(0,.017,bt+.164,q+.167,.331,.317,p.zinc if not home else ma)
        floorlife=r.random()
        work=floorlife<activity
        work_start=r.randint(0,max(0,count-4))
        group=r.choice((4,5,6,7,7,9,10,12))
        levels=r.choice((1,1,2,3,3,4,4,5))
        near_end=r.randrange(work_start+2,count+2)
        if home:
            tenanted=(r.random()<activity*1.3)
        for j in range(count):
            u=(j+.5-.5*count)*pitch
            is_stairs=j==stairs and (home or (style['core'] and count>5))
            if is_stairs:
                lit=season<.71 and r.random()<.75
                if lod>=1:box(u,-.12,middle,pane_width+.142,.086,cell_height+.113,p.zinc) if not lit else None
            elif home:
                if j%2==0:tenanted=r.random()<activity
                lit=r.random()<(.652 if tenanted else .083)
            else:
                lit=(work and work_start<=j<=near_end and r.random()<.889) or r.random()<.066
            canopied=home and kind!=4 and not is_stairs and (j+off)%line==0 and not lower
            if lower and i+1==n and r.random()<.4:lit=True
            if not lit and lod==0:continue
            info=None
            if lit:
                if not home and not is_stairs and work and r.random()<.766:
                    info=(group,max(1,min(6,levels+r.choice((-1,0,0,0,1)))))
                else:info=glowing(r,home,is_stairs)
            cut=feeder and j>=1 and j<(9 if i==3 else 7)
            if cut and (i+j)%5 and not is_stairs:info=(4 if i%2 else 10,4 if i<5 else 3)
            if lod>=2:
                opening(p,r,s,u,middle,pane_width,cell_height,5 if is_stairs else kind,info,lod,tint,rail,cut)
                if canopied and (lod>=3 or (i+off)%3!=2):terrace(p,r,s,u,bt,pane_width,floor,ma,kind)
                if kind==3 and lod==2:box(u,.061,middle,.079,.179,cell_height+.14,rail)
            elif lod==1:
                if info:s.plane(u,.031,middle,pane_width,cell_height,p.room[info[1]],uv(info[0],r.random()<.47))
                else:s.plane(u,-.073,middle,pane_width,cell_height,p.sealed[tint])
            else:
                s.plane(u,.027,middle,pane_width*.947,cell_height*.928,p.room[info[1]],uv(info[0],r.random()<.48))
    if lod==0:
        for j in range(0,count+1,line):
            box((j-.5*count)*pitch,.062,(GROUND+top)*.5,max(.197,.62*iso),.206,top-GROUND,outer)
    if lod:
        for j in (-1,1):
            box(j*(q*.5-.137),-.788,(GROUND+top)*.5,.727,2.279,top-GROUND+.306,ma if home else rail)
        box(0,.011,top-.068,q+.39,.748,.278,rail)
    if home and lod>=2:
        for j in range(stairs,count,count):
            u=(j-.5*count)*pitch
            v=u+.191
            box(v,.403,(GROUND+top)*.5,.129,.146,top-GROUND,p.rust)
            for k in range(2,n,2):
                box(v,.416,top-k*floor,.236,.256,.106,p.zinc)
def cap(p,r,b,w,d,z,ma,rail,lod,kind):
    box=b.add;detail=lod>=1;high=lod>=2
    box((0,0,z-.167),(w+.27,d+.26,.384),p.deck if high else p.slate)
    rail_h=r.uniform(.482,1.021)
    for j in (-1,1):
        box((w*.5*j,0,z+rail_h*.45),(.362,d+.271,rail_h),ma)
        box((0,d*.5*j,z+rail_h*.45),(w+.287,.352,rail_h),ma)
        if high:
            box((w*.5*j,0,z+rail_h),(.39,d+.386,.126),rail)
            box((0,d*.5*j,z+rail_h),(w+.438,.411,.126),rail)
    # Lift plant and a set-back penthouse, with a roof cap standing proud of the masonry.
    x=r.uniform(-.18,.16)*w
    y=r.uniform(.012,.183)*d
    a=w*r.uniform(.257,.539);e=d*r.uniform(.218,.448)
    rise=r.choice([3.4,4.2,4.6,5.8,7.4,9.2])
    box((x,y,z+rise*.5),(a,e,rise),ma)
    box((x,y,z+rise+.118),(a+.75,e+.59,.296),rail)
    if detail:
        for k in range(3):
            box((x+.134*a,y-.5*e-.091,z+rise*.64+k*.337),(a*.466,.211,.224),p.dark)
        box((x-.28*a,y-.5*e-.098,z+1.23),(1.513,.233,2.41),p.zinc)
        box((x-.28*a,y-.5*e-.274,z+2.78),(2.22,.862,.163),p.zinc)
        if r.random()<.47:box((x-.28*a,y-.5*e-.397,z+2.68),(.813,.216,.112),r.choice(p.luma))
    if high:
        for k in range(3):
            xx=x-.37*a+k*.543
            box((xx,y+.19*e,z+rise+.962),(.28,.275,1.76+.227*k),p.rust)
            box((xx,y+.19*e,z+rise+1.82+.111*k),(.381,.398,.094),rail)
        # Walkway, ducts, edge rail. Short horizontal runs cast shadows on the wet coating.
        box((0,y-.5*e-1.73,z+.107),(w*.783,.916,.128),p.al)
        box((x+.167*a,y-.5*e-.531,z+.811),(.676,1.138,1.52),rail)
        box((x+.167*a,y-.5*e-1.48,z+.496),(.669,1.748,.657),rail)
        for k in range(4):
            box((x+.167*a,y-.5*e-1.-.345*k,z+.495),(.71,.049,.702),p.al)
        for j in range(2,round(w)-1,3):
            box((j-w*.5,d*.5,z+rail_h+.421),(.075,.077,.924),p.zinc)
        box((0,d*.5,z+rail_h+.907),(w,.097,.076),p.zinc)
    # Condenser banks, rain hoods and service pipes.
    arrays=max(1,r.randint(2,max(3,int(w*.169)))) if detail else r.randint(1,3)
    for j in range(arrays):
        u=j*3.12-.35*w
        v=-.316*d
        h=r.choice([1.18,1.27,1.446,1.785,2.221])
        box((u,v,z+.5*h),(2.61,2.574,h),p.zinc if j%2==0 else rail)
        if detail:
            box((u,v,z+h),(2.66,2.64,.117),p.al)
            box((u,v,z+h+.064),(1.611,1.611,.052),p.dark)
            box((u,v-1.31,z+h*.496),(2.28,.087,h*.738),p.dark)
        if high:
            for k in range(6):box((u,v-1.369,z+h*(.232+.107*k)),(2.249,.071,.058),p.zinc)
            box((u+1.38,v,z+.477),(.256,.37,.846),p.rust)
    if r.random()<.581:
        vx=r.choice([-1.,1.])*(w*.5-2.44);vy=d*.26
        pole=r.choice([3.617,6.,8.3,9.22,13.14,16.51]) if z>40 else r.uniform(2.55,7.38)
        box((vx,vy,z+pole*.5),(.191,.204,pole),rail)
        if detail:
            for k in range(2):
                box((vx,vy,z+pole-.523-k*.934),(1.564,.179,.151),p.al)
                box((vx-.672,vy,z+pole-.431-k*.934),(.134,.295,.382),p.al)
        if z>56 and r.random()<.62:
            box((vx,vy,z+pole+.127),(.841,.854,.667),p.red)
    if detail:
        for k in range(r.randint(1,3)):
            vx=.37*w;vy=d*.061-2.365*k
            box((vx,vy,z+1.34),(1.61,1.76,2.676),p.zinc)
            box((vx,vy,z+2.681),(1.88,1.814,.126),p.al)
            for h in (.452,1.74):box((vx,vy,z+h),(1.691,1.814,.07),rail)
def build(p,name,x,y,top,w,d,kind,lod,seed,yaw=0.,crown=False,omit_top=False,view=0,datum=-120.):
    GROUND=datum
    # The subject's landing must have the same open offices and feeder in all cameras.
    if name=='Exchange West • A':lod,view=2,0
    r=random.Random(73121+seed*721)
    q=Strip();b=Blocks()
    home=kind in (1,2,4)
    tint=int(r.random()<.337)
    style=dict(datum=datum,stone=r.choice(p.wall),rail=r.choice([p.zinc,p.al,p.zinc,p.slate,p.rust,p.copper]),tint=tint,
               occupied=r.uniform(.21,.431) if home else r.uniform(.114,.331),lines=r.choice([3,4,4,5]),
               ribs=r.choice([4,6,8,9]),shade=r.choice(p.vista),
               pitch=r.uniform(3.54,4.76) if home else r.uniform(3.26,4.545),pier=r.uniform(.622,1.529),
               apron=r.uniform(.762,1.01),plant=r.choice([11,13,17,21,28]),stairs=r.randint(0,14),
               core=r.random()<.52,podium=r.randint(1,4))
    if crown:
        style.update(west=x<0,rail=p.zinc if x<0 else p.al,stone=p.slate,shade=p.vista[0],tint=0 if x<0 else 1,
                     lines=4 if x<0 else 3,plant=15 if x<0 else 18,occupied=.393 if x<0 else .296,core=False)
    if name=='12 / Crossing 1':
        style.update(occupied=.579,pier=.714,lines=3,plant=17,core=True)
    if name=='12 / Crossing 0':
        style.update(occupied=.387,lines=4,plant=18,core=True)
    floor=r.uniform(3.015,3.61) if home else r.uniform(3.84,4.29)
    ht=top-GROUND
    core=2.15 if lod>=2 else .312
    b.add((0,0,(top+GROUND)*.5),(w-2.*core,d-2.*core,ht),style['shade'])
    theta=radians(yaw)
    camx,camy=[(0.,0.),(-467.,-23.),(-26.,-1216.)][view]
    ax=(camx-x)*cos(theta)+(camy-y)*sin(theta)
    ay=-(camx-x)*sin(theta)+(camy-y)*cos(theta)
    for k in [0,1,2,3]:
        facing=[-ay,ax,ay,-ax][k]
        span=w if k%2 else d
        grade=lod
        if k==2 and not (view==1 and facing>0):grade=0
        elif facing<.51*span and (k or view!=1):
            grade=0 if (not view==1 or y>200) else min(lod,1)
        elif k in (1,3) and view!=1 and abs(ax)<abs(ay)*.236:
            grade=max(0,lod-1)
        elevation(p,r,Front(b,q,(0.,0.),k,w,d),top,kind,grade,floor,style,crown)
    if not crown and not omit_top:
        cap(p,r,b,w,d,top,style['stone'],style['rail'],lod,kind)
        import utility
        utility.recent(p,b,q,r,w,d,top,kind,lod,seed)
    elif not crown:b.add((0.,0.,top-.196),(w,d,.393),p.deck)
    for o in [b.bake(name+' / structure'),q.bake(name+' / glazing')]:
        if o:
            o.location=(x,y,0.);o.rotation_euler[2]=theta
            o['levels']=round(ht/floor);o['detail']=lod
    return len(b.mat),len(q.mats)
