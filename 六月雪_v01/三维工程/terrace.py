"""Wet stone parapet, working corrugated soffit, balustrade, rain drop and real water reflection."""
from base import *
H=-.30
xy=A([.07793,.60503])
def reflective():
    ma,nt=mat('01 | Rainwater • sky reflection')
    p=new(nt,'NewGeometry').outputs['Position']
    height=noise(nt,p,34,3,.54)
    gn=bump(nt,height,.024,.00015)
    rough=remap(nt,height,.19,.85,.00018,.0041)
    wind=new(nt,'Value').outputs[0]
    keys(wind,'default_value',[(0.,0),(.749,.0),(.806,.14),(1.12,.35),(1.79,.75),(2.45,1.11),(3.52,.85)])
    direction=new(nt,'NewGeometry').outputs['Normal']
    z=new(nt,'SeparateXYZ',Vector=direction).outputs['Z']
    wet=remap(nt,z,.993,1.,.052,1)
    color=mix(nt,wet,(.066,.096,.127),(.81,.928,.99))
    color=mix(nt,mul(nt,.63,wind),color,(.07,.13,.18),'MULTIPLY')
    a=new(nt,'BsdfGlossy',Color=color,Roughness=add(nt,rough,mul(nt,wind,.131)),Normal=gn)
    return finish(ma,a.outputs[0])
def minerals(name,base,metal=False):
    ma,nt=mat('01 | '+name)
    p=new(nt,'NewGeometry').outputs['Position']
    u=noise(nt,p,8.7,5,.62,.36)
    v=noise(nt,p,194.,3,.577,.83)
    worldc=noise(nt,p,911.,3,.593)
    wet=remap(nt,u,.399,.542)
    r=mix(nt,wet,(.422,.422,.422),(.136,.136,.136))
    b=bump(nt,v,.24,.00091,bump(nt,u,.27,.0029))
    col=mix(nt,remap(nt,add(nt,u,mul(nt,v,.72)),.487,1.342),base,tuple(i*.13 for i in base))
    c=mix(nt,remap(nt,worldc,.62,.747,.0,.28),col,(.518,.507,.541))
    return finish(ma,pri(nt,c,r,.84 if metal else .137,Normal=b,Coat_Weight=.43 if metal else .25,Coat_Roughness=.107))
def damp(name):
    ma,nt=mat('01 | '+name)
    q=pri(nt,(.341,.54,.69),.068,.52,Coat_Weight=.71,Coat_Roughness=.031)
    return finish(ma,q)
def dispersion():
    # Radial Hankel expansion for the dispersive capillary/gravity impulse in 8 mm of water.
    k=np.linspace(9.,287.,174)
    r=np.linspace(.0,.495,1917)
    x=r[:,None]*k[None,:]
    u=np.minimum(x,10.)
    f=term=np.ones_like(x)
    for i in range(1,26):
        term=(-.25*u*u/(i*i))*term
        f=f+term
    u=np.maximum(x,6.)
    wave=np.sqrt(2./(np.pi*u))*(np.cos(u-np.pi*.25)*(1.-9./(128.*u*u))+np.sin(u-np.pi*.25)*(1./(8.*u)-225./(3072.*u**3)))
    bessel=np.where(x<9.63,f,wave)
    omega=np.sqrt((9.81*k+.000073*k**3)*np.tanh(.0082*k))
    spectrum=k**1.75*np.exp(-.5*(k/93.)**2)/omega
    spectrum/=spectrum.sum()
    def profile(t,R):
        if t<=.00001:return np.zeros_like(R)
        g=spectrum*np.sin(omega*t)*np.exp(-t*(.71+.000031*k*k))
        h=-.0132*(bessel@g)
        return np.interp(R,r,h,left=h[0],right=0.)
    return profile
