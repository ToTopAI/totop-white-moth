"""Sample the evaluated wing grid in world coordinates, including all delayed bends and parent transforms."""
import bpy,numpy as np
import base,veil
from base import fr,stamp
def apply(a,s):
    if a.film=='B':return
    if a.film=='A':
        o=bpy.data.objects['05.4 / Release from the west hindwing']
        base.COL=o.users_collection[0]
        veil.motes=list(o.data.materials)
        bpy.data.objects.remove(o,do_unlink=True)
        perched(s)
        s.frame_set(1)
        stamp('West wing, shedding aligned.')
        return
    import liftoff
    objs=[o for o in s.objects if o.name.startswith('C / ') and ('torn wake' in o.name or 'crown release' in o.name)]
    stock=list(objs[0].data.materials)
    old=objs[0].users_collection[0]
    for o in objs:bpy.data.objects.remove(o,do_unlink=True)
    if not old.objects:bpy.data.collections.remove(old)
    # Keep only the portion which actually sheds scales.
    samples={}
    def capture(key):
        if key in samples:return samples[key]
        f=fr((key+.5)/18.)
        s.frame_set(int(f),subframe=f-int(f))
        deps=bpy.context.evaluated_depsgraph_get()
        part={}
        for direction,n in [('W','LH'),('E','RH')]:
            obj=bpy.data.objects[direction+' • hindwing / down & membrane'].evaluated_get(deps)
            pts=np.empty((len(obj.data.vertices),3),'f')
            obj.data.vertices.foreach_get('co',pts.ravel())
            m=np.asarray(obj.matrix_world)
            part[n]=pts[:251*216].reshape(251,216,3)[:118,:91]@m[:3,:3].T+m[:3,3]
        samples[key]=part
        return part
    def sample(name,t,u,v):
        p=t*18.-.5;lo=int(np.floor(p+1e-9));tau=p-lo
        x=np.clip((u-.0001)*250/.99985,.0,116.99);y=np.clip(v*215,0.,89.99)
        i=x.astype(int);j=y.astype(int)
        a=(x-i)[:,None];b=(y-j)[:,None]
        def interpolate(k):
            c=capture(k)[name]
            return ((1.-a)*c[i,j]+a*c[i+1,j])*(1.-b)+((1.-a)*c[i,j+1]+a*c[i+1,j+1])*b
        start=interpolate(lo)
        return start*(1.-tau)+tau*interpolate(lo+1) if tau>1e-8 else start
    liftoff.plumes(sample,stock)
    s.frame_set(1)
    stamp('Flight shedding measured',len(samples),'states in both hindwings.')

def perched(s):
    """Shed only at the measured moving rear margin. Capture velocities as well as positions.
    Every lift, reversal and release is in the same world as the two architecture contacts.
    """
    from fanning import PEAKS
    rng=np.random.default_rng(135211)
    for side,n in [(-1,31740),(1,12640)]:
        left=side<0
        wing=s.objects[('W' if left else 'E')+' • hindwing / down & membrane']
        idx=rng.choice(5,n,p=[.237,.243,.193,.259,.068])
        span=rng.uniform(.136,.548,n)
        order=span*250.
        chord=np.clip(rng.gamma(1.26,6.34,n),0,35.94)
        # A little shake first, then four hard impacts and the beginning of a fifth.
        release=PEAKS[idx]-.133+.235*span+rng.normal(.0,.071,n)+(.024 if side>0 else 0.)
        release=np.minimum(24.194,release)
        u=order.astype('i');v=chord.astype('i');a=(order-u)[:,None];b=(chord-v)[:,None]
        ii=u*216+v
        def capture(tick,sel):
            s.frame_set(tick+1)
            ob=wing.evaluated_get(bpy.context.evaluated_depsgraph_get())
            p=np.empty((len(ob.data.vertices),3),'f')
            ob.data.vertices.foreach_get('co',p.ravel())
            m=np.asarray(ob.matrix_world)
            i=ii[sel];U=a[sel];V=b[sel]
            positions=(1.-U)*((1.-V)*p[i]+V*p[i+1])+U*((1.-V)*p[i+216]+V*p[i+217])
            return positions@m[:3,:3].T+m[:3,3]
        lo=(release*24.).astype('i')
        coords=np.zeros((2,n,3),'f')
        for tick in sorted(set(lo)|set(lo+1)):
            hit=(lo==tick)|(lo+1==tick)
            result=capture(int(tick),hit)
            coords[(tick-lo[hit]).astype(int),np.flatnonzero(hit)]=result
        weight=(release*24.-lo)[:,None]
        start=coords[0]*(1.-weight)+coords[1]*weight
        vel=(coords[1]-coords[0])*24.
        # A fraction of the shed velocity carries over, then decays in the moving air.
        impulse=vel*np.array([.096,.152,.204])
        speed=np.maximum(1.,np.linalg.norm(impulse,axis=1)/142.)
        impulse/=speed[:,None]
        off=rng.normal(0.,(1.3,.97,.911),(n,3))
        start+=off
        rate=rng.uniform(.71,1.29,n)
        ph=rng.uniform(.0,2.*np.pi,n)
        lifetime=rng.uniform(1.62,4.6,n)
        noise=rng.normal(0,1,(n,3))
        state=rng.choice(6,n,p=[.03,.095,.179,.248,.309,.139])
        sz=np.clip(rng.lognormal(.189,.521,n),.184,3.36)
        if not left:sz*=.936
        def release_pos(t):
            age=np.maximum(0.,t-release)
            tau=age*rate;gate=np.minimum(1.,age*6.7)
            rot=1.81*tau+ph+.0087*start[:,0]
            slip=.355*(1.-np.exp(-age/.355))
            loc=start+slip[:,None]*impulse
            gust=np.zeros_like(tau)
            for k in PEAKS:
                # The next downstroke advects scales already in the air.
                gust+=np.maximum(0.,1.-np.exp(-np.maximum(0.,t-k-.182)*2.75))*(release<k-.522)
            rx=loc[:,0]-(18.91*side-6.1)*tau+10.1*gate*np.cos(rot)+3.29*noise[:,0]*age-5.02*side*gust
            ry=loc[:,1]-28.3*tau+4.71*noise[:,1]*age-5.71*gate*np.cos(rot+1.17)-17.4*gust
            rz=loc[:,2]-19.4*tau-4.57*tau*tau+5.48*noise[:,2]*age+6.48*gate*np.sin(rot)-12.69*gust
            amp=gate*np.clip((lifetime-age)*1.12,0.,1.)*np.clip((rz+117.)/68.,0.,1.)*(.812+.227*np.cos(2.71*tau+ph))
            return np.stack((rx,ry,rz),axis=1),amp
        s.frame_set(1)
        label='05.4 / Pressure waves • '+('W' if left else 'E')
        veil.system(label,n,release_pos,sz,state,np.arange(19.32,24.56,1/9.),6838+side)
        stamp(label,n,'first release',round(float(release.min()),3),'last',round(float(release.max()),3))
