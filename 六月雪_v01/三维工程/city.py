"""Night city, scale cues, lane lights and mechanical crown.
Facade patches are fitted to individual bays. All streets, towers and roofs are three-dimensional.
"""
from base import *
from random import choice as pick,uniform as un,randint as ri,random as rr
from tarsi import settle
ground=-120.
west=(-55.,780.,192.,62.,62.)
east=(296.,859.,158.,58.,58.)
class Strip:
    def __init__(self):
        self.pts=[];self.mats=[];self.uv=[]
    def patch(self,v,mat,st=((0,0),(1,0),(1,1),(0,1))):
        self.pts.append(v);self.uv.append(st);self.mats.append(mat)
    def bake(self,nm):
        if not self.mats:return
        mats=list(dict.fromkeys(self.mats));idx={m:i for i,m in enumerate(mats)}
        return mesh(nm,A(self.pts),np.arange(len(self.pts)*4).reshape(-1,4),mats,[idx[m] for m in self.mats],uv=self.uv)
def aerial(ma,nt,surface,dist=1.):
    # An extinction term on every architectural material, including windows and street lamps.
    nosample(ma)
    p=new(nt,'NewGeometry').outputs['Position']
    z=new(nt,'SeparateXYZ',Vector=p).outputs['Z']
    d=vecn(nt,'LENGTH',p)
    if episode()=='B':
        d=new(nt,'CameraData').outputs['View Distance']
    elif episode()=='C':
        d=mul(nt,new(nt,'CameraData').outputs['View Distance'],.41)
    k=remap(nt,z,-90,259,-1./1811,-1./2821)
    tr=mathn(nt,'EXPONENT',mul(nt,mul(nt,k,d),dist))
    color=mix(nt,remap(nt,z,-119,165),(.039,.051,.063),(.029,.05,.077))
    return finish(ma,blend(nt,tr,emit(nt,color),surface))
def facade(kind,style):
    modern=kind==0
    ma,nt=mat('04 | '+('Curtain glass' if modern else 'Fluted concrete')+' %02d'%style)
    texel=tex(nt,'curtainglass.png' if modern else 'housing.png',ext='REPEAT')
    metal=[.45,.36,.48,.4,.19,.14][style] if modern else .15
    p=new(nt,'NewGeometry').outputs['Position']
    n=noise(nt,p,.055,4)
    b=mix(nt,[.21,.33,.47,.22,.38,.24][style],texel,[(.28,.47,.5),(.19,.27,.316),(.167,.194,.209),(.48,.36,.28),(.17,.36,.39),(.36,.34,.29)][style],'MULTIPLY')
    night=remap(nt,texel,.036,.183,.29,[4.3,3.2,2.54,3.5,2.81,2.29][style] if modern else [1.64,2.16,1.35,2.,1.31,1.45][style])
    low=noise(nt,p,.027,2,.54,.35)
    multiplier=mul(nt,remap(nt,low,.34,.654,.33,1.18),remap(nt,n,.186,.770,.48,1.55))
    emiss=mul(nt,night,multiplier)
    if episode()=='C':emiss=mul(nt,emiss,2.53)
    r=remap(nt,n,.24,.82,.16,.4) if modern else remap(nt,n,.24,.82,.29,.61)
    nor=bump(nt,texel,.25,.028,bump(nt,n,.16,.24))
    material=pri(nt,b,r,metal,Normal=nor,Emission_Color=b,Emission_Strength=emiss,Specular_IOR_Level=.233)
    ma.diffuse_color=(.039,.082,.135,1) if modern else (.085,.078,.084,1)
    return aerial(ma,nt,material)
def simple(nm,col,r=.38,m=.5,light=0):
    ma,nt=mat('04 | '+nm);ma.diffuse_color=(*col,1)
    return aerial(ma,nt,pri(nt,col,r,m,Specular_IOR_Level=.31,Emission_Color=col,Emission_Strength=light))
def streetlight(nm,col,power):
    ma,nt=mat('04 | '+nm);ma.diffuse_color=(*col,1)
    if episode()=='C' and ('Office lamp' in nm or nm in ('Sodium','Tail lamps','Xenon')):power*=2.056
    return aerial(ma,nt,emit(nt,col,power))
def beacon(name,ph,intensity=1):
    ma,nt=mat('04 | '+name)
    driver=new(nt,'Value').outputs[0]
    if ph is None:
        # One conspicuous red flash just before the first hook eclipses it.
        curve=[(-.5,.18),(5.46,.1),(5.54,1),(5.82,1),(5.98,.125),(6.54,.125),(6.66,1),(7.59,1),(7.81,.084),(8.61,.084),(8.73,1),(9.09,1),(9.29,.12)]
        for i in range(9):curve.extend([(10.38+1.82*i,.12),(10.5+1.82*i,1),(10.77+1.82*i,.93),(10.9+1.82*i,.12)])
    else:
        curve=[]
        for i in range(-2,19):
            t=ph+1.79*i
            curve.extend([(t,.127),(t+.117,1),(t+.48,.96),(t+.644,.127)])
    keys(driver,'default_value',[(t,54.*v*intensity) for t,v in curve])
    return aerial(ma,nt,emit(nt,(1.,.0045,.0024),driver))
