"""Film the same offices from three angles. Preserve occupancy, but fit each visible bay individually.
The work lights share the actual feeder cut. Only the top bays have additional fixtures and baffles.
"""
import os,sys,hashlib,zlib,json,re
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
import base,city
from joinery import Palette
import exchange,tenement
WEST='Exchange West • A'
TITLES={'A':'六月雪','B':'对视','C':'离塔'}
OUT=HERE.parent/'制作记录'
# Rooms with similar practical light temperature but different furnishings.
TEAMS={0:(0,2,3,5,8,15),1:(1,6,9,14,12),2:(0,2,5,10,13,15),3:(0,3,5,8,10),
       4:(4,7,6,12,14),5:(2,5,10,0,15),6:(4,6,12,7,14),7:(4,7,12,6,14),
       8:(8,3,0,13,5),9:(1,6,9,12,14),10:(10,5,2,0,15),11:(11,13,10,5,2),
       12:(4,6,7,12,14),13:(0,8,11,13,15),14:(14,6,12,4,7),15:(2,5,10,13,15)}
# Near the claw, some rooms read as open offices and others as blinds, lobbies or meeting rooms.
FLOORS={
 2:[12,6,4,12,7,4,14,12,4,6,7,12,14,5,4],
 3:[7,12,4,6,4,7,14,12,6,4,7,12,4,7,14],
 4:[0,5,2,10,15,5,2,10,12,5,7,10,2,13,5],
 6:[5,10,2,15,12,10,0,12,7,4,5,14,4,7,12],
 8:[2,15,10,0,2,10,5,15,5,10,2,5,15,10,2]}
