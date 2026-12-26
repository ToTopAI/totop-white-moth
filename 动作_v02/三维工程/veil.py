"""Volumetric schools of drifting scales. All silhouettes and self-occlusions come from
the camera-space depth of actual geometry. Emission is sampled directly at the moving folded wing.
"""
from base import *
def pigments():
    global motes
    motes=[]
    for j,power in enumerate([.26,.56,.88,1.29,2.2,4.13]):
        ma,nt=mat('05 | aragonite sparkle '+str(j));nosample(ma)
        nn=new(nt,'NewGeometry');n=nn.outputs['Normal']
        dot=vecn(nt,'DOT_PRODUCT',n,(-.58,-.4,.71))
        val=remap(nt,dot,-.4,.86,.29,1.)
        glow=mul(nt,val,power)
        c=(.766,.892,1.) if j!=2 else (1.,.924,.768)
        b=pri(nt,(.842,.789,.661),.316,.14,Emission_Color=c,Emission_Strength=glow,Coat_Weight=.285,Coat_Roughness=.174)
        motes.append(finish(ma,b))
def system(name,count,fn,sizes,albedo,times,seed=77326):
    sr=np.random.default_rng(seed)
    rot=sr.uniform(0,tau,count);speed=sr.uniform(1.21,5.48,count)
    short=sr.uniform(.26,.73,count)
    phase=sr.uniform(0,tau,count)
    def pos(t):
        p,sz=fn(t)
        u=rot+t*speed+.751*np.sin(1.832*t+phase)
        v=phase+.98*np.sin(1.27*t+rot)
        s=(sizes*np.maximum(.0001,sz))[:,None]
        along=np.stack((np.cos(u),np.sin(v)*np.sin(u),np.cos(v)*np.sin(u)),1)*s
        across=np.stack((-np.sin(u),np.sin(v)*np.cos(u),np.cos(v)*np.cos(u)),1)*short[:,None]*s
        return np.stack([p-.56*along-.3*across,p+.36*along-.547*across,p+.451*along+.514*across,p-.47*along+.248*across],axis=1)
    ob=mesh(name,pos(times[0]),np.arange(count*4).reshape(-1,4),motes,albedo)
    ob.visible_diffuse=False;ob.visible_glossy=False;ob.visible_transmission=False;ob.visible_shadow=False
    ob.visible_volume_scatter=False
    for j,t in enumerate(times[1:],1):
        nxt=times[j+1] if j+1<len(times) else t+.5
        delta(ob,name[:6]+' %06.3f'%t,pos(t),[(times[j-1],0.),(t,1.),(nxt,0.)])
    linear(ob.data.shape_keys)
    if times[0]>.5:
        keys(ob,'hide_render',[(0,True),(times[0]-.01,False)])
        keys(ob,'hide_viewport',[(0,True),(times[0]-.01,False)])
    return ob
def corridor():
    sr=np.random.default_rng(537)
    n=10480
    age=sr.uniform(-.463,1.03,n)
    shift=sr.normal(0,1,(n,3))
    phase=sr.uniform(0,tau,n)
    agevar=sr.uniform(.76,1.29,n)
    sizes=np.clip(sr.lognormal(-.32,.55,n),.119,1.55)
    a=sr.choice(6,n,p=[.108,.247,.287,.201,.108,.049])
    def fn(t):
        q=age+agevar*(t/54.)
        span=14.2+8.*np.sin(10.*q+1.67)
        u=phase+t*.44
        px=-334+q*351+18*np.sin(q*9.15+.74)+4.38*np.sin(t*.68+q*18)+shift[:,0]*span+3.73*np.cos(u*1.13)
        py=796-558*q+22.*np.cos(7.48*q)+shift[:,1]*29.+1.68*np.sin(u)
        pz=227.-q*315+8.21*np.sin(q*18.61-.27*t)+shift[:,2]*12.36+2.94*np.cos(phase+.51*t)
        amp=np.clip(np.minimum(q*18.,(1-q)*16.),0,1)*(.96-.69*np.clip(q,0,1))
        return np.stack([px,py,pz],1),amp
    return system('05.1 / The falling ribbon',n,fn,sizes,a,np.arange(-.5,24.6,.5))