def weather(name,base,reflective=False):
    ma,nt=mat('04 | '+name)
    p=new(nt,'NewGeometry').outputs['Position']
    u=noise(nt,p,.46,5,.606,.739)
    v=noise(nt,p,6.7,3,.592,.34)
    wet=remap(nt,u,.37,.61)
    r=mix(nt,wet,(.315,.315,.315),(.124,.124,.124)) if reflective else remap(nt,u,.2,.69,.39,.64)
    n=bump(nt,v,.22,.023,bump(nt,u,.063,.065))
    c=mix(nt,remap(nt,u,.17,.78),base,tuple(i*.27 for i in base))
    return aerial(ma,nt,pri(nt,c,r,.37 if reflective else .12,Normal=n,Coat_Weight=.23 if reflective else .035,Coat_Roughness=.115))
def paint():
    global metal,oxide,rib,con,dark,glassmat,sills,white,red,amber,lights,blink,flash,deck,asphalt,painted,roofm,stone
    metal=simple('Stainless alloy',(.155,.191,.21),.247,.796)
    oxide=simple('Blue zinc',(.051,.068,.084),.37,.639)
    rib=simple('Mullions',(.117,.145,.174),.295,.65)
    con=simple('Concrete',(.117,.123,.129),.616,.1)
    dark=simple('Vent interior',(.016,.021,.027),.58,.36)
    sills=[metal,oxide,rib,con,dark]
    glassmat=[[facade(j,i) for i in range(6)] for j in range(2)]
    white=streetlight('Xenon',(.691,.82,1),23.9)
    red=streetlight('Tail lamps',(1,.046,.023),11.7)
    amber=streetlight('Sodium',(1,.492,.197),6.1)
    lights=[streetlight('Office lamp '+str(i),color,k) for i,(color,k) in enumerate([
      ((1,.58,.235),1.87),((1,.691,.34),1.3),((1,.82,.66),1.41),((.55,.777,1),1.53),((1,.583,.269),.71),((.64,.789,.889),.54),((.994,.532,.24),.45)])]
    blink=[beacon('AI beacon %02d'%i,i*.271,.32+rr()*.25) for i in range(7)]
    flash=beacon('West tower / obstruction beacon',None,1.6)
    roofm=weather('membrane',(.087,.093,.105),True);stone=weather('poured terrazzo',(.172,.18,.213))
    deck=weather('Wet roof',(.039,.042,.051),True)
    asphalt=weather('Wet asphalt',(.04,.04,.044),True);painted=simple('Lane markings',(.28,.25,.209),.36,.28,.085)
def rect(b,x,y,z,w,d,h,m):b.add((x,y,z),(w,d,h),m)
def sided(b,o,perp,x,y,z,w,d,h,m):
    a,c=o
    if perp:rect(b,a+y,c+x,z,d,w,h,m)
    else:rect(b,a+x,c+y,z,w,d,h,m)
def patchfacade(boards,origin,extent,height,zbase,perp,out,kind,style,dist,detail,boxes,var):
    face=glassmat[kind][style]
    x,y=origin
    modern=kind==0
    X,Y=(28,14) if modern else (11,11)
    module=var[0];story=var[1]
    cols=max(2,round(extent/module));rows=max(1,round(height/story))
    dw=extent/cols;dh=height/rows
    # Real panels, with UV coordinates chosen on complete mullion grids.
    def pos(xx,yy,zz):
        if perp:return (x+yy,y+xx,zz)
        else:return (x+xx,y+yy,zz)
    start=-.5*extent
    floor=0
    while floor<rows:
        n=min(rows-floor,ri(4,10) if detail else Y)
        ofs=0
        while ofs<cols:
            w=min(cols-ofs,(ri(5,16) if modern else ri(3,10)) if detail else X)
            u=ri(0,X-w);v=ri(0,Y-n)
            x0=start+ofs*dw;x1=x0+w*dw;za=zbase+dh*floor;zb=za+n*dh
            st=[(u/X,v/Y),((u+w)/X,v/Y),((u+w)/X,(v+n)/Y),(u/X,(v+n)/Y)]
            footprint=[pos(x0,0,za),pos(x1,0,za),pos(x1,0,zb),pos(x0,0,zb)]
            if (out>0) ^ bool(perp):footprint.reverse();st.reverse()
            boards.patch(footprint,face,st)
            ofs+=w
        floor+=n
    if (detail and out<0) or (detail>1):
        c=var[2]
        # vertical and horizontal dimensional trims
        interval=var[3]
        for i in range(0,cols+1,interval):
            u=start+dw*i
            sw=(.123 if modern else .35) if i%3==0 else (.094 if modern else .22)
            sided(boxes,origin,perp,u,.074*out,zbase+height*.5,sw,.29 if modern else .41,height,c)
        gap=var[4]
        if gap>0:
            for i in range(0,rows+1,gap):
                sided(boxes,origin,perp,0,.102*out,zbase+dh*i,extent+.15,.316,.32 if modern else .44,c)
        # Irregular illuminated individual offices and partly lowered blinds. Random gaps within each bay.
        if modern and detail:
            for k in range(max(2,int(cols*rows*var[5]))):
                count=ri(1,min(4,cols));shared=pick(lights)
                x0=ri(0,cols-count)
                zz=zbase+(ri(0,rows-1)+.51)*dh
                for j in range(count):
                    if rr()<.21:continue
                    win=dw*un(.62,.89);hh=dh*un(.14,.59)
                    x1=start+(x0+j+.5)*dw
                    sided(boxes,origin,perp,x1,.026*out,zz+un(-.122,.1),win,.041,hh,shared)
                    if detail>1:
                        for q in [-1,0,1]:
                            sided(boxes,origin,perp,x1+.27*q*win,.061*out,zz,.048,.053,hh*.96,oxide)
