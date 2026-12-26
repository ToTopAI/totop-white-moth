"""Measure the six terminal hooks against the front/side trim and the two
braced joints against the metal roof. Values in metres. Use evaluated triangles,
rather than the object origin or the projection. Penetration is in the direction
normal to the smooth metal land. The windows and ledges are tested by contact_test."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def survey(film,version):
    title=NAMES[film]+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for o in s.objects:
        if o.type=='CURVES':
            for m in o.modifiers:m.show_viewport=False
    s.frame_set(194 if film=='A' else 1)
    def model(ob):
        mesh=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        return Body(world(mesh,pts(mesh)),triangles(mesh),mesh.name)
    wall=model(s.objects['12 / articulated frame • cappings'])
    roof=model(s.objects['Exchange / structure'])
    rows=[]
    for side in 'WE':
        orient={'W':[(1,1,748.691),(1,1,748.691),(2,-1,191.965),(0,1,-86.289)],
                'E':[(1,1,829.942),(1,1,829.2415),(2,-1,157.965),(0,-1,325.289)]}[side]
        for i,(axis,sgn,plane) in enumerate(orient):
            ob=s.objects[side+'/ Unguis '+str(i)]
            group=[ob]
            if i==2:group += [o for o in s.objects['Grip / '+side+str(i+1)].children if o.type=='MESH' and o!=ob]
            target=roof if i==2 else wall
            ptset=[]
            for part in group:
                raw=pts(part)
                p=world(part,raw)
                k=int(np.argmax(sgn*p[:,axis]))
                ptset.append((part,raw[k],p[k]))
            part,point,v=max(ptset,key=lambda q:sgn*q[2][axis])
            check=target.tree().find_nearest(v)
            assert check[0] is not None and check[3]<.014,(part.name,v,check)
            lo,hi=(188 if film=='A' and side=='W' else 1),(94 if side=='W' else 284) if film=='C' else s.frame_end
            rows.append([side+str(i+1),lo,hi,part,point,v,axis,sgn,plane,target,[]])
    for f in range(1,s.frame_end+1):
        s.frame_set(f)
        for row in rows:
            tag,lo,hi,part,point,first,axis,sgn,plane,target,data=row
            if not lo<=f<=hi:continue
            p=world(part,point)
            movement=np.linalg.norm(p-first)
            gap=target.tree().find_nearest(p)[3]
            data.append((gap,movement,sgn*(p[axis]-plane)))
    result=[]
    for tag,lo,hi,part,point,first,axis,sgn,plane,target,data in rows:
        d=np.asarray(data)
        item={'digit':tag,'bearing':[lo,hi],'part':part.name,'landing_surface':target.name,
              'maximum_distance_to_metal':round(float(d[:,0].max()),6),
              'maximum_motion':round(float(d[:,1].max()),6),
              'maximum_normal_compression':round(float(d[:,2].max()),6)}
        stamp(tag,item['part'],lo,hi,*[item[k] for k in ('maximum_distance_to_metal','maximum_motion','maximum_normal_compression')])
        result.append(item)
    q={'film':film,'units':'metres','scope':'Closest bearing point for each terminal hook or load-bearing joint in the settled interval. Metal contact surface uses evaluated bevels, normal overlap is a seating allowance. Does not treat filaments as structural.','supports':result}
    (HERE.parent/'制作记录'/(title+'_支点检查.json')).write_text(json.dumps(q,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    films,version=sys.argv[sys.argv.index('--')+1:]
    for c in films:survey(c,'' if version=='MASTER' else version)
