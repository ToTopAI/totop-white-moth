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
    old=OLD/'六月雪_圣诞夜景_1080p.mp4'
    new=NEW/'六月雪_圣诞夜景_中文字幕_1080p.mp4'
    cover=NEW/'六月雪_圣诞夜景_中文封面.jpg'
    sub=NEW/'六月雪_简体中文.srt'
    title=json.loads((L/'edit/zh.json').read_text(encoding='utf8'))
    assert ''.join(sub.read_text(encoding='utf-8-sig').splitlines()[2:])==title['title']=='原来圣诞节下的雪，都是它的头皮屑'
    report=json.loads((Q/'validation.json').read_text(encoding='utf-8-sig'))
    assert report['passed'] and report['sha256']==digest(new)
    before={}
    for line in (R/'review/reels/delivery-sha256.txt').read_text(encoding='utf-8-sig').splitlines():
        h,path=line.split('  ',1)
        before[path]=digest(OLD/path)
        assert before[path]==h
    aac=audio(new)
    assert aac==audio(old)
    mask=np.asarray(Image.open(L/'edit/zh-mask.png'))
    zl,xc=np.where(mask>240)
    oldalpha=np.asarray(Image.open(R.parent/'edit/type/en-oneline.png').getchannel('A'))
    newalpha=np.asarray(Image.open(L/'edit/zh-open.png').getchannel('A'))
    oldonly=np.where((oldalpha>246)&(newalpha<12))
    assert len(oldonly[0])>2000
    means=[];left=[];top=[];tail=[]
    with av.open(new) as a,av.open(old) as b,av.open(W/'christmas.nut') as base:
        for c in (a,b):
            s=c.streams.video[0]
            assert (s.frames,s.average_rate,s.width,s.height,s.profile)==(288,24,1080,1920,'High')
            assert (s.codec_context.colorspace,s.codec_context.color_primaries,s.codec_context.color_trc)==(1,1,1)
            s.thread_type='AUTO'
        base.streams.video[0].thread_type='AUTO'
        raw=base.decode(video=0)
        for i,(fr,prior) in enumerate(zip(a.decode(video=0),b.decode(video=0))):
            assert fr.pts==prior.pts and abs(fr.time-i/24)<.0001
            def rgb(x):return x.reformat(format='rgb24',src_colorspace='ITU709',dst_colorspace='ITU709').to_ndarray()
            pic=rgb(fr);orig=rgb(prior)
            if i==15:Image.fromarray(pic).save(cover,quality=97,subsampling=0,optimize=True)
            if i<108:
                bare=next(raw).to_ndarray(format='rgb24')
                contrast=np.float32(pic[zl,xc])-np.float32(bare[zl,xc])
                means.append(float(contrast.mean()))
                left.append(float((np.float32(pic[oldonly])-np.float32(bare[oldonly])).mean()))
                top.append(float(cv2.absdiff(pic[:1100],orig[:1100]).mean()))
            else:tail.append(float(cv2.absdiff(pic,orig).mean()))
    assert i==287 and len(means)==108 and len(tail)==180
    assert min(means[:97])>120 and max(np.abs(means[104:]))<5 and max(np.abs(left))<12
    assert np.all(np.diff(means[96:105]) < -10)
    assert max(top)<6 and max(tail)<6
    result=dict(title=title['title'],film_frames=i+1,ink=title['center_ink'],new_cover_frame=15,old_master_and_cover_intact=before,AAC_sha256_identical=aac[0],AAC_packets=aac[1],subtitle_fade_lift_f96_to_104=np.round(means[96:105],2).tolist(),old_English_only_pixels=len(oldonly[0]),max_residual_on_old_English_px=round(max(np.abs(left)),3),max_mean_diff_above_title=round(max(top),3),max_mean_diff_second_shot=round(max(tail),3),output_sha256=digest(new),full_decode=report['checks']['full_decode'],loudness=report['loudness']['input_i'],true_peak=report['loudness']['input_tp'])
    (Q/'delivery-sha256.txt').write_text(''.join(digest(s)+'  '+s.name+'\n' for s in [new,cover,sub]),encoding='utf8')
    data=json.dumps(result,ensure_ascii=False,indent=2)
    (Q/'continuity.json').write_text(data,encoding='utf8')
    print(data)
if __name__=='__main__':check()

