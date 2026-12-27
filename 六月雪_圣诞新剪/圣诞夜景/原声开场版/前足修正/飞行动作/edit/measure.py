"""Read back actual Blender geometry including subframe positions and fingertip curl."""
from pathlib import Path
import sys, bpy, numpy as np, json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from motion import s,obj,W,Q,groups,newpose
refs=np.load(W/'rig-C.npz')
keep=set(obj[n] for group in groups.values() for n in group)
tipmesh=[obj['E/ Unguis '+str(n)] for n in range(4)]
both=['Front / W0'+str(i)+' / axis' for i in range(4)]+['01.4  /  W metatarsus']
keep.update(obj[n] for n in both);keep.update(tipmesh);keep.add(s.camera)
for item in list(keep):
    t=item.parent
    while t is not None:keep.add(t);t=t.parent
for ob in s.objects:
    if ob not in keep:ob.hide_viewport=True
s.render.threads_mode='FIXED';s.render.threads=3
bpy.context.view_layer.update()
def sample(t):
    s.frame_set(int(t)+1,subframe=float(t-int(t)))
def read(names):
    return np.array([list(obj[n].matrix_world.translation) for n in names])
def tip_local(o):
    v=np.empty(len(o.data.vertices)*3,'f')
    o.data.vertices.foreach_get('co',v)
    return np.r_[v.reshape(-1,3)[-14:].astype(float).mean(0),1.]
tipdata=[tip_local(o) for o in tipmesh]
def hooks():
    return np.asarray([(np.asarray(o.matrix_world)@local)[:3] for o,local in zip(tipmesh,tipdata)])
sample(303);initial=hooks()
data=newpose('glide')
fs=np.arange(303,439.01,.5)
cache=[];err=[];reach=[];arm=[];tips=[];original=[];keyerror=[]
for f in fs:
    sample(f)
    e=read(groups['E']);m=read(groups['R1']);l=read(both)
    foot=hooks();arm.append(e);tips.append(foot)
    cam=s.camera.data.lens*1920./36.
    inv=np.asarray(s.camera.matrix_world.inverted())
    def project(p):
        a=p@inv[:3,:3].T+inv[:3,3]
        return a[:,:2]/a[:,2:3]*np.array([-1.,1.])*cam+[540.,960.]
    proj=project(np.vstack([e,foot]))
    cache.append(proj)
    if f.is_integer():
        i=int(f-273)
        err.append(float(np.max(np.linalg.norm(e-data['E'][i],axis=1))))
        original.append(float(max(np.max(np.linalg.norm(l-refs['W'][i],axis=1)),np.max(np.linalg.norm(m-data['R1'][i],axis=1)))))
    reach.append(np.linalg.norm(np.diff(e,axis=0),axis=1))
arm=np.asarray(arm);tips=np.asarray(tips);cache=np.array(cache)
start=float(np.max(np.linalg.norm(initial-tips[0],axis=1)))
segment=float(np.ptp(np.array(reach),axis=0).max())
motion=np.linalg.norm(np.diff(cache[::2],axis=0),axis=-1)
span=np.linalg.norm(tips[:,:,:,None]-tips.transpose(0,2,1)[:,None,:,:],axis=2).max(axis=(1,2))
out={'take':'glide','frames':[int(fs[0]),int(fs[-1])],'frame_and_subframe_positions':len(fs),'max_arm_vertex_error_m':max(err),'max_foreleg_segment_length_change_m':segment,'other_left_and_mid_max_error_m':max(original),'first_frame_finger_displacement_from_same_release_m':start,'hook_spread_first_m':float(span[0]),'hook_spread_end_m':float(span[-1]),'last_visible_endpoint_frame':float(fs[np.where(cache[:,:,1].max(axis=1)>0)[0][-1]]),'max_lens_y_of_claws_at_last_sample_px':float(cache[-1,:,1].max()),'max_single_frame_2d_motion_px':float(motion.max())}
prev=Q/'pose-preflight.npz'
if prev.is_file():
    z=np.load(prev)
    out['maximum_displacement_after_blend_m']=float(np.max(np.abs(tips[fs>=326]-z['tips'][fs>=326])))
    out['foreleg_change_outside_fingers_px']=float(np.max(np.abs(cache[:,:5]-z['proj'][:,:5])))
    assert out['maximum_displacement_after_blend_m']<.001
np.savez(Q/'pose-sampling.npz',f=fs,arm=arm,tips=tips,proj=cache,span=span)
(Q/'rig-validation.json').write_text(json.dumps(out,indent=2),encoding='utf-8')
print(json.dumps(out),flush=True)
assert start<.003 and max(err)<.003 and max(original)<.003 and segment<.003 and cache[-1,:,1].max()<-10.
print('Blender geometry checks passed')

