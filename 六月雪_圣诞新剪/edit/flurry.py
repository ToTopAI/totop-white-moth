"""World-space snowfall pass for the two original moving 3D shots.
A dry scale is shed by a measured piece of moving membrane, inherits some speed,
then entrains into its wake. Lofted scales near the camera are a separate volume.
"""
from pathlib import Path
import numpy as np, cv2, math, numba as nb
from math import exp,sqrt,cos,sin,floor,ceil,pi
ROOT=Path(__file__).resolve().parents[1]
cv2.setNumThreads(4)
def smooth(a,b,t):
    u=np.clip((t-a)/(b-a),0.,1.)
    return u*u*(3.-2.*u)
def project(P,q):
    n=q@P[:,:3].T+P[:,3]
    n[...,:2]/=np.maximum(1.e-4,n[...,2:])
    return n
@nb.njit(cache=True,fastmath=True)
def triangles(zb,P,q):
    h,w=zb.shape; sc=w/1080.
    pt=np.empty((3,3),np.float64)
    for i in range(q.shape[0]):
        ok=True
        for k in range(3):
            x,y,z=q[i,k]
            zz=P[2,0]*x+P[2,1]*y+P[2,2]*z+P[2,3]
            if zz<5.:ok=False;break
            pt[k,0]=(P[0,0]*x+P[0,1]*y+P[0,2]*z+P[0,3])*sc/zz-.5
            pt[k,1]=(P[1,0]*x+P[1,1]*y+P[1,2]*z+P[1,3])*sc/zz-.5
            pt[k,2]=1./zz
        if not ok:continue
        ax,ay,az=pt[0];bx,by,bz=pt[1];cx,cy,cz=pt[2]
        l=max(0,ceil(min(ax,bx,cx)));r=min(w-1,floor(max(ax,bx,cx)))
        t=max(0,ceil(min(ay,by,cy)));b=min(h-1,floor(max(ay,by,cy)))
        if r<l or b<t:continue
        bx-=ax;by-=ay;cx-=ax;cy-=ay;bz-=az;cz-=az
        d=bx*cy-by*cx
        if abs(d)<1e-7:continue
        for j in range(t,b+1):
            for x in range(l,r+1):
                s=((x-ax)*cy-(j-ay)*cx)/d
                n=((j-ay)*bx-(x-ax)*by)/d
                if s>=0. and n>=0. and s+n<=1.:
                    dep=1./(az+s*bz+n*cz)
                    if dep<zb[j,x]:zb[j,x]=dep
def cells(n,a,b):
    x=np.arange(n*a*b).reshape(n,a,b)
    y=np.stack([x[:,:-1,:-1],x[:,1:,:-1],x[:,1:,1:],x[:,:-1,1:]],-1).reshape(-1,4)
    return y[:,[0,1,2,2,3,0]].reshape(-1,3)
