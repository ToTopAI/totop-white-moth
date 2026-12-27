from pathlib import Path
import numpy as np,cv2,sys,os,time,json
F=Path(__file__).resolve().parents[1];W=F/'work';Q=F/'review';M=F.parent;L=M.parent;R=L.parent
P=R/'../动作_v02/三维工程'
sys.path.insert(0,str(W/'packages'));sys.path.insert(0,str(P))
import finish
cv2.setNumThreads(3)
def image(file):
    return cv2.imdecode(np.fromfile(file,dtype='uint8'),-1)[:,:,::-1].copy()
def write(path,pix):
    dst=path.with_suffix('.part')
    ok,stream=cv2.imencode(path.suffix,pix[:,:,::-1],[cv2.IMWRITE_PNG_COMPRESSION,2])
    assert ok
    stream.tofile(dst);dst.replace(path)
def process(path,g,m,crop):
    start=time.time()
    x=finish.single(path,m,g)
    if crop:
        img=(x[524:1180,460:1068]*255+.5).astype('u1')
        write(Q/f'{path.stem}.png',img)
    else:
        img=(x*65535+.5).astype('uint16')
        write(path.with_suffix('.png'),img)
    return time.time()-start
def run(folder,frames,crop):
    m=finish.Atmosphere(1080,1920,208,'A');g=finish.Grade(1080,1920)
    for key in frames:
        p=W/folder/(key+'.exr')
        if not p.is_file():print('missing',p.name);continue
        secs=process(p,g,m,crop)
        print(p.name,round(secs,2),flush=True)
if __name__=='__main__':run(sys.argv[1],sys.argv[2:],sys.argv[1]!='hero')
