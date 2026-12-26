"""Liftoff / 离塔. Four flexible wings, forward motion, constrained stance and release.
All distances in meters. Time derivatives and event delays are in seconds.
"""
from base import *
from cinematography import curve
from functools import lru_cache
markers=[(0.,'I • Ferry'),(3.05,'II • Left grip'),(6.97,'III • Lift both wings'),
         (11.45,'IV • Hovering at the top'),(12.19,'V • Off the parapet'),(13.02,'VI • First beat'),
         (16.2,'VII • Clear of the skyline'),(18.18,'VIII • Arrival of the sound'),(20.4,'IX • Empty roofs')]
HUB=A([0.,795.,340.])
WORLD=A([-26.,-1216.,-116.])
def path(rows):
    return [[(r[0],r[i]) for r in rows] for i in range(1,len(rows[0]))]
def sample(table,t):return A([curve(col,t) for col in table])
FLIGHT=path([
(-.6,0.,0.,0.,0.,0.,0.),(1.98,0.,-.36,1.,0.,0.,0.),(4.03,8.4,-3.,19.6,.44,.88,0.),
(5.45,27.,2.,31.4,1.15,3.36,1.44),(6.81,35.,4.,34.,1.9,4.53,2.03),
(8.3,21.7,8.,19.4,.95,2.51,1.34),(10.4,10.,9.,-3.2,1.33,.61,-.77),
(11.75,7.,3.,-16.1,2.34,-.11,-1.43),(12.12,5.5,1.,-17.6,2.17,.15,-1.54),
(12.54,.4,-3.5,2.3,-.83,.79,-2.22),(13.01,-6.,-12.,44.,-4.42,1.11,-2.92),
(13.86,-37.,-55.,179.,-9.78,1.42,-4.84),(14.68,-75.,-167.,397.,-12.81,2.7,-6.25),
(15.43,-111.,-355.,632.,-13.22,3.14,-8.61),(16.47,-166.,-702.,827.,-12.34,4.07,-11.24),
(17.59,-238.,-1160.,995.,-14.33,5.95,-13.44),(18.64,-331.,-1650.,1300.,-19.56,6.83,-15.24),
(19.72,-493.,-2260.,1634.,-18.32,6.5,-16.13),(21.64,-949.,-3323.,2517.,-13.,4.,-18.5),
(24.9,-1730.,-5096.,3890.,-11.,1.,-20.)])
@lru_cache(None)
def rig(t):
    v=sample(FLIGHT,t)
    return v[:3],R(*v[3:])
def inv(world,t):
    tr,m=rig(t)
    return HUB+(world-tr-HUB)@m
def world(point,t):
    tr,m=rig(t)
    return HUB+tr+(point-HUB)@m.T
def motion(par):
    par.rotation_mode='QUATERNION'
    T=np.arange(-.5,24.59,1./24.)
    keys(par,'location',[(t,HUB+rig(t)[0]) for t in T])
    keys(par,'rotation_quaternion',[(t,Matrix(rig(t)[1]).to_quaternion()) for t in T])
def breathe(t):
    return A([2.18*sin(.85*t-.31),2.5*sin(.62*t),4.1*sin(.77*t-.35)+1.5*sin(1.26*t)])
BEAT=path([(-2.,.7,.9),(-.54,3.8,2.9),(2.47,-1.91,-1.34),(4.94,3.78,2.52),(6.78,-2.03,-.7),
           (7.48,1.85,2.31),(8.48,19.1,16.4),(9.61,43.1,34.1),(10.72,52.5,46.6),
           (11.4,53.3,47.2),(11.866,53.18,47.3),(12.235,46.31,41.07),(12.694,17.31,20.57),
           (13.04,-2.48,2.41),(13.384,-11.08,-5.56),(13.566,-8.42,4.72),
           (14.036,24.7,29.41),(14.41,42.18,40.74),(14.57,37.6,27.16),
           (15.006,2.28,7.9),(15.437,-39.3,-14.19),(15.612,-37.34,-4.93),
           (16.044,6.67,17.8),(16.378,38.32,36.72),(16.56,31.42,22.64),
           (16.963,-11.4,-6.89),(17.227,-38.4,-14.21),(17.353,-37.,-5.81),
           (17.81,14.41,29.7),(18.122,39.31,40.46),(18.508,5.3,7.2),
           (18.93,-36.,-13.4),(19.78,41.,36.4),(20.54,-39.,-18.41),
           (21.22,27.4,26.38),(21.96,-34.98,-16.4),(22.838,39.91,36.14),
           (23.544,-40.,-15.38),(24.221,37.34,28.31),(24.76,-12.1,-7.41)])
