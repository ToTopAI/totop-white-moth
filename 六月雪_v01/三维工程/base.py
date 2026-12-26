"""Shared modelling, material, motion and render utilities. Units are meters.
The nodal point of the first shot is at (0,0,0), with street level at -120m.
"""
from pathlib import Path
import sys, time, os, math, random, argparse, gc
import bpy
from math import sin,cos,pi,sqrt,acos,atan2,radians,exp,tan
from mathutils import Vector as V, Matrix, Quaternion
import numpy as np

HERE=Path(__file__).resolve().parent
TEX=HERE/'材质'
WORK=HERE.parent/'工作'
A=np.asarray
rng=np.random.default_rng(61506)
U=rng.uniform
N=rng.normal
random.seed(61506)
tau=math.tau
S=bpy.context.scene
FPS=24
COL=None
START=time.perf_counter()
def episode():
    return bpy.context.scene.get('film','A')
def stamp(*s):
    print('[%6.2f]'%(time.perf_counter()-START), *s, flush=True)

def unit(v):
    v=np.asarray(v,dtype=float)
    return v/np.maximum(1e-10,np.linalg.norm(v,axis=-1,keepdims=True))
def smooth(a,b,x):
    t=max(0,min(1,(x-a)/(b-a)))
    return t*t*(3-2*t)
def pulse(a,b,c,x): return smooth(a,b,x)*(1-smooth(b,c,x))
def R(x=0,y=0,z=0):
    from mathutils import Euler
    return A(Euler((radians(x),radians(y),radians(z))).to_matrix())
def fr(t):return round(t*24,4)+1
def keys(obj,prop,values):
    for t,val in values:
        setattr(obj,prop,val)
        obj.keyframe_insert(data_path=prop,frame=fr(t))
def track(obj,prop,func,dt=.25,st=-.25,en=24.25):
    keys(obj,prop,((t,func(t)) for t in np.arange(st,en+.001,dt)))
def fcurves(ob):
    ad=ob.animation_data
    if ad and ad.action:
        yield from ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves
def linear(ob):
    for c in fcurves(ob):
        for k in c.keyframe_points:k.interpolation='LINEAR'
def collection(name,root=None):
    global COL
    COL=bpy.data.collections.new(name)
    (root or S.collection).children.link(COL)
    return COL
def obj(name,data=None,parent=None,origin=(0,0,0)):
    ob=bpy.data.objects.new(name,data)
    (COL or S.collection).objects.link(ob)
    if parent:
        ob.parent=parent
        ob.matrix_parent_inverse=parent.matrix_world.inverted_safe()
    ob.location=origin
    return ob
def hub(name,pt=(0,0,0),par=None,size=3):
    o=obj(name,None,par,pt)
    o.empty_display_type='PLAIN_AXES'
    o.empty_display_size=size
    bpy.context.view_layer.update()
    return o
def setparent(ob,parent):
    ob.parent=parent
    ob.matrix_parent_inverse=parent.matrix_world.inverted_safe()
    return ob
def put(sock,x):
    if x is None: return
    if isinstance(x,bpy.types.NodeSocket):
        sock.id_data.links.new(x,sock)
    else:
        if sock.type=='RGBA' and len(x)==3: x=(*x,1.)
        sock.default_value=x
def new(nt,kind,**inputs):
    nd=nt.nodes.new('ShaderNode'+kind)
    for k,v in inputs.items():put(nd.inputs[k.replace('_',' ')],v)
    return nd
def mat(name):
    ma=bpy.data.materials.new(name)
    ma.use_nodes=True
    nt=ma.node_tree
    nt.nodes.clear()
    return ma,nt
def nosample(ma):
    try: ma.cycles.emission_sampling='NONE'
    except:pass
def finish(ma,surface,volume=None):
    nt=ma.node_tree
    out=new(nt,'OutputMaterial',Surface=surface,Volume=volume)
    # Arrange nodes in simple columns by dependency
    depths={}
    def scan(n,d):
        if depths.get(n,-1)>=d: return
        depths[n]=d
        for i in n.inputs:
            for l in i.links:scan(l.from_node,d+1)
    scan(out,0);yy={}
    for n,d in sorted(depths.items(),key=lambda p:p[1]):
        n.location=(480-d*263,yy.get(d,0))
        yy[d]=yy.get(d,0)- (690 if n.type=='BSDF_PRINCIPLED' else 315)
    return ma
