"""A real, camera-matched evergreen, crown, decorations and rooftop stand for Summer Snow.
Blender 5.2. No external models, images, fonts, or handed-off render tasks.
"""
import bpy, math, sys, time, json
from pathlib import Path
import numpy as np
from mathutils import Vector,Matrix
from math import sin,cos,pi,tau
A=np.asarray
u32=np.int32
root=Path(__file__).resolve().parents[1]
tmp=root/'work'
output=tmp/'spruce';output.mkdir(exist_ok=True)
leaf=np.random.default_rng(122509)
j=leaf.uniform
def tell(*args):print('TREE',*args,flush=True)
def norm(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-9)
def v3(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)
def col(x):return np.asarray(x)[...,None]
def flat(x):return x.reshape(-1,3)
up=A([.0,.0,1.])
X=2.19
Y=69.84
Z=-37.194
place=A([X,Y,Z])
H=16.45
def prepare():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global s
    s=bpy.context.scene
    s.name='01 | Juniper Court • 屋顶圣诞树'
    s.render.engine='CYCLES'
    unit=s.unit_settings;unit.system='METRIC';unit.scale_length=1.
    s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=200
    s.render.fps=24;s.frame_start=1;s.frame_end=72
    s.render.use_border=True;s.render.use_crop_to_border=True
    s.render.border_min_x=.325;s.render.border_max_x=.775
    s.render.border_min_y=0.;s.render.border_max_y=.275
    s.render.film_transparent=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA';s.render.image_settings.color_depth='16'
    s.render.image_settings.compression=28
    s.render.use_persistent_data=True
    s.render.use_file_extension=True
    s.cycles.time_limit=0.
    s.cycles.samples=32;s.cycles.preview_samples=12;s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_min_samples=10;s.cycles.adaptive_threshold=.04
    s.cycles.use_denoising=True;s.cycles.denoiser='OPENIMAGEDENOISE'
    s.cycles.max_bounces=3;s.cycles.glossy_bounces=2;s.cycles.diffuse_bounces=1
    s.cycles.transparent_max_bounces=6;s.cycles.seed=337
    s.cycles.sample_clamp_indirect=4.0
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=.0
    s.world=bpy.data.worlds.new('Overcast cobalt • 初雪')
    s.world.use_nodes=True
    bg=s.world.node_tree.nodes.get('Background')
    bg.inputs['Color'].default_value=(.22,.356,.611,1.)
    bg.inputs['Strength'].default_value=.332
    s.render.filepath='//work/spruce/f'
def device():
    pref=bpy.context.preferences.addons['cycles'].preferences
    try:
        pref.compute_device_type='OPTIX'
        pref.refresh_devices()
        for dev in pref.devices:dev.use=dev.type=='OPTIX'
        s.cycles.device='GPU'
        tell('Device',[(d.name,d.use) for d in pref.devices])
    except Exception as e:
        s.cycles.device='CPU';tell(e)
def group(name):
    global layer
    layer=bpy.data.collections.new(name);s.collection.children.link(layer)
def material(n,c,r=.58,metal=0.,emit=0.,glow=None,coat=0.):
    m=bpy.data.materials.new(n);m.use_nodes=True
    node=m.node_tree.nodes.get('Principled BSDF');slots=node.inputs
    m.diffuse_color=tuple(c)+(1.,)
    for key,val in [('Base Color',m.diffuse_color),('Metallic',metal),('Roughness',r),('Coat Weight',coat),
        ('Emission Color',tuple(c if glow is None else glow)+(1.,)),('Emission Strength',emit)]:
        slots[key].default_value=val
    if emit>0 and hasattr(m.cycles,'emission_sampling'):m.cycles.emission_sampling='NONE'
    return m