def wing_rot(name,t):
    front=name[1]=='F';side=-1 if name[0]=='L' else 1
    # Sweep and roll about a moving shoulder. The hindwings follow a separate drive.
    settled=smooth(10.68,12.62,t)
    tau0=t-(0. if front else .191-.149*settled)-((.059-.039*settled) if side>0 else 0.)
    alpha,beta=sample(BEAT,tau0)
    if not front:
        beta*=.63
        alpha*=.784+.312*smooth(-11.5,11.5,alpha)
    if side==1:alpha*=.962
    alpha+=.66*sin(t*.83+side*.915)*(.93-.437*smooth(7.,9.,t))
    beta+=.796*sin(t*.74+side*1.42)
    ang=-side*radians(alpha)
    bx=radians(beta)
    c=cos(ang);s=sin(ang);a=cos(bx);b=sin(bx)
    return A([[c,s*b,s*a],[0,a,-b],[-s,c*b,c*a]])
def station(name,t,u):
    front=name[1]=='F'
    from math import tanh
    m=wing_rot(name,t)
    if u>=.592:return m
    # The proximal panel meets the thorax at a shallow angle. On the downstroke
    # the narrow shoulder stalls at ~4 degrees while the distal membrane bends on.
    alpha=sample(BEAT,t-(0. if front else .191))[0]
    if alpha>=-.0001:return m
    x=-alpha/4.3
    fac=(1.-smooth(.056,.592,u))*(1.-tanh(x)/x)
    from mathutils import Quaternion
    return A(Quaternion((1.,0.,0.,0.)).slerp(Matrix(m).to_quaternion(),1.-fac).to_matrix())
def flight_wing(name,points,ob,hub,anchor):
    # A continuous retarded rotation field. A blade element at the shoulder begins the downstroke
    # before the distal costa. Use a low-rank polar bend basis so the complete deformation lives
    # in the Blend without scripts, frame handlers or a directory of geometry caches.
    front=name[1]=='F'
    steps=32
    delay=(.665 if front else .584)+(.023 if name[0]=='R' else 0.)
    d=A(points-anchor,'f')
    r=np.linalg.norm(d*A([1.,.7,.75]),axis=1)
    u=np.minimum(.999999,r/(1175. if front else 1010.))**1.22
    T=np.arange(-.5,24.52,1./12)
    rr=A([wing_rot(name,t) for t in T])
    shifts=np.linspace(0,delay,steps+1)
    # Rows are rigid-relative matrices for each span station at each time.
    pending=A([[station(name,t-dt,i/steps) for i,dt in enumerate(shifts)] for t in T])
    values=(rr.transpose(0,2,1)[:,None,:,:] @ pending - np.eye(3)).reshape((len(T),-1))
    q,s,v=np.linalg.svd(values,full_matrices=False)
    weights=q*s[None,:]
    u=u*steps;j=u.astype(int);interp=(u-j).astype('f')[:,None]
    modes=0
    diff=values.copy()
    for k in range(50):
        fac=np.max(np.abs(weights[:,k]))
        if fac<1.e-6:break
        pred=(v[k]*fac).reshape(steps+1,3,3).astype('f')
        out=np.zeros_like(d)
        for axis in range(3):
            v1=pred[j,:,axis]*(1.-interp)+pred[j+1,:,axis]*interp
            out+=v1*d[:,axis:axis+1]
        delta(ob,'Flexure • %02d'%(k+1),points+out,list(zip(T,weights[:,k]/fac)))
        diff-=weights[:,k:k+1]*v[k:k+1]
        modes+=1
        if np.abs(diff).max()<.00046:break
    hub.rotation_mode='QUATERNION'
    keys(hub,'rotation_quaternion',[(t,Matrix(M).to_quaternion()) for t,M in zip(T,rr)])
    keys(hub,'location',[(t,anchor+breathe(t)) for t in T])
    stamp('Retarded wing rotation',name,'modes',modes,'max matrix residual',round(float(abs(diff).max()),6))
