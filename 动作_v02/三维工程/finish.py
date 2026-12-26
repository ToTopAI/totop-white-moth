"""Summer Snow • linear-light volume pass, diffuse lens scattering, grade and delivery frames.
Inputs are actual Cycles multilayer EXR frames, pixel ranges and filmback/camera metadata.
"""
from pathlib import Path
import os,sys,argparse,time,json,math
ROOT=Path(__file__).resolve().parent
WORK=ROOT.parent/'工作'
sys.path.insert(0,str(WORK/'packages'))
import OpenEXR,numpy as np,cv2,moderngl as gl
cv2.setNumThreads(4)

VERT='''#version 330 core
out vec2 uv;
void main(){
    uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    gl_Position=vec4(uv*2.-1.,0.,1.);
}'''
class Atmosphere:
    def __init__(self,w,h,samples=131,film="A"):
        ctx=gl.create_standalone_context(require=330)
        self.ctx=ctx
        print(ctx.info['GL_RENDERER'],w,h,flush=True)
        self.w=w;self.h=h
        source=(ROOT/('estuary.frag' if film=='C' else 'coldfront.frag' if film=='G' else 'squall.frag')).read_text(encoding='utf-8')
        if film=='B':source=source.replace('#version 330 core','#version 330 core\n#define TRAIN 1')
        pr=ctx.program(vertex_shader=VERT,fragment_shader=source)
        self.prog=pr
        self.vao=ctx.vertex_array(pr,[])
        self.geo=ctx.texture((w,h),2,dtype='f4')
        self.geo.filter=gl.NEAREST,gl.NEAREST
        self.geo.use(0);pr['depth']=0
        r=np.random.default_rng(614)
        self.cells=ctx.texture3d((96,96,96),4,r.integers(0,256,(96,96,96,4),dtype='uint8').tobytes())
        self.cells.filter=gl.LINEAR,gl.LINEAR
        self.cells.use(1);pr['cells']=1
        pr['samples']=samples
        self.projected=None
        if 'bufferLight' in pr:
            self.projected=ctx.texture((w,h),3,dtype='f4')
            self.projected.filter=gl.LINEAR,gl.LINEAR
            self.projected.use(2);pr['bufferLight']=2
        self.fbo=ctx.framebuffer(color_attachments=[ctx.texture((w,h),4,dtype='f4')])
        self.fbo.use()
    def air(self,location,lens,sec,z,mist,light=None):
        if self.projected is not None:
            self.projected.write(np.ascontiguousarray(light).tobytes())
            self.projected.use(2)
        tr=np.array(location,np.float32)
        pr=self.prog
        pr['orient'].write(tr[:3,:3].T.copy().tobytes())
        pr['origin'].value=tuple(tr[:3,3])
        pr['sec']=float(sec)
        pr['sensor'].value=(36*self.w/(lens*self.h),36/lens)
        self.geo.write(np.ascontiguousarray(np.stack((z,mist),-1),np.float32).tobytes())
        self.geo.use(0);self.cells.use(1);self.fbo.use()
        self.vao.render(mode=gl.TRIANGLES,vertices=3)
        a=np.frombuffer(self.fbo.read(components=4,dtype='f4'),np.float32).reshape(self.h,self.w,4)
        return a
def load(path):
    view=OpenEXR.File(str(path)).channels()
    data=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    raw=view['ViewLayer.Combined'].pixels[:,:,:3].astype('f')
    z=view['ViewLayer.Depth.Z'].pixels
    mist=view['ViewLayer.Mist.Z'].pixels
    return raw,z,mist,data
def blur(p,s):
    if s<.05:return p
    if s>5.5:
        h,w=p.shape[:2]
        f=4.1/s
        d=cv2.resize(p,(max(2,round(w*f)),max(2,round(h*f))),interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(d,(0,0),4.1),(w,h),interpolation=cv2.INTER_LINEAR)
    return cv2.GaussianBlur(p,(0,0),s)
def bright(x):
    return cv2.transform(x,np.array([[.22,.69,.09]],np.float32))
def lensing(x,w,rain):
    # Diffraction around tiny windows and obstruction lights. Retain local shadow texture.
    k=w/1080
    peak=np.maximum(x-.126,0)
    focus=np.maximum(x-.43,0)
    h0=blur(peak,2.42*k)
    h1=blur(peak,7.6*k)
    h2=blur(peak,22.*k)
    h3=blur(peak,54.*k)
    halation=blur(focus,3.6*k)*np.array([.063,.027,.012],np.float32)
    return x+(.139*h0+.125*h1+.104*h2+.096*h3+halation)*(1.+rain*.26)
def s_curve(x):
    # Soft shoulder and a short filmic toe, no hue rotation on the cold wing whites.
    A=.235;B=.26;C=.078;D=.186;E=.019;F=.289
    return ((x*(A*x+C*B)+D*E)/(x*(A*x+B)+D*F))-E/F
