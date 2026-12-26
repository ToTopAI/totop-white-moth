"""Verify the hooks as well as the root of the foot. The toe ring is selected on
the rendered mesh itself. Camera-space measurements use the same 36 mm sensor fit as the shoot."""
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def check(film='A'):
    title=NAMES[film]
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for ob in s.objects:
        if ob.type=='CURVES':
            for m in ob.modifiers:m.show_viewport=False
    hooks=[s.objects['%s/ Unguis %d'%(a,j)] for a in ('W','E') for j in range(4)]
    tips=[pts(h)[-14:].astype('d').mean(0) for h in hooks]
    space=[];filmplane=[];ext=[]
    for f in range(1,s.frame_end+1):
        s.frame_set(f)
        q=np.asarray([world(h,v) for h,v in zip(hooks,tips)])
        space.append(q)
        camera=s.camera
        view=np.asarray(camera.matrix_world.inverted_safe())
        p=q @ view[:3,:3].T+view[:3,3]
        m=p[:,:2]/p[:,2:3]*np.asarray([-1.,1.])*1920.*camera.data.lens/36.+np.asarray([540.,960.])
        filmplane.append(m)
    q=np.asarray(space)
    v=np.asarray(filmplane)
    report={'film':film,'fps':24,'test':'Rigid tip centres averaged over the final 14 mesh vertices of each hooked claw. Maxima are in world metres over the stated planted interval, independent of camera movement. The west tower takes a small amount of compression before this interval.'}
    for side,(start,end) in enumerate([(188 if film=='A' else 1,94 if film=='C' else s.frame_end),(1,284 if film=='C' else s.frame_end)]):
        samples=q[start-1:end,4*side:4*side+4]
        max_delta=np.linalg.norm(samples-samples[0],axis=2).max(0)
        report[('west','east')[side]]={'hold':[start,end],'max_tip_drift_m':np.round(max_delta,6).tolist()}
        print(title,side,start,end,np.round(max_delta,5),flush=True)
    if film=='A':
        # Progress of the two compound hooks. Subtract the root motion so that
        # a fast downward approach cannot masquerade as a change in grip.
        detail=[]
        for f in range(170,192):
            s.frame_set(f)
            center=np.asarray(s.objects['01.4  /  W metatarsus'].matrix_world.translation)
            space_diff=q[f-1,:2]-center
            detail.append({'frame':f,'wrist':np.round(center,4).tolist(),'tip_screen':np.round(v[f-1,:2],2).tolist(),
                           'tips_from_wrist':np.round(space_diff,4).tolist()})
        a=np.array([k['tips_from_wrist'] for k in detail])
        dist=np.linalg.norm(a-a[-1],axis=2)
        values=np.round(1.-dist/np.maximum(.001,dist[2]),4)
        for k,r in zip(detail,values):k['closure_ratio']=r.tolist()
        report['touch']=detail
        print('Coupled inner contact hooks, f175 to f181:',values[5:12].T,flush=True)
    (HERE.parent/'制作记录'/(title+'_钩尖检查.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    for film in sys.argv[-1]:check(film)
