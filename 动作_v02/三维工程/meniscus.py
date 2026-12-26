"""Rain crown – thin transmissive sheet, thickening at a torn upper rim.
The lens pulls to the foreground in dioptres just before the jet rolls back in."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
import base
def dress(s):
    if s.get('wet_film'):raise ValueError('film already fitted')
    sheet=s.objects['Crown | transient liquid sheet']
    old=base.COL
    base.COL=sheet.users_collection[0]
    p=np.empty((len(sheet.data.vertices),3),'f')
    sheet.data.vertices.foreach_get('co',p.ravel())
    p=p.reshape(13,152,3)
    t=np.arange(152)*tau/152.
    a=np.linspace(0.,1.,13)[:,None]
    ragged=.84+.103*np.cos(3.*t+.83)+.089*np.sin(7.*t)+.059*np.cos(13.*t+.44)
    radial=.836+.044*np.sin(2.*t)+.025*np.cos(9.*t)+.027*np.sin(13.*t)
    p[:,:,2]*=(1.-a*.798+a*.798*ragged)*.797
    p[:,:,2]+=.00149*a**2*np.cos(18.*t+.32)
    p[:,:,:2]*=radial[None,:,None]
    p[:,:,0]+=.0018*a
    p[:,:,1]+=.00042*a*np.sin(11.*t+.44)
    sheet.data.vertices.foreach_set('co',p.ravel())
    sheet.data.update()
    # Below a pixel in thickness, transmission through two opposed faces is
    # effectively straight. Fresnel reflection increases on the steep edge.
    water,nt=mat('01 / Sheet • rainwater')
    n=new(nt,'NewGeometry').outputs['Normal']
    tc=new(nt,'TexCoord').outputs['Object']
    bits=noise(nt,tc,317.,3,.664,.214)
    normal=bump(nt,bits,.235,.000187,n)
    inc=new(nt,'Fresnel',IOR=1.333,Normal=normal).outputs[0]
    clear=new(nt,'BsdfTransparent',Color=(.868,.954,.989)).outputs[0]
    gloss=new(nt,'BsdfGlossy',Color=(.964,.978,1.),Roughness=.036,Normal=normal).outputs[0]
    shine=blend(nt,remap(nt,inc,.018,.798,.115,.773),clear,gloss)
    finish(water,shine)
    sheet.data.materials[0]=water
    bead=s.objects['Eave | last drop'].data.materials[0]
    top=p[-1].copy()
    rad=(.000407+.000124*np.sin(13.*t)+.000099*np.sin(21.*t+.2)+.000077*np.cos(7.*t))
    radius=np.r_[rad,rad[:1]]
    v,f=tubegeo(np.vstack((top,top[0:1])),radius,8,1)
    rim=mesh('Crown | gravity bead',v,f,bead,smooth=True)
    rim.parent=sheet;rim.matrix_parent_inverse=Matrix.Identity(4);rim.location=(0.,0.,0.)
    # Fold back the edges where the free film thins. Capillaries fall on both sides.
    jet=s.objects.get('Worthington jet')
    if jet:jet.data.materials[0]=bead
    for ob in s.objects:
        if ob.name.startswith('Ballistic spray'):
            ob.delta_scale=(.838,.838,.87)
    s.cycles.transmission_bounces=4
    for fc in fcurves(s.camera.data):
        if fc.data_path.endswith('focus_distance'):
            for k in fc.keyframe_points:
                f=k.co[0]
                if 15.99<=f<25.:
                    a=smooth(16.13,22.61,f)
                    k.co[1]=1./((1.-a)/715.+a/.678)
                    k.interpolation='LINEAR'
            fc.update()
    s['wet_film']='Fresnel / sheet / rim'
    base.COL=old
if __name__=='__main__':
    src,dest=sys.argv[sys.argv.index('--')+1:]
    bpy.ops.wm.open_mainfile(filepath=str(HERE/('六月雪'+src+'.blend')),load_ui=False)
    s=bpy.context.scene;base.S=s
    dress(s)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(HERE/('六月雪'+dest+'.blend')),compress=True,relative_remap=True)