def mathn(nt,op,*v,clamp=False):
    n=new(nt,'Math');n.operation=op;n.use_clamp=clamp
    for i,u in enumerate(v):put(n.inputs[i],u)
    return n.outputs[0]
def vecn(nt,op,*v):
    n=new(nt,'VectorMath');n.operation=op
    for i,u in enumerate(v):put(n.inputs[i],u)
    return n.outputs[1 if op in ['DOT_PRODUCT','DISTANCE','LENGTH'] else 0]
def mix(nt,f,a,b,op='MIX',cap=False):
    nd=new(nt,'MixRGB');nd.blend_type=op;nd.use_clamp=cap
    for i,e in enumerate((f,a,b)):put(nd.inputs[i],e)
    return nd.outputs[0]
def mul(nt,x,f):return mathn(nt,'MULTIPLY',x,f)
def add(nt,x,f):return mathn(nt,'ADD',x,f)
def sub(nt,x,f):return mathn(nt,'SUBTRACT',x,f)
def remap(nt,f,a,b,x=0,y=1,clamp=True):
    n=new(nt,'MapRange');n.clamp=clamp
    for i,v in enumerate((f,a,b,x,y)):put(n.inputs[i],v)
    return n.outputs[0]
def blend(nt,f,a,b):
    nd=new(nt,'MixShader')
    for i,e in enumerate((f,a,b)):put(nd.inputs[i],e)
    return nd.outputs[0]
def ramp(nt,val,data,mode='EASE'):
    nd=new(nt,'ValToRGB',Fac=val);r=nd.color_ramp;r.interpolation=mode
    r.elements.remove(r.elements[1])
    for i,(pos,col) in enumerate(data):
        if type(col) not in (tuple,list):col=(col,)*3
        p=r.elements.new(pos) if i else r.elements[0];p.position=pos;p.color=(*col,1)
    return nd.outputs[0]
def noise(nt,vec,scale,detail=4,rough=.58,dist=0):
    return new(nt,'TexNoise',Vector=vec,Scale=scale,Detail=detail,Roughness=rough,Distortion=dist).outputs[0]
def bump(nt,x,strength=.1,depth=.1,normal=None):
    return new(nt,'Bump',Height=x,Strength=strength,Distance=depth,Normal=normal).outputs[0]
def pri(nt,col,r=.45,met=0,**kwargs):
    return new(nt,'BsdfPrincipled',Base_Color=col,Roughness=r,Metallic=met,**kwargs).outputs[0]
def basic(name,col,r=.45,m=0,**kw):
    ma,nt=mat(name)
    if isinstance(col,(list,tuple)): ma.diffuse_color=(*col,1.)
    return finish(ma,pri(nt,col,r,m,**kw))
def emit(nt,c,p=1):return new(nt,'Emission',Color=c,Strength=p).outputs[0]
def luminous(name,col,power=1,sample=False):
    ma,nt=mat(name)
    if not sample:nosample(ma)
    ma.diffuse_color=(*col,1)
    return finish(ma,emit(nt,col,power))
def tex(nt,name,coords=None,ext='EXTEND',filter='Linear'):
    n=new(nt,'TexImage',Vector=coords)
    n.image=bpy.data.images.load(str(TEX/name),check_existing=True)
    n.extension=ext;n.interpolation=filter
    return n.outputs[0]
def assign(o,mats):
    if mats:
        if not isinstance(mats,(list,tuple)):mats=[mats]
        for m in mats:o.data.materials.append(m)
    return o
