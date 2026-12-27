"""Christmas practicals in metres, located in the same scene as the two cameras.
String lights use catenaries attached to individual parapets, garlands and masts.
The shoreline, boat and rooftops have independent lighting circuits.
"""
from pathlib import Path
import numpy as np, json, math, sys, hashlib
from math import sin,cos,pi,tau
ROOT=Path(__file__).resolve().parent
W=ROOT/'work'
v=np.asarray
Z=np.array([0.,0.,1.])
X=np.array([1.,0.,0.])
Y=np.array([0.,1.,0.])
# Scene-linear lamp spectra. White bulbs are biased toward old tungsten.
gold=np.array([1.,.364,.062])
candle=np.array([1.,.517,.191])
honey=np.array([1.,.228,.028])
ice=np.array([.62,.85,1.])
scarlet=np.array([1.,.018,.006])
pine=np.array([.021,.598,.161])
jade=np.array([.062,.791,.352])
burgundy=np.array([.754,.023,.011])
ivory=np.array([1.,.758,.446])
orb=np.array([gold,candle,honey,scarlet,pine,ivory])
def V(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),-1)
def col(x):return np.asarray(x)[...,None]
def line3(a,b,h):return v(a)+(v(b)-v(a))*col(h)
def normalize(d):return d/(np.linalg.norm(d,axis=-1,keepdims=True)+1e-11)
def closed(t):return np.linspace(0,tau,t,endpoint=False)
def block(b):
    x0,y0,_=b['center'];x,y=b['wide']/2,b['deep']/2
    a=b['yaw'];u=V(cos(a),sin(a),0.);q=V(-sin(a),cos(a),0.)
    c=V(x0,y0,b['top'])
    t=np.array([c-x*u-y*q,c+x*u-y*q,c+x*u+y*q,c-x*u+y*q])
    cube=np.vstack([t,t-Z*(b['top']-b['base'])])
    a=np.array([[0,1,2],[0,2,3]]+[[i,(i+1)%4,4+i]for i in range(4)]+[[i+4,(i+1)%4,(i+1)%4+4]for i in range(4)])
    return c,t,cube[a]
def stable(seed):
    return int(hashlib.md5(seed.encode('utf8')).hexdigest()[:8],16)
