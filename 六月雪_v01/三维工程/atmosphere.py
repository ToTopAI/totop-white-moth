from base import *
def environment():
    S=bpy.context.scene
    collection('06  |  storm front • 漫射云底')
    world=bpy.data.worlds.new('High humidity · marine layer')
    world.use_nodes=True;nt=world.node_tree
    nt.nodes.clear()
    uv=new(nt,'TexCoord').outputs['Generated']
    z=new(nt,'SeparateXYZ',Vector=uv).outputs['Z']
    power=remap(nt,z,-.36,.59,.47,.098)
    a=new(nt,'Background',Color=(.148,.241,.381),Strength=power)
    new(nt,'OutputWorld',Surface=a.outputs[0])
    S.world=world
    # Wrap an original photographic sky material around an upper dome.
    ma,nt=mat('06  |  nocturne • rainbreak')
    t=tex(nt,'Nocturne.png')
    col=mix(nt,.68,t,(.76,.735,.835),'MULTIPLY')
    nosample(ma)
    finish(ma,emit(nt,col,.55))
    x,z=np.meshgrid(np.linspace(-.97,1.06,80),np.linspace(-.069,1.222,58),indexing='ij')
    uv=np.stack([(x+.97)/2.03,(z+.069)/1.291],2)
    if episode()=='C':
        x,z=np.meshgrid(np.linspace(-2.08,2.08,117),np.linspace(-.106,pi*.5,81),indexing='ij')
        uv=np.stack([np.interp(x,[-2.08,-1.25,0,1.26,2.08],[0,.025,.464,.971,1]),(z+.106)/(pi/2+.106)],2)
    xyz=7700*np.stack([np.cos(z)*np.sin(x),np.cos(z)*np.cos(x),np.sin(z)],2)
    o=mesh('Nocturnal cloud vault',xyz,grid(*x.shape),ma,smooth=True,uv=uv)
    o.visible_shadow=False;o.visible_diffuse=False;o.visible_transmission=False
    o.visible_glossy=True
    keys(o,'rotation_euler',[(-1,(0,0,.028)),(25,(0,0,-.043))])
    linear(o)
    collection('07  |  moon, windows and bounce • 灯光')
    if episode()=='C':
        river_lights()
        return
    light('Blue hour / upper backlight',(145,1210,1260),(20,774,356),3.25,(.62,.805,1),17,'SUN')
    light('Cloudbreak / broad key',(-330,336,1087),(0,750,380),1610000,(.638,.784,1),612)
    light('Moon / pierced silver lining',(521,943,867),(86,705,392),2710000,(.64,.789,1),385)
    light('Ambient occlusion / city trough',(-193,697,104),(-91,842,269),77500,(1,.754,.49),232)
    light('Canopy / high skylight',(-795,611,510),(-90,724,406),650000,(.48,.69,1),290,rect=470)
    light('Substructure / sodium bounce',(34,613,128),(39,745,340),70600,(1,.663,.374),223)
    light('Window lights / warm edge',(434,400,256),(20,748,353),114000,(1,.697,.411),360,rect=184)
    light('West tower / rim',(-281,639,239),(-60,746,229),51200,(.53,.757,1),118)
    light('Moon / rain sheen',(-45,765,768),(26,711,337),813000,(.635,.765,1),187,rect=58)
    light('Silver legs / west relief',(-136,508,334),(-62,728,231),98700,(.71,.831,1),78,rect=25)
    light('Silver legs / east relief',(380,736,276),(296,833,187),144000,(.66,.803,1),61,rect=116)
    light('Silver legs / reflected windows',(320,531,457),(-15,640,244),259000,(.682,.83,1),113,rect=249)
    light('Cloud reflection • strip',(-304,105,402),(77,645,336),446000,(.669,.825,1.),153,rect=18)
    light('Cloud reflection • small break',(49,266,417),(81,644,325),88100,(.863,.944,1),54,rect=11)
    # An amber bank of illuminated offices returns an oblique band under the breast.
    soft=light('Reflected windows / warm bounce',(-88,589,105),(21,746,266),282000,(1,.645,.369),1,'SPOT')
    soft.data.spot_size=radians(46);soft.data.spot_blend=.96;soft.data.shadow_soft_size=33.
    soft.visible_glossy=False
    edge=light('Silver legs / limb rim',(68,472,438),(-63,726,255),326000,(.598,.772,1),85,rect=26)
    edge=light('Silver legs / limb rim east',(264,654,355),(291,830,237),165000,(.598,.772,1),51,rect=73)
    for ob in bpy.context.scene.objects:
        if ob.type=='LIGHT':
            if 'Cloud reflection' in ob.name:
                ob.data.diffuse_factor=.32
            elif 'Moon /' in ob.name:
                ob.data.specular_factor=.72
                if 'rain sheen' in ob.name:ob.visible_glossy=False
            elif 'key' in ob.name:
                ob.data.specular_factor=.032
                ob.visible_glossy=False
                ob.data.shape='RECTANGLE';ob.data.size=563;ob.data.size_y=83
            elif ob.data.type=='AREA':
                ob.data.specular_factor=.012
                ob.visible_glossy=False
