"""Sky breaks and low city returns. Every source is placed in world space.
The tips cross through light at a different point in time than the wing roots.
"""
from base import *
import base
def sky(s,film):
    base.S=s
    collection('13.1 | Through the rain • 云下反光')
    def wash(label,pt,focus,watt,color,size,width,spread=122,spots=None,gloss=False):
        l=light('13 / '+label,pt,focus,watt,color,size,rect=width)
        l.visible_glossy=gloss
        l.data.spread=radians(spread)
        if spots:
            keys(l.data,'energy',[(t,watt*strength) for t,strength in spots])
        return l
    # The cool line of sky imparts a visible rim as the foreleg lifts clear of the warm tower.
    blue=(.686,.829,1.)
    yellow=(1.,.671,.386)
    w=1.77 if film=='C' else 1.21 if film=='B' else 1.
    if film=='C':
        wash('Through the left fringe',(-174.,515.,301.),(-77.,719.,251.),172000.,(.644,.837,1.),91.,39.,72)
    else:
        wash('Through the left fringe',(-169.,747.,367.),(-19.,639.,278.),89400.*w,(.644,.837,1.),64.,17.,81)
    wash('West hotel / reflected canopy',(-50.,593.,136.),(-24.,674.,253.),25100.*w,yellow,81.,22.,85)
    wash('Glaze on the far radius',(345.,847.,282.),(188.,700.,256.),62900.*w,blue,97.,14.,97)
    if film=='C':
        wash('Silver sky through antennae',(510.,2104.,1211.),(124.,649.,461.),7951000.,blue,451.,233.,97)
    else:
        wash('Silver sky through antennae',(306.,934.,586.),(124.,649.,461.),697100.*w,blue,176.,45.,86)
    wash('Across the west hip',(-96.,490.,534.),(26.,704.,372.),216300.*w,(.754,.857,1.),158.,45.,118)
    # Cool moon edge, then warm bounce from the tower as its shade passes.
    if film!='C':
        curveA=[(0.,.764),(3.,.881),(6.5,.941),(8.4,.572),(10.47,.595),(13.7,.948),
                (16.,1.103),(17.2,1.021),(19.8,.871),(20.94,1.304),(22.05,.684),(23.9,.841)]
        curveB=[(0.,.613),(5.6,.67),(8.1,.83),(11.8,1.01),(14.23,1.224),(15.66,.918),(18.,.871)]
        pulse=curveA if film=='A' else curveB
        wash('Ribbon through the cloud deck',(-351.,815.,715.),(16.,775.,376.),825100.,(.732,.882,1.),397.,57.,135,pulse)
        wash('Mullions reflecting into the chest',(182.,513.,35.),(64.,789.,323.),238490.,(1.,.704,.461),159.,71.,109)
        wash('Pale cut in the sky',(22.,367.,616.),(124.,609.,370.),142210.,(.72,.861,1.),122.,22.,107,pulse,True)
        # Reflections at the intersection read through the mist, leaving the lane itself dark.
        wash('Sky streak on rooftops',(67.,372.,137.),(3.,134.,-31.),43579.,(.651,.796,1.),146.,41.,128)
        if film=='A':
            wash('Building returned light',(63.,143.,-49.),(-15.,94.,-24.),3716.,(1.,.568,.299),39.,20.,79)
    else:
        wash('West mooring gantry',(-230.,718.,230.),(-70.,707.,230.),141260.,(.88,.901,1.),75.,21.,71,
             [(0.,.916),(3.1,1.107),(4.5,1.273),(5.92,.935),(7.2,.537),(10.3,.653)])
        wash('East mooring gantry',(367.,746.,291.),(244.,788.,198.),83320.,(.821,.888,1.),69.,22.,89)
        wash('Hole in deck',(57.,-93.,1531.),(60.,713.,393.),9326000.,(.71,.802,1.),569.,262.,125,
             [(0.,.57),(4.,.76),(7.72,.819),(11.,.746),(13.21,.738),(14.09,.411),(14.8,.036),(15.31,0.)])
        # An off-axis band catches the underside as the insect passes under it, then falls away.
        wash('Swept cheek',(-1557.,-548.,1497.),(-154.,-68.,1049.),8173000.,(.644,.817,1.),650.,199.,109,
             [(0.,.16),(11.3,.182),(14.46,.731),(15.51,1.182),(16.32,.828),(17.5,.264),(18.31,.109)])
        wash('East port sodium',(823.,-751.,393.),(-220.,-10.,1183.),3513200.,(1.,.693,.41),537.,192.,130,
             [(0.,.165),(12.99,.165),(14.77,.712),(16.47,1.616),(17.89,1.1),(19.41,.296)])
        wash('Upper wind',(-486.,317.,2073.),(-117.,-392.,1309.),7747600.,(.639,.792,1.),409.,84.,107,
             [(0.,.109),(11.7,.171),(13.2,.521),(15.4,1.056),(17.,1.211),(18.5,1.02)])
        for i,(x,y,z) in enumerate([(-237.,-36.,21.),(257.,-19.,-13.),(768.,-11.,-16.),(-631.,-26.,-21.)]):
            wash('Warehouse banks',(x,y,z),(x+7.,y+176.,z-59.),141800.,[blue,yellow][i%2],137.,22.,106)
    if film=='A':
        # Ambient below the moving canopy. It falls off as the wing comes between sky and roof.
        # Sun-shadow rays are still traced; practical lights in the rooms stay independent.
        from fanning import PEAKS
        for l in s.objects:
            if l.type!='LIGHT' or l.data.animation_data:continue
            factor=0.
            if l.name.startswith(('13 / Sky streak','12 / City spill','Rooftop / reflected')):factor=.36
            if l.name.startswith(('Cloud reflection','Blue hour','13 / Through the left','Sky gap on')):factor=.216
            if not factor:continue
            e=l.data.energy
            points=[(0.,e),(18.33,e)]
            for ctr in PEAKS:
                points.extend([(ctr-.478,e*1.084),(ctr-.153,e*(1.-.38*factor)),(ctr+.141,e*(1.-factor)),(ctr+.381,e*.856)])
            keys(l.data,'energy',points)
    if film in ('A','B'):
        wing_sky(s,film,wash)
    stamp('Skylight and wet returns',film)

