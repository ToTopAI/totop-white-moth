"""At 7.34 seconds the west foot takes the view. This is local damage, not movement of the whole tower."""
from joinery import *
import city
def occupied(p):
    p.powercut=[]
    for i in range(7):
        mat=p.room[i].copy()
        mat.name='12 / West feeder A %02d'%i
        for n in list(mat.node_tree.nodes):
            if n.type!='EMISSION' or not n.inputs['Strength'].is_linked:continue
            nt=mat.node_tree
            src=n.inputs['Strength'].links[0].from_socket
            gain=new(nt,'Value').outputs[0]
            factor=[.018,.021,.013,.041,.023,.029,.017][i]
            if episode()=='A':
                keys(gain,'default_value',[(0,1.),(7.648,1.),(7.699,.182),(7.792,.617),(7.896,.864),(8.018,.926),(8.084,factor),(24.,factor)])
            else:gain.default_value=factor
            put(n.inputs['Strength'],mul(nt,src,gain))
        p.powercut.append(mat)
def compression(p):
    west=episode()=='A'
    b=Blocks();top=192.;sy=749.
    # Thin edge of the window washing cradle and the ledge below the machine room.
    run=np.linspace(-85.7,-24.29,151)
    for j,(z,y,w,h) in enumerate([(191.94,748.312,.46,.441),(191.51,748.378,.362,.167),(190.97,748.454,.354,.118),(188.17,748.498,.27,.136),(185.17,748.437,.46,.296)]):
        path=A([(x,y,z) for x in run])
        vs,fs=tubegeo(path,np.full(len(path),w),8,1,h/w)
        ob=mesh('12 / West seam %02d'%j,vs,fs,p.al if j<2 else p.zinc,smooth=True)
        for i,(center,rr,amount,t) in enumerate([(-80.46,3.381,2.343,7.366),(-65.73,3.459,1.814,7.389)]):
            offset=run-center
            s=np.exp(-(offset/rr)**2.0)
            deflect=(1.-.169*j)*amount*s*(1.+.137*np.sin(offset*2.16+j*.673))
            a=vs.copy()
            a[:,:,1]-=deflect[:,None]*(.47+.131*j)
            a[:,:,2]-=deflect[:,None]
            delta(ob,'Pressed by hook '+str(i),a,[(0.,0.),(t-.03,0.),(t+.068,.467),(t+.168,.813),(t+.296,1.),(t+.39,.945),(t+.613,.969),(24.,.969)] if west else [(0.,.969),(24.,.969)])
    for x in [-83.,-76.,-69.,-63.,-56.,-48.,-39.,-32.,-26.]:
        b.add((x,sy-.569,184.12),(.115,.16,1.831),p.al)
    for x in [-50.5,-37.64,-32.87]:
        b.add((x,sy-.831,184.07),(.703,1.331,.419),p.zinc)
        b.add((x,sy-1.493,184.08),(.772,.182,.248),p.luma[1 if x<-36 else 2])
        a=light('12 / Crown inspection',(x,sy-1.74,184.48),(x-.53,sy-.232,189.89),89.23,(.55,.748,1.),1.4,rect=.475)
        a.visible_glossy=False
    # One bent support crosses a short white work lamp on the damaged end.
    b.add((-71.19,sy-.735,183.88),(2.281,.714,.456),p.zinc)
    b.add((-71.18,sy-1.127,183.766),(1.711,.144,.163),p.luma[0])
    a=light('12 / West indirect light',(-71.19,sy-1.467,183.88),(-72.41,sy-.082,190.32),183.4,(1.,.681,.337),1.78,rect=.258)
    if west:
        keys(a.data,'energy',[(0.,184.),(7.672,176.),(7.938,199.),(8.17,103.),(8.51,87.),(8.773,122.),(24.,122.)])
    a.visible_glossy=False
    b.bake('12 / Parapet slats')
def glasslines(p):
    for west,(x,y,z,w,d) in enumerate([city.east,city.west]):
        b=Blocks();sy=y-d*.5;zt=z-7.4;h=zt+120.
        # A deeper lift shaft on a neighbouring elevation and 4 recessed silver piers.
        sign=1 if west else -1
        for k in (-.493,-.318,.293,.494):
            xj=x+k*w
            b.add((xj,sy-.34,zt-h*.5),(.486,.877,h),p.zinc)
            b.add((xj-.176,sy-.792,zt-h*.5),(.201,.143,h),p.al)
        for idx,q in enumerate((.03,.227,.417,.63,.871)):
            floor=zt-h*q
            b.add((x,sy-.523,floor),(w+.56,1.28,.323),p.zinc)
            b.add((x,sy-1.14,floor-.063),(w+.62,.434,.164),p.al)
            for j in (-1,1):
                b.add((x+.5*w*j,y,floor),(.976,d,.391),p.zinc)
                b.add((x+.5*w*j,y,floor-.269),(1.318,d,.113),p.al)
            if idx in (1,3):
                for q1 in range(14):
                    xx=x-w*.5+2.+q1*(w-4.)/13.
                    b.add((xx,sy-.947,floor+.494),(.127,.206,1.014),p.al)
                b.add((x,sy-.946,floor+1.07),(w,.173,.102),p.al)
        core=x+sign*(w*.5+.412)
        for i in range(5):
            b.add((core,y-.46*d+2.93*i,zt-h*.5),(1.04,1.317,h),p.zinc)
            b.add((core+.473*sign,y-.46*d+2.93*i,zt-h*.5),(.121,.492,h),p.al)
        # Locally screened maintenance room and communication shafts only on the far corner.
        X=x+sign*(w*.5-6.2);Y=y+d*.5-9.16
        if west:
            for i in range(3):
                dy=2.*i
                b.add((X,Y+dy,z+4.357),(1.279,1.507,8.13),p.slate)
                b.add((X,Y+dy,z+8.481),(1.49,1.74,.181),p.al)
        else:
            b.add((X,Y,z+1.914),(5.64,7.74,4.146),p.zinc)
        b.bake('12 / Exchange '+('West' if west else 'East')+' • outriggers')
        # Raking skylight on fins and wet glazing. Cuts out before reaching the insect.
        l=light('12 / Glancing sky '+str(west),(x+58.*sign,sy-41.,zt-74.),(x,sy,zt-88.),109130.,(.473,.728,1.),14.27,rect=147.)
        l.visible_glossy=False
        l=light('12 / Lower level '+str(west),(x-sign*71.,sy-47.,zt-164.),(x,sy,zt-155.),39512.,(1.,.683,.377),14.,rect=76.)
        l.visible_glossy=False
    compression(p)