def cap(b,x,y,z,w,d,detail,modern):
    rect(b,x,y,z-.4,w+.57,d+.57,.87,roofm if detail>0 else oxide)
    if detail:
        for side in [-1,1]:
            rect(b,x,y+side*(d/2-.16),z+.41,w,.38,.89,con)
            rect(b,x+side*(w/2-.16),y,z+.41,.38,d,.89,con)
            rect(b,x,y+side*(d/2-.16),z+.87,w+.18,.6,.11,metal)
            rect(b,x+side*(w/2-.16),y,z+.87,.6,d+.18,.11,metal)
    for i in range(ri(1,3 if detail else 2)):
        a=un(.175,.54)*w;c=un(.15,.43)*d;h=un(1.7,8.3)
        cx=x+un(-.216,.216)*w;cy=y+un(-.19,.19)*d
        rect(b,cx,cy,z+h/2,a,c,h,pick([oxide,oxide,con,dark]))
        rect(b,cx,cy,z+h,a+.39,c+.39,.18,roofm if detail else oxide)
        if detail and h>2.4:
            rect(b,cx,cy-.5*c-.022,z+h*.495,a*.789,.087,h*.64,dark)
            for j in range(4):
                rect(b,cx,cy-.5*c-.115,z+h*(.25+j*.155),a*.827,.18,.136,rib)
    if detail:
        for j in range(ri(1,6)):
            cx=x+un(-.36,.36)*w;cy=y+un(-.38,.38)*d
            rect(b,cx,cy,z+.92,2.67,1.79,1.911,oxide)
            rect(b,cx,cy,z+1.91,2.8,1.92,.117,rib)
    if rr()<.38:
        h=un(4.8,14.38)
        rect(b,x,y,z+h/2+2,.212,.212,h,metal)
    if z>31 and rr()<.824:
        c=pick(blink)
        for side in [-1,1]:
            a=max(.63,(y*.00091))
            rect(b,x+side*(w/2-1.15),y-d/2+1.1,z+1.81,a,a,1.25*a,c)
def building(boards,b,x,y,z,w,d,kind,detail=1,hero=False,style=None):
    dist=sqrt(x*x+y*y)
    style=ri(0,5) if style is None else style
    h=z-ground
    var=(un(1.51,2.32) if not kind else un(3.11,4.56),un(3.56,4.31) if not kind else un(3.03,3.51),pick([oxide,rib,rib,metal] if kind==0 else [con,oxide,dark]),pick([1,2,3,4]) if detail>1 else pick([2,3,4,5]),pick([0,0,1,3,6,8,10,12]),un(.008,.048))
    if hero:var=(1.82,4.06,rib,1,6,.033)
    for perp in [0,1]:
        for out in [-1,1]:
            if not detail and not hero and ((perp==0 and out>0 and y>200) or (perp==1 and x*out>65)):continue
            origin=(x+perp*w*.5*out,y+(1-perp)*d*.5*out)
            patchfacade(boards,origin,d if perp else w,h,ground,perp,out,kind,style,dist,detail,b,var)
    if episode()=='C' and y<3100:
        sr=np.random.default_rng(int(abs(17231*x+86191*y)))
        for i in range(int((h/10.)*sr.uniform(.36,.964))):
            lamp=lights[int(sr.integers(0,7))]
            z0=ground+sr.uniform(.114,.946)*h
            count=int(sr.choice([1,2,2,3,4]))
            x0=x+sr.uniform(-.39,.189)*w
            size=sr.uniform(1.93,3.44)
            for j in range(count):
                if sr.random()<.14:continue
                if x0+size*j>=x+w/2.-2.:break
                b.add((x0+size*j,y-d/2.-.18,z0),(size*.731,.32,sr.uniform(.561,1.682)),lamp)
        if sr.random()<.57 and z>6.:
            b.add((x-w*.33,y,z+1.894),(.323,.318,4.673),oxide)
            b.add((x-w*.33,y,z+4.51),(.826,.841,1.116),blink[int(sr.integers(0,7))])
    if not hero:cap(b,x,y,z,w,d,detail,kind==0)
    if detail:
        for i in [-1,1]:
            for j in [-1,1]:
                thick=.6 if kind==0 else 1.12
                rect(b,x+i*w/2,y+j*d/2,(ground+z)/2,thick,thick,h,var[2])
    if detail>1:
        for side in [-1,1]:
            for pos in [-.28,.28]:
                xx=x+pos*w
                rect(b,xx,y+side*d/2,(ground+z)/2,.29,.97,h,metal)