class Grade:
    def __init__(self,w,h):
        self.h=h;self.w=w
        u,v=np.meshgrid(np.linspace(-1,1,w,dtype='f'),np.linspace(-1,1,h,dtype='f'))
        self.radius=(u*u*.376+v*v*.49)**1.27
        self.edge=(1.-.36*self.radius)[:,:,None]
        self.axis=v
        self.film=np.array([.965,1.005,1.026],dtype=np.float32)
        self.y=np.array([.22,.69,.09],dtype=np.float32)
    def develop(self,x,meta):
        f=meta['f'];sec=(f-1)/24
        x=np.maximum(x,.0)
        fac=1.0
        x=lensing(x,self.w,fade(3.62,2.53,sec) if meta.get('film','A')=='A' else 0.)
        # Neutralize the last of the warm bounce on midtones without draining the lit windows.
        l=bright(x)[:,:,None]
        x=(x*.89+l*.11)*self.film
        x=x*self.edge*fac*(.795+.231*np.exp(-l*23)+.31*np.exp(-l*64)+.12*np.minimum(1.,l*1.55))
        x=s_curve(x*2.17)*(1./s_curve(6.9))
        l=np.maximum(bright(x),0.)[:,:,None]
        x=x*(.94)+l*.06
        x=np.maximum(x,0.)
        x=np.where(x<=.0031308,x*12.92,1.055*np.power(x,1/2.4)-.055)
        # Bluer blacks and a shallow optical vignette. No hue effects on clipped values.
        x=np.maximum(x*np.array([.981,.995,1.003],'f')-np.array([.009,.004,.0],'f'),0)
        x=x+.109*(x-blur(x,.94*self.w/1080+.253))
        noise=np.random.default_rng(5398+int(f)).standard_normal((self.h,self.w),dtype='f')
        grain=.00286+.00376*np.minimum(1,l)
        x+=grain*noise[:,:,None]
        return np.clip(x,.0,1.)
def fade(a,b,x):
    t=max(0.,min(1.,(x-a)/(b-a)))
    return t*t*(3.-2.*t)
def iris_coverage(z,m,info,w,t):
    # The centre Z ray can hit the out-of-focus rail while other rays still reach the city.
    # Build a continuous distance for the atmospheric contribution only, never altering the traced RGB.
    if info.get('film')=='B' and t>=15.8:
        # Several metres of parallax during the shutter interval. On the edge of a truss,
        # many rays see sky and a few see steel. Resolve fog coverage over the footprint.
        scale=5.46*w/1080.+.825
        density=blur((z<22.).astype('f'),scale)
        mask=np.minimum(1.,density*(1.-density)*18.84)
        return z,m,0.,mask[:,:,None]
    if info.get('film','A')!='A' or t>13.1 or t<1.33:return z,m,0.,0.
    rack=fade(1.33,2.14,t)*fade(4.285,3.85,t)
    k=w/1080.
    if rack>0.:
        # Average of many aperture rays, resolved over a fraction of the optical blur.
        mm=blur(m.astype('f'),(6.62*k+.882))
        return z,m+rack*(mm-m),rack,0.
    if t>=4.28 and t<12.9:
        scale=4.21*k+.689
        mix=blur((z<6.).astype('f'),scale)
        edge=np.minimum(1.,mix*(1.-mix)*9.8)
        return z,m,0.,edge[:,:,None]
    return z,m,0.,0.
