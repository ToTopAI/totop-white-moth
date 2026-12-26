"""Check the screen-space silhouette of the free right middle tarsus.
Project individual buildings and the barb into the actual camera. We estimate roof overlap
using the main face of each building and tagged mechanical roof sections. Antennas excluded.
"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def analyze(version):
    title=NAMES['A']+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for ob in s.objects:
        if ob.type=='CURVES':
            for m in ob.modifiers:m.show_viewport=False
    pieces=[];owners=[]
    for o in s.objects:
        if 'levels' not in o or o.type!='MESH' or not o.name.endswith('/ structure'):continue
        p=world(o,pts(o)).reshape((-1,8,3))
        d=p.max(1)-p.min(1)
        mask=(d[:,0]*d[:,1]>3)&(p[:,:,1].min(1)>30)&(p[:,:,0].max(1)>8)&(p[:,:,2].max(1)>-50)
        p=p[mask]
        if not len(p):continue
        pieces.extend(p);owners.extend([o.name]*len(p))
    pts0=A(pieces)
    tips=[s.objects['Hind / barb.00'+k] for k in ('2','3')]
    lp=[pts(o) for o in tips]
    seq=[];zooms=[]
    ptarget=os.environ.get('MOTH_ROOFS','')
    if ptarget:
        lut=json.loads(ptarget)
        for i,name in enumerate(owners):
            for key,diff in lut.items():
                if key in name:pts0[i]+=A(diff)
    for f in range(158,577):
        s.frame_set(f);c=s.camera
        lens=c.data.lens
        zooms.append(lens)
        if f<345:continue
        def proj(p):
            tr=A(c.matrix_world)
            cam=(p-tr[:3,3])@tr[:3,:3]
            return A([540.,960.])+A([-1.,1.])*cam[...,:2]/cam[...,2:3]*lens*1920/36.
        tip=proj(np.vstack([world(o,v) for o,v in zip(tips,lp)]))
        geom=proj(pts0)
        l,r=geom.min(1),geom.max(1)
        lo,hi=tip.min(0),tip.max(0)
        sep=np.maximum(np.maximum(l-hi,lo-r),0.)
        gap=np.linalg.norm(sep,axis=1)
        m=gap.argmin()
        seq.append([f,round(gap[m],2),owners[m],np.round(hi,1).tolist()])
    a=np.asarray(zooms)
    changes=np.abs(np.log(a[1:]/a[:-1]))
    report={'frame_range':[345,576],'camera':'A','closest':min(seq,key=lambda r:r[1]),'samples':seq[::20],
       'relative_peak_zoom_rate_percent_sec':float(round(2400.*np.max(changes),3)),'lens_mm':[round(float(a[k-158]),2) for k in range(170,390,20)]}
    print(title,'closest',report['closest'],'zoom',report['relative_peak_zoom_rate_percent_sec'],report['lens_mm'],flush=True)
    print('Sightline f/w',sorted(set((r[2], round(float(min(k[1] for k in seq if k[2]==r[2])),2)) for r in seq)),flush=True)
    if ptarget:return
    (HERE.parent/'制作记录'/(title+'_观测角度.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    for version in sys.argv[sys.argv.index('--')+1:]:analyze('' if version=='MASTER' else version)
