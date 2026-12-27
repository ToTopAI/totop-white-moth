"""Recover nearby occluding geometry and sky-facing surfaces separately for the winter light pass."""
import bpy,numpy as np
from pathlib import Path
s=bpy.context.scene
root=Path(__file__).resolve().parent
s.frame_set(483)
out=[];caps=[]
for o in s.objects:
    if o.type!='MESH' or o.hide_render or not o.users_collection:continue
    cl=o.users_collection[0].name;nm=o.name
    if not cl.startswith(('04.','12.','12 ','13 ','04 ')):continue
    if nm.startswith(('Traffic','Headlight','Distant traffic','Road pool','Moving','Taxi','Lane','C / car')):continue
    m=np.asarray(o.matrix_world,dtype=np.float32)
    a=np.array(o.bound_box)@m[:3,:3].T+m[:3,3]
    if a[:,1].min()>380 or a[:,1].max()<34. or a[:,2].max()<-114. or a[:,0].max()<-191. or a[:,0].min()>180.:continue
    x=o.data
    if len(x.vertices)==0:continue
    pts=np.empty((len(x.vertices),3),'f');x.vertices.foreach_get('co',pts.ravel())
    p=pts@m[:3,:3].T+m[:3,3]
    x.calc_loop_triangles()
    ib=np.empty(len(x.loop_triangles)*3,'i');x.loop_triangles.foreach_get('vertices',ib)
    kcount=0
    for k in range(0,len(ib),240000):
        v=p[ib[k:k+240000].reshape(-1,3)]
        c=v.mean(axis=1)
        mask=(c[:,1]>27.)&(c[:,1]<417)&(c[:,2]>-104.)&(c[:,2]<105.)&(np.abs(c[:,0])<c[:,1]*.672+6)
        v=v[mask];c=c[mask]
        if not len(v):continue
        cr=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        ar=np.linalg.norm(cr,axis=1)
        # Include all roof plant and fan housings close to camera, but ignore distant pipes below a pixel.
        shell=(ar>.000000654*c[:,1]**2)&(c[:,1]<120.)
        tops=(np.abs(cr[:,2])>.968*ar)&(ar>.00000465*c[:,1]**2)&(c[:,2]>-52.)
        if shell.any():out.append(v[shell]);kcount+=int(shell.sum())
        if tops.any():caps.append(v[tops])
    if kcount>990:print(nm,kcount)
package=dict(front=np.vstack(out),ledge=np.vstack(caps))
print([(k,v.shape)for k,v in package.items()])
np.savez_compressed(root/'work/terrace.npz',**package)

