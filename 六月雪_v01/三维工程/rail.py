"""The False Eye. A real, 324 m dolly past two towers and the first bay of a through truss.
Meters, seconds. +X is the direction of travel. Interior lights are at their mirror distances.
"""
from base import *
from cinematography import curve
import city
ORIGIN=A([-640.,-23.,-88.])
SPEED=18.
markers=[(0.,'I • First gap'),(2.,'II • Reflected lights'),(4.,'III • The same mark'),(6.32,'IV • Facade'),
         (8.,'V • A vein'),(10.24,'VI • Following the vein'),(12.45,'VII • A turn'),(16.02,'VIII • Through truss')]
def point(t):return ORIGIN+A([SPEED*t,0,0])
def azxy(t,d):
    e=point(t)
    return e[0]+d*(-254.-e[0])/(716.-e[1])
def direct(cam):
    d=cam.data;d.dof.use_dof=True;d.dof.aperture_blades=9
    # Time, world-space aim, focal length, roll. Long-lens lateral parallax is left uncorrected.
    path=[(-1.,-282.,718.,615.,79.,-.018),(0.,-269.,717.,600.,83.,-.013),
      (.51,-253.,716.,584.,87.,-.009),(1.44,-246.,718.,584.,88.,-.004),(2.22,-242.,715.,592.,84.,.011),
      (3.48,-239.,712.,601.,82.,.015),(4.21,-251.,715.,590.,82.,.001),(4.95,-259.,713.,580.,85.,-.005),
      (5.92,-251.,708.,587.,87.,.004),(6.84,-238.,713.,592.,86.,.012),(7.46,-239.,719.,586.,84.,.009),
      (8.39,-246.,717.,587.,87.,-.008),(9.24,-257.,716.,592.,91.,-.012),(9.92,-244.,713.,579.,90.,-.006),
      (10.48,-186.,715.,542.,81.,-.002),(11.19,-87.,695.,499.,68.,.014),(11.73,-16.,667.,475.,62.,.022),
      (12.29,36.,656.,433.,59.,.018),(12.97,59.,654.,376.,61.,.008),(13.41,61.,654.,346.,66.,-.002),
      (14.47,63.,656.,319.,72.,-.011),(15.29,57.,658.,319.,74.,-.009),(15.93,51.,656.,328.,71.,.001),
      (16.62,11.,657.,373.,63.,.009),(17.13,-44.,651.,469.,60.,.016),(17.67,-137.,648.,565.,65.,.025),
      (18.24,-164.,647.,613.,66.,.023)]
    curves=[[(row[0],row[j]) for row in path] for j in range(1,6)]
    loc=[];pose=[];lens=[];focus=[];iris=[]
    for t in np.arange(-.375,18.337,1./48):
        p=point(t)
        def rumble(freq,phase):
            return .49*sin(freq*t+phase)+.32*cos(1.44*freq*t-.7*phase)+.16*cos(2.34*freq*t+phase)+.22*sin(4.13*freq*t-3.*phase)
        # Suspended carriage oscillation, then the much faster response to rail joints.
        jolt=0.
        for start in [2.141,2.287,5.46,5.607,6.99,7.136,11.791,11.937,14.333,14.479,16.049,16.195,17.61,17.756]:
            x=t-start
            if 0<=x<.52:jolt+=sin(48.*x)*exp(-x*13.2)
        x,y,z,mm,bank=[curve(q,t) for q in curves]
        p+=A([.008*rumble(1.27,.1),.035*rumble(1.98,2.7),.014*rumble(3.53,1.31)+.0038*rumble(21.916,0)+.023*jolt])
        dx,dy,dz=A([x,y,z])-p
        az=atan2(dx,dy)+.00413*rumble(3.29,.2)+.00082*rumble(23.61,1.)
        elev=atan2(dz,sqrt(dx*dx+dy*dy))+.00321*rumble(3.7,3.8)+.00056*rumble(20.05,3.231)+.00251*jolt
        bank+=.00457*rumble(3.66,.32)+.00068*rumble(28.745,1.91)+.0023*jolt
        e=(Matrix.Rotation(-az,3,'Z') @ Matrix.Rotation(pi/2+elev,3,'X') @ Matrix.Rotation(bank,3,'Z')).to_euler('XYZ')
        loc.append((t,p));pose.append((t,e))
        lens.append((t,mm));focus.append((t,888.+91*cos(t*.164)));iris.append((t,7.6+.58*sin(.9*t)))
    keys(cam,'location',loc);keys(cam,'rotation_euler',pose)
    keys(d,'lens',lens);keys(d.dof,'focus_distance',focus);keys(d.dof,'aperture_fstop',iris)
