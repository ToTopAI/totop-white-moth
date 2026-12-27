"""Use filmback, real depth, 208-step aerial accumulation and original film response."""
from pathlib import Path
import os,sys,time,json
import numpy as np
D=Path(__file__).resolve().parent;G=D.parent;F=G.parent
sys.path.insert(0,str(F/'edit'))
from develop import finish
W=G/'work';Q=G/'review';folder='trial' if '--trial' in sys.argv else ('release' if '--release' in sys.argv else 'fixed')
import cv2
def region(p):
    x,y,z,t=json.loads(p.with_suffix('.json').read_text('utf8'))['border']
    return (x+2,y+2 if y>0 else 0,z-2,t-2)
def bake(tag,files,wait=False):
    film='C'
    cam=finish.Atmosphere(1080,1920,208,film);g=finish.Grade(1080,1920)
    for file in files:
        p=W/folder/f'{tag}{file:04d}.exr'
        npz=p.with_suffix('.npz')
        if npz.exists():
            with np.load(npz) as old:
                if 'camera_z' in old:continue
        if wait:
            timeout=time.perf_counter()+380
            while not p.is_file() or time.time()-p.stat().st_mtime<1.:
                if time.perf_counter()>timeout:raise TimeoutError(str(p))
                time.sleep(.9)
        if not p.is_file():continue
        start=time.perf_counter()
        x=finish.single(p,cam,g)
        # Cycles writes the forward component, already expressed in the same
        # camera-space metres as the original volume pass.
        z=finish.OpenEXR.File(str(p)).channels()['ViewLayer.Depth.Z'].pixels
        plane=z[1::3,1::3]
        x0,y0,x2,y2=region(p)
        rgb=np.clip(x[y0:y2,x0:x2]*255.+.5,0.,255.).astype('uint8')
        temp=p.with_suffix('.part')
        with temp.open('wb') as out:np.savez(out,rgb=rgb,camera_z=1,z=plane.astype('f'),box=[x0,y0,x2,y2],frame=file)
        temp.replace(npz)
        print('graded',p.name,round(time.perf_counter()-start,2),round(float(rgb.mean()),2),flush=True)
def seq(spec):
    for a in spec.split(','):
        v=[int(i) for i in a.split(':')]
        yield from (range(v[0],v[1]+1) if len(v)>1 else [v[0]])
if __name__=='__main__':
    for name in sys.argv[1].split(','):bake(name,list(seq(sys.argv[2])),'--wait' in sys.argv)
