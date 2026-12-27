from pathlib import Path
import json,av,hashlib,shutil,numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1]
q=R/'review/oneline'
p=R/json.loads((R/'render-oneline.json').read_text('utf8'))['output']
c=R/json.loads((R/'render-clean.json').read_text('utf8'))['output']
def hashfile(a):
    with open(a,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
j=json.loads((q/'validation.json').read_text('utf8'))
assert j['passed'] and hashfile(p)==j['sha256']
def au(a):
    h=hashlib.sha256()
    with av.open(a) as f:
        for packet in f.demux(audio=0):h.update(bytes(packet))
    return h.hexdigest()
assert au(p)==au(c)
template=np.asarray(Image.open(R/'edit/type/en-oneline.png').getchannel('A'))
core=template>230
y,x=np.where(core)
yy,xx=y.min(),x.min()
yb,xb=y.max()+1,x.max()+1
mask=core[yy:yb,xx:xb]
def bright(a):
    result=[]
    with av.open(a) as f:
        f.streams.video[0].thread_type='AUTO'
        for v in f.decode(video=0):
            data=np.frombuffer(v.planes[0],dtype=np.uint8).reshape(-1,v.planes[0].line_size)[yy:yb,xx:xb]
            result.append(float(data[mask].mean()))
    return np.array(result)
delta=bright(p)-bright(c)
assert len(delta)==288 and min(delta[:97])>90. and np.abs(delta[104:]).max()<4.
cover=R/'成片/六月雪_圣诞新剪_一句话封面.jpg'
shutil.copyfile(q/'views/015.jpg',cover)
assert Image.open(cover).size==(1080,1920)
di={'title':'All that Christmas snow is just his dandruff.','captionRectangle':list(map(int,[xx,yy,xb,yb])),'initialSubtitleLift':float(delta[0]),'fadeLuma':delta[95:105].round(1).tolist(),'residualAfter104':float(np.abs(delta[104:]).max()),'unchangedAudio':True,'coverFromFrame':15}
(q/'title-check.json').write_text(json.dumps(di,indent=2),encoding='utf-8')
(q/'delivery-sha256.txt').write_text(''.join(hashfile(a)+'  '+a.name+'\n' for a in (p,cover)),encoding='utf-8')
print(di)

