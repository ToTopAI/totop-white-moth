"""Measure the four visible hook tips in Blender before and after the IK retake.
Frame IDs are 0-based. Also sample half-frames to catch shutter interpolation defects."""
from pathlib import Path
import sys,bpy,time,numpy as np,json
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from locked import s,obj,groups,newpose,W,Q
flight=s.get('film')=='C'
tag='flight' if flight else 'final'
raw=np.load(W/('rig-C.npz' if flight else 'rig.npz'))
s.render.threads_mode='FIXED';s.render.threads=3
# The transforms are completely keyed. Avoid evaluating the city and the groom while measuring.
names=set(sum(groups.values(),[]))
keep=set(obj[n] for n in names)
tipmesh=[obj[f'E/ Unguis {q}'] for q in range(4)]
keep.update(tipmesh);keep.add(s.camera)
for o in list(keep):
    while o.parent:keep.add(o.parent);o=o.parent
for o in s.objects:
    if o not in keep:o.hide_viewport=True
bpy.context.view_layer.update()
def coords(ob):
    pts=np.empty(len(ob.data.vertices)*3,dtype=np.float32)
    ob.data.vertices.foreach_get('co',pts)
    return pts.reshape(-1,3).astype(np.float64)
tips=np.asarray([np.r_[coords(o)[-14:].mean(axis=0),1.] for o in tipmesh])
def read():
    return np.stack([(np.array(o.matrix_world,dtype=float)@pt)[:3] for o,pt in zip(tipmesh,tips)])
def frame(f):
    s.frame_set(int(f)+1,subframe=float(f)%1.)
def points(key):
    return np.asarray([list(obj[a].matrix_world.translation) for a in groups[key]])
seq=np.arange(303,330.1,.5) if flight else np.arange(432,575.1,.5)
baseline=[]
for f in seq:
    frame(f);baseline.append(read())
baseline=np.asarray(baseline)
data=newpose(tag)
world=[];errors=[];ang=[];projected=[];lengths=[];motion=[]
for f in seq:
    frame(f)
    q=points('E');mid=points('R1');world.append(read())
    if float(f).is_integer():
        i=int(f-data['frames'][0])
        errors.append(np.max(np.linalg.norm(np.vstack((q-data['E'][i],mid-data['R1'][i])),axis=1)))
    lengths.append(np.linalg.norm(np.vstack([np.diff(q,axis=0),np.diff(mid,axis=0)]),axis=1))
    m=np.asarray(s.camera.matrix_world.inverted())
    def project(r):
        a=r@m[:3,:3].T+m[:3,3]
        return a[:,:2]/a[:,2:3]*np.array([-1.,1.])*s.camera.data.lens*1920/36.+[540.,960.]
    traced=project(q);projected.append(traced)
    a=traced[-1]-traced[2]
    ang.append(np.degrees(np.arctan2(*a)))
    motion.append(np.stack([traced[0],traced[1],traced[2],traced[3],traced[4],project(mid)[-1]]))
world=np.array(world);projected=np.array(projected);lengths=np.array(lengths)
err=np.linalg.norm(world-baseline,axis=2)
jitter=np.linalg.norm(world-world[:1],axis=2)
hold=np.max(jitter,axis=0)
report={'take':tag,'render_frames':[float(seq[0]),float(seq[-1])],'sampled_every_frames':.5,'shutter_samples':len(seq),
'max_rig_position_error_m':float(max(errors)),'max_length_range_m':float(np.ptp(lengths,axis=0).max()),
'peri_frame_max_hook_deviation_m':np.max(err[::2],axis=0).tolist(),
'half_frame_hook_deviation_m':np.max(err[1::2],axis=0).tolist(),
'median_slope_degrees_from_vertical':float(np.median(ang)),'start_end_deg':[float(ang[0]),float(ang[-1])],
'peak_frame_motion_px':float(np.max(np.linalg.norm(np.diff(np.array(motion)[::2],axis=0),axis=2)))}
if not flight:
    report.update(max_drift_all_frames_m=hold.tolist(),max_drift_integer_frames_m=np.max(jitter[::2],axis=0).tolist())
print(json.dumps(report,ensure_ascii=False),flush=True)
(Q/f'{tag}-rig-check.json').write_text(json.dumps(report,indent=2),encoding='utf8')
np.savez(Q/f'{tag}-check.npz',frames=seq,corrected=world,original=baseline,projected=projected,slopes=ang,motion=motion)
assert max(errors)<.003 and np.ptp(lengths,axis=0).max()<.003
assert np.max(err[::2])<.003
if not flight:assert max(hold)<.00001
print('Rig passed')
