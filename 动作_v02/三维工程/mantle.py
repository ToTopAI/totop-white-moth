"""A lower profile for the wet body. The palps and coat respond to the same change of bearing as the rest."""
from animate import *
from lepidoptera import local,HR
from score import hit,glide
def palps(scene,neck,s,tt):
    pressure=s.air*.66+s.load[:,3]*.71
    # The lateral samples of the air are paired with the leading antenna. Settles after the head turns.
    dr=s.flick*.37
    t=score.T
    if s.film=='A':
        dr+=hit(t,15.62,16.22,16.84)*4.7+hit(t,18.56,19.19,20.28)*2.3
    elif s.film=='B':
        dr+=hit(t,12.344,12.81,13.63)*4.61+hit(t,14.11,14.661,15.713)*7.4
    else:dr=dr*.57-11.*glide(t,10.17,13.31)
    for side in (-1,1):
        nm='L' if side<0 else 'R'
        q=local([side*17,-29,-17])
        h=pivot('02.4 / Labial palp '+nm,neck.users_collection[0],4.)
        bind(h,neck,A(neck.location),q)
        children=[scene.objects['Palps '+nm]]
        for k in range(19):
            j=k+19*(side>0)
            children.append(scene.objects['Palpal fuzz'+('.%03d'%j if j else '')])
        for o in children:
            assert o.location.length<.002
            bind(o,h,q,(0,0,0))
        action=score.follow(score.vec(pressure*.774-dr*.374,.37*s.drag[:,5],dr*side),.473 if side<0 else .765,.701)
        poses(h,[(t,HR@Rv(at(action,t))@HR.T) for t in tt])
def comb(s,tt):
    # Rather than a repeated per-object sine, add a coherent drag field at the free tips only.
    accel=s.drag
    vector=score.vec(-.072*accel[:,0]+.237*accel[:,4],-.11*accel[:,1]+.197*accel[:,3],-.079*accel[:,2]-.081*accel[:,4])
    gust=s.flap[:,0]
    delta=score.follow(vector+score.vec(.29*gust,-.31*gust,.132*gust),.433,.734)
    for g in bpy.data.node_groups:
        if not g.name.startswith('Wind /'):continue
        factor=.25 if 'vellus' in g.name else .53 if 'upright' in g.name else 1.
        bend=next(n for n in g.nodes if n.bl_idname=='GeometryNodeSetPosition')
        prior=bend.inputs['Offset'].links[0].from_socket
        weight=next(n for n in g.nodes if n.type=='MATH' and n.operation=='POWER')
        amp=next(n for n in g.nodes if n.type=='MATH' and n.operation=='MULTIPLY')
        amp.inputs[1].default_value*=.619
        node=g.nodes.new('ShaderNodeVectorMath');node.operation='SCALE';node.location=(-211,-698)
        put(node.inputs['Scale'],weight.outputs[0])
        keys(node.inputs[0],'default_value',[(t,factor*at(delta,t)) for t in tt])
        addn=g.nodes.new('ShaderNodeVectorMath');addn.operation='ADD';addn.location=(124,-411)
        put(addn.inputs[0],prior);put(addn.inputs[1],node.outputs[0]);put(bend.inputs['Offset'],addn.outputs[0])
def cuticles(scene):
    import base
    prior=base.COL
    fabric=next(m for m in bpy.data.materials if 'velvet · silver' in m.name)
    g=np.random.default_rng(23597)
    for o in list(scene.objects):
        if not o.name.startswith('Hind / ') or 'rounded joint' not in o.name:continue
        me=o.data;P=np.empty((len(me.vertices),3),'f')
        me.vertices.foreach_get('co',P.ravel())
        c=(P.max(0)+P.min(0))*.5;r=float(np.max(P.max(0)-c))
        amt=int(r*411);radial=unit(g.normal(size=(amt,3)))
        surface=radial*r*.914
        lead=unit(radial*.462+np.array([-.12,.49,-.83]))
        tip=lead*g.uniform(.287,.652,(amt,1))*r
        verts=c+np.stack([surface,1.148*surface+.31*tip,1.171*surface+.69*tip,1.063*surface+tip],axis=1)
        base.COL=o.users_collection[0]
        obj=hair('Setae • joint crease',verts,r*g.uniform(.014,.047,(amt,1))*A([.58,1.,.671,.014]),fabric,None)
        obj.parent=o.parent;obj.matrix_parent_inverse=o.matrix_parent_inverse.copy()
        obj.matrix_basis=o.matrix_basis.copy()
    base.COL=prior