def blade_mat(name,color,strength):
    m,nt=mat('08 | '+name);nosample(m)
    g=new(nt,'BsdfTransparent',Color=(1,1,1)).outputs[0]
    e=emit(nt,color,strength)
    b=new(nt,'AddShader')
    put(b.inputs[0],g);put(b.inputs[1],e)
    m.diffuse_color=(*color,.083)
    return finish(m,b.outputs[0])
def interior(parent):
    collection('08.1 | The near pane · 侧窗和车顶倒影',parent)
    car=hub('R / electric train • 65 km/h',ORIGIN,None,.286)
    keys(car,'location',[(-1.,point(-1.)),(19.,point(19.))]);linear(car)
    seal=city.dark
    # The panel and its frame move rigidly with the vehicle. Specular images are constructed by the
    # plane-mirror method, preserving the tilt of each light and the separation between laminated plies.
    edge=Blocks()
    for z in [-.755,.777]:
        edge.add(ORIGIN+[.121,.334,z],(2.37,.092,.072),seal)
        edge.add(ORIGIN+[.121,.276,z+.014],(2.37,.032,.023),city.metal)
    for x in [-1.04,1.2]:
        edge.add(ORIGIN+[x,.363,0],(.131,.153,1.64),seal)
    edge.bake('Train / rubber and aluminium returns',car,.0071)
    faces=city.Strip()
    def panel(x,y,z,wide,deep,mat):
        v=A([[x-wide*.5,y-deep*.5,z],[x+wide*.5,y-deep*.5,z],[x+wide*.5,y+deep*.5,z],[x-wide*.5,y+deep*.5,z]])
        faces.patch(v+ORIGIN,mat)
    bar=blade_mat('Mirrored fluorescent tube',(.941,.876,.713),.0587)
    frost=blade_mat('Double glazing ghost',(.684,.922,1.),.0168)
    fixture=blade_mat('Opal diffuser',(.718,.842,.751),.0065)
    spill=blade_mat('Rail light spill',(.512,.726,.828),.0037)
    for x in [-.334,.542,1.418]:
        panel(x,.883,.955,.814,.099,fixture)
        panel(x,.877,.948,.781,.023,bar)
        panel(x+.003,.903,.9517,.778,.018,frost)
        panel(x,.846,.946,.785,.008,bar)
        panel(x,.85,.961,.814,.147,spill)
    panel(.39,1.664,.961,2.729,.028,fixture)
    panel(.39,1.695,.956,2.729,.016,frost)
    pane=faces.bake('Train / ceiling reflected in two plies')
    # The inverse is referenced at t=0, not at the current animation frame.
    pane.parent=car;pane.matrix_parent_inverse=Matrix.Translation(-V(ORIGIN))
    pane.visible_diffuse=False;pane.visible_shadow=False;pane.visible_glossy=False
    # Fine attached beads, only a few catch the lights. These are intentionally out of focus.
    sr=np.random.default_rng(9964)
    pale=blade_mat('Rain / city reflection',(.573,.769,.917),.065)
    glint=blade_mat('Rain / sodium residue',(1.,.773,.453),.083)
    lines=city.Strip()
    for i in range(179):
        x=sr.uniform(-.19,.517);z=sr.uniform(.035,.702)
        size=sr.lognormal(-7.15,.665)
        size=min(.0024,size)
        q=A([x,.349,z])
        lines.patch(ORIGIN+q+A([[-size,0,0],[0,0,-size*.49],[size,0,0],[.173*size,0,size*.813]]),pale if i%6 else glint)
        if i%11==0:
            length=sr.uniform(.013,.068)
            a=.154*size
            lines.patch(ORIGIN+q+A([[-a,0,0],[a,0,0],[a+.002,0,length],[-a+.002,0,length]]),fixture)
    glass=lines.bake('Train / rain on side window')
    glass.parent=car;glass.matrix_parent_inverse=Matrix.Translation(-V(ORIGIN))
    glass.visible_diffuse=False;glass.visible_shadow=False;glass.visible_glossy=False
