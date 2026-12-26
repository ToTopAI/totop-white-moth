"""Build a complete scene, optionally save a portable Blend and render selected frames."""
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
parser=argparse.ArgumentParser()
for a in ['-save','-final','-nois','-mb','-reload','-bare','-skip','-cool','-nocam','-dry','-den','-norain','-cpu']:
    parser.add_argument(a,action='store_true')
for a,df in [('f','389'),('layer','body'),('o','test'),('tag','v'),('project','六月雪'),('cam','hero'),('format','PNG')]:
    parser.add_argument('-'+a,default=df)
for a,df in [('w',540),('n',12),('hgt',0),('step',1),('stop',576)]:
    parser.add_argument('-'+a,type=int,default=df)
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
def device(S):
    if a.cpu:
        S.cycles.device='CPU'
        S.cycles.denoising_use_gpu=False
        stamp('CPU proof',S.render.threads)
    else:gpu()
def build():
    S=setup();device(S)
    film={'rail':'B','river':'C'}.get(a.layer,'A')
    S['film']=film
    alt=None
    if film=='B':
        import rail as alt
        S.name='对视  |  The False Eye'
        S.frame_end=432
        S.render.motion_blur_shutter=.407
        S.render.filepath='//../工作/B_render/'
    elif film=='C':
        import liftoff as alt
        S.name='离塔  |  Liftoff'
        S.render.filepath='//../工作/C_render/'
    import atmosphere as fog
    import lepidoptera as moth
    fog.environment()
    mammoth=collection('02  |  Arctia nivis • 白蛾')
    par=hub('SILKMOTH / rig',(0,795,340),None,34)
    moth.materials()
    collection('02.1   |  thorax, head and abdomen • 体节',mammoth)
    core=moth.body(par)
    stamp('Thorax, abdomen, head and pectinate antennae')
    if a.layer!='body':
        import wings
        wings.create(mammoth,par)
        stamp('Wings')
    if a.layer not in ['body','wings']:
        import tarsi
        tarsi.create(mammoth,par)
        stamp('Legs')
    if not a.bare:moth.breeze(mammoth)
    if a.layer in ['city','full','deck','rail','river']:
        import city
        city.build()
        stamp('City')
    else: fog.layout()
    if a.layer in ['full','deck']:
        import terrace
        terrace.build()
        stamp('Terrace')
    if a.layer=='full':
        import veil
        veil.build()
        stamp('Particles and haze')
    if alt:alt.build(par,mammoth)
    collection('01   |  camera • '+{'A':'露台','B':'高架','C':'江岸'}[film])
    cam=obj(film+' | '+{'A':'Rooftop','B':'Rails','C':'Quay'}[film]+' – master',bpy.data.cameras.new('Cine 36mm'))
    S.camera=cam
    d=cam.data
    d.sensor_fit='VERTICAL';d.sensor_height=36;d.sensor_width=20.25
    d.clip_start=.018;d.clip_end=12500
    d.lens=20
    cam.rotation_euler=(pi/2+.196,0,0)
    if a.cam=='survey':
        for j in [1,6,11,15,18,19,20,28,35,56,301,353,389,455]:
            S.frame_set(j)
            eye=bpy.data.objects['Eye L']
            center=eye.matrix_world@V(sum((V(q) for q in eye.bound_box),V((0,0,0)))/8.)
            ee=A(center)
            azi,elev=atan2(ee[0],ee[1]),atan2(ee[2]+.6,np.linalg.norm(ee[:2]))
            print('EYE %3d: %s | angles %.6f %.6f | impact %s'%(j,np.round(ee,3),azi,elev,np.round(.3*ee[:2]/(ee[2]+.6),5)),flush=True)
    if a.cam=='eye':
        cam.rotation_euler=(pi/2+.496,0,-.132);d.lens=115
    if a.cam=='whole':
        cam.location=(0,-920,0)
        cam.rotation_euler=(pi/2+.231,0,0);d.lens=13
    if a.cam=='test':
        d.lens=78;cam.rotation_euler=(pi/2+.247,0,.065)
    if a.cam=='story':
        import cinematography
        cinematography.direct(cam)
    if alt:alt.direct(cam)
    for t,name in (alt.markers if alt else [(0,'I    Reflexion'),(.75,'II    Drop'),(1.5,'III    Surface'),(3,'IV    Drift'),(6,'V    Crown'),(10,'VI    Reveal'),(15,'VII    Spanning the towers'),(20,'VIII    June Snow')]):
        S.timeline_markers.new(name,frame=round(fr(t)))
    S.frame_set({'A':389,'B':344,'C':35}[film])
    bpy.context.view_layer.update()
    if film=='C':
        import moonrise
        moonrise.rain(S)
    stamp('Scene ready |',len(S.objects),'objects')
    return S
