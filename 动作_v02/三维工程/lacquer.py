"""Close-up detail pass. Live camera, scalar fields in metres. For the original setup
capture the visible and reflected silhouettes using the same animated character."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import base
from base import *
def comb(s):
    # Fig. 1 of Loudon & Koehl (2000) is a useful silhouette reference. Short
    # tapered sensilla on each primary branch, not an opaque fin on the stem.
    for i,side in enumerate(['W','E']):
        seed=np.random.default_rng(78014+32*i)
        main=s.objects['Pectinate vanes / '+side]
        filament=s.objects['Flagellum filaments / '+side]
        base.COL=main.users_collection[0]
        def path(o):
            a=np.empty((len(o.data.points),3),'f')
            o.data.position_data.foreach_get('vector',a.ravel())
            return a.reshape(-1,5,3).astype(float)
        def write(o,a):
            o.data.position_data.foreach_set('vector',np.ascontiguousarray(a,dtype='f').ravel())
            o.data.update_tag()
        a=path(main)
        b=path(filament)
        # Height and lean of the ramus change along the flagellum as a whole.
        shaft=a[::2,0,:]
        n=len(shaft)
        centre=np.repeat(unit(np.gradient(shaft,axis=0)),2,axis=0)
        reach=a[:,-1]-a[:,0]
        across=unit(np.cross(centre,reach))
        index=np.arange(len(a))
        fraction=index/(2.*n)
        length=np.linalg.norm(reach,axis=1)
        shift=(seed.normal(0.,.052,len(a))+.029*np.sin(14.45*fraction))
        lean=(.077*np.sin(29.*fraction+.316)+seed.normal(0.,.047,len(a)))
        change=(reach*shift[:,None]+length[:,None]*(centre*lean[:,None]+across*seed.normal(.0,.041,(len(a),1))))
        travel=np.linspace(0.,1.,5)[None,:,None]**1.32
        delta=change[:,None,:]*travel
        delta+=across[:,None,:]*np.sin(travel*pi)*length[:,None,None]*(.078*np.sin(9.*fraction))[:,None,None]
        a+=delta;b+=np.repeat(delta,3,axis=0)
        write(main,a);write(filament,b)
        # Tangent-aligned tapering whiskers partly bridge the intervals. Preserve
        # the narrow negative spaces near the bend and towards the distal end.
        J=34
        h=np.repeat(index,J)
        v=np.clip(np.tile(np.linspace(.05,.966,J),len(a))+seed.normal(0,.008,len(h)),.01,.991)
        f=4*v;seg=f.astype(int);w=(f-seg)[:,None]
        pt=a[h,seg]*(1.-w)+a[h,seg+1]*w
        vec=unit(a[h,seg+1]-a[h,seg])
        axis0=centre[h];ref=across[h]
        scatter=np.where(np.arange(len(h))%2==0,-1.,1.)[:,None]
        span=unit(axis0-np.sum(vec*axis0,1)[:,None]*vec)
        facing=unit(span*scatter+ref*seed.normal(.28,.281,(len(h),1))+vec*seed.normal(.42,.28,(len(h),1)))
        size=np.clip(seed.normal(1.438,.285,len(h)),.534,2.14)*(.74+.26*np.sin(v*pi))*np.clip(length[h]/9.,.3,1.)
        offset=facing*size[:,None]
        # Radius follows the diameters of the original shaft and vanes.
        near=pt+.437*offset+.073*vec
        end=pt+offset+seed.normal(.16,.12,(len(h),1))*vec
        strips=np.stack((pt,near,end),axis=1)
        radius=(seed.uniform(.041,.092,(len(h),1))*A([1.,.62,.079]))*np.sqrt(size[:,None])
        brush=hair('Sensilla along barbs / '+side,strips,radius,main.data.materials[0])
        brush.parent=main.parent
        brush.matrix_parent_inverse=main.matrix_parent_inverse.copy()
        brush.matrix_basis=main.matrix_basis.copy()
        # All strands pass through the same actual bend field as their base.
        for mod in main.modifiers:
            if mod.type=='NODES' and 'Bending' in mod.name:
                newmod=brush.modifiers.new(mod.name,'NODES')
                newmod.node_group=mod.node_group
        assert any(m.type=='NODES' for m in brush.modifiers)
        stamp('Tapered antenna sensilla',side,len(h))
def droplets(s):
    # The stone beneath the thin rain film contributes a faint diffuse bed,
    # visible in the darkest portions of the reflection as the angle changes.
    o=s.objects['Reflection | capillary front']
    base.COL=o.users_collection[0]
    ma=o.data.materials[0];nt=ma.node_tree
    pos=new(nt,'NewGeometry').outputs['Position']
    t=new(nt,'Value').outputs[0]
    keys(t,'default_value',[(-.5,-.5),(26.,26.)])
    fine=noise(nt,pos,746.,2,.644,.16)
    zone=noise(nt,pos,56.,3,.593,.361)
    patch=noise(nt,pos,11.6,4,.638,.561)
    scatter=remap(nt,add(nt,mul(nt,zone,.58),mul(nt,patch,.42)),.351,.722)
    ocean=next(k for k in nt.nodes if k.type in ('BSDF_ANISOTROPIC','BSDF_GLOSSY'))
    old=ocean.inputs['Normal'].links[0].from_socket
    # Intersecting capillaries of different scales ride on the main impact.
    advection=new(nt,'CombineXYZ',X=mul(nt,t,.0234),Y=mul(nt,t,.0167)).outputs[0]
    focus=remap(nt,t,.7,1.06,.041,.923)
    rip=noise(nt,vecn(nt,'MULTIPLY',vecn(nt,'ADD',pos,advection),(.83,1.493,.617)),138.,3,.584,.12)
    normal=bump(nt,rip,mul(nt,focus,.233),.000106,old)
    put(ocean.inputs['Normal'],normal)
    inc=new(nt,'Fresnel',IOR=1.333,Normal=normal).outputs[0]
    col=ocean.inputs['Color'].links[0].from_socket
    response=remap(nt,inc,.021,.197,.619,1.187)
    # A low-angle highlight is brightest. Keep enough surface response at
    # steeper angles to retain the actual reflection during the rack focus.
    put(ocean.inputs['Color'],vecn(nt,'MULTIPLY',col,response))
    r=ocean.inputs['Roughness'].links[0].from_socket
    crust=remap(nt,add(nt,scatter,mul(nt,fine,.38)),.86,1.22)
    put(ocean.inputs['Roughness'],add(nt,r,mul(nt,.021,crust)))
    bed=add(nt,add(nt,mul(nt,fine,.39),mul(nt,zone,.23)),mul(nt,patch,.38))
    fleck=remap(nt,bed,.524,.693)
    q=mix(nt,fleck,(.0011,.0021,.0033),(.0184,.0225,.0241))
    basalt=emit(nt,q,remap(nt,inc,.033,.18,.82,.176))
    prior=next(k for k in nt.nodes if k.type=='OUTPUT_MATERIAL')
    combined=prior.inputs[0].links[0].from_socket
    nt.nodes.remove(prior);finish(ma,newsum(nt,combined,basalt))
    linear(nt)
    capillaries(o)
    sediment(s)
    wetting(s)
def newsum(nt,a,b):
    k=new(nt,'AddShader')
    put(k.inputs[0],a);put(k.inputs[1],b)
    return k.outputs[0]
def capillaries(o):
    # A weak oblique wind, an uneven meniscus around the sill and a handful of
    # satellite impacts. Everything displaces the real reflecting surface in 3D.
    p=np.empty((len(o.data.vertices),3),'f')
    o.data.shape_keys.key_blocks[0].data.foreach_get('co',p.ravel())
    x,y,z=p.astype('d').T
    T=np.arange(-.23,3.65,1./23.)
    def smoothv(u):
        g=np.clip(u,0.,1.);return g*g*(3.-2.*g)
    for i,(L,angle,h) in enumerate([(.067,.42,.000071),(.032,.817,.000021),(.104,.235,.000084),(.022,-.167,.000012)]):
        k=tau/L;omega=sqrt((9.81*k+.000073*k**3)*np.tanh(.0082*k))
        amp=h*(.72+.235*np.cos(x*24.-18.*y)+.122*np.cos(48.*x+33.*y))
        phase=k*(x*sin(angle)+y*cos(angle))+1.16*np.sin(x*11.2+y*17.3+.934*i)+i*1.387
        for name,g,b in [('crest',np.cos,np.cos),('trough',np.sin,np.sin)]:
            a=p.copy();a[:,2]+=amp*g(phase)
            weights=b(T*omega)*(.045+.955*smoothv((T-.673)/.482))
            delta(o,'Wind on slate / %s %d'%(name,i),a,list(zip(T,weights)))
    v=p.copy()
    edge=np.minimum(np.abs(y-.940),np.abs(y-.205))
    v[:,2]+=.00163*np.exp(-edge/.0031)*(.98+.121*np.sin(x*311.)+.064*np.cos(x*857.))
    delta(o,'Meniscus on the slate',v,[(-.24,1.),(25.,1.)])
    # Small eccentric wavelets. In millimetres, with damped dispersive tails.
    samples=np.arange(.689,1.991,1./36.)
    states=np.zeros((len(samples),len(p)),np.float32)
    for xc,yc,t0,amt in [(.0947,.624,.786,.000199),(.043,.583,.802,.000208),(.111,.588,.866,.000185),
                           (.089,.641,.932,.000139),(.068,.586,1.227,.000117),(.149,.542,1.471,.000087)]:
        r=np.hypot(x-xc,y-yc)
        band=amt*np.exp(-r*9.5)/(.811+np.sqrt(17.*r))
        for u,ts in enumerate(samples):
            a=ts-t0
            if a<0:continue
            d=r-.241*a
            group=np.exp(-(d/(.00745+.023*a))**2)
            states[u]+=band*group*np.cos(488.*r-100.63*a+.9*np.sin(r*151.))*np.exp(-3.6*a)*min(1.,a/.037)
    # Exact temporal interpolation on the original mesh; discard negligible modes.
    eig,Q=np.linalg.eigh(states@states.T);Q=Q[:,::-1].astype('d')
    basis=(Q.T@states).astype('f')
    for j,dz in enumerate(basis):
        if j>=27 or np.max(np.abs(dz))<.000003:break
        v=p.copy();v[:,2]+=dz
        delta(o,'Satellite waves %02d'%(j+1),v,list(zip(samples,Q[:,j])))
    linear(o.data.shape_keys)
    stamp('Sheet and micro-ripples',j)

def wetting(s):
    # The four small scales settle, then follow the water. No constant conveyor drift.
    for j,(start,dur) in enumerate(((.725,.511),(1.21,.741),(1.75,.498),(2.16,.911))):
        ob=s.objects['Near scale %d'%(j+1)]
        for fc in fcurves(ob):
            if fc.data_path!='location':continue
            axis=fc.array_index
            for k in fc.keyframe_points:
                t=(k.co[0]-1)/24.
                age=t-start-dur
                if age<0.:continue
                if axis<2:
                    old=(.067 if axis==0 else .032)/dur
                    cap=.237+.061*j
                    k.co[1]+=old*(cap*(1.-exp(-age/cap))*.58-age)+(.012 if axis==0 else .0021)*age
                    k.co[1]+=.0013*sin(age*6.1+j)*smooth(0.,.15,age)
                else:
                    k.co[1]=-.29982+.00086*exp(-age*8.6)*cos(age*31.)
            fc.update()
        # A few broken distal scales and a translucent taper.
        pts=np.empty((len(ob.data.vertices),3),'f');ob.data.vertices.foreach_get('co',pts.ravel())
        span=pts[:,1].ptp() if hasattr(pts[:,1],'ptp') else np.ptp(pts[:,1])
        r=(pts[:,1]-pts[:,1].min())/span
        pts[:,0]*=(.78+.143*np.cos(19.5*r+.3*j)+.064*np.sin(128.*r))*1.071
        pts[:,1]+=.00039*np.sin(4173.*pts[:,0]+j)*(r**4)
        ob.data.vertices.foreach_set('co',pts.ravel())
        # Keep the ridges in the same local coordinates as the blade.
        for child in ob.children:
            u=np.empty((len(child.data.vertices),3),'f')
            child.data.vertices.foreach_get('co',u.ravel())
            q=(u[:,1]-pts[:,1].min())/span
            u[:,0]*=(.78+.143*np.cos(19.5*q+.3*j)+.064*np.sin(128.*q))*1.071
            u[:,1]+=.00039*np.sin(4173.*u[:,0]+j)*(q**4)
            child.data.vertices.foreach_set('co',u.ravel())
    ma=s.objects['Near scale 1'].data.materials[0];nt=ma.node_tree
    xyz=new(nt,'TexCoord').outputs['Object']
    vein=noise(nt,vecn(nt,'MULTIPLY',xyz,(2.412,.28,.634)),742.,2,.65,.063)
    paper=mix(nt,remap(nt,vein,.286,.702),(.312,.279,.264),(.879,.814,.717))
    w=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    put(w.inputs['Base Color'],paper)
    height=new(nt,'SeparateXYZ',Vector=new(nt,'NewGeometry').outputs['Position']).outputs['Z']
    put(w.inputs['Roughness'],remap(nt,height,-.29995,-.297,.181,.481))
    put(w.inputs['Emission Strength'],remap(nt,vein,.27,.69,.079,.198))
    put(w.inputs['Normal'],bump(nt,vein,.122,.000193))
    # A slightly deeper focus when the crown and first scale are visible.
    for fc in fcurves(s.camera.data):
        if not fc.data_path.endswith('aperture_fstop'):continue
        for k in fc.keyframe_points:
            t=(k.co[0]-1)/24.
            blend=smooth(.69,.836,t)*(1.-smooth(1.12,1.43,t))
            blend2=smooth(1.15,1.5,t)*(1.-smooth(2.10,2.94,t))
            k.co[1]*=1.+.545*blend+.692*blend2
        fc.update()
def sediment(s):
    # Fine debris and pairs of air bubbles accumulate in the lee of the
    # gutter. Keep the initial reflection free of conspicuous objects.
    seed=np.random.default_rng(4557)
    cluster=[(-.063,.584),(.033,.687),(.116,.798),(.047,.873),(.142,.682),
             (.091,.887),(.002,.878),(.022,.531),(.166,.821)]
    raw=[];tri=[];ids=[]
    ring=11
    t=np.linspace(.03,1.,5)[:,None]
    a=np.arange(ring)[None,:]*(tau/ring)
    g=grid(len(t),ring,True,True)
    for i in range(68):
        if i<40:
            x,y=seed.normal(cluster[i%len(cluster)],[.006,.004])
        else:x,y=seed.uniform([-.179,.561],[.246,.942])
        if np.hypot(x-.079,y-.612)<.042:continue
        rad=min(.000891,seed.lognormal(-7.966,.507))
        # A slightly domed, uneven shell; the rim continues below the water line.
        xx=x+rad*np.sin(1.84*t)*np.cos(a)
        yy=y+rad*np.sin(1.84*t)*np.sin(a)*seed.uniform(.74,1.29)
        zz=-.300+rad*np.cos(1.84*t)*seed.uniform(.28,.637)+a*0.
        v=np.stack((xx,yy,zz),2).reshape(-1,3)
        tri.extend(g+len(raw));raw.extend(v);ids.extend([int(seed.random()<.184)]*len(g))
    cap=basic('01.2 / microbubbles',(.083,.111,.126),.064,.237,IOR=1.333,Coat_Weight=.71,Coat_Roughness=.039)
    nn=cap.node_tree;out=next(n for n in nn.nodes if n.type=='OUTPUT_MATERIAL')
    shiny=out.inputs[0].links[0].from_socket
    tr=new(nn,'BsdfTransparent',Color=(.89,.933,.973)).outputs[0]
    at_angle=new(nn,'Fresnel',IOR=1.333).outputs[0]
    put(out.inputs[0],blend(nn,remap(nn,at_angle,.02,.94,.32,1.),tr,shiny))
    particle=basic('01.2 / dust by lip',(.049,.042,.031),.315,.14,Coat_Weight=.514,Coat_Roughness=.141)
    m=mesh('01.2 / aerated edges',A(raw),A(tri),[cap,particle],indices=np.asarray(ids),smooth=True)
    # Float with the capillary surface so none of the bubbles hang in mid-air.
    m.visible_shadow=False
    p=np.asarray(raw)
    pool=s.objects['Reflection | capillary front']
    rest=np.empty((len(pool.data.vertices),3),'f');pool.data.shape_keys.key_blocks[0].data.foreach_get('co',rest.ravel())
    corners=p.reshape(-1,ring*5,3).mean(1)
    nearest=np.argmin(((corners[:,None,:2]-rest[None,:,:2])**2).sum(-1),axis=1)
    q0=rest.copy()
    for sh in pool.data.shape_keys.key_blocks[1:]:
        if not sh.name.startswith(('Ripple /','Wind on','Satellite')):continue
        sh.data.foreach_get('co',q0.ravel())
        dz=q0[nearest,2]-rest[nearest,2]
        if abs(dz).max()<.000028:continue
        v=p.copy();v[:,2]+=np.repeat(dz,ring*5)
        rv=next(c for c in fcurves(pool.data.shape_keys) if c.data_path==sh.path_from_id('value'))
        delta(m,sh.name,v,[((k.co[0]-1.)/24.,k.co[1]) for k in rv.keyframe_points])
    if m.data.shape_keys:linear(m.data.shape_keys)
    # Two narrow practical lights on opposite sides of the terrace, outside the
    # main reflection. Both can be caught momentarily by a steep water normal.
    for j,(loc,power,colour,a,b) in enumerate([
        ((-.611,1.428,.329),.101,(.683,.821,1.),.323,.047),
        ((.657,1.814,.474),.031,(1.,.739,.464),.231,.046)]):
        lamp=light('01.2 / Cornice bounced strip '+str(j),loc,(.077,.61,-.3),power,colour,a,rect=b)
        lamp.visible_diffuse=False
        lamp.visible_volume_scatter=False
        lamp.data.spread=radians(85.)
    # Dull the perfect black mirror band through the steeper sides of the splash.
    ice=s.objects['Eave | last drop'].data.materials[0]
    for a in ice.node_tree.nodes:
        if a.type=='BSDF_PRINCIPLED':
            a.inputs['Roughness'].default_value=.058
            a.inputs['Base Color'].default_value=(.824,.897,.937,1.)
def apply(s,film):
    if s.get('closeup_detail'):raise RuntimeError('Already detailed')
    base.S=s
    s.frame_set(1)
    comb(s)
    import cuticle
    cuticle.limb(s)
    if film=='A':
        droplets(s)
        import fleet
        fleet.update(s)
    s['closeup_detail']='01 / rain film and antennal detail'
def upgrade(film,ver):
    title={'A':'六月雪','B':'对视','C':'离塔'}[film]
    folder=Path(__file__).resolve().parent
    bpy.ops.wm.open_mainfile(filepath=str(folder/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    default=s.frame_current
    bpy.context.preferences.filepaths.save_version=0
    apply(s,film)
    s.frame_set(default);bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(title+ver+'.blend')),compress=True,relative_remap=True)
if __name__=='__main__':
    items,ver=sys.argv[-2:]
    for film in items:upgrade(film,ver)
