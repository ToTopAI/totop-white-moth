"""Constrained shutter-time IK. Follow the approved arc and lock the end point at every sampled time."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
D=Path(__file__).resolve().parent
W=D.parent/'work'
data=np.load(W/'sub-steps.npz')
F=data['frames']; M=data['mat'];O=M[:,1:,:3,3]
def mag(x):return np.linalg.norm(x,axis=-1,keepdims=True)
def u(x):return x/mag(x)
def dot(x,y):return (x*y).sum(axis=-1,keepdims=True)
def rot(a,b):
    a=u(a);b=u(b);x,y,z=np.moveaxis(np.cross(a,b),-1,0);zero=x*0
    k=np.stack([zero,-z,y,z,zero,-x,-y,x,zero],axis=-1).reshape(*a.shape[:-1],3,3)
    return np.eye(3)+k+(k@k)/(1+dot(a,b)[...,None])
rest=np.array([[100,747,320],[114,702,232],[197,711,274],[278,814,199],[296,833,175]],float)
l=mag(np.diff(rest,axis=0)).reshape(-1)
tip=np.broadcast_to(rest[-1],O[:,0].shape)
base=O[:,0];wrist=tip+l[3]*u(O[:,3]-O[:,4])
knee=wrist+l[2]*u(O[:,2]-O[:,3])
axis=u(knee-base);d=mag(knee-base)
span=(l[0]**2+d**2-l[1]**2)/(2.*d)
origaxis=u(O[:,2]-base)
old=O[:,1]-base
pole=u(old-origaxis*dot(origaxis,old))
shoulder=base+axis*span+u(pole-axis*dot(axis,pole))*np.sqrt(l[0]**2-span**2)
replacement=np.stack([base,shoulder,knee,wrist,tip],axis=1)
delta=rot(np.diff(O,axis=1),np.diff(replacement,axis=1))
new=delta@M[:,1:-1,:3,:3]
dst=np.concatenate((new,np.broadcast_to(np.eye(3),(len(F),1,3,3))),axis=1)
parents=np.concatenate((M[:,:1,:3,:3],new),axis=1)
local=np.swapaxes(parents,-1,-2)@dst
mat=Rotation.from_matrix(local.reshape(-1,3,3)).as_matrix().reshape(local.shape)
np.savez(W/'shutter.npz',frames=F,Eangles=mat,world=replacement)
print(len(F),'steps, maximum segment length error',np.max(np.abs(mag(np.diff(replacement,axis=1))[:,:,0]-l)))
print('max shift from curve',np.max(mag(replacement-O)),'max frame pose shift',np.max(mag(replacement[::16]-O[::16])))