def streets(root):
    collection('08.2 | Adjacent towers • 近墙和楼缝',root)
    random.seed(899421)
    b=Blocks();boards=city.Strip()
    # The load-bearing facades of two buildings pass across the view. The camera does not turn away.
    for j,(t,width,dep) in enumerate([(3.008,22.74,14.74),(7.016,23.84,16.48)]):
        dist=38.+.5*dep
        x=azxy(t,dist);y=ORIGIN[1]+dist
        height=67.+j*17.3
        city.building(boards,b,x,y,height,width,dep,1 if j==1 else 0,2,False,2+j)
        front=y-dep*.5-.25
        for i in range(8):
            z=-71.+i*8.891
            b.add((x,front,z),(width+.12,.631,.44),city.oxide)
            b.add((x,front-.33,z-.26),(width+.24,.33,.17),city.metal)
        for dx in [-.458,.462,-.36,.414]:
            b.add((x+width*dx,front-.42,-32),(.257,.182,132),city.rib)
        for zz in [-65.,-37.,-18.]:
            b.add((x-.246*width,front-.51,zz),(width*.17,.45,.377),city.dark)
            for u in [-1,0,1]:
                b.add((x-.246*width+u*1.12,front-.286,zz+1.92),(.946,.133,.13),city.lights[2 if j==0 else 0])
    for i,(t,dist,z,width,dep,style) in enumerate([
       (.52,136.,-5.3,45.,31.,1),(2.61,195.,11.,32.,29.,4),(4.89,156.,4.8,33.,29.,0),
       (6.41,209.,31.,42.,35.,3),(8.998,180.,5.14,54.,46.,5),(10.66,242.,14.,35.,36.,1),
       (12.48,143.,-40.,31.,29.,2),(14.65,194.,-38.24,42.,35.,4)]):
        x=azxy(t,dist);y=ORIGIN[1]+dist
        if i==6:x+=26.
        if i==7:x+=53.
        city.building(boards,b,x,y,z,width,dep,i%2 if i>1 else 0,2,False,style)
        if i in [0,2,4,5,6,7]:
            for xx in [-.41,.39]:
                y0=y-.47*dep
                b.add((x+width*xx,y0,z+1.51),(.187,.19,3.07),city.oxide)
                b.add((x+width*xx,y0,z+3.13),(.395,.401,.37),city.blink[(i+1)%7])
                b.add((x+width*xx,y0,z+3.43),(.11,.11,.336),city.oxide)
            for z0 in (0,.693,1.1):b.add((x,y-dep*.5,z+z0),(width+.47,.241,.094),city.metal)
            for xx in np.arange(-.49,.5,.063):b.add((x+width*xx,y-dep*.5,z+.577),(.068,.087,1.13),city.rib)
        if i in [0,3,4]:
            city.dress(b,x,y,z,width,dep,217+i)
    boards.bake('R / curtain walls');b.bake('R / spandrels, offices and beacons')
    lamp=light('R / street sodium return',(-548.,-27.,-98.),(-554.,32.,-43.),7515.,(1.,.534,.258),13.,rect=3.)
    lamp.visible_glossy=False
    lamp=light('R / southbound cool spill',(-449.,-2.,-102.),(-494.,32.,-41.),7104.,(.36,.688,1.),12.4,rect=4.5)
    lamp.visible_glossy=False

