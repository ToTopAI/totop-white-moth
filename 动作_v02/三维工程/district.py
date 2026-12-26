"""The tenements share footprints in the observation room, railway and river shots.
West and East foot landings remain intact in world coordinates, including their rigged coping.
"""
from tenement import *
import city,base
def filter_blocks(src,mask,deck=None):
    orig=bpy.data.objects[src]
    vs=np.empty((len(orig.data.vertices),3),'f')
    orig.data.vertices.foreach_get('co',vs.ravel())
    vs=vs.reshape(-1,8,3)
    centers=vs.mean(1);dims=vs.max(1)-vs.min(1)
    mids=np.empty(len(orig.data.polygons),'i')
    orig.data.polygons.foreach_get('material_index',mids)
    selection=np.nonzero(mask(*centers.T))[0]
    parts=Blocks();mats=orig.data.materials[:]
    base.COL=orig.users_collection[0]
    for i in selection:
        ma=mats[mids[6*i]]
        if deck and dims[i,0]>49. and dims[i,1]>29. and centers[i,2]<-37.:
            ma=deck
        parts.add(centers[i],dims[i],ma)
    bpy.data.objects.remove(orig,do_unlink=True)
    parts.bake(src,None,.014 if deck else .0)
def strip(s,p):
    filter_blocks('Exchange / structure',lambda x,y,z:z>=np.where(x<100,184.37,150.37))
    filter_blocks('Machines and pipework',lambda x,y,z:(abs(x)<43.)&(y>=43.)&(y<=82.)&(z>=-38.1),p.deck)
    for o in list(s.objects):
        n=o.name
        if n.startswith(('Near office / panels','Altstadt ','Exchange / walls','03 / urban corridor','04 / layer 1 /','R / curtain walls','R / spandrels, offices and beacons')):
            bpy.data.objects.remove(o,do_unlink=True)
def deck(p):
    b=Blocks();q=Strip()
    z=-37.21
    # The roof access is offset from the two existing condenser units.
    f=Front(b,q,(-26.1,66.622),0,8.7,6.7)
    b.add((-26.1,66.622,z+1.96),(8.7,6.7,3.925),p.wall[2])
    b.add((-26.1,66.622,z+3.996),(9.05,7.1,.19),p.zinc)
    b.add((-26.1,66.622,z+4.109),(8.683,6.708,.051),p.deck)
    f.box(-1.71,.086,z+1.281,1.53,.176,2.556,p.dark)
    f.box(-1.69,.181,z+1.19,1.42,.085,2.35,p.zinc)
    f.box(-1.295,.243,z+1.15,.259,.097,.057,p.al)
    f.box(-1.687,.247,z+1.899,.824,.046,.503,p.shade[2])
    for k in range(4):
        f.box(-1.686,.274,z+1.708+k*.12,.807,.092,.027,p.zinc)
    for k in range(2):
        f.box(-1.674,.204,z+.092*k+.051,2.21,.849-.378*k,.099,p.wall[1])
    f.box(-1.667,.318,z+2.819,2.35,.933,.166,p.zinc)
    f.box(-1.667,.431,z+2.697,.844,.324,.144,p.luma[0])
    f.box(1.47,.123,z+2.106,2.726,.286,1.731,p.dark)
    for i in range(11):f.box(1.47,.283,z+1.346+.151*i,2.77,.23,.055,p.al)
    for j in (3.387,3.71):
        f.box(j,.341,z+1.943,.161,.244,3.967,p.rust)
        for i in range(4):f.box(j,.374,z+.421+i*.994,.235,.33,.09,p.zinc)
    light('12 / Access bulkhead',f.pt(-1.693,.582,z+2.531),f.pt(-1.63,.712,z),41.,(1.,.504,.231),.857,rect=.236)
    # Return plenum and ductwork behind the west fan.
    for i in range(3):
        x=-2.41+i*.312
        b.add((x,64.56,z+.39),(.147,7.51,.18),p.al)
        b.add((x,68.411,z+.695),(.152,.2,.789),p.zinc)
    for i in range(5):b.add((-2.168,61.05+i*1.57,z+.218),(1.188,.223,.35),p.dark)
    for i in range(2):
        y=60.69-i*.586
        b.add((-9.869,y,z+.329),(16.01,.47,.469),p.zinc)
        for k in range(9):b.add((-17.71+1.914*k,y,z+.351),(.086,.56,.551),p.al)
    # Multiple colours are reflected from behind the lip. The lamps remain in the frame.
    for j,(x,y) in enumerate(((4.3,76.9),(10.98,57.821),(-8.91,47.2))):
        b.add((x,y,z+1.13),(.078,.082,2.231),p.zinc)
        b.add((x,y,z+2.267),(.665,.266,.139),p.al)
        b.add((x,y,z+2.197),(.546,.242,.094),p.luma[j])
        lamp=light('12 / Steps by parapet %d'%j,(x,y-.221,z+2.104),None,[36.,7.,4.][j],[(1.,.615,.27),(.56,.76,1.),(1.,.75,.44)][j],.286,'POINT')
    b.bake('12 / East roof • service access',None,.017);q.bake('12 / Landing')
    for l in bpy.data.lights:
        if l.name.startswith('Rooftop / reflected sodium'):l.energy*=1.38