def crown(boards,b,x,y,z,w,d,first):
    building(boards,b,x,y,z-7.4,w,d,0,2,True,0 if first else 1)
    rect(b,x,y,z-3.8,w-.22,d-.19,7.38,dark)
    rect(b,x,y,z-.19,w+.37,d+.37,.31,deck)
    # zinc service louvres
    for perp in [0,1]:
        for out in [-1,1]:
            size=d if perp else w
            o=(x+perp*w*.5*out,y+(1-perp)*d*.5*out)
            for i in range(19):sided(b,o,perp,0,.13*out,z-7.24+.337*i,size+.23,.477,.109,metal if i%2 else oxide)
            for x1 in np.linspace(-size/2,size/2,19):
                sided(b,o,perp,x1,.24*out,z-3.71,.248,.675,7.4,rib)
            for zz in [z-7.46,z-6.78,z-1.025]:
                sided(b,o,perp,0,.176*out,zz,size+.48,.966,.22,metal)
    for side in [-1,1]:
        rect(b,x+side*w/2,y,z+.08,.7,d+.28,.43,metal)
        rect(b,x+side*w/2,y,z+1.14,.113,d-.2,.092,metal)
        for q in np.linspace(-d*.49,d*.49,21):
            rect(b,x+side*w/2,y+q,z+.57,.1,.124,1.21,rib)
        for back in [-1,1]:
            xx=x+side*(w/2-1.52);yy=y+back*(d/2-1.03)
            rect(b,xx,yy,z+.67,1.04,1.04,1.48,oxide)
            rect(b,xx,yy,z+1.56,.63,.64,1.85,metal)
            rect(b,xx,yy,z+2.51,1.25,1.25,.18,oxide)
            rect(b,xx,yy,z+3.02,.94,.94,.9,blink[0 if first else 4])
    # West crown: metal ring and safety rail buckle in two places.
    if first:
        for j in range(3):
            xs=np.linspace(x-w/2,x+w/2,181)
            y0=y-d/2-.29
            z0=z+[-.14,.86,1.66][j];rad=[.7,.112,.136][j]
            vs,fa=tubegeo(np.stack((xs,np.full_like(xs,y0),np.full_like(xs,z0)),1),np.full_like(xs,rad),8,1,.72)
            ob=mesh('West / stressed coping %d'%j,vs,fa,metal,smooth=True)
            q=vs.copy()
            amp=(np.exp(-((xs+79.6)/4.4)**2)+np.exp(-((xs+66)/3.8)**2))*(1.8+.27*np.sin(xs*2.3))
            q[:,:,2]-=amp[:,None]*(.66+.32*j)
            q[:,:,1]-=amp[:,None]*(.51+j*.39)
            delta(ob,'Buckling / contact',q,[(0,1),(24,1)] if episode()!='A' else [(0,0),(7.21,0),(7.62,.24),(8.37,.68),(8.48,.937),(8.83,1),(24,1)])
        for dx in np.linspace(-30,30,21):
            if -28<dx<-5:continue
            rect(b,x+dx,y-d/2-.21,z+.73,.12,.116,1.42,metal)
        # Clearance beacon in the path of digit A.
        rect(b,-81.3,748.47,193.01,.77,.81,2.43,metal)
        rect(b,-81.3,748.47,194.14,1.92,1.63,.22,oxide)
        spher('Beacon / ruby glass',(-81.3,748.38,194.84),(1.14,1.06,1.157),flash,res=26)
        l=light('Red air obstruction / practical',(-81.3,745.41,195.88),None,93,(1,.014,.004),.74,'POINT')
        keys(l.data,'energy',[(5.4,38),(5.54,1182),(5.89,986),(6.01,42),(6.5,42),(6.67,2040),(7.56,2040),(7.82,281),(8.72,398),(8.9,267),(24,220)])
    else:
        rect(b,x,y-d/2-.23,z+.01,w+.6,.92,.62,metal)
    rect(b,x+3.6,y+8,z+2.66,w*.446,d*.385,5.32,oxide)
    rect(b,x+3.6,y+8,z+5.37,w*.459,d*.39,.248,metal)
    for i in range(12):rect(b,x+3.6,y-4,z+.545+i*.351,w*.389,.165,.094,metal)
    for i in range(4):
        rect(b,x-6+4*i,y+13,z+6.7,3.36,3.51,3.16,rib)
        rect(b,x-6+4*i,y+13,z+8.35,2.99,2.86,.18,dark)
    for j in range(3):
        for k in range(2):
            rect(b,x+w*.5-.96,y-3.6*j,z-6.7-5.2*k,.81,1.77,.76,lights[3])


