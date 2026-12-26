"""Close macro detail on the foot. Rest-position shafts and horn grain, parented
to the original joints without altering their contact points, dimensions or timing."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import base
from base import *
def surface(socket):
    label='Pretarsus • folded chitin' if socket else 'Unguis • worn underside'
    m,nt=mat('02c / '+label)
    tx=new(nt,'TexCoord'); tc=tx.outputs['Object']
    x,y,z=new(nt,'SeparateXYZ',Vector=tx.outputs['Generated']).outputs
    long=noise(nt,vecn(nt,'MULTIPLY',tc,(1.,1.,.195)),1.91,4,.623,.30)
    plain=noise(nt,tc,.696,5,.626,.15)
    fleck=noise(nt,tc,4.3,3,.639,.12)
    net=add(nt,mul(nt,plain,.536),mul(nt,long,.464))
    # Crooked, worn edge on the pivot. Colour continues into the root of the claw.
    h=add(nt,z,mul(nt,sub(nt,plain,.5),.433))
    if socket:
        c=mix(nt,remap(nt,h,.12,.91),(.243,.127,.077),(.414,.286,.196))
    else:
        c=ramp(nt,h,[(0,(.021,.012,.007)),(.38,(.087,.042,.014)),(.755,(.216,.122,.067)),(1.,(.35,.231,.149))])
    c=vecn(nt,'MULTIPLY',c,remap(nt,net,.334,.627,.40,1.134))
    tip=remap(nt,h,.34,.86,.553,.185)
    wear=mul(nt,remap(nt,fleck,.46,.704),tip)
    c=mix(nt,wear,c,(.47,.294,.13),'MULTIPLY')
    ridge=bump(nt,long,.34,.302)
    norm=bump(nt,fleck,.183,.128,ridge)
    rough=remap(nt,net,.31,.72,.482,.219)
    coat=remap(nt,plain,.31,.7,.53,.143)
    return finish(m,pri(nt,c,rough,.056,Normal=norm,Coat_Normal=norm,Coat_Weight=coat,
                   Coat_Roughness=.237 if socket else .151,IOR=1.53))
def limb(s):
    def points(o):
        p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',p.ravel())
        return p
    old=base.COL
    rough=surface(True);strong=surface(False)
    bristle=basic('02c / Rubbed ochre',(.23,.116,.062),.391,.051,Sheen_Weight=.16)
    suede=next(o.data.materials[0] for o in s.objects if o.name.startswith('Tarsal collar'))
    rng=np.random.default_rng(9450)
    count=0
    for side in 'WE':
        for i in range(4):
            leg=s.objects[side+'/ Tarsomeres '+str(i)]
            ung=s.objects[side+'/ Unguis '+str(i)]
            pivot=leg.parent
            base.COL=leg.users_collection[0]
            pad=next(o for o in pivot.children if o.name.startswith('Joint') and 'orbital rim' in o.data.materials[0].name)
            pad.data.materials[0]=rough
            ung.data.materials[0]=strong
            line=points(leg).reshape(-1,14,3).mean(1)
            O=line[-1];d=unit(line[-1]-line[-4])
            u=unit(np.cross(d,np.eye(3)[np.argmin(abs(d))]))
            v=unit(np.cross(d,u))
            for n,matte in [(191,suede),(54,bristle)]:
                # Light guards and smaller dark spines comb outwards at the foot seam.
                hard=n<60
                a=rng.uniform(-np.pi,np.pi,(n,1))
                radial=np.cos(a)*u+np.sin(a)*v
                depth=rng.uniform(-1.35,.41 if hard else -.25,(n,1))
                spacing=.84+.38*np.cos(a*6.1+.81*i)+.22*np.sin(a*3.22)
                start=O+radial*(1.826-.04*depth)+depth*d
                length=rng.uniform(.826,1.731 if hard else 2.824,(n,1))*spacing.clip(.51,1.29)
                L=(.96*d+radial*(.73 if hard else .55)+rng.normal(0,.109 if hard else .188,(n,3)))
                strand=np.stack([start,start+length*(L*.38+.184*radial),start+length*(L*.786+.133*radial),start+length*L],1)
                width=rng.uniform(.037,.099 if hard else .081,(n,1))
                ob=hair('02c / Spines '+side+str(i+1),strand,width*A([.83,1.,.52,.012]),matte,pivot)
                ob.matrix_parent_inverse=leg.matrix_parent_inverse.copy()
                ob.matrix_basis=leg.matrix_basis.copy()
                count+=n
    stamp('Distal sheaths / tapered setae',count)
    base.COL=old
def upgrade(film,ver):
    title={'A':'六月雪','B':'对视','C':'离塔'}[film]
    folder=Path(__file__).resolve().parent
    bpy.ops.wm.open_mainfile(filepath=str(folder/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    base.S=s
    limb(s)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/(title+ver+'.blend')),compress=True,relative_remap=True)
if __name__=='__main__':
    films,ver=sys.argv[sys.argv.index('--')+1:]
    for film in films:upgrade(film,ver)