def groundlights(p):
    b=Blocks();r=random.Random(27738)
    for i,x in enumerate((-47,21,83,139,-148)):
        for j in range(19):
            y=89+31*j
            if r.random()<.22:continue
            z=GROUND+7.91
            b.add((x,y,z-3.54),(.15,.167,7.63),p.zinc)
            b.add((x,y,z+.347),(1.432,.607,.32),p.luma[0 if i!=1 else 2])
    b.bake('12 / Cross streets')
    for i,(x,y,z,energy,temp) in enumerate([
            (42.,168.,-82.,15907.,(1.,.451,.157)),(63.,252.,-98.,20560.,(1.,.467,.154)),
            (66.,391.,-83.,29120.,(.782,.84,1.)),(-83.,199.,-72.,8606.,(1.,.621,.36)),
            (-8.,131.,-52.,5130.,(1.,.598,.323)),(-23.,304.,-86.,6401.,(.56,.744,1.)),
            (189.,483.,-38.,17329.,(1.,.554,.239)),(-193.,575.,-73.,20070.,(1.,.531,.28)),
            (-37.,682.,-47.,81341.,(.379,.641,1.)),(93.,843.,-47.,37638.,(1.,.677,.446))]):
        o=light('12 / City spill %02d'%i,(x,y,z),None,energy,temp,14.7,'POINT')
        o.visible_glossy=False
