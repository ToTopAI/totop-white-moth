"""Tidal reach. Short-crested deep-water wind waves sampled on a rig-independent mesh.
No camera-space warps. The hull, foam, ripples and their mirror images are real Cycles geometry.
"""
from base import *
import city
from liftoff import WORLD
WATER=-120.
BERTH=A([-94.,-921.,WATER])
SPEED=4.39
RIPPLE=[(44.,.098,.86),(27.,.071,2.06),(21.,.064,1.27),(16.8,.044,2.663),
    (11.39,.039,1.77),(8.07,.028,.32),(5.57,.021,2.514),(4.62,.017,1.031),
    (3.117,.013,.587),(2.341,.009,2.101),(1.936,.0073,1.339),(1.362,.00572,.371),
    (.916,.00314,2.266),(.626,.0019,.936),(.487,.00161,1.914),(.364,.001276,.617)]
def wavelengths():
    sr=np.random.default_rng(1991)
    for L,h,theta in RIPPLE:
        k=tau/L;omega=sqrt(9.81*k)
        u=cos(theta);v=-sin(theta)
        yield k,h,u,v,omega,sr.uniform(-pi,pi)
def waveamp(x,y,L,h,derivative=False):
    dist=np.maximum(1.,y-WORLD[1])
    # Keep the wave field band-limited across a mesh that is much denser by the observer.
    a=np.clip((L/dist-.0271)/.0471,0.,1.)
    a*=a*(3.-2.*a)
    return h*(.861+.139*np.sin(.0071*x+.0234*y))*(a if not derivative else a)
def water_elev(x,y,t):
    a=0
    for k,h,u,v,w,phi in wavelengths():
        p=k*(x*u+v*y)+phi-w*t
        a+=waveamp(x,y,tau/k,h)*np.sin(p)
    return a
def channel():
    ma,nt=mat('09 | water • blue-black tidal reach')
    ns=new(nt,'NewGeometry')
    p=ns.outputs['Position']
    # The microfacets move in two directions, crossing the longer geometric swells.
    def current(start,rate,sc,amt):
        v=new(nt,'VectorMath');v.operation='ADD'
        put(v.inputs[0],p)
        keys(v.inputs[1],'default_value',[(time,A(start)+A(rate)*time) for time in [-1.,25.]])
        return noise(nt,v.outputs[0],sc,3,.614,amt)
    dark=current((-8.31,1.7,3.2),(-.21,.497,.018),1.013,.46)
    coat=current((11.67,-5.,.56),(.226,.618,.0),4.36,.32)
    wind=current((.32,5.7,.073),(-.36,.428,.0),12.67,.213)
    rip=bump(nt,dark,.63,.054)
    swell=bump(nt,coat,.382,.0127,rip)
    nor=bump(nt,wind,.188,.0043,swell)
    f=new(nt,'Fresnel',IOR=1.333,Normal=nor).outputs[0]
    gloss=remap(nt,coat,.20,.83,.028,.071)
    n=new(nt,'BsdfGlossy',Roughness=gloss,Color=(.827,.936,.978),Normal=nor).outputs[0]
    bottom=mix(nt,dark,(.0016,.00431,.00712),(.0117,.0215,.0261))
    trans=emit(nt,bottom,.77)
    fac=remap(nt,f,.014,1.,.079,.945)
    ma.diffuse_color=(.025,.047,.064,1)
    return finish(ma,blend(nt,fac,trans,n))
