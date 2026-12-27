"""Develop a local foreleg change in the existing linear plates before city lights,
airborne powder, snow in the lens and the film grain are applied."""
from pathlib import Path
import sys,os,time,json
import numpy as np,cv2,av
from fractions import Fraction
from PIL import Image,ImageDraw,ImageFont
D=Path(__file__).resolve().parent;G=D.parent;Q=G/'review';W=G/'work';F=G.parent
sys.path.insert(0,str(F/'edit'))
from picture import Retake,night,ease,frame_at
from kinetics import V,T,pr,index,origP
class Match(Retake):
    def __init__(self,tag,trial=False):
        super().__init__('river')
        self.boxfolder=W/('trial' if trial else 'fixed')
        self.tag=tag
        self.arm=np.load(W/f'take-{tag}.npz')['E']
        self.qc={}
    def alpha(self,f,x0,y0,x2,y2):
        m=np.zeros((y2-y0,x2-x0),dtype=np.uint8)
        for h in [f-1,f,f+1]:
            pos=self.arm[index(h),-1]
            P=V['P'][h-285]
            gain=1./(P[2,:3]@pos+P[2,3])*np.linalg.norm(P[0,:3]-540*P[2,:3])
            points=[]
            for group in [origP['E'],self.arm]:
                raw=group[index(h)]
                path=(pr(raw,P)-[x0,y0]).round().astype('i')
                points.extend(path)
                cv2.circle(m,tuple(path[-1]),int(np.ceil(gain*55))+10,1,-1)
                for j in range(4):
                    width=2*int(8+gain*(23 if j<1 else 14))
                    cv2.line(m,tuple(path[j]),tuple(path[j+1]),1,width,lineType=cv2.LINE_8)
            cv2.fillConvexPoly(m,cv2.convexHull(np.array(points,dtype='i')),1,lineType=cv2.LINE_8)
        if not m.any():return m.astype('f')
        if y0==0 and f>=429:
            m[:min(14,len(m))]=np.maximum(m[:min(14,len(m))],m[0:1])
        dist=cv2.distanceTransform(1-m,cv2.DIST_L2,cv2.DIST_MASK_PRECISE)
        alpha=ease(dist,44.,4.).astype('f')
        alpha*=ease(np.arange(x0,x2,dtype='f'),x0+12,x0+45)*ease(np.arange(x0,x2,dtype='f'),x2-12,x2-45)
        y=np.arange(y0,y2,dtype='f')[:,None]
        if y0>0:alpha*=ease(y,y0+12,y0+45)
        alpha*=ease(y,y2-12,y2-45)
        return alpha
    def changed(self,f,raw,wait=False):
        pc=super().blend(f,raw)
        if f>438:return pc
        folder=self.boxfolder
        if f<=326 and self.tag=='glide' and ('--release' in sys.argv or (W/'release'/f'glide{f:04d}.npz').exists()):folder=W/'release'
        cache=folder/f'{self.tag}{f:04d}.npz'
        if wait:
            timeout=time.perf_counter()+600.
            while not cache.is_file():
                if time.perf_counter()>timeout:raise TimeoutError(str(cache))
                time.sleep(.65)
        with np.load(cache) as npz:
            assert f==int(npz['frame'])
            rgb=npz['rgb'];z=npz['z']
            x0,y0,x2,y2=map(int,npz['box'])
        a=self.alpha(f,x0,y0,x2,y2)
        if not np.any(a>.001):return pc
        p=pc[y0:y2,x0:x2]
        diff=cv2.absdiff(rgb,p).mean(axis=2)
        edge=(a>.06)&(a<.94)
        deep=a>.97
        self.qc[int(f)]=[round(float(diff[edge].mean()),4) if edge.any() else 0.,round(float(np.quantile(diff[edge],.999)),4) if edge.any() else 0.,round(float(diff[deep].mean()),4) if deep.any() else 0.,int(deep.sum())]
        p[:]=np.clip(p.astype('f')+a[:,:,None]*(rgb.astype('f')-p),0.,255.).round().astype('uint8')
        # Update only the near field, keeping digital snow in front and
        # restoring the previously hidden flakes where the old pose was.
        prev=self.scene.g.depth
        def combine(i):
            new=prev(i)
            base=self.dep(i) if f<=329 else new
            v,u=np.ogrid[:640,:360]
            y=v*3+1-y0;x=u*3+1-x0
            mask=(y>=0)&(y<y2-y0)&(x>=0)&(x<x2-x0)
            yp,xp=np.nonzero(mask)
            sel=a[yp*3+1-y0,xp*3+1-x0]>.48
            yy,xx=yp[sel],xp[sel]
            new[yy,xx]=np.minimum(base[yy,xx],np.where((z[yy,xx]>420)&(z[yy,xx]<4600),z[yy,xx],90000.))
            return new
        self.scene.g.depth=combine
        return pc
    def frame(self,f,raw,wait=False):
        pc=self.changed(f,raw,wait)
        return self.scene.frame(f,pc)
def trial(tags,times,nm='trial'):
    shots=[Match(tag,tag!='glide') for tag in tags];width=385;height=316
    board=Image.new('RGB',(width*(len(shots)+1),(height+25)*len(times)),(8,19,27))
    dr=ImageDraw.Draw(board);font=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',16)
    for f,pix in night.source('C',times,1080):
        images=[frame_at(F,f-123)]+[Image.fromarray(t.frame(f,pix.copy())) for t in shots]
        eye=pr(V['shell'][f-285,[8]],V['P'][f-285])[0]
        cx=int(eye[0]+38);cy=max(158,round(eye[1]+56))
        crop=(cx-width//2,cy-height//2,cx-width//2+width,cy-height//2+height)
        row=times.index(f)
        for j,img in enumerate(images):
            x=width*j;y=(height+25)*row
            dr.text((x+9,y),f'{(f-123)/24:.2f}s    '+(['原版']+['修正后' if tag=='glide' else tag for tag in tags])[j],font=font,fill=(217,229,241))
            board.paste(img.crop(crop),(x,y+25))
    board.save(Q/(nm+'.jpg'),quality=96,subsampling=0)
    for x in shots:print(x.tag,x.qc)
if __name__=='__main__':trial(sys.argv[1].split(','),[int(t) for t in sys.argv[2].split(',')],sys.argv[3])

