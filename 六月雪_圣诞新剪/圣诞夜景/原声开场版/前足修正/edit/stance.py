"""Three-dimensional IK retake for the screen-right east forefoot. The original four toe
tips retain their position, orientation and spacing on the tower, including at shutter time."""
from pathlib import Path
import numpy as np
import json,sys
F=Path(__file__).resolve().parents[1]; W=F/'work'; Q=F/'review'
T=np.load(W/'rig.npz');V=np.load(F.parent/'work/volume_A.npz')
def norm(x):return np.linalg.norm(x,axis=-1)
def u(x):return x/max(1.e-14,norm(x))
def ease(a,b,x):
    x=np.clip((x-a)/(b-a),0.,1.);return x*x*(3-2*x)
def rot(a,b):
    a=u(a);b=u(b);x,y,z=np.cross(a,b)
    k=np.asarray([[0.,-z,y],[z,0.,-x],[-y,x,0]])
    return np.eye(3)+k+k@k/(1.+np.dot(a,b))
def pr(x,P):
    v=x@P[:,:3].T+P[:,3]
    return v[...,:2]/v[...,2:]
def bends(a,b,l0,l1,pole):
    v=u(b-a)
    reach=norm(b-a)
    if not (abs(l0-l1)<reach<l0+l1):raise ValueError('out of reach')
    d=(l0*l0+reach**2-l1*l1)/(2*reach)
    return a+v*d+u(pole-v*np.dot(v,pole))*np.sqrt(l0**2-d*d)
parameters=dict(
    final=(.391,70.5,.201,.78,-8.75,-19.7,28.,1.0),
    j=(.389,69.,.194,.795,-8.6,-20.,28.,1.0),
    k=(.415,72.,.29,.754,-8.8,-18.8,28.,1.0),
    g=(.421,71,.308,.70,-8.7,-19.4,27.5,1.0),
    h=(.453,66,.325,.89,-9.,-17.6,30.,1.0),
    i=(.395,63,.532,.785,-8.3,-18.,29.,1.0),
    d=(.43,73,.30,.77,-8.9,-19.,28.,1.0),
    e=(.443,62,.42,.78,-8.4,-17.,30.,1.0),
    f=(.459,81,.706,.72,-9.,-18.,29.,1.0),
    a=(.465,98,.86,.54, -10.25,-21,27,1.0),
    b=(.373,87,.66,.46,-8.5,-19.,29,1.0),
    c=(.356,111,1.23,.62, -7.,-19.,28,.93))
# World bridge in the horizontal plane. Ankle and knee have different leverage.
def frontal(data,i,v):
    r=data[i].copy()
    l=norm(np.diff(data[0],axis=0));root=r[0]
    t=T['frames'][i]; g=ease(379,425,t)
    slope,alt,pitch,load,dx,dy,dz,_=parameters[v]
    # The high joint absorbs the main part of the stroke, the wrist a smaller delayed part.
    dz0=root[2]-314.
    dz1=data[max(0,i-1),0,2]-314.
    dz2=data[max(0,i-2),0,2]-314.
    dx0=root[0]-87
    lean=np.clip((dz1-dz2)*.11,-1,1)
    toes=np.array([296.,833.,175.])
    wrist=u(np.array([dx+dz1*.024,dy+dz2*.049,dz+.062*dz1]))
    unit3=u((1-g)*u(r[3]-toes)+g*wrist)
    end=toes+l[3]*unit3
    elev=alt+(dz0*.46+dz1*.54)*load+.31*lean
    reach=np.sqrt(l[2]**2-elev**2)
    slope+=-.00058*dz0-.00053*dx0
    arm=u(np.array([-slope,-1.,0.]))*reach+[0.,0.,elev]
    knee=end+l[2]*u((1-g)*u(r[2]-r[3])+g*u(arm))
    oldaxis=u(r[2]-root)
    oldpole=u((r[1]-root)-np.dot(r[1]-root,oldaxis)*oldaxis)
    elbow=bends(root,knee,l[0],l[1],(1-g)*oldpole+g*u(np.array([.03,(1. if v in ("d","e","f","g","h","i","j","k","final") else -1.),-pitch+.0015*dz0])))
    return np.stack([root,elbow,knee,end,toes])