def machinery(b,x,y,z):
    # Paired condensers, fan grills, service conduits and a cylindrical buffer.
    for i in range(2):
        cx=x-3.57+3.87*i
        rect(b,cx,y,z+1.66,3.54,4.1,3.07,oxide)
        rect(b,cx,y,z+3.21,3.6,4.2,.105,metal)
        for s in [-1,1]:
            rect(b,cx,y+s*1.87,z+.225,3.74,.284,.38,dark)
            rect(b,cx+s*1.68,y-2.07,z+1.67,.112,.24,3.,rib)
            rect(b,cx,y+s*2.056,z+1.87,3.2,.08,1.88,dark)
            for j in range(14):rect(b,cx,y+2.134*s,z+.986+j*.129,3.29,.105,.045,metal)
            for j in range(11):rect(b,cx+1.786*s,y-1.703+j*.336,z+1.66,.13,.076,3.,metal)
        rect(b,cx+.8,y-2.22,z+.56,.44,.164,.56,con)
        rect(b,cx+.81,y-2.316,z+.54,.223,.044,.083,red if i else amber)
        for j in [1,-1]:
            cy=y+1.02*j
            for radius,zoff,depth,m in [(.877,3.26,.178,metal),(.81,3.31,.149,dark),(.167,3.44,.096,metal)]:
                pipe('Fan shroud',[(cx,cy,z+zoff-.11),(cx,cy,z+zoff),(cx,cy,z+zoff+depth),(cx,cy,z+zoff+depth+.001)],[radius,radius,radius,.001],m,sides=34,sub=1)
            for f in range(13):
                zz=f*.107-.64
                rect(b,cx,cy+zz,z+3.5,2*sqrt(.76**2-zz**2),.018,.017,metal)
            for f in range(7):
                xx=f*.212-.64
                rect(b,cx+xx,cy,z+3.515,.019,2*sqrt(.79**2-xx**2),.015,metal)
    for j in range(4):
        dx=j*.394
        pts=[(x-12,y-5-dx,z+.255),(x-8,y-5-dx,z+.255),(x-5.+dx,y-5-dx,z+.255),(x-4.64+dx,y-4.58-dx,z+.255),
             (x-4.64+dx,y-3.63,z+.255),(x-4.64+dx,y-3.32,z+.511),(x-4.64+dx,y-3.32,z+1.096),(x-4.64+dx,y-3.18,z+1.23),(x-4.64+dx,y-1.83,z+1.23)]
        pipe('Feed / '+str(j),pts,.134,metal if j%2 else oxide,sides=10,sub=4)
    cx=x-12.8;cy=y+4.8
    for radius,off,h,m in [(1.96,0,.785,dark),(1.8,.74,5.84,metal),(1.88,6.48,.33,oxide),(1.41,6.79,.127,rib),(.518,6.92,.199,oxide)]:
        pipe('Tank',[(cx,cy,z+off),(cx,cy,z+off+h),(cx,cy,z+off+h+.027)],[radius,radius,.001],m,sides=48,sub=1)
    for k in range(8):
        zz=z+1+k*.685
        pipe('Tank seam',[(cx,cy,zz),(cx,cy,zz+.066)],[1.841,1.841],oxide,sides=38,sub=1)
    for i in range(3):
        rect(b,x+2.9+i*.238,y-2.54,z+.18,.16,10.,.215,metal)
def flex_crown():
    # Stiffened zinc edge over the plant floor. The distortion spreads a few bays, then rebounds slightly.
    ns=157
    xs=np.linspace(-86.17,-23.83,ns)
    z0=np.linspace(184.86,191.94,23)
    X,Z=np.meshgrid(xs,z0,indexing='ij')
    b=np.cos(9.7*Z)
    Y=748.437-.077*b
    coords=np.stack((X,Y,Z),-1)
    skin=mesh('West / folded skin',coords,grid(*X.shape),[oxide,metal,dark,rib],np.tile([0,2,1,2,3,2,0,1,2,0,2,3,2,0,1,2,0,2,0,3,2,1],ns-1))
    def deform(p,xx,zz,xc,scale):
        amp=np.exp(-((xx-xc)/4.69)**2)*np.clip((zz-184.14)/7.89,0.,1.)**1.46
        ds=amp*(1.16+.137*np.cos(xx*1.7+zz*.29))*scale
        return p+np.stack([ds*.39*np.sin(xx*.84),-ds*(.64+.36*np.cos(zz*1.55+xx*.63)),-ds],axis=-1)
    schedule=[('First hook',-81.1,1.27,[(1,0),(7.33,0),(7.78,.68),(7.913,.92),(7.972,.84),(8.77,1),(24,1)]),
             ('Second hook',-65.1,1.532,[(1,0),(8.01,0),(8.46,.411),(8.63,1.1),(8.72,.968),(8.99,1),(24,1)])]
    if episode()!='A':schedule=[(n,x,s,[(0,1.),(24,1.)]) for n,x,s,c in schedule]
    for name,xc,scale,curve in schedule:
        delta(skin,name,deform(coords,X,Z,xc,scale),curve)
    for j in range(8):
        z0=185.6+j*.884
        q,fs=tubegeo(np.stack([xs,np.full(ns,748.24),np.full(ns,z0)],1),np.full(ns,.111),6,1)
        tube=mesh('West / louvers',q,fs,rib if j%2==0 else metal,smooth=True)
        for name,xc,scale,curve in schedule:
            delta(tube,name,deform(q,q[:,:,0],q[:,:,2],xc,scale),curve)
    for j in range(10):
        x=-85.66+6.83*j
        q,fs=tubegeo([(x,748.,184.56),(x,748.,187.84),(x,748.,191.97)],[.18,.18,.15],8,7)
        v=mesh('West / end stile',q,fs,metal,smooth=True)
        for name,xc,scale,curve in schedule:
            delta(v,name,deform(q,q[:,:,0],q[:,:,2],xc,scale),curve)
    if episode()!='A':return
    # Displaced beads slough off the coping only at the load impulse.
    sr=np.random.default_rng(911)
    n=161
    ids=sr.choice([0,1],n)
    x0=sr.normal(np.where(ids==0,-81.4,-64.5),1.92)
    y0=sr.normal(747.85,.37,n)
    z0=sr.normal(191.27,.46,n)
    v=sr.normal((1.8,-2.64,1.244),(2.48,1.3,1.751),(n,3))
    st=sr.uniform(.0,.382,n)+np.where(ids==0,7.531,8.393)
    def points(t):
        a=np.maximum(0,t-st)
        p=np.stack([x0,y0,z0],1)+v*a[:,None]
        p[:,2]-=4.897*a*a
        q=np.clip(a*7.1,0,1)*np.clip((2.46-a)*1.14,0,1)
        return p[:,None,:]+shape*q[:,None,None]
    shape=sr.normal(0,(.102,.061,.135),(n,3,3))
    flecks=mesh('West / rain shaken off the cap',points(7.42),np.arange(n*3).reshape(-1,3),lights[5])
    for i in range(36):
        t=7.54+i/9
        delta(flecks,'Shedding',points(t),[(t-1/9,0),(t,1),(t+1/9,0)])
    linear(flecks.data.shape_keys)
    l=light('West coping / street return',(-50,683,151),(-59,756,191),6024,(.419,.669,1),15,rect=3)
    l.visible_glossy=False
