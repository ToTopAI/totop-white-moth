"""Arctia nivis • a fictional nocturnal silk moth.
All points, setae, barbs and tarsi are actual scene primitives. No billboard animal.
"""
from base import *

CHEST=A([24.,796.,377.])
HC=A([99.,667.,344.])
HR=R(34,-9,36)
AIM=(80,620,335)
def local(q):return HC+A(q)@HR.T
def coat(name,basecol,tipcol):
    ma,nt=mat(name)
    info=new(nt,'HairInfo')
    t=info.outputs['Intercept']
    u=info.outputs['Random']
    col=mix(nt,remap(nt,t,0,.88,.12,1),basecol,tipcol)
    col=mix(nt,remap(nt,u,0,1,.4,0),col,(.35,.28,.22),'MULTIPLY')
    ma.diffuse_color=(*tipcol,1)
    return finish(ma,pri(nt,col,.55,.025,Sheen_Weight=.23,Sheen_Roughness=.52,Specular_IOR_Level=.28))
def materials():
    global pearl,velvet,gold,silk,stem,talon,rim,eye,chin,taupe,scute,muzzle
    pearl=coat('02  |  guard hairs · pearl',(.26,.213,.168),(.99,.971,.90))
    velvet=coat('02  |  velvet · silver shadow',(.196,.138,.11),(.836,.76,.64))
    gold=coat('02  |  palp · ochre',(.131,.065,.031),(.64,.424,.245))
    silk=basic('02  |  setal vane',(.69,.627,.525),.51,.035,Sheen_Weight=.24)
    stem=basic('02  |  flagellum',(.642,.424,.246) if episode()=='C' else (.469,.308,.184),.48,.064,Sheen_Weight=(.29 if episode()=='C' else .14))
    talon,nt=mat('02  |  horn · distal')
    co=new(nt,'TexCoord')
    uv=co.outputs['Generated']
    height=new(nt,'SeparateXYZ',Vector=uv).outputs['Z']
    n=noise(nt,vecn(nt,'MULTIPLY',co.outputs['Object'],(1.,1.,.25)),1.3,3,.46,.63)
    col=mix(nt,height,(.068,.029,.014),(.347,.215,.118))
    col=mix(nt,n,col,(.31,.285,.238),'MULTIPLY')
    finish(talon,pri(nt,col,.278,.12,Normal=bump(nt,n,.16,.246),Coat_Weight=.34,Coat_Roughness=.228))
    rim=basic('02  |  orbital rim',(.046,.032,.019),.43,.06)
    chin=basic('02  |  labrum',(.068,.035,.019),.42,.065)
    taupe=basic('02  |  abdomen articulation',(.298,.226,.181),.51,.024)
    muzzle=basic('02  |  cream chitin',(.354,.235,.144),.47,.064)
    scute,nt=mat('02  |  layered ivory')
    v=new(nt,'TexCoord').outputs['Object']
    a=noise(nt,v,.23,4,.58)
    dark=mix(nt,a,(.175,.114,.073),(.69,.56,.43))
    finish(scute,pri(nt,dark,.5,.01,Normal=bump(nt,a,.16,.77),Sheen_Weight=.13))
    eye,nt=mat('02  |  compound eye · ommatidia')
    tc=new(nt,'TexCoord').outputs['Object']
    v=new(nt,'TexVoronoi',Vector=tc,Scale=.782,Randomness=.41)
    grain=noise(nt,tc,1.9,3)
    g=mix(nt,v.outputs['Color'],(.0023,.0014,.0012),(.021,.013,.009))
    g=mix(nt,grain,g,(.65,.51,.38),'MULTIPLY')
    a=remap(nt,v.outputs[0],.18,.62,.095,.173)
    no=bump(nt,v.outputs[0],.245,.214)
    finish(eye,pri(nt,g,a,.19,Normal=no,Coat_Weight=.54,Coat_Roughness=.099,Coat_Normal=no,IOR=1.5))
