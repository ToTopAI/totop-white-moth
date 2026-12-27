import sys,bpy,os,numpy as np,json,time
from pathlib import Path
F=Path(__file__).resolve().parents[1]
M=F.parent; W=F/'work';Q=F/'review'
P=M.parents[2]/'../动作_v02/三维工程'
sys.path.insert(0,str(P))
from base import *
s=bpy.context.scene; o=s.objects
r=o['Front / E00 / axis'].parent
print('core',r.name,'size',s.render.resolution_x,s.render.resolution_y)
names={letter:['Front / '+letter+'%02d / axis'%i for i in range(4)]+['01.4  /  '+letter+' metatarsus'] for letter in 'EW'}
for i in range(4):
    names['R'+str(i)]=['Hind / %d.%d / axis'%(i+1,j+1) for j in range(5)]+['Hind / anchor '+str(i)]
for name in names['E']+names['R1']:
    b=o[name];print(name,'parent',b.parent.name,'head',np.round(b.location[:],3),'scale',b.scale[:],'rotmode',b.rotation_mode,'keys',[(f.data_path,len(f.keyframe_points),round(f.keyframe_points[0].co[0],3)) for f in list(fcurves(b))[:1]],'children',len(b.children))
print('raw path',str(P))
print('Render',s.render.engine,s.cycles.samples,s.render.use_motion_blur,s.render.motion_blur_shutter,s.cycles.denoiser,s.render.use_persistent_data)
print('Claw',o['E/ Unguis 0'].parent.name,len(o['E/ Unguis 0'].data.vertices))
print('Compositor',s.render.use_compositing)
d={'core':[],'head':[],'corexyz':[],'Wcontact':[],'Econtact':[]}
active=list(names.keys())
for k in active:d[k]=[];d[k+'mat']=[]
for key in ['Notum','Cranium','Eye L','Eye R','Abdominal plate 00']:
    b=o[key];print(key,b.parent.name,'dim',b.dimensions[:])
keep=set(o[x] for nameset in names.values() for x in nameset)
keep.update(o[n] for n in ['Notum','Cranium','Eye L','Eye R','Abdominal plate 00'])
keep.update(o['Grip / '+side+str(j+1)] for side in 'EW' for j in range(4))
for ob in list(keep):
    n=ob.parent
    while n:keep.add(n);n=n.parent
for ob in s.objects:
    if ob not in keep:ob.hide_viewport=True
bpy.context.view_layer.update()
for frame in range(273,479):
    s.frame_set(frame+1)
    d['core'].append(A(r.matrix_world));d['corexyz'].append(A(o['Notum'].matrix_world))
    d['head'].append(A(o['Cranium'].matrix_world))
    for key in active:
        mat=A([A(o[n].matrix_world) for n in names[key]])
        d[key].append(mat[:,:3,3]);d[key+'mat'].append(mat)
    for key in 'EW':
        d[key+'contact'].append(A([A(o['Grip / '+key+str(j+1)].matrix_world) for j in range(4)]))
d['frames']=A(list(range(273,479)))
np.savez(W/'rig-C.npz',**d)
print('done',np.round(A(d['E'])[27],3));print('mid',np.round(A(d['R1'])[27],3))


