"""Project the individual leg paths and the forewing ocellus from the actual moving river camera."""
import sys,os,math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
def camera(s):
    m=np.array(s.camera.matrix_world.inverted_safe())
    def place(p):
        v=p@m[:3,:3].T+m[:3,3]
        return np.array([162.,288.])+np.array([-1.,1.])*v[...,:2]/v[...,2:3]*s.camera.data.lens*576./36.
    return place
def run(ver):
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(NAMES['C']+ver+'.blend')),load_ui=False)
    s=bpy.context.scene
    for o in s.objects:
        if o.type=='CURVES':
            for m in o.modifiers:m.show_viewport=False
    anim=Animal('C')
    cloud=[]
    def xy(row):return ' '.join(('%d,%d'%(round(x),round(y))) for x,y in row)
    for f in (305,330,348,364,385,402,407,411,416,421,431,449):
        s.frame_set(f)
        t=(f-1)/24.
        place=camera(s)
        def project(q):
            return place(A([anim.place(p,t) for p in q]))
        print('frame',f,'t',round(t,2),flush=True)
        for side in [-1,1]:
            points=[A(s.objects[n].matrix_world.translation) for n in ['Front / '+('W' if side<0 else 'E')+'%02d / axis'%j for j in range(4)]+['01.4  /  '+('W' if side<0 else 'E')+' metatarsus']]
            q=anim.fore(side,t)[0]
            print('F'+str(side),xy(place(A(points))),np.round(abs(place(A(points))-project(q)).max(),2))
        for j in range(4):
            q=anim.back(j,t)[0]
            print('R%d'%j,xy(project(q)))
        if f>=400 and f<=421:
            dg=bpy.context.evaluated_depsgraph_get()
            for side in 'WE':
                ob=s.objects[side+' • forewing / down & membrane'].evaluated_get(dg)
                rest=pts(ob.original)[:332*295].reshape(332,295,3)
                if not rest.any():continue
                # Base coordinates are also the pigment projection
                cx,cz=(-254,593) if side=='W' else (382,516)
                k=((rest[:,:,0]-cx)**2+(rest[:,:,2]-cz)**2)<120**2
                xyz=world(ob,pts(ob)[:332*295]).reshape(332,295,3)
                sc=place(xyz)
                diffs=np.gradient(sc,axis=(0,1))
                det=diffs[0][:,:,0]*diffs[1][:,:,1]-diffs[0][:,:,1]*diffs[1][:,:,0]
                rel=det[k]
                print(side,'rest y',np.round(np.percentile(rest[k,1],[2,50,98]),1),'proj',np.round(np.percentile(sc[k],[3,97],axis=0).ravel(),1),'reversal %.3f'%min(np.mean(rel<0),np.mean(rel>0)))
if __name__=='__main__':
    run(sys.argv[-1] if sys.argv[-1]!='MASTER' else '')