def active_red():
    # The third beacon is crushed below the lip as the west forefoot rolls over it.
    for mat in [flash]:
        node=next(n for n in mat.node_tree.nodes if n.type=='VALUE')
        v=node.outputs[0]
        for f0 in fcurves(mat.node_tree):
            if 'default_value' in f0.data_path:
                for q in f0.keyframe_points:
                    if q.co[0]>=fr(7.757):q.co[1]=.0
        keys(v,'default_value',[(7.217,64.),(7.304,21.),(7.38,13.),(7.46,23.),(7.52,3.),(7.555,0.),(7.598,0.),(7.692,0.)])
    l=bpy.data.lights['Red air obstruction / practical']
    for fc in fcurves(l):
        for e in fc.keyframe_points:
            if e.co.x>fr(7.5):e.co[1]=0.
    keys(l,'energy',[(7.24,900.),(7.34,630.),(7.42,232.),(7.5,413.),(7.55,0.),(7.6,0.)])
    cap=bpy.data.objects['Beacon / ruby glass']
    keys(cap,'location',[(7.31,(0,0,0)),(7.62,(-.39,1.21,-.61)),(8.14,(-.51,1.94,-1.77))])
def dress(box,x,y,z,w,d,index):
    sr=random.Random(54101+index)
    for x0,y0 in [(x+.27*w,y-.29*d),(x-.231*w,y-.24*d)]:
        if sr.random()<.12:continue
        for i in range(sr.randint(3,6)):
            cx=x0+2.257*i-4.55;cy=y0
            rect(box,cx,cy,z+1.286,2.09,3.65,2.34,oxide)
            rect(box,cx,cy,z+2.492,2.14,3.74,.124,metal)
            for j in (-1,1):rect(box,cx,cy+j*.911,z+2.589,1.474,1.44,.096,dark)
            rect(box,cx,cy-1.836,z+1.28,1.66,.061,1.57,dark)
            for k in range(6):rect(box,cx,cy-1.891,z+.659+.23*k,1.68,.151,.061,rib)
            rect(box,cx,cy+1.994,z+.816,.25,1.432,1.55,rib)
        rect(box,x0,y0+2.651,z+.931,13.411,.471,.451,rib)
        rect(box,x0,y0-2.711,z+.273,12.264,.46,.445,oxide)
    x0=x+.37*w;y0=y+.141*d
    for j in range(2+index%3):
        h=sr.uniform(4.31,9.24);cx=x0+j*1.22
        rect(box,cx,y0,z+1.31,.78,1.34,2.44,con)
        rect(box,cx,y0,z+h*.5,.174,.194,h,metal)
        rect(box,cx,y0,z+h-.78,.38,.413,2.14,rib)
        rect(box,cx,y0,z+h+.34,.35,.33,.254,blink[(index+j)%len(blink)] if index%4==1 else oxide)
        for k in range(4):
            rect(box,cx,y0-.175,z+1.24+.625*k,.571,.096,.073,rib)
    for i in range(3):
        rect(box,x-w*.423+i*.374,y,z+.374,.239,d*.801,.219,metal)
    for side in [-1,1]:
        rect(box,x+side*(w/2-.42),y,z+1.69,.126,d-.66,.092,metal)
        rect(box,x,y+side*(d/2-.42),z+1.69,w-.66,.125,.106,metal)
        for yy in np.arange(-.47*d,.48*d,3.71):
            rect(box,x+side*(w/2-.42),y+yy,z+1.11,.111,.097,1.32,metal)
        for xx in np.arange(-.47*w,.48*w,3.96):
            rect(box,x+xx,y+side*(d/2-.42),z+1.11,.093,.094,1.34,metal)
    if y<480.:
        xx=x+.311*w;yy=y-.38*d
        rect(box,xx,yy,z+1.74,.113,.139,3.44,metal)
        rect(box,xx,yy,z+3.56,.613,.311,.136,oxide)
        rect(box,xx,yy-.091,z+3.493,.515,.2,.104,lights[0])
        if index%3!=0:light('Safety bollard / '+str(index),(xx,yy-.25,z+3.381),None,112,(1,.623,.322),.824,'POINT')
def offset_tower(x,y,z,w,d,kind,style,yaw,idx):
    wall=Strip();steel=Blocks()
    building(wall,steel,x,y,z,w,d,kind,2,False,style)
    dress(steel,x,y,z,w,d,idx)
    P=wall.bake('Altstadt %02d | windows'%idx);B=steel.bake('Altstadt %02d | superstructure'%idx)
    for o in [P,B]:
        o.rotation_euler=(0,0,radians(yaw))
        o.location=V((x,y,0))-o.rotation_euler.to_matrix()@V((x,y,0))
