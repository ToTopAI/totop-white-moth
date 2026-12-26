"""Reload and measure animated joints, occlusion, contact and sampled membrane framing."""
import bpy,sys,os,json
from pathlib import Path
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from animate import *
from mathutils.bvhtree import BVHTree
from collections import defaultdict
def triangles(o):
    me=o.data
    tri=np.empty((len(me.loop_triangles),3),'i')
    me.loop_triangles.foreach_get('vertices',tri.ravel())
    return tri
def pts(o):
    z=np.empty((len(o.data.vertices),3),'f')
    o.data.vertices.foreach_get('co',z.ravel())
    return z
def world(o,p):
    tr=A(o.matrix_world,float)
    return p@tr[:3,:3].T+tr[:3,3]
class Body:
    def __init__(self,p,f,name):
        self.p=p;self.f=f;self.name=name;self.lo=p.min(0);self.hi=p.max(0);self._tree=None
    def tree(self):
        if self._tree is None:self._tree=BVHTree.FromPolygons(self.p.tolist(),self.f.tolist(),all_triangles=True)
        return self._tree
    def intersects(self,b):
        if (self.hi<b.lo).any() or (self.lo>b.hi).any():return False
        return bool(self.tree().overlap(b.tree()))
def record(film,version,delta):
    fname=NAMES[film]+version+'.blend'
    bpy.ops.wm.open_mainfile(filepath=str(HERE/fname),load_ui=False)
    S=bpy.context.scene
    for o in S.objects:
        if o.type=='CURVES':
            for m in o.modifiers:m.show_viewport=False
    S.frame_set(1);env=[]
    for o in S.objects:
        if o.type!='MESH' or not o.users_collection:continue
        if not o.users_collection[0].name.startswith(('04.','09.1','12.')):continue
        if not len(o.data.vertices) or o.hide_render:continue
        p=world(o,pts(o));q=(p[:,2]>-54)&(p[:,1]>411)&(p[:,1]<1397)&(abs(p[:,0])<620)
        if not q.any():continue
        f=triangles(o);f=f[q[f].any(1)]
        if len(f)==0:continue
        ids,ts=np.unique(f.ravel(),return_inverse=True)
        env.append(Body(p[ids],ts.reshape(-1,3),o.name))
    eyes=['Eye L','Eye R','Cranium']
    obj=[o for o in S.objects if o.type=='MESH' and (o.name.startswith(('Abdominal plate ','W/ Tarsomeres','E/ Tarsomeres','W/ Unguis','E/ Unguis','Hind / barb')) or o.name in eyes or ((o.name.startswith('Front / ') or o.name.startswith('Hind / ')) and o.name.count('/')==1)) ]
    g={o.name:(pts(o),triangles(o)) for o in obj}
    wings0=[o for o in S.objects if o.type=='MESH' and '/ down & membrane' in o.name]
    marks=defaultdict(list);coverage=[];perframe=[]
    lengths=[]
    joints=[o for o in S.objects if 'bone_length' in o.keys()]
    stamp(film,'blocks',len(env),'segments and hooks',len(obj),'articulations',len(joints))
    def pos(n):return A(S.objects[n].matrix_world.translation)
    for i in range(1,S.frame_end+1,delta):
        S.frame_set(i)
        head=[];legs=[]
        pieces={}
        for o in obj:
            p,f=g[o.name];v=world(o,p);b=Body(v,f,o.name)
            pieces[o.name]=b
            if o.name in eyes:head.append(b)
            if o.name.startswith(('Front /','Hind /')):legs.append(b)
            if b.lo[2]>289.:continue
            for block in env:
                if b.intersects(block):marks[b.name+' : '+block.name].append(i)
        for leg in legs:
            for eye in head:
                if leg.intersects(eye):marks[leg.name+' : '+eye.name].append(i)
        # Exclude the coxae embedded in the base of the thorax. Only free parts beyond the knee matter here.
        abdomen=[v for name,v in pieces.items() if name.startswith('Abdominal plate ')]
        lower=[v for name,v in pieces.items() if (name.startswith('Hind / ') and name[-1] in '345' and 'barb' not in name) or (name.startswith('Front / ') and name[-1] in '23') or name.startswith(('E/ Unguis','W/ Unguis','Hind / barb'))]
        for section in lower:
            for plate in abdomen:
                if section.intersects(plate):marks['airgap / '+section.name+' : '+plate.name].append(i)
        # Do not test the immediately adjacent segments within one continuous limb.
        def which_leg(name):
            if name.startswith(('W/','Front / W')):return 4
            if name.startswith(('E/','Front / E')):return 5
            if name.startswith('Hind / barb'):return int(name.split('.')[-1])//2 if '.' in name else 0
            if name.startswith('Hind / '):return int(name.split(' / ')[1][0])-1
            return -1
        limbs=[[] for _ in range(6)]
        for name,b in pieces.items():
            j=which_leg(name)
            if j>=0:limbs[j].append(b)
        for j,group in enumerate(limbs):
            prior={0:[],1:[],2:[0],3:[1],4:[0,2],5:[1,3,4]}[j]
            for i0 in prior:
                for b in group:
                    for q in limbs[i0]:
                        if b.intersects(q):marks['joint separation / '+b.name+' : '+q.name].append(i)
        for o in joints:
            next_axis=next(c for c in o.children if c.type=='EMPTY')
            length=(next_axis.matrix_world.translation-o.matrix_world.translation).length
            lengths.append(abs(o['bone_length']-length))
        if film=='C' and i<=318:
            ratios=[]
            tr=A(S.camera.matrix_world);focal=S.camera.data.lens
            dg=bpy.context.evaluated_depsgraph_get()
            for panel in wings0:
                o=panel.evaluated_get(dg)
                pp=world(o,pts(o)[::13]);p=(pp-tr[:3,3])@tr[:3,:3]
                u=.5-p[:,0]*focal/(20.25*p[:,2]);v=.5-p[:,1]*focal/(36.*p[:,2])
                ratios.append([min(u),1.-max(u),min(v),1.-max(v)])
            coverage.append([i,*np.min(ratios,axis=0)])
        ct=pos('02.1 • thorax / flight muscles')
        west=pos('01.4  /  W metatarsus');east=pos('01.4  /  E metatarsus')
        perframe.append([i,*ct,*west,*east])
        if i%120==1:stamp('Test frame',i)
    perframe=A(perframe,float)
    def locked(lo,hi,j):
        cloud=perframe[(perframe[:,0]>=lo)&(perframe[:,0]<=hi),j:j+3]
        return round(float(np.max(np.linalg.norm(cloud-cloud[0],axis=1))),6)
    def contacts(w):
        vals=[t for k,v in marks.items() if k.startswith(w+'/') for t in v]
        return [min(vals),max(vals)] if vals else None
    err={k:[min(v),max(v)] for k,v in marks.items() if not k.startswith(('W/','E/'))}
    cov=A(coverage,float)
    if len(coverage):
        cov=cov[cov[:,0]<=305]
        margins=[float(x) for x in np.round(cov[:,1:].min(0),5)]
    else:margins=None
    check={'file':fname,'frame_range':[1,int(perframe[-1,0]),delta],'checked_surfaces':len(env),
        'check':'Checks main leg segments, terminal hooks, abdomen plates, head and eyes against nearby architecture. Also checks different major legs, tips and abdomen distal clearance. Crown geometry tested at its rest shape. Hair and decorative filaments excluded.',
        'segment_count':len(joints),'worst_segment_error_m':round(max(lengths),6),
        'west_pin_drift_m':locked(218 if film=='A' else 1,95 if film=='C' else 576,4),
        'east_pin_drift_m':locked(1,286 if film=='C' else 576,7),
        'contact_west':contacts('W'),'contact_east':contacts('E'),'flight_edge_margins':margins,'intersections':err}
    stamp(json.dumps(check,ensure_ascii=False))
    (HERE.parent/'制作记录'/(NAMES[film]+version+'_关节检查.json')).write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    films,version,step=sys.argv[sys.argv.index('--')+1:]
    for film in films:record(film,'' if version=='MASTER' else version,int(step))