class Fixtures:
    def __init__(self,film):
        self.film=film;self.perch=film=='A'
        self.lamps=[];self.blocks=[];self.mode=0;self.rng=np.random.default_rng(682700)
    def bulbs(self,pos,c=gold,power=1.,radius=.078,mode=None,shimmer=.0,bias=.55):
        # Each emitter has a physical extent, flux, depth bias and a fixed flicker phase.
        a=np.asarray(pos).reshape(-1,3);n=len(a)
        if n==0:return
        rgb=np.broadcast_to(c,(n,3))
        rng=self.rng
        p=np.broadcast_to(power,(n,))*rng.uniform(.831,1.13,n)
        r=np.broadcast_to(radius,(n,))
        phase=rng.uniform(.0,tau,n)
        rate=rng.uniform(.57,2.21,n)
        self.lamps.append(np.column_stack((a,rgb,p,r,phase,rate,np.full(n,shimmer),np.full(n,self.mode if mode is None else mode),np.full(n,bias))).astype('f'))
    def spectrum(self,n,kind):
        if isinstance(kind,str):
            weights={'gold':[.59,.24,.12,.022,.008,.02],'joy':[.325,.196,.127,.221,.096,.035],
                     'pine':[.25,.137,.041,.062,.479,.031],'cranberry':[.142,.091,.045,.671,.029,.022],
                     'cool':[.18,.251,.032,.019,.003,.515]}[kind]
            return orb[self.rng.choice(6,n,p=np.array(weights)/sum(weights))]
        return kind
    def wire(self,a,b,spacing=.65,sag=.0,power=.5,radius=.08,kind='gold',pieces=1,icicle=0,prob=1.,shimmer=.095,bias=.55,drop=None):
        a=v(a);b=v(b)
        n=int(np.ceil(np.linalg.norm(b-a)/spacing))
        t=(np.arange(n)+.16)/n;k=(t*pieces)%1
        p=line3(a,b,t)
        p[:,2]-=sag*4.*k*(1.-k)
        if drop is not None:p+=drop(t)
        if prob<1.:p=p[self.rng.random(n)<prob]
        self.bulbs(p,self.spectrum(len(p),kind),power,radius,shimmer=shimmer,bias=bias)
        if icicle:
            for pt in p[::2]:
                count=int(self.rng.uniform(1.55,icicle+1.16))
                pos=pt-col(np.arange(1,count+1))*spacing*.79*Z
                self.bulbs(pos,self.spectrum(count,'gold'),power*.48,radius*.813,shimmer=.245,bias=bias)
    def star(self,c,r,u=X,beads=6,power=1.,tone=gold,five=True,bias=.8):
        th=pi*.5+np.arange(10)*pi/5.
        rads=col(np.where(np.arange(10)%2==0,1.,.432))
        pts=(col(np.cos(th))*u+col(np.sin(th))*Z)*rads*r
        p=v(c)+(pts[:,None,:]+(np.roll(pts,-1,axis=0)-pts)[:,None,:]*np.arange(beads)[None,:,None]/beads)
        self.bulbs(p,tone,power,r*.035,shimmer=.076,bias=bias)
        self.bulbs(c,ivory,power*1.76,r*.117,shimmer=.13,bias=bias)
    def crystal(self,c,r,u=X,power=.67,tone=gold):
        for a in closed(6)+pi/2:
            axis=cos(a)*u+sin(a)*Z
            side=-sin(a)*u+cos(a)*Z
            self.wire(c+.06*r*axis,c+r*axis,r*.099,power=power,radius=.029*r,kind=tone,bias=1.61)
            for k in (-1,1):
                self.wire(c+axis*r*.543,c+(axis*.81+k*side*.199)*r,r*.099,power=power*.925,radius=.026*r,kind=tone,bias=1.61)
            self.bulbs(c+r*axis,ivory,power*1.94,.036*r,bias=1.61)
    def wreath(self,c,rad,u=X,front=-Y,intensity=1.):
        # Three-dimensional bundled garland with red berries and a tied red bow.
        n=int(138*max(.7,min(1.72,rad/4.)))
        t=np.linspace(0,tau,n,endpoint=False)
        rng=self.rng
        circle=col(np.cos(t))*u+col(np.sin(t))*Z
        for k in range(2):
            pt=c+circle*col(rad*rng.normal(1.,.069,n))+col(rng.normal(.184,.055,n))*front
            self.bulbs(pt,np.array([.061,.414,.097]),.021*intensity,.09*rad,bias=1.35)
        pos=c+circle*col(rad*(1.+.115*np.sin(11*t)))+front*.428
        self.bulbs(pos,self.spectrum(n,'gold'),rng.uniform(.139,.821,n)*intensity,.026*rad,shimmer=.261,bias=1.6)
        m=pos[::9]
        self.bulbs(m,scarlet,.338*intensity,.054*rad,bias=1.55)
        center=c+rad*.91*Z+front*.53
        for side in (-1.,1.):
            t=np.linspace(0,pi,26)
            self.bulbs(center+col(side*rad*.51*np.sin(t))*u+col(.227*rad*np.sin(2*t))*Z,burgundy,intensity*.236,.08*rad,bias=1.6)
            t=np.linspace(.0,1.,22)
            self.bulbs(center+col(side*.316*rad*t)*u-col(.533*rad*t)*Z,burgundy,intensity*.121,.065*rad,bias=1.6)
        self.bulbs(center,honey,.61*intensity,.092*rad,bias=1.61)
    def mini(self,base,h,kind='joy',brightness=1.,lean=0.,star=True):
        # A succession of wind-bent whorls, densest near the base. Never face the foliage to the lens.
        rng=self.rng
        p=self.perch
        cam=np.array([1.44,.47,.589]) if p else np.array([-26.,-1216.,-116.])
        az=math.atan2(cam[1]-base[1],cam[0]-base[0])
        size=1078.*h/np.linalg.norm(cam-base)
        ri=h*rng.uniform(.231,.293)
        lean=rng.uniform(-.024,.021)
        tiers=int(max(5,min(18,size/4.5)))
        rot0=rng.uniform(.0,tau)
        def radius(t,a):
            branch=np.sin(t*tiers*tau+rot0+.77*np.sin(3*a+rot0))
            return ri*np.maximum(1.-t,.01)**.923*(.962+.11*branch+.078*np.sin(8.*a+rot0+5.71*t))
        def coords(r,a,t):
            return base+V(r*np.cos(a)+lean*h*t,r*np.sin(a),t*h)
        n=int(np.clip(.701*size*size,116,3500))
        a=rng.uniform(.0,tau,n);t=.035+.953*rng.uniform(.0,1.,n)**1.32
        p0=coords(radius(t,a)*rng.uniform(.36,1.12,n),a,t)
        self.bulbs(p0,[.012,.134,.053],.513,.018*h,mode=6,bias=1.137)
        before=self.mode
        self.mode=7
        if not self.perch:brightness*=1.99 if h>38. else 1.62
        # Deeper lanterns, visible from within, plus intermittent ropes of bulbs on the outer branches.
        count=int(np.clip(.073*size*size,20,686))
        t=.042+.936*rng.uniform(0,1,count)**1.33
        a=rng.uniform(-1.615,1.615,count)+az
        pt=coords(radius(t,a)*rng.uniform(.293,1.063,count),a,t)
        grade=rng.uniform(.022,.229,count)*(.836+.416*np.sin(6.3*a+9.6*t))
        self.bulbs(pt,self.spectrum(count,'joy' if kind=='joy' else 'gold'),brightness*grade,.00691*h,shimmer=.224,bias=1.771)
        # Real branches do not carry a geometrically perfect cone of light.
        n=int(np.clip(2.74*size,21,248))
        z=np.linspace(.088,.939,n)+rng.normal(0.,.009,n)
        ang=z*tau*rng.uniform(6.1,10.87)+rot0+rng.normal(.0,.102,n)
        z+=.027*np.sin(2.21*ang+rot0)+.019*np.cos(.77*ang)
        r=radius(z,ang)*rng.uniform(.816,1.054,n)
        p1=coords(r,ang,z)
        front=(.65+.35*np.cos(ang-az))**1.49
        power=brightness*rng.uniform(.139,.782,n)*front
        self.bulbs(p1,self.spectrum(n,kind),power,.00672*h,shimmer=.228,bias=1.27)
        n=max(3,int(size*.484))
        t=.093+.811*rng.uniform(.0,1.,n)**1.42
        a=rng.uniform(-1.669,1.669,n)+az
        p2=coords(radius(t,a)*rng.uniform(.81,1.096,n),a,t)
        self.bulbs(p2,self.spectrum(n,'joy'),brightness*rng.uniform(.52,1.123,n),.0094*h,shimmer=.289,bias=1.076)
        if star:
            self.star(base+V(lean*h,0.,h*1.016),.066*h,beads=3,power=.267*brightness,tone=gold)
            self.bulbs(base+V(lean*h,0.,h*1.016),ivory,brightness*2.17,.0182*h,shimmer=.121,bias=1.162)
        self.mode=before
    def garland(self,a,b,count,sag,power,near,kind):
        rng=self.rng
        n=int(np.linalg.norm(b-a)/.143)
        tt=np.linspace(0.,1.,n,endpoint=True)
        spans=np.clip((tt*count).astype(int),0,count-1)
        t=tt*count-spans;drop=rng.uniform(.81,1.13,count)[spans]
        q=line3(a,b,tt)-col(4.*t*(1.-t)*sag*drop+.069*np.sin(50*tt))*Z
        needles=q+rng.normal(0.,[.086,.078,.113],(len(q),3))
        self.bulbs(needles,[.052,.181,.061],power*.0239,.148,bias=1.584)
        lamps=q[1::2]+rng.normal(.0,[.024,.011,.068],(len(q[1::2]),3))
        self.bulbs(lamps,self.spectrum(len(lamps),kind),rng.uniform(.348,.973,len(lamps))*power,.066,shimmer=.123,bias=1.631)
        for c in line3(a,b,np.linspace(.0,1.,count+1)):
            direction=normalize(b-a)
            for sign in [-1,1]:
                prev=c
                shift=.067*.024
                for u,dn in [(sign*.12,.041),(sign*.28,.103),(sign*.356,.089),(sign*.376,-.03),(sign*.214,-.091)]:
                    p0=c+direction*u+Z*(dn-shift)
                    self.bulbs(p0,scarlet,power*.157,.072,bias=1.584)
                for length in (.12,.24,.33):
                    self.bulbs(c+direction*(length*.49*sign)-Z*length,scarlet,power*.137,.082,bias=1.54)
            self.bulbs(c+Z*.055,honey,power*.561,.139,bias=1.54)
    def facade(self,b):
        name=b['name']
        c,t,tri=block(b)
        self.blocks.append(tri)
        if name=='12 / Roof in the foreground':return
        p=self.perch
        self.rng=np.random.default_rng(stable(name))
        rng=self.rng
        dd=np.linalg.norm((c-v([1.45,.465,.60] if p else [-26.,-1216.,-116.])))
        u=normalize(t[1]-t[0]);side=normalize(t[3]-t[0]);fl=-side
        w=b['wide'];d=b['deep'];height=b['top']-b['base']
        k=int(name[-2:]) if name.startswith('12 / Meridian ') else -1
        hero=name.startswith('Exchange ')
        near=p and dd<322.
        mid=p and dd<594.
        # The two blocks supporting the animal have distinct decorations, shared across cuts.
        if hero:
            west='West' in name
            center=.5*(t[0]+t[1])+1.37*fl
            if west:
                self.crystal(center-Z*50.,18.69,u,.498 if p else .259,candle)
                for offset in (.413,-.413):
                    top=center+w*offset*u-Z*3.
                    self.wire(top,top-124*Z,2.28,power=.317 if p else .116,radius=.24,kind='gold',prob=.9,bias=1.96)
            else:
                self.star(center-Z*43.,16.51,u,7,.547 if p else .252,ivory)
        if not (p and dd>470. and abs(c[0])>dd*.61):
            # Random interior lamps and residual room glow, with only a few red/green windows.
            rows=max(2,int(height/3.63)); cols=max(3,int(w/3.41))
            n=int(np.clip(rows*cols*.218,6,131))
            ir=rng.integers(0,rows,n);ic=rng.integers(0,cols,n)
            q=t[0]+col((ic+.54)*w/cols)*u-col((ir+.55)*height/rows)*Z+fl*.344
            tone=self.spectrum(n,'joy' if rng.random()<.39 else 'gold')
            self.bulbs(q,tone,rng.uniform(.017,.147,n)*(.857 if p else .716),rng.uniform(.31,.69,n),bias=.626)
        if not p:
            if not hero and rng.random()<.461 and 'Beacon' not in name:return
        elif k==-1 and not hero and rng.random()<.527:return
        # Allow some silhouettes to stay dark. Use verticality selectively, without tracing a wire frame.
        kind=rng.choice(['gold','gold','joy','gold','pine','cranberry'])
        if k in (3,12,16,23):kind='gold'
        if k in (5,18,21):kind='joy'
        if k in (4,19,15):kind='cranberry'
        if k==6:kind='pine'
        if hero:kind='gold' if 'West' in name else 'cranberry'
        base_power=(.756 if near else .532 if mid else .369) if p else .214
        if k in (18,16,19):base_power*=1.14
        if not p:base_power*=rng.uniform(.69,1.181)
        dl=.78 if near else 1.19 if mid else 2.11 if p else 3.15
        # Stagger the installation styles to match the scale of each parapet.
        style=int(rng.integers(0,6))
        if k in (4,5,6,3,12):style=1
        if k in (0,11,15):style=2
        good=(k in (3,4,5,6,12,11,16,15) or hero or rng.random()>.188)
        for e0,e1,norm0 in [(0,1,fl),(1,2,u),(0,3,-u)]:
            cam=v([1.,.498,0.]) if p else v([-26.,-1216.,-116.])
            if np.dot(cam-t[e0],norm0)<-.34:continue
            a,bb=t[e0]+norm0*.739+Z*.713,t[e1]+norm0*.739+Z*.713
            if not good:continue
            L=np.linalg.norm(bb-a)
            if near and style in (1,2):
                count=int(round(L/8.51))
                hh=1.43 if k!=3 else 1.155
                a0=a-.566*Z;bb0=bb-.566*Z
                if k!=4:
                    self.garland(a0,bb0,count,hh,base_power,True,kind)
                if k in (4,5,12):self.wire(a+.066*Z,bb+.066*Z,.541,.0,base_power*.42,.082,'gold',icicle=5,bias=1.32)
            else:
                if style in (0,3,4) and not hero:
                    self.wire(a,bb,dl,0.,base_power,.13 if near else .201,kind,prob=.93,bias=1.31)
                else:
                    self.wire(a-Z*.831,bb-Z*.831,dl,1.51 if mid else 1.29,base_power,.157 if mid else .268,kind,pieces=max(2,round(L/13.)),prob=.93,bias=1.71)
            if style in (2,3,4) or hero or k in (3,4,5,12):
                pill=a-Z*2.6
                self.wire(pill,pill-Z*min(height*.66,63.),dl*1.36,power=base_power*.559,radius=.147 if p else .41,kind=kind,prob=.946,bias=2.04)
            if p and near and k in (5,12,6):
                lower=np.maximum(-3.1,-height*.084)
                self.wire(a+lower*Z,bb+lower*Z,.991,0.,.0037,.371,honey,bias=1.28,shimmer=0.)
        if p and k in (3,5,6,12,15,16):
            a=t[0]+w*.489*u+fl*1.22
            if k==3:
                self.wreath(a+u*5.87-Z*5.06,2.631,u,fl,.653)
            if k==5:self.star(a-13.684*Z,4.08,u,6,.653,candle)
            if k==6:self.crystal(a-13.058*Z,4.731,u,.466,gold)
            if k==12:
                self.wreath(.56*t[0]+.44*t[3]-u*.856-32.371*Z,5.577,side,-u,1.06)
            if k==16:self.crystal(a-17.5*Z,10.3,u,.51)
            if k==15:self.star(a-9.5*Z,6.51,u,5,.64,ivory)
        if p and k in (3,5,12,15,17):
            # Small roof terraces. Keep their vegetation below the silhouette of the moth.
            if k==3:
                for z0,h0 in [(.128,6.69),(.187,4.12),(.865,4.71)]:
                    self.mini(t[0]+u*(w*z0)+side*5.3+Z*.113,h0,'joy',.781,star=False)
            if k in (5,12,15,17):
                self.mini(t[0]+u*w*.212+side*7.+Z*.129,12.91 if k!=15 else 17.32,'gold' if k in (15,12) else 'joy',1.01)

    def road(self):
        self.rng=np.random.default_rng(3519)
        rng=self.rng
        # Overhead stars on the arterial road down to the water.
        for k,y in enumerate(np.arange(182.,518.,34.8)):
            a=V(41.67,y,-108.461);b=V(66.34,y,-108.461)
            self.wire(a,b,.451,3.06,.816,.112,'gold',bias=1.01)
            self.wire(a,b,.403,2.42,.54,.107,'cranberry' if k%3==0 else 'gold',bias=1.032)
            c=(a+b)*.5-Z*3.457
            if k%3==2:self.crystal(c,2.098,power=.553,tone=candle)
            else:self.star(c,2.219,beads=4,power=.664,tone=ivory)
            for pt in [a,b]:
                self.bulbs(pt,honey,2.17,.221,shimmer=.1)
                self.wire(pt-Z*.8,pt-Z*7.56,.41,power=.487,radius=.115,kind='joy',bias=.821)
            for x in (40.12,67.86):
                self.mini(V(x,y+5.,-119.64),float(rng.uniform(4.82,8.5)),'joy',1.023,star=False)
            for x in (43.5,64.36):
                self.bulbs(V(x,y,-119.58),honey,.082,2.3,mode=3,bias=1.31)
        for j,x in enumerate([41.84,66.27]):
            self.wire(V(x,157.,-113.),V(x,540.,-113.),.756,1.7,.512,.139,'gold',pieces=21)
        # The railing is at the back, clear of the fan housings, behind the real tree.
        y=76.92
        for side in [0,1]:
            a,b=([V(-36.,y,-34.68),V(10.94,y,-34.68)] if side==0 else [V(10.94,49.,-34.68),V(10.94,y,-34.68)])
            L=np.linalg.norm(b-a)
            count=round(L/5.)
            self.wire(a,b,.239,.831,.977,.056,'gold',pieces=count,shimmer=.121,bias=1.98)
            self.wire(a-.39*Z,b-.39*Z,.243,.811,.332,.056,'joy',pieces=count,bias=1.944)
            self.wire(a-Z*1.78,b-Z*1.78,.201,.0,.454,.059,'pine',bias=1.574)
            self.wire(a-Z*1.855,b-Z*1.855,.111,.0,.096,.088,pine,bias=1.721)
            for p in line3(a,b,np.linspace(0.,1.,count+1)):
                self.wire(p+.163*Z,p-2.29*Z,.086,power=.069,radius=.044,kind=honey,shimmer=0.,bias=1.94)
                self.bulbs(p+.177*Z,candle,1.46,.13,shimmer=.057,bias=1.94)
                self.bulbs(p-Z*2.485,honey,.077,.551,mode=3,bias=1.88)
        # One warm low uplight at the base of the cooling tower.
        self.bulbs(V(-19.72,69.02,-36.7),honey,.003,.289,mode=3,bias=1.731)
    def pier(self):
        self.rng=np.random.default_rng(1582)
        self.mode=1
        rng=self.rng
        # Public promenade. The larger trees occupy plazas behind the quay wall. 
        for x,h,tt in [(-667.,27.,'gold'),(-509.,40.7,'joy'),(-326.,71.3,'gold'),(-287.,26.,'joy'),
                        (-153.,28.9,'gold'),(99.,29.1,'gold'),(262.,64.8,'joy'),(418.,32.,'gold'),(591.,49.2,'gold')]:
            self.mini(V(x,13.3,-115.94),h,tt,1.226 if h>50 else .884)
        # Sparse light cones around the lower promenade with cool, unlit intervals.
        xs=np.arange(-918.,792.,29.76)
        for k,x in enumerate(xs[:-1]):
            z=-104.54+rng.uniform(-.68,.68)
            nextx=xs[k+1]
            t1=V(x,1.514,z);t2=V(nextx,1.514,z)
            if k%8 not in (5,6):self.wire(t1,t2,1.736,rng.uniform(2.29,4.09),.923,.253,'gold' if k%5 else 'cranberry',shimmer=.061,bias=1.266)
            self.bulbs(t1,candle,1.89,.54,bias=1.16)
            self.wire(t1-Z*.974,t1-10.3*Z,.973,power=.441,radius=.366,kind='pine' if k%3==0 else 'joy',bias=1.454)
            if rng.random()<.41 and min(abs(x-n) for n in [-326.,-153.,99.,262.,418.])>21.:
                self.mini(V(x+15.,7.,-116.),rng.uniform(11.81,21.728),'joy',.741,star=False)
        for n in range(16):
            x=-857.+n*95.
            a=V(x,-3.924,-116.32);b=a+X*rng.uniform(41.,87.)
            self.wire(a,b,2.43,.0,.545,.29,'gold' if n%3 else 'joy',prob=.83)
        # The second set follows the measured transforms of the passenger ferry.
        self.mode=2
        self.wire(V(-16.55,-4.32,3.618),V(14.58,-4.32,3.618),.729,.54,.762,.096,'joy',pieces=5)
        a=V(5.478,.45,13.536)
        self.wire(a,V(16.,-.014,3.13),.751,.625,.957,.093,'gold')
        self.wire(a,V(-6.,-.029,8.95),.759,.348,.811,.098,'gold')
        self.wire(V(-5.92,-.027,8.953),V(-18.92,-1.03,3.524),.816,.577,.663,.099,'joy')
        self.star(a+.31*Z,1.272,beads=3,power=.77,tone=gold)
        self.wreath(V(-12.69,-4.276,5.997),1.188,X,-Y,.579)
        self.bulbs(V(18.69,-.32,4.13),scarlet,2.437,.263)
        self.mode=0
    def make(self):
        buildings=json.loads((W/f'roofs{self.film}.json').read_text(encoding='utf8'))
        for b in buildings:
            if b['center'][1]<15. or b['top']<=b['base']:continue
            self.facade(b)
        if self.perch:self.road()
        else:self.pier()
        return np.vstack(self.lamps),np.concatenate(self.blocks).astype('f')
if __name__=='__main__':
    for s in 'AC':
        p,b=Fixtures(s).make()
        print(s,len(p),b.shape,np.unique(p[:,11],return_counts=True))
        np.savez(W/f'lights{s}.npz',points=p,architecture=b)

