"""Rebake the creature as connected, parent-relative joints in an existing production scene."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import base
from chain import *
import score
NAMES={'A':'六月雪','B':'对视','C':'离塔'}
SOURCE=HERE.parent.parent/'六月雪_v01'/'三维工程'
def quat(m):
    return Matrix(m).to_quaternion()
def poses(o,samples,rotation=True):
    if rotation:
        o.rotation_mode='QUATERNION'
        last=None
        for t,q in samples:
            z=quat(q)
            if last is not None and z.dot(last)<0.:z.negate()
            o.rotation_quaternion=z
            o.keyframe_insert(data_path='rotation_quaternion',frame=fr(t));last=z
    else:keys(o,'location',samples)
def bind(o,parent,center,where):
    o.animation_data_clear()
    o.parent=parent
    o.matrix_parent_inverse=Matrix.Translation(-V(center))
    o.location=V(where)
    o.scale=(1,1,1)
    o.rotation_mode='QUATERNION';o.rotation_quaternion=(1,0,0,0)
def pivot(name,col,sz):
    o=bpy.data.objects.new(name,None);col.objects.link(o)
    o.empty_display_type='PLAIN_AXES';o.empty_display_size=sz
    return o
def hinges(animal,alltimes,core):
    objects=bpy.context.scene.objects
    for side in [-1,1]:
        pts=animal.front[(1+side)//2]
        letter='W' if side<0 else 'E'
        parent=core;center=CHEST
        data=[animal.fore(side,t) for t in alltimes]
        for j in range(4):
            o=objects['Front / '+letter+'%02d / axis'%j]
            bind(o,parent,center,pts[j])
            poses(o,[(t,r[j] if j==0 else r[j-1].T@r[j]) for t,(_,r,e) in zip(alltimes,data)])
            o['bone_length']=float(np.linalg.norm(pts[j+1]-pts[j]))
            parent=o;center=pts[j]
        shoe=objects['01.4  /  '+letter+' metatarsus']
        bind(shoe,parent,center,pts[-1])
        poses(shoe,[(t,r[-1].T@e) for t,(_,r,e) in zip(alltimes,data)])
        # Slight, staggered flex at the knuckles between the grip and the first unweighted frame.
        for j in range(4):
            part=objects['Grip / '+letter+str(j+1)]
            if animal.film=='C':
                part.animation_data_clear()
                keys(part,'rotation_euler',[(t,air.claw_angles(side,j,t)) for t in alltimes])
            else:
                ad=part.animation_data
                orig=list(fcurves(part)) if ad and ad.action else []
                curves=[]
                for t in alltimes:
                    xyz=A([next((fc.evaluate(fr(t)) for fc in orig if fc.data_path=='rotation_euler' and fc.array_index==a),0.) for a in range(3)])
                    if animal.film=='A' and side<0:
                        import grasp
                        xyz=grasp.grasp(t,j)
                        k=0.
                    elif animal.film=='B':
                        k=pulse(12.41+.096*j,13.7+.091*j,15.54+.064*j,t)
                    else:k=pulse(6.47+.064*j,7.74+.063*j,9.22+.077*j,t)
                    xyz[0]+=radians(.76*k)
                    xyz[2]+=radians(.71*k*((-1)**j))
                    curves.append((t,xyz))
                part.animation_data_clear();keys(part,'rotation_euler',curves)
                if animal.film=='A' and side<0:grasp.pinch(part,j,alltimes)
    for i,p in enumerate(animal.rear):
        parent=core;center=CHEST
        data=[animal.back(i,t) for t in alltimes]
        for j in range(5):
            o=objects['Hind / %d.%d / axis'%(i+1,j+1)]
            bind(o,parent,center,p[j])
            poses(o,[(t,r[j] if j==0 else r[j-1].T@r[j]) for t,(q,r) in zip(alltimes,data)])
            o['bone_length']=float(np.linalg.norm(p[j+1]-p[j]))
            parent=o;center=p[j]
        toe=objects.get('Hind / anchor '+str(i))
        if not toe:
            toe=pivot('Hind / anchor '+str(i),parent.users_collection[0],6)
            for k in range(2):
                idx=2*i+k
                barb=objects['Hind / barb'+('.%03d'%idx if idx else '')]
                bind(barb,toe,p[-1],(0,0,0))
        bind(toe,parent,center,p[-1])
        def settle(t):
            f=at(animal.score.drive,t-.49-.067*i)
            return R(8.7*f+16.4*at(animal.score.fly,t-.19*i),(-1)**i*2.61*f,.86*at(animal.score.air,t-.19*i))
        poses(toe,[(t,settle(t)) for t in alltimes[::2]])
    stamp('28 constant-length limb joints and eight claws')
def abdomen(animal,times,core):
    objects=bpy.context.scene.objects
    spine=animal.score.abdomen()
    centers=A([[-26.,883.,322.]+unit([-.47,.92,-.52])*351.*(i/7)+A([0.,0.,-33*(i/7)**2]) for i in range(8)])
    previous=core;pcenter=CHEST
    for i,row in enumerate(spine):
        if i==0:
            ring=objects['02.3 • abdomen / pivot']
            atpoint=A([7.,848.,350.])
        else:
            ring=pivot('02.3 • annulus %02d / 柔性腹节'%i,previous.users_collection[0],9)
            atpoint=.5*(centers[i-1]+centers[i])
        bind(ring,previous,pcenter,atpoint)
        poses(ring,[(t,Rv(at(row,t))) for t in times])
        for name in ['Abdominal plate %02d','Down / segment %02d']:
            bind(objects[name%i],ring,atpoint,(0,0,0))
        previous=ring;pcenter=atpoint
    stamp('8 articulated abdominal rings')
def antenna(animal,sign,neck,times):
    W=sign<0;letter='W' if W else 'E'
    joint=bpy.data.objects['Antenna / '+letter]
    root=A(joint.location)
    rootrot,flex=animal.score.antenna(sign)
    joint.animation_data_clear()
    def stance(t):
        # The leading flagellum scissors forward as the thorax approaches the forewing.
        # Preserve room for the lateral comb, including at maximum turn and full flight extension.
        g=0.;m=Rv(at(rootrot,t))
        if W and animal.film=='B':
            g=smooth(12.49,14.12,t)-.22*smooth(14.62,15.52,t)-.68*smooth(16.72,18.83,t)
            m=R(7.8*g,0.,9.87*g)@m
        if W and animal.film=='C':
            g=smooth(14.31,15.84,t)+.251*pulse(16.15,17.19,17.91,t)-.39*smooth(18.48,20.1,t)
            m=R(5.58*g,0.,7.43*g)@m
        return m
    poses(joint,[(t,stance(t)) for t in times])
    # A single bending field operates on the shaft, barbs, their fine hairs and each node.
    # Rotate distal stations first about the rest centreline, with C1 fades between joints.
    g=bpy.data.node_groups.new('Antenna flexure / '+letter,'GeometryNodeTree')
    g.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    g.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    def node(n,x,y):
        v=g.nodes.new(n);v.location=(x,y);return v
    start=node('NodeGroupInput',-1310,211);end=node('NodeGroupOutput',1221,211)
    pos=node('GeometryNodeInputPosition',-1320,-202).outputs[0]
    dist=node('ShaderNodeVectorMath',-1120,-432);dist.operation='DISTANCE';put(dist.inputs[0],pos);put(dist.inputs[1],root)
    zz=pos
    stems=([[-17,-8,42],[-53,-18,93],[-108,-27,141],[-149,-30,168],[-173,-31,175]] if W else
           [[30,9,31],[72,19,55],[109,22,62],[139,25,55],[160,23,39]])
    for i in reversed(range(5)):
        loc=root+A(stems[i]);m=np.linalg.norm(loc-root)
        u=599-i*361
        amt=node('ShaderNodeMapRange',u,-392);amt.interpolation_type='SMOOTHERSTEP'
        put(amt.inputs['Value'],dist.outputs['Value'])
        put(amt.inputs['From Min'],m-10.4);put(amt.inputs['From Max'],m+10.4)
        rot=node('ShaderNodeVectorMath',u,-175);rot.operation='SCALE'
        put(rot.inputs['Scale'],amt.outputs[0])
        keys(rot.inputs[0],'default_value',[(t,np.deg2rad(at(flex[i],t))) for t in times])
        shift=node('ShaderNodeVectorRotate',u,92);shift.rotation_type='EULER_XYZ'
        put(shift.inputs['Vector'],zz);put(shift.inputs['Center'],loc);put(shift.inputs['Rotation'],rot.outputs[0])
        zz=shift.outputs[0]
    mod=node('GeometryNodeSetPosition',938,200);put(mod.inputs[0],start.outputs[0])
    put(mod.inputs['Position'],zz);put(end.inputs[0],mod.outputs[0])
    for ob in joint.children:
        assert ob.location.length<.001,ob.name
        v=ob.modifiers.new('Bending / '+letter,'NODES');v.node_group=g
    stamp('Antenna',letter,len(joint.children),'deformed groups')
def motion(animal,times):
    score=animal.score;objects=bpy.context.scene.objects
    core=objects['02.1 • thorax / flight muscles']
    core.animation_data_clear()
    poses(core,[(t,animal.core(t)[0]) for t in times],False);poses(core,[(t,animal.core(t)[1]) for t in times])
    neck=objects['02.2 • head / cervical pivot']
    neck.animation_data_clear()
    # Head stabilises against trunk roll, and is free to look before the bank.
    poses(neck,[(t,animal.core(t)[1].T@Rv(at(score.gaze,t))) for t in times])
    stamp('Thorax and stabilised head')
    antenna(animal,-1,neck,times[::2]);antenna(animal,1,neck,times[::2])
    abdomen(animal,times[::2],core)
    hinges(animal,times,core)
    return core
