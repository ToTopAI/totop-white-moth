"""Small road vehicles on the existing six moving lanes. Same lanes, wheelbase
clearances and light trajectories. Different silhouettes and lamp temperatures
remain legible in wet reflections when the camera briefly looks down the street."""
import base
from base import *
def update(s):
    src=[o for o in s.objects if o.name.startswith('Traffic / lane ') and o.type=='MESH']
    if not src:return
    if any(o.get('new_traffic') for o in src):return
    shell=[basic('12 / enamel '+str(i),col,.245 if i!=3 else .294,.435,Coat_Weight=.671,Coat_Roughness=.093)
           for i,col in enumerate([(.025,.033,.046),(.122,.147,.17),(.191,.052,.036),(.671,.687,.654),
                                    (.067,.071,.073),(.036,.066,.053),(.024,.049,.097),(.316,.311,.32)])]
    glass=basic('12 / laminated glass',(.0047,.012,.021),.086,.524,Coat_Weight=.43,Coat_Roughness=.072)
    tyre=basic('12 / rolling rubber',(.0131,.0141,.0149),.506,.061)
    rim=basic('12 / rims',(.254,.282,.291),.25,.731)
    plate=basic('12 / reflective plate',(.481,.498,.491),.326,.152)
    def practical(nm,rgb,gain):
        m,g=mat('12 / '+nm);return finish(m,emit(g,rgb,gain))
    head=[practical('dipped '+str(i),c,e) for i,(c,e) in enumerate([((.692,.829,1.),32.7),((1.,.803,.52),27.2),((.843,.914,1.),35.4)])]
    red=[practical('rear lens '+str(i),(1.,.027,.013),f) for i,f in enumerate([15.36,11.26,20.54])]
    yellow=practical('amber side marker',(1.,.346,.058),4.6)
    seed=np.random.default_rng(3023)
    total=0
    for o in src:
        v=np.empty((len(o.data.vertices),3),'f');o.data.vertices.foreach_get('co',v.ravel())
        old=v.reshape(-1,7,8,3).mean(axis=2)
        side=-1 if '0.' in o.name else 1
        base.COL=o.users_collection[0]
        verts=[];faces=[];mi=[];matlist=[]
        def emitgeo(v,f,m):
            if m not in matlist:matlist.append(m)
            q=np.ascontiguousarray(v).reshape(-1,3)
            coords=q*A([side,side,1.])+A([x,y,-119.945])
            faces.extend(f+len(verts));verts.extend(coords)
            mi.extend([matlist.index(m)]*len(f))
        def panel(a,b,c,d,m):
            emitgeo([a,b,c,d],np.array([[0,1,2,3]],dtype='i'),m)
        def box(cx,cy,cz,w,d,h,m):
            emitgeo(A([cx,cy,cz])+CUBE*A([w,d,h]),FACES,m)
        def finish_section(rings,m):
            n=len(rings[0]);a=np.asarray(rings)
            emitgeo(a,grid(len(rings),n,True,False),m)
        for j,car in enumerate(old):
            x,y,z=car[0]
            if not -279.<y<1337.:continue
            total+=1
            material=shell[int(seed.choice(8,p=[.21,.16,.054,.152,.18,.046,.111,.087]))]
            near=-230.<y<744.
            kind=seed.choice(4,p=[.47,.29,.17,.07])
            half=seed.uniform(.853,.947)+.028*(kind==3)
            # Cars sharing a lane keep the driver's initial spacing. Slight
            # variations in roof and deck length distinguish hatchbacks from vans.
            L=seed.uniform(2.162,2.391)+(.164 if kind==3 else .0)
            deck=(.897,.984,1.046,1.067)[kind]+seed.uniform(-.041,.055)
            roof=(1.416,1.57,1.69,2.134)[kind]+seed.uniform(-.053,.066)
            rb=(-.929,-1.251,-1.636,-1.985)[kind]
            y0=(-1.851,-1.957,-2.134,-2.225)[kind]
            front=(1.34,1.445,1.388,1.663)[kind]
            forw=(.489,.58,.641,1.139)[kind]
            rings=[]
            for fy,k,h in [(-L,.843,-.107),(-L+.211,.974,-.039),(-1.374,1.,.028),(.63,1.,.008),(L-.271,.956,-.102),(L,.864,-.183)]:
                w=half*k
                rings.append([(-w*.89,fy,.166),(w*.89,fy,.166),(w,fy,.36),(w,fy,deck+h-.081),
                          (.893*w,fy,deck+h),(-.893*w,fy,deck+h),(-w,fy,deck+h-.081),(-w,fy,.36)])
            finish_section(rings,material)
            for idx in (0,-1):
                cross=rings[idx];ends=[cross[j] for j in [0,1,4,5]]
                if idx==-1:ends.reverse()
                panel(*ends,material)
            a=half*.904;b=half*.739
            def rt(w,y,h):return [(-w,y,h),(w,y,h)]
            B=rt(a,y0,deck-.072);F=rt(a,front,deck-.116);D=rt(b,rb,roof-.091);T=rt(b,forw,roof-.096)
            panel(B[0],D[0],D[1],B[1],glass)
            panel(F[1],T[1],T[0],F[0],glass)
            for i in range(2):
                panel(B[i],F[i],T[i],D[i],glass)
            box(0,(rb+forw)*.5,roof-.053,b*2.086,forw-rb+.163,.106,material)
            if kind==2 or kind==3:
                for k in (-1,1):box(b*k*.843,(rb+forw)*.5,roof+.043,.047,forw-rb-.115,.061,tyre)
            if near and kind!=3 and seed.random()<.415:
                box(0,forw-.462,roof+.0034,b*1.57,.618,.015,glass)
            bright=head[int(seed.integers(3))];rear=red[int(seed.integers(3))]
            for k in (-1,1):
                box(k*.69,L-.01,deck-.296,.405,.232,.177,bright)
                box(k*.682,-L-.013,deck-.223,.416,.136,.183,rear)
                if near:
                    box(k*half*.941,front-.12,deck+.067,.224,.147,.132,material)
                    box(k*.866,L-.178,deck-.299,.076,.237,.063,yellow)
                    box(k*.673,-L-.079,deck-.176,.44,.047,.039,rear)
                    # Unmarked tyres touch the tarmac. The hubs are rotationally
                    # symmetric, so there are no frozen visible spokes on the road.
                    for axle in (-.624*L,.616*L):
                        theta=np.arange(12)*tau/12.
                        rr=.311 if kind<2 else .338
                        for m,radii in ((tyre,[(.104,.978),(.063,1.),(-.094,.992),(-.101,.664)]),
                                         (rim,[(-.099,.636),(-.098,.172),(-.069,.021)])):
                            wheels=[]
                            for off,scale in radii:
                                wheels.append(np.column_stack((np.full(12,k*(half-.106-off)),axle+rr*scale*np.cos(theta),rr*(1.+scale*np.sin(theta)))))
                            finish_section(wheels,m)
            if near:
                box(.0,-L-.014,.496,.427,.035,.161,plate)
                box(.0,L+.012,.472,.81,.041,.199,tyre)
                box(.0,L+.04,.455,.412,.047,.142,plate)
        part=mesh('Fleet / staging',A(verts),A(faces),matlist,indices=np.asarray(mi))
        o.data=part.data;bpy.data.objects.remove(part,do_unlink=True)
        o['new_traffic']=True
    stamp('Swept vehicle silhouettes',total)