class Geometry:
    def __init__(self,film):
        self.film=film; self.perch=film=='A'
        d=np.load(ROOT/f'work/volume_{film}.npz')
        for k in d.files:setattr(self,k,d[k])
        self.beg=int(self.frame[0])
        self.big=self.labels.tolist().index('Notum')
        self.head=self.labels.tolist().index('Cranium')
        self.surfaces=cells(4,57,27)
        u,v=np.meshgrid(np.linspace(0,np.pi,15),np.linspace(0,2.*np.pi,22),indexing='ij')
        self.unit=np.stack([np.sin(u)*np.cos(v),np.sin(u)*np.sin(v),np.cos(u)],axis=-1)[None,:,:,:]
        self.body_faces=cells(len(self.labels),15,22)
        self.coat=np.array([1.14 if lab=='Cranium' else 1.18 if lab=='Notum' else 1.09 if 'Eye ' not in lab else .994 for lab in self.labels],dtype='f')
    def depth(self,i):
        # Perspective-correct conservative visibility at 1/3 resolution.
        z=np.full((640,360),90000.,'f'); p=self.P[i]
        if self.blocks.size:triangles(z,p,self.blocks)
        pts=self.wings[i].reshape(-1,3)[self.surfaces]
        triangles(z,p,pts)
        body=self.shell[i,:,None,None,:]+self.radii[i,:,None,None,:]*self.unit*self.coat[:,None,None,None]
        triangles(z,p,body.reshape(-1,3).astype('f')[self.body_faces])
        return z
    def sample(self,t,w,u,v):
        f=np.clip(t*24.-self.beg,1.,len(self.frame)-2.001);k=f.astype(int)
        x=u*56.; y=v*26.
        a=x.astype(int);b=y.astype(int)
        h=(x-a)[:,None];r=(y-b)[:,None]
        def one(j):
            g=self.wings
            return (g[j,w,a,b]*(1.-h)+g[j,w,a+1,b]*h)*(1.-r)+(g[j,w,a,b+1]*(1.-h)+g[j,w,a+1,b+1]*h)*r
        p=one(k);q=one(k+1)
        return p+(q-p)*(f-k)[:,None],(q-p)*24.
    def attached(self,t,ch):
        f=np.clip(t*24.-self.beg,1.,len(self.frame)-2.001);k=f.astype(int)
        p=self.shell[k,ch];q=self.shell[k+1,ch]
        return p+(q-p)*(f-k)[:,None],(q-p)*24.
def capped(v,c):
    return v*np.minimum(1.,c/np.maximum(np.linalg.norm(v,axis=1),.00001))[:,None]