def mesh(name,vs,faces,mats=None,indices=None,parent=None,smooth=False,uv=None):
    me=bpy.data.meshes.new(name)
    pts=np.ascontiguousarray(vs,np.float32).reshape(-1,3)
    me.vertices.add(len(pts))
    me.vertices.foreach_set('co',pts.ravel())
    fa=np.ascontiguousarray(faces,np.int32)
    me.loops.add(fa.size);me.loops.foreach_set('vertex_index',fa.ravel())
    me.polygons.add(len(fa));me.polygons.foreach_set('loop_start',np.arange(0,fa.size,fa.shape[1],dtype=np.int32))
    if smooth:me.polygons.foreach_set('use_smooth',np.ones(len(fa),dtype=bool))
    if indices is not None:me.polygons.foreach_set('material_index',np.ascontiguousarray(indices,np.int32).ravel())
    me.update()
    ob=assign(obj(name,me,parent),mats)
    if uv is not None:
        layer=me.uv_layers.new(name="UV")
        data=A(uv,dtype=np.float32)
        if data.size==fa.size*2:xy=data.reshape(-1,2)
        else:xy=data.reshape(-1,2)[fa.ravel()]
        layer.data.foreach_set('uv',np.ascontiguousarray(xy).ravel())
    return ob
def grid(n,m,roll=False,reversed=False):
    a=np.arange((n-1)*m,dtype=np.int32).reshape(n-1,m)
    b=np.roll(a,-1,axis=1)
    if not roll:a=a[:,:-1];b=b[:,:-1]
    f=np.stack((a,a+m,b+m,b),-1).reshape(-1,4)
    return f[:,::-1] if reversed else f
def specs(o,bevel=0,n=2,weighted=False):
    if bevel:
        b=o.modifiers.new('Edge rounds','BEVEL');b.width=bevel;b.segments=n;b.harden_normals=True
    if weighted:
        a=o.modifiers.new('Face orientation','WEIGHTED_NORMAL');a.keep_sharp=True
    return o
def delta(o,name,pts,curve):
    if not o.data.shape_keys: o.shape_key_add(name='Basis')
    m=o.shape_key_add(name=name,from_mix=False)
    m.data.foreach_set('co',np.ascontiguousarray(pts,np.float32).ravel())
    m.slider_min=-2;m.slider_max=2
    keys(m,'value',curve)
    return m
