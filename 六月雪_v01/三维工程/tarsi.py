"""Six multi-articulated limbs with a moving grip. Milliseconds are encoded as
subframe time keys so the saved file needs neither runtime add-ons nor drivers."""
import lepidoptera as moth
from base import *

def touch(t):
    # Motion pivot, descent, then closing. The tips brush the fascia on their way down.
    if episode()=='B':return A([0.,0.,-1.46])
    sliding=1.-smooth(5.94,7.83,t)
    return A([24*sliding+8*pulse(5.87,6.72,7.57,t),-42*sliding-5*pulse(6.08,6.98,7.75,t),
          58*sliding+5*pulse(5.64,6.33,7.2,t)-1.46*smooth(7.77,8.87,t)])
def settle(t):return smooth(7.61,8.91,t)
def angular_drive(hinge,u):
    hinge.rotation_mode='QUATERNION'
    keys(hinge,'rotation_quaternion',((t,quat) for t,quat in u))
def leg_hair(name,pts,radii,parent,weight,glint):
    p=spline(np.column_stack([pts,radii]),26)
    vals=p[:,:3];norms=unit(np.gradient(vals,axis=0));l=np.sum(np.linalg.norm(np.diff(vals,axis=0),axis=-1))
    count=int((120+l*44)*weight)
    num=1+count//9
    idx=rng.integers(2,len(p)-4,num)
    phi=U(0,tau,(num,1))
    phase=np.repeat(phi,9,axis=0)+N(0,.114,(num*9,1))
    ind=np.clip(np.repeat(idx,9,axis=0)+rng.integers(-2,3,num*9),0,len(p)-1)
    d=norms[ind]
    guide=np.eye(3)[np.argmin(np.max(abs(d),axis=0))]
    a=unit(np.cross(d,guide));b=unit(np.cross(d,a))
    nw=np.cos(phase)*a+np.sin(phase)*b
    w=p[ind,3:]
    base=vals[ind]+nw*w*.97
    span=(w*.765+1.89)*np.repeat(U(.76,1.99,(num,1)),9,axis=0)*U(.69,1.23,(len(nw),1))
    outward=nw*span*.435
    drift=N(0,.049,nw.shape)*span
    stem=d*span
    q=np.stack([base-.11*outward,base+.15*stem+.35*outward,base+.52*stem+.75*outward+drift,base+.85*stem+.83*outward+drift*1.3,base+stem+.64*outward+drift*1.65],axis=1)
    rad=(.084*w+.051)*U(.31,.85,(len(nw),1))*A([.62,1,.86,.48,.014])
    hair(name+' / setae',q,rad,moth.pearl if glint else moth.velvet,parent)
    # Overlapping barbs attached to the outer tibiae cast tiny moving silhouettes.
    if glint:
        n=max(4,int(.47*l))
        ix=rng.integers(1,len(p)-4,n)
        phi=U(0,tau,(n,1))
        d=norms[ix];w=p[ix,3:]
        a=unit(np.cross(d,guide));b=unit(np.cross(d,a))
        nw=np.cos(phi)*a+np.sin(phi)*b
        g=vals[ix]+nw*w*.83
        shaft=unit(d+nw*U(.28,.65,(n,1)))*(1.+w)*U(1.69,3.12,(n,1))
        tip=g+shaft
        mid=g+shaft*.57+nw*w*.19
        vs=np.stack([g,g*.55+mid*.45,mid,.42*mid+.58*tip,tip],1)
        hair(name+' / tibial spur',vs,w*U(.093,.215,(n,1))*A([.68,1,.82,.34,.021]),moth.silk,parent)
