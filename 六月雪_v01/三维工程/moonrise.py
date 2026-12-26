"""Pearl light behind the cloudbank. Sum of moonlight, warm quay reflection and diffuse sky.
The beams are above and behind the flight path, beyond the tallest swept position of each wing.
"""
from base import *
def rain(S):
    import base
    if S.get('night_weather',False):raise ValueError('Cloudbank lights already installed')
    S['night_weather']=True
    base.S=S
    extra=bpy.data.collections.new("09.5  |  Broken sky • 云层漫反射")
    S.collection.children.link(extra);base.COL=extra
    for n in S.world.node_tree.nodes:
        if n.type=='BACKGROUND':n.inputs['Color'].default_value=(.086,.143,.218,1.)
    for o in list(S.objects):
        if o.type!='LIGHT':continue
        if o.name.startswith('Moon •'):
            o.rotation_euler=V((-367.,-1134.,-744.)).to_track_quat('-Z','Y').to_euler()
            o.data.angle=radians(11.)
        for name,q in [('Moon •',.646),('Large cool return',.411),('Uplight •',.883),('Rim •',.818),('Travel •',1.21),
            ('Pilot •',.555),('Vapor / front',.34),('Cloudshaft /',.512),('Canals / indirect',.884),
            ('Canals / underwing',.724)]:
            if o.name.startswith(name):
                if o.data.animation_data:
                    for fc in fcurves(o.data):
                        if fc.data_path!='energy':continue
                        for k in fc.keyframe_points:
                            k.co.y*=q;k.handle_left.y*=q;k.handle_right.y*=q
                else:o.data.energy*=q
                break
    for name,pt,d,power,col,size,h in [
         ('Haze / narrow arc',(168.,2028.,1115.),(-91.,714.,389.),13247000.,(.72,.862,1.),668.,271.),
         ('Margin / cold return',(-1456.,1821.,814.),(-528.,817.,547.),6000000.,(.693,.849,1.),377.,594.),
         ('Cloud fringe / temple',(621.,1731.,1018.),(187.,736.,396.),5487000.,(.834,.893,1.),478.,142.),
         ('Canal bounce / eastern arc',(1079.,1642.,141.),(367.,831.,365.),706300.,(1.,.738,.472),611.,147.),
         ('Underpaint / west',(-783.,1292.,234.),(-286.,746.,373.),598400.,(1.,.744,.471),287.,115.),
         ('After the pass / west bank',(-2460.,108.,-34.),(-265.,-662.,1147.),4227000.,(.662,.741,.821),1758.,463.)]:
        a=light(name,pt,d,power,col,size,rect=h);a.visible_glossy=False
    # A broken rim over the mast, and sodium vapor bouncing from the waterfront.
    l=light('Wind gap • short grazing key',(-1013.,274.,1466.),(38.,696.,348.),22351000.,(.72,.833,1.),97.,'SPOT')
    l.data.spot_blend=.906;l.data.spot_size=radians(24.3)
    l.visible_glossy=False
    keys(l.data,'energy',[(0.,17830000.),(5.,19510000.),(10.,22351000.),(12.,22141000.),(13.86,11592000.),(15.32,0.)])
    l=light('Pass / returning streetlight',(-731.,-171.,34.),(-211.,-394.,1066.),3208000.,(1.,.756,.581),681.,rect=182.)
    l.visible_glossy=False
    keys(l.data,'energy',[(0.,0.),(13.84,0.),(15.31,861700.),(17.53,1729000.),(19.37,1434000.),(20.22,0.)])
    for m in bpy.data.materials:
        if not m.node_tree:continue
        nt=m.node_tree
        if 'Curtain glass' in m.name or 'Fluted concrete' in m.name:
            for n in list(nt.nodes):
                if n.type=='BSDF_PRINCIPLED':
                    sx=n.inputs['Emission Strength']
                    b=sx.links[0].from_socket
                    put(sx,mul(nt,b,1.317))
        if 'aragonite' in m.name:
            t=new(nt,'CombineXYZ')
            keys(t.inputs['X'],'default_value',[(-.5,10.),(25.,-342.)])
            pos=new(nt,'NewGeometry').outputs['Position']
            p=vecn(nt,'MULTIPLY',vecn(nt,'ADD',pos,t.outputs[0]),(1.,.419,1.18))
            lobe=remap(nt,noise(nt,p,.00181,4,.54,.51),.338,.683,.477,1.178)
            for n in list(nt.nodes):
                if n.type not in ('BSDF_PRINCIPLED','BSDF_TRANSLUCENT'): continue
                a=n.inputs[0]
                if a.is_linked:put(a,vecn(nt,'MULTIPLY',a.links[0].from_socket,lobe))
    S.frame_set(1);S.frame_set(35)
    bpy.context.view_layer.update()
    stamp("Moonlight adjusted")
