"""The sliver of waterfront visible only from the river. The warehouses and ferry remain on their previous paths."""
import base
from tenement import *
def rebuild(s,p,par,tower):
    collection('12.5  |  Across the quays • 江岸纵深',par)
    for o in list(s.objects):
        if o.name.startswith(('Outer waterfront ','C / hidden windows /')):bpy.data.objects.remove(o,do_unlink=True)
    r=random.Random(38598)
    for j,(Y,start,end,H,dX) in enumerate([
        (74.,151,1050,-63.,58.),(173.,243.,1151.,-46.,66.),(309.,331.,1250.,-26.,69.),
        (451.,418.,1360.,27.,88.),(729.,613.,1547.,74.,94.),(1004.,792.,1662.,103.,99.),
        (1271.,969.,1822.,156.,123.),(1662.,1343.,1968.,182.,133.)]):
        for side in [-1,1]:
            for i,ax in enumerate(np.arange(start,end,dX)):
                if r.random() <.087:continue
                x=side*(ax+r.uniform(-.09,.09)*dX)
                y=Y+r.uniform(-7.2,7.2)
                z=r.uniform(-83 if j<4 else -51,H)
                if j>2 and r.random()<.34:z+=r.uniform(23.,76.)
                w=r.uniform(.421,.761)*dX;d=r.uniform(.391,.739)*dX
                if i==0 and j==0 and side==1:continue
                k=r.choice((1,2,4)) if j<2 else r.choice([0,0,3,3,2,4])
                name='12 / Estuary %02d %s %02d'%(j,('E' if side>0 else 'W'),i)
                tower(name,x,y,z,w,d,k,int(j<2),21827+j*177+i+43*side,r.choice([0,2,-6,4,-2]))
    for i,(x,y,z,w,d) in enumerate([(-844.,1396.,227.,57.,62.),(-676.,1548.,206.,63.,48.),(-427.,1593.,241.,72.,52.),
                                   (511.,1604.,226.,71.,76.),(710.,1735.,277.,64.,58.),(957.,1631.,263.,68.,61.)]):
        tower('12 / Beacon %02d'%i,x,y,z,w,d,0,0,8761+i,i-3,omit=True)
        tower('12 / Beacon head %02d'%i,x,y,z+18.,w*.741,d*.713,3,0,9171+i,i-3,datum=z)
    # Each cluster has its own luminous character. Preserve the clarity of the two foot contacts.
    for i,(x,y,z,energy,col) in enumerate([(-77.,514.,85.,109000.,(.573,.801,1.)),(213.,657.,49.,153000.,(1.,.572,.39)),
                    (1.,-8.,-65.,21866.,(.807,.837,.868)),(-432.,-4.,-52.,40173.,(1.,.541,.242)),
                    (386.,5.,-61.,19119.,(1.,.653,.323)),(-197.,178.,-21.,81423.,(.357,.54,.984))]):
        l=light('12 / Wet stone '+str(i),(x,y,z),None,energy,col,31.,'POINT')
        l.visible_glossy=False
    for o in list(s.objects):
        if o.type!='LIGHT':continue
        if o.name.startswith('Canals / indirect warm'):o.data.energy*=1.246
        if o.name.startswith('Uplight • reflection'):o.data.energy*=1.291
        if o.name.startswith('Cloudshaft / head'):
            for fn in fcurves(o.data):
                if fn.data_path=='energy':
                    for k in fn.keyframe_points:
                        k.co[1]*=1.531
                    fn.update()
        if o.name.startswith('Pilot • glint'):o.data.energy*=1.74
    l=light('12 / Edge along the collar',(861.,1644.,1297.),(48.,759.,437.),14318250.,(.68,.795,1.),589.,rect=111.)
    l.visible_glossy=False
    keys(l.data,'energy',[(0.,12315000.),(10.2,13347000.),(12.7,16153280.),(15.,8951039.),(17.,530061.),(20.2,480000.)])
    l=light('12 / Port light',(-523.,-731.,-1.),(-127.,263.,969.),1722633.,(1.,.723,.472),594.,rect=83.)
    l.visible_glossy=False
    keys(l.data,'energy',[(0.,352200.),(12.3,399410.),(14.1,1792720.),(16.5,3061100.),(18.1,1982800.),(20.1,398520.)])
    # Sidelight still finds the departing legs at the top of the frame.
    l=light('12 / riverboat reflections on the far leg',(1456.,-1160.,1827.),(-97.,-149.,1028.),7953730.,(.599,.787,1.),461.,rect=88.)
    l.visible_glossy=False
    gust(s)