def segment(n,p0,p1,r0,r1,par,curl,weight=1,glint=True,flex=None):
    p0=A(p0,float);p1=A(p1,float);d=p1-p0;b=A(curl,float)
    h=hub(n+' / axis',p0,par)
    path=[p0,p0+.175*d+b*.44,p0+.51*d+b,p0+.86*d+b*.5,p1]
    rs=[r0,r0*.93,r0*.49+r1*.405,r1*.87,r1]
    pipe(n,path,rs,moth.scute,h,18,8)
    spher(n+' / rounded joint',p0,[r0*.992]*3,moth.muzzle,h,res=24)
    spher(n+' / socket',p1,[r1*.97]*3,moth.rim,h,res=24)
    leg_hair(n,path,rs,h,weight,glint)
    if n.startswith('Front') or (episode()=='B' and n in ('Hind / 1.1','Hind / 1.2')):
        sr=np.random.default_rng(7393+sum(map(ord,n)))
        direction=unit(p0-p1)
        def coat_joint(center,w,flow):
            num=1707
            randvec=unit(sr.normal(0,1,(num,3)))
            hair_root=center+randvec*w*.936
            highlights=unit(randvec*.79+np.broadcast_to(flow,randvec.shape))
            q=np.stack((hair_root,center+randvec*w*1.16+highlights*w*.26,center+randvec*w*1.24+highlights*w*.61,center+randvec*w*1.05+highlights*w*sr.uniform(.71,1.49,(num,1))),1)
            hair(n+' / hinge',q,sr.uniform(.026,.061,(num,1))*w*A([.66,1.,.68,.015]),moth.pearl,h)
        coat_joint(p1,r1,-direction)
        coat_joint(p0,r0,-direction)
        # Lanceolate scales splay from either side of the tibia, graded to a point.
        if n.endswith('02'):
            for k in range(21):
                u=(k+.33)/22
                center=p0+d*u+b*sin(u*pi)
                for side in [-1,1]:
                    right=unit(np.cross(direction,[0,1,.1]))*side
                    root=center+right*((1.-u)*r0+u*r1)*.91
                    tip=root-direction*sr.uniform(7,15)+right*sr.uniform(2.,5.1)
                    moth.plume(h,root,tip,sr.uniform(.72,1.73),'Tibial scale',61,.091,moth.pearl)
    if flex is not None:
        # Minimal stretch. Torsion is solved around the actual segment axis.
        positions=[];quats=[];scales=[]
        for t in np.arange(-.25,24.38,.125):
            u,v=flex(t);v=p1+v;u=p0+u
            r=np.linalg.norm(v-u)/np.linalg.norm(d)
            q=V(d).rotation_difference(V(v-u))
            quats.append((t,q))
            positions.append((t,u))
            scales.append((t,(r,r,r)))
        angular_drive(h,quats);keys(h,'location',positions);keys(h,'scale',scales)
    return h
def claws(anchor,side,par):
    west=side<0;nm='W' if west else 'E'
    toe=hub('01.4  /  '+nm+' metatarsus',anchor,par)
    if west:
        paths=[
        [anchor,(-69,748,204),(-78,750,197),(-82,748,193),(-84,745,185),(-83,746,175),(-79,748.65,171)],
        [anchor,(-62,745,204),(-61,748,199),(-65,747,192),(-66,745,186),(-66,746,178),(-63,748.88,174)],
        [anchor,(-57,751,206),(-48,757,200),(-45,760,196),(-42,762,193.2),(-40,764,193),(-40,768,192.6)],
        [anchor,(-71,754,201),(-78,761,198),(-85,763,194),(-89,767,187),(-89,769,177),(-86,770,173)]]
    else:
        paths=[
        [anchor,(300,828,171),(310,828,166),(314,827,159),(319,825,150),(319,827,141),(315,829.9,136)],
        [anchor,(293,832,169),(296,829,164),(296,827,158),(300,826,151),(299,827,145),(297,829.2,141)],
        [anchor,(286,834,170),(283,841,164),(278,845,161),(276,848,159),(276,851,158.7),(276,854,158)],
        [anchor,(306,836,172),(316,838,166),(325,840,160),(330,843,153),(331,846,145),(328,850,139)]]
    spher('Pes / '+nm,anchor,(6,5,7),moth.scute,toe,res=24)
    for i,path in enumerate(paths):
        h=hub('Grip / '+nm+str(i+1),anchor,toe)
        rs=[4.1,3.72,2.96,2.59,1.98]
        pipe(nm+'/ Tarsomeres %d'%i,path[:5],rs,moth.muzzle,h,14,6)
        pipe(nm+'/ Unguis %d'%i,path[4:], [2.04,1.25,.052],moth.talon,h,14,9)
        for j in [1,2,3,4]:
            spher('Joint',path[j],[rs[j]*1.085]*3,moth.rim if j==4 else moth.muzzle,h,res=16)
        leg_hair('tarsus',path[:4],rs[:4],h,1.82,True)
        if i in [0,1]:
            sr=np.random.default_rng(178+i)
            rd=unit(sr.normal(0,1,(492,3)))
            r=A(path[3])+rd*2.421;tip=A(path[4])+rd*sr.uniform(1.76,2.67,(492,1))
            mid=(r+tip)*.5+rd*.62
            hair('Tarsal collar',np.stack((r,mid,tip+sr.normal(0,.342,(492,3))),1),sr.uniform(.062,.169,(492,1))*A([1.,.68,.03]),moth.velvet,h)
        if episode()=='C':
            import liftoff
            track(h,'rotation_euler',lambda t:liftoff.claw_angles(side,i,t),1/24.)
        elif west:
            def curl(t):
                if episode()=='B':return (0,0,0)
                f=1-smooth(6.49+.31*i,7.59+.39*i,t)
                tug=pulse(7.34+.28*i,7.97+.28*i,8.79+.28*i,t)
                if i==1:
                    return (radians(-5.3*(1-smooth(7.7,8.62,t))),radians(-58*(1-smooth(7.62,8.69,t))+4.16*pulse(8.45,8.76,9.24,t)),radians(-8.9*f))
                return tuple(radians(x) for x in (-(10+5*i)*f+2.1*tug,(31-15*i)*f-3.14*tug,(14-7*i)*f+4.12*tug))
            track(h,'rotation_euler',curl,.0833333)
        else:track(h,'rotation_euler',lambda t:(.005*sin(1.9*t+i),.020*sin(.68*t+i),0))
    if episode()=='C':
        track(toe,'location',lambda t:liftoff.forefoot(side,t),1/24.)
        track(toe,'rotation_euler',lambda t:liftoff.ankle(side,t),1/24.)
    elif west:track(toe,'location',lambda t:anchor+touch(t),.0833333)