def mesh(name,p,f,mats,idx=None,smooth=False):
    # All coordinates are metres in the actual V2 scene.
    p=np.ascontiguousarray(flat(p)+place,dtype=np.float32)
    if name.startswith(("Shoots","Branchlets","Blown","Ornament","Bulbs / fire")):p[:,2]=np.maximum(p[:,2],Z+.519)
    f=np.asarray(f,dtype=np.int32)
    if f.ndim>2:f=f.reshape(-1,f.shape[-1])
    x=bpy.data.meshes.new(name)
    x.vertices.add(len(p));x.vertices.foreach_set('co',p.ravel())
    x.loops.add(f.size);x.loops.foreach_set('vertex_index',np.ascontiguousarray(f.ravel()))
    x.polygons.add(len(f));x.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[-1],dtype=np.int32))
    x.update(calc_edges=True)
    for m in mats:x.materials.append(m)
    if idx is not None:x.polygons.foreach_set('material_index',np.ascontiguousarray(np.asarray(idx).reshape(-1),dtype=np.int32))
    if smooth:x.polygons.foreach_set('use_smooth',np.full(len(f),True,dtype=np.bool_))
    ob=bpy.data.objects.new(name,x);layer.objects.link(ob)
    return ob
def rods(name,start,end,ra,rb,ms,idx,steps=5):
    a=flat(np.asarray(start));b=flat(np.asarray(end))
    v=norm(b-a)
    helper=np.zeros_like(v);helper[np.arange(len(v)),np.argmin(abs(v),axis=1)]=1.
    x=norm(np.cross(v,helper));y=np.cross(v,x)
    rr=tau*np.arange(steps)/steps
    n=col(np.cos(rr))[None]*x[:,None]+col(np.sin(rr))[None]*y[:,None]
    r0=np.broadcast_to(ra,(len(a),));r1=np.broadcast_to(rb,(len(a),))
    p=np.concatenate([a[:,None]+n*r0[:,None,None],b[:,None]+n*r1[:,None,None]],axis=1)
    u=np.arange(steps);w=(u+1)%steps
    f=np.stack([u,w,w+steps,u+steps],axis=1)
    mesh(name,p,f[None]+(np.arange(len(a))*(2*steps))[:,None,None],ms,np.repeat(idx,steps) if idx is not None else None,True)
def cylinder(name,z1,z2,r,m):
    a=tau*np.arange(72)/72
    x=np.cos(a)*r;y=np.sin(a)*r
    p=np.vstack([v3(x,y,z1),v3(x,y,z2),v3(0,0,z1),v3(0,0,z2)])
    ids=np.arange(72);nxt=(ids+1)%72
    f=np.vstack([v3(ids,nxt,nxt+72),v3(ids,nxt+72,ids+72),v3(ids,nxt*0+144,nxt),v3(ids+72,nxt+72,nxt*0+145)])
    return mesh(name,p,f,[m])
def globe(name,centers,radii,ms,ix,quality=1):
    from mathutils import geometry
    import bmesh
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=quality,radius=1)
    bm.verts.ensure_lookup_table();bm.verts.index_update()
    pts=np.array([tuple(v.co) for v in bm.verts])
    fc=np.array([[k.index for k in f.verts]for f in bm.faces])
    bm.free()
    pts=pts[None]*np.array(radii)[:,None,None]+np.asarray(centers)[:,None,:]
    fc=fc[None]+(np.arange(len(pts))*pts.shape[1])[:,None,None]
    return mesh(name,pts,fc,ms,np.repeat(ix,fc.shape[1]),True)
def cable(name,p,rad,m):
    x=bpy.data.curves.new(name,'CURVE');x.dimensions='3D';x.bevel_resolution=0;x.bevel_depth=rad
    x.resolution_u=2
    for line in p:
        spl=x.splines.new('POLY');spl.points.add(len(line)-1)
        spl.points.foreach_set('co',np.column_stack((line+place,np.ones(len(line)))).astype(np.float32).ravel())
    ob=bpy.data.objects.new(name,x);layer.objects.link(ob);x.materials.append(m)
    return ob