def claw_angles(side,i,t):
    # Release each finger outwards before the foot starts to rise.
    sign=-side
    if side<0:a=3.91+[.062,.028,.001,.041][i];dt=.178
    else:a=11.87+[.037,.064,.0,.042][i];dt=.216
    opened=smooth(a,a+dt,t)
    bent=smooth(a+dt+.631,a+dt+2.26,t)
    vals=[(-24,31*sign,-8*sign),(-39,6*sign,3*sign),(36,-26*sign,6*sign),(-2,31*sign,9*sign)][i]
    return A([radians(f)*(opened-.83*bent) for f in vals])
def forefoot(side,t):
    left=side<0
    anchor=A([-66.,747.,208.54]) if left else A([296.,833.,175.])
    if left:
        f=smooth(3.92,6.35,t)
        home=anchor+A([-91.,-62.,9.])*f+A([-80.,-9.,24.])*pulse(3.978,5.03,6.47,t)
        home+=A([6.*sin(1.46*t),6.7*sin(t*1.41),5.91*cos(.94*t)])*f
        free=smooth(4.059,5.36,t)
        home+=A([52.,93.,10.])*smooth(12.23,15.71,t)
    else:
        f=smooth(12.14,14.45,t)
        home=anchor+A([-92.,-126.,64.])*f+A([11.,-31.,17.])*pulse(12.29,13.19,14.18,t)
        free=smooth(12.18,12.97,t)
        home+=A([-17.,131.,-45.])*smooth(14.4,16.63,t)
    return home+(inv(anchor,t)-anchor)*(1-free)
def ankle(side,t):
    f=smooth(3.97,6.62,t) if side<0 else smooth(12.31,14.46,t)
    tail=smooth(13.1,16.9,t)
    return A([radians((31.2*f+28.7*tail)+3.15*sin(.91*t)*f),
        radians(side*(14.*f-11.3*tail)),radians(-side*(23.*f+14.*tail))])
def two_bone(a,b,pole,l,m):
    s=b-a;u=unit(s);d=np.linalg.norm(s)
    dist=np.clip(d,abs(l-m)+.21,l+m-.21)
    mid=(l*l-m*m+dist*dist)/(2*dist)
    n=unit(pole-a-u*np.dot(pole-a,u))
    return a+u*mid+n*sqrt(max(.0,l*l-mid*mid))
def leg_solver(p,side):
    # Two rotating end bones and a constrained inner elbow, with a moving pole target.
    left=side<0
    length=np.linalg.norm(np.diff(p,axis=0),axis=1)
    @lru_cache(None)
    def solve(t):
        leave=smooth(4.06,6.63,t) if left else smooth(12.16,14.49,t)
        draught=smooth(13.1,16.9,t)
        toes=forefoot(side,t)
        hip=p[0]+breathe(t)
        upper=hip+R(3.*leave+draught*17.,side*8.6*leave,-side*(10.8*leave+12*draught))@(p[1]-p[0])
        wrist=toes+R(-11.*leave+draught*12.,side*9.7*leave,side*5.*leave)@(p[3]-p[4])
        pole=p[2]+A([side*27.,-43.,1.4])*leave+A([0.,74.,-33.])*draught
        if not left:pole=upper+A([36.5,-22.56,65.]) + A([.3,42.,38.])*leave+A([19.,3.,-14.])*draught
        elbow=two_bone(upper,wrist,pole,length[1],length[2])
        return A([hip,upper,elbow,wrist,toes])
    return solve
