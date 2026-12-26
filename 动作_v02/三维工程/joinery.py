"""Two skins of glass, daylight returns, damp render and occupied recesses.
The atlas lies inside the building, behind the glass, floors, sills, dividers and window fittings.
"""
from base import *
from city import Strip,aerial
def damp(name,tone,grain=.41,m=.06,smoothness=.46,scale=1.):
    ma,nt=mat('12 / '+name)
    ma.diffuse_color=(*tone,1.)
    p=new(nt,'NewGeometry').outputs['Position']
    grainpos=vecn(nt,'MULTIPLY',p,(1.4*scale,1.4*scale,.143*scale))
    soil=noise(nt,grainpos,.46,4,.66,.19)
    t=remap(nt,soil,.32,.64,.41,1.25)
    slip=noise(nt,p,2.9,2,.61)
    rough=remap(nt,slip,.33,.63,smoothness*.68,smoothness*1.16)
    tint=mix(nt,t,(.67,.71,.76),(.99,.98,.96))
    color=vecn(nt,'MULTIPLY',vecn(nt,'MULTIPLY',tone,tint),t)
    normal=bump(nt,slip,grain,.053)
    return aerial(ma,nt,pri(nt,color,rough,m,Normal=normal),.65)
def lite(name,rgb,w):
    ma,nt=mat('12 / '+name)
    ma.diffuse_color=(*rgb,1.)
    return aerial(ma,nt,emit(nt,rgb,w))
def backing(i):
    power=(.016,.245,.688,1.585,3.8,7.35,12.4)[i]
    ma,nt=mat('12 / After hours %02d'%i);nosample(ma)
    uv=new(nt,'TexCoord').outputs['UV']
    interior=tex(nt,'rooms.png',uv)
    # Edge vignetting on the individual cells, including the occasional rolled sheer.
    st=vecn(nt,'FRACTION',vecn(nt,'MULTIPLY',uv,(4.,4.,.0)))
    t=vecn(nt,'DISTANCE',st,(.5,.5,0.))
    gain=remap(nt,t,.21,.68,power,power*.46)
    return aerial(ma,nt,emit(nt,interior,gain),.91)
def pane(name,dark=False,bronze=False):
    ma,nt=mat('12 / '+name)
    ma.diffuse_color=(.033,.065,.095,1.)
    p=new(nt,'NewGeometry').outputs['Position']
    w=noise(nt,vecn(nt,'MULTIPLY',p,(.85,.85,.172)),1.7,4)
    water=bump(nt,w,.337,.008)
    r=remap(nt,w,.27,.73,.064,.222)
    hue=(.92,.822,.728) if bronze else (.788,.93,.986)
    glint=new(nt,'BsdfAnisotropic',Color=hue,Roughness=r,Normal=water).outputs[0]
    f=new(nt,'Fresnel',IOR=1.556,Normal=water).outputs[0]
    fog=remap(nt,f,.04,1.,.134,.88)
    if dark:
        # Night blacks still reflect the opposite streets.
        shade=(.008,.013,.019) if bronze else (.0055,.0125,.021)
        return aerial(ma,nt,blend(nt,add(nt,fog,.146),pri(nt,shade,.29,.27),glint),.71)
    cover=new(nt,'BsdfTransparent',Color=(.908,.876,.824) if bronze else (.756,.862,.934)).outputs[0]
    nosample(ma)
    return finish(ma,blend(nt,fog,cover,glint))
def roof_mat():
    ma,nt=mat('12 / Pooled water on the bituminous membrane')
    p=new(nt,'NewGeometry').outputs['Position']
    leak=noise(nt,vecn(nt,'MULTIPLY',p,(.42,1.,.2)),.485,5,.65,.293)
    streak=noise(nt,p,2.28,5,.71)
    low=noise(nt,p,.147,4,.59)
    wet=remap(nt,add(nt,mul(nt,leak,.62),mul(nt,low,.38)),.438,.512,1.,0.)
    rough=remap(nt,wet,0.,1.,.364,.096)
    hue=mix(nt,wet,(.069,.085,.093),(.009,.017,.024))
    nd=bump(nt,streak,remap(nt,wet,.0,1.,.671,.113),.039)
    return aerial(ma,nt,pri(nt,hue,rough,.24,Normal=nd,Coat_Weight=.361,Coat_Roughness=rough),.63)
