"""Trap the coping on arrival. The two inner contact edges snap closed within one tenth of a second.
Loads persist beyond contact, with rapid damping at the joint and a slower transfer to the parapet.
"""
from base import *
from cinematography import curve
import score
# Times are in scene seconds. Primary contact reaches the sill on frame 177 at 24 fps.
GRIP=7.34
def approach(t):
    dis=1.-smooth(5.89,7.437,t)
    look=1.-smooth(6.096,7.419,t)
    x=24.*dis+11.24*pulse(5.96,6.78,7.451,t)
    y=-42.*look-4.12*pulse(6.16,6.96,7.446,t)
    # A controlled arc. Keep the wrist high until the last third, then apply weight to the tips.
    z=58.*(1.-smooth(6.53,7.446,t))+5.63*pulse(5.83,6.77,7.405,t)
    z-=.73*smooth(7.337,7.45,t)+.73*smooth(7.413,7.776,t)
    z-=.146*pulse(7.409,7.494,7.697,t)
    return A([x,y,z])
def loose(t,i):
    begin=GRIP+[-.044,-.028,-.049,-.019][i]
    return 1.-smooth(begin,begin+[.094,.096,.089,.091][i],t)
def grasp(t,i):
    # Open on the way down so there is no leisurely second finger 'performance'.
    open0=[[ -12.1,16.7,7.],[-11.6,-14.5,-6.8],[13.8,-5.2,5.7],[7.9,16.3,-3.6]][i]
    u=loose(t,i)
    ready=.854+.146*smooth(6.45,7.16,t)
    q=A(open0)*u*ready
    touch=0.  # Recoil is carried by the wrist and the coping, clear of the facade.
    q+=A([[1.13,-.89,.47],[.8,.767,-.66],[-.81,.45,-.32],[-.37,-.79,.91]][i])*touch
    return np.deg2rad(q)
def pinch(joint,q,times):
    from animate import bind,poses,pivot
    rest=[(-84,745,185),(-66,745,186),(-42,762,193.2),(-89,767,187)][q]
    claw=bpy.context.scene.objects['W/ Unguis '+str(q)]
    # Tip tucked around the corner. Distal motion is centered on the last real joint of the mesh.
    if claw.parent!=joint:raise RuntimeError((claw.name,claw.parent.name))
    hinge=pivot('Grip / W%d • claw hinge'%(q+1),joint.users_collection[0],1.7)
    bind(hinge,joint,(-66.,747.,210.),rest)
    bind(claw,hinge,rest,(0.,0.,0.))
    v=A([(-23.,14.,-2.),(-24.,-10.,1.4),(15.2,-3.,4.),(1.74,22.9,3.08)][q])
    def pos(t):
        u=loose(t-.011,q)
        tap=pulse(7.396+.004*q,7.478+.007*q,7.671+.008*q,t)
        return R(*(v*(u)))
    poses(hinge,[(t,pos(t)) for t in times])
def rephase(s):
    # Retime the original roof geometry as well as the new edge strips. Each mesh stays in world space.
    times={'First hook':[1.,7.34,7.472,7.579,7.674,7.959,24.],
        'Second hook':[1.,7.361,7.465,7.634,7.761,8.018,24.],
        'Buckling / contact':[0.,7.335,7.429,7.577,7.712,7.946,24.]}
    nb=0
    for o in s.objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        shape=o.data.shape_keys
        names=[k for k in times if shape.key_blocks.get(k)]
        if not names:continue
        for f in fcurves(shape):
            for name in names:
                if ('"'+name+'"') not in f.data_path:continue
                kf=f.keyframe_points
                if len(kf)!=len(times[name]):continue
                for k,t in zip(kf,times[name]):
                    k.co[0]=fr(t)
                    k.handle_left_type=k.handle_right_type='AUTO_CLAMPED'
                f.update();nb+=1
    # A real splash at both points of impact. The drops are airborne before the body has finished loading the sill.
    old=s.objects.get('West / rain shaken off the cap')
    if old:
        base=__import__('base')
        base.COL=old.users_collection[0]
        ma=old.data.materials[0]
        bpy.data.objects.remove(old,do_unlink=True)
        sr=np.random.default_rng(12991)
        n=414
        ids=sr.integers(0,2,n)
        p0=sr.normal(np.stack([np.where(ids==0,-81.,-65.4),np.full(n,747.83),np.full(n,191.79)],axis=1),(2.16,.284,.291))
        v=sr.normal((-.16,-5.449,2.75),(4.,2.05,2.25),(n,3))
        fired=7.353+sr.uniform(0,.215,n)**1.41+ids*.024
        sh=sr.normal(0.,(.126,.061,.165),(n,3,3))
        def pos(t):
            w=np.maximum(0,t-fired)
            d=p0+v*w[:,None]
            d[:,2]-=4.897*w*w
            size=np.clip(w*19.,0.,1.)*np.clip(2.245-w,0.,1.)
            return d[:,None,:]+sh*size[:,None,None]
        drop=mesh('West / rain shaken off the cap',pos(7.25),np.arange(n*3).reshape(n,3),ma)
        for j,t in enumerate(np.arange(7.25+1/16.,10.01,1/16.)):
            delta(drop,'Rain %02d'%j,pos(t),[(t-1/16.,0.),(t,1.),(t+1/16.,0.)])
        linear(drop.data.shape_keys)
    stamp('Retimed contact surface curves',nb)