def foreground(boards,detail):
    x,y,z,w,d=-14.4,62.1,-37.21,51.3,30.4
    building(boards,detail,x,y,z,w,d,0,2,True)
    rect(detail,x,y,z-.35,w+.33,d+.47,.758,deck)
    for k in range(-5,6):
        rect(detail,x+k*4.98,y,z+.033,.044,d,.049,metal)
    for k in range(-3,4):
        rect(detail,x,y+4.77*k,z+.033,w,.047,.047,metal)
    for a in (-1,1):
        rect(detail,x+a*w/2,y,z+.317,.366,d,.7,stone)
        rect(detail,x+a*w/2,y,z+.695,.46,d,.062,metal)
        rect(detail,x,y+a*d/2,z+.32,w,.37,.71,stone)
        rect(detail,x,y+a*d/2,z+.704,w+.395,.42,.066,metal)
        for h in [.99,1.47]:
            rect(detail,x+a*w/2,y,z+h,.079,d,.081,metal)
            rect(detail,x,y+a*d/2,z+h,w,.083,.078,metal)
        for j in np.arange(-d/2,d/2,2.3):
            rect(detail,x+a*w/2,y+j,z+.715,.076,.085,1.47,rib)
        for j in np.arange(-w/2,w/2,2.3):
            rect(detail,x+j,y+a*d/2,z+.715,.089,.093,1.47,rib)
    machinery(detail,-7,66.75,z)
    machinery(detail,-26.3,55.87,z)
    for j in range(8):
        rect(detail,-32+j*4.1,75.1,z+.623,1.69,2.12,1.23,oxide)
        rect(detail,-32+j*4.1,75.1,z+1.241,1.73,2.16,.085,metal)
    for xx,yy in [(-21,75.42),(9.32,72.31),(-13.65,69.18)]:
        rect(detail,xx,yy,z+1.41,.126,.136,2.82,metal)
        rect(detail,xx,yy,z+2.87,.664,.278,.123,oxide)
        rect(detail,xx,yy-.016,z+2.784,.527,.263,.055,lights[2])
        light('Rooftop / reflected sodium',(xx,yy,z+2.71),None,50,(1,.64,.337),.27,'POINT')
    light('Cool spill / neighboring roof',(-28,54,-24),(-9,64,-36),1398,(.475,.651,1),7.5,rect=3.)
    # Edge of a neighboring office tower frames the shot at the right.
    building(boards,detail,81.8,112.7,40.16,44.95,45.7,0,2,False,0)
    building(boards,detail,78.4,103.4,-10.61,50.3,53.3,0,2,False,2)
    building(boards,detail,-77.,91.1,-12.6,52.29,41.3,1,2,False,3)
    offset_tower(-30.9,124.,-39.7,57.,36.2,1,0,13,21)
    offset_tower(10.3,164.1,-47.2,40.3,31.2,1,2,7,22)
    offset_tower(-58.1,167.3,-25.7,28.,31.,1,2,-8,23)
    offset_tower(-19.83,152.7,-23.11,24.,13.24,1,3,11,24)
    light('Window spill on fans',(-16.4,71.62,-28.6),(-8,68.,-36.7),319,(.411,.58,.796),3.73,rect=1.74)
def streets(b):
    # Asphalt canyon, high-pressure sodium pools and staggered moving traffic.
    if episode()=='C':rect(b,0,1635,ground-1,5300,3270,1.84,asphalt)
    else:rect(b,0,817,ground-1,3400,3840,1.84,asphalt)
    cx=54
    rect(b,cx,545,ground+.012,29,1090,.081,asphalt)
    for side in [-1,1]:
        for lane in [0,1,2]:
            xx=cx+side*(2.+3.7*lane)
            for k in range(108):
                rect(b,xx+1.74*side,k*9.94,ground+.094,.143,4.12,.032,painted)
        rect(b,cx+side*12.51,503,ground+.18,1.01,1006,.362,con)
        for k in range(33):
            y=16+k*30.6+(14.31 if side==1 else 0)
            x=cx+side*11.4
            rect(b,x,y,ground+4.33,.184,.184,8.65,metal)
            rect(b,x-side*.69,y,ground+8.61,1.6,.182,.231,metal)
            rect(b,x-side*1.46,y,ground+8.43,.66,.45,.22,amber)
            if 70<y<418 and k%2==0:
                light('Road pool',(x-side*1.39,y,ground+8.),None,255,(1,.448,.171),.71,'POINT')
    # Individual vehicles are geometrically separated from their emission and wet reflections.
    for i in range(2):
        s=i*2-1
        for lane in [0,1,2]:
            q=Blocks();speed=un(5.46,11.4);xx=cx+s*(2.+3.7*lane)
            for j in range(ri(37,50)):
                y=-249+31.68*j+un(-8.4,8.4);x=xx+un(-.2,.2)
                body=pick([oxide,rib,dark,metal,con])
                rect(q,x,y,ground+.644,1.9,4.601,1.09,body)
                rect(q,x,y-.17*s,ground+1.39,1.731,2.675,.691,dark)
                rect(q,x,y-.17*s,ground+1.739,1.696,2.476,.078,body)
                for side in [-1,1]:
                    rect(q,x+.67*side,y+2.335*s,ground+.752,.46,.28,.42,white)
                    rect(q,x+.699*side,y-2.353*s,ground+.774,.476,.173,.284,red)
            ob=q.bake('Traffic / lane '+str(i)+'.'+str(lane))
            keys(ob,'location',[(-1,(0,-speed*s,0)),(25,(0,25*speed*s,0))]);linear(ob)
    for i in range(9):
        y=203+123.1*i
        for j in range(61):
            x=-550+j*19.46+un(-6,6)
            rect(b,x,y-4.82,ground+.8,.75,1.06,.71,pick([white,red,red,amber]))
            if j%2==0: rect(b,x,y+7.74,ground+6.88,1,.58,.62,amber)
    light('Light well / reflected traffic',(54,237,-69),None,6604,(1,.5,.241),16,'POINT')
