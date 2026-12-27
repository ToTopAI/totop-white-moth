"""Apply a compact replacement action to the existing production rig. Zero-based editorial indices."""
from pathlib import Path
import sys,os,time,json,argparse,math
import bpy, numpy as np
from mathutils import Matrix,Quaternion
D=Path(__file__).resolve().parent;F=D.parent;W=F/'work';Q=F/'review'
P=F.parent.parents[1]/'../动作_v02/三维工程'
sys.path.insert(0,str(P))
from base import gpu,stamp,fcurves
s=bpy.context.scene
obj=s.objects
groups=dict(E=['Front / E%02d / axis'%j for j in range(4)]+['01.4  /  E metatarsus'],
            R1=['Hind / 2.%d / axis'%j for j in range(1,6)]+['Hind / anchor 1'])
def pin_east():
    # This tower is static. Keep the toe carrier locked in world space even
    # between samples while the legs absorb the wing stroke at the thorax.
    ankle=obj[groups['E'][-1]]
    helper=bpy.data.objects.get('East / tower grip anchor')
    if helper is None:
        helper=bpy.data.objects.new('East / tower grip anchor',None)
        ankle.users_collection[0].objects.link(helper)
    helper.location=(296.,833.,175.);helper.empty_display_type='CUBE';helper.empty_display_size=1.75
    c=ankle.constraints.get('East / world hold') or ankle.constraints.new('COPY_TRANSFORMS')
    c.name='East / world hold';c.target=helper;c.owner_space='WORLD';c.target_space='WORLD'
    c.mix_mode='REPLACE';c.influence=1.
    helper['note']='Stationary load-bearing point above east coping, A shot only.'
    return helper

def newpose(tag):
    src=np.load(W/f'take-{tag}.npz')
    fr=src['frames']
    airborne=s.get('film')=='C'
    for key,group in groups.items():
        if not airborne and key=='E':
            with np.load(W/'shutter.npz') as dense:
                fr=dense['frames'];acts=dense['Eangles']
        else:
            fr=src['frames'];acts=src[key+'angles']
        for j,name in enumerate(group):
            b=obj[name]
            curves=sorted([c for c in fcurves(b) if c.data_path=='rotation_quaternion'],key=lambda x:x.array_index)
            assert len(curves)==4
            # Continue the existing quaternion hemisphere through the replacement interval.
            q0=Quaternion(tuple(c.evaluate(float(fr[0])) for c in curves))
            values=[]
            for m in acts[:,j]:
                q=Matrix(m).to_quaternion();q.normalize()
                if q.dot(q0)<0:q.negate()
                values.append(tuple(q));q0=q
            for a,c in enumerate(curves):
                n=len(c.keyframe_points)
                save=np.empty(2*n,'f')
                c.keyframe_points.foreach_get('co',save)
                # Write all points at once. Only this copy of the animation is changed.
                old=save.reshape(-1,2)
                prior=old[old[:,0]<fr[0]+1]
                nxt=np.column_stack((fr+1,np.array(values)[:,a]))
                after=old[old[:,0]>fr[-1]+1]
                if len(after)>0:
                    # Keep the later free-flight animation in its own original quaternion hemisphere.
                    tail=Quaternion(tuple(cc.evaluate(float(fr[-1]+2)) for cc in curves)) if a==0 else None
                    if a==0:sign=-1. if tail.dot(q0)<0. else 1.
                    after=after.copy();after[:,1]*=sign
                buf=np.concatenate((prior,nxt,after),axis=0).astype('f')
                c.keyframe_points.clear();c.keyframe_points.add(len(buf))
                c.keyframe_points.foreach_set('co',buf.ravel())
                for z in c.keyframe_points:
                    z.interpolation='BEZIER'
                    z.handle_left_type='AUTO_CLAMPED';z.handle_right_type='AUTO_CLAMPED'
                c.update()
            b.update_tag()
    if not airborne:pin_east()
    s['east_foreleg_version']=tag
    s.frame_set(430);bpy.context.view_layer.update()
    for f in ([303,310,319,328,356] if airborne else [432,476,520,575]):
        s.frame_set(f+1)
        for key,group in groups.items():
            p=np.array([list(obj[name].matrix_world.translation) for name in group])
            error=np.max(np.linalg.norm(p-src[key][f-int(fr[0])],axis=1))
            if error>.0025:raise RuntimeError((tag,key,f,error,p,src[key][f-int(fr[0])]))
        stamp('Rig validated',tag,f,np.round(p[3],2))
    return src
