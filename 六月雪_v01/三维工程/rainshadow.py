"""Rainshadow: naturalistic lighting test under the low-cloud layer, from the archived shot. Original shot is read-only."""
import sys,os,bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from base import *
def adjust(S):
    import base
    base.S=S
    base.COL=None
    extra=bpy.data.collections.new("11  |  Tidal light")
    S.collection.children.link(extra);base.COL=extra
    w=S.world.node_tree
    for n in w.nodes:
        if n.type=='BACKGROUND':n.inputs['Color'].default_value=(.065,.102,.184,1.)
    mult={'Blue hour':.35,'Cloudbreak':.262,'Moon / pierced':.89,'Ambient occlusion':.58,'Canopy /':.42,'Substructure':.86,
          'Window lights / warm':.83,'West tower':.82,'Moon / rain':.467,'Silver legs / west':.43,'Silver legs / east':.42,
          'Silver legs / reflected':.297,'Cloud reflection':.45,'Reflected windows / warm':.71,'Silver legs / limb':.243}
    for ob in list(S.objects):
        if ob.type!='LIGHT':continue
        for key,amount in mult.items():
            if ob.name.startswith(key):
                ob.data.energy*=amount;break
        if ob.name.startswith('Blue hour'):
            ob.rotation_euler=V((-335.,-774.,-592.)).to_track_quat('-Z','Y').to_euler()
            ob.data.angle=radians(10.2)
    for name,pt,d,power,col,size,h in [
         ('Clear sky behind western margin',(-481.,1264.,570.),(-246.,719.,421.),1665000.,(.698,.817,1.),527.,89.),
         ('Moon / soaked feather', (76.,1234.,736.),(115.,703.,391.),3264000.,(.693,.839,1.),266.,118.),
         ('Warmth through the shell',(413.,1047.,309.),(304.,787.,363.),221000.,(1.,.777,.496),511.,123.),
         ('West canyon / shafts',(-291.,941.,181.),(-245.,768.,301.),106400.,(1.,.731,.478),150.,36.),
         ('Sodium / river at night',(-131.,452.,85.),(-18.,719.,279.),290400.,(1.,.684,.349),171.,45.),
         ('Eye / high angle',(338.,560.,567.),(118.,662.,370.),366700.,(.62,.822,1.),156.,41.),
         ('Tower / slant',(-246.,654.,291.),(-55.,724.,248.),98800.,(.721,.853,1.),67.,115.),
         ('Trailing edge',(-236.,929.,372.),(-226.,834.,308.),70630.,(1.,.874,.657),81.,143.),
         ('City / lost detail',(-7.,288.,-61.),(-2.,107.,-1.),13540.,(1.,.72,.432),69.,17.)]:
        l=light(name,pt,d,power,col,size,rect=h);l.visible_glossy=False
    for m in bpy.data.materials:
        if not m.node_tree:continue
        nt=m.node_tree
        if 'office' in m.name.lower() or 'lamp' in m.name.lower() or 'odium' in m.name or 'Xenon' in m.name:
            for n in list(nt.nodes):
                if n.type=='EMISSION' and not n.inputs['Strength'].is_linked and n.inputs['Strength'].default_value!=1.:
                    n.inputs['Strength'].default_value*=1.33
        if 'Curtain glass' in m.name or 'Fluted concrete' in m.name:
            for n in list(nt.nodes):
                if n.type=='BSDF_PRINCIPLED':
                    sx=n.inputs['Emission Strength']
                    a=sx.links[0].from_socket
                    put(sx,mul(nt,a,1.873))
        if m.name.startswith('02  |') or 'aragonite' in m.name:
            org=new(nt,'NewGeometry').outputs['Position']
            wind=new(nt,'CombineXYZ')
            keys(wind.inputs['X'],'default_value',[(-1.,156.),(25.,-94.5)])
            p=vecn(nt,'MULTIPLY',vecn(nt,'ADD',org,wind.outputs[0]),(1.,.46,1.31))
            deck=remap(nt,noise(nt,p,.00264,4,.53,.45),.341,.709,.532,1.23)
            for n in list(nt.nodes):
                if n.type not in ('BSDF_PRINCIPLED','BSDF_TRANSLUCENT'):continue
                a=n.inputs[0]
                if not a.is_linked:continue
                src=a.links[0].from_socket
                put(a,vecn(nt,'MULTIPLY',src,deck))
    # Break the over-groomed charcoal silhouette into denser mats of shorter, rain-dampened fibres.
    rng=np.random.default_rng(890)
    for o in S.objects:
        if o.type!='CURVES' or not o.name.startswith(('Thoracic','Tegulae','Pile /','Guard hairs /','Crown tuft','Face tuft','Facial','Down /','Whisker','Tarsal collar','Front /','Hind /','Chin')):continue
        n=len(o.data.curves);count=len(o.data.position_data)
        if not n or count%n!=0:continue
        shape=np.empty((n,count//n,3),'f')
        o.data.position_data.foreach_get('vector',shape.ravel())
        keep=rng.uniform(.57,.85,(n,1,1)).astype('f')
        short=shape[:,:1]+(shape-shape[:,:1])*keep
        o.data.position_data.foreach_set('vector',np.ascontiguousarray(short).ravel())
        o.data.update_tag()
    # Same camera. Favor the profile of the scaled cheek and the far-side feather.
    neck=S.objects['02.2 • head / cervical pivot']
    neck.delta_rotation_euler=(radians(3.4),radians(5.5),radians(25.3))
    neck.scale=(.871,.885,.917)
    for o in list(S.objects):
        if o.name in ('Antenna / W','Antenna / E'):
            o.delta_rotation_euler=(radians(5.1 if o.name.endswith('W') else -9.7),radians(-12. if o.name.endswith('W') else 8.),radians(-37. if o.name.endswith('W') else -14.))
            o.scale=(1.1,1.08,1.035)
    l=light('Slit / along the mantle',(-115.,962.,617.),(35.,769.,348.),1552900.,(.754,.854,1.),340.,rect=62.)
    l.visible_glossy=False
    l=light('Narrow rim on the far temple',(311.,743.,519.),(123.,648.,299.),572170.,(.699,.861,1.),187.,rect=46.)
    l.visible_glossy=False
    l=light('Cap / west roof',(-52.,677.,201.),(-55.,752.,196.),12240.,(.948,.772,.57),48.,rect=8.4)
    l.visible_glossy=False
    stamp('Rebalanced')
if __name__=='__main__':
    import studio
    sc=bpy.context.scene
    adjust(sc)
    studio.a.dry=False
    studio.render(sc)