def single(file,medium,grade,debug=False):
    raw,z,m,data=load(file)
    t=(data['f']-1)/24
    z,m,rack,rim=iris_coverage(z,m,data,grade.w,t)
    air=medium.air(data['pose'],data['lens'],t,z,m,raw)
    if rack>0:
        air=air+rack*(blur(air,grade.w/1080.*8.43+.7)-air)
    elif isinstance(rim,np.ndarray):
        zone=(6.16 if data.get('film')=='B' else 3.89)*grade.w/1080.+.83
        air=air+rim*(blur(air,zone)-air)
    # Subpixel fog coverage, kept out of the handrail and close roof edges.
    if debug:
        print('range',np.percentile(raw,[1,5,10,30,50,75,90,98,99.8]),'attenuation',np.percentile(air[:,:,3],[0,10,40,70,90,100]))
        cv2.imencode('.png',(np.clip(1.-air[:,:,3],0,1)*255).astype('uint8'))[1].tofile(WORK/'fog.png')
    haze=blur(air,.78)
    y=raw*(.48*air[:,:,3:]+.52*haze[:,:,3:])+air[:,:,:3]*.48+haze[:,:,:3]*.52
    if data.get('film')=='C':
        from river_optics import scatter
        scatter(y,z,air,data)
        # Humidity softens the most distant detail differently from the near boat and water.
        p=grade.w/1080.
        att=blur(np.clip((z-405.)/1280.,0.,1.),p*1.31+.28)[:,:,None]
        core=blur(y,p*1.29+.11)
        far=blur(y,p*4.83+.27)
        mist=blur(y,p*21.7)
        y=y*(1.-.471*att)+att*(.321*core+.106*far+.044*mist)
    if data.get('film')=='B':
        # Aerial subject photographed through two train windows. Suppress microscopic contrast at
        # long range, leaving the close trusses, office walls and reflections distinctly sharper.
        p=grade.w/1080.
        amount=blur(np.clip((z-45.)/704.,0.,1.)**1.42,2.35*p)[:,:,None]
        v=y*.912+.088*blur(y,8.1*p)
        soft=blur(v,1.52*p)*.728+blur(v,4.8*p)*.272
        v=v*(1.-.578*amount)+soft*.578*amount
        v=v*(1.-.214*amount)+(.044*amount)*np.array([.121,.158,.212],'f')
        y=v+.022*blur(v,22.4*p)
    if data.get('film','A')=='A':
        # Scatter from the intervening air without softening the adjacent plant deck.
        p=grade.w/1080.
        fac=blur(np.clip((z-85.)/639.,0.,1.)**1.21,1.61*p+.11)[:,:,None]
        if rack>0.:fac+=rack*(blur(fac[:,:,0],5.4*p+.66)[:,:,None]-fac)
        near=blur(y,p*1.15+.086)
        soft=blur(y,p*3.94+.078)
        far=blur(y,p*12.1+.091)
        y=y*(1.-.342*fac)+fac*(.215*near+.09*soft+.037*far)
        y+=.021*(blur(y,p*11.41)-y)
        y=y*np.array([1.052,1.026,.998],'f')
    return grade.develop(y,data)
def process():
    a=argparse.ArgumentParser()
    a.add_argument('source');a.add_argument('prefix')
    a.add_argument('-f',default='all');a.add_argument('-out',default='test')
    a.add_argument('-tag',default='grade');a.add_argument('-samp',type=int,default=132)
    a.add_argument('-debug',action='store_true');a.add_argument('-skip',action='store_true');a.add_argument('-sixteen',action='store_true')
    a.add_argument('-inflight',action='store_true',help='Consume a finite EXR range as it completes in Blender')
    a.add_argument('-reference',default='',help='Optional set of screened thumbnails in the test folder, QC only')
    v=a.parse_args()
    if v.reference:
        from render_review import gray, score
        compare=np.load(WORK/'test'/v.reference,mmap_mode='r')
        log=WORK/'test'/('continuity_'+v.out+'.jsonl')
    folder=WORK/v.source;dest=WORK/v.out;dest.mkdir(parents=True,exist_ok=True)
    if v.f=='all': files=sorted(folder.glob(v.prefix+'*.exr'))
    else:
        files=[]
        for f in v.f.split(','):
            q=list(map(int,f.split(':')))
            if len(q)==1:q=[q[0],q[0],1]
            if len(q)==2:q.append(1)
            for k in range(q[0],q[1]+1,q[2]): files.append(folder/(v.prefix+'%04d.exr'%k))
    if not files:raise FileNotFoundError(folder)
    medium=None
    for file in files:
        start=time.time()
        destfile=dest/(v.tag+file.stem[-4:]+'.png')
        if v.skip and destfile.is_file():continue
        if v.inflight:
            # The renderer writes a new file while the previous frame is graded.
            # Only read completed files. A failed producer terminates this stage as well.
            # Count awake polls rather than wall time, so closing the laptop does not eat the timeout.
            misses=0
            while not file.exists() or time.time()-file.stat().st_mtime<1.55:
                misses+=1
                if misses>300:raise TimeoutError('Missing render '+str(file))
                time.sleep(1.14)
            start=time.time()
        if medium is None:
            m=json.loads(file.with_suffix('.json').read_text(encoding='utf-8'))
            medium=Atmosphere(m['width'],m['height'],v.samp,m.get('film','A'));grade=Grade(m['width'],m['height'])
        x=single(file,medium,grade,v.debug)
        if v.reference:
            k=int(file.stem[-4:])
            metric=score(gray(x,1.),compare[k-1])
            with log.open('a',encoding='utf8') as layer:
                layer.write(json.dumps([k]+metric)+'\n')
        y=(x[:,:,::-1]*(65535 if v.sixteen else 255)+.5).astype('uint16' if v.sixteen else 'uint8')
        ok,bits=cv2.imencode('.png',y,[cv2.IMWRITE_PNG_COMPRESSION,2])
        if not ok:raise OSError('Failed to pack '+str(destfile))
        pending=destfile.with_suffix('.png.part')
        bits.tofile(pending)
        pending.replace(destfile)
        print(destfile.name,round(time.time()-start,2),flush=True)
if __name__=='__main__':process()