def veil_near():
    sr=np.random.default_rng(250)
    n=1320
    lane=sr.uniform(.0,1.,n)
    d=sr.uniform(8,160,n)
    dr=sr.normal(0,1,(n,3));ph=sr.uniform(0,6.28,n)
    age=sr.uniform(-1.39,.98,n);freq=sr.uniform(.6,1.44,n)
    sz=np.clip(sr.lognormal(-2.65,.51,n),.018,.207)
    a=sr.choice(6,n,p=[.29,.31,.192,.124,.05,.034])
    def fn(t):
        f=age+(t/19.48)*freq
        s=np.sin(t*.81+ph)
        x=d*(-.375+.498*f)+dr[:,0]*(.034*d+1.94)+.937*np.sin(t*.51+d*.016)+.68*s
        y=d+1.43*np.sin(2.*ph+.381*t)
        z=d*(.291-.843*f)+dr[:,2]*2.66+.41*np.cos(t*.84+ph)
        amp=np.clip(np.minimum(f,1-f)*9.,0,1)*(.7+.3*s)
        return np.stack([x,y,z],1),amp
    system('05.2 / Above the parapet',n,fn,sz,a,np.arange(-.5,24.51,.25))
def particles_close():
    sr=np.random.default_rng(31258)
    n=204
    d=sr.uniform(3.,17.,n)
    offset=sr.normal(0,.11,n)
    v=sr.uniform(.78,1.49,n)
    ph=sr.uniform(.0,tau,n)
    sz=np.clip(sr.lognormal(-4.31,.441,n),.006,.033)
    a=sr.choice(6,n,p=[.27,.33,.18,.11,.08,.03])
    time=sr.uniform(-4.,24.,n)
    def fn(t):
        f=(t-time)*v
        x=d*(-.301+offset)+f*.831+.264*np.sin(t*1.44+ph)
        y=d+.165*np.sin(1.42*t+ph)
        z=.362*d-.946*f+.083*np.sin(3.456*t+ph)
        a=np.clip(np.minimum(f,11.-f),0,1)*np.clip((t-1.17)*1.45,0,1)
        return np.stack([x,y,z],1),a
    system('05.3 / Close eddies',n,fn,sz,a,np.arange(-.25,24.51,.16666667))
def gust():
    sr=np.random.default_rng(2907)
    # Record actual vertex coordinates on the animated, frayed lower margin.
    S=bpy.context.scene
    ob=bpy.data.objects['W • hindwing / down & membrane']
    ns=35220
    us=sr.uniform(.196,.561,ns)
    t0=19.89+.521*(.561-us)/.381+sr.uniform(.0,1,ns)**2.15*2.39
    sub=np.clip((sr.gamma(1.27,7.65,ns)),0,39).astype(int)
    ti=np.round((t0-19.5)*8).astype('i')
    ids=(np.round(us*250).astype('i')*216+sub)
    loc=np.zeros((ns,3),'f')
    for j in sorted(np.unique(ti)):
        t=19.5+j*.125
        f=fr(t);S.frame_set(int(f),subframe=f-int(f))
        o=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        points=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',points.ravel())
        m=A(o.matrix_world);rows=(ti==j)
        loc[rows]=points[ids[rows]]@m[:3,:3].T+m[:3,3]
    S.frame_set(1)
    loc+=sr.normal(0,(1.91,4.14,3.93),(ns,3))
    loc[:,1]-=9.6
    rate=sr.uniform(.51,1.31,ns)
    ph=sr.uniform(0,tau,ns)
    noise=sr.normal(0,1,(ns,3))
    a=sr.choice(6,ns,p=[.025,.075,.159,.215,.315,.211])
    sz=np.clip(sr.lognormal(.151,.514,ns),.191,2.97)
    # Air starts by lifting the fine dust outward. Gravity and the downwash follow.
    def fn(t):
        f=np.maximum(.0,t-t0)
        st=np.minimum(1.,f*3.9)
        w=f*rate
        x=loc[:,0]+w*22.1+7.4*np.sin(w*1.31+us*24.)*st+noise[:,0]*(w*3.61)+np.cos(ph+w*1.97)*w*1.74
        y=loc[:,1]-w*25.5+noise[:,1]*(f*5.22)+3.1*np.cos(w*1.91+ph)*st
        z=loc[:,2]+3.*np.sin(2.3*w+us*19.)*st-21.4*w-4.292*w*w+noise[:,2]*(2.41*f)+2.37*st*np.cos(ph+1.94*w)
        return np.stack([x,y,z],1),st*(.78+.24*np.cos(2.47*w+ph))
    system('05.4 / Release from the west hindwing',ns,fn,sz,a,np.arange(19.5,24.42,.20833333))
def build():
    root=collection('05   |   Ten thousand scales • 鳞粉')
    pigments()
    corridor();veil_near();particles_close();gust()
