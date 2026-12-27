"""Camera-matched Christmas edition. Composite light transport, wet-surface reflections,
a cropped Cycles tree pass and the existing world-space scales in the original order.
"""
from pathlib import Path
import sys,math,time,json
import numpy as np,cv2
import numba as nb
from math import sin,cos,sqrt,exp,ceil,floor,pi
M=Path(__file__).resolve().parents[1];L=M.parent;R=L.parent;W=L/'work';Q=L/'review'
sys.path.insert(0,str(R/'edit'))
from plates import source
from flurry import Volume,project,expose,triangles
from fixtures import V
cv2.setNumThreads(4)
def blur(a,s):
    if s<3.6:return cv2.GaussianBlur(a,(0,0),s)
    h,w=a.shape[:2]
    r=2**max(1,int(math.log2(s/1.69)))
    b=cv2.resize(a,(max(1,w//r),max(1,h//r)),interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(b,(0,0),s/r),(w,h),interpolation=cv2.INTER_LINEAR)
def halo(light):
    # Gradual lens spread; broad, low-energy secondary scatter.
    return .207*blur(light,1.73)+.109*blur(light,4.94)+.072*blur(light,12.86)+.043*blur(light,30.64)
Y0=736
@nb.njit(cache=True,fastmath=True)
def luminous(buffer,needle,depth,p,pos,sec,passid,perch,mark):
    h,w,s=buffer.shape
    for j in range(len(pos)):
        x=pos[j,0];y=pos[j,1]-736.;d=pos[j,2]
        if d<6. or x<-50. or x>w+50. or y<-28. or y>h+30.:continue
        mode=int(p[j,11])
        if (mode==2) != (passid==2):continue
        if (mode==7) != (passid==7):continue
        # Depth in metres. Sample projected neighbours for soft edge visibility.
        px=round(x/3.-.5);py=round((y+736.)/3.-.5)
        visible=0.; cnt=0.
        epsilon=.36+d*.00162
        tolerance=p[j,12]+d*.001862
        if passid==2:visible=1.
        else:
            for u in range(max(0,px-1),min(360,px+2)):
                for v in range(max(0,py-1),min(640,py+2)):
                    scale=1./(1.+1.8*((px-u)**2+(py-v)**2))
                    visible+=scale*max(.0,min(1.,.5+.5*(depth[v,u]-d+tolerance)/epsilon))
                    cnt+=scale
            if cnt==0.:continue
            visible/=cnt
        if visible<.01:continue
        radius=p[j,7]*1078./d
        # Diffraction core, aerial attenuation and mild lens diffusion. Integrated intensity
        # varies smoothly with subpixel motion of the fixture rather than snapping to pixels.
        spread=(.536 if perch else .509)+min(.578,d*(.000481 if perch else .000171))
        if mode==6:spread=.46
        if mode==7:spread=.516 if perch else .602
        sigma=sqrt(spread**2+radius*radius*.637)
        if mode==3:sigma=min(12.75,sqrt(.27+radius*radius))
        a=p[j,6]*visible
        flash=sin(p[j,8]+sec*p[j,9])*.69+.31*cos(2.64*sec+p[j,8]*.71)
        a*=1.+p[j,10]*flash
        if mode!=6 and mode!=3:
            if perch:
                a*=1.506*exp(-d*.001026)*(.81+.31*min(radius,1.41))
            elif mode==2:a*=1.28
            else:a*=.878*exp(-max(0.,d-1190.)*.000853)
            if p[j,7]<.12 and d<172.:a*=.857
        if passid!=2 and mark==1 and mode==0: a*=.7
        x-=.5;y-=.5
        radius=min(42.,3.13*sigma)
        left=max(0,int(ceil(x-radius)));right=min(w-1,int(floor(x+radius)))
        top=max(0,int(ceil(y-radius)));bottom=min(h-1,int(floor(y+radius)))
        f=-.5/(sigma*sigma);rc=p[j,3]*a;gc=p[j,4]*a;bc=p[j,5]*a
        for k in range(top,bottom+1):
            dy=(k-y)*(k-y)
            for i in range(left,right+1):
                e=exp(f*(dy+(i-x)*(i-x)))
                if mode==6:
                    needle[k,i]+=a*e;continue
                buffer[k,i,0]+=rc*e;buffer[k,i,1]+=gc*e;buffer[k,i,2]+=bc*e
@nb.njit(cache=True,fastmath=True)
def grade_city(pixels,light,shade,perch,amount):
    h,w,_=pixels.shape
    for y in range(h):
        for x in range(w):
            cover=min(.93,shade[y,x])
            # Soft, filmic highlight roll-off with a candle-coloured shoulder.
            for k in range(3):
                v=pixels[y,x,k]*.003921568627451
                if cover>0:
                    dark=(.044 if k==0 else .09 if k==1 else .069)
                    v=v*(1.-cover)+dark*cover
                add=light[y,x,k]*amount
                if add<.000006 and cover<.001:continue
                if add>0:
                    z=v*v
                    p=add*(1.-z)
                    v=sqrt((z+p)/(1.+p))
                pixels[y,x,k]=min(255,int(v*255.+.5))
@nb.njit(cache=True,fastmath=True)
def warmth(pixels,depth,perch):
    # Warm the tungsten interior detail while keeping blue roof shadows and cloud colour.
    h,w,_=pixels.shape
    for j in range(h):
        for i in range(w):
            if depth[(j+736)//3,i//3]>6000.:continue
            r=float(pixels[j,i,0]);g=float(pixels[j,i,1]);b=float(pixels[j,i,2])
            glow=min(1.,max(0.,(r-b-6.5)/39.))
            if glow>.0 and r>38.:
                pixels[j,i,0]=int(min(255.,r+glow*(255.-r)*.323)+.5)
                pixels[j,i,1]=int(min(255.,g+glow*(255.-g)*.142)+.5)
                pixels[j,i,2]=int(min(255.,b+glow*(255.-b)*.026)+.5)
def hull_mask(P,pose):
    mask=np.zeros((1920-Y0,1080),np.uint8)
    def cover(ps):
        q=np.array(ps)@pose[:3,:3].T+pose[:3,3]
        xy=project(P,q)[:,:2]-[0,Y0]
        cv2.fillConvexPoly(mask,cv2.convexHull(np.round(xy*8).astype('i')),255,lineType=cv2.LINE_AA,shift=3)
    def box3(x0,x1,y,z0,z1):
        cover([(x0,y,z0),(x0,y,z1),(x1,y,z1),(x1,y,z0)])
    cover([(-21.054,-3.,3.24),(-19.16,-3.2,-.19),(18.74,-3.2,-.147),(21.38,-3.,3.298),(15.49,-4.22,3.553),(-16.124,-4.22,3.41)])
    box3(-13.22,14.72,-4.136,3.38,5.91)
    box3(-7.61,8.07,-3.647,5.46,9.012)
    box3(5.18,5.78,.41,8.52,14.048)
    return cv2.GaussianBlur(mask,(0,0),.603).astype('f')/255.
def roof_tree(pixels,f,P,glow):
    path=W/'spruce'/f'tree-{f-467:04d}.png' if f>=468 else M/'work/spruce'/f'tree-{f-395:04d}.png'
    if not path.exists():raise FileNotFoundError(path)
    im=cv2.imdecode(np.fromfile(path,dtype='u1'),-1)
    assert im.shape==(1056,972,4),im.shape
    rgba=im[:,:,[2,1,0,3]].astype('f')/65535.
    # Composite the real two-times oversampled crop in premultiplied space.
    raw=rgba[:,:,:3];a=rgba[:,:,3:4]
    sun=np.maximum(.0,raw[:,:,0]-.734)*a[:,:,0]
    lit=raw*(.809+.154*raw)
    lit[:,:,0]*=1.001;lit[:,:,1]*=.969;lit[:,:,2]*=.936
    lit+=np.array([.022,.035,.058],'f')
    illum=raw*sun[:,:,None]*np.array([7.66,3.66,.95],'f')
    prem=np.concatenate([lit*a,a,illum],axis=2)
    small=.25*(prem[::2,::2]+prem[1::2,::2]+prem[1::2,1::2]+prem[::2,1::2])
    # Match the original 20 mm stop, the atmospheric veil and the wet deck.
    small=cv2.GaussianBlur(small,(0,0),.632)
    x0,y0=351,1392-Y0
    yy,xx=np.mgrid[0:528,0:486].astype('f')
    x,y,z=2.19,69.84,-37.194
    tex=pixels[y0:y0+528,x0:x0+486]
    foot=project(P,np.array([[x,y,z]]))[0]
    base=foot[:2]-[x0,y0+Y0]
    sx=xx-base[0];sy=yy-base[1]
    shadow=np.exp(-.5*((sx/(3.85*1078./foot[2]))**2+((sy+1.1)/31.)**2))
    step=np.exp(-.5*((sx/71.)**2+((sy-14.)/44.)**2))
    # Light projected onto the existing rain-dark deck, including surface streaks.
    phase=.747+.186*np.sin(.19*sy+.056*sx)+.085*np.cos(.231*sx+.051*sy)
    ring=(np.sqrt((sx*.055)**2+(sy*.09)**2)-4.22)/1.59
    red=step*np.exp(-ring*ring)*phase
    g=.115*red+.022*step
    floor=tex.astype('f')*(1.-.42*shadow[:,:,None])/255.
    floor=np.sqrt(floor*floor+g[:,:,None]*np.array([1.412,.492,.074],'f'))
    # Very slight camera blue in the foliage shadows, consistent with the skyline plate.
    comp=floor*(1.-small[:,:,3:4])+small[:,:,:3]
    tex[:]=np.round(255.*np.clip(comp,0.,1.)).astype('u1')
    l=small[:,:,4:]
    bloom=.254*blur(l,1.815)+.134*blur(l,4.37)+.104*blur(l,11.36)+.045*blur(l,26.6)
    star=project(P,np.array([[x-.024,y,z+16.45+1.185]]))[0]
    rx=xx-(star[0]-x0);ry=yy-(star[1]-y0-Y0)
    aura=np.exp(-(rx*rx+ry*ry)/(2*17.35**2))
    spike=np.exp(-np.abs(rx*.947+ry*.316)/.862-np.abs(rx*.316-ry*.947)/10.572)
    spike+=np.exp(-np.abs(rx*.947+ry*.316)/15.172-np.abs(rx*.316-ry*.947)/.69)
    bloom+=(.12*aura+.473*spike)[:,:,None]*np.array([1.,.582,.172],'f')
    glow[y0:y0+528,x0:x0+486]=glow[y0:y0+528,x0:x0+486]*(1.-small[:,:,3:4])+bloom

@nb.njit(cache=True,fastmath=True,inline='always')
def interp(surface,x,y,k):
    a=int(x);b=int(y);u=x-a;v=y-b
    return ((1.-u)*surface[b,a,k]+u*surface[b,a+1,k])*(1.-v)+((1.-u)*surface[b+1,a,k]+u*surface[b+1,a+1,k])*v
@nb.njit(cache=True,fastmath=True)
def water_pass(out,fx,inv,h,sx0,sy0,table,wl,wn,source,cols,boat_source,boat_cols,texture,t,edge):
    H,S,N=out.shape
    for j in range(250,H):
        for i in range(S):
            # Camera ray through the recorded luma sample in world space.
            x=i+.5;y=j+736.5
            ry=inv[1,0]*x+inv[1,1]*y+inv[1,2]
            rx=(inv[0,0]*x+inv[0,1]*y+inv[0,2])/ry
            dz=-(inv[2,0]*x+inv[2,1]*y+inv[2,2])/ry
            if dz<.00281:continue
            dist=h/dz
            if dist>1295. or dist<2.614:continue
            u=min(231.99,max(.0,((rx+sx0/dist)/2.32+.50)*232.5))
            zidx=min(423.99,max(0.,np.searchsorted(table,dist+sy0)-1.))
            v=int(zidx)
            vv=min(.999,max(.0,(dist+sy0-table[v])/(table[v+1]-table[v])))
            val=interp(wn,u,v+vv,0)
            actual=(h-val)/dz
            if actual>1219.1:continue
            dist=.761*actual+.239*dist
            cover=min(1.,max(.0,(1219.1-actual)/37.))
            # Bevels in the original Gerstner grid move the reflected rays.
            nx=interp(wn,u,v+vv,1);ny=interp(wn,u,v+vv,2)
            magn=sqrt(1.+rx*rx)
            posX=sx0+rx*dist
            ph=sin(.352*posX+.522*dist-2.46*t+3.1*val)
            # Capillary structure below the resolved grid footprint.
            ripple=sin(1.91*dist+.893*posX-4.755*t+.612*ph)
            nx=nx+.009*ph+.0032*ripple
            ny=ny+.008*ripple+.0032*ph
            b=2.*(dz+nx*rx+ny)/(1.+nx*nx+ny*ny)
            denom=max(.6,1.-b*ny)
            xray=(rx-b*nx)/denom
            zray=(b-dz)/denom
            # Mixed narrow and rough reflection lobes. A bank and a nearer passing boat.
            local=texture[j,i]
            gloss=.349+min(1.76,max(-.203,.16+1.381*local+ph*.128+ripple*.171))
            crest=max(.013,min(1.9,.487+.483*sin(3.1*ph+1.815*ripple+83.*val)+.241*ph+.71*local))
            for which in range(2):
                span=1216. if which==0 else 295.
                if dist>span+3.:continue
                s=min(1.,dist/span)
                sx=rx*s+xray*(1.-s)
                sz=(zray*(span-dist)+val-h)/span
                d=fx[2,0]*sx+fx[2,1]+fx[2,2]*sz
                uu=(fx[0,0]*sx+fx[0,1]+fx[0,2]*sz)/d-.5
                ww=(fx[1,0]*sx+fx[1,1]+fx[1,2]*sz)/d-736.5
                # Integrated reflection energy at grazing angles, broken into wavelets.
                slip=rx+(xray-rx)*.613
                dy=fx[2,0]*slip+fx[2,1]
                hor=(fx[0,0]*slip+fx[0,1])/dy-.5
                hor+=ph*(1.222+43.*dz)+ripple*.97
                if hor<0 or hor>=S-1:continue
                tx=int(hor);step=hor-tx
                valid=uu>=0. and uu<S-1 and ww>=0. and ww<H-1 and zray>-.0021
                frac=exp(-dz*(7.391 if which==0 else 6.11))
                for k in range(3):
                    if which==0:
                        line=cols[tx,k]*(1.-step)+cols[tx+1,k]*step
                        a=interp(source,uu,ww,k) if valid else .0
                    else:
                        line=boat_cols[tx,k]*(1.-step)+boat_cols[tx+1,k]*step
                        a=interp(boat_source,uu,ww,k) if valid else .0
                    # Gloss of the river; weaker away from grazing incidence.
                    out[j,i,k]+=cover*(a*.935*gloss*frac+.00314*line*frac*crest*crest)
def ripple(P,C,j,hydro,mat,boat,area,pose,hide,t):
    wave=hydro['water'][j].astype('f')*.0002
    depth=hydro['d'];s=hydro['s']
    dx=np.gradient(wave,s,axis=1)/depth[:,None]
    dy=np.gradient(wave,depth,axis=0)-s[None,:]*dx
    n=np.stack([wave,dx,dy],axis=-1)
    def refl(a):
        energy=np.minimum(2.57,a)
        texture=.635*blur(energy,1.524)+.365*blur(energy,4.95)
        linear=np.sum(energy,axis=0)
        extended=cv2.GaussianBlur(linear[None],(0,0),3.98)[0]
        return texture,extended
    sr,sc=refl(mat)
    fr,fc=refl(boat)
    signal=cv2.cvtColor(area,cv2.COLOR_RGB2GRAY).astype('f')
    fine=np.clip((signal-blur(signal,3.21))*.099,-.49,1.81)
    out=np.zeros_like(mat)
    water_pass(out,P,np.linalg.inv(P[:,:3]),C[2]+120.,C[0]+26.,C[1]+1216.,depth,s,n,sr,sc,fr,fc,fine,t,hide)
    out=blur(out,.53)
    out*=1.-hide[:,:,None]
    return out
@nb.njit(cache=True,fastmath=True)
def snowdeck(b,inv,c,mask,z):
    h,w=mask.shape
    for v in range(820,h):
        for u in range(w):
            d=mask[v,u]
            if d>434.:continue
            # The nearest sky-facing surface must be closer than any facade at that pixel.
            test=z[v//3,u//3]
            if d>test+max(.41,d*.0044):continue
            x=c[0]+d*(inv[0,0]*(u+.5)+inv[0,1]*(v+.5)+inv[0,2])
            y=c[1]+d*(inv[1,0]*(u+.5)+inv[1,1]*(v+.5)+inv[1,2])
            # Broad wind-driven streaks on the up-facing roof, registered to its own coordinates.
            phase=sin(.877*x-.432*y+sin(y*.822))+.43*sin(2.188*x+2.93*y+.76*cos(.75*x))
            flake=.223*sin(4.44*y-7.063*x+phase*2.)+.191*cos(.917*x+7.331*y)
            frost=.082+max(0.,.114+.153*phase+min(1.,97./d)*.143*flake)
            frost*=exp(-max(0.,d-92.)*.0057)
            # Soft contact and warm spill next to the real tree and the decor over the terrace.
            r2=(x-2.19)**2+(y-69.84)**2
            illumination=exp(-.0121*r2) if d<110. else 0.
            if 31.<y<78.:
                illumination+=.35*exp(-.175*(y-76.91)**2)*(.6+.4*(.5+.5*sin(1.292*x)))
            if 91.<y<158.:
                illumination+=.59*exp(-.037*((x+41.)**2+(y-110.72)**2))
            f=max(0.,frost*(1.-.48*illumination))
            r=f*(.713+.669*illumination)
            g=f*(.86+.172*illumination)
            a=f*(1.0-.299*illumination)
            b[v-736,u,0]=r
            b[v-736,u,1]=g
            b[v-736,u,2]=a
def dust_roofs(plate,allz,P,C,terrace):
    dep=np.full((1920,1080),90000.,dtype='f')
    triangles(dep,P,terrace['ledge'])
    cov=np.zeros(plate.shape,'f')
    snowdeck(cov,np.linalg.inv(P[:,:3]),C,dep,allz)
    blur1=blur(cov,.856)
    blur2=blur(cov,2.4)
    q=(.766*blur1+.234*blur2)*.823
    pix=plate.astype('f')
    plate[:]=np.round(np.minimum(255.,pix+np.maximum(0.,np.array([111.,132.,147.],'f')-pix)*q)).astype('u1')

def lamp_scene(g,points,boxes,hydro,depth,i,f,base,do_water=True):
    P=g.P[i];t=f/24.;perch=g.perch
    # Work at full raster in both passes to ensure identical falloff at phone resolution.
    area=base[Y0:];h,w=area.shape[:2]
    z=depth.copy()
    triangles(z,P,boxes)
    if perch:
        triangles(z,P,hydro['front'])
        dust_roofs(area,z,P,g.C[i],hydro)
    mat=np.zeros((h,w,3),'f')
    foliage=np.zeros((h,w),'f')
    if not perch:
        j=f-int(hydro['frames'][0])
        pose=hydro['boat'][j]
        mv=points[:,11]==2.
        p=points[:,:3].copy()
        p[mv]=p[mv]@pose[:3,:3].T+pose[:3,3]
        coords=project(P,p)
    else:coords=project(P,points[:,:3])
    warmth(area,z,perch)
    luminous(mat,foliage,z,points,coords,t,0,perch,0)
    mat*=np.exp(-1.045*foliage)[:,:,None]
    luminous(mat,foliage,z,points,coords,t,7,perch,0)
    if not perch:
        hide=hull_mask(P,pose)
        mat*=1.-hide[:,:,None];foliage*=1.-hide
        boat=np.zeros_like(mat)
        luminous(boat,foliage,z,points,coords,t,2,perch,0)
        if do_water:
            surf=ripple(P,g.C[i],j,hydro,mat,boat,area,pose,hide,t)
        else:surf=0.
        glow=mat+boat+surf
        glow+=halo(np.minimum(glow,3.8))
    else:
        glow=mat+halo(np.minimum(mat,4.6))
        roof_tree(area,f,P,glow)
    grade_city(area,glow,.754*(1.-np.exp(-foliage)),perch,1. if perch else 1.)
class Night:
    def __init__(self,film):
        self.original=Volume(film);self.g=self.original.geo
        d=np.load(W/f'lights{film}.npz')
        self.points=d['points'];self.boxes=d['architecture']
        if film=='A':
            with np.load(W/'terrace.npz') as a:self.hydro={k:a[k] for k in a.files}
        else:
            with np.load(W/'quay.npz') as a:self.hydro={k:a[k] for k in a.files}
        self.unchanged=np.column_stack([np.arange(256)]*3).astype('f')
    def frame(self,f,pix,water=True,flakes=True):
        t=f/24.;i=f-self.g.beg
        zbuf=self.g.depth(i)
        plate=cv2.LUT(pix,np.uint8(np.floor(self.original.lut+.5)).reshape(1,256,3))
        lamp_scene(self.g,self.points,self.boxes,self.hydro,zbuf,i,f,plate,water)
        if flakes:
            v=self.original
            screen=np.zeros((1920,1080,2),'f')
            if v.carry is not None and f<366:v.carry.draw(i,24.+(f-303)/24.,zbuf,screen,self.g)
            if f>=468:
                v.shed.draw(i,t,zbuf,screen)
                screen*=.52
            sm=cv2.resize(screen[:,:,0],(135,240),interpolation=cv2.INTER_AREA)
            haze=cv2.GaussianBlur(sm,(0,0),3.5)
            haze=np.clip(.29*haze,0.,.164)
            v.near.draw(i,t if f<468 else (396+f-498)/24.,zbuf,screen)
            expose(plate,screen,cv2.resize(haze,(1080,1920),interpolation=cv2.INTER_LINEAR),self.unchanged)
        return plate
def stills(out,water=True,idx=None,flakes=True):
    from PIL import Image
    dest=Q/out;dest.mkdir(exist_ok=True)
    cap=Image.open(R/'edit/type/en-oneline.png').convert('RGBA')
    for film,indices in [('A',[468,483,530,560,575]),('C',[303,320,356,402,438,482])]:
        if idx is not None:indices=[n for n in idx if (n>=468 if film=='A' else n<468)] if isinstance(idx,list) else idx.get(film,[])
        if not indices:continue
        tic=time.perf_counter()
        night=Night(film)
        for f,p in source(film,indices,1080):
            fr=Image.fromarray(night.frame(f,p,water,flakes))
            if film=='A' and f<564:fr.paste(cap,mask=cap.getchannel('A'))
            fr.save(dest/f'{film}{f}.jpg',quality=96,subsampling=0)
            fr.resize((468,832),Image.Resampling.LANCZOS).save(dest/f'{film}{f}s.jpg',quality=94)
            fr.crop((0,867 if film=='A' else 915,1080,1920)).save(dest/f'{film}{f}c.jpg',quality=95,subsampling=0)
            print(film,f,'seconds',round(time.perf_counter()-tic,2),flush=True)
        del night
if __name__=='__main__':
    stills(sys.argv[1] if len(sys.argv)>1 else 'example',water='--dry' not in sys.argv,flakes='--no-snow' not in sys.argv)