class Shed:
    def __init__(self,g):
        self.g=g; a=g.perch
        rng=np.random.default_rng(112533 if a else 529142)
        # Rupture fronts are delayed toward the tip. Each release has a distinct width and force.
        self.hits=np.array([19.77,20.978,22.084,23.087,24.088] if a else [12.97,15.21,17.047,18.81])
        n=58400 if a else 89300
        q=rng.choice(len(self.hits),n,p=([.298,.198,.215,.246,.043] if a else [.365,.268,.252,.115]))
        side=rng.choice(2,n,p=[.564,.436] if a else [.514,.486])
        self.sgn=2.*side-1.
        # Clumping along the dry margin, with a smaller release from crown and shoulder.
        group=rng.integers(0,454,n)
        u=np.clip(rng.uniform(.068,.758 if a else .897,454)[group]+rng.normal(0,.045,n),.055,.969)
        v=np.clip(rng.gamma(1.35,.034,n),.001,.29)
        w=side+np.where(rng.random(n)<.119,2,0)
        part=rng.choice(3,n,p=[.877,.094,.029])
        t=self.hits[q]-(.155 if a else .229)+side*.028
        t+=(u-.31)*(.271 if a else .454)+rng.normal(0,.098 if a else .221,n)+rng.exponential(.084 if a else .175,n)
        t+=rng.normal(0,.05 if a else .123,454)[group]
        t[part==2]-=.063
        # Residual scales from the previous downstroke are still aloft on the riverside cut.
        if a:
            t[q==0]-=.073
        else:
            prior=(q==0)&(rng.random(n)<.42)
            t[prior]=np.clip(rng.normal(12.113,.171,prior.sum()),11.93,12.547)
        self.t=t
        p,v0=g.sample(t,w,u,v)
        for j,idx in [(1,g.big),(2,g.head)]:
            sel=part==j;m=int(sel.sum())
            body,bv=g.attached(t[sel],idx)
            angle=rng.uniform(-.13,1.48,m)
            s=self.sgn[sel]; rad=136. if j==1 else 57.
            # A grazing plume off the sides of the collar and the tuft between antennae.
            off=np.stack([s*np.cos(angle),rng.normal(-.41,.249,m),np.sin(angle)],axis=-1)
            off/=np.linalg.norm(off,axis=1)[:,None]
            p[sel]=body+rad*off*rng.uniform(.97,1.149,(m,1))
            vv=off*rng.uniform(106,488,(m,1))
            vv[:,2]=vv[:,2]*.524-134.
            v0[sel]=bv+vv
        self.start=p+rng.normal(0,[5.5,4.9,4.3],(n,3))
        self.kick=capped(v0*np.array([.18,.21,.256]),279. if a else 324.)
        self.kick[:,1]-=rng.uniform(44.,188.,n)
        self.kick[:,0]+=self.sgn*rng.uniform(12.,90.,n)
        self.kick[:,2]-=rng.normal(83. if a else 59.,39.,n)
        self.flow=rng.normal(0,[25.,22.,27.],(n,3))
        self.flow[:,0]+=self.sgn*rng.uniform(-9.,46.,n)+21.
        self.flow[:,1]-=rng.uniform(38.,152.,n)
        self.flow[:,2]-=rng.uniform(74.,157.,n)
        if not a:
            self.flow[:,2]-=16.+q*14.
            self.flow[:,1]-=16.+q*11.
        self.rate=rng.uniform(.62,1.34,n)
        self.seed=rng.uniform(0.,2*np.pi,n)
        self.spread=rng.normal(1.,.37,n)
        self.osc=rng.lognormal(1.852,.438,n)
        self.size=np.clip(rng.lognormal(.025,.681,n),.235,4.864)
        self.size*=np.where(part==0,1.03,.708)
        self.density=rng.uniform(.289,1.03,n)
        self.turn=rng.uniform(4.,11.9,n)
        self.life=rng.uniform(2.54,5.71,n)
        self.shade=rng.uniform(.622,.985,n)
        self.texture=rng.uniform(0,2*np.pi,n)
    def positions(self,t,j):
        age=np.maximum(0.,t-self.t[j])
        y=age*self.rate[j]
        slip=.44*(1.-np.exp(-age/.44))
        p=self.start[j]+slip[:,None]*self.kick[j]+y[:,None]*self.flow[j]
        sig=self.sgn[j]
        q=self.seed[j]
        gate=1.-np.exp(-age*4.53)
        w=(.011*self.start[j,0]+.022*self.start[j,2]+q*.162)+1.94*y
        rad=(12.+14.*age)*gate*self.spread[j]
        p[:,0]+=rad*np.sin(w)+5.3*gate*np.cos(q+y*3.12)
        p[:,1]+=rad*np.cos(w+.51*sig)+5.7*gate*np.sin(q+y*2.5)
        p[:,2]+=rad*.67*np.sin(w+sig*1.56)+gate*self.osc[j]*np.sin(2.73*y+q)-4.83*y*y
        for k in self.hits:
            if k>t+.18: break
            m=(self.t[j]<k-.491)
            # An older trail rolls outwards and down as the next gust arrives.
            g=smooth(k+.042,k+.597,t)
            p[m,1]-=g*27.;p[m,2]-=g*32.
            p[m,0]+=g*(5.4+sig[m]*12.3)
        return p
    def draw(self,i,t,zbuf,screen,view=None):
        g=self.g if view is None else view; a=g.perch
        j=np.flatnonzero((self.t<=t)&(self.t+self.life>t))
        if view is not None:j=j[self.t[j]<24.]
        if not j.size:return
        age=t-self.t[j]
        p=self.positions(t,j)
        q=project(g.P[i],p)
        mask=(q[:,0]>-28.)&(q[:,0]<1108)&(q[:,1]>-34.)&(q[:,1]<1954)&(q[:,2]>84.)&(p[:,2]>-122.)
        j=j[mask];q=q[mask];p=p[mask];age=age[mask]
        if not j.size:return
        d=q[:,2]
        step=.44
        prev=project(g.P[i]-(g.P[i]-g.P[i-1])*step,self.positions(t-step/24.,j))
        vec=q[:,:2]-prev[:,:2]
        flutter=self.turn[j]*age+self.seed[j]
        amp=.24+.76*np.abs(np.sin(flutter))
        radius=self.size[j]*(1074./d)*(.82+.237*amp)
        fade=smooth(0.,.168,age)*smooth(0.,.995,self.life[j]-age)*smooth(-118.,-21.,p[:,2])
        # Broad intermittent illumination beneath each wing. Far scales are dim through the mist.
        light=(.841+.133*np.cos(.019*p[:,0]+.0067*p[:,2]+1.2*t))*self.shade[j]
        alpha=fade*amp*self.density[j]*(.69 if a else .804)*np.exp(-np.clip(d-920.,0.,2600.)*.000339)
        if view is not None:alpha*=.94*smooth(26.624,24.605,t)
        radius=np.clip(radius,.14,9.8)
        sheet=np.column_stack([q,radius,alpha,vec,light,flutter,self.texture[j],.91+amp*.06,np.full(len(j),.445)])
        paint(screen,zbuf,sheet.astype('f'),0)
