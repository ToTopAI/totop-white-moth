"""Ground plans for full-size city blocks. Reports wall-to-wall overlaps and the avenue corridor."""
from pathlib import Path
import numpy as np,os,sys,bpy,json
HERE=Path(__file__).parent
names={'A':'六月雪','B':'对视','C':'离塔'}
def ground(s):
    pieces={}
    for o in s.objects:
        if o.type!='MESH' or 'levels' not in o or not o.name.endswith('/ structure'):continue
        v=np.array([v.co[:] for v in o.data.vertices[:8]])
        if v[:,2].min()>-119.:continue
        centre=np.array(o.location)[:2]
        local=np.ptp(v[:,:2],axis=0)+2*(2.15 if o['detail']>=2 else .312)
        R=np.array(o.matrix_world)[:2,:2]
        verts=np.array([[-1,-1],[-1,1],[1,1],[1,-1]])*.5*local@R.T+centre
        pieces[o.name.rsplit(' / ',1)[0]]=(verts,R.T)
    return pieces
def look(film,version=''):
    f=names[film]+version
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(f+'.blend')),load_ui=False)
    s=bpy.context.scene
    pieces=ground(s)
    pieces['traffic']=(np.array([[40.8,0],[40.8,1076],[67.2,1076],[67.2,0]]),np.eye(2))
    pairs=[]
    for j,(name,(v,r)) in enumerate(pieces.items()):
        for label,(q,w) in list(pieces.items())[:j]:
            a=np.vstack([r,w]).T
            u=v@a;h=q@a
            d=np.minimum(u.max(0)-h.min(0),h.max(0)-u.min(0)).min()
            if d>1e-3:
                pairs.append([name,label,round(float(d),3)])
    print(f,len(pieces),'registered footprints',len(pairs),'overlaps',flush=True)
    for p in pairs[:19]:print(*p,flush=True)
    check={'film':f,'ground_buildings':len(pieces)-1,'overlaps':pairs,'footprint':'Street-level rectangles of tower structures. Includes a 26.4 m wide road. Balconies and raised roof annexes excluded.'}
    (HERE.parent/'制作记录'/(f+'_地块检查.json')).write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for film in args[0]:look(film,args[1] if len(args)>1 else '')
