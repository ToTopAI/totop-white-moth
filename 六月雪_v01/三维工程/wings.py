"""Four broad, pleated, deformable wings with a secondary wave through the fringe."""
from base import *
from lepidoptera import CHEST

def scales():
    ma,nt=mat('03 | aragonite • nacre, ridges and bronze ocellus')
    coords=new(nt,'TexCoord');p=coords.outputs['Object']
    uv=coords.outputs['UV'];split=new(nt,'SeparateXYZ',Vector=uv)
    # Diffuse field sampled over the pearly region. Ocellus lives in its own patch on each forewing.
    g=vecn(nt,'MULTIPLY',uv,(.659,.978,1))
    field=new(nt,'SeparateXYZ',Vector=g)
    b=mathn(nt,'PINGPONG',field.outputs['Y'],.242)
    raw=tex(nt,'Ivory.png',new(nt,'CombineXYZ',X=field.outputs['X'],Y=add(nt,.022,b)).outputs[0],'MIRROR')
    center=tex(nt,'Ivory.png',uv)
    d=vecn(nt,'DISTANCE',uv,(.52,.514,0))
    f=remap(nt,d,.35,.478,1,0)
    pigment=mix(nt,f,raw,center)
    copper=ramp(nt,pigment,[(0.,(.011,.008,.006)),(.064,(.129,.069,.029)),(.174,(.409,.217,.076)),(.35,(.692,.483,.319)),(.728,(.888,.833,.733)),(1.,(.978,.965,.919))])
    pigment=mix(nt,mul(nt,f,.506),pigment,copper)
    if episode()=='B':
        # A close look across the scales. The metallic halo has a broken, feathered edge.
        n=noise(nt,p,.176,3,.59,.41)
        edge=add(nt,d,add(nt,mul(nt,sub(nt,n,.5),.124),mul(nt,sub(nt,pigment,.21),.038)))
        bands=ramp(nt,edge,[(0,(.009,.006,.005)),(.092,(.012,.009,.007)),(.139,(.021,.014,.011)),
                              (.156,(.114,.049,.017)),(.169,(.688,.361,.152)),(.193,(.329,.157,.054)),
                              (.212,(.169,.08,.027)),(.229,(.47,.294,.156)),(.279,(.866,.764,.629))])
        tint=remap(nt,edge,.175,.294,.899,.02)
        pigment=mix(nt,tint,pigment,bands)
        # A jagged pale half-moon in the marginal scales. It moves with the folded membrane.
        half=vecn(nt,'DISTANCE',uv,(.572,.544,0))
        field=add(nt,half,mul(nt,sub(nt,n,.5),.04))
        gl=mul(nt,remap(nt,field,.068,.089,1.,.0),remap(nt,field,.048,.071))
        edgeLit=mul(nt,gl,remap(nt,split.outputs['Y'],.515,.612,.0,.346))
        pigment=mix(nt,edgeLit,pigment,(.97,.862,.637))
    cloud=noise(nt,p,.012,5,.59,.7)
    macro=noise(nt,p,.06,4,.62,.58)
    fleck=noise(nt,p,.66,2,.58)
    torn=remap(nt,add(nt,mul(nt,cloud,.59),mul(nt,macro,.43)),.328,.715,.0,.73)
    col=mix(nt,torn,pigment,(.41,.46,.51),'MULTIPLY')
    g=mix(nt,.183,col,(.85,.90,.99),'SCREEN')
    col=mix(nt,remap(nt,pigment,.19,.58,0,.85),col,g)
    if episode()=='C':
        # Variable transmitted light under the moving gaps in the high cloud deck.
        pos=new(nt,'NewGeometry').outputs['Position']
        drift=new(nt,'CombineXYZ')
        keys(drift.inputs['X'],'default_value',[(-1.,8.91),(25.,-222.75)])
        gust=vecn(nt,'ADD',pos,drift.outputs[0])
        deck=vecn(nt,'MULTIPLY',gust,(1.,.73,1.53))
        cloudlet=noise(nt,deck,.00213,4,.53,.371)
        scatter=remap(nt,cloudlet,.31,.694,.519,1.25)
        col=vecn(nt,'MULTIPLY',col,scatter)
    coat=remap(nt,fleck,.538,.703,.023,.44)
    bump0=bump(nt,macro,.17,1.46)
    bump1=bump(nt,pigment,.26,1.17,bump0)
    base=pri(nt,col,remap(nt,cloud,.19,.73,.345,.59),.045,Normal=bump1,Coat_Weight=coat,Coat_Roughness=.29,Sheen_Weight=.122)
    tr=new(nt,'BsdfTranslucent',Color=col,Normal=bump1).outputs[0]
    soft=remap(nt,cloud,.276,.677,.096,.472)
    ma.diffuse_color=(.787,.713,.586,1)
    return finish(ma,blend(nt,soft,base,tr))