def batch(area,boxes,nm):
    area.bake(nm+' / walls');boxes.bake(nm+' / structure')
def build():
    random.seed(73629)
    root=collection('04   |   Meridian • 夜城')
    paint()
    collection('04.1   |   twin towers • 两座支点',root)
    area=Strip();b=Blocks()
    for f,a in enumerate([west,east]):crown(area,b,*a,f==0)
    if episode()=='A':
        active_red()
    else:
        # The load is already on the two towers. The intact corner beacons remain independent.
        beacon_light=bpy.data.lights['Red air obstruction / practical']
        beacon_light.animation_data_clear()
        beacon_light.energy=0.
        bpy.data.objects['Beacon / ruby glass'].location=V((-.51,1.94,-1.77))
        flash.node_tree.animation_data_clear()
        next(n for n in flash.node_tree.nodes if n.type=='VALUE').outputs[0].default_value=0.
    flex_crown()
    batch(area,b,'Exchange')
    collection('04.2   |   wet plant deck • 近楼',root)
    area=Strip();b=Blocks();foreground(area,b)
    area.bake('Near office / panels');b.bake('Machines and pipework',None,.018)
    collection('04.3   |   boulevard • 街道与车辆',root)
    b=Blocks();streets(b);b.bake('Boulevard / wet lanes')
    collection('04.4   |   across the sound • 远岸',root)
    # Roof heights are measured from the observation point, not from the river.
    b=Blocks();area=Strip();total=0
    for q in [
      (-95,164,-48,49,58,1),(-38,203,-21,31,42,1),(-131,251,-33,52,68,0),
      (-63,284,-27,41,52,0),(9,257,-32,36.2,53.8,1),(114,237,-37,57,63,0),
      (155,279,26,42,51,0),(13,355,-44.6,46,57,1),(-124,351,-24,58,64,1),
      (-181,389,32,49,59,0),(105,346,-21,48,55,1),(-59,398,-14,54,58,1),
      (-147,568,3,38,51,0),(138,643,50,53,51,0),(245,677,52,42,55,0),
      (-245,709,53,42,57,0),(12,604,4,38,44,1),(-323,784,77,38,50,0),
      (211,957,126,46,52,1),(-195,916,128,43,49,0),(22,937,94,42,42,0),
      (120,1071,115,48,49,0),(426,957,119,59,59,0)]:
        if q[1]<350:
            offset_tower(*q,ri(0,5),pick([-9,5,12,8,-4,3,-2]),total)
        else:
            building(area,b,*q,1)
            if q[1]<720:dress(b,*q[:5],total)
        total+=1
    batch(area,b,'03 / urban corridor')
    for k in range(3):
        b=Blocks();area=Strip()
        if k==0:
            Y=[452,553,673,807,931,1051,1173,1296];xgap=83
        elif k==1:
            Y=[1424,1550,1665,1780,1921,2055,2180,2332,2483,2624];xgap=99
        else:
            Y=[2797+i*163 for i in range(13)];xgap=134
        for i,y in enumerate(Y):
            count=int(.655*y/xgap)+1
            for j in range(-count,count+1):
                x=j*xgap+un(-10,10)
                if j==1:x=max(x,107)
                yy=y+un(-16,17)
                if k==0:
                    if ((abs(x+55)<74 and abs(yy-780)<73) or (abs(x-296)<77 and abs(yy-859)<76)):continue
                    if (abs(x+147)<50 and abs(yy-568)<66) or(abs(x-138)<60 and abs(yy-643)<68):continue
                    if (abs(x-245)<64 and abs(yy-677)<56) or(abs(x-12)<48 and abs(yy-604)<57):continue
                    if (abs(x+245)<56 and abs(yy-709)<61) or(abs(x+323)<56 and abs(yy-784)<65):continue
                    if (abs(x-211)<51 and abs(yy-957)<48) or(abs(x+195)<51 and abs(yy-916)<48):continue
                    if (abs(x-22)<49 and abs(yy-937)<53)or(abs(x-120)<51 and abs(yy-1071)<58)or(abs(x-426)<63 and abs(yy-957)<63): continue
                if rr()<(.17 if k==0 else .29):continue
                z=un(-79.,21) if k==0 and yy<870 else un(-68,73) if k==0 else un(-25,133) if k==1 else un(-8,162)
                if rr()<.22 and yy>1300: z+=un(32,92)
                w=un(.315,.683)*xgap;d=un(.473,.825)*xgap
                kind=1 if rr()<(.41 if k<2 else .25) else 0
                detail=1 if k==0 and yy<1050 else 0
                building(area,b,x,yy,z,w,d,kind,detail)
                total+=1
        batch(area,b,'04 / layer '+str(k+1))
    stamp(total,'city slabs + articulated crown towers and near deck')