def fluff(name,c,sz,rot,flow,num,length,radius,parent,m,exclude=None,nchild=11,shade=1.0,frizz=.07,spread=.33,taper=.0):
    # Groomed shafts emerge in semi-overlapping locks, with longer sparse guards.
    ng=1+num//nchild
    dirs=unit(N(0,1,(ng,3)))
    h=np.repeat(dirs,nchild,axis=0)
    center=A(c)
    r=A(sz)
    basic_len=U(.64,1.32,(ng,1))
    # Each tuft has a root patch and a common guide point, then numerous curved fibers.
    cluster=unit(N(0,1,(ng,3)))
    g=unit(dirs/r)@rot.T
    base=dirs*r@rot.T
    if callable(flow):fo=flow(dirs)@rot.T
    else:fo=np.broadcast_to(flow,g.shape)
    drift=unit(fo-g*np.sum(fo*g,axis=1,keepdims=True)+.25*cluster)
    fg=unit(drift+g*U(.17,.53,(ng,1)))
    target=base+fg*(length*basic_len)
    jitter=N(0,length*.087,(len(h),3))
    rh=unit(h+jitter/r)
    roots=rh*r@rot.T
    normal=unit(rh/r)@rot.T
    aim=np.repeat(target,nchild,axis=0)+N(0,length*.031,(len(h),3))
    fiber=aim-roots
    szf=U(.72,1.16,(len(h),1))
    q=U(0,1,(len(h),1))
    szf=np.where(q<.046,szf*1.48,szf)
    fiber*=szf
    rnd1=N(0,frizz*length,(len(h),3))
    rnd2=N(0,frizz*length,(len(h),3))
    tip1=np.repeat(cluster,nchild,axis=0)
    u=U(.64,1.46,(len(h),1))*length
    root=roots-normal*length*.105
    mid=roots+.47*fiber+normal*u*.223+rnd1*.27
    tail=roots+fiber+rnd2*.59
    pts=np.stack([root,roots+.14*fiber+normal*u*.128,mid,roots+.79*fiber+normal*u*.15+rnd1*.51,tail],axis=1)
    rad=radius*U(.48,1.42,(len(h),1))*A([.68,1.,.77,.38,.026])[None,:]
    if exclude is not None:
        keep=exclude(rh*r)
        pts=pts[keep];rad=rad[keep]
    return hair(name,pts+center,rad,m,parent)
def plume(parent,a,b,width,name,amount=190,curve=.22,material=None):
    v=A(b)-a;l=np.linalg.norm(v);t=unit(v)
    f=unit(np.cross(t,[.2,.99,.09]));n=unit(np.cross(t,f))
    phase=U(0,tau,(amount,1));strength=U(.18,1,(amount,1))**.6
    w=(np.cos(phase)*f+np.sin(phase)*n)*width*strength
    end=A(b)+w*.12+N(0,width*.06,(amount,3))+v*U(-.23,.04,(amount,1))
    d=n*curve*width
    pts=np.stack([a+w*.47,a+.22*v+w*.85+d*.38,a+.49*v+w+d,end-.17*v+w*.48+d*.69,end],1)
    return hair(name,pts,U(.023,.095,(amount,1))*width*A([.6,1,.78,.43,.03]),material or pearl,parent)

def feeler(parent,side):
    left=side<0
    root=local([side*19,-25,40])
    endpts=([root,root+[-17,-8,42],root+[-53,-18,93],root+[-108,-27,141],root+[-149,-30,168],root+[-173,-31,175],root+[-187,-31,171]] if left else
         [root,root+[30,9,31],root+[72,19,55],root+[109,22,62],root+[139,25,55],root+[160,23,39],root+[172,23,19]])
    name='W' if left else 'E'
    pivot=hub('Antenna / '+name,root,parent)
    pipe('Scape / '+name,endpts,[4.1,2.61,2.03,1.49,.91,.45,.06],stem,pivot,12,10)
    track_pts=spline(endpts,100)
    arc=np.cumsum(np.r_[0,np.linalg.norm(np.diff(track_pts,axis=0),axis=1)])
    ls=arc[-1]
    def at(t):
        q=np.clip(t,0,.99995)*ls
        return A([np.interp(q,arc,p) for p in track_pts.T]).T
    links=[]
    count=58 if left else 49
    for i in range(count):
        u=(i+.34)/(count+.62)
        start=at(u)
        axis=unit(at(u+.002)-at(u-.002))
        ref=unit(np.cross(axis,[.18,-1,.12]))
        norm=unit(np.cross(axis,ref))
        length=(19 if left else 16.4)*sin(pi*u)**.58
        for j in (-1,1):
            l=length*U(.91,1.05)*(1 if j==-1 else 1.06)
            normal=unit(ref*j+norm*(-.08+.21*sin(u*pi)))
            curve=j*ref*l
            links.append([start,start+normal*l*.36+axis*.068*l,
               start+normal*l*.72+axis*l*.225,start+normal*l*.95+axis*l*.475+norm*l*.084,
               start+normal*l*1.01+axis*l*.66+norm*l*.16])
        if i%2==0:spher('Antenna / nodes',start,[2.9*(1-u)+.32]*3,stem,pivot,res=10)
    pts=A(links);rad=U(.64,.98,(len(pts),1))*A([1.,.814,.57,.32,.036])
    if episode()=='C':rad*=1.14 # Hold the fine barbules in the long shot.
    hair('Pectinate vanes / '+name,pts,rad,stem,pivot)
    hair('Flagellum filaments / '+name,np.repeat(pts,3,0)+N(0,.49,(len(pts)*3,5,3)),np.repeat(rad,3,0)*.21,pearl,pivot)
    # A sweep at the start, then the same gesture recurs as we look up.
    def twitch(t):
        bend=pulse(-.18,.52,1.86,t)+pulse(12.42,14.49,16.7,t)+-.186*pulse(19.2,20.91,22.7,t)
        return (radians(3.2*sin(1.06*t+side)+4*bend),radians(side*(3.15*sin(t*.92+side)+(-14.5 if left else -5.8)*bend))+radians(1.8),radians(4.1*sin(t*.69)+side*4*bend))
    track(pivot,'rotation_euler',twitch,.125)
