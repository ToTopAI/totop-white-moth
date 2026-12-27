from pathlib import Path
import bpy, sys, numpy as np
s=bpy.context.scene;o=s.objects
def see(name):
 ob=o[name]
 print('NAME',name,'parent',ob.parent.name if ob.parent else '-',ob.type,'translation',np.round(ob.location[:],2),'rest local',np.round(ob.matrix_local.translation[:],2),'rot',ob.rotation_mode,'scale',np.asarray(ob.scale[:]).round(3),'inv',np.asarray(ob.matrix_parent_inverse).round(1).tolist() if np.max(abs(np.asarray(ob.matrix_parent_inverse)-np.eye(4)))>1.e-5 else None,'constraint',len(ob.constraints))
 if ob.animation_data and ob.animation_data.action:
  a=ob.animation_data.action
  print('curves',[(f.data_path,f.array_index,len(f.keyframe_points)) for f in a.layers[0].strips[0].channelbags[0].fcurves][:7])
 print('kids',[(x.name,x.type) for x in ob.children][:11])
for n in ['Front / E00 / axis','Front / E01 / axis','Hind / 1.1 / axis','Hind / 1.2 / axis','Hind / 1.3 / axis','Hind / 2.3 / axis','Hind / anchor 1','Hind / 2.3','01.4  /  E metatarsus','Grip / E1']:
 if o.get(n):see(n)

