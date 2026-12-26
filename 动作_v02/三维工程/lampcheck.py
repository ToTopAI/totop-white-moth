"""Check the emitting discs against the swept surfaces. An offscreen light can cross a
translucent wing and leave an unrelated paper-white hot patch. No scene changes saved."""
import sys,os,json,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def review(film,version,start,end,step):
    title=NAMES[film]+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for o in s.objects:
        if o.type=='CURVES':
            for mod in o.modifiers:mod.show_viewport=False
    wings=[s.objects[side+' • '+place+'wing / down & membrane'] for side in ('W','E') for place in ('fore','hind')]
    def indices(w):
        u,v=(332,295) if 'forewing' in w.name else (251,216)
        return np.arange(u*v).reshape(u,v)[::7,::6].ravel()
    ids=[indices(ob) for ob in wings]
    history=defaultdict(list)
    for tick in range(start,end+1,step):
        s.frame_set(tick);dg=bpy.context.evaluated_depsgraph_get()
        blades=[]
        for w,idx in zip(wings,ids):
            q=w.evaluated_get(dg)
            p=world(q,pts(q)[idx]);blades.append((p,p.min(0),p.max(0)))
        for o in s.objects:
            if o.type!='LIGHT' or o.data.type!='AREA' or o.data.energy<18000.:continue
            recv=o.light_linking.receiver_collection
            if recv is not None and any(x.light_linking.link_state=='EXCLUDE' and len(recv.objects)==4 for x in recv.collection_objects):continue
            m=np.asarray(o.matrix_world)
            a,b=.5*o.data.size,.5*(o.data.size_y if o.data.shape=='RECTANGLE' else o.data.size)
            center=m[:3,3]
            for i,(p,low,high) in enumerate(blades):
                r=np.linalg.norm(np.maximum(0.,np.maximum(low-center,center-high)))
                if r>a+b+99:continue
                local=(p-center)@m[:3,:3]
                dx=np.maximum(0.,np.abs(local[:,0])-a)
                dy=np.maximum(0.,np.abs(local[:,1])-b)
                dist=np.sqrt(dx*dx+dy*dy+local[:,2]**2)
                j=np.argmin(dist)
                if dist[j]<138.:
                    history[o.name].append([round(float(dist[j]),2),tick,i,int(o.data.energy),round(o.data.energy/max(1.,a*b)*.25,2),list(map(int,center))])
    rows=sorted((min(v),k,[min(p[1] for p in v if p[0]<max(20.,min(v)[0]+7.)),max(p[1] for p in v if p[0]<max(20.,min(v)[0]+7.))]) for k,v in history.items())
    for best,k,limits in rows:print(best,k,limits,flush=True)
    (HERE.parent/'制作记录'/(title+'_灯位检查.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    film,ver,*steps=sys.argv[sys.argv.index('--')+1:]
    review(film,ver if ver!='MASTER' else '',*map(int,steps))
