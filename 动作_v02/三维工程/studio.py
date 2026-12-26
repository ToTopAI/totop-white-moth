"""Render an inclusive range from one packed edition 02 project. See production.py for the full grade."""
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
parser=argparse.ArgumentParser()
for a in ['-nois','-mb','-reload','-bare','-skip','-cool','-dry','-cpu','-fresh']:
    parser.add_argument(a,action='store_true')
for flag,df in [('f','403'),('o','test'),('tag','v'),('project','六月雪'),('format','PNG')]:
    parser.add_argument('-'+flag,default=df)
for flag,df in [('w',540),('n',16),('hgt',0),('step',1)]:
    parser.add_argument('-'+flag,type=int,default=df)
a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
def device(S):
    if a.cpu:
        S.cycles.device='CPU'
        S.cycles.denoising_use_gpu=False
        stamp('CPU proof',S.render.threads)
    else:gpu()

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
    # For a wing transmission retake and sustained close-ups, discard the preceding Cycles scene.
    if a.fresh:S.render.use_persistent_data=False
    if a.bare:
        for ob in S.objects:
            for mod in ob.modifiers:
                if mod.name.startswith("Breeze / "):mod.show_render=False
    S.render.resolution_x=a.w;S.render.resolution_y=a.hgt or round(16*a.w/9)
    S.cycles.samples=a.n;S.cycles.use_denoising=not a.nois
    S.cycles.adaptive_threshold=.018 if a.n>=144 else .022 if a.n>=96 else (.032 if a.n>=48 else .052)
    S.cycles.adaptive_min_samples=16 if a.n>=144 else 12 if a.n>=96 else 6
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
        if a.n>=144:
            # Small defocused highlights on the rail and wet glass need more than the city-wide sample floor.
            rail=S.get('film')=='A' and 59<=f<=105
            panes=S.get('film')=='B' and (47<=f<=96 or 143<=f<=193)
            S.cycles.adaptive_threshold=.012 if rail else .015 if panes else .018
            S.cycles.adaptive_min_samples=36 if rail else 23 if panes else 16
            S.cycles.samples=max(208,a.n) if rail else max(176,a.n) if panes else a.n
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
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(a.project+'.blend')),load_ui=False)
    S=bpy.context.scene;device(S)
    render(S)