def front(parent,side):
    left=side<0
    nm='W' if left else 'E'
    path=([(18,706,319),(29,639,265),(-4,597,312),(-58,725,230),(-66,747,210)] if left else
          [(100,747,320),(114,702,232),(197,711,274),(278,814,199),(296,833,175)])
    p=A(path,float)
    if episode()=='C':
        import liftoff
        solution=liftoff.leg_solver(p,side)
    def dis(i,t):
        if episode()=='C':return solution(t)[i]-p[i]
        inhale=A([2.5*sin(.85*t-.31),2.6*sin(.62*t),4.6*sin(.77*t-.35)+1.5*sin(1.26*t)+4*pulse(19.3,20.8,22.4,t)])
        w=[1,.83,.7,.06,0][i]
        delta=touch(t) if left else A([0.,0.,0.])
        if episode()=='B':
            elbow=A([-31.4,1.4,-12.3])*[0,.414,1.,.19,0][i]*smooth(8.7,12.28,t)
            return w*inhale+delta*[0,.18,.51,.915,1][i]+(elbow if left else 0.)
        return w*inhale+delta*[0,.18,.51,.915,1][i]+(A([-1,0,0])*[2,33,24,8,0][i]*(1-smooth(.8,4.4,t)) if left else 0)+(A([-11,-12,-3.7])*pulse(6.55,7.84,9.8,t) if left and i==2 else 0)
    for i,(rp,rt,c) in enumerate([(10.3,6.7,(-4,0,-4)),(6.73,4.96,(2,0,2)),(5.1,3.32,(1.7,-4,1.3)),(4.2,3.74,(.51,-1.14,-1.38))]):
        flex=lambda t:(dis(i,t),dis(i+1,t))
        segment('Front / '+nm+'%02d'%i,p[i],p[i+1],rp,rt,parent,c,1.46,True,flex)
    claws(p[-1],side,parent)
def create(root,par):
    collection('02.5   |  articulated legs • 关节与钩爪',root)
    # The middle and hind legs start in the lower thorax, splayed towards the city.
    for i,path in enumerate([
        [(-38,785,306),(-91,751,255),(-85,726,329),(-218,832,221),(-312,885,68),(-339,905,27)],
        [(58,835,282),(137,840,245),(166,861,282),(194,882,193),(188,860,84),(176,877,76)],
        [(-15,864,299),(-46,926,266),(-158,943,315),(-286,1115,237),(-391,1145,65),(-399,1169,22)],
        [(75,876,300),(96,928,267),(175,982,277),(279,1046,176),(317,1179,61),(299,1208,33)]]):
        width=[11.6,7.7,7.3,5.4,3.05,.9];scale=[.89,.846,.79,.75][i]
        p=A(path,float)
        if episode()=='B' and i==0:
            # The near mesothoracic leg opens outwards, exposing the femur below the mantle.
            p[:3]=[(-32.,737.,308.),(-127.,719.,220.),(-119.,705.,321.)]
        if episode()=='C':
            import liftoff
            solved=liftoff.trailing(i,p)
        for j in range(5):
            w=(1-.19*j)
            wave=lambda t:A([2.1*sin(t*.69-.7*i),1.9*sin(t*.91+.4*i),3.9*sin(t*.77-.1*i)])
            flex=lambda t:(w*wave(t),(w-.19)*wave(t))
            if episode()=='C':flex=lambda t:(solved(t)[j]-p[j],solved(t)[j+1]-p[j+1])
            segment('Hind / %d.%d'%(i+1,j+1),p[j],p[j+1],width[j]*scale,width[j+1]*scale,par,(2.3*sin(i),-3.18,1.74),.81 if i<2 else .57,i<2,flex)
        heel=par
        if episode()=='C':
            heel=hub('Hind / anchor '+str(i),p[-1],par)
            track(heel,'location',lambda t:solved(t)[-1],1/12.)
            track(heel,'rotation_euler',lambda t:(radians(39.)*smooth(12.55,16.23,t),0,0),1/12.)
        for k in [-1,1]:
            v=p[-1];pipe('Hind / barb',[v,v+[6*k,2,-6],v+[8*k,0,-18],v+[6*k,-2,-22]],[2.,1.64,.93,.03],moth.talon,heel)
    for s in (1,-1):front(par,s)
