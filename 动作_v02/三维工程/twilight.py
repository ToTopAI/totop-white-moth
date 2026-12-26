"""Backlight through the thinning clouds, reflected street light and dampened down."""
from base import *
def apply(S,film):
    rng=np.random.default_rng(890)
    for o in S.objects:
        if o.type!='CURVES' or not o.name.startswith(('Breast /','tarsus /','Thoracic','Tegulae','Pile /','Guard hairs /','Crown tuft','Face tuft','Facial','Down /','Whisker','Tarsal collar','Front /','Hind /','Chin')):continue
        n=len(o.data.curves);count=len(o.data.position_data)
        if not n or count%n!=0:continue
        shape=np.empty((n,count//n,3),'f')
        o.data.position_data.foreach_get('vector',shape.ravel())
        # Broken tips and damp clusters vary by root position. Long surface guards have a finer radius.
        sole=o.name.startswith(('tarsus /','Front /','Hind /','Tarsal collar'))
        long=o.name.startswith(('Breast /','Thoracic','Tegulae','Down /'))
        leg=o.name.startswith(('tarsus /','Tarsal collar'))
        lo,hi=(.321,.611) if leg else (.41,.699) if sole else (.476,.793) if long else (.577,.892)
        keep=rng.uniform(lo,hi,(n,1,1)).astype('f')
        rad=np.empty(count,'f')
        o.data.attributes["radius"].data.foreach_get('value',rad)
        rad*=.642 if sole else .802 if long else .904
        o.data.attributes["radius"].data.foreach_set('value',rad)
        phase=shape[:,0]@np.array([.193,.086,-.209],'f')
        keep*=1.+.164*np.sin(phase)[:,None,None]
        delta=shape-shape[:,:1]
        short=shape[:,:1]+delta*keep
        if long:
            u=np.linspace(0.,1.,count//n,dtype='f')
            short[:,:,2]-=(u[None,:]**2)*.091*np.linalg.norm(delta[:,-1],axis=1)[:,None]
        o.data.position_data.foreach_set('vector',np.ascontiguousarray(short).ravel())
        o.data.update_tag()
    import mantle
    mantle.apply(S,film)
    if film=='C':return
    import base
    base.S=S
    base.COL=None
    extra=bpy.data.collections.new("11  |  Tidal light")
    S.collection.children.link(extra);base.COL=extra
    w=S.world.node_tree
    for n in w.nodes:
        if n.type=='BACKGROUND':n.inputs['Color'].default_value=(.065,.102,.184,1.)
    mult={'Blue hour':.43,'Cloudbreak':.365,'Moon / pierced':.89,'Ambient occlusion':.58,'Canopy /':.42,'Substructure':.86,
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
         ('Moon / soaked feather', (76.,1234.,736.),(115.,703.,391.),2571000.,(.693,.839,1.),266.,118.),
         ('Warmth through the shell',(413.,1047.,309.),(304.,787.,363.),221000.,(1.,.777,.496),511.,123.),
         ('West canyon / shafts',(-291.,941.,181.),(-245.,768.,301.),106400.,(1.,.731,.478),150.,36.),
         ('Sodium / river at night',(-131.,452.,85.),(-18.,719.,279.),183700.,(1.,.684,.349),171.,45.),
         ('Eye / high angle',(338.,560.,567.),(118.,662.,370.),338670.,(.65,.812,1.),156.,41.),
         ('Tower / slant',(-246.,654.,291.),(-55.,724.,248.),76900.,(.721,.853,1.),67.,115.),
         ('Trailing edge',(-236.,929.,372.),(-226.,834.,308.),70630.,(1.,.874,.657),81.,143.),
         ('City / lost detail',(-7.,288.,-61.),(-2.,107.,-1.),13540.,(1.,.72,.432),69.,17.)]:
        l=light(name,pt,d,power,col,size,rect=h);l.visible_glossy=False
    for m in bpy.data.materials:
        if not m.node_tree:continue
        nt=m.node_tree
        if 'office' in m.name.lower() or 'lamp' in m.name.lower() or 'odium' in m.name or 'Xenon' in m.name:
            for n in list(nt.nodes):
                if n.type=='EMISSION' and not n.inputs['Strength'].is_linked and n.inputs['Strength'].default_value!=1.:
                    n.inputs['Strength'].default_value*=1.084
        if 'Curtain glass' in m.name or 'Fluted concrete' in m.name:
            for n in list(nt.nodes):
                if n.type=='BSDF_PRINCIPLED':
                    sx=n.inputs['Emission Strength']
                    a=sx.links[0].from_socket
                    put(sx,mul(nt,a,1.32))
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
    l=light('Slit / along the mantle',(-115.,962.,617.),(35.,769.,348.),1552900.,(.754,.854,1.),340.,rect=62.)
    l.visible_glossy=False
    l=light('Narrow rim on the far temple',(311.,743.,519.),(123.,648.,299.),572170.,(.699,.861,1.),187.,rect=46.)
    l.visible_glossy=False
    l=light('Cap / west roof',(-52.,677.,201.),(-55.,752.,196.),9482.,(.731,.83,.982),48.,rect=8.4)
    l.visible_glossy=False
    l=light('Sky gap on the western cheek',(-179.,582.,563.),(67.,662.,391.),287440. if film=='A' else 378200.,(.713,.866,1.),202.,rect=42.)
    l.visible_glossy=False
    l=light('Filaments / silhouette',(161.,923.,618.),(71.,739.,329.),566200.,(.658,.844,1.),186.,rect=74.)
    l.visible_glossy=False
    stamp('Rebalanced')
