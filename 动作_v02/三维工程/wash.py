"""Couple the passenger vessel, its bow wash and the moving river surface.
The fitted hull foot print samples the same wave modes as the water below it.
All transforms are baked into the scene. The tide and the transient are in metres."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import base
from base import *
from score import follow
from liftoff import WORLD
Z0=-120.
V=4.39
def fade(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)
def arrival(x,y):
    return 12.16+np.sqrt((x+33.)**2+(y-774.)**2+495.**2)/343.
def envelope(age):
    return (fade((age+.032)/.505)*np.exp(-.673*np.maximum(0.,age-.658))+
            .64*fade((age-1.334)/.398)*np.exp(-.895*np.maximum(0.,age-1.896)))
def field(x,y):
    # Band-limited waves under the hull. The packet is deeper than the small bow wave.
    r=y-WORLD[1]
    k=fade((r-83.)/73.)*fade((418.-r)/107.)
    width=fade((174.-np.abs(x+26.))/102.)
    for L,h,angle,phase in [(28.81,.168,.276,1.92),(18.36,.096,-.133,.055),
                              (39.26,.111,-.358,3.18),(16.34,.037,.83,4.14)]:
        wave=tau/L; a=wave*(x*sin(angle)-y*cos(angle))+phase
        mag=k*width*h
        yield mag*np.cos(a),mag*np.sin(a),sqrt(9.81*wave)
def front(x,y,t):
    k=np.zeros_like(x+y,dtype='d')
    for a,b,w in field(x,y):
        k+=b*np.cos(w*t)-a*np.sin(w*t)
    return k*envelope(t-arrival(x,y))
def sea(o):
    # Low rank separated displacement, interpolated over six stations along the gust.
    b=o.data.shape_keys.key_blocks[0]
    p=np.empty((len(b.data),3),'f');b.data.foreach_get('co',p.ravel())
    x,y,z=p.astype('d').T
    T=np.arange(16.52,24.55,1./12.)
    station=np.linspace(16.799,18.083,7)
    v=np.clip((arrival(x,y)-station[0])/(station[1]-station[0]),.0,5.9999)
    i=v.astype('i');u=(v-i).astype('f')
    offsets=[];weights=[]
    for a,b,w in field(x,y):
        for absz,fn in [(b,np.cos),(-a,np.sin)]:
            for j,delay in enumerate(station):
                band=np.maximum(0.,1.-abs(i+u-j))
                val=absz*band
                if abs(val).max()<.0003:continue
                weights.append(envelope(T-delay)*fn(w*T));offsets.append(val.astype('f'))
    M=np.asarray(weights).T;D=np.asarray(offsets)
    left,sv,right=np.linalg.svd(M,full_matrices=False)
    restore=0.
    for k,q in enumerate(sv):
        if k>19 or q<1.e-5:break
        amp=left[:,k]*q
        gain=np.max(np.abs(amp));amp/=gain
        motion=(gain*right[k].astype('f'))@D
        if abs(motion).max()<.000135:continue
        near=p.copy();near[:,2]+=motion
        delta(o,'Outer reach / swell %02d'%(k+1),near,list(zip(T,amp)))
        restore+=np.outer(amp,gain*right[k])
    err=np.max(np.sum(abs(M-restore)*np.max(abs(D),axis=1),axis=1))
    stamp('Crossing impulse / max bound in m',round(err,5))
    linear(o.data.shape_keys)
def heave(s,river,hull):
    # Read the original broad modes from the source mesh. With lateral and
    # longitudinal RMS slopes we get a little roll and a smaller pitch moment.
    b=river.data.shape_keys.key_blocks[0]
    basep=np.empty((len(b.data),3),'f');b.data.foreach_get('co',basep.ravel())
    basep=basep.reshape(425,466,3)
    T=np.arange(-.5,24.51,1./96.)
    center=-94.+V*T
    x=center[:,None,None]+np.linspace(-16.5,16.5,13)[None,:,None]+np.zeros((1,1,5))
    y=(-921.+.48*np.sin(T*.21-.3))[:,None,None]+np.linspace(-3.88,3.88,5)[None,None,:]+np.zeros((1,13,1))
    z=front(x,y,T[:,None,None])
    iy=np.interp(y,basep[:,0,1],np.arange(425.)); ix=np.interp((x+26.)/(y+1216.),np.linspace(-1.16,1.16,466),np.arange(466.))
    j=iy.astype('i');i=ix.astype('i');u=iy-j;v=ix-i
    def interpolate(surface):
        return (surface[j,i]*(1.-v)+surface[j,i+1]*v)*(1.-u)+(surface[j+1,i]*(1.-v)+surface[j+1,i+1]*v)*u
    shapes=river.data.shape_keys
    for key in list(shapes.key_blocks)[1:]:
        if not key.name.startswith('Wind sea'):continue
        fc=next(f for f in fcurves(shapes) if f.data_path==key.path_from_id('value'))
        coords=np.empty((len(b.data),3),'f');key.data.foreach_get('co',coords.ravel())
        local=coords.reshape(425,466,3)[:,:,2]+120.
        if abs(local[j,i]).max()<.0001:continue
        kf=A([k.co for k in fc.keyframe_points])
        rate=np.interp(1.+T*24.,kf[:,0],kf[:,1])
        z+=interpolate(local)*rate[:,None,None]
    sx=np.mean((x-x.mean(axis=(1,2),keepdims=True))*z,axis=(1,2))/np.var(x,axis=(1,2))
    sy=np.mean((y-y.mean(axis=(1,2),keepdims=True))*z,axis=(1,2))/np.var(y,axis=(1,2))
    w=arrival(center,-921.)
    t=T-w
    pulse=fade(t/.182)*np.exp(-1.57*np.maximum(t-.42,0.))
    pulse2=fade((t-1.55)/.25)*np.exp(-1.8*np.maximum(t-1.98,0.))
    height=follow(z.mean((1,2))-.068*pulse-.037*pulse2,1.369,.59)
    pitch=follow(-sx,1.81,.553)+np.deg2rad(-.568+.113*np.sin(.98*T))
    roll=follow(.79*sy+.031*pulse+.018*pulse2,3.189,.32)+np.deg2rad(.372*np.sin(T*1.47-.92))
    sway=follow(-.272*pulse-.134*pulse2,3.73,.536)
    hull.animation_data_clear()
    positions=A([center,-921.+.48*np.sin(.21*T-.3)+sway,Z0+height]).T
    rot=A([roll,pitch,np.deg2rad(.83*np.cos(.21*T-.3))]).T
    keys(hull,'location',zip(T[::4],positions[::4]));keys(hull,'rotation_euler',zip(T[::4],rot[::4]))
    linear(hull)
    stamp('Passage',round(w.mean(),3),'roll °',np.round(np.rad2deg([roll.min(),roll.max()]),3),
          'heave m',np.round([height.min(),height.max()],3))
def dress(s):
    if s.get('hull_ready'):raise RuntimeError('already integrated')
    base.S=s
    water=s.objects['Water / Gerstner surface']
    boat=next(o for o in s.objects if o.name.startswith('Passenger ferry'))
    sea(water);heave(s,water,boat)
    for ob in s.objects:
        if not ob.name.startswith('Kelvin wake'):continue
        # Pass the same broad displacement through the existing animated foam
        # curves. Each stroke gets its trajectory from the original foam mesh.
        for k in ob.data.shape_keys.key_blocks[1:]:
            if not k.name.startswith('Hull wake'):continue
            t=-.50+.25*int(k.name.split()[-1])
            if t<16.6:continue
            p=np.empty((len(k.data),3),'f');k.data.foreach_get('co',p.ravel())
            p[:,2]+=front(p[:,0].astype('d'),p[:,1].astype('d'),t)
            k.data.foreach_set('co',p.ravel())
    # Pick up the lights in the crest without turning the entire wake white.
    ma=next(m for m in bpy.data.materials if 'wake • beaten silver' in m.name)
    nt=ma.node_tree
    q=new(nt,'NewGeometry').outputs['Position']
    stream=new(nt,'Value').outputs[0];keys(stream,'default_value',[(-1.,-1.),(25.,25.)]);linear(nt)
    aft=add(nt,sub(nt,mul(nt,V,stream),new(nt,'SeparateXYZ',Vector=q).outputs['X']),-94.)
    edge=remap(nt,aft,-16.8,-2.1,.683,.221)
    bubbles=noise(nt,vecn(nt,'MULTIPLY',q,(.607,1.586,2.3)),1.363,3,.613,.27)
    scatter=remap(nt,bubbles,.32,.633,.116,1.488)
    bsdf=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED')
    put(bsdf.inputs['Emission Strength'],mul(nt,scatter,edge))
    s['hull_ready']='02 / Pressure front and wet wake registered to moving ferry'
if __name__=='__main__':
    src,dest=sys.argv[sys.argv.index('--')+1:]
    bpy.ops.wm.open_mainfile(filepath=str(HERE/('离塔'+src+'.blend')),load_ui=False)
    s=bpy.context.scene
    dress(s)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/('离塔'+dest+'.blend')),compress=True,relative_remap=True)