def same_west(scene):
    # Refresh only the two older scenes which used a simplified rear wall and a different window grid.
    old=bpy.data.objects[WEST+' / glazing']
    if old['detail']==2:return
    assert episode() in 'BC'
    oldbox=bpy.data.objects[WEST+' / structure']
    base.COL=old.users_collection[0]
    before=(len(oldbox.data.polygons)//6,len(old.data.polygons))
    for ob in (old,oldbox):
        me=ob.data
        bpy.data.objects.remove(ob,do_unlink=True)
        if me.users==0:bpy.data.meshes.remove(me)
    palette=Palette()
    exchange.occupied(palette)
    result=tenement.build(palette,WEST,-55.,780.,184.61,62.,62.,0,2,301,0,True)
    for key,delta in zip(('architectural_solids','glazing_and_reveals'),np.subtract(result,before)):
        scene[key]=int(scene[key])+int(delta)
    for suffix in (' / glazing',' / structure'):
        o=bpy.data.objects[WEST+suffix]
        for slot,material in enumerate(o.data.materials):
            key=re.sub(r'\.\d+$','',material.name)
            if key!=material.name and key in bpy.data.materials and 'West feeder' not in key:
                o.data.materials[slot]=bpy.data.materials[key]
    assert bpy.data.objects[WEST+' / glazing']['detail']==2

def practice(key,tone,w,branch):
    ma,nt=mat('12 / Office '+key+(' • A' if branch else ' • B'))
    ma.diffuse_color=(*tone,1.)
    if branch:
        if episode()=='A':
            gain=new(nt,'Value').outputs[0]
            keys(gain,'default_value',[(0.,1.),(7.648,1.),(7.699,.182),(7.792,.617),(7.896,.864),(8.018,.926),(8.084,.019),(24.,.019)])
            w=mul(nt,w,gain)
        else:w*=.019
    return city.aerial(ma,nt,emit(nt,tone,w),.91)
def cubicles(o,items):
    base.COL=o.users_collection[0]
    dark=bpy.data.materials['12 / Recess']
    zinc=bpy.data.materials['12 / Blackened zinc']
    warm=(1.,.588,.293);cold=(.707,.86,1.)
    use={}
    for branch in (True,False):
        for blue,rgb in enumerate((warm,cold)):
            for role,lamp in (('fabric',.171),('tube',1.838),('screen',.78)):
                use[branch,blue,role]=practice(role+str(blue),rgb,lamp,branch)
    b=Blocks()
    for row,col,slot,branch,center,w,h in sorted(items,key=lambda v:v[:2]):
        x,y,z=map(float,center)
        # Graphics or fittings never float in front of the curtain wall.
        face=-31.
        r=random.Random(78021+row*103+col*911)
        cool=int(slot in (4,6,7,9,12,14))
        lamp=lambda key:use[branch,cool,key]
        side=1 if r.random()<.5 else -1
        def box(u,a,t,sw,d,sh,material):
            b.add((x+u*w,face+a,z+t*h),(sw*w,d,sh*h),material)
        style=(7*row+3*col)%11
        if style in (0,4,6,9):
            down=r.uniform(.12,.58)
            span=r.choice((.454,.644,.968))
            edge=side*(.478-span*.5)
            box(edge,.171,.50-down*.5,span,.023,down,lamp('fabric'))
            box(edge,.161,.497-down,span,.042,.016,zinc)
        if style in (1,3,6,7,10):
            # Opaque interior mullion, a narrow return wall or the side of a storage cabinet.
            pos=side*r.uniform(.142,.367)
            box(pos,.838,-.01,r.choice((.035,.104,.236)),.362,.95,dark)
        if style in (0,1,5,7,8):
            # Suspended light, interior end caps and a short length of the cable.
            extent=r.uniform(.18,.51)
            xx=side*r.uniform(.04,.18)
            box(xx,.668,.369,extent+.026,.19,.038,zinc)
            box(xx,.604,.349,extent,.126,.028,lamp('tube'))
            box(xx,.665,.427,.009,.014,.084,zinc)
        if style in (2,3,5,9):
            # The workstation sits behind the seating and the existing front counter.
            xx=-side*r.uniform(.12,.265)
            box(xx,.838,-.342,.373,.338,.026,dark)
            box(xx,.806,-.252,.018,.088,.171,zinc)
            box(xx,.78,-.197,.213,.10,.159,dark)
            if r.random()<.77:box(xx,.716,-.197,.192,.039,.135,lamp('screen'))
    saved=b.bake('12 / Workspaces just below the west parapet')
    saved.location=o.location
    return len(b.mat)
def crop(r,slot,hero):
    size=r.uniform(.622 if hero else .699,.942)
    height=min(.963,size*r.uniform(.937,1.145))
    a=(.974-size)*r.random()+.012
    b=(.973-height)*r.random()+.012
    # UV coordinates are measured on the backs of individual recessed rooms.
    x=slot%4;y=3-slot//4
    left=(x+a)/4;right=(x+a+size)/4
    if r.random()<.5:left,right=right,left
    bottom=(y+b)/4;top=(y+b+height)/4
    return ((left,bottom),(right,bottom),(right,top),(left,top))

def finish_wall(o):
    west=o.name==WEST+' / glazing'
    m=o.data
    mats={i:name for i,ma in enumerate(m.materials) if (name:=ma.name).startswith(('12 / After hours ','12 / West feeder '))}
    if not mats or not m.uv_layers:return (0,0,0,None)
    count=len(m.polygons)
    indices=np.empty(count,'i');m.polygons.foreach_get('material_index',indices)
    cells=np.flatnonzero(np.isin(indices,list(mats)))
    if not len(cells):return (0,0,0,None)
    layer=m.uv_layers.active.data
    assert len(layer)==count*4 and len(m.vertices)==count*4,o.name
    coords=np.empty((count,4,3),'f');m.vertices.foreach_get('co',coords.ravel())
    coords=coords[cells]
    st=np.empty((count,4,2),'f');layer.foreach_get('uv',st.ravel())
    ctr=coords.mean(axis=1)
    loc=np.floor(st[cells].mean(1)*4).astype(int)
    source=loc[:,0]+4*(3-loc[:,1])
    sizes=np.ptp(coords,axis=1)
    r=random.Random(zlib.crc32(o.name.encode('utf8'))+220854)
    layout=[];prev=[];rowkey=None;dupes=0;protected=0;plan=[]
    for j,ix in enumerate(cells):
        x,y,z=map(float,ctr[j])
        w,h=float(np.max(sizes[j,:2])),float(sizes[j,2])
        key=(int(sizes[j,0]>sizes[j,1]),round(z,2))
        if key!=rowkey:prev=[];rowkey=key
        front=west and y<-28 and sizes[j,0]>sizes[j,1]
        hero=front and z>=120
        row=round((184.61-z)/4.0614-.467)
        col=round(x/(61.544/15.))+7
        slot=original=int(source[j])
        if hero and row in FLOORS:slot=FLOORS[row][col]
        if slot in prev:
            eligible=[k for k in TEAMS[slot] if k not in prev]
            slot=r.choice(eligible)
        if prev and slot==prev[-1]:dupes+=1
        prev=(prev+[slot])[-2:]
        if front:
            branch='West feeder' in mats[indices[ix]]
            if hero:layout.append((row,col,slot,branch,ctr[j],w,h))
            if branch:protected+=1
            plan.append([row,col,slot,branch])
        st[ix]=crop(r,slot,hero)
    layer.foreach_set('uv',st.ravel())
    m.update()
    digest=None
    if west:
        digest=hashlib.sha256(st[cells].tobytes()+np.asarray(ctr).tobytes()).hexdigest()
        assert protected>=17 and len(layout)>35,(protected,len(layout))
        solids=cubicles(o,layout)
        bpy.context.scene['architectural_solids']+=solids
        digest={'front_bays':len(plan),'feeder_offices':protected,'near_bays':len(layout),
                'fixture_solids':solids,'layout_hash':digest,'upper_rows':[l for l in plan if l[0]<=12]}
    return (len(cells),int(np.count_nonzero(source)),dupes,digest)

def dress(s,film):
    base.S=s
    prior=base.COL
    assert not s.get('office_revision')
    same_west(s)
    stats={'film':film,'occupied_bays':0,'adjacent_repeats':0,'walls':0}
    for o in list(s.objects):
        if o.type!='MESH' or not o.name.endswith(' / glazing'):continue
        n,_,rep,detail=finish_wall(o)
        stats['occupied_bays']+=n
        stats['adjacent_repeats']+=rep
        if n:stats['walls']+=1
        if detail:stats['west']=detail
    assert stats['adjacent_repeats']==0 and stats['west']
    s['office_revision']='Variable interior views, partition screens, blinds and shared feeder • second look'
    base.COL=prior
    (OUT/(TITLES[film]+'_窗位检查.json')).write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
    print('Offices:',film,stats['walls'],stats['occupied_bays'],stats['west']['fixture_solids'],stats['west']['layout_hash'],flush=True)
if __name__=='__main__':
    fs=sys.argv[sys.argv.index('--')+1]
    for film in fs:
        p=HERE/(TITLES[film]+'.blend')
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False)
        s=bpy.context.scene
        dress(s,film)
        bpy.context.preferences.filepaths.save_version=0
        bpy.context.view_layer.update()
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(TITLES[film]+'_offices.blend')),compress=True,relative_remap=True)