def apply(scene,film):
    s=score.Score(film)
    tt=np.arange(-.4,scene.frame_end/24+.501,1./12)
    neck=scene.objects['02.2 • head / cervical pivot']
    neck.scale=(.921,.936,.945)
    palps(scene,neck,s,tt)
    mouth=scene.objects['Labrum'].data
    points=np.empty((len(mouth.vertices),3),'f')
    mouth.vertices.foreach_get('co',points.ravel())
    center=local([0,-45,-30])
    points[:]=center+(points-center)*(.704,.584,.698)
    mouth.vertices.foreach_set('co',points.ravel())
    mouth.update()
    comb(s,tt)
    cuticles(scene)
    for o in scene.objects:
        if o.name.startswith('Orbital guard') or o.name.startswith('Brow '):
            n=len(o.data.curves)
            k=len(o.data.position_data)
            pts=np.empty(k*3,'f')
            o.data.position_data.foreach_get('vector',pts)
            q=pts.reshape(n,-1,3)
            q[:]=q[:,:1]+1.169*(q-q[:,:1])
            o.data.position_data.foreach_set('vector',pts)
            o.data.update_tag()
    for m in bpy.data.materials:
        if not m.name.startswith('02  |') or not m.node_tree:continue
        nt=m.node_tree
        for n in list(nt.nodes):
            if n.type!='BSDF_PRINCIPLED':continue
            if 'horn · distal' in m.name:
                n.inputs['Coat Weight'].default_value=.6
                n.inputs['Coat Roughness'].default_value=.146
            elif 'compound eye' in m.name:
                n.inputs['Coat Roughness'].default_value=.143
                n.inputs['Coat Weight'].default_value=.386
                n.inputs['Metallic'].default_value=.248
            elif any(k in m.name for k in ['crease','ivory','chitin','flagellum','orbital rim']):
                tc=new(nt,'TexCoord').outputs['Object']
                normal=new(nt,'NewGeometry').outputs['Normal']
                rough=noise(nt,vecn(nt,'MULTIPLY',tc,(1.1,.937,.357)),.659,5,.692,.341)
                vein=remap(nt,rough,.294,.732,.386,1.088)
                tone=n.inputs['Base Color']
                src=tone.links[0].from_socket if tone.is_linked else tuple(tone.default_value[:3])
                put(tone,vecn(nt,'MULTIPLY',src,vein))
                put(n.inputs['Roughness'],remap(nt,rough,.28,.61,.527,.263))
                put(n.inputs['Normal'],bump(nt,rough,.247,.182,normal))
                n.inputs['Coat Weight'].default_value=.146
                n.inputs['Coat Roughness'].default_value=.251
            elif 'guard hairs' in m.name or 'silver shadow' in m.name:
                n.inputs['Roughness'].default_value=.478
                n.inputs['Sheen Weight'].default_value=.137
                n.inputs['Specular IOR Level'].default_value=.32
                tc=new(nt,'TexCoord').outputs['Object']
                rough=noise(nt,tc,.131,3,.676,.334)
                patina=remap(nt,rough,.311,.71,.592,1.219)
                tone=n.inputs['Base Color'];src=tone.links[0].from_socket
                put(tone,vecn(nt,'MULTIPLY',src,patina))
        output=next(x for x in nt.nodes if x.type=='OUTPUT_MATERIAL')
        # Arrange additional nodes in the material editor without changing links.
        branch=output.inputs[0].links[0].from_socket
        nt.nodes.remove(output);finish(m,branch)
    # Transitions through a shallow focus plane as the drop releases.
    if film=='A':
        from cinematography import curve
        lens=[(7.29,79.),(7.76,83.7),(8.26,85.25),(8.75,83.1),(9.31,76.2),(9.99,65.6),
              (10.46,58.3),(10.99,51.4),(11.55,44.24),(12.12,37.81),(12.77,32.28),
              (13.19,28.98),(13.84,24.97),(14.56,21.55),(15.25,19.86),(15.93,20.)]
        for fc in fcurves(scene.camera.data):
            if fc.data_path!='lens':continue
            for k in fc.keyframe_points:
                t=(k.co[0]-1.)/24.
                if 7.29<t<15.25:
                    u=smooth(7.29,7.79,t)*(1.-smooth(14.79,15.25,t))
                    k.co[1]=k.co[1]*(1.-u)+curve(lens,t)*u
            fc.update()
        dof=scene.camera.data.dof
        for fc in fcurves(scene.camera.data):
            if not fc.data_path.endswith('focus_distance'):continue
            for k in fc.keyframe_points:
                f=k.co[0]
                if 17.<f<25.:
                    a=smooth(17.94,24.39,f)
                    k.co[1]=1./((1.-a)/711.+a/.682)
                    k.interpolation='LINEAR'
            fc.update()
    stamp('Palps, compound eye and damp body response.')
