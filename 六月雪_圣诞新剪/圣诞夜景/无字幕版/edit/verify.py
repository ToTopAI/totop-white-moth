"""Check the actual delivered pixels, AAC packets and timestamps independently of the edit."""
from pathlib import Path
import av,cv2,json,sys,numpy as np,hashlib
from PIL import Image
L=Path(__file__).resolve().parents[1]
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
def check():
    ref=OLD/'六月雪_圣诞夜景_1080p.mp4'
    master=NEW/'六月雪_圣诞夜景_无字幕_1080p.mp4'
    poster=NEW/'六月雪_圣诞夜景_无字封面.jpg'
    data=json.loads((Q/'validation.json').read_text(encoding='utf8'))
    assert data['passed'] and digest(master)==data['sha256']
    assert audio(master)==audio(ref)
    sets=[R,R/'中文字幕版']
    for root in sets:
        for line in (root/'review/reels/delivery-sha256.txt').read_text(encoding='utf8').splitlines():
            h,n=line.split('  ',1)
            assert h==digest(root/'成片'/n)
    raw=L/json.loads((L/'render-reels.json').read_text(encoding='utf8'))['inputs'][0]
    en=np.asarray(Image.open(R.parent/'edit/type/en-oneline.png').getchannel('A'))>246
    cn=np.asarray(Image.open(R/'中文字幕版/edit/zh-mask.png'))>246
    ink=np.where(en|cn)
    delta=[];res=[]
    with av.open(master) as a,av.open(raw) as b:
        assert len(a.streams)==2 and len(a.streams.subtitles)==0
        s=a.streams.video[0];s.thread_type='AUTO';b.streams.video[0].thread_type='AUTO'
        assert (s.frames,s.width,s.height,s.average_rate,s.profile)==(288,1080,1920,24,'High')
        assert (s.codec_context.colorspace,s.codec_context.color_primaries,s.codec_context.color_trc)==(1,1,1)
        for i,(fr,base) in enumerate(zip(a.decode(video=0),b.decode(video=0))):
            assert abs(fr.time-i/24)<.0001 and abs(fr.time-base.time)<.0001
            img=fr.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
            src=base.to_ndarray(format='rgb24')
            if i==15:Image.fromarray(img).save(poster,quality=97,subsampling=0,optimize=True)
            diff=cv2.absdiff(img,src)
            delta.append(cv2.mean(diff)[:3])
            if i<108:res.append(float(diff[ink].mean()))
    assert i==287 and max(res)<8 and np.max(delta)<8
    out=dict(full_decode=True,frames=len(delta),subtitle_streams=0,overlay_count=0,old_caption_area_max_mean_abs_difference_RGB8=round(max(res),3),frame_max_mean_abs_difference_RGB8=round(float(np.max(delta)),3),original_soundtrack_identical=True,AAC_packets=audio(master)[1],cover_index=15,LUFS=data['loudness']['input_i'],dBTP=data['loudness']['input_tp'],previous_masters_intact=True,sha256=digest(master))
    (Q/'delivery-sha256.txt').write_text(''.join(digest(k)+'  '+k.name+'\n' for k in (master,poster)),encoding='utf8')
    body=json.dumps(out,ensure_ascii=False,indent=2)
    (Q/'clean-check.json').write_text(body,encoding='utf8')
    print(body)
if __name__=='__main__':check()