def swells():
    # Geometric sampling is finest near the quay, with a second high resolution zone under the boat.
    xaxis=np.linspace(-1.16,1.16,466)
    d=np.sort(np.r_[np.geomspace(2.41,1235.,363),np.linspace(259.,326.,62)])
    y=WORLD[1]+d
    xx,yy=np.meshgrid(xaxis,y,indexing='xy')
    xx=xx*d[:,None]+WORLD[0]
    start=np.stack((xx,yy,np.full_like(xx,WATER)),axis=-1)
    ocean=mesh('Water / Gerstner surface',start,grid(*xx.shape,False,True),channel(),smooth=True)
    ocean.visible_shadow=False;ocean.visible_diffuse=False
    # Two orthogonal basis fields per wave. Interpolation remains editable at every wave number.
    for j,(k,h,u,v,omega,phi) in enumerate(wavelengths()):
        size=waveamp(xx,yy,tau/k,h)
        phase=k*(xx*u+v*yy)+phi
        a=np.cos(phase);b=np.sin(phase)
        dh=.514
        ca=np.stack((-dh*u*a,-dh*v*a,b),-1)*size[:,:,None]
        sa=np.stack((-dh*u*b,-dh*v*b,-a),-1)*size[:,:,None]
        T=np.arange(-.36,24.401,1./min(18.,max(6.,omega*1.52)))
        for name,field,fn in [('cos',ca,np.cos),('sin',sa,np.sin)]:
            delta(ocean,'Wind sea • %d %s'%(j+1,name),start+field,list(zip(T,fn(omega*T))))
    stamp('Wave field',len(ocean.data.vertices),'vertices')