def eyelash(neck,side,O,rot):
    # A collar of much shorter, russet-gray hairs immediately beneath the longer
    # facial scales closes the seam between the cornea and the facial cuticle.
    sr=np.random.default_rng(866+side)
    theta=sr.random((12600,1))*tau
    r=np.concatenate((np.cos(theta),np.zeros_like(theta),np.sin(theta)),axis=1)
    tangent=np.concatenate((-np.sin(theta),np.zeros_like(theta),np.cos(theta)),axis=1)
    ff=sr.uniform(.973,1.153,(len(theta),1))
    root=O+((r*A([15.4,0,25.3]))*ff+A([0,-3.2,0]))@rot.T
    normal=unit((r+A([0,-1.233,0]))@rot.T)
    reach=(tangent@rot.T*sr.uniform(-.33,.51,(len(theta),1))+normal)*sr.uniform(2.3,5.3,(len(theta),1))
    raised=rot@A([0,-1.28,0])
    pile=np.stack((root,root+raise_tuft(raised,.56)+reach*.265,root+raised+reach*.56,root+raised+reach),1)
    hair('Orbital collar',pile,sr.uniform(.052,.168,(len(theta),1))*A([.67,1,.56,.026]),velvet,neck)
def raise_tuft(x,a):return x*a
def head(parent):
    neck=hub('02.2 • head / cervical pivot',local([0,35,0]),parent)
    spher('Cranium',HC,(49,49,53),scute,neck,HR,72,.018)
    def guard(q):
        d=np.stack((q[:,0]*.5,q[:,1]*.12,1.29*q[:,2]-.32),1)
        d[:,1]+=1.13
        return d
    def clear(x):
        return (((abs(x[:,0])-36.)/17.8)**2+((x[:,1]+31.)/21.4)**2+((x[:,2]-1)/24.8)**2>1.02)
    fluff('Facial undercoat',HC,[48.85,48.9,52.94],HR,guard,102000,4.8,.124,neck,velvet,None,nchild=8,frizz=.06)
    fluff('Pile / mask',HC,[49,49,53],HR,guard,80500,15.4,.227,neck,pearl,clear,nchild=17,frizz=.074)
    fluff('Guard hairs / cheek',HC,[48.5,48.7,52.7],HR,guard,22700,19,.15,neck,pearl,clear,nchild=9,frizz=.143)
    for side in (-1,1):
        nm='L' if side<0 else 'R'
        O=local([side*33.53,-28.91,1.6])
        rot=HR@R(1,side*10,side*39)
        spher('Orbit '+nm,O,(15.66,16.79,25.77),rim,neck,rot,60)
        spher('Eye '+nm,O+HR@A([side*1.28,-2.89,.25]),(15.14,17.69,25.56),eye,neck,rot,104)
        eyelash(neck,side,O+HR@A([side*1.12,-2.74,.25]),rot)
        for j in range(73):
            theta=.7+4.55*j/72
            x,y=cos(theta),sin(theta)
            normal=unit(rot@A([side*x*.87,-.34,y]))
            a=O+rot@A([side*x*16.33,-1,y*23.6])
            b=a+HR@A([side*10,-1.6,10*y-1.6])+normal*7.7
            plume(neck,a,b+N(0,1.77,3),U(1.6,3.2),'Orbital guard',68,.32,velvet)
        for i in range(11):
            u=i/10
            a=local([side*(15+29*u),-39+u*15,21+6*sin(u*pi)])
            b=local([side*(24+34*u),-45+24*u,30.+10*u+U(-3,3)])
            plume(neck,a,b,2.87,'Brow '+nm,90)
        for i in range(13):
            u=i/13
            a=local([side*(13+30*u),-42+27*u,-19-4*sin(pi*u)])
            b=local([side*(23+33*u),-43+34*u,-42-7*sin(pi*u)+U(-5,5)])
            plume(neck,a,b,3.6,'Whiskers '+nm,120)
        a=local([side*13,-38,-26])
        ctl=local([[side*17,-29,-17],[side*18,-45,-31],[side*12,-58,-40],[side*6,-70,-53],[side*4,-82,-56]])
        pipe('Palps '+nm,ctl,[6.5,5.8,3.7,1.8,.29],muzzle,neck,15,7)
        for j in range(19):
            start=a+N(0,3,3)
            plume(neck,start,local([side*U(10,22),-65+U(-5,1),U(-57,-44)]),2.75,'Palpal fuzz',78,.32)
        feeler(neck,side)
    for j in range(16):
        x=U(-15,15)
        plume(neck,local([x,-43,23+U(-5,5)]),local([x*1.04,-61+U(-3,1),U(-5,7)]),4.6,'Crown tuft',160)
    for j in range(10):
        x=U(-12,12)
        plume(neck,local([x,-48,1]),local([x*.54,-59+U(-4,2),U(-35,-27)]),3.8,'Face tuft',120)
    spher('Labrum',local([0,-45,-30]),(9,12,10),chin,neck,HR,36)
    def glance(t):
        if episode()=='C':
            tuck=smooth(10.4,11.88,t)
            rise=smooth(11.7,15.24,t)
            return (radians(2.3*sin(.68*t)-3.41*smooth(6.31,9.82,t)+5.4*tuck+22.6*rise-2.35*smooth(16.11,18.1,t)),
                   radians(2.07*cos(.71*t)+1.7*tuck-2.26*rise),radians(-8.91*smooth(3.2,8.74,t)-24.4*rise))
        if episode()=='B':
            turn=smooth(12.62,15.31,t)
            wait=smooth(15.6,17.3,t)
            return (radians(.83+1.67*sin(.85*t)+2.16*turn+1.51*wait),radians(-2.53+1.12*sin(t*.46)-4.12*turn),radians(2.6*sin(.75*t-1.4)-53.2*turn+2.88*wait))
        b=pulse(-.77,.57,2.63,t)+.85*pulse(12.2,14.76,17.98,t)
        return (radians(2.67*sin(.66*t)+6*b+6*smooth(16.5,21,t)),radians(2.6*cos(.61*t)+2.7*b),radians(2.13*sin(.9*t+.2)-2.4*b-10.2*smooth(15.4,19.4,t)))
    track(neck,'rotation_euler',glance,.125)
    return neck