def bridge(root):
    collection('08.3 | Steel through-truss • 钢梁',root)
    c=city
    sat=c.weather('Through girder • wet green paint',(.057,.097,.108),True)
    zinc=c.weather('Through girder • zinc fillet',(.152,.178,.189),True)
    b=Blocks()
    fluoresc=[city.streetlight('R / inspection strip',c,k) for c,k in [((.961,.832,.651),.39),((.59,.778,.981),.452)]]
    def box_at(nm,u,v,width,depth,mat):
        u,v=V(u),V(v);dv=v-u
        if dv.length<.001:return
        o=block(nm,(0,0,0),(width,depth,dv.length),mat,.0078)
        o.location=(v+u)*.5;o.rotation_euler=dv.to_track_quat('Z','Y').to_euler()
        return o
    # Last half-bay of a sound screen at the beginning of the shot.
    end=point(.0)[0]+1.351
    b.add((end-5.,ORIGIN[1]+3.79,-85.3),(10.,.268,10.5),sat)
    b.add((end+.079,ORIGIN[1]+3.796,-85.3),(.169,.352,10.7),zinc)
    for h in np.arange(-89.,-80.,.42):
        b.add((end-5.,ORIGIN[1]+3.59,h),(10.12,.12,.052),c.rib)
    d=4.87;y=ORIGIN[1]+d
    first=point(16.185)[0]+2.26
    upper=-82.1
    for j in range(6):
        x=first+j*8.669
        b.add((x,y,-86.61),(.623,.592,10.91),sat)
        b.add((x,y-.303,-86.61),(.778,.098,10.99),c.oxide)
        b.add((x+.378,y-.324,-86.61),(.023,.188,10.81),zinc)
        for h in [-87.95,-85.21,-83.15]:
            b.add((x,y-.397,h),(.791,.074,.698),sat)
            for i in range(3):
                for dx in [-.267,.267]:
                    b.add((x+dx,y-.458,h+.201*(i-1)),(.068,.045,.068),zinc)
        box_at('R / folded diagonal', (x-.102,y+.109,-89.3),(x+5.614,y+.109,upper),.634,.352,sat)
        box_at('R / edge flange', (x+.161,y-.107,-89.3),(x+5.877,y-.107,upper),.12,.324,c.oxide)
        box_at('R / counterbrace', (x+5.613,y+.251,upper),(x+8.721,y+.251,-89.3),.236,.394,c.oxide)
        b.add((x+.59,y-4.5,upper),(.789,10.,.361),c.metal)
        b.add((x-1.26,y-.24,upper-.32),(1.68,.21,.186),c.oxide)
        b.add((x-1.26,y-.24,upper-.416),(1.436,.22,.063),fluoresc[j%2])
    b.add((first+24.,y,upper+.05),(48.8,1.,.807),sat)
    b.add((first+24.,y-.71,upper-.55),(48.8,.23,.161),zinc)
    b.add((first+24.,y-.49,-88.49),(48.7,.536,.224),c.rib)
    # A concrete pier just beyond the last opening closes the view.
    b.add((point(18.)[0]+2.04,y-.578,-86.),(6.47,1.214,12.786),c.oxide)
    b.bake('R / truss, walkway, lights and bolts',bevel=.0033)
    t=light('R / exit practical',(first+10.,y-8.21,-88.8),(first+23.,y,-84.1),168.,(.34,.712,.921),1.6,rect=.35)
    t.visible_glossy=False
def build(par,mammoth):
    root=collection('08 | Viaduct • 高架线')
    streets(root);bridge(root);interior(root)
    collection('08.4 | Along the vein • 掠过翅脉的月光',root)
    # A long oblique reflection from the wing flexes into view between buildings.
    a=light('R / vein grazing key',(-122.,422.,584.),(-249.,711.,595.),111740.,(.77,.879,1.),118,rect=18)
    keys(a.data,'energy',[(0.,6910.),(7.5,6460.),(8.62,52800.),(9.623,174830.),(10.44,108040.),(11.65,21000.),(13.3,4720.)])
    a.visible_glossy=False
    a=light('R / window reflection in ommatidia',(-282.,128.,262.),(70.,621.,325.),73610.,(1.,.734,.424),133,rect=14)
    a.data.diffuse_factor=.08
    a=light('R / opening in clouds',(-264.,243.,439.),(75.,622.,328.),71620.,(.656,.897,1.),76,rect=9.1)
    a.data.diffuse_factor=.1
    # Sparse horizon scales far beyond the window.
    import veil
    veil.pigments();veil.corridor()
    stamp('Viaduct and truss')
