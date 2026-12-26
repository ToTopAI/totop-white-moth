"""Cross-check evaluated wing surfaces and antennae against 3D structures after deformation.
An indexed depth test culls pairs of objects. Triangle intersections use the saved meshes.
"""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def crop_mesh(name,p,faces,low,high):
    center=.5*(low+high)
    ids=np.where(((p>=low)&(p<=high)).all(1))[0]
    if not len(ids):return None
    mask=np.zeros(len(p),bool);mask[ids]=True
    tri=faces[mask[faces].any(1)]
    if not len(tri):return None
    keep,back=np.unique(tri.reshape(-1),return_inverse=True)
    return Body(p[keep],back.reshape(-1,3),name)
def evaluate(film,step,version=""):
    title=NAMES[film]+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for obj in s.objects:
        if obj.type=='CURVES':
            for m in obj.modifiers:m.show_viewport=False
    s.frame_set(1)
    blocks=[]
    for o in s.objects:
        if o.type!='MESH' or not o.users_collection or o.hide_render:continue
        if not o.users_collection[0].name.startswith(('04.','09.1','12.')):continue
        bounding=world(o,A(o.bound_box))
        if bounding[:,2].max()<45 or bounding[:,1].min()>1950 or bounding[:,1].max()<30 or np.min(abs(bounding[:,0]))>2100:continue
        p=world(o,pts(o));f=triangles(o)
        mask=(p[:,2]>=18.)&(p[:,1]<1990.)&(abs(p[:,0])<1800.)
        f=f[mask[f].any(1)]
        if not len(f):continue
        used,where=np.unique(f.ravel(),return_inverse=True)
        b=Body(p[used],where.reshape(-1,3),o.name)
        blocks.append(b)
    wings=[o for o in s.objects if o.type=='MESH' and '/ down & membrane' in o.name]
    rods=[o for o in s.objects if o.type=='MESH' and o.name.startswith('Scape /')]
    assert len(wings)==4 and len(rods)==2
    blocks.sort(key=lambda b:-b.hi[2])
    lo=A([b.lo for b in blocks]);hi=A([b.hi for b in blocks])
    limits=np.max(hi,0)
    faces={o.name:triangles(o) for o in wings+rods}
    near={'Scape / W':(1e6,0),'Scape / E':(1e6,0)}
    dead=[];minz={o.name:(1e6,0) for o in wings}
    tests=0;visits=0
    end=s.frame_end
    frames=sorted(set(list(range(1,end+1,step))+[end]))
    for f in frames:
        s.frame_set(f)
        dep=bpy.context.evaluated_depsgraph_get()
        antenna=[]
        for o in rods:
            obj=o.evaluated_get(dep)
            p=world(obj,pts(obj))
            antenna.append(Body(p,faces[o.name],o.name))
        for o in wings:
            obj=o.evaluated_get(dep)
            p=world(obj,pts(obj))
            visits+=1
            # Coarse occupancy test in two groups, with a margin for faces spanning the edge of each box.
            zmin=p[:,2].min()
            minz[o.name]=min(minz[o.name],(round(float(zmin),3),int(f)))
            tri=faces[o.name]
            if zmin<limits[2]+1.:
                q=p[p[:,2]<limits[2]+26.]
                if len(q):
                    possible=np.flatnonzero(((q.min(0)-26.<hi)&(q.max(0)+26.>lo)).all(1))
                    if len(possible):
                        sorted_q=q[q[:,2].argsort()]
                        for j in possible:
                            b=blocks[j]
                            z=sorted_q[:np.searchsorted(sorted_q[:,2],b.hi[2]+16.)]
                            if not len(z):continue
                            if np.any(z[:,:2].max(0)+16.<b.lo[:2]) or np.any(z[:,:2].min(0)-16.>b.hi[:2]):continue
                            w=crop_mesh(o.name,p,tri,b.lo-18.,b.hi+18.)
                            if w is not None:
                                tests+=1
                                if b.intersects(w):dead.append((f,o.name,b.name))
            # Only check the parts of the wing near the head.
            q=p[::43].min(0);h=p[::43].max(0)
            for r in antenna:
                if (q>r.hi+18.).any() or (h<r.lo-18.).any():continue
                w=crop_mesh(o.name,p,tri,r.lo-13.,r.hi+13.)
                if w is not None:
                    tests+=1
                    if r.intersects(w):dead.append((f,o.name,r.name))
                    stemline=r.p.reshape(-1,12,3).mean(1)
                    distance=min(w.tree().find_nearest(V(v))[3] for v in stemline)
                    near[r.name]=min(near[r.name],(round(distance,4),f))
        if (f-1)%(step*32)==0:stamp('Surface',title, f,'intersection count',len(dead),'tested candidates',tests)
    result={'film':film,'frames':[1,end,step],'evaluations':visits,'scope':'Main wing membrane meshes and antenna shafts against each other and elevated building meshes. Rest tower geometry, static architectural broad phase and vertex margin. Excludes fringe and hairs.','structures':len(blocks),'minimum_world_z':minz,'filtered_pairs':tests,'hits':dead,'local_shaft_clearance_estimates':{k:(p if p[1] else None) for k,p in near.items()}}
    stamp(title,tests,minz,'hits',len(dead),dead[:4])
    (HERE.parent/'制作记录'/(title+'_翅膜检查.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    films,step,*edition=sys.argv[sys.argv.index('--')+1:]
    for film in films:evaluate(film,int(step),*edition)