def surge(o):
    """Short packets travel downriver after the audible pressure front.
    Real displacements in the near field. Taper amplitudes before the ferry track.
    """
    b=o.data.shape_keys.key_blocks[0]
    points=np.empty((len(b.data),3),'f')
    b.data.foreach_get('co',points.ravel())
    x,y,z=points.astype('d').T
    x=x+26.;d=y+1216.
    T=np.arange(17.72,24.36,1/14.)
    def fade(v):
        v=np.clip(v,0.,1.)
        return v*v*(3.-2.*v)
    rng=np.random.default_rng(4793)
    t=T-18.15
    def envelope(u):
        return (fade((u+.102)/.488)*np.exp(-.56*np.maximum(u-.61,0))+
                .53*fade((u-1.43)/.334)*np.exp(-.877*np.maximum(u-1.99,0)))
    for i,(L,amp,theta) in enumerate([(5.36,.089,.23),(3.12,.064,-.328),(2.42,.043,.081),
                                     (1.683,.029,-.19),(1.273,.016,.515),(.721,.009,-.659)]):
        k=tau/L;w=sqrt(9.81*k)
        u=np.sin(theta);v=-np.cos(theta)
        phase=k*(x*u+v*d)+rng.uniform(0,tau)+.387*np.sin(x*.551+.36*d+i*2.469)
        # Fade all components before a wave becomes smaller than the local grid.
        strength=amp*fade((L/np.maximum(1.,d)-.030)/.055)*fade((148.-d)/110.)
        strength*=.834+.166*np.sin(.77*x+.103*d+i*1.917)
        a=np.cos(phase);b=np.sin(phase)
        for key,field,fn in [('primary',np.stack((-.51*u*a,-.51*v*a,b),1),np.cos),
                             ('phase',np.stack((-.51*u*b,-.51*v*b,-a),1),np.sin)]:
            # The longer waves arrive first. The crest field and glazing
            # share the same two gusts, staggered according to wavelength.
            curve=fn(w*t)*envelope(t+.028*min(12.,4.*L))
            delta(o,'Backwash %d | %s'%(i+1,key),points+strength[:,None]*field,list(zip(T,curve)))

def gust(s):
    """A dark disturbance followed by broken wind streaks, catching the sky.
    The onset follows the travelling pressure wave and the second loaded stroke.
    """
    ocean=s.objects['Water / Gerstner surface']
    surge(ocean)
    mat=ocean.data.materials[0];nt=mat.node_tree
    p=new(nt,'NewGeometry').outputs['Position']
    t=new(nt,'Value').outputs[0]
    keys(t,'default_value',[(-.1,-.1),(24.6,24.6)])
    linear(nt)
    travel=mul(nt,vecn(nt,'DISTANCE',p,(-33.,774.,375.)),1./343.)
    age=sub(nt,sub(nt,t,12.16),travel)
    growing=remap(nt,age,-.071,.395)
    drain=remap(nt,age,.501,4.65,1.,0.)
    wind=mul(nt,drain,growing)
    axis=new(nt,'CombineXYZ',X=mul(nt,t,.43),Y=mul(nt,t,1.93)).outputs[0]
    q=vecn(nt,'ADD',p,axis)
    cell=noise(nt,vecn(nt,'MULTIPLY',q,(.773,1.34,1.)),.477,3,.657,.261)
    gate=remap(nt,cell,.146,.773,.43,1.28)
    val=mul(nt,gate,wind)
    normals=next(k for k in nt.nodes if k.type=='FRESNEL').inputs['Normal'].links[0].from_socket
    faint=noise(nt,vecn(nt,'MULTIPLY',q,(.83,2.57,1.)),4.24,2,.654,.67)
    fine=bump(nt,faint,mul(nt,.223,val),.018,normals)
    for n in list(nt.nodes):
        if n.type=='FRESNEL':put(n.inputs['Normal'],fine)
        if n.type in ('BSDF_GLOSSY','BSDF_ANISOTROPIC'):
            put(n.inputs['Normal'],fine)
            f=n.inputs['Roughness'];v=f.links[0].from_socket;put(f,add(nt,v,mul(nt,val,.009)))
    out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    br=out.inputs[0].links[0].from_socket
    # Foam is local to crest and trough geometry. The ragged front moves
    # from the far quay towards the lens with a weaker second arrival.
    x,y,z=new(nt,'SeparateXYZ',Vector=p).outputs
    d=add(nt,y,1216.)
    near=remap(nt,d,27.,187.,1.,.014)
    moving=add(nt,mul(nt,.0294,mathn(nt,'MINIMUM',d,12.)),sub(nt,age,.402))
    edge=add(nt,moving,mul(nt,sub(nt,cell,.48),.652))
    def band(a,b,c,d):
        return mul(nt,remap(nt,edge,a,b),remap(nt,edge,c,d,1.,0.))
    pulse=add(nt,band(-.114,.17,.428,1.762),mul(nt,.538,band(1.413,1.776,1.942,3.783)))
    warp=new(nt,'CombineXYZ',X=mul(nt,t,.605),Y=mul(nt,t,2.474)).outputs[0]
    scud=vecn(nt,'MULTIPLY',vecn(nt,'ADD',p,warp),(1.45,6.96,3.29))
    lace=noise(nt,scud,1.22,4,.587,.329)
    fleck=noise(nt,scud,5.14,2,.531,.178)
    # Angularly-dependent foam with clumped, broken edges and recessed gaps.
    ridge=remap(nt,z,-120.14,-119.79,-.065,.077)
    flake=add(nt,add(nt,ridge,mul(nt,sub(nt,fleck,.5),.529)),add(nt,lace,mul(nt,sub(nt,cell,.514),.59)))
    frost=remap(nt,flake,.595,.727)
    froth=mul(nt,mul(nt,pulse,near),frost)
    back=mix(nt,fleck,(.068,.103,.159),(.213,.286,.347))
    matte=emit(nt,back,.607)
    nt.nodes.remove(out);finish(mat,blend(nt,froth,br,matte))
