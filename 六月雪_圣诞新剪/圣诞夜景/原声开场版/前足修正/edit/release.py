"""Carry the foreleg alignment through release. Match the original free-flight transforms once tucked."""
from pathlib import Path
import numpy as np
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation as Rot
import sys
from stance import u,norm,pr,rot,bends,W,Q,F,ease
T=np.load(W/'rig-C.npz');R=F.parent.parents[1]
V=np.load(R/'work/volume_C.npz')
A=np.load(W/'take-final.npz')
T0=np.load(W/'rig.npz')
def slerpvec(a,b,m):
    a=u(a); b=u(b)
    th=np.arccos(np.clip(a@b,-1.,1.))
    if th<1.e-5:return u(a*(1-m)+b*m)
    return (np.sin((1.-m)*th)*a+np.sin(m*th)*b)/np.sin(th)
def frontal(r,i):
    j=T['frames'][i]
    pos=r[i]
    if j<279 or j>=329:return pos.copy()
    coeff=ease(278,299,j)
    g=coeff*(1.-ease(301,328,j))
    root=pos[0];toes=pos[-1]
    l=norm(np.diff(pos,axis=0))
    delta=np.clip(root[2]-toes[2]-139.,-23.,22.)
    wrist=u(np.array([-8.75,-19.7,28.])+delta*np.array([.024,.049,.062]))
    end=toes+l[3]*slerpvec(pos[3]-toes,wrist,coeff*(1.-ease(300,325,j)))
    elevation=70.5+.74*delta
    meridian=-.391-.052*ease(301,314,j)
    axis=np.sqrt(l[2]**2-elevation**2)*u(np.array([meridian,-1.,0.]))+[0,0,elevation]
    knee=end+l[2]*slerpvec(pos[2]-pos[3],axis,g)
    oldaxis=u(pos[2]-root)
    oldpole=u(pos[1]-root-oldaxis*np.dot(pos[1]-root,oldaxis))
    polarity=slerpvec(oldpole,np.array([.03,1.,-.201]),coeff*(1.-ease(299,326,j)))
    elbow=bends(root,knee,l[0],l[1],polarity)
    return np.array([root,elbow,knee,end,toes])
def middle(r,i):
    j=T['frames'][i]
    if j<279 or j>=330:return r[i].copy()
    fixed=T0['core'][575-378,:3,:3].T
    dirs=np.diff(A['R1'][575-378],axis=0)
    q=[r[i,0]]
    for k,d in enumerate(np.diff(r[i],axis=0)):
        a=ease(278,298,j)*(1.-ease(298+k*.4,324+k*1.14,j))
        tar=T['core'][i,:3,:3]@fixed@dirs[k]
        q.append(q[-1]+norm(d)*slerpvec(d,tar,a))
    return np.asarray(q)
def dense(p):return (p[:,:-1,None,:]+np.diff(p,axis=1)[:,:,None,:]*np.linspace(.0,1,21)[None,None,:,None]).reshape(len(p),-1,3)
def solve():
    res={'frames':T['frames']}
    for k,fn in [('E',frontal),('R1',middle)]:
        poses=[]; qs=[]
        orig=T[k].astype(float)
        for i in range(len(orig)):
            q=fn(orig,i)
            m=T[k+'mat'][i,:,:3,:3].astype(float)
            old=np.diff(orig[i],axis=0);new=np.diff(q,axis=0)
            rs=[rot(d,e)@r for d,e,r in zip(old,new,m)]
            rs.append(m[-1] if k=='E' else rot(old[-1],new[-1])@m[-1])
            parents=[T['core'][i,:3,:3]]+rs[:-1]
            poses.append([a.T@b for a,b in zip(parents,rs)])
            qs.append(q)
        res[k+'angles']=np.array(poses)
        res[k]=np.array(qs)
        print(k,'max segment error',np.max(abs(norm(np.diff(res[k],axis=1))-norm(np.diff(orig,axis=1)))))
        trj=norm(np.diff(res[k],axis=0))
        print('max shift / time',np.max(trj),np.unravel_index(np.argmax(trj),trj.shape))
        print('travel per frame',np.max(trj[26:55],axis=1).round(1))
    cams=V['P']
    for j in range(303,331,3):
        i=j-277;P=cams[j-285];xx=pr(res['E'][i],P)
        print(j,xx.round().astype(int).tolist(),pr(res['R1'][i],P)[-1].round().astype(int).tolist())
    for k,l in [('R1','R3'),('R1','E'),('E','R3'),('E','W')]:
        ys=dense((res[k] if k in res else T[k])[26:54]);zs=dense((res[l] if l in res else T[l])[26:54])
        dist=[np.min(cdist(a,b)) for a,b in zip(ys,zs)]
        print('minimum',k,l,np.min(dist).round(1),303+np.argmin(dist))
    np.savez(W/'take-flight.npz',**res)
if __name__=='__main__':solve()