def body(parent):
    core=hub('02.1 • thorax / flight muscles',CHEST,parent)
    rot=R(6,-3,35)
    spher('Notum',CHEST,(107,149,112),scute,core,rot,86,.022)
    def chestflow(q):
        return np.stack([q[:,0]*.46,.945-.38*q[:,2],1.32*q[:,2]-.29],1)
    fluff('Thoracic locks / cream',CHEST,[108,150,115],rot,chestflow,131000,36,.51,core,pearl,nchild=22,frizz=.066)
    fluff('Thoracic guard / ivory',CHEST,[111,150,115],rot,chestflow,43600,46,.275,core,pearl,nchild=9,frizz=.117)
    # Sculpted large groups break up the circular silhouette of the breast.
    for i in range(130):
        q=unit([U(-1,1),-U(.03,1.21),U(-1.1,1.1)])
        pt=CHEST+(q*[109,148,112])@rot.T
        flow=chestflow(q[None,:])[0]@rot.T
        plume(core,pt,pt+unit(flow+q*.45)*U(22,54)+q@rot.T*10,U(4,10),'Breast / overlapping tufts',156,.3)
    for i in range(2):
        side=i*2-1
        pt=CHEST+A([side*78,-43,55])
        spher('Tegula',pt,[41,69,49],scute,core,rot,40)
        fluff('Tegulae / collar',pt,[43,69,51],rot,[side*.9,.64,.7],20100,32,.51,core,pearl,nchild=17)
    abdomen=hub('02.3 • abdomen / pivot',(7,848,350),core)
    direction=unit([-.47,.92,-.52])
    rot=A(V(direction).to_track_quat('Y','Z').to_matrix())
    for i in range(8):
        t=i/7
        c=A([-26.,883.,322.])+direction*351*t
        c[2]-=33*t*t
        w=95-42*t**2+6*sin(t*pi)
        size=A([w,69-t*14,w*.965])
        spher('Abdominal plate %02d'%i,c,size,taupe,abdomen,rot,56,.01)
        fluff('Down / segment %02d'%i,c,size,rot,direction,17400-i*700,30-i*1.18,.472,abdomen,velvet,nchild=13)
    # The abdomen counters the roll as the western leg lifts clear of the coping.
    # It then trails the push off and settles during forward flight.
    def counterweight(t):
        pitch=1.7*sin(t*.73)+1.59*sin(.27*t)
        yaw=0.
        if episode()=='C':
            level=smooth(1.02,4.25,t)-smooth(7.15,10.77,t)*.34-smooth(11.05,13.61,t)*.66
            pitch+=-10.3*level-4.78*pulse(11.35,13.92,15.56,t)+7.73*pulse(14.09,16.28,19.7,t)
            yaw+=-33.6*level-3.8*pulse(12.88,15.27,18.2,t)
        return (radians(pitch),radians(sin(.46*t+2)),radians(yaw))
    track(abdomen,'rotation_euler',counterweight,.125 if episode()=='C' else .25)
    head(core)
    track(core,'location',lambda t:CHEST+[2.18*sin(.85*t-.31),2.5*sin(.62*t),4.1*sin(.77*t-.35)+1.5*sin(1.26*t)+4*pulse(19.3,20.8,22.4,t)])
    track(core,'rotation_euler',lambda t:(radians(1.4*sin(.72*t+.2)),radians(1.3*sin(.69*t+.5)),radians(1.1*sin(.65*t-1))))
    return core