class LocalAir:
    def __init__(self,g):
        self.g=g;a=g.perch
        self.zero=19.5 if a else 12.625
        # Sheet positions are distributed in an actual volume, well in front of the animal.
        # A small existing fall is pushed into the camera by the first pressure wave.
        rng=np.random.default_rng(70036 if a else 93182)
        n=7650 if a else 11900
        self.n=n
        band=rng.choice(4,n,p=[.039,.254,.338,.369])
        d=np.exp(rng.uniform(np.log(np.array([1.25,3.78,10.,32.]))[band],np.log(np.array([3.78,10.,32.,146.]))[band]))
        self.d=d
        self.home=g.C[round(self.zero*24.)-g.beg]
        self.init=np.stack([rng.uniform(-1.47,1.06,n)*d,d,rng.uniform(-.95,3.78 if a else 4.4,n)*d],axis=1)
        self.phase=rng.uniform(-np.pi,np.pi,n)
        self.rot=rng.uniform(1.3,5.17,n)
        self.texture=rng.uniform(.0,np.pi*2,n)
        self.flutter=rng.uniform(3.72,11.13,n)
        self.speed=np.clip(rng.lognormal(.069,.476,n),.41,2.7)+d*rng.uniform(.024,.142,n)
        self.side=rng.uniform(-.221,.413,n)+d*rng.uniform(.007,.056,n)
        self.spin=rng.normal(.975,.385,n)
        self.strength=rng.uniform(.42,1.37,n)
        self.scale=np.clip(rng.lognormal(-4.562,.49,n),.0034,.0264)*(1.+.034*d)
        self.scale*=1.336 if a else 1.097
        self.alpha=rng.uniform(.49,1.28,n)
        self.variance=rng.random(n)
        self.polar=rng.uniform(.65,1.,n)
        self.timeline=[(.143,.83),(1.48,.68),(2.61,.739),(3.62,1.43)] if a else [(.53,.46),(2.83,1.),(4.59,.894),(5.617,1.435),(6.661,.588)]
    def pos(self,t,j):
        ph=self.phase[j];d=self.d[j]
        q=self.init[j].copy()
        r=self.rot[j]*t+ph
        amp=(.072+.00597*d)*self.spin[j]
        # Gusts are rounded impulses. Sheets drift sideways while fluttering.
        roll=0.; sw=0.
        for k,a in self.timeline:
            a*=smooth(k-.109,k+.689,t)
            roll+=a;sw+=a*cos(.97*k)
        fall=roll*(.14+.039*d)*self.strength[j]
        q[:,0]+=self.side[j]*t+amp*np.sin(r)+fall*(.56+.496*np.sin(.188*d+ph))+sw*(.148+.0093*d)
        q[:,1]+=amp*np.cos(r*.884+ph)-self.strength[j]*(.205+.009*d)*t-fall*.721
        q[:,2]-=self.speed[j]*t+amp*.61*np.cos(1.62*r)+fall
        return q+self.home
    def draw(self,i,t,zbuf,screen):
        local=t-self.zero; a=self.g.perch
        j=np.arange(self.n)
        p=self.pos(local,j);P=self.g.P
        q=project(P[i],p)
        m=(q[:,2]>.69)&(q[:,0]>-40.)&(q[:,0]<1120.)&(q[:,1]>-40.)&(q[:,1]<1960.)
        if not a:m &=p[:,2]>-120.06
        q=q[m];p=p[m];j=j[m];d=q[:,2]
        step=.399
        prev=project(P[i]-(P[i]-P[i-1])*step,self.pos(local-step/24.,j))
        vec=q[:,:2]-prev[:,:2]
        # Two fronts of entrained powder closer to the lens, delayed relative to the distant motion.
        time=local-.26*(q[:,1]/1920.-.38)
        if a:
            show=.155+.499*smooth(.073,.601,time)+.194*smooth(1.41,2.07,time)+.163*smooth(2.42,3.61,time)
        else:
            show=.518+.091*smooth(.37,1.18,time)+.116*smooth(2.713,3.473,time)+.27*smooth(4.68,5.93,time)
        show=smooth(-.135,.143,show-self.variance[j])
        spin=local*self.flutter[j]+self.phase[j]
        flutter=.199+.801*np.abs(np.sin(spin))
        lum=(.921+.11*np.sin(self.phase[j]+local*2.81))*self.polar[j]
        cloud=.77+.13*np.sin(.012*q[:,0]+.005*q[:,1]-local*2.)+.11*np.cos(q[:,1]*.0036+local*.73)
        alpha=self.alpha[j]*show*flutter*(1.56 if a else 1.594)*smooth(.71,1.27,d)*cloud
        if not a:alpha*=smooth(-120.,-119.53,p[:,2])
        radius=np.minimum(13.83,self.scale[j]*1065./d)
        # Foreground softness is optical, not a flat blur on the whole pass.
        sigma=.416+3.34/d**1.36+.056*radius
        sheet=np.column_stack([q,radius,alpha,vec,lum,spin,self.texture[j],.32+.664*flutter,sigma])
        paint(screen,zbuf,sheet.astype('f'),1)