def pool():
    # Radial topology around the actual reflecting point. Clamp each spoke inside the stone basin.
    phi=np.linspace(0,tau,253,endpoint=False)
    dx=np.cos(phi);dy=np.sin(phi)
    R=np.minimum(np.where(dx>=0,(.756-xy[0])/dx,(-.696-xy[0])/dx),np.where(dy>=0,(.959-xy[1])/np.maximum(dy,.0000001),(.191-xy[1])/np.minimum(dy,-.0000001)))
    rr=np.arange(323,dtype=float)[:,None]
    a=np.minimum(R,.41)
    r=np.where(rr<276,.000008+(a-.000008)*(rr/276.)**1.139,a+(R-a+.000003)*(rr-276)/46.)
    x=xy[0]+r*dx;y=xy[1]+r*dy
    base=.000003*np.cos(x*70.+y*13.)+.000004*np.cos(x*30.-y*16.)
    profile=dispersion()
    warp=1+.008*np.sin(32.*x-18.*y)+.009*np.sin(66.*y+3.1*x)
    def height(t):
        if t<=0:return base.copy()
        ripple=profile(t,r*warp)+.23*profile(t-.251,r*warp)
        splash=np.exp(-(r/(.00694+.004*t))**2)*(.024*math.exp(-((t-.082)/.036)**2))
        side=np.exp(-((r-.016)/.0083)**2)*.0067*math.exp(-((t-.044)/.028)**2)
        # A scale lands and two much smaller drainage beads cross the fading impulse.
        q2=np.sqrt((x-.183)**2+(y-.49)**2)
        q3=np.sqrt((x+.088)**2+(y-.761)**2)
        q4=np.sqrt((x-.068)**2+(y-.586)**2)
        rings2=.13*profile(t-.382,q2*warp)
        rings3=.18*profile(t-.861,q3*warp)
        rings4=.014*profile(t-.486,q4)
        turbulence=.000153*np.sin(x*72.+t*5.6)*np.cos(y*43.-t*4.3)*smooth(.28,1.11,t)
        disturbed=(rings2+rings3+rings4+turbulence)
        return base+(splash+side+ripple+disturbed)*(1.0-np.clip((r-.319)/.069,0,1))
    vs=np.stack((x,y,H+base),2)
    surface=mesh('Reflection | capillary front',vs,grid(*x.shape,True),reflective(),smooth=True)
    # Sampling at half frames during the impulsive stage avoids a frozen concentric normal map.
    times=list(np.arange(0,21)/48.)+list(np.arange(11,49)/24.)+[2.12]
    for j,t in enumerate(times[1:],1):
        pts=np.stack((x,y,H+height(t)),2)
        delta(surface,'Ripple / %04d ms'%round(1000*t),pts,[(.75+times[j-1],0),(.75+t,1),(.75+(times[j+1] if j+1<len(times) else 2.29),0)])
    linear(surface.data.shape_keys)
    return surface
def droplet(ice):
    seed=np.random.default_rng(610)
    p=(xy[0],xy[1],H)
    d=spher('Eave | last drop',(0,0,0),(.00415,.00406,.00613),ice,res=30)
    keys(d,'location',[(.18,(p[0]+.009,p[1],.84)),(.50,(p[0]+.005,p[1],.55)),(.715,(p[0]+.00036,p[1],H+.126)),(.75,p),(.781,(p[0],p[1],H-.18))])
    keys(d,'scale',[(0,(1,1,1)),(.746,(1,1,1)),(.76,(.003,)*3)])
    gl=moth_water()
    # A scalloped crown and polished return jet at real scale.
    ang=np.arange(152)*tau/152.
    e=np.cos(ang*11+.03)*.49+.3*np.cos(ang*6.012+.3)+.213*np.cos(ang*15.13+.15)
    t=np.linspace(0,1,13)[:,None]
    r=.009+.009*t+.008*t*t+.0016*np.sin(ang*6.96-.13)*t
    zz=-.002+.0172*t**1.18+.0081*np.power(t,3)*e
    q=np.stack((r*np.cos(ang),r*np.sin(ang),zz),2)
    a=mesh('Crown | transient liquid sheet',q,grid(*r.shape,True),gl,smooth=True)
    a.location=p
    keys(a,'scale',[(.724,(.001,)*3),(.742,(.018,.018,.01)),(.777,(.682,.682,.79)),(.793,(.98,.98,1.)),(.828,(1.41,1.41,.404)),(.854,(1.54,1.54,.054)),(.871,(.0001,)*3)])
    for i in range(22):
        alpha=i*tau/22.+seed.uniform(-.132,.132);sz=seed.uniform(.00046,.00143)
        vel=seed.uniform(.277,.53);ht=seed.uniform(.47,1.013)
        a=spher('Ballistic spray %02d'%i,(0,0,0),(sz,sz,sz*1.16),ice,res=10)
        def at(t):
            x=.006+vel*t
            return (xy[0]+x*cos(alpha),xy[1]+x*sin(alpha),H+.003+ht*t-4.9*t*t)
        keys(a,'location',[(.751+t,at(t))for t in np.arange(0,.24,.013)])
        keys(a,'scale',[(.74,(.001,)*3),(.778,(1.,)*3),(.751+2*ht/9.8,(.81,)*3),(.765+2*ht/9.8,(.001,)*3)])
    jet=spher('Worthington jet',(0,0,0),(.0043,.0046,.007),ice,res=20)
    keys(jet,'location',[(.8,p),(.85,(*xy,H+.029)),(.89,(*xy,H+.047)),(.936,(*xy,H+.046)),(.998,(*xy,H+.018)),(1.027,p)])
    keys(jet,'scale',[(.79,(.001,)*3),(.871,(.86,)*3),(.993,(.72,)*3),(1.031,(.001,)*3)])
