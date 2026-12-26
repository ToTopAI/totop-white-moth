"""Check physical clearance at the two towers before liftoff, using the saved Blender scene.
Run with blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python flight_check.py.
This samples rigid plates, leg segments, terminal hooks and projected wing margins.
The test excludes hair, ornamental tufts and the interior of the thorax.
"""
from pathlib import Path
import bpy,json,numpy as np
from mathutils.bvhtree import BVHTree
from collections import defaultdict
p=Path(__file__).resolve().parent
proj='离塔'
bpy.ops.wm.open_mainfile(filepath=str(p/(proj+'.blend')),load_ui=False)
s=bpy.context.scene
# The test only intersects meshes. Avoid evaluating the per-fiber simulation in this temporary process.
for strands in s.objects:
    if strands.type=='CURVES':
        for geo in strands.modifiers:geo.show_viewport=False
s.frame_set(1)
def array(o):
    geo=o.data
    xyz=np.empty(len(geo.vertices)*3,'f');geo.vertices.foreach_get('co',xyz)
    mat=np.array(o.matrix_world)
    return xyz.reshape(-1,3)@mat[:3,:3].T+mat[:3,3]
def faces(o):
    geo=o.data
    cnt=len(geo.loop_triangles)
    if cnt==0:geo.calc_loop_triangles()
    ix=np.empty(len(geo.loop_triangles)*3,np.int32)
    geo.loop_triangles.foreach_get('vertices',ix)
    return ix.reshape(-1,3)
def tree(vertices,tris):return BVHTree.FromPolygons(vertices.tolist(),tris.tolist(),all_triangles=True)
blocks=[]
for o in s.objects:
    if o.type!='MESH' or not o.users_collection or not o.users_collection[0].name.startswith('04.'):continue
    pts=array(o)
    if len(pts)==0:continue
    mask=(pts[:,2]>-40)&(pts[:,1]>400)&(pts[:,1]<1360)&(abs(pts[:,0])<528)
    if not mask.any():continue
    tri=faces(o)
    select=tri[np.any(mask[tri],axis=1)]
    ids,tlocal=np.unique(select,return_inverse=True)
    if len(ids)==0:continue
    blocks.append((tree(pts[ids],tlocal.reshape(-1,3)),o.name))
print('Occluders',len(blocks),flush=True)
legs=[o for o in s.objects if o.type=='MESH' and ((o.name.startswith('Hind / ') and '/ socket' not in o.name and '/ rounded' not in o.name) or o.name.startswith('Abdominal plate ') or any(k in o.name for k in ['Tarsomeres','Unguis']))]
cache={o.name:faces(o) for o in legs}
materials=[o for o in s.objects if o.type=='MESH' and ' / down & membrane' in o.name]
margins=[];contacts=defaultdict(list)
for f in range(1,344):
    s.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    if f%80==0:print('Testing',f,flush=True)
    for o in legs:
        if o.name.startswith('E/') and (f<266 or f>323):continue
        if o.name.startswith('W/') and (f<68 or f>153):continue
        if o.matrix_world.translation.z>3000:continue
        xyz=array(o)
        if xyz[:,2].min()>204:continue
        limb=tree(xyz,cache[o.name])
        for root,name in blocks:
            if limb.overlap(root):
                contacts[o.name+' : '+name].append(f)
    p0=np.array(s.camera.matrix_world)
    a=s.camera.data.lens/20.25
    ratios=[]
    for o in materials:
        points=array(o.evaluated_get(dg))[::13]
        xyz=(points-p0[:3,3])@p0[:3,:3]
        x=.5-xyz[:,0]*a/xyz[:,2]
        v=.5-xyz[:,1]*s.camera.data.lens/36./xyz[:,2]
        ratios.append((x.min(),1.-x.max(),1.-v.max(),v.min()))
    margins.append((f,*np.min(ratios,0)))
mm=np.array(margins)
def window(a,b):
    m=mm[(mm[:,0]>=a)&(mm[:,0]<=b)]
    return {n:{'fraction':round(float(min(m[:,k])),5),'frame':int(m[np.argmin(m[:,k]),0])}
        for k,n in enumerate(['frame','left','right','top','bottom']) if k>0}
def last_touch(prefix):
    return max((max(v) for k,v in contacts.items() if k.startswith(prefix)),default=None)
west=last_touch('W/')
east=last_touch('E/')
stray={obj:frames for obj,frames in contacts.items() if not obj.startswith(('E/','W/'))}
coverage=window(1,305)
pairs={k:[min(v),max(v)] for k,v in contacts.items()}
ok=bool(west and east and west<=105 and 270<east<=293 and not stray and len(blocks)>17 and len(materials)==4 and min(v['fraction'] for v in coverage.values())>.019)
info={'file':proj+'.blend','status':'pass' if ok else 'check','fps':24,'frames_tested':[1,343],
      'description':'逐帧检查近楼、腹部甲片、中后足主节及钩尖。西塔抓握在第 68–153 帧检查，东塔在第 266–323 帧检查。前足在松开之前与双塔金属边和屋面接触。取样不含绒毛和装饰性细刺。',
      'static_building_meshes':len(blocks),'animal_meshes':len(legs),'last_forefoot_contact_west':west,'last_forefoot_contact_east':east,
      'other_intersections':stray,'contact_windows':pairs,
      'wing_margin_1_305':coverage,'wing_margin_306_343':window(306,343),
      'framing':'四翼膜顶点抽样到画面四边的最小比例。竖翅及初次离地后镜头刻意让翅缘飞出画面。'}
(p.parent/'制作记录'/'离塔'/'起飞几何检查.json').write_text(json.dumps(info,indent=2,ensure_ascii=False),encoding='utf8')
print('Contact frames',west,east,'other',stray,'wing margins',coverage,flush=True)
assert ok