def trailing(i,p):
    side=-1 if i%2==0 else 1
    @lru_cache(None)
    def solve(t):
        q=[p[0]+breathe(t)]
        for j,d in enumerate(np.diff(p,axis=0)):
            s=t-.106*j-.087*i
            wind=smooth(12.42,15.81,s)
            drive=pulse(11.39,12.94,14.15,s)
            r=R(1.86*sin(s*.84+i)+wind*((-13.+8.71*j) if i in [1,3] else (-7.48+5.1*j))-drive*4.8,side*(.88*sin(s*.93+i)+(10.+j*3.91)*wind),side*(2.*sin(.61*s)+23.5*wind))
            # Stance hips are fixed to the thorax. Swing the lower segments out
            # over the two side streets without stretching their rest lengths.
            if i==0 and j in (2,3):d=R(*[(9.,7.,-7.),(3.,12.,-18.)][j-2])@d
            if i==3 and j in (2,3):d=R(*[(7.,-6.,-4.),(8.,-5.,-2.)][j-2])@d
            q.append(q[-1]+r@d)
        return A(q)
    return solve
def setup_camera():
    # Outdoor eye height is 4m above the water. Both tops must stay visible through release.
    return path([(-1.,-.009,.093,-.008),(.11,-.005,.097,-.0067),(1.75,-.001,.094,-.001),
         (3.21,.004,.105,.0042),(4.45,.0038,.101,.0012),(5.98,.009,.102,-.001),
         (7.29,.013,.112,-.004),(8.52,.016,.122,-.001),(10.3,.012,.185,.003),
         (11.57,.015,.224,.0017),(12.24,.014,.225,-.0021),(13.57,.013,.218,-.0043),
         (14.51,-.002,.205,.0044),(15.56,-.031,.224,.006),(16.48,-.083,.277,.003),
         (17.49,-.139,.397,-.01),(18.18,-.177,.428,-.0142),(18.81,-.174,.387,-.011),
         (19.52,-.123,.244,.0008),(20.66,-.023,.097,.009),(21.34,.008,.078,.0037),
         (22.66,-.002,.096,-.0013),(24.5,.0,.095,.0024)])
def direct(cam):
    d=cam.data
    d.lens=18.34
    keys(d,'lens',[(-1.,18.32),(6.51,18.42),(8.07,18.76),(10.7,21.18),(11.9,21.44),(13.4,20.79),(15.5,19.46),(17.2,19.91),(18.6,20.17),(21.67,18.46),(24.5,18.34)])
    d.dof.use_dof=True;d.dof.aperture_blades=9;d.dof.aperture_fstop=6.85;d.dof.focus_distance=638.
    focus=setup_camera()
    loc=[];pose=[]
    for t in np.arange(-.5,24.55,1./24):
        def drift(p):
            return .84*sin(t*1.832+p)+.36*sin(t*4.21+1.3*p)+.196*cos(t*8.87+2.31*p)+.084*cos(t*15.82+.4*p)
        az,elev,roll=sample(focus,t)
        amt=.78+.931*pulse(15.,17.67,21.27,t)
        az+=.00184*drift(1.21)*amt;elev+=.00161*drift(2.272)*amt;roll+=.00176*drift(5.12)*amt
        e=(Matrix.Rotation(-az,3,'Z') @ Matrix.Rotation(pi/2+elev,3,'X') @ Matrix.Rotation(roll,3,'Z')).to_euler('XYZ')
        p=WORLD+A([-.089*smooth(13.,17.9,t)+.035*drift(2.47),.041*drift(1.352),.023*drift(.62)])
        loc.append((t,p));pose.append((t,e))
    keys(cam,'location',loc);keys(cam,'rotation_euler',pose)
