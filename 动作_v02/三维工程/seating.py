"""Contact at the two crown trim strips. Keep six load-bearing hooks stationary
until their own release. Separate building geometry and simple bevels survive a
lateral change of camera. The upper horizontal digits bear against the metal roof."""
import os,sys
from pathlib import Path
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import base
from base import *
from mathutils import Euler
def seat(s,film):
    if s.get('foot_trim'):raise ValueError('Already dressed')
    base.S=s
    import grasp
    from animate import poses
    for side in 'WE':
        for i in range(4):
            part=s.objects['Grip / '+side+str(i+1)]
            if film=='C':continue
            part.animation_data_clear()
            part.rotation_euler=(0.,0.,0.)
            if film=='A' and side=='W':
                h=s.objects['Grip / W%d • claw hinge'%(i+1)]
                h.animation_data_clear()
                v=A([(-23.,14.,-2.),(-24.,-10.,1.4),(15.2,-3.,4.),(1.74,22.9,3.08)][i])
                # A clamped tip cannot carry the knuckle's rebound through the glass.
                t=np.arange(-10.,s.frame_end+12.,1.)/24.
                def pos(x):
                    return R(*(v*grasp.loose(x-.011,i)))
                keys(part,'rotation_euler',[(x,grasp.grasp(x,i)) for x in t])
                poses(h,[(x,pos(x)) for x in t])
    s.frame_set(210 if film=='A' else 1)
    bpy.context.view_layer.update()
    def world(o):
        p=np.empty((len(o.data.vertices),3),'f')
        o.data.vertices.foreach_get('co',p.ravel())
        w=A(o.matrix_world)
        return p@w[:3,:3].T+w[:3,3]
    # Neutral orientation is calibrated on the actual shape, including the terminal facet, not the wrist.
    for side in 'WE':
        for i in range(4):
            part=s.objects['Grip / '+side+str(i+1)]
            O=A(part.matrix_world.translation)
            digit=s.objects[f'{side}/ Unguis {i}']
            p=world(digit)
            axis,sign,limit,angle,signang={
                'W':[(1,1,748.6953,0,1),(1,1,748.6953,0,1),(2,-1,191.96,0,-1),(0,1,-86.293,1,-1)],
                'E':[(1,1,829.946,0,1),(1,1,829.245,0,1),(2,-1,157.96,0,-1),(0,-1,325.293,1,1)]
                }[side][i]
            if i==2:
                wr=[o for o in part.children if o.type=='MESH' and (o.name.startswith('Joint') or 'Tarsomeres' in o.name)]
                p=np.vstack([p]+[world(o) for o in wr])
                p=p[p[:,1]>(750. if side=='W' else 830.2)]
            low,high=-.26,.26
            unit0=np.eye(3)[angle]
            for loop in range(28):
                beta=.5*(low+high)
                mat=A(Euler(tuple(unit0*beta*signang)).to_matrix())
                new=O+(p-O)@mat.T
                d=np.max((new[:,axis]-limit)*sign)
                if d>0:high=beta
                else:low=beta
            if abs(d)>.002:raise RuntimeError((side,i,d))
            part.delta_rotation_euler=tuple(unit0*beta*signang)
            stamp('Grip',side,i,round(beta*signang*180./pi,4),'radial contact',np.round(new[(sign*new[:,axis]).argmax()],3))
    bpy.context.view_layer.update()
    old=base.COL
    base.COL=next(c for c in bpy.data.collections if c.name.startswith('12.1  |'))
    metal=basic('12 / anodised mullion',(.094,.115,.158),.281,.728,Coat_Weight=.318,Coat_Roughness=.127)
    glint=basic('12 / scrubbed silver',(.337,.344,.365),.244,.84,Coat_Weight=.169,Coat_Roughness=.127)
    dark=basic('12 / shadow gap',(.017,.022,.026),.535,.38)
    b=Blocks()
    def fin(x,y,z,h,projection,side=0):
        # local X along the facade, Y through the glass, Z along the jamb
        def rect(u,d,a,w,dep,height,ma):
            c=(x+u,y+d,z+a);size=(w,dep,height)
            if side:
                c=(x-d*side,y+u,z+a);size=(dep,w,height)
            b.add(c,size,ma)
        rect(0,.5*(projection+.196),0,.178,projection-.071,h,dark)
        rect(0,.062,0,.351,.124,h,metal)
        rect(-.193,.041,0,.047,.069,h,glint)
        rect(.185,.062,0,.035,.073,h,glint)
        for a in np.arange(-h*.5+.151,h*.5,3.94):
            rect(0,.081,a,.425,.145,.123,metal)
            for j in [-1,1]:rect(j*.163,.013,a,.041,.03,.054,glint)
    for x in [-79.,-71.,-63.,-55.,-47.,-39.,-31.]:
        fin(x,748.691,166.1,33.92,.388)
    for x in [275.,283.,291.,299.,307.,315.,323.]:
        fin(x,829.942,132.7,34.92,.264)
    for dx in (-8.,0.,8.,16.,24.,32.):
        fin(-86.289,770.+dx,166.7,33.86,.362,-1)
        fin(325.289,850.+dx,132.7,34.92,.362,1)
    # West and east corners have a service saddle, with a thin face on the east shoe.
    b.add((297.,829.67,141.),(.582,.84,.74),metal)
    b.add((297.,829.277,141.),(.49,.071,.53),glint)
    b.bake('12 / articulated frame • cappings',bevel=.008)
    base.COL=old
    s['foot_trim']='Crowned jambs, planted distal hooks'
def upgrade(f,src,ver):
    from animate import NAMES
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(NAMES[f]+src+'.blend')),load_ui=False)
    s=bpy.context.scene; k=s.frame_current
    bpy.context.preferences.filepaths.save_version=0
    seat(s,f)
    s.frame_set(k)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/(NAMES[f]+ver+'.blend')),compress=True,relative_remap=True)
if __name__=='__main__':
    films,src,ver=sys.argv[sys.argv.index('--')+1:]
    for film in films:upgrade(film,src,ver)