def layout():
    collection('00  |  blocking • 构图校准')
    m=basic('night glass',(.025,.045,.076),.285,.57)
    for c in ((-55,780,192,62),(296,859,158,58)):
        x,y,z,w=c
        block('footing',(x,y,(z-120)/2),(w,w,z+120),m,.65)
        red=luminous('red',(.92,.013,.009),5.)
        for i in [-1,1]:
            spher('red',(x+i*(w/2-1),y-w/2,z+1),(1.4,1.4,1.4),red,res=16)
def river_lights():
    # Upper lighting is farther than the complete flight envelope. No area source intersects a wing.
    a=light('Moon • broken cloud rim',(1764.,3329.,4323.),(49.,615.,343.),3.71,(.589,.78,1.),18.1,'SUN')
    a.visible_glossy=False
    a=light('Large cool return • north',(-3340.,-2810.,3906.),(53.,653.,583.),34200000.,(.69,.783,.981),3036.,rect=1523.)
    a.visible_glossy=False
    a=light('Uplight • reflection from western district',(-1338.,-118.,98.),(103.,724.,356.),918800.,(1.,.693,.438),1165.,rect=330.)
    a.visible_glossy=False
    a=light('Rim • above the eastern district',(2936.,637.,2818.),(169.,659.,544.),20198000.,(.533,.711,1.),1640.,rect=785.)
    a.visible_glossy=False
    a=light('Travel • high fog bounce',(-1837.,433.,3271.),(-561.,-384.,1666.),10581300.,(.45,.686,1.),1819.,rect=332.)
    a.visible_glossy=False
    a=light('Break • a distant silver slit in the cloudbank',(165.,-2341.,2367.),(88.,623.,326.),871333.,(.68,.811,.987),725.,rect=91.)
    a.data.diffuse_factor=.161
    # Real reflected points in both eyes. A tiny solid angle from the water, a broad one at the eye.
    a=light('Pilot • glint on wet cornea',(-322.,-414.,632.),(77.,643.,322.),431371.,(.622,.824,1.),223.,rect=32.)
    a.data.diffuse_factor=.237
    a=light('Vapor / front layer',(-1411.,-1647.,2761.),(41.,736.,351.),.841,(.657,.813,1.),42.4,'SUN')
    a.visible_glossy=False
    # A cross-light through the broken cloud ceiling. Broad falloff keeps it local to the towers.
    a=light('Cloudshaft / head and legs',(-526.,-918.,1551.),(42.,745.,352.),28984000.,(.712,.842,1.),34.,'SPOT')
    a.visible_glossy=False
    a.data.spot_blend=.91;a.data.spot_size=radians(20.5);a.data.shadow_soft_size=114.
    keys(a.data,'energy',[(0.,26711000.),(8.,27796000.),(12.23,31561400.),(13.31,28876000.),(14.1,22179100.),(15.74,0.)])
    a=light('Canals / indirect warm reflection',(-191.,284.,32.),(51.,718.,325.),1224400.,(1.,.658,.411),342.,rect=98.)
    a.visible_glossy=False
    a=light('Canals / underwing blue',(503.,-613.,151.),(52.,779.,288.),1530900.,(.56,.781,1.),401.,rect=219.)
    a.visible_glossy=False
    for ob in list(bpy.context.scene.objects):
        if ob.type=='LIGHT' and ob.data.type=='AREA':
            ob.data.specular_factor=.116
