"""Blender right front-leg flight retake. The existing mid-leg and all original
camera, claw, fur, wing and light animation are inherited in place."""
from pathlib import Path
import bpy,numpy as np,sys,os,json,math,time,argparse
from mathutils import Matrix,Quaternion
D=Path(__file__).resolve().parent;F=D.parent;W=F/'work';Q=F/'review'
P=F.parents[3]/'../动作_v02/三维工程'
sys.path.insert(0,str(P))
from base import gpu,stamp,fcurves
s=bpy.context.scene;obj=s.objects
assert s.get('film')=='C'
groups=dict(E=['Front / E%02d / axis'%j for j in range(4)]+['01.4  /  E metatarsus'],
            R1=['Hind / 2.%d / axis'%j for j in range(1,6)]+['Hind / anchor 1'])
def newpose(tag):
    src=np.load(W/f'take-{tag}.npz')
    fr=src['frames']
    airborne=s.get('film')=='C'
    for key,group in groups.items():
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
    if 'curl' in src:
        for j in range(4):
            ob=obj['Grip / E'+str(j+1)]
            assert ob.rotation_mode=='XYZ'
            curves=sorted([c for c in fcurves(ob) if c.data_path=='rotation_euler'],key=lambda c:c.array_index)
            assert len(curves)==3
            for a,c in enumerate(curves):
                old=np.empty(len(c.keyframe_points)*2,'f')
                c.keyframe_points.foreach_get('co',old)
                old=old.reshape(-1,2)
                sel=(old[:,0]>=304)&(old[:,0]<=fr[-1]+1)
                # Sit on the original fcurve until the foot is clear of the ledge.
                # It includes a fitted rest angle on digits 3 and 4. Ease from
                # that native open hand to the screened curl target, retaining
                # the four small delays between digits.
                sec=old[sel,0]-1.
                delay=[1.2,0.,2.65,1.84][j]
                on=np.clip((sec-(308.+delay))/12.,0.,1.)
                on=on*on*on*(10.+on*(-15.+6.*on))
                target=np.interp(sec,fr,src['curl'][:,j,a])
                old[sel,1]=(1.-on)*old[sel,1]+on*target
                c.keyframe_points.foreach_set('co',old.ravel())
                c.update()
            ob.update_tag()
    s['east_foreleg_version']=tag
    s.frame_set(304);bpy.context.view_layer.update()
    for f in [303,316,324,336,355,367,392,404,419,433]:
        s.frame_set(f+1)
        for key,group in groups.items():
            p=np.array([list(obj[name].matrix_world.translation) for name in group])
            error=np.max(np.linalg.norm(p-src[key][f-int(fr[0])],axis=1))
            if error>.0025:raise RuntimeError((tag,key,f,error,p,src[key][f-int(fr[0])]))
        stamp('Rig validated',tag,f,np.round(p[3],2))
    return src

bounds={}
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
    if f in bounds:
        b=bounds[f]
        s.render.border_min_x=b[0]/1080.;s.render.border_max_x=b[2]/1080.
        s.render.border_max_y=1.-b[1]/1920.;s.render.border_min_y=1.-b[3]/1920.
    s.frame_set(f+1)
    s.render.filepath=str(path)
    c=s.camera
    meta={'film':s.get('film','A'),'f':f+1,'width':1080,'height':1920,'lens':c.data.lens,'aperture':c.data.dof.aperture_fstop,'focus':c.data.dof.focus_distance,'pose':np.asarray(c.matrix_world).tolist()}
    meta.update(border=bounds.get(f))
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
            for j in range(4):
                actions.add(obj['Grip / E'+str(j+1)].animation_data.action)
            bpy.data.libraries.write(str(D/'离塔_右前腿与爪尖.blend'),actions,compress=True,fake_user=True)
        bounds.update({int(k):v for k,v in json.loads((W/'border.json').read_text('utf8')).items()})
        setup(args.samples,args.region)
        for n in picks:
            p=dest/f'{tag}{n:04d}.exr'
            if args.skip and p.is_file() and p.stat().st_size>250000:continue
            st=time.perf_counter()
            render(n,p)
            dt=time.perf_counter()-st;stamp('finished',p.name,round(dt,2),'s',p.stat().st_size)
            thermal(dt)
if __name__=='__main__':main()