def bounce():
    # A local softbox for the city return. One very narrow cool edge keeps the
    # load-bearing claws distinct from the dark metal coping and drifting snow.
    from mathutils import Vector
    if bpy.data.lights.get('East cap / soft edge'):return
    for name,p,aim,lum,col,sz,sy,spread in [
        ('East cap / soft edge',(344.,775.,231.),(286.,821.,187.),6140.,(.735,.848,1.),47,9,83),
        ('East cap / windows',(268.,787.,148.),(298.,831.,171.),2130.,(1.,.646,.392),34,16,83),
        ('East foreleg / upper return',(209.,636.,290.),(240.,708.,245.),7910.,(.78,.861,1.),94,34,83)]:
        l=bpy.data.lights.new(name,'AREA');l.energy=lum;l.color=col;l.use_shadow=True
        light=bpy.data.objects.new(name,l);s.collection.objects.link(light)
        light.location=p;light.visible_glossy=False
        l.shape='RECTANGLE';l.size=sz;l.size_y=sy;l.spread=math.radians(spread)
        light.rotation_euler=(Vector(aim)-Vector(p)).to_track_quat('-Z','Y').to_euler()
def setup(ns,clip):
    if "--cpu" in sys.argv:
        s.cycles.device="CPU";s.cycles.denoising_use_gpu=False;s.render.threads_mode="FIXED";s.render.threads=6
    else:gpu()
    s.render.engine='CYCLES';s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
    s.render.fps=24;s.render.use_persistent_data=True
    s.cycles.samples=ns;s.cycles.use_denoising=True
    s.cycles.adaptive_threshold=.018 if ns>=144 else .022 if ns>=96 else .028 if ns>=48 else .042
    s.cycles.adaptive_min_samples=16 if ns>=144 else 12 if ns>=96 else 6
    s.render.use_motion_blur=True
    s.render.image_settings.media_type='MULTI_LAYER_IMAGE'
    s.render.image_settings.use_exr_interleave=True
    bpy.context.view_layer.use_pass_z=True;bpy.context.view_layer.use_pass_mist=True
    s.world.mist_settings.start=0;s.world.mist_settings.depth=4100 if s.get("film")=="C" else 1600;s.world.mist_settings.falloff='LINEAR'
    s.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    s.render.image_settings.color_mode='RGB';s.render.image_settings.color_depth='16'
    s.render.use_border=clip!='full';s.render.use_crop_to_border=False
    if clip!='full':
        b=(404,480,1080,1248) if clip=='short' else (492,550,1080,1278)
        if s.get('film')=='C':b=(449,654,819,1248)
        s.render.border_min_x=b[0]/1080.;s.render.border_max_x=b[2]/1080.
        s.render.border_max_y=1.-b[1]/1920.;s.render.border_min_y=1.-b[3]/1920.
def render(f,path):
    s.frame_set(f+1)
    s.render.filepath=str(path)
    c=s.camera
    meta={'film':s.get('film','A'),'f':f+1,'width':1080,'height':1920,'lens':c.data.lens,'aperture':c.data.dof.aperture_fstop,'focus':c.data.dof.focus_distance,'pose':np.asarray(c.matrix_world).tolist()}
    path.with_suffix('.json').write_text(json.dumps(meta),encoding='utf-8')
    bpy.ops.render.render(write_still=True)
def thermal(duration):
    import subprocess
    try:
        args=['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits']
        limit=time.perf_counter()+50.
        while time.perf_counter()<limit:
            deg=int(subprocess.check_output(args,timeout=4,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)).splitlines()[0].strip())
            if deg<84:break
            stamp('cooling',deg);time.sleep(2.25)
    except Exception:pass
def main():
    a=argparse.ArgumentParser()
    a.add_argument('--take',default='a,b,c')
    a.add_argument('--frames',default='521,507')
    a.add_argument('--samples',type=int,default=24)
    a.add_argument('--region',default='short')
    a.add_argument('--out',default='look')
    a.add_argument('--skip',action='store_true')
    a.add_argument('--cpu',action='store_true')
    a.add_argument('--save-actions',action='store_true')
    args=a.parse_args(sys.argv[sys.argv.index('--')+1:])
    picks=[]
    for x in args.frames.split(','):
        c=[int(t) for t in x.split(':')]
        picks.extend([c[0]] if len(c)==1 else range(c[0],c[1]+1,c[2] if len(c)>2 else 1))
    dest=W/args.out;dest.mkdir(exist_ok=True)
    for tag in args.take.split(','):
        if tag!='prev':newpose(tag)
        if args.save_actions:
            # Actions only; the linked full scene remains unmodified.
            actions=set()
            for group in groups.values():
                for name in group:
                    action=obj[name].animation_data.action
                    action.name='Snow Grip / '+name
                    actions.add(action)
            bpy.data.libraries.write(str(D/('离塔前足动作.blend' if tag=='flight' else '前足动作.blend')),actions,compress=True,fake_user=True)
        if tag in ("j","k","u","v","final"):bounce()
        setup(args.samples,args.region)
        for n in picks:
            p=dest/f'{tag}{n:04d}.exr'
            if args.skip and p.is_file() and p.stat().st_size>250000:continue
            st=time.perf_counter()
            render(n,p)
            dt=time.perf_counter()-st;stamp('finished',p.name,round(dt,2),'s',p.stat().st_size)
            thermal(dt)
if __name__=='__main__':main()
