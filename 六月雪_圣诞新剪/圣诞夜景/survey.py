"""Blender scene reader: recover the dimensions of the real tower cores, the boat transform and the water surface."""
from pathlib import Path
import bpy,math,sys,time,json
import numpy as np
scene=bpy.context.scene
film=sys.argv[sys.argv.index('--')+1]
out=Path(__file__).resolve().parent/'work'
def log(*a):print(film,*a,flush=True)
def vector(v):return [round(float(t),5) for t in v]
def verts(o):
    arr=np.empty((len(o.data.vertices),3),dtype='f')
    o.data.vertices.foreach_get('co',arr.ravel())
    return arr
def bounds(o,M):
    p=np.array(o.bound_box)
    a=p@M[:3,:3].T+M[:3,3]
    return vector(a.min(axis=0)),vector(a.max(axis=0))
towers=[];other=[]
for o in scene.objects:
    if o.type!='MESH' or o.hide_render:continue
    if ' / structure' in o.name:
        vi=np.array([o.data.vertices[i].co for i in range(8)])
        diff=vi.max(axis=0)-vi.min(axis=0)
        m=4.30 if o.get('detail',1)>=2 else .624
        if diff[0]<3 or diff[1]<3 or diff[2]<2:continue
        xs=o.matrix_world.translation
        towers.append(dict(name=o.name.split(' / structure')[0],center=vector(xs),base=float(vi[:,2].min()),top=float(vi[:,2].max()),wide=round(float(diff[0]+m),4),deep=round(float(diff[1]+m),4),yaw=float(o.rotation_euler.z),lod=int(o.get('detail',0))))
    elif film=='A' and o.users_collection and (o.users_collection[0].name.startswith(('12.2','04.2','04.3')) or 'guard' in o.name.lower()):
        lo,hi=bounds(o,np.asarray(o.matrix_world))
        if lo[1]<80. and hi[1]>35. and hi[0]>-40. and hi[2]>-47.:other.append([o.name,lo,hi])
log('tower count',len(towers),'first',towers[:2])
(out/f'roofs{film}.json').write_text(json.dumps(towers,ensure_ascii=False,indent=1),encoding='utf-8')
if film=='C':
    water=scene.objects['Water / Gerstner surface']
    boat=next(o for o in scene.objects if o.name.startswith('Passenger ferry'))
    allt=list(boat.children_recursive)
    for child in allt:
        if child.type=='MESH':
            M=boat.matrix_world.inverted_safe()@child.matrix_world
            lo,hi=bounds(child,np.asarray(M))
            other.append([child.name,lo,hi])
    log('ferry components',len(allt),'water',len(water.data.vertices))
    keep={water,boat,*allt}
    for ob in scene.objects:
        if ob not in keep and ob.type in ('MESH','CURVES','CURVE','FONT','LIGHT','CAMERA','VOLUME'):ob.hide_viewport=True
    bpy.context.view_layer.update()
    fdepth=np.sort(np.r_[np.geomspace(2.41,1235.,363),np.linspace(259.,326.,62)])
    frames=np.arange(302,485)
    levels=np.empty((len(frames),425,234),np.int16)
    xi=np.r_[np.arange(0,465,2),465]
    poses=[]
    for k,f in enumerate(frames):
        scene.frame_set(int(f+1))
        dg=bpy.context.evaluated_depsgraph_get()
        m=boat.evaluated_get(dg)
        poses.append(np.asarray(m.matrix_world).copy())
        v=verts(water.evaluated_get(dg)).reshape((425,466,3))
        levels[k]=np.clip((v[:,xi,2]+120.)*5000.,-32760.,32760.).astype('i2')
        if k%60==0:log('frame',int(f),'ferry',vector(m.matrix_world.translation),'height',v[:,:,2].min(),v[:,:,2].max(),'depth grid offset',np.abs(v[:,228,1]+1216.-fdepth).max())
    np.savez(out/'quay.npz',frames=frames,boat=np.array(poses,'f'),water=levels,d=fdepth.astype('f'),s=(xi/465*2.32-1.16).astype('f'))
(out/f'extra{film}.json').write_text(json.dumps(other,ensure_ascii=False,indent=1),encoding='utf-8')
log('saved',len(other))