def middle(data,i,v):
    # Free middle foot trails behind the front leg, turning at the tibia and tarsal hook.
    # Relative to the same thorax motion, keep the original small delayed swings.
    k=T['frames'][i]; mix=ease(380,426,k)*parameters[v][-1]
    ref=np.diff(np.median(data[56:],axis=0),axis=0)
    live=np.diff(data[i],axis=0)
    lengths=norm(np.diff(data[0],axis=0))
    aim={
    'final':[(32,58,-60),(29,-10,-36),(21,73,-49),(-45,87,-50),(-17,13,-6)],
    'j':[(31,49,-67),(36,-7,-35),(3,73,-61),(-60,90,-22),(-16,12,-9)],
    'k':[(27,53,-63),(34,3,-37),(4,43,-79),(-29,99,-27),(-16,13,-5)],
    'g':[(50,22,-66),(43,19,6),(-7,79,-54),(-50,76,-52),(-13,11,-12)],
    'h':[(30,60,-58),(38,-10,-22),(30,84,-31),(-47,89,-54),(-14,7,-11)],
    'i':[(39,50,-61),(26,-36,-12),(34,36,-72),(-40,96,-29),(-14,16,-8)],
    'd':[(34,76,-23),(34,29,15),(23,48,-72),(-44,74,-80),(-18,9,-4)],
    'e':[(42,71,-17),(34,37,22),(40,49,-71),(-39,72,-75),(-15,15,-6)],
    'f':[(22,77,-26),(31,37,25),(31,39,-89),(-25,57,-92),(-16,10,-7)],
    'a':[(57,55,-39),(34,27,26),(16,39,-78),(-48,63,-76),(-15,13,-4)],
    'b':[(46,70,-24),(28,32,21),(38,44,-64),(-59,47,-73),(-17,10,-5)],
    'c':[(42,63,-39),(46,23,22),(9,65,-77),(-69,60,-55),(-14,18,-2)]
    }[v]
    points=[data[i,0]]
    for k,(d,rg,b) in enumerate(zip(live,ref,aim)):
        follow=rot(rg,d)@u(np.array(b,float))
        swing=u(follow*.82+u(np.array(b,float))*.18)
        points.append(points[-1]+lengths[k]*u((1.-mix)*u(d)+mix*swing))
    return np.array(points)
def solve(v):
    data=dict(frames=T['frames'])
    for key,fn in [('E',frontal),('R1',middle)]:
        old=T[key].astype(float);bones=T[key+'mat'].astype(float)
        rig=[];acts=[]
        for i in range(len(old)):
            q=fn(old,i,v)
            Y=T['core'][i,:3,:3].astype(float)
            rotations=[]
            original=np.diff(old[i],axis=0);real=np.diff(q,axis=0)
            for j,(a,b) in enumerate(zip(original,real)):
                dest=rot(a,b)@bones[i,j,:3,:3]
                rotations.append(Y.T@dest)
                Y=dest
            if key=='E':dest=np.eye(3)
            else:dest=rot(original[-1],real[-1])@bones[i,-1,:3,:3]
            rotations.append(Y.T@dest)
            rig.append(q)
            acts.append(rotations)
        data[key]=np.array(rig)
        data[key+'angles']=np.array(acts)
        a=np.diff(data[key],axis=1)
        print(v,key,'max length residual',np.max(abs(norm(a)-norm(a[0]))),'max joint travel',np.max(norm(np.diff(data[key],axis=0))))
    np.savez(W/f'take-{v}.npz',**data)
    ss=[]
    for i in range(54,198):
        cam=V["P"][i+378-386]
        ff=pr(data['E'][i],cam);fg=pr(data['R1'][i],cam)
        ang=np.rad2deg(np.arctan2(np.diff(ff[2:,0]),np.diff(ff[2:,1])))
        ss.append(ang.tolist())
        if i in (92,143):print('Pose',i+378,'claw',ff.round(0).astype(int).tolist(),'mid',fg.round(0).astype(int).tolist())
    print('angles',np.quantile(ss,[0,.5,1],axis=0).round(2))
if __name__=='__main__':
    for tag in sys.argv[1:] or ['a','b','c']:solve(tag)
