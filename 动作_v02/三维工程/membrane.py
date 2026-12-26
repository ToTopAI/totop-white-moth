"""Spanwise delay and camber in the wing frame. The leading spars and all fringe geometry share a field."""
from chain import *
import score, wings
from animate import bind,poses
def wing_motion(a,name):
    front=name[1]=='F'
    west=name[0]=='L'
    side=-1 if west else 1
    k=0 if west else 1
    s=a.score
    t=score.T
    r=s.shoulder
    g=s.flap[:,k]
    # Hinge recoil, including the loading induced by body roll on the opposite side.
    sweep=.379*g-.46*r[:,2]+.12*s.drag[:,5]
    pitch=-.64*r[:,0]+.63*s.load[:,3]+.14*g
    flap=-side*g-.587*r[:,1]+.124*s.drag[:,4]
    # Attitude is partially preserved by both wings as the body slews.
    root=vec(pitch,flap,sweep)
    if not front:
        root=delay(root,.145 if west else .187)*A([.91,.832,1.05])
    drive=score.follow(root,.396 if front else .477,.727)
    if a.film=='B':drive*=.72
    whole=r+drive
    # An impulse reaches the costa before the thin hind margin. Decay after the first overshoot.
    strain=follow(whole,1.15 if front else 1.38,.58)-whole
    return drive,whole,strain
def bindwing(a,n,core,times):
    front=n[1]=='F';left=n[0]=='L';side=-1 if left else 1
    nm={'LF':'W • forewing','LH':'W • hindwing','RF':'E • forewing','RH':'E • hindwing'}[n]
    pivot=bpy.data.objects[nm+' / pivot'];mesh=bpy.data.objects[nm+' / down & membrane']
    rest=A(wings.PROFILES[n][0][0],float)
    shape=mesh.data.shape_keys
    p=np.empty((len(mesh.data.vertices),3),'f')
    shape.key_blocks[0].data.foreach_get('co',p.ravel())
    # Disengage the old stretch keys but preserve the detailed crossvein in the train shot.
    retired=('Gust ','Flexure • ')
    for key in list(shape.key_blocks):
        if key.name.startswith(retired):mesh.shape_key_remove(key)
    for fc in list(fcurves(shape)):
        if any(n in fc.data_path for n in retired):
            shape.animation_data.action.layers[0].strips[0].channelbag(shape.animation_data.action_slot).fcurves.remove(fc)
    bind(pivot,core,CHEST,rest)
    drive,whole,strain=wing_motion(a,n)
    rush=a.film=='A'
    if rush:
        import fanning
        t=np.r_[times[::2][times[::2]<17.25],times[times>=17.25]]
        local=fanning.kinematics(a,n,drive,whole,0.)
    elif a.film=='C':
        t=np.r_[times[::2][times[::2]<10.6],times[times>=10.6]]
        local=drive
    else:
        t=times[::2];local=drive
    G=np.asarray([Rv(at(local,x)) for x in t])
    flight=a.film=='C'
    old=np.asarray([air.wing_rot(n,x) for x in t]) if flight else np.repeat(np.eye(3)[None],len(t),axis=0)
    poses(pivot,list(zip(t,G@old)))
    # Corrections on the production C fold, or a complete elastic field for the perched scenes.
    samples=25 if rush else 36 if flight else 16
    stations=np.linspace(0,1,samples+1)
    D=(p-rest).astype(np.float32)
    span=(1175. if front else 1010.)
    distance=np.minimum(.999999,np.linalg.norm(D*A([1.,.7,.75]),axis=1)/span)**1.22
    radial=distance*samples
    indices=radial.astype(int);w=(radial-indices)[:,None]
    baseLag=(.665 if front else .584)+(.023 if side>0 else 0.)
    dt=(.477 if front else .543)+(.036 if side>0 else 0.)
    scale=.835 if flight else (1.09 if a.film=='B' else 1.16)
    mats=[]
    for u in stations:
        bend=scale*((delay(whole,dt*u)-whole)*.726+u*delay(strain,.12*u)*.418)
        bend+=np.outer(.099*strain[:,1]*u*u,[.47,.32,.51*side])
        angles=fanning.kinematics(a,n,drive+bend,whole,u) if rush else drive+bend
        rad=np.asarray([Rv(at(angles,x)) for x in t])
        if flight:
            def sampled(x):
                gain=smooth(9.81,12.11,x)
                lag=(1.-gain)*baseLag+gain*((.163 if front else .194)+.009*(side>0))
                return air.station(n,x-lag*u,u)
            base=np.asarray([sampled(x) for x in t])
        else:base=old
        field=(G@old).transpose((0,2,1))@rad@base-np.eye(3)
        mats.append(field)
    M=np.stack(mats,1).reshape((len(t),-1))
    U,d,Vt=np.linalg.svd(M,full_matrices=False)
    weights=U*d[None,:]
    remain=M.copy()
    for k in range(min(32 if rush else 52 if flight else 16,len(d))):
        gain=float(np.abs(weights[:,k]).max())
        if gain<1e-7:break
        basis=(Vt[k]*gain).reshape(-1,3,3).astype('f')
        offsets=np.zeros_like(D)
        for j in range(3):
            deltaMat=basis[indices,:,j]*(1-w)+basis[indices+1,:,j]*w
            offsets+=D[:,j:j+1]*deltaMat
        delta(mesh,'Pressure / %02d'%(k+1),p+offsets,list(zip(t,weights[:,k]/gain)))
        remain-=weights[:,k:k+1]*Vt[k:k+1,:]
        if np.max(np.abs(remain))<.00046:break
    stamp('Wing',n,k+1,'modes • max correction error',round(float(np.abs(remain).max()),7))
def flutter(a,core,times):
    for n in ['LF','RF','LH','RH']:bindwing(a,n,core,times)