def skyline():
    import city as c
    random.seed(22)
    root=collection('09  |  Across the river • 对岸')
    collection('09.1  |  Far districts • 远岸楼群',root)
    sr=np.random.default_rng(3018)
    # Fill the additional 18 mm field of view, preserving the tower silhouettes.
    for j,(Y,x1,x2,ht,step) in enumerate([(62.,164,1561,-67.,63.),(164.,271,1631,-54.,77.),(326.,316,1778,-24.,86.),
              (493.,454,2012,28.,88.),(735.,634,2284,60.,87.),(1028.,777,2211,97.,89.),
              (1260.,999,2563,143.,98.),(1690.,1386,2697,164.,136.),(2120.,1531,2860,206.,154.)]):
        b=Blocks();boards=c.Strip()
        for side in [-1,1]:
            for i,ax in enumerate(np.arange(x1,x2,step)):
                if sr.random()<.113:continue
                x=side*(ax+sr.uniform(-.135,.135)*step)
                y=Y+sr.uniform(-31.,31.)
                if j==0 and 150<x<301:continue
                z=sr.uniform(-82 if j<4 else -41,ht+9)
                if (j>2 and sr.random()<.263):z+=sr.uniform(25,89)
                if j==0:z=sr.uniform(-87,-62.)
                w=sr.uniform(.342,.705)*step
                depth=sr.uniform(.368,.724)*step
                kind=int(sr.random()>(.24 if j<2 else .691))
                c.building(boards,b,x,y,z,w,depth,kind,1 if j<=1 else 0)
        c.batch(boards,b,'Outer waterfront %02d'%j)
    # Towers which become visible only as the trailing edges rise past them.
    b=Blocks();a=c.Strip()
    for i,(x,y,z,w,d) in enumerate([
        (-835.,1376.,234.,68.,61.),(-681.,1569.,201.,71.,58.),(-422.,1611.,257.,78.,67.),
        (516.,1588.,246.,61.,72.),(715.,1715.,280.,69.,57.),(931.,1622.,263.,67.,71.)]):
        c.building(a,b,x,y,z,w,d,0,1)
        b.add((x,y,z+6.),(w*.73,d*.72,12.),c.oxide)
        for k in range(3):b.add((x,y,z+1.+k*5.25),(w*.76,d*.74,.38),c.metal)
        b.add((x-.125*w,y,z+20.),(.62,.62,20.),c.metal)
        b.add((x-.125*w,y,z+30.2),(.91,.91,.914),c.blink[i])
    c.batch(a,b,'C / hidden windows')
    collection('09.2  |  Quayside • 亲水街',root)
    b=Blocks()
    b.add((0.,7.,-118.27),(4660.,20.,3.9),c.stone)
    b.add((0.,-3.3,-116.91),(4660.,.613,.51),c.oxide)
    b.add((0.,7.,-116.22),(4660.,20.,.392),c.deck)
    glow=[c.streetlight('Along the embankment '+str(i),col,pow) for i,(col,pow) in enumerate([
        ((1.,.592,.27),4.6),((1.,.795,.51),2.9),((.54,.761,.842),2.17),((1.,.53,.232),1.59)])]
    for i,x in enumerate(np.arange(-1790.,1840.,29.76)):
        x+=sr.normal(0,1.4)
        if sr.random()<.8:
            b.add((x,2.,-112.),(.22,.23,8.42),c.rib)
            b.add((x,1.84,-107.74),(1.51,.51,.29),c.oxide)
            b.add((x,1.69,-107.91),(1.28,.67,.4),glow[int(sr.choice([0,1,2,3]))])
        b.add((x,-3.,-118.40),(.863,1.44,4.21),c.con)
        b.add((x+5.,8.,-114.56),(sr.uniform(4.,21.),1.63,3.6),c.dark)
        if sr.random()<.37:
            for k in range(int(sr.integers(2,6))):
                b.add((x+k*3.29,-3.49,-116.5),(1.71,.21,.26),glow[int(sr.choice([0,1,3]))])
    b.bake('Quay / stone, low wall, lamp standards')
    # Passing vehicles alongside the riprap.
    for i in range(23):
        x=sr.uniform(-1166.,1064.)
        b=Blocks()
        dir=1 if i%3 else -1
        b.add((x,2.,-115.08),(4.38,2.17,1.26),c.oxide)
        b.add((x-.47*dir,2.,-114.43),(2.44,1.89,.69),c.dark)
        b.add((x+2.17*dir,1.039,-115.07),(.42,.131,.24),c.white)
        b.add((x-2.17*dir,1.039,-115.),(.32,.123,.232),c.red)
        v=b.bake('Quay / car %02d'%i)
        speed=dir*sr.uniform(8.,13.)
        keys(v,'location',[(-1.,(-speed,0,0)),(25.,(25.*speed,0,0))]);linear(v)
    embankment_glints(root)
    # The closer red is revealed by the retracting foot. It is a different, intact fixture.
    from river_optics import FIXTURES,curve as lamp_curve
    for side,(x,y,z),moments in FIXTURES:
        m= c.beacon('Clear red '+str(side),.226 if side<0 else 1.162,.85)
        m.node_tree.animation_data_clear()
        s=next(n for n in m.node_tree.nodes if n.type=='VALUE').outputs[0]
        row=lamp_curve(moments)
        keys(s,'default_value',row)
        spher('C / secondary ruby',(x,y,z),(2.26,2.19,2.35),m,res=19)
        lamp=light('C / second warning lamp '+str(side),(x,y-2.54,z+.74),None,0.,(1.,.014,.004),.79,'POINT')
        keys(lamp.data,'energy',[(time,energy*293.7) for time,energy in row])
        pipe('C / secondary lamp post',[(x,y,z-3.9),(x,y,z-.65)],.413,c.oxide,None,12,1)
    # Maintenance lights under the fascia graze the down around the hooked feet.
    # When the claw opens the warm glint remains at the roof, not on the travelling limb.
    for ident,px,py,pz,intensity,color in [('West',-65.,747.,192.,2210.,(1.,.674,.392)),('East',296.,830.,158.,2785.,(.611,.805,1.))]:
        key=light('C / '+ident+' fascia uplight',(px+1.6,py-14.7,pz-2.9),(px,py+1.2,pz+17.1),intensity,color,27.8,rect=6.21)
        key.visible_glossy=False
        key.data.spread=radians(122.)
    light('C / quay light bouncing under chest',(-31.,334.,-16.),(78.,634.,296.),372132.,(1.,.674,.476),713.,rect=53.).visible_glossy=False