def wing_sky(s,film,wash):
    """Keep the small reflectors meant for the eyes, feet and hair off the
    paper-thin sails. These sail keys are outside the full sweep, never grazing
    a wing at zero range. They model the same breaks in the cloud and city spill."""
    members=[o for o in s.objects if o.name.endswith('/ down & membrane')]
    assert len(members)==4
    include=bpy.data.collections.new('13 / Sky seen from the four wings')
    exclude=bpy.data.collections.new('13 / Reflectors outside the wing pass')
    for o in members:
        include.objects.link(o)
        exclude.objects.link(o)
    for entry in exclude.collection_objects:entry.light_linking.link_state='EXCLUDE'
    for l in s.objects:
        if l.type!='LIGHT' or l.data.type!='AREA' or l.location.z<168.:continue
        if l.data.energy<32000.:continue
        if l.name.startswith(('12 /','Silver legs / reflected','Cloud reflection')):continue
        l.light_linking.receiver_collection=exclude
    def supply(*args):
        label,loc,target,power,*rest=args
        levels={'West / cloud veil':.188,'North / silver break':.44,'West / low shafts':.182,
                'East / right of the eye':.254,'East / bounced gold':.427,'A gap in the clouds':.693}
        l=wash(label,loc,target,power*levels[label]*(1.21 if film=='B' else 1.),*rest)
        l.light_linking.receiver_collection=include
        return l
    # One large oblique opening, a cool slit on either shoulder, and a low
    # sodium return. Key and fill have different angles, like the nearby skyline.
    tide=[(0.,.76),(4.2,.917),(7.3,.758),(10.7,.686),(12.98,.884),
          (15.34,1.049),(17.75,.898),(19.61,1.04),(22.1,.91),(24.19,.797)]
    supply('West / cloud veil',(-361.,-316.,1265.),(-109.,716.,594.),11367000.,(.69,.843,1.),618.,246.,111,tide)
    supply('North / silver break',(109.,2084.,1244.),(138.,768.,582.),13653000.,(.789,.91,1.),822.,195.,119)
    supply('West / low shafts',(-1008.,-31.,446.),(-519.,815.,561.),2661000.,(.702,.826,1.),498.,168.,78)
    supply('East / right of the eye',(898.,-290.,955.),(514.,816.,619.),6186000.,(.839,.916,1.),458.,143.,89,tide)
    supply('East / bounced gold',(253.,288.,49.),(530.,907.,442.),361700.,(1.,.673,.479),296.,166.,99)
    supply('A gap in the clouds',(-22.,1379.,1697.),(0.,719.,834.),8112000.,(.616,.814,1.),689.,147.,89,tide)
    # Relatively little scattered moonlight enters the folds at the wing root.
    # The shadow travels over the same surface as the real colour and veins.
    ma=next(m for m in bpy.data.materials if 'aragonite' in m.name)
    nt=ma.node_tree
    pos=new(nt,'NewGeometry').outputs['Position']
    x,y,z=new(nt,'SeparateXYZ',Vector=pos).outputs
    drift=new(nt,'CombineXYZ')
    keys(drift.inputs['X'],'default_value',[(-1.,18.),(25.,-396.)])
    under=vecn(nt,'ADD',pos,drift.outputs[0])
    streak=vecn(nt,'MULTIPLY',under,(.742,1.223,1.83))
    mist=noise(nt,streak,.00278,4,.584,.226)
    lum=remap(nt,mist,.298,.74,.496,1.261)
    throat=mathn(nt,'ABSOLUTE',sub(nt,x,53.))
    soft=remap(nt,throat,139.,473.,.657 if film=='A' else .811,1.157)
    stain=mul(nt,lum,soft)
    for n in list(nt.nodes):
        if n.type not in ('BSDF_PRINCIPLED','BSDF_TRANSLUCENT'):continue
        pin=n.inputs['Color'] if n.type=='BSDF_TRANSLUCENT' else n.inputs['Base Color']
        shade=pin.links[0].from_socket
        scatter=vecn(nt,'MULTIPLY',shade,stain)
        put(pin,scatter)
    br=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    shader=br.inputs[0].links[0].from_socket
    nt.nodes.remove(br);finish(ma,shader)
    stamp('Wings lit from beyond the end of travel',film)