def save(S):
    S.render.use_persistent_data=True
    S.cycles.samples=96;S.cycles.adaptive_threshold=.022;S.cycles.adaptive_min_samples=12
    S.render.resolution_percentage=100
    S.render.image_settings.file_format='OPEN_EXR'
    S.render.image_settings.color_mode='RGB';S.render.image_settings.color_depth='16'
    name=str(HERE/(a.project+'.blend'))
    if a.final:
        bpy.ops.file.pack_all()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.clip_start=.015;sp.clip_end=15000
                sp.overlay.show_overlays=False
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_camera_zoom=7
    bpy.ops.wm.save_as_mainfile(filepath=name,compress=a.final,relative_remap=True)
    stamp('Saved',name)
def cooling(last):
    # Pace the render on a laptop. Do not change any system clocks, power settings, or host volume.
    import subprocess
    try:
        def temperature():
            info=subprocess.check_output(['nvidia-smi','--query-gpu=temperature.gpu','--format=csv,noheader,nounits'],timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            return int(info.splitlines()[0].strip())
        deg=temperature()
        if deg>=84:
            end=time.perf_counter()+24.
            pause=.74 if last<3. else min(3.1,.27*last)
            while deg>=81 and time.perf_counter()<end:
                time.sleep(pause);pause=1.17;deg=temperature()
    except Exception:time.sleep(min(.22*last,2.6))

def render(S):
    d=WORK/a.o;d.mkdir(parents=True,exist_ok=True)
    if a.dry:return
    if a.reload and a.bare:
        for ob in S.objects:
            for mod in ob.modifiers:
                if mod.name.startswith("Breeze / "):mod.show_render=False
    S.render.resolution_x=a.w;S.render.resolution_y=a.hgt or round(16*a.w/9)
    S.cycles.samples=a.n;S.cycles.use_denoising=not a.nois
    S.cycles.adaptive_threshold=.022 if a.n>=96 else (.032 if a.n>=48 else .052)
    S.cycles.adaptive_min_samples=12 if a.n>=96 else 6
    S.render.use_motion_blur=a.mb
    if a.format=='EXR':
        a.format='OPEN_EXR_MULTILAYER'
        S.render.image_settings.media_type='MULTI_LAYER_IMAGE'
        S.render.image_settings.use_exr_interleave=True
        bpy.context.view_layer.use_pass_z=True
        # Cyclopean rays, hit distance including subpixel coverage; used to integrate moving mist in post.
        bpy.context.view_layer.use_pass_mist=True
        S.world.mist_settings.start=0
        S.world.mist_settings.depth=4100 if S.get("film")=="C" else 1600
        S.world.mist_settings.falloff='LINEAR'
    S.render.image_settings.file_format=a.format
    S.render.image_settings.color_mode='RGB'
    S.render.image_settings.color_depth='16' if 'OPEN_EXR' in a.format else '8'
    ext='.exr' if 'OPEN_EXR' in a.format else '.png'
    frames=[]
    for e in a.f.split(','):
        if ':' in e:
            st,en,*inc=map(int,e.split(':'));frames.extend(range(st,en+1,inc[0] if inc else a.step))
        else:frames.append(int(e))
    for f in frames:
        now=time.perf_counter()
        path=d/('%s%04d%s'%(a.tag,f,ext))
        if a.skip and path.exists():continue
        S.frame_set(f)
        S.render.filepath=str(path)
        c=S.camera
        npdata={'film':S.get('film','A'),'f':f,'width':S.render.resolution_x,'height':S.render.resolution_y,'lens':c.data.lens,'aperture':c.data.dof.aperture_fstop,'focus':c.data.dof.focus_distance,'pose':A(c.matrix_world).tolist()}
        path.with_suffix('.json').write_text(json.dumps(npdata),encoding='utf-8')
        bpy.ops.render.render(write_still=True)
        stamp(f,round(time.perf_counter()-now,3),'s',path.name)
        if a.cool:cooling(time.perf_counter()-now)
    stamp('Render complete')
if __name__=='__main__':
    if a.reload:
        bpy.ops.wm.open_mainfile(filepath=str(HERE/(a.project+'.blend')),load_ui=False)
        S=bpy.context.scene;device(S)
    else:
        S=build()
    if a.save:save(S)
    render(S)