def lamp(name,p,color,e,r,aim=None):
    l=bpy.data.lights.new(name,'POINT' if aim is None else 'AREA')
    l.energy=e;l.color=color
    o=bpy.data.objects.new(name,l);layer.objects.link(o);o.location=tuple(place+A(p))
    if aim is not None:
        l.shape='DISK';l.size=r
        o.rotation_euler=(Vector(aim)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    else:l.shadow_soft_size=r
    return o
def camera():
    group('00 / Original camera • 原片相机')
    z=np.load(tmp/'volume_A.npz')
    data=bpy.data.cameras.new('Roof, 9 by 16');ob=bpy.data.objects.new('Perch · 24 fps',data)
    layer.objects.link(ob)
    data.sensor_fit='VERTICAL';data.sensor_height=36;data.clip_end=5000.
    s.camera=ob;ob.rotation_mode='QUATERNION'
    for f in range(72):
        i=f+396-int(z['frame'][0]);proj=z['P'][i]
        fw=proj[2,:3]
        xx=proj[0,:3]-fw*540.;yy=fw*960.-proj[1,:3]
        data.lens=float(np.linalg.norm(xx))*36./1920.
        mat=Matrix(np.column_stack([norm(xx),norm(yy),-norm(fw)]).tolist()).to_quaternion()
        ob.rotation_quaternion=mat;ob.location=z['C'][i].tolist()
        ob.keyframe_insert(data_path='location',frame=f+1)
        ob.keyframe_insert(data_path='rotation_quaternion',frame=f+1)
        data.keyframe_insert(data_path='lens',frame=f+1)
    s.frame_set(1)
def radial(z):return .135+4.76*np.clip((H-z)/(H-.66),.002,1.)**.776
def pine():
    global bark,bronze,ruby,gilt,tin,cream,canopy
    group('01 / Alpine spruce • 云杉枝叶')
    bark=material('Burnt umber • bark',(.057,.017,.006),.81)
    needles=[material('Spruce / '+lab,c)for lab,c in [
        ('Old needles',(.008,.041,.022)),('Soot green',(.011,.078,.041)),('Laurel',(.021,.123,.064)),('Young needles',(.04,.169,.087)),('Frosted needles',(.124,.229,.168)),('First snow',(.559,.667,.699))]]
    bronze=material('Oxidized bronze',(.082,.034,.007),.365,.54)
    ruby=material('Wine-red velvet',(.392,.009,.018),.43,.24,coat=.24)
    gilt=material('Pale beaten gold',(.827,.472,.129),.231,.8,coat=.2)
    tin=material('Old silver',(.615,.621,.551),.23,.77)
    cream=material('Cream enamel',(.667,.625,.512),.447,.22)
    rods('Trunk',A([[0.,0.,0.]]),A([[.0,.0,H]]),[.559],[.054],[bark],None,16)
    # Irregular whorls, each with arching primaries and upswept tips.
    lev=np.arange(25);n=np.maximum(6,14-lev//3)
    wh=np.repeat(lev,n);cnt=len(wh)
    spin=leaf.random(25)*tau
    u=wh/24.
    psi=tau*(np.arange(cnt)-np.repeat(np.cumsum(n)-n,n))/n[wh]+spin[wh]+j(-.14,.14,cnt)
    base=2.47+(H-2.76)*u+j(-.22,.22,cnt)
    drop=(1.-u)**.8*j(1.09,1.71,cnt)
    b=v3(np.cos(psi),np.sin(psi),0.)
    width=radial(base-drop)*j(.77,.954,cnt)
    perp=np.cross(up,b);sway=j(-.18,.18,cnt)
    def limb(a,t):
        return (col(base[a])*up+col(width[a]*t)*b[a]+col(width[a]*sway[a]*t**1.89)*perp[a]+
             col(-drop[a]*np.sin(1.921*t)+.33*t**5)*up)
    k,t=np.meshgrid(np.arange(cnt),np.linspace(0,1,10),indexing='ij')
    line=limb(k,t)
    cable('Scaffold branches',line,.058,bark)
    # Paired sprays along each primary.
    a,t,side=np.meshgrid(np.arange(cnt),np.linspace(.095,.984,15),[-1.,1.],indexing='ij')
    a=a.ravel(); t=np.clip(t.ravel()+j(-.034,.034,a.size),.025,1.);side=side.ravel()
    origin=limb(a,t)
    length=np.clip((width[a]**.46)*(.595-.332*t),.263,1.34)*j(.671,1.18,len(a))
    dd=norm(col(j(.26,.84,len(a))+.49*t)*b[a]+col(side*j(.48,1.03,len(a)))*perp[a]+col(j(-.69,.291,len(a))+.472*t)*up)
    end=origin+dd*col(length)
    rods('Branchlets',origin,end,.036,.008,[needles[0]],None,4)
    # Needle fans in several directions, with blue shadow and snow on upper tips.
    k=np.repeat(np.arange(len(a)),7);time=j(.086,1.016,len(k));N=len(k)
    p=origin[k]+(end[k]-origin[k])*col(time)
    axis=norm(dd[k]*col(.38+time)+leaf.normal(0,.42,(N,3))+col(j(-.26,.354,N))*up)
    sz=np.clip((.131+.38*length[k])*j(.524,1.20,N),.14,.62)
    tips=p+axis*col(sz)
    phase=j(0,tau,N);helper=norm(np.cross(axis,up));side_axis=np.cross(axis,helper)
    shade=(.113*leaf.normal(size=N)+.354+.37*axis[:,2]+.16*t[k]+.15*time)
    outer=np.minimum(3,np.maximum(0,(shade*3.23).astype(int)))
    outer[(axis[:,2]>.25)&(j(.0,1.,N)<.127)]=4
    snow=(axis[:,2]>.277)&(time>.39)&(j(0,1,N)<.163)
    outer[snow]=5
    for batch,subset in enumerate(np.array_split(np.arange(N),4)):
        # Tiny tapered needles have real side faces and naturally catch the string bulbs.
        ii=np.repeat(subset,12)
        tt=np.tile(np.linspace(0.,.963,12),len(subset))
        ang=tt*21.7+phase[ii]
        g=(helper[ii]*col(np.cos(ang))+side_axis[ii]*col(np.sin(ang)))
        span=np.cross(axis[ii],g)
        c=p[ii]+axis[ii]*col(sz[ii]*tt)
        width0=np.clip(.047*sz[ii]+.009,.008,.027)
        b1=c+col(width0)*span
        far=c+col(.129+.25*sz[ii])*axis[ii]+col((1.-.57*tt)*(.057+.201*sz[ii]))*g
        b2=c-col(width0)*span
        mid=.51*(c+far)+.019*g
        verts=np.stack([b1,b2,mid,far],1)
        tris=np.array([[0,1,2],[2,1,3],[0,2,3]],np.int32)[None]+(np.arange(len(ii))*4)[:,None,None]
        mesh('Shoots %d / snow catches'%batch,verts,tris,needles,np.repeat(outer[ii],3),False)
    canopy=tips
    tell('sprays',len(tips),'nearest radius',np.percentile(np.linalg.norm(tips[:,:2],axis=1),[.01,98]))

def five_point():
    group('03 / Five-pointed crown • 星冠')
    global crown
    center=v3(-.024,0,H+1.185)
    # Face slightly up toward the terrace.
    u=v3(.997,.076,0.);v=norm(v3(.0,.21,.977));normal=norm(np.cross(u,v))
    t=np.pi*.5+np.arange(10)*np.pi/5.
    shape=col(np.where(np.arange(10)%2==0,1.,.441))*(col(np.cos(t))*u+col(np.sin(t))*v)
    p=center+.986*shape
    light0=material('Cut glass · gold',(1.,.556,.114),.221,.34,7.,(1.,.371,.051))
    light1=material('Cut glass · ivory',(1.,.737,.262),.16,.38,13.4,(1.,.607,.163))
    core=material('Crown filaments',(1.,.782,.4),.181,.12,34.,(1.,.772,.344))
    for n,(kind,d,h,offset) in enumerate([((light0,light1),.912,.39,.0),((core,light1),.457,.251,.246)]):
        p0=center+d*shape+offset*normal
        ix=np.arange(10)
        mesh('Star facet %s'%n,np.vstack([p0,center+(h+offset)*normal]),v3(ix,(ix+1)%10,10),list(kind),ix%2)
    cable('Gold edge',[np.vstack([p,p[0]])],.055,gilt)
    rods('Gilt spike',A([[.0,0,H-1.221]]),np.array([center]),.042,.048,[gilt],None,10)
    lamp('Aureole',center+[0.,-.709,-.61],(1.,.393,.091),51.,.51)
    crown=center+place
def decor():
    group('02 / Light ladder • 流光和彩球')
    warm=material('C7 / candle',(1.,.253,.037),.214,.0,29.,(1.,.367,.068))
    honey=material('C7 / amber',(1.,.47,.07),.22,.0,34.,(1.,.259,.028))
    fairy=material('C7 / cream',(1.,.84,.43),.23,.0,25.,(1.,.624,.252))
    red=material('C7 / cardinal',(.93,.03,.01),.15,.0,16.,(1.,.016,.008))
    green=material('C7 / pine',(.03,.723,.16),.121,.0,14.,(.048,1.,.377))
    cord=material('Dark green braid',(.015,.026,.012),.5)
    ms=[warm,honey,fairy,red,green]
    glint=material('Glossy red glass',(.544,.009,.008),.13,.47,coat=.611)
    r2=material('Ice green',(.022,.316,.188),.18,.517,coat=.442)
    darkgold=material('Copper',(.713,.187,.016),.224,.703,coat=.24)
    # Drape bulbs along the 3D boundary of the tree. Each wire has its own natural slack.
    pbulb=[];bul=[];sz=[];strings=[]
    for k,z in enumerate(np.linspace(1.44,H-.692,15)):
        d=radial(z)+.264*np.clip((z-8.1)/6.,0.,1.)
        density=max(17,int(tau*d/.245))
        phase=j(0.,tau)
        t=np.arange(density)*tau/density+phase
        L=max(3,int(1.604*d))
        v=z+.256*np.sin(t*L-1.371*phase)+.127*np.sin(2*t+.7*k)
        r=(radial(v)+.304*np.clip((v-8.1)/6.,0.,1.))*(.988+.038*np.sin(5.*t+phase)+.034*np.cos(9.*t+z))
        p=v3(r*np.cos(t),r*np.sin(t),v)
        strings.append(np.vstack([p,p[0]]))
        pbulb.append(p+leaf.normal(0,.043,(density,3)))
        sz.append(j(.038,.076,density))
        bul.append(leaf.choice(len(ms),size=density,p=[.521,.18,.13,.129,.04]))
    # Natural scatter of secondary lights and balls in the upper branch tips.
    t=canopy
    outside=(np.linalg.norm(t[:,:2],axis=1)>radial(t[:,2])*.825)&(t[:,2]<H-.11)&(t[:,2]>.87)
    tips=t[outside].copy();leaf.shuffle(tips)
    toppts=tips[(tips[:,2]>11.234)&(tips[:,1]<0)&(tips[:,2]<H-.06)]
    toppts=toppts[::max(1,len(toppts)//154)]
    pbulb.append(toppts.copy())
    sz.append(j(.044,.063,len(toppts)))
    bul.append(leaf.choice(5,len(toppts),p=[.5,.18,.074,.183,.063]))
    pbulb.append(tips[:927])
    sz.append(j(.026,.06,len(pbulb[-1])))
    bul.append(leaf.choice(5,len(pbulb[-1]),p=[.411,.204,.168,.162,.055]))
    bulbs=np.concatenate(pbulb);which=np.concatenate(bul)
    globe('Bulbs / fire and glass',bulbs,np.concatenate(sz),ms,which,2)
    cable('Laced cord',strings,.012,cord)
    chosen=[]
    for a in tips[930:]:
        if any(np.dot(a-b,a-b)<.235 for b in chosen):continue
        chosen.append(a)
        if len(chosen)>=315:break
    pts=np.array(chosen)
    size=np.minimum((.656+.382*radial(pts[:,2]))*.105,j(.094,.248,len(pts)))
    pts[:,2]=np.maximum(pts[:,2],1.16+2.2*size)
    mats=leaf.choice(5,len(pts),p=[.394,.342,.136,.042,.086])
    globe('Blown glass / ruby, silver and brass',pts-up*col(size+.097),size,[glint,gilt,tin,r2,darkgold],mats,3)
    rods('Ornament caps',pts-up*.128,pts,.031,.021,[gilt],None,5)
    # Local lights stay tied to particular bulbs and reach into the canopy.
    ids=np.arange(3,len(bulbs),9)
    for ix in ids:
        ww=which[ix]
        colour=[(1.,.542,.196),(1.,.292,.045),(1.,.704,.381),(1.,.028,.012),(.065,1.,.349)][ww]
        lamp('Incandescent %02d'%ww,bulbs[ix]+v3(0.,-.04,.093),colour,j(1.339,6.04),.218)
    # Two red and gold fabric swags double back every few metres.
    ribbon=[]
    for z in [2.75,5.86,9.03,12.7]:
        t=np.linspace(0,tau,289)
        l=int(max(3,1.42*radial(z)))
        p=.159*np.cos(3*t+z)
        zz=z+.53*np.cos(l*t+z)+p
        rr=radial(zz)*.988*(1.+.027*np.sin(8*t-z))
        curve=v3(rr*np.cos(t),rr*np.sin(t),zz)
        ribbon.append(curve)
        pts0=np.stack([curve+.071*up,curve-.071*up],axis=1)
        ix=np.arange(len(t)-1)*2
        mesh('Wine ribbon',pts0,np.stack([ix,ix+1,ix+3,ix+2],axis=1),[ruby])
    cable('Brocade edge',[r+up*.068 for r in ribbon],.017,gilt)
    # Actual support and skirt on the deck, clear of the four ventilation housings.
    group('04 / Roof stand • 涂漆树座')
    cylinder('Winter installation · skirting',0.,.38,3.62,ruby)
    cylinder('Brass band',.376,.422,3.595,gilt)
    cylinder('Snow on base',.417,.482,3.51,cream)
    cylinder('Trunk collar',.46,.915,1.612,ruby)
    t=np.linspace(.0,tau,90,endpoint=False)
    pos=v3(3.62*np.cos(t),3.62*np.sin(t),.251)
    globe('Small markers',pos,np.full(len(t),.049),[honey],np.zeros(len(t),int),1)
    # Simple packages in the lee of the trunk. Small enough to read as surface colour.
    for ix in range(37):
        t=j(.0,tau);r=j(1.17,3.158)
        x=r*cos(t);y=r*sin(t)
        a,b,h=j(.319,.891,3)
        def carton(name,sx,sy,sz,m):
            p=np.array([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)])
            p=p*[sx*.5,sy*.5,sz*.5]
            p=p@np.array([(cos(t),sin(t),0),(-sin(t),cos(t),0),(0,0,1)])+[x,y,.49+h*.5]
            mesh(name,p,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],[m])
        carton('Box',a,b,h,[glint,cream,ruby,r2,darkgold][ix%5])
        carton('Foil',a+.012,.086,h+.012,gilt)
        carton('Foil',.1,b+.013,h+.014,gilt)
    for i,p in enumerate([(1.,-3.8,1.12),(-3.,-1.4,1.33),(3.19,-1.84,.886)]):
        lamp('Warm uplight',p,(1.,.354,.094),31.,.37)
    group('05 / Reflected sky • 天光')
    lamp('Cloud break',(-6.,4.,23.),(.547,.737,1.),541.,11.,(0.,.0,6.))
    lamp('Moon',(-4.,8.,14.),(.32,.60,1.),787.,6.7,(0.,.0,6.))
    lamp('City',(5.,-8.,12.),(1.,.694,.441),433.,11.,(0.,.0,7.))
    lamp('Forecourt',(-5.,-6.,5.),(.457,.661,1.),211.,6.,(0.,0.,9.))
def run():
    prepare();camera();pine();decor();five_point();device()
    tell('total meshes',len(bpy.data.meshes),'faces',sum(len(m.polygons)for m in bpy.data.meshes))
    s.frame_set(16)
    s['reference']='ToTopAI, June Snow v2, frames 469–576'
    s['starLocation']=[float(k) for k in crown]
    s['deckBase']=[X,Y,Z]
    (tmp/'treeInfo.json').write_text(json.dumps({'star':list(crown),'base':[X,Y,Z]}),encoding='utf-8')
    bpy.context.preferences.filepaths.save_version=0
    if hasattr(bpy.context.preferences.filepaths,"file_preview_type"):bpy.context.preferences.filepaths.file_preview_type="NONE"
    ## bpy.ops.wm.save_as_mainfile(filepath=str(root/'圣诞树_屋顶.blend'),compress=True)
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    if 'look' in args:
        s.render.resolution_percentage=160
        s.cycles.samples=16
        s.render.filepath=str(tmp/'spruce'/'look.png')
        bpy.ops.render.render(write_still=True)
    if 'all' in args:
        s.frame_start=37; s.render.filepath=str(output/'tree-')
        bpy.ops.render.render(animation=True)
    tell('finished')
if __name__=='__main__':run()