def moth_water():
    return basic('01 | Dark beads on rain slate',(.071,.113,.152),.076,.53,Coat_Weight=.82,Coat_Roughness=.033,IOR=1.333)
def drift():
    m=basic('01 | White scale • a broken comb',(.847,.808,.696),.436,.075,Sheen_Weight=.53,Emission_Color=(.664,.801,1),Emission_Strength=.196)
    rib=basic('01 | White scale • ridge',(.82,.782,.658),.385,.092,Emission_Color=(.49,.62,.77),Emission_Strength=.032)
    rho=np.random.default_rng(611)
    def flake(n,length,width):
        u,v=np.meshgrid(np.linspace(0,1,32),np.linspace(-1,1,26),indexing='ij')
        w=width*(.077+.933*np.sin(u*2.311)**.69)
        x=w*v
        y=length*((u-.52)+(.045*np.cos(v*20.75)-.13*(v**2)-.11*np.exp(-((v-.31)/.13)**2))*u**10)
        z=length*(.031*(np.sin(5*x/width+y/length)*.31+v**2)+.022*np.sin(5.61*u)+.009*np.sin(v*31)*u)
        q=np.stack([x,y,z],-1)
        ob=mesh(n,q,grid(*u.shape),m,smooth=True)
        for k in [4,9,13,17,22]:
            p=q[::4,k,:]
            pipe(n+' / barb',p,[.000041]*len(p),rib,ob,5,2)
        return ob
    for k,(start,duration,sz,x0,y0) in enumerate([(.725,.511,.025,.068,.586),(1.21,.741,.026,.024,.727),(1.75,.498,.015,.174,.785),(2.16,.911,.027,-.079,.692)]):
        f=flake('Near scale %d'%(k+1),sz,sz*rho.uniform(.15,.232))
        rot=rho.uniform(.6,2.85)
        times=np.r_[np.linspace(-.45,0,4),np.linspace(.031,1.13,29),np.arange(1.2,4.8,.32)]
        loc=[];spin=[]
        for q in times:
            t=start+q*duration
            u=max(0,1-q)
            a1=x0-u*.17+.024*sin(u*13.2)*u+.067*max(q-1,0)
            a2=y0+.022*sin(9.1*u)*u+.032*max(q-1,0)
            a3=H+.000712+.394*u**1.182
            loc.append((t,(a1,a2,a3)))
            spin.append((t,((1.51*sin(17*u+rot)+.86)*min(u*4,1),u*.6*sin(8*u),rot+u*7.+.2*sin(q*2.77))))
        keys(f,'location',loc);keys(f,'rotation_euler',spin)