@nb.njit(cache=True,fastmath=True)
def paint(screen,depth,rows,local):
    h,w,_=screen.shape
    rati=w/1080.
    for n in range(rows.shape[0]):
        px,py,z,r,a,dx,dy,yl,phi,seed,aspect,sigma=rows[n]
        if a<.002:continue
        if not local:
            iz=min(639,max(0,int(py/3)))
            ix=min(359,max(0,int(px/3)))
            vis=0.
            for j in range(max(iz-1,0),min(640,iz+2)):
                for k in range(max(ix-1,0),min(360,ix+2)):
                    vis+=min(1.,max(0.,.5+(depth[j,k]-z)/12.))
            a*=vis/9.
            if a<.003:continue
        x=px*rati-.5;y=py*rati-.5
        # Approximate the covariance of a rotating soft flake integrated over a 145–158 degree shutter.
        radius=r*rati
        angle=seed+phi*.47
        vx=cos(angle);vy=sin(angle)
        shutter=rati*rati/12.
        rr=radius*radius*.29;rry=rr*aspect*aspect
        sig2=(sigma*rati)**2+.138
        sxx=rr*vx*vx+rry*vy*vy+sig2+dx*dx*shutter
        syy=rr*vy*vy+rry*vx*vx+sig2+dy*dy*shutter
        sxy=(rr-rry)*vy*vx+dx*dy*shutter
        det=sxx*syy-sxy*sxy
        amp=a*1.47*rr*aspect/sqrt(det)
        if amp<.003:continue
        # Axial blur conserves optical mass, never brightens a stretched streak.
        x0=max(0,ceil(x-2.925*sqrt(sxx)));x1=min(w-1,floor(x+2.925*sqrt(sxx)))
        y0=max(0,ceil(y-2.925*sqrt(syy)));y1=min(h-1,floor(y+2.925*sqrt(syy)))
        if x0>x1 or y0>y1:continue
        ix=syy/det;iy=sxx/det;xy=-2.*sxy/det
        for iy0 in range(y0,y1+1):
            ry=iy0-y;xyy=xy*ry;y2=ry*ry*iy
            for ix0 in range(x0,x1+1):
                rx=ix0-x
                val=rx*(ix*rx+xyy)+y2
                if val>8.54:continue
                if local and radius>1.73:
                    # Irregular plates on the occasional large in-focus flake, diffused at the lens.
                    xx=(rx*vx+ry*vy)/radius
                    yy=(vy*rx-vx*ry)/radius
                    und=.152*cos(3.24*xx+seed)*sin(2.58*yy+phi)+.112*sin(2.02*xx+3.21*yy-seed)
                    val*=1.+und*min(1.,radius/(sigma*rati*2.3))
                weight=amp*exp(-.5*val)
                screen[iy0,ix0,0]+=weight
                screen[iy0,ix0,1]+=weight*yl