class Palette:
    def __init__(self):
        self.wall=[damp('Exposed render '+str(i),c) for i,c in enumerate([
          (.212,.195,.168),(.159,.177,.18),(.114,.105,.094),(.263,.249,.204),(.094,.107,.134),(.134,.114,.093)])]
        self.slate=damp('Flint spandrel',(.048,.063,.076),.13,.3,.294)
        self.al=damp('Brushed aluminium',(.228,.252,.284),.085,.701,.279)
        self.zinc=damp('Blackened zinc',(.087,.112,.127),.092,.623,.31)
        self.rust=damp('Weathered galvanising',(.144,.104,.074),.225,.56,.377,1.27)
        self.dark=damp('Recess',(.019,.025,.029),.076,.203,.419)
        self.copper=damp('Copper spandrel',(.186,.124,.081),.133,.476,.307)
        self.white=damp('Enamel',(.314,.334,.33),.151,.33,.312)
        self.deck=roof_mat()
        self.room=[backing(i) for i in range(7)]
        self.sealed=[pane('Float glass',True),pane('Dark bronze glass',True,True)]
        self.glass=[pane('Insulated glass'),pane('Tinted glass',False,True)]
        self.luma=[lite('Incandescent',(1.,.53,.234),6.32),lite('Fluorescent',(.687,.826,1.),5.57),lite('Lamplight',(1.,.82,.649),4.93),lite('Lift light',(1.,.39,.067),3.73)]
        self.red=lite('Distant warning',(1.,.049,.012),6.1)
        self.shade=[lite('Linen '+str(i),(1.,.689,.405) if i<3 else (.632,.791,.894),[.082,.191,.409,.091,.243,.516][i]) for i in range(6)]
        self.jamb=[lite('Reveal '+str(i),c,l) for i,(c,l) in enumerate([((1.,.68,.408),.055),((1.,.553,.238),.147),((.745,.853,1.),.068),((.812,.836,.876),.184)])]
        self.vista=[damp('Haze '+str(i),c,.15,.3,.355) for i,c in enumerate([(.041,.066,.092),(.087,.082,.074),(.068,.069,.073)])]
def uv(index,mirror=False):
    i=index%4;j=3-index//4
    x0,x1=(i+.016)/4.,(i+.986)/4.
    if mirror:x0,x1=x1,x0
    y0,y1=(j+.021)/4.,(j+.982)/4.
    return ((x0,y0),(x1,y0),(x1,y1),(x0,y1))
class Front:
    """Metres along the facade, outward from its glass plane, and above street datum."""
    def __init__(self,b,q,c,side,w,d):
        self.b=b;self.q=q
        self.x,self.y=c;self.dir=side
        self.x+=(w/2)*[0,1,0,-1][side];self.y+=(d/2)*[-1,0,1,0][side];self.size=d if side%2 else w
    def pt(self,u,a,z):
        if self.dir==0:return self.x+u,self.y-a,z
        if self.dir==1:return self.x+a,self.y+u,z
        if self.dir==2:return self.x-u,self.y+a,z
        return self.x-a,self.y-u,z
    def box(self,u,a,z,w,d,h,ma):
        self.b.add(self.pt(u,a,z),(d,w,h) if self.dir%2 else (w,d,h),ma)
    def plane(self,u,a,z,w,h,ma,st=None):
        pts=(self.pt(u-w*.5,a,z-h*.5),self.pt(u+w*.5,a,z-h*.5),self.pt(u+w*.5,a,z+h*.5),self.pt(u-w*.5,a,z+h*.5))
        if st:self.q.patch(pts,ma,st)
        else:self.q.patch(pts,ma)
    def reveal(self,u,z,w,h,a0,a1,ma):
        l,r=u-w*.5,u+w*.5;bt,tp=z-h*.5,z+h*.5
        pts=[(l,bt),(r,bt),(r,tp),(l,tp)]
        p=self.pt
        for i,(x,y) in enumerate(pts):
            x2,y2=pts[(i+1)%4]
            self.q.patch((p(x,a0,y),p(x2,a0,y2),p(x2,a1,y2),p(x,a1,y)),ma)
def glowing(r,home=False,stair=False):
    if stair:return 14,r.choice([1,1,2,3])
    if home:
        return r.choice([0,0,1,2,3,3,5,8,8,9,10,10,10,11,13,15]),r.choices([1,2,3,4,5,6],[10,21,26,23,17,3])[0]
    return r.choice([4,4,5,6,7,7,10,12,12,15]),r.choices([1,2,3,4,5,6],[7,15,24,29,18,7])[0]