def vessel():
    sr=np.random.default_rng(3112)
    c=city
    ivory=basic('09 | funnel • off white',(.581,.567,.421),.48,.137)
    gun=basic('09 | deck green',(.023,.084,.072),.38,.48)
    navy=basic('09 | dark paint',(.013,.027,.038),.318,.296,Coat_Weight=.42,Coat_Roughness=.108)
    brick=basic('09 | copper antifoul',(.211,.033,.021),.48,.15)
    green=luminous('09 | starboard',(.047,.977,.412),8.51)
    white=luminous('09 | white running',(.78,.918,1),6.8)
    lamp=[luminous('09 | saloon '+str(i),t,power) for i,(t,power) in enumerate([
        ((1.,.583,.218),2.69),((1.,.748,.382),1.63),((1.,.471,.174),1.18),((1.,.629,.31),2.74),
        ((.5,.738,.927),3.61),((.392,.613,.743),1.24),((.84,.784,.563),.25)])]
    boat=hub('Passenger ferry • 15.8 km/h',BERTH,None,2.)
    b=Blocks()
    def box(x,y,z,w,d,h,m):
        b.add(BERTH+[x,y,z],(w,d,h),m)
    def line(n,a,b,r,m):
        pipe(n,[BERTH+A(a),BERTH+A(b)],r,m,boat,8,1)
    # Flared hull with red waterline, fender and small raised foredeck.
    xx=np.linspace(-20.83,20.91,83)[:,None]
    l=xx/20.94
    lengthwise=np.minimum(1.,np.sqrt(np.maximum(0.,1.-np.abs(l)**4)))
    bow=np.clip((l-.439)/.59,0.,1.)
    stern=np.clip((-l-.694)/.32,0.,1.)
    sec=A([[-.1,-1.625],[.66,-1.12],[.836,-.362],[.926,.279],[1.,1.997],[1.02,2.153],[1.018,2.41],[1.,2.536]])
    narrow=1.-.68*bow**2-.23*stern**2
    for side in (-1,1):
        half=lengthwise*narrow*4.53
        rho=side*sec[None,:,0]*half
        z=sec[None,:,1]+1.093*bow**2+.35*stern**2
        x=xx+np.clip(z-1.,-1.9,2.)*(.261*bow-.137*stern)
        verts=BERTH+np.stack((x,rho,z),axis=-1)
        mi=np.tile([0,0,1,2,3,3,4],len(xx)-1)
        mesh('Hull / '+str(side),verts,grid(*x.shape,False,side==1),[navy,brick,navy,c.dark,ivory],mi,boat,True)
    vs=BERTH+np.stack((np.repeat(x[:,-1:],2,1),np.hstack([-rho[:,-1:],rho[:,-1:]]),np.repeat(z[:,-1:],2,1)),2)
    mesh('Foredeck',vs,grid(len(x),2),gun,parent=boat)
    for side in [-1,1]:
        y=side*4.16
        for j in range(5):
            xx=-15.45+j*6.67
            f=spher('Ferry / fender',BERTH+[xx,y,1.64],(.476,.471,.79),navy,boat,res=12)
        for k in range(18):
            x=-16.68+k*1.84
            box(x,y,3.12,.057,.079,.969,ivory)
        for zz in [3.06,3.53]:line('Deck rail',(-16.68,y,zz),(14.71,y,zz),.046,ivory)
    for deck,(h,x0,x1,y,bridge) in enumerate([(2.48,-15.98,13.84,3.273,False),(5.52,-10.1,8.826,3.052,True)]):
        box((x0+x1)*.5,0,h+1.337,x1-x0,2*y,2.703,ivory)
        box((x0+x1)*.5,0,h+.88,x1-x0+.02,2*y+.09,.303,gun)
        box((x0+x1)*.5,0,h+2.86,x1-x0+1.4,2*y+1.02,.239,gun)
        box((x0+x1)*.5,0,h+2.938,x1-x0+1.32,2*y+.96,.121,ivory)
        for side in [-1,1]:
            for i,x in enumerate(np.arange(x0+.757,x1-.296,1.532)):
                frame=lamp[int(sr.choice([4,5,6] if bridge else [0,1,2,3,6]))]
                if sr.random()<.146:frame=navy
                box(x,side*(y+.038),h+1.678,1.26,.138,1.318,navy)
                box(x,side*(y+.117),h+1.745,1.101,.059,1.093,frame)
                box(x+.242,side*(y+.163),h+1.718,.046,.052,1.168,navy)
            for x in [x0+.19,x1-.21]:
                box(x,side*(y+.257),h+1.42,.141,.164,2.79,gun)
        for k in range(-2,3):
            box(x1+.029,1.026*k,h+1.714,.173,.869,1.08,lamp[4 if bridge else 2])
    for i in range(2):
        box(-5.716+i*4.9,0.,8.66,2.22,4.261,.724,ivory)
        box(-5.716+i*4.9,0.,9.086,2.03,4.134,.117,c.dark)
        box(-12.139,(-1 if i==0 else 1)*2.47,7.164,1.4,.972,3.254,gun)
        box(-12.15,(-1 if i==0 else 1)*2.47,8.92,1.39,.961,.482,brick)
    line('Mast',(5.69,.45,8.41),(5.36,.45,13.96),.13,ivory)
    line('Aerial',(5.68,.45,11.54),(2.68,.45,11.54),.091,ivory)
    line('Jackstay',(-6.,0,8.87),(5.41,.45,13.51),.031,c.dark)
    line('Foreguy',(5.41,.45,13.51),(16.,0,3.09),.023,c.dark)
    for q,m in [((5.36,.45,13.992),white),((8.11,-3.41,8.61),green),((-18.9,-.88,3.128),white),((18.613,-.111,3.852),lamp[2])]:
        spher('Deck light',BERTH+A(q),(.223,.211,.24),m,boat,res=14)
    b.bake('Ferry / lights, windows and deck gear',boat,.017)
    # Lights are rigged to the hull, and illuminate the moving wave field.
    for j,(x,z,col,energy) in enumerate([(9.,4.81,(1.,.573,.243),251.),(-9.,5.39,(1.,.572,.218),198.),(5.41,8.3,(.33,.765,1.),174.)]):
        pt=BERTH+[x,-4.1,z]
        ob=light('D / deck washes '+str(j),pt,pt+[.5,.12,-5.],energy,col,4.12,rect=.67)
        setparent(ob,boat)
    path=[];tilt=[]
    for t in np.arange(-.5,24.55,1./12.):
        path.append((t,BERTH+[SPEED*t,.48*sin(.21*t-.3),.105*sin(t*1.32+.53)+.062*sin(t*2.31)]))
        tilt.append((t,(radians(.98*sin(1.47*t-.92)),radians(-.57+.35*sin(.974*t)),radians(.83*cos(.21*t-.3)))))
    keys(boat,'location',path);keys(boat,'rotation_euler',tilt)
    return boat

