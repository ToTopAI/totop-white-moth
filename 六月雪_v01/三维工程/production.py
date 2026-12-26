"""Recreate one film locally from its packed Blender scene. No downloads or network tasks."""
import sys,os,subprocess,shutil,importlib.util,argparse
from pathlib import Path
from delivery import HERE,TMP,SHOWS,MASTER
def path_to_executable(name,candidates):
    for item in candidates:
        if item and Path(item).is_file():return str(Path(item).resolve())
    found=shutil.which(name)
    if found:return found
    raise FileNotFoundError(f'Cannot find {name}. Put it on PATH or set {name.upper()} to the program path.')
def main():
    arg=argparse.ArgumentParser()
    arg.add_argument('film',choices=SHOWS)
    arg.add_argument('--stage',choices=['check','render','grade','encode','audio','inspect','all'],default='check')
    arg.add_argument('--preview',action='store_true',help='324 x 576 camera rehearsal')
    arg.add_argument('--cpu',action='store_true',help='Use Cycles CPU instead of OptiX')
    arg.add_argument('--threads',type=int,default=14)
    arg.add_argument('--frames',help='Inclusive frame subset for render or grade, e.g. 1,18,190:230')
    arg.add_argument('--replace-frames',action='store_true',help='Re-create selected EXR/PNG intermediates even when already present')
    arg.add_argument('--plan',action='store_true',help='Print commands without running them')
    a=arg.parse_args()
    if a.frames and a.stage not in ['render','grade']:arg.error('Select --stage render or --stage grade with --frames')
    title,eng,wav,duration,prefix,times=SHOWS[a.film]
    width=324 if a.preview else 1080
    seq=a.frames or f'1:{duration*24}'
    TMP.mkdir(exist_ok=True,parents=True)
    env=os.environ.copy()
    env['PYTHONUTF8']='1'
    sys.path.insert(0,str(TMP/'packages'))
    env['PYTHONPATH']=os.pathsep.join(filter(None,[str(TMP/'packages'),env.get('PYTHONPATH')]))
    blender=path_to_executable('blender',[env.get('BLENDER'),r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'])
    ffmpeg=path_to_executable('ffmpeg',[env.get('FFMPEG'),shutil.which('ffmpeg')])
    ffprobe=path_to_executable('ffprobe',[env.get('FFPROBE'),shutil.which('ffprobe')])
    env['PATH']=os.pathsep.join([str(Path(ffmpeg).parent),str(Path(ffprobe).parent),env.get('PATH','')])
    wb=env.get('VIDEO_WORKBENCH') or ''
    if not Path(wb).is_file():wb=None
    missing=[m for m in ['numpy','cv2','OpenEXR','moderngl','av','scipy','soundfile'] if not importlib.util.find_spec(m)]
    if missing:raise ImportError('Missing Python modules: '+str(missing)+' (see requirements.txt)')
    if not (HERE/(title+'.blend')).exists():raise FileNotFoundError(title)
    if not (HERE/'声音'/wav).exists() and a.stage!='audio':raise FileNotFoundError(wav)
    if a.stage=='check':
        print('OK',title,duration*24,'frames.',width,'x',round(width*16/9))
        print('Blender:',blender,'\nFFmpeg:',ffmpeg,'\nFFprobe:',ffprobe)
        print('Optional review utility:',wb or 'not installed')
        print('Destination:',TMP/(prefix+'预演.mp4') if a.preview else MASTER/(title+'_1080p.mp4'))
        return
    def run(cmd):
        argv=list(map(str,cmd))
        print(subprocess.list2cmdline(argv),flush=True)
        if not a.plan:subprocess.run(argv,cwd=HERE,env=env,check=True)
    pre=[blender,'-b','--factory-startup','--disable-autoexec','-t',max(1,a.threads),'--python-exit-code','1','--python']
    raw=prefix+('preview' if a.preview else 'render')
    dest=prefix+('draft' if a.preview else 'print')
    tag='d' if a.preview else 'c';pict='v' if a.preview else 'f'
    mode='preview' if a.preview else 'final'
    if a.stage=='inspect':run(pre+[HERE/'inspect_scene.py'])
    if a.stage=='audio':run([sys.executable,HERE/{'A':'mix.py','B':'sound_rail.py','C':'sound_river.py'}[a.film]])
    if a.stage in ('render','all'):
        cmd=pre+[HERE/'studio.py','--','-reload','-project',title,'-f',seq,'-w',str(width),'-n',10 if a.preview else 96,'-tag',tag,'-format','EXR','-o',raw,'-mb']
        if a.preview:cmd+=['-bare']
        cmd+=['-cpu' if a.cpu else '-cool']
        if not a.replace_frames:cmd+=['-skip']
        run(cmd)
    if a.stage in ('grade','all'):
        cmd=[sys.executable,HERE/'finish.py',raw,tag,'-f',seq,'-samp',98 if a.preview else 181,'-out',dest,'-tag',pict]
        if not a.preview:cmd+=['-sixteen']
        if not a.replace_frames:cmd+=['-skip']
        run(cmd)
    if a.stage in ('encode','all'):
        cmd=[sys.executable,HERE/'delivery.py','--film',a.film,'--mode',mode]
        if wb:cmd+=['--workbench',wb]
        run(cmd)
        run([sys.executable,HERE/'audit.py','--film',a.film,'--mode',mode,'--compare'])
if __name__=='__main__':main()