@nb.njit(cache=True,fastmath=True)
def expose(pixels,scatter,air,lut):
    h,w,_=pixels.shape
    for y in range(h):
        for x in range(w):
            a=scatter[y,x,0]
            b=scatter[y,x,1]
            mist=air[y,x]
            d=1.-exp(-a)
            v=b/(a+1.e-6)
            for k in range(3):
                orig=lut[pixels[y,x,k],k]
                orig+=mist*max(0.,(142.+k*19.)-orig)
                # Pale moonlit surfaces take on blue in deep shadow.
                tone=min(253.,(227.+13.*k)*v+5.)
                if a>1e-5:
                    # Partial linear light gives a highlight without a glowing halo.
                    orig=.49*(orig+d*(tone-orig))+.51*sqrt(orig*orig*(1.-d)+d*tone*tone)
                pixels[y,x,k]=min(255,max(0,int(orig+.5)))
class Volume:
    def __init__(self,film):
        self.geo=Geometry(film)
        self.shed=Shed(self.geo)
        self.near=LocalAir(self.geo)
        self.carry=None if film=='A' else Shed(Geometry('A'))
        v=np.arange(256)
        xs=[0,7,15,28,50,78,104,139,177,215,238,255]
        ys=[0,7,16,31,58,93,125,163,197,229,244,255] if film=='A' else [0,7,16,31,57,88,119,156,193,227,244,255]
        self.lut=np.column_stack([np.interp(v,xs,ys)]*3).astype('f')
    def frame(self,f,pixels,diagnostic=0):
        t=f/24.; i=f-self.geo.beg
        h,w=pixels.shape[:2]
        z=self.geo.depth(i)
        screen=np.zeros((h,w,2),'f')
        if self.carry is not None and f<366:self.carry.draw(i,24.+(f-303)/24.,z,screen,self.geo)
        self.shed.draw(i,t,z,screen)
        sm=cv2.resize(screen[:,:,0],(135,240),interpolation=cv2.INTER_AREA)
        haze=cv2.GaussianBlur(sm,(0,0),3.5)
        haze=np.clip(.29*haze,0.,.164)
        if diagnostic:
            print(f,'far',np.round([screen[:,:,0].mean(),np.max(screen[:,:,0]),haze.max(),(screen[:,:,0]>.066).mean()],4),end=' ')
        self.near.draw(i,t,z,screen)
        if diagnostic:
            print('all',np.round([screen[:,:,0].mean(),(screen[:,:,0]>.12).mean()],4),flush=True)
        airmist=cv2.resize(haze,(w,h),interpolation=cv2.INTER_LINEAR)
        expose(pixels,screen,airmist,self.lut)
        return pixels

