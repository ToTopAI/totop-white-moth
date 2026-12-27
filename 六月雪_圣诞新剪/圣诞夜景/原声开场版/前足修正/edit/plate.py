"""Use filmback, real depth, 208-step aerial accumulation and original film response."""
from pathlib import Path
import os,sys,time,json
import numpy as np
from develop import W,Q,R,M,L,P,F,write,image,finish
import cv2
def region(tag):
    # The main plate and the 3D replacement overlap by more than the visible length of the lens kernel.
    if tag=='flight':return 450,655,818,1247
    return 493,551,1080,1277
def bake(tag,files,wait=False):
    film='C' if tag=='flight' else 'A'
    cam=finish.Atmosphere(1080,1920,208,film);g=finish.Grade(1080,1920)
    for file in files:
        p=W/'fixed'/f'{tag}{file:04d}.exr'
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
        x0,y0,x2,y2=region(tag)
        rgb=np.clip(x[y0:y2,x0:x2]*255.+.5,0.,255.).astype('uint8')
        temp=p.with_suffix('.part')
        with temp.open('wb') as out:np.savez(out,rgb=rgb,camera_z=1,z=plane.astype('f'),box=[x0,y0,x2,y2],frame=file)
        temp.replace(npz)
        print('graded',p.name,round(time.perf_counter()-start,2),round(float(rgb.mean()),2),flush=True)
def seq(spec):
    for a in spec.split(','):
        v=[int(i) for i in a.split(':')]
        yield from (range(v[0],v[1]+1) if len(v)>1 else [v[0]])
if __name__=='__main__':bake(sys.argv[1],list(seq(sys.argv[2])),'--wait' in sys.argv)