def vein_close():
    ma,nt=mat('03 | Translucent rib • oblique reflection')
    uv=new(nt,'TexCoord').outputs['UV']
    q=tex(nt,'Ivory.png',uv)
    d=vecn(nt,'DISTANCE',uv,(.52,.514,0))
    n=noise(nt,uv,49.,3,.6,.4)
    base=mix(nt,remap(nt,d,.095,.275),(.013,.008,.006),q)
    angle=new(nt,'Value').outputs[0]
    keys(angle,'default_value',[(0,.017),(7.927,.016),(8.384,.061),(9.31,.43),(9.67,.596),(10.02,.481),(10.96,.284),(12.38,.081),(14.55,.037)])
    polish=remap(nt,n,.16,.86,.65,1.24)
    col=mix(nt,mul(nt,angle,polish),base,(.642,.463,.242))
    shine=pri(nt,col,.392,.15,Normal=bump(nt,n,.156,.702),Coat_Weight=.211,Coat_Roughness=.327)
    # The transparent cuticle blends with its own scales in flat incident light.
    # Only the crosslight on the flexed wing picks out the raised central ridge.
    clear=new(nt,'BsdfTransparent',Color=(1.,1.,1.)).outputs[0]
    catch=new(nt,'Value').outputs[0]
    keys(catch,'default_value',[(0.,.0),(7.93,.0),(8.42,.076),(9.29,.82),(9.64,1.),(10.58,.95),(11.76,.35),(13.9,.11)])
    return finish(ma,blend(nt,catch,clear,shine))