def build(par,mammoth):
    import tidal
    motion(par)
    skyline()
    tidal.build()
    plumes()
    stamp('River and sky')
def embankment_glints(root):
    import city as c
    sr=np.random.default_rng(426)
    collection('09.3 | Warehouse district • 临江仓库',root)
    b=Blocks()
    windows=[c.streetlight('Quay • lit panes '+str(i),col,en) for i,(col,en) in enumerate([
       ((1.,.617,.282),1.57),((.55,.787,1.),1.844),((1.,.782,.532),.912),((.791,.942,1.),.954),
       ((.813,.944,1.),.187),((1.,.557,.244),.33)])]
    for i in range(48):
        x=-1347.+i*59.54+sr.uniform(-4.,4.)
        if -64.<x<184 or sr.random()<.2:continue
        y=sr.uniform(22.,39.)
        w=sr.uniform(31.,52.);h=sr.uniform(6.,18.)
        b.add((x,y,-120.+h*.5),(w,15.,h),c.con)
        b.add((x,y,-119.83+h),(w+1.54,16.79,.41),c.oxide)
        b.add((x+9.,y,-118.36+h),(9.,6.2,3.9),c.dark)
        tint=windows[int(sr.choice([1,2,3,5]))]
        for j in range(int(w/4.)):
            if sr.random()<.24:continue
            xx=x-w*.5+2.+4.*j
            b.add((xx,y-7.61,-119.15+h*.62),(3.46,.21,h*.36),c.dark)
            b.add((xx,y-7.764,-118.85+h*.69),(2.81,.1,h*.116),tint)
        if i%4==0:
            for j in range(2):
                xx=x+8.74*j
                b.add((xx,y,-114.32+h),(.73,.81,11.5),c.oxide)
                b.add((xx,y,-108.487+h),(.672,.832,.61),c.blink[i%7])
    b.bake('C / sodium windows')
