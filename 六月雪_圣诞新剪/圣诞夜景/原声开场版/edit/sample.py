"""Read-only V2 mesh sampling in Blender, at source frame time. No .blend is modified.
blender --background --factory-startup --offline-mode --disable-autoexec "六月雪.blend" --python-exit-code 17 --python sample.py -- A
"""
import bpy, numpy as np, sys,time,json
from pathlib import Path
R=Path(__file__).resolve().parents[1]; out=R/'work'
film=sys.argv[sys.argv.index('--')+1]
assert film in ('A','C')
sc=bpy.context.scene
def log(*args):print(film,*args,flush=True)
grid=[('W • hindwing',251,216),('E • hindwing',251,216),('W • forewing',332,295),('E • forewing',332,295)]
wings=[sc.objects[n+' / down & membrane'] for n,nu,nv in grid]
body=[o for o in sc.objects if o.type=='MESH' and o.name.startswith(('Notum','Cranium','Eye ','Tegula','Abdominal plate '))]
body.sort(key=lambda x:x.name)
log('start',len(sc.objects),len(body),[o.name for o in body])
assert 'Cranium' in [o.name for o in body] and 'Notum' in [o.name for o in body]
torso=next(o for o in body if o.name=='Notum')
skull=next(o for o in body if o.name=='Cranium')
cam=sc.camera
# The terrace, street and high-rise facades in front of the tower can hide the shedding.
def verts(m):
    ar=np.empty(len(m.vertices)*3,np.float32)
    m.vertices.foreach_get('co',ar)
    return ar.reshape(-1,3)
def xf(ar,ob):
    m=np.array(ob.matrix_world,'f')
    return ar @ m[:3,:3].T + m[:3,3]
def obstacles():
    if film=='C':return np.empty((0,3,3),'f')
    triangles=[]
    for o in sc.objects:
        if o.type!='MESH' or o.hide_render or not o.users_collection:continue
        if not o.users_collection[0].name.startswith(('12.','12 ','13 ','04.','04 ')):continue
        if not any(x in o.name.lower() for x in ('structure','glazing','panels','office','exchange','walls','heights','tower','deck','landing','terrace','facade','front','workspaces','windows','machine','tenement','coping','bay','access')):continue
        # Select large, static triangles in front of the broad emitter. Omit small interior glasswork.
        m=o.data
        vs=xf(verts(m),o)
        if len(vs)<3 or vs[:,1].min()>1210.:continue
        m.calc_loop_triangles()
        ti=np.empty(len(m.loop_triangles)*3,np.int32)
        m.loop_triangles.foreach_get('vertices',ti)
        for start in range(0,len(ti),300000):
            a=vs[ti[start:start+300000].reshape(-1,3)]
            z=a.mean(axis=1)
            cross=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
            mask=((z[:,1]>23)&(z[:,1]<1150.)&(z[:,2]>-218.)&(np.abs(z[:,0])<.65*z[:,1]+42.)&((cross**2).sum(axis=1)>1.8))
            if mask.any(): triangles.append(a[mask])
    return np.concatenate(triangles,axis=0) if triangles else np.empty((0,3,3),'f')
blocks=obstacles()
log('stationary triangles',blocks.shape)
# All sampled objects, parents and their modifier dependencies stay live during the evaluation.
keep=set(body+wings+[cam])
for ob in list(keep):
    for m in ob.modifiers:
        obj=getattr(m,'object',None)
        if obj is not None:keep.add(obj)
    for c in ob.constraints:
        obj=getattr(c,'target',None)
        if obj is not None:keep.add(obj)
for ob in list(keep):
    while ob.parent:keep.add(ob.parent);ob=ob.parent
for ob in sc.objects:
    if ob not in keep and ob.type in ('MESH','LIGHT','CURVES','CURVE','VOLUME','POINTCLOUD'):
        ob.hide_viewport=True
for ob in keep:ob.hide_viewport=False
bpy.context.view_layer.update()
# Store an evenly distributed subsample of the evaluated membrane, including the true trailing edge.
samples=[]
for i,(n,nu,nv) in enumerate(grid):
    samples.append((np.rint(np.linspace(0,nu-1,57)).astype(int)[:,None]*nv+np.rint(np.linspace(0,nv-1,27)).astype(int)[None,:]))
t0=time.perf_counter()
fr=np.arange(386,576) if film=='A' else np.arange(285,524)
pp=[];cc=[];parts=[];shell=[];radii=[]; wingbase=[]
for idx,f in enumerate(fr):
    sc.frame_set(int(f+1))
    deps=bpy.context.evaluated_depsgraph_get()
    c=cam.evaluated_get(deps)
    k=np.asarray(c.calc_matrix_camera(deps,x=1080,y=1920,scale_x=sc.render.pixel_aspect_x,scale_y=sc.render.pixel_aspect_y))
    view=np.array(c.matrix_world.normalized().inverted())
    # P maps world coordinates to homogeneous display pixels and positive axial depth.
    vp=k@view
    pp.append(np.stack([540*(vp[0]+vp[3]),960*(vp[3]-vp[1]),vp[3]]))
    cc.append(list(c.matrix_world.translation))
    points=[]
    for w,j in zip(wings,samples):
        ob=w.evaluated_get(deps)
        points.append(xf(verts(ob.data)[j],ob))
    parts.append(points)
    b=[];r=[]
    for bo in body:
        ob=bo.evaluated_get(deps)
        p=xf(verts(ob.data),ob)
        cen=.5*(p.min(axis=0)+p.max(axis=0))
        b.append(cen);r.append(.5*(p.max(axis=0)-p.min(axis=0)))
    shell.append(b);radii.append(r)
    if idx%30==0 or idx==len(fr)-1:
        q=np.array(b)@pp[-1][:,:3].T+pp[-1][:,3]
        head=q[body.index(skull)]
        log(int(f),'camera',np.round(cc[-1],2),'head pixel',np.round(head[:2]/head[2],1),'head z',round(head[2],2),'seconds',round(time.perf_counter()-t0,2))
a=out/('volume_'+film+'.npz')
np.savez(a,frame=fr,P=np.array(pp,'f'),C=np.array(cc,'f'),wings=np.array(parts,'f'),shell=np.array(shell,'f'),radii=np.array(radii,'f'),labels=[o.name for o in body],blocks=blocks)
log(a.name, a.stat().st_size)

