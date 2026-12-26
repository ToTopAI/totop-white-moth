"""Survey opposed wing clearance under peak folding. Camera stations are recorded in physical image pixels."""
import sys,os,json,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def evaluate(film,version,inc):
    title=NAMES[film]+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for o in s.objects:
        if o.type=='CURVES':
            for mod in o.modifiers:mod.show_viewport=False
    wings=[s.objects[side+' • '+place+'wing / down & membrane'] for side in ('W','E') for place in ('fore','hind')]
    head=[s.objects[label] for label in ['Cranium','Eye L','Eye R']]
    def arrays(w):
        u,v=(332,295) if 'forewing' in w.name else (251,216)
        ids=np.arange(u*v).reshape(u,v)[round(u*.073)::5,::5]
        m,n=ids.shape
        i=np.arange(ids.size).reshape(m,n)[:-1,:-1].reshape(-1,1)
        f=np.vstack((i+[0,1,n],i+[1,n,n+1]))
        return ids,f
    ww=[arrays(o) for o in wings]
    rows=[];hits=defaultdict(list)
    def diagnostic(time):
        s.frame_set(time)
        dg=bpy.context.evaluated_depsgraph_get();cam=s.camera
        ref=np.array(s.objects['02.1 • thorax / flight muscles'].matrix_world.inverted_safe())
        def local(p):return p@ref[:3,:3].T+ref[:3,3]
        def camera(p):
            m=np.array(cam.matrix_world.inverted_safe())
            v=p@m[:3,:3].T+m[:3,3]
            return np.array([540.,960.])+np.array([-1.,1.])*v[...,:2]/v[...,2:3]*cam.data.lens*1920./36.
        def check(a,b):
            if a.intersects(b):hits[a.name+' : '+b.name].append(time)
        blades=[];tag=[];limits=[]
        for i,part in enumerate(wings):
            ob=part.evaluated_get(dg);ids,f=ww[i]
            p=world(ob,pts(ob)[ids])
            z=local(p)
            feat=z[-1,-1]-z[0,-1]
            a=np.degrees(np.arctan2(feat[2],np.linalg.norm(feat[:2])))
            u,v=camera(p)[int(.4*len(p)),int(.76*p.shape[1])]
            tag.append([round(float(a),2),round(float(u),1),round(float(v),1),round(float(p[:,:,2].min()),1)])
            blades.append(Body(p.reshape(-1,3),f,part.name[:9]))
        for b in blades[:2]:
            for c in blades[2:]:check(b,c)
        for h in head:
            m=Body(world(h,pts(h)),triangles(h),h.name)
            for b in blades:check(b,m)
        rows.append([time,*tag])
    start,end=1,s.frame_end
    for i in range(start,end+1,inc):diagnostic(i)
    ar=np.array([q[1:] for q in rows]);p=ar[:,0,0]
    radius=max(2,round(5/inc))
    freq=[]
    for k in range(radius,len(p)-radius):
        # On a broad reversal there may be a shoulder a few frames from
        # the apex, or a plateau with tiny per-frame changes.
        if p[k]<max(p[k-radius:k+radius+1]) or min(p[k]-p[k-radius],p[k]-p[k+radius])<.54:continue
        if freq and rows[k][0]-freq[-1]<radius*inc:continue
        freq.append(rows[k][0])
    report={'film':film,'scope':'Samples central surfaces of opposite wings against each other and the eyes/head, omitting the first 7.3% of the base, 1 vertex in every 5 per axis. Tip elevation relative to thorax.','range':[start,end,inc],'hits':dict(hits),'peaks':freq,
       'front_elevation_range':[float(min(p)),float(max(p))],'minimum_z_by_lobe':ar[:,:,3].min(0).tolist(),'samples':rows}
    print('Opposed',[(k,(min(v),max(v),len(v))) for k,v in hits.items()],'left fore min / max',min(p),max(p),'peaks',freq,'lowest',report['minimum_z_by_lobe'],flush=True)
    (HERE.parent/'制作记录'/(title+'_合翅检查.json')).write_text(json.dumps(report,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    film,version,step=sys.argv[-3:]
    evaluate(film,'' if version=='MASTER' else version,int(step))