def spher(name,c,sz,m,parent=None,rot=np.eye(3),res=40,dent=0):
    a,b=np.meshgrid(np.linspace(-pi/2+.00001,pi/2-.00001,res//2+1),np.arange(res)*tau/res,indexing='ij')
    v=np.stack([np.cos(a)*np.cos(b),np.cos(a)*np.sin(b),np.sin(a)],-1)
    if dent:v*=1+dent*(np.sin(a*8+b*3)+.65*np.sin(a*12-b*7))[:,:,None]
    return mesh(name,c+(v*sz)@rot.T,grid(*a.shape,True,True),m,parent=parent,smooth=True)
def spline(ctrl,sub=6):
    p=A(ctrl,float);p=np.concatenate((p[:1],p,p[-1:]),axis=0)
    a,b,c,d=(p[i:len(p)-3+i,None] for i in range(4))
    t=(np.arange(sub)/sub)[None,:,None]
    q=b+.5*((-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)
    return np.vstack([q.reshape(-1,q.shape[-1]),p[-1]])
def tubegeo(points,rads,sides=10,subdiv=5,ellip=1):
    q=spline(np.column_stack((points,rads)),subdiv) if subdiv>1 else np.column_stack((points,rads))
    p=q[:,:3];d=unit(np.gradient(p,axis=0))
    ref=np.eye(3)[np.argmin(np.max(abs(d),axis=0))]
    a=unit(np.cross(d,ref));b=np.cross(d,a)
    t=tau*np.arange(sides)[None,:,None]/sides
    v=p[:,None,:]+np.maximum(q[:,3:],.001)[:,None,:]*(np.cos(t)*a[:,None,:]+ellip*np.sin(t)*b[:,None,:])
    return v,grid(len(p),sides,True,True)
def pipe(name,points,rads,material,parent=None,sides=12,sub=5,ellip=1):
    if np.isscalar(rads):rads=np.full(len(points),rads)
    v,f=tubegeo(points,rads,sides,sub,ellip)
    return mesh(name,v,f,material,parent=parent,smooth=True)
def hair(name,pts,radii,material,parent=None):
    pts=A(pts,dtype=np.float32);n,l,_=pts.shape
    cr=bpy.data.hair_curves.new(name)
    cr.add_curves([l]*n)
    cr.position_data.foreach_set('vector',np.ascontiguousarray(pts).ravel())
    if 'radius' not in cr.attributes:cr.attributes.new('radius','FLOAT','POINT')
    cr.attributes['radius'].data.foreach_set('value',np.ascontiguousarray(np.broadcast_to(radii,(n,l)),np.float32).ravel())
    o=assign(obj(name,cr,parent),material)
    return o
CUBE=A([(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)],float)*.5
FACES=A([(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],np.int32)
class Blocks:
    def __init__(self):
        self.centers=[];self.dims=[];self.mat=[]
    def add(self,center,dims,mat):
        self.centers.append(center);self.dims.append(dims);self.mat.append(mat)
    def bake(self,name,par=None,bevel=0):
        if not self.centers:return
        vs=A(self.centers)[:,None,:]+A(self.dims)[:,None,:]*CUBE[None,:,:]
        fs=(FACES[None,:,:]+np.arange(len(vs))[:,None,None]*8).reshape(-1,4)
        mats=list(dict.fromkeys(self.mat))
        idx={m:i for i,m in enumerate(mats)}
        o=mesh(name,vs,fs,mats,np.repeat([idx[m] for m in self.mat],6),parent=par)
        return specs(o,bevel)
def block(name,c,d,m,bev=0,par=None):
    b=Blocks();b.add(c,d,m);return b.bake(name,par,bev)

def light(name,pt,aim,pwr,col,size=1,typ='AREA',rect=None,shadow=True):
    l=bpy.data.lights.new(name,type=typ);l.energy=pwr;l.color=col;l.use_shadow=shadow
    o=obj(name,l,origin=pt)
    if typ=='AREA':
        l.shape='DISK' if not rect else 'RECTANGLE'
        l.size=size
        if rect:l.size_y=rect
    elif typ=='POINT':l.shadow_soft_size=size
    elif typ=='SUN':l.angle=radians(size)
    if aim is not None:o.rotation_euler=(V(aim)-V(pt)).to_track_quat('-Z','Y').to_euler()
    return o
def setup():
    global S
    bpy.ops.wm.read_factory_settings(use_empty=True)
    S=bpy.context.scene
    S.name='六月雪  |  Summer Snow'
    bpy.context.preferences.filepaths.save_version=0
    S.render.engine='CYCLES'
    S.render.resolution_x=1080;S.render.resolution_y=1920;S.render.resolution_percentage=100
    S.render.fps=24;S.frame_start=1;S.frame_end=576
    S.render.film_transparent=False
    S.unit_settings.system='METRIC'
    S.render.image_settings.file_format='OPEN_EXR'
    S.render.image_settings.color_depth='16';S.render.image_settings.exr_codec='PIZ'
    S.render.image_settings.color_mode='RGB'
    S.view_settings.view_transform='AgX'
    S.view_settings.look='AgX - Medium High Contrast'
    S.cycles.samples=48;S.cycles.use_adaptive_sampling=True;S.cycles.adaptive_threshold=.04
    S.cycles.adaptive_min_samples=6;S.cycles.max_bounces=4
    S.cycles.diffuse_bounces=1;S.cycles.glossy_bounces=3;S.cycles.transparent_max_bounces=7
    S.cycles.transmission_bounces=2;S.cycles.volume_bounces=0
    S.cycles.sample_clamp_indirect=5;S.cycles.sample_clamp_direct=40
    S.cycles.caustics_reflective=False;S.cycles.caustics_refractive=False
    S.cycles.blur_glossy=.5
    S.cycles.use_denoising=True;S.cycles.denoiser='OPENIMAGEDENOISE';S.cycles.denoising_use_gpu=True
    S.cycles.pixel_filter_type='BLACKMAN_HARRIS';S.cycles.filter_width=1.35
    S.render.use_persistent_data=True
    S.render.use_motion_blur=True;S.render.motion_blur_shutter=.38
    S.render.filepath='//../工作/render/'
    return S
def gpu():
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX';pref.refresh_devices()
    for d in pref.devices:d.use=(d.type=='OPTIX')
    if not any(d.use for d in pref.devices): raise RuntimeError('This job needs an OptiX device')
    bpy.context.scene.cycles.device='GPU'
    stamp('Rendering with',[(d.name,d.type) for d in pref.devices if d.use])