def build():
    root=collection('03  |  equipment terrace • 积水的檐下')
    zinc=minerals('Powder-coated rail',(.056,.068,.082),True)
    steel=minerals('Nickel trim',(.285,.304,.338),True)
    stone=minerals('Basalt',(.082,.094,.115))
    slate=minerals('Rough ledge',(.187,.195,.202))
    ice=basic('01 | refracting beads',(.612,.795,.834),.04,.034,Transmission_Weight=.834,Coat_Weight=.61,Coat_Roughness=.037,IOR=1.333)
    collection('03.1  |  trough and handrail • 黑石水台',root)
    block('Sill / basin floor',(0,.562,H-.043),(1.482,.8,.072),stone,.006)
    block('Sill / lip',(0,.987,H-.019),(4.31,.094,.0591),stone,.0048)
    block('Sill / silver arris',(0,1.029,H+.0045),(4.32,.012,.017),steel,.0017)
    block('Sill / near',(0,.115,H-.041),(4.31,.179,.097),stone,.0075)
    for x in [-1.42,1.485]:
        block('Sill / granite',(x,.562,H-.02),(1.472,.809,.054),stone,.005)
    block('Spandrel',(0,.85,-.912),(4.31,.246,1.092),slate,.009)
    block('Floor',(0,-1.07,-1.525),(5.,4.62,.232),slate,.03)
    # A brushed top rail, separated from the pool so that the reflected ray remains unobstructed.
    for x in [-1.29,-.376,.489,1.354,2.219]:
        block('Post',(x,.681,-.0025),(.054,.064,.65),zinc,.004)
        block('Post / cap',(x,.681,.292),(.071,.081,.057),steel,.004)
        block('Post / flange',(x,.679,H+.014),(.097,.103,.029),zinc,.003)
    pipe('Wet balustrade',[(-2.22,.676,.340),(2.22,.676,.340)],[.0258,.0258],zinc,sides=46,sub=1)
    pipe('Balustrade / channel',[(-2.22,.670,.307),(2.22,.670,.307)],.0061,steel,sides=16,sub=1)
    for x in [-1.29,-.376,.489,1.354,2.219]:
        pipe('Flanged coupling',[(x-.043,.676,.340),(x+.042,.676,.340)],.0287,zinc,sides=30,sub=1)
    # Battered return at the end of a building canopy. Genuine occlusion controls the reveal.
    block('Soffit / edge',(-2.561,-.73,1.177),(5.88,4.93,.151),zinc,.005)
    block('Soffit / glass trim',(-2.561,1.745,1.112),(5.888,.073,.058),steel,.004)
    for j in range(12):
        block('Soffit / rib',(.289-j*.185,-.69,1.091),(.046,4.904,.041),zinc,.0044)
    block('Soffit / cap',(.365,-.663,1.156),(.055,4.87,.187),zinc,.007)
    block('Soffit / cap highlight',(.369,-.667,1.070),(.068,4.882,.018),steel,.0034)
    for k in range(6):
        block('Rain seam',(-.39,-.56+k*.381,1.069),(1.49,.024,.013),steel,.0013)
    # Soffit trim. Grazing return light is confined to the underside of the canopy.
    block('Soffit / drip channel',(-.622,1.692,1.081),(1.933,.038,.030),steel,.0037)
    block('Soffit / edge return',(-.622,1.705,1.062),(1.928,.017,.013),zinc,.0028)
    for xx in np.arange(-1.076,.33,.107):
        spher('Soffit / flush fastener',(xx,1.676,1.077),(.007,.008,.006),steel,res=14)
    for yy in [1.401,1.453,1.511]:
        block('Soffit / shallow crossbar',(-.44,yy,1.069),(1.572,.019,.027),steel,.0028)
    sr=np.random.default_rng(38027)
    for j in range(71):
        xx=sr.uniform(-.625,.394)
        size=sr.uniform(.0016,.0056)
        spher('Dripping seam',(xx,1.698,1.056),(size,size,size*sr.uniform(1.,1.92)),ice,res=10)
    lamp=light('Soffit / zinc catch',(-.651,1.249,.79),(-.166,1.631,1.094),.841,(.49,.729,1),.213,rect=.057)
    lamp.visible_glossy=False
    lamp=light('Soffit / spill',(.314,1.57,.818),(-.285,1.593,1.071),.496,(.79,.578,.387),.23,rect=.089)
    lamp.visible_glossy=False
    lamp=light('Soffit / wet gradient',(-.46,1.083,.884),(-.26,1.647,1.058),.223,(.58,.741,1.),.4,rect=.071)
    lamp.visible_glossy=False
    # Shorter, lower canopy. The reflected line of sight clears the protruding catch along its edge.
    for canopy in list(bpy.context.scene.objects):
        if canopy.name.startswith(('Soffit /','Rain seam','Dripping seam')):
            canopy.location+=V((0,-.667,-.213))
    # Water beads
    rho=np.random.default_rng(972)
    pts=[];faces=[]
    for i in range(684):
        x=rho.uniform(-.866,1.34);rad=min(.0041,rho.lognormal(-6.73,.566))
        if i<384:
            y=rho.uniform(.945,1.016);z=H+.0105
            angles=[0.,.36,.74,1.27,1.564]
            c=np.stack((np.cos(np.arange(10)*tau/10),np.sin(np.arange(10)*tau/10),np.zeros(10)),1)
            q=[rad*(cos(t)*c+[0,0,.61*sin(t)])+[x,y,z] for t in angles]
        else:
            phi=rho.uniform(-1.395,1.01);y=.676-.0257*cos(phi);z=.340+.0257*sin(phi)
            c=np.stack((np.cos(np.arange(10)*tau/10),np.zeros(10),np.sin(np.arange(10)*tau/10)),1)
            q=[rad*(cos(t)*c+[0,-.56*sin(t),.22*sin(t)])+[x,y,z] for t in [0.,.36,.74,1.27,1.564]]
        pts.append(q);faces.append(grid(5,10,True,True)+i*50)
    mesh('Hundreds of clinging beads',np.vstack(pts),np.vstack(faces),ice,smooth=True)
    collection('03.2  |  reflection • 檐水同一只蛾',root)
    pool();droplet(ice);drift()
    # Shielded, out-of-shot practicals create reflections in the droplets and brushed metal.
    light('Spill / cold stairwell',(-.475,.034,.445),(.05,.739,-.196),1.14,(.473,.748,1),.371,rect=.169).visible_glossy=False
    light('Spill / security amber',(.835,.51,.457),(.08,.684,-.236),.548,(1,.543,.261),.119,rect=.073).visible_glossy=False
    light('Spill / eave',(-.638,.318,.554),(-.18,.684,.952),.26,(.32,.493,.643),.48,rect=.102).visible_glossy=False
