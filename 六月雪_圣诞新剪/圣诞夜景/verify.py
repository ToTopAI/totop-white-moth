"""Check the actual delivered pixels, AAC packets and timestamps independently of the edit."""
from pathlib import Path
import av,cv2,json,sys,numpy as np,hashlib
from PIL import Image
L=Path(__file__).resolve().parent
R=L.parent
W=L/'work'
OLD=R/'成片'
Q=L/'review/reels'
NEW=L/'成片'
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def audio(p):
    h=hashlib.sha256();n=0
    with av.open(p) as c:
        for packet in c.demux(audio=0):
            if packet.size>0:
                h.update(bytes(packet));n+=1
    return (h.hexdigest(),n)
def project(P,pt):
    pt=P@np.r_[pt,1.]
    return pt[:2]/pt[2]-.5
def track():
    xs=[]
    for tag,n0,n1 in [('A',468,576),('C',303,483)]:
        with np.load(R/f'work/volume_{tag}.npz') as v:
            cams=v['P'];first=int(v['frame'][0])
        with np.load(W/'quay.npz') as h:
            boats=h['boat'];beg=int(h['frames'][0])
        for f in range(n0,n1):
            if tag=='A':q=json.loads((W/'treeInfo.json').read_text())['star']
            else:q=(boats[f-beg]@np.array([5.478,.45,13.846,1.]))[:3]
            xs.append(project(cams[f-first],q))
    return np.array(xs)
def check():
    old=OLD/'六月雪_圣诞新剪_一句话版.mp4'
    new=NEW/'六月雪_圣诞夜景_1080p.mp4'
    cover=NEW/'六月雪_圣诞夜景_封面.jpg'
    verifier=json.loads((Q/'validation.json').read_text(encoding='utf-8-sig'))
    assert verifier['passed'] and verifier['sha256']==digest(new)
    oldhash={}
    for row in (R/'review/oneline/delivery-sha256.txt').read_text(encoding='utf-8-sig').splitlines():
        h,path=row.split('  ',1)
        assert digest(OLD/path)==h.lower(),path
        oldhash[path]=h
    newmix=audio(new);oldmix=audio(old)
    assert newmix==oldmix
    predicted=track()
    textmask=np.asarray(Image.open(R/'edit/type/en-oneline.png').getchannel('A'))
    yl,xl=np.where(textmask>250)
    diff=[];lifts=[];stars=[];light=[];cols=[]
    with av.open(new) as a,av.open(old) as b:
        for c in (a,b):
            s=c.streams.video[0]
            assert (s.width,s.height,s.average_rate,s.frames,s.profile)==(1080,1920,24,288,'High')
            s.thread_type='AUTO'
            assert int(c.duration)==12000000
        for idx,(x,y) in enumerate(zip(a.decode(video=0),b.decode(video=0))):
            assert x.time==y.time and abs(x.time-idx/24)<.0001
            def rgb(z):return z.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
            cur=rgb(x);prev=rgb(y)
            if idx==15:Image.fromarray(cur).save(cover,quality=97,subsampling=0,optimize=True)
            diff.append(float(np.mean(cv2.absdiff(cur[:700],prev[:700]))))
            if idx<108:lifts.append(float(cur[yl,xl].mean()))
            px,py=predicted[idx]
            u,v=round(px),round(py)
            rr=18 if idx<108 else 7
            crop=cur[v-rr:v+rr+1,u-rr:u+rr+1].astype('f')
            gy,gx=np.mgrid[v-rr:v+rr+1,u-rr:u+rr+1]
            bright=np.maximum(0,crop[:,:,0]-160)*np.maximum(0,crop[:,:,1]-122)
            bright*=np.exp(-.5*((gx-px)**2+(gy-py)**2)/(.62*rr)**2)
            mid=np.array([(bright*gx).sum(),(bright*gy).sum()])/max(bright.sum(),1.)
            stars.append(mid-predicted[idx]);light.append(float(bright.sum()))
            if idx in [0,15,43,65,81,95,107,108,118,133,170,206,230,268,287]:
                size=87 if idx<108 else 111
                tile=cur[v-size:v+size,u-size:u+size]
                cols.append(cv2.resize(tile,(192,192),interpolation=cv2.INTER_LANCZOS4))
    assert len(diff)==288 and len(stars)==288
    assert min(lifts[:96])>190 and max(lifts[104:])<145
    raw=np.asarray(stars)
    def detail(a,l):
        diff=np.sqrt(np.sum((a[1:]-a[:-1])**2,axis=1))
        return dict(centroid_offset_median_xy_px=np.round(np.median(a,axis=0),3).tolist(),step_residual_px_p50_p95_max=np.round(np.percentile(diff,[50,95,100]),3).tolist(),glow_energy_min_median_max=np.round(np.percentile(l,[0,50,100]),1).tolist())
    out=dict(master_sha256=digest(new),bytes=new.stat().st_size,cover_sha256=digest(cover),cover_frame=15,previous_untouched=oldhash,stereo_aac_packet_data_sha256=newmix[0],identical_audio_packets=newmix[1],matching_timestamps=len(diff),title_rect=list(Image.open(R/'edit/type/en-oneline.png').getchannel('A').getbbox()),title_mean_in_opaque_area_95_to_107=np.round(lifts[95:],2).tolist(),top_700_rows_mean_absolute_delta_RGB8=np.round(np.percentile(diff,[0,50,95,100]),3).tolist(),tree_star=detail(raw[:108],light[:108]),ferry_mast_star=detail(raw[108:],light[108:]))
    Image.fromarray(np.vstack([np.hstack(cols[i:i+5]) for i in range(0,len(cols),5)])).save(Q/'views/registration.jpg',quality=95,subsampling=0)
    (Q/'delivery-sha256.txt').write_text(''.join(digest(p)+'  '+p.name+'\n' for p in (new,cover)),encoding='utf-8')
    s=json.dumps(out,ensure_ascii=False,indent=2)
    (Q/'continuity.json').write_text(s+'\n',encoding='utf-8')
    print(s,flush=True)
if __name__=='__main__':check()