def through(nodes,u):
    q=A(nodes,float)
    s=np.clip(u,0,.9999999)*(len(q)-1)
    i=s.astype(np.int32)
    a,b,c,d=[q[np.clip(i+j,0,len(q)-1)] for j in [-1,0,1,2]]
    t=(s-i)[:,None]
    return b+.5*((-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t)

# Leading and trailing edge control points in meters. The tip is deliberately swept fore/aft.
PROFILES={
'LF':([
[-11,739,436],[-134,717,647],[-322,691,874],[-539,670,1048],[-809,663,1123],[-975,707,1134],[-1060,791,1047]],[
[-41,800,350],[-167,815,319],[-334,757,341],[-576,714,359],[-835,720,379],[-1020,758,668],[-1060,791,1046]]),
'RF':([
[79,810,432],[227,856,553],[412,913,714],[671,962,908],[913,1001,989],[1112,1096,964],[1195,1189,871]],[
[58,841,353],[226,909,345],[421,1004,330],[656,1046,292],[862,1062,351],[1106,1101,600],[1195,1189,870]]),
'LH':([
[-5,842,431],[-171,833,493],[-369,815,540],[-608,811,575],[-832,920,555],[-942,1127,485]],[
[-19,885,285],[-165,888,195],[-296,872,213],[-532,850,289],[-753,951,227],[-942,1127,484]]),
'RH':([
[67,917,390],[221,940,470],[427,1062,551],[595,1212,539],[807,1353,489],[878,1490,347]],[
[22,917,281],[200,1041,233],[367,1090,213],[591,1227,191],[750,1336,146],[878,1490,346]])}
def surface(n,u,v):
    front=n[1]=='F';left=n[0]=='L'
    up=through(PROFILES[n][0],u);low=through(PROFILES[n][1],u)
    cv=v+.132*np.sin(v*pi)*np.sin(u*4.78+v*.22)
    xyz=low+(up-low)*cv[:,None]
    # fan of deep pleats with thin raised veins and imperfect natural asymmetry
    k=6.42 if front else 6.12
    phase=tau*(k*v+.23*np.sin(v*tau)+.18*np.sin(11*v+u*5)+.46*u+.09*np.sin(u*8.2+v*5.7))
    shape=(np.sin(pi*u).clip(0)**.48)*(.77+.23*np.sin(pi*v))
    groove=(.5+.5*np.cos(phase))**9
    ripple=10.8*np.cos(phase)+2.2*np.cos(2.35*phase)+.88*np.cos(phase*4.1+u*23)
    if episode()=='C':
        ripple*=.509+.307*np.cos(v*9.+u*7.)
        ripple+=4.6*np.cos(phase*.53+u*14.+v*3.7)+2.28*np.sin(v*61.+u*24.)
    xyz[:,1]+=shape*(ripple-3.8*groove-41*np.sin(pi*v)-14*np.cos(pi*u+v*5.1))
    xyz[:,1]+=1.22*shape*np.sin(83*v+44*u)*np.sin(v*29-41*u)
    xyz[:,0]+=(-1 if left else 1)*shape*(4.9*np.cos(phase)+6.4*np.sin(v*8.7+u*6))
    xyz[:,2]+=shape*(6.1*np.cos(phase+.57)+5*np.sin(v*18.1+u*7.87))
    xyz[:,2]-=np.exp(-v*22)*(16+11*np.sin(u*83)+6*np.cos(u*147)+1.9*np.sin(u*433))*shape
    xyz[:,2]+=np.exp((v-1)*30)*shape*(3.2*np.sin(u*72)+2.8*np.cos(u*152)+1.2*np.cos(u*368))
    if episode()=='C':
        # Creased and scalloped margins on the outer third. The near-camera patch stays intact.
        k=np.clip((u-.345)/.415,0.,1.)
        scale=np.sin(u*42.-1.41)**2
        zed=(4.8*np.sin(u*212.6)+4.*np.cos(397.*u)+19.*scale+5.61*np.sin(117.*u))
        xyz[:,2]-=k*np.exp(-v*17.)*zed*(1. if front else 1.57)
        xyz[:,2]+=k*shape*9.1*np.sin(7.*u+5.*v+1.97)*np.sin(v*tau*5.3)
        xyz[:,1]+=k*shape*(61.*np.cos(4.5*u-3.8*v)+27.*np.sin(7.*u+1.59*v))
        if front:
            xyz[:,2]+=k*shape*68.*np.sin(8.*u-3.*v)
            xyz[:,0]+=(1 if left else -1)*k*shape*31.*np.cos(5.3*u+v*5.8)
    if not front:xyz[:,1]+=32+60*shape
    if episode()=='C':
        # Curved inner margin above the three pairs of limbs. The overlapping root and
        # trailing silk share the same displacement so the fringe remains attached.
        if not front:
            xyz[:,2]+=(164. if left else 102.)*np.exp(-1.81*v)*np.exp(-((u-.151)/.245)**2)
        else:
            xyz[:,2]+=(35. if left else 16.)*np.exp(-3.87*v)*np.exp(-((u-.181)/.162)**2)
    return xyz
def wing(n,mat,rib,fil,parent):
    front=n[1]=='F';left=n[0]=='L';side=-1 if left else 1
    nm={'LF':'W • forewing','LH':'W • hindwing','RF':'E • forewing','RH':'E • hindwing'}[n]
    root=A(PROFILES[n][0][0],float)
    h=hub(nm+' / pivot',root,parent,9)
    nu=332 if front else 251;nv=295 if front else 216
    us,vs=np.meshgrid(np.linspace(.0001,.99995,nu),np.linspace(0,1,nv),indexing='ij')
    u=us.ravel();v=vs.ravel()
    shell=surface(n,u,v)
    coords=[shell];qs=[grid(nu,nv,False,left)]
    offsets=[len(shell)];mi=[np.zeros(len(qs[0]),np.int32)]
    # Thin sculpted setae overlapping at the costa, leading edge and skirt.
    count=19110 if front else 10240
    ru=U(.006,.991,count)
    part=U(0,1,count)
    rv=np.where(part<.52,1.-np.power(U(0,1,count),2.74)*.09,
       np.where(part<.79,np.power(U(0,1,count),1.8)*.19,U(.07,.93,count)))
    g=surface(n,ru,rv)
    d=unit(surface(n,ru+.002,rv)-g)
    b=unit(surface(n,ru,rv+.002)-g)
    outward=unit(np.cross(d,b)*side)
    strand=unit(d*.89+b*np.where(part<.5,.45,np.where(part<.79,-.84,-.13))[:,None]+N(0,.125,(count,3)))
    perp=unit(np.cross(strand,outward))
    length=U(4.1,21.1,(count,1))*(1.1-.44*ru[:,None])
    radius=U(.24,1.76,(count,1))
    tip=g+strand*length
    mid=g+strand*length*.41+outward*radius*1.73
    c=np.stack([g-perp*radius*.51-outward*.88,g+perp*radius*.51-outward*.88,mid-perp*radius,mid+perp*radius,
      tip-perp*radius*.064+outward*radius*1.22,tip+perp*radius*.064+outward*radius*1.22],1)
    ff=A([[0,2,3,1],[2,4,5,3]])[None,:,:]+np.arange(count)[:,None,None]*6+sum(offsets)
    coords.append(c.reshape(-1,3));offsets.append(count*6);qs.append(ff.reshape(-1,4));mi.append(np.repeat(np.where((part<.79)&(U(0,1,len(part))<.72),2,0),2))
    # Raised wingtubes, grown from tegula to margin.
    for j in range(1,8):
        t=np.linspace(.015,.925-.069*sin(j*.91),146)
        s=j/8.
        q=s+.035*np.sin(4.1*t+2*s)+.014*np.sin(11*t+12*s)
        detail=episode()=='B' and n=='LF' and j==3
        if detail:
            q+=.0405*np.exp(-((t-.26)/.137)**2)
        p=surface(n,t,q)
        p[:,1]-=1.67 if detail else .8
        rads=(1-t)**.45*(2.81 if detail else 1.26)+.12
        segs=12 if detail else 6
        vv,ff=tubegeo(p,rads,segs,1,.746 if detail else .68)
        coords.append(vv.reshape(-1,3));qs.append(ff+sum(offsets));offsets.append(len(vv)*segs)
        mi.append(np.full(len(ff),int(detail),np.int32))
    p=np.vstack(coords);f=np.vstack(qs)
    # Real spatial coordinates. Eyespot diameters 153m and 132m.
    cx,cz=(-254,593) if left else (382,516)
    dx=side*(p[:,0]-cx);dz=p[:,2]-cz
    x=.52+(.902*dx+.43*dz)/(315 if left else 278)
    y=.514+(.902*dz-.43*dx)/(369 if left else 312)
    if n=='LF' and episode()=='B':
        # A flattened ellipsoidal patch following the local material frame of this pleat.
        px,py,pz=p[:,0]-cx,p[:,1]-718.82,p[:,2]-cz
        across=-px*.927+py*.374
        up=-.236*px-.588*py+.774*pz
        m=np.exp(-(((px/145.)**2+(pz/152.)**2)**2))
        x+=m*(.52+(.902*across+.43*up)/313.-x)
        y+=m*(.514+(.902*up-.43*across)/324.-y)
    uv=np.column_stack((x,y+(0 if front else 4.5)))
    ob=mesh(nm+' / down & membrane',p,f,[mat,rib,fil],np.concatenate(mi),h,True,uv)
    if episode()=='C':
        import liftoff
        liftoff.flight_wing(n,p,ob,h,root)
        return
    u=np.clip(abs((p[:,0]-root[0]))/(1030 if left else 1110),0,1.2)
    down=np.clip((root[2]+u*578-p[:,2])/420,0,1.2)
    # One travelling impulse, successive zones lag. Deformations apply to the shag and membrane together.
    def wave(t,i):
        tm=t-i*.46-(0 if left else .4)-(0 if front else .13)
        amount=(1.12 if left else .39)
        return (amount*(pulse(19.28,20.37,21.41,tm)-.69*pulse(20.57,21.57,23.41,tm)+.13*pulse(22.,23.53,25.83,tm))+.12*sin(tm*1.16+i*.24+side))
    for i in range(3):
        w=(np.clip(1.-abs(u*2.-i),0,1))*np.power(u,.78)
        delta_xyz=np.stack((side*19*down-4,-61-21*down,(176+57*down) if front else (172+49*down)),1)
        deformed=p+delta_xyz*w[:,None]
        delta(ob,'Gust %d • delay %dms'%(i+1,i*460),deformed,[(t,wave(t,i))for t in np.arange(-.5,24.6,.2)])
    if episode()=='B' and n=='LF':
        # Forewing rolls towards a gap in the clouds, revealing the tubular crossvein.
        rad2=((p[:,0]+231.)/247.)**2+((p[:,2]-609.)/214.)**2
        mask=np.exp(-rad2*.86)
        twist=mask*(p[:,2]-579.)*.32
        move=np.stack((.74*mask,-twist-18.6*mask,-9.1*mask+.21*twist),1)
        delta(ob,'Flex / wing vein',p+move,[(t,pulse(7.5,9.71,12.83,t)) for t in np.arange(-.25,18.36,.125)])
    def control(t):
        dt=(t+(.52 if not front else 0))
        a=.019*sin(.71*dt+side)+.008*cos(1.1*dt+side)+.014*pulse(19,20.4,21.8,dt)
        return (radians(1.46)*sin(dt*.86),-side*a,side*(.023*sin(.53*dt-.2)+.021*pulse(20.06,21.13,22.98,dt)))
    track(h,'rotation_euler',control)
    track(h,'location',lambda t:root+[2.18*sin(.85*t-.31),2.5*sin(.62*t),4.1*sin(.77*t-.35)+1.5*sin(1.26*t)+4*pulse(19.3,20.8,22.4,t)])
def create(root,parent):
    collection('02.4   |  four wings • 翅膜与眼斑',root)
    m=scales();rib=basic('03 | vein',(.68,.597,.492),.48,.043)
    fil=basic('03 | costa fringe',(.762,.715,.619),.54,.042,Sheen_Weight=.21)
    if episode()=='B':rib=vein_close()
    for nm in PROFILES:wing(nm,m,rib,fil,parent)
