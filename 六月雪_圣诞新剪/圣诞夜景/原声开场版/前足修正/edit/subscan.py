"""Read the interpolated chest, joint transforms and wrist direction throughout
each shutter interval, with the static buildings and the heavy groom disabled."""
from pathlib import Path
import sys,bpy,time,numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D))
from take_scene import s,obj,groups,newpose,W,Q
s.render.threads_mode='FIXED';s.render.threads=2
keep=set(obj[n] for n in sum(groups.values(),[]));keep.add(s.camera)
for o in list(keep):
    while o.parent:keep.add(o.parent);o=o.parent
for o in s.objects:
    if o not in keep:o.hide_viewport=True
newpose('final')
chain=[obj[n] for n in groups['E']]
chain.insert(0,chain[0].parent)
# Uniform support keys plus shutter edges and exact half-frame evaluation.
sub=np.sort(np.unique(np.round(np.r_[np.arange(0,1,1/12),.109,.218,.782,.891],6)))
frames=(np.arange(378,578)[:,None]+sub[None,:]).ravel().tolist()+[578.]
mats=[]
for f in frames:
    s.frame_set(int(f)+1,subframe=float(f%1.))
    mats.append(np.stack([np.asarray(o.matrix_world) for o in chain]))
mats=np.asarray(mats)
np.savez(W/'sub-steps.npz',frames=frames,mat=mats)
print('Samples',mats.shape,np.min(mats[:,5,:3,3],axis=0),np.max(mats[:,5,:3,3],axis=0))