def wake():
    # A pair of divergent wave trains and a very short frothy wake. Dynamic crest vertices follow
    # the same finite Fourier field as the surface below them, rather than sliding on a flat card.
    m,nt=mat('09 | wake • beaten silver')
    p=new(nt,'NewGeometry').outputs['Position']
    n=noise(nt,p,4.18,4,.61,.5)
    co=mix(nt,remap(nt,n,.24,.69),(.066,.112,.157),(.687,.87,.926))
    finish(m,pri(nt,co,.263,.02,Emission_Color=co,Emission_Strength=.126,Normal=bump(nt,n,.48,.054)))
    crest,nt=mat('09 | wake • oily blue')
    n=noise(nt,new(nt,'NewGeometry').outputs['Position'],2.,3)
    finish(crest,new(nt,'BsdfGlossy',Roughness=.073,Color=(.749,.887,.906),Normal=bump(nt,n,.138,.0071)).outputs[0])
    sr=np.random.default_rng(1218)
    for side in [-1.,1.]:
        for j in range(3):
            length=63. if j==0 else 52.-(j-1)*11
            d,q=np.meshgrid(np.linspace(.0,1.,127),np.linspace(-1.,1.,12),indexing='ij')
            broken=sr.normal(.0,.061,size=d.shape)
            strip=18.71-j*9.-d*length
            width=(.49+1.63*d)*(1. if j==0 else .713)
            spread=3.22+d*length*(.28 if j<2 else .11)
            if j==0:spread-=2.936*np.exp(-30.*d)
            if j==2:spread+=2.63
            def at(t):
                phase=.658*t-8.4*d
                jitter=np.sin(7.*phase+d*23.)+.3*np.sin(d*126.+t*2.67)
                x=BERTH[0]+strip+SPEED*t
                y=BERTH[1]+side*(spread+q*width+.127*jitter)+.35*sin(t*.21-.3)
                tail=(1.-d**1.12)
                ampl=(.59 if j==0 else .274)*tail*np.exp(-4.37*(q+.162*jitter)**2)
                z=WATER+water_elev(x,y,t)+ampl*(.867+.19*jitter+broken)-.139
                return np.stack((x,y,z),2)
            times=np.arange(-.5,24.6,.25)
            mats=np.where((sr.random((126,11))<.39*(1-d[:-1,:-1])) if j>0 else (sr.random((126,11))<.73-.61*d[:-1,:-1]),0,1)
            b=mesh('Kelvin wake '+str(j),at(times[0]),grid(127,12,False,side>0),[m,crest],mats.ravel(),smooth=True)
            b.visible_diffuse=False;b.visible_shadow=False
            for k,t in enumerate(times[1:],1):
                delta(b,'Hull wake %03d'%k,at(t),[(t-.25,0.),(t,1.),(t+.25,0.)])
            linear(b.data.shape_keys)
def shore():
    import city as c
    basalt=c.weather('Quay • black basalt',(.058,.067,.073),True)
    for j in range(5):
        # A narrow wet corner at bottom left on a low-angle shoreline view.
        x=WORLD[0]-.84-1.07*j
        y=WORLD[1]+2.51+.31*j
        z=-118.483-.147*j
        block('Lower slipway • return',(x,y-1.21,z-.884),(1.056,2.83,1.766),basalt,.038)
        block('Lower slipway • coping',(x,y+.187,z), (1.048,.377,.126),c.deck,.018)
def build():
    root=collection('10 | Tidal reach • 潮汐江面')
    collection('10.1 | River, near quay • 江面近岸',root)
    swells();shore()
    collection('10.2 | Last run • 末班渡轮',root)
    vessel();wake()