def rebuild(a,s):
    film=a.film;view='ABC'.index(film)
    import exchange
    p=Palette()
    exchange.occupied(p)
    strip(s,p)
    root=collection('12  |  City • 街道与住宅')
    collection('12.1  |  Twin exchanges • 高层支点',root)
    counts=np.zeros(2,'i')
    boxes=[]
    def tower(name,x,y,z,w,d,k,det,seed,rot=0,top=False,omit=False,datum=-120.):
        det=min(det,1) if view==2 and not top else det
        counts[:]+=build(p,name,x,y,z,w,d,k,det,seed,rot,top,omit,view,datum)
        c=abs(cos(radians(rot)));h=abs(sin(radians(rot)))
        boxes.append((x,y,(w*c+d*h)*.5,(d*c+w*h)*.5))
    tower('Exchange West • A',-55.,780.,184.61,62.,62.,0,2 if view==0 else 1,301,0,True)
    tower('Exchange East • B',296.,859.,150.61,58.,58.,3,1,309,0,True)
    exchange.glasslines(p)
    collection('12.2  |  Wet balconies • 近楼',root)
    tower('12 / Roof in the foreground',-14.4,62.1,-37.67,51.3,30.4,0,1,1918,0,False,True)
    import utility
    deck(p)
    utility.deck(p)
    if not view:utility.traffic(s)
    for i,(x,y,z,w,d,k,rot,detail) in enumerate([
        (91.71,136.8,45.15,38.6,51.7,0,-3,3), (88.11,84.5,-28.61,31.3,38.1,3,1,2),
        (-75.,87.6,-18.68,47.9,44.1,1,-7,2),
        (-24.08,123.,-41.74,47.63,33.06,1,6,3),(11.21,166.2,-39.58,38.66,33.3,2,-7,3),
        (-61.,170.,-19.72,31.5,38.92,1,-8,2),(-26.82,170.2,-21.98,23.64,21.32,4,7,3),
        (-98.1,163.,-49.82,28.22,49.,2,-3,2),(-31.,218.,-27.64,32.,45.,3,4,1),
        (-123.,251.,-31.18,51.,56.,0,6,1),(-69.,281.,-20.8,42.,49.,2,-3,2),
        (10.,251.,-19.54,35.2,51.,1,5,2),(108.,241.,-16.74,53.7,55.,2,3,2),
        (164.,275.,28.14,42.,46.,3,-9,1),(6.,350.,-45.,51.,54.,1,1,1),
        (-124.,357.,-9.,56.,63.,4,3,1),(-192.,389.,39.,53.,58.,0,-6,1),
        (102.,345.,-9.6,48.,48.,2,-4,1),(-57.,390.,-4.,54.,55.,1,2,1),
        (158.,376.,43.,49.,58.,0,-4,1),(-138.,545.,23.,46.,58.,3,1,1),
        (145.,617.,28.,51.,49.,1,-5,1),(238.,664.,65.,43.,47.,0,2,1),
        (-236.,687.,58.,45.,62.,0,-5,1),(2.,604.,7.2,49.,52.,1,1,1),
        (-287.,562.,83.,41.,38.,0,-7,1),(-184.,794.,99.,37.,34.,3,3,1),
        (92.31,762.,-14.6,36.,58.,1,0,1),(399.,737.,74.,39.,37.,4,8,0)]):
        tower('12 / Meridian %02d'%i,x,y,z,w,d,k,min(1,detail) if view else detail,71+i*7,rot)
    groundlights(p)
    # Vary the middle skyline with narrow hotel setbacks along the avenue.
    for i,(x,y,z,w,d,k,rot) in enumerate([
        (107.,463.,26.,39.,42.,3,-7),(-265.,466.,22.,37.,44.,4,4),
        (-81.,516.,29.,31.,45.,1,4),(-212.,567.,34.,47.,45.,2,3),
        (243.,539.,53.,44.,35.,3,1),(-104.,691.,57.,31.,32.,3,7),
        (162.,812.,-36.,37.,49.,1,4),(214.,756.,94.,34.,38.,0,-8),
        (-355.,681.,62.,38.,42.,3,8),(-247.,789.,91.,31.,35.,4,-7)]):
        tower('12 / Canal %02d'%i,x,y,z,w,d,k,1 if view==0 else 0,597+i,rot,omit=i in (0,2,5,7,9))
        if i in (0,2,5,7,9):
            tower('12 / Crown annex %02d'%i,x+2.61,y+3.17,z+17.7+.877*i,w*.653,d*.718,3,0,719+i,rot,datum=z)
    if film=='B':
        collection('12.3  |  Local train • 轨旁',root)
        def railway(t,dist):return -640+18.*t+dist*(386.-18*t)/739.
        for j,(t,w,d) in enumerate([(3.008,22.74,14.74),(7.016,23.84,16.48)]):
            dist=38.+.5*d
            x=railway(t,dist);y=-23.+dist
            tower('12 / Crossing %d'%j,x,y,67.+j*17.3,w,d,0 if j==0 else 1,3,952+j,0)
            o=light('12 / Across the railway %d'%j,(x+4,y-26,-32),(x,y,-37),1568.,[(.47,.683,1.),(1.,.712,.459)][j],12.,rect=4.)
            o.visible_glossy=False
        for i,(t,dist,z,w,d) in enumerate([
          (.52,136.,-5.3,45.,31.),(2.61,195.,11.,32.,29.),(4.89,156.,4.8,33.,29.),
          (6.41,209.,31.,42.,35.),(8.998,162.5,5.14,54.,46.),(10.66,242.,14.,35.,36.),
          (12.48,143.,-40.,31.,29.),(14.65,194.,-38.24,42.,35.)]):
            x=railway(t,dist)+(26. if i==6 else 53. if i==7 else 0.)
            tower('12 / Rail offices %02d'%i,x,-23.+dist,z,w,d,i%3 if i>1 else 0,1,98+i,0)
    collection('12.4  |  Heights • 中景',root)
    r=random.Random(560)
    for j,y in enumerate([457.,539.,658.,768.,889.,995.,1109.,1222.,1307.]):
        dx=78 if j<5 else 88
        for i in range(-int((y*.65)/dx)-1,int((y*.65)/dx)+2):
            x=i*dx+r.uniform(-10.,10.)
            if i==1:x=max(111.,x)
            yy=y+r.uniform(-12.,12.)
            w=r.uniform(.381,.687)*dx;d=r.uniform(.431,.766)*dx
            if any(abs(x-xx)<a+w*.53+2.7 and abs(yy-h)<b+d*.53+2.8 for xx,h,a,b in boxes):continue
            if r.random()<.167:continue
            z=r.uniform(-44.,29.) if j<3 else r.uniform(-19.,73.)
            if j>2 and r.random()<.172:z+=r.uniform(19.,48.)
            # Leave clear air under the abdomen and the aft legs.
            if yy>820. and abs(x)<490.:z=min(z,r.uniform(-71.,-36.))
            elif yy>721 and abs(x)>286. and abs(x)<465.:z=min(z,r.uniform(-49.,-14.))
            if j==3 and i==0:z=-9.
            kind=r.choice([0,1,2,3,4]);rot=r.choice([0,0,-5,3,2])
            tower('12 / Hill %d %d'%(j,i),x,yy,z,w,d,kind,int((view!=2 and abs(x)<.54*yy and yy<868.) or abs(x)<.14*yy),5142+100*j+i,rot)
    if film=='C':
        import quays
        quays.rebuild(s,p,root,tower)
    stamp('New districts',len(boxes),'buildings • solids / glazing',counts)
    import twilight,arcade,penumbra
    collection('13  |  Foot of the tenements • 车道雨棚',root)
    if film=='A':arcade.street(p,film)
    twilight.apply(s,film)
    penumbra.sky(s,film)
    s['city_v2']='Rain on the observer deck, occupied rooms below and damp concrete in the middle distance.'
    s['constructed_towers']=len(boxes)
    s['architectural_solids']=int(counts[0])
    s['glazing_and_reveals']=int(counts[1])