def breeze(root):
    """Wind at the shaft tips, in object space, without sliding the roots."""
    def field(groupname,strength,metres):
        g=bpy.data.node_groups.new(groupname,'GeometryNodeTree')
        g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def node(n,x,y):
            v=g.nodes.new(n);v.location=(x,y);return v
        start=node('NodeGroupInput',-770,290);end=node('NodeGroupOutput',712,290)
        p=node('GeometryNodeInputPosition',-789,-80).outputs[0]
        u=node('GeometryNodeSplineParameter',-813,-450).outputs[0]
        q=node('ShaderNodeTexNoise',-509,-22);q.noise_dimensions='3D'
        q.normalize=True
        advect=node('ShaderNodeVectorMath',-676,-199);advect.operation='ADD'
        put(advect.inputs[0],p)
        put(q.inputs['Vector'],advect.outputs[0]);put(q.inputs['Scale'],1./metres);put(q.inputs['Detail'],1.)
        put(q.inputs['Roughness'],.49);put(q.inputs['Distortion'],.0)
        keys(advect.inputs[1],'default_value',[(t,(-u*metres,u*metres*.284,u*metres*.117)) for t,u in [(-1,-.431),(7,1.355),(11,2.195),(19.34,3.706),(21.89,4.861),(25,5.712)]])
        vec=node('ShaderNodeVectorMath',-185,20);vec.operation='SUBTRACT'
        put(vec.inputs[0],q.outputs[1]);put(vec.inputs[1],(.50,.50,.5))
        w=node('ShaderNodeMath',-487,-460);w.operation='POWER'
        put(w.inputs[0],u);put(w.inputs[1],1.54)
        amt=node('ShaderNodeMath',-195,-370);amt.operation='MULTIPLY'
        put(amt.inputs[0],w.outputs[0]);put(amt.inputs[1],strength)
        v=node('ShaderNodeVectorMath',104,-42);v.operation='SCALE'
        put(v.inputs[0],vec.outputs[0]);put(v.inputs[3],amt.outputs[0])
        deformed=node('GeometryNodeSetPosition',355,176)
        put(deformed.inputs[0],start.outputs[0]);put(deformed.inputs['Offset'],v.outputs[0])
        put(end.inputs[0],deformed.outputs[0])
        return g
    broad=field('Wind / plume ends',9.08,28.)
    small=field('Wind / vellus ends',2.713,11.)
    medium=field('Wind / upright guard',5.41,19.)
    for ob in list(root.all_objects):
        if ob.type!='CURVES':continue
        group=None
        if ob.name.startswith(('Thoracic','Tegulae')):group=broad
        elif ob.name.startswith(('Pile /','Guard hairs','Front /','tarsus /','Flagellum')):group=small
        elif ob.name.startswith(('Down / segment 00','Down / segment 01','Down / segment 02')):group=medium
        if group:
            m=ob.modifiers.new('Breeze / anchored roots','NODES');m.node_group=group