def plumes(sample=None, stock=None):
    """Eject scales from the actual deformed trailing edge and rotate them in the two wakes."""
    from wings import PROFILES,surface
    import veil
    sr=np.random.default_rng(6071)
    collection('09.4 | Downwash and dry scales • 尾流与鳞片')
    if stock is None:veil.pigments()
    else:veil.motes=stock
    for side in (-1.,1.):
        name='LH' if side<0 else 'RH'
        count=10140 if side<0 else 8658
        u=sr.uniform(.043,.451,count)
        v=np.clip(sr.gamma(1.17,.054,count),.004,.40)
        rest=surface(name,u,v);a=A(PROFILES[name][0][0])
        distance=np.minimum(1.,np.linalg.norm((rest-a)*A([1.,.7,.75]),axis=1)/1010.)**1.22
        # The first power stroke releases most of the loose scales. New eddies tear
        # off the rest later, as each successive hindwing passes under load.
        stroke=sr.choice(4,count,p=[.616,.223,.115,.046])
        act=A([12.199,14.751,16.689,18.394])[stroke]+.686*u+sr.beta(1.23,2.74,count)*1.161+(.0 if side<0 else .049)
        S=sr.uniform(.43,1.17,count)
        origin=np.zeros_like(rest)
        velo=np.zeros_like(rest)
        delay=.584+(.023 if side>0 else 0.)
        ids=(act*18.).astype(int)
        def sampleWing(t,sel):
            if sample:return sample(name,t,u[sel],v[sel])
            slew=np.minimum(.999999,distance[sel])*32.
            lo=slew.astype(int)
            m=A([station(name,t-delay*i/32.,i/32.) for i in range(33)])
            k=(slew-lo)[:,None,None]
            mat=m[lo]*(1.-k)+m[lo+1]*k
            p=np.einsum('ijk,ik->ij',mat,rest[sel]-a)+a+breathe(t)
            return world(p,t)
        for j in np.unique(ids):
            ti=(j+.5)/18.
            sel=(ids==j)
            origin[sel]=sampleWing(ti,sel)
            velo[sel]=(sampleWing(ti+.06,sel)-sampleWing(ti-.06,sel))/.12
        origin+=sr.normal([0.,-2.,-1.5],[4.5,7.3,5.09],(count,3))
        kick=sr.normal([side*10.31,-13.156,-17.4],[11.438,7.2,7.3],(count,3))
        phase=sr.uniform(.0,tau,count)
        size=np.clip(sr.lognormal(.604,.53,count),.483,4.656)
        brightness=sr.choice(6,count,p=[.09,.23,.26,.221,.141,.058])
        def trajectory(t):
            age=np.maximum(.0,t-act)
            rise=np.clip(age*3.5,.0,1.)
            clock=age*S
            eddy=clock*1.61+phase+.563*np.sin(.186*origin[:,2]+.264*origin[:,0])
            rotation=.76*np.sin(.792*clock)
            drifting=origin+kick*clock[:,None]+(.312*(1.-np.exp(-2.*age)))[:,None]*velo
            r=(18.+4.*clock)*rise
            drifting[:,0]+=r*np.sin(eddy+rotation)+3.2*np.sin(.047*origin[:,0]+1.3*t)*rise
            drifting[:,1]+=r*np.cos(eddy)
            drifting[:,2]-=clock*(18.5+1.88*clock)-8.2*np.cos(1.4*eddy+phase)*rise
            tail=np.clip((10.63-age)*.51,0,1)
            q=np.clip((drifting[:,2]+112.)/83.,0.,1.)
            return drifting,tail*q*rise*(.84+.19*np.sin(phase+clock*4.75))
        veil.system('C / %s • torn wake'%name,count,trajectory,size,brightness,np.arange(11.98,24.61,.15556),432+int(side))
    # Close to the anchor points the particles move slowly at first.
    for side,pt,t0 in [(-1.,[-79.6,746.,192.1],3.721),(1.,[310.4,829.,159.],12.23)]:
        n=734
        q=sr.normal(pt,(11.,9.4,6.),(n,3))
        when=t0+sr.uniform(.0,1.421,n)
        v=sr.normal((side*12.8,-11.7,3.56),(6.1,8.73,7.4),(n,3))
        size=np.clip(sr.lognormal(-.166,.492,n),.28,2.1)
        idx=sr.choice(6,n,p=[.112,.198,.323,.211,.11,.046])
        spin=sr.uniform(0,tau,n)
        def on_contact(t):
            a=np.maximum(0,t-when)
            p=q+v*a[:,None]
            p[:,2]-=a*a*3.85
            p[:,0]+=2.61*np.sin(2.*a+spin)*a
            return p,np.clip(3.25*a,0,1)*np.clip((5.8-a)*.46,0,1)
        veil.system('C / crown release '+str(side),n,on_contact,size,idx,np.arange(t0-.18,t0+7.937,.226),125+int(side))
