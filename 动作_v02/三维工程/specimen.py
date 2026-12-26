"""Make the animation-ready moth asset by appending only the animal from the flight scene.
Run under Blender 5.2 in background, saved file needs neither add-ons nor external caches.
"""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from base import *
from mathutils import Matrix
def mount():
    scene=setup()
    scene.name='Arctia nivis • 白蛾｜模型 02'
    scene['film']='C'
    scene['notes']='只需追加 02 白蛾集合。将它移到新位置，请操作 MOTH_MASTER。细节见文本编辑器中的 使用说明。'
    with bpy.data.libraries.load(str(HERE/'离塔.blend'),link=False) as (src,dst):
        dst.collections=[n for n in src.collections if n.startswith('02  |')]
    assert len(dst.collections)==1
    animal=dst.collections[0]
    scene.collection.children.link(animal)
    rig=animal.all_objects['SILKMOTH / rig']
    parent=bpy.data.objects.new('MOTH_MASTER • 移动与整体缩放',None)
    animal.objects.link(parent)
    parent.empty_display_type='CIRCLE'
    parent.empty_display_size=245.
    parent.show_name=True
    parent['units']='1 Blender unit = 1 metre. In the rest pose the wings span about 2.25 km.'
    parent['usage']='用这个空物体移动和缩放整只白蛾。下层 SILKMOTH / rig 的非线性动画轨道保留原片飞行路线，默认静音。'
    # Put the roots at the origin and keep the pose tracks. The trajectory is opt-in.
    rig.parent=parent
    rig.matrix_parent_inverse=Matrix.Translation((0,-795.,-340.))
    ad=rig.animation_data
    action=ad.action
    slot=ad.action_slot
    ad.action=None
    ad.use_nla=True
    track=ad.nla_tracks.new()
    track.name='C • 离塔飞行路线｜取消静音启用'
    strip=track.strips.new('Path / Flight',round(action.frame_range[0]),action)
    if slot:strip.action_slot=slot
    strip.name='C | original path'
    strip.extrapolation='HOLD'
    track.mute=True
    rig.rotation_mode='QUATERNION'
    rig.rotation_quaternion=(1,0,0,0)
    rig.location=(0.,795.,340.)
    animal.asset_mark()
    animal.asset_data.description='白蛾，含胸腹、复眼、双触角、四翅、六足、卷爪与起飞动作。MOTH_MASTER 位于原点。'
    for tag in ['白蛾','Arctia nivis','animated','creature','巨物']:animal.asset_data.tags.new(tag)
    ov=collection('00  |  Studio • 展台（不随模型导入）')
    world=bpy.data.worlds.new('Nocturnal studio')
    scene.world=world
    nt=world.node_tree
    if nt is None:
        world.use_nodes=True
        nt=world.node_tree
    nt.nodes.clear()
    # Low blue-black sweep across the studio background.
    ray=new(nt,'TexCoord').outputs['Generated']
    z=new(nt,'SeparateXYZ',Vector=ray).outputs['Z']
    tone=mix(nt,remap(nt,z,-.35,.44),(.003,.007,.014),(.024,.045,.079))
    bg=new(nt,'Background',Color=tone,Strength=.82).outputs[0]
    fill=new(nt,'Background',Color=(.136,.186,.277),Strength=.41).outputs[0]
    shader=blend(nt,new(nt,'LightPath').outputs['Is Camera Ray'],fill,bg)
    o=nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(shader,o.inputs['Surface'])
    for name,pos,target,power,color,size,depth in [
       ('Key / pearl',(-1600.,-1654.,2155.),(-180.,-49.,172.),36511600.,(.777,.855,1.),1476.,592.),
       ('Back / moon',(1282.,1558.,1711.),(34.,-101.,121.),52320200.,(.62,.79,1.),1620.,923.),
       ('Narrow / eye',(531.,-916.,173.),(146.,-235.,29.),4726518.,(1.,.913,.817),671.,51.),
       ('Return / shoulder',(-370.,-744.,-650.),(0.,-.5,0.),1600042.,(1.,.674,.389),641.,216.),
       ('Fill / low',(1740.,-455.,-1200.),(343.,0.,-86.),6210030.,(.601,.759,1.),1129.,280.)]:
        l=light(name,pos,target,power,color,size,rect=depth)
        l.data.specular_factor=.84
    def lens(name,co,pt,lens):
        cam=obj(name,bpy.data.cameras.new(name+' • 36mm'),origin=co)
        cam.rotation_euler=(V(pt)-V(co)).to_track_quat('-Z','Y').to_euler()
        d=cam.data;d.sensor_fit='HORIZONTAL';d.sensor_width=36.;d.lens=lens
        d.clip_start=.09;d.clip_end=18000.
        return cam
    cam=lens('I • 形体 / Whole',(-128.,-3155.,135.),(-12.,0.,249.),43.)
    lens('II • 近景 / Face',(441.,-757.,96.),(98.,-107.,39.),61.)
    lens('III • 侧后 / Profile',(2290.,1340.,412.),(4.,-4.,78.),34.)
    scene.view_settings.exposure=.555
    scene.camera=cam
    for t,title in [(0,'I • 落足'),(4.84,'II • 松爪'),(11.8,'III • 立翅'),(15.32,'IV • 下拍'),(18.57,'V • 收翅')]:
        scene.timeline_markers.new(title,frame=round(fr(t)))
    scene.render.resolution_x=1920
    scene.render.resolution_y=1320
    scene.render.use_motion_blur=False
    scene.cycles.samples=96;scene.cycles.adaptive_threshold=.019;scene.cycles.adaptive_min_samples=12
    scene.render.filepath='//../制作记录/白蛾_展台_'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB';scene.render.image_settings.color_depth='8'
    scene.frame_set(1)
    bpy.context.view_layer.update()
    for ob in bpy.context.selected_objects:ob.select_set(False)
    parent.select_set(True)
    bpy.context.view_layer.objects.active=parent
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.clip_start=.02;sp.clip_end=19000.;sp.overlay.show_overlays=False
                sp.shading.type='SOLID';sp.shading.color_type='MATERIAL'
                sp.region_3d.view_perspective='CAMERA'
                sp.region_3d.view_location=(0.,0.,170.)
                sp.region_3d.view_distance=2750.
                sp.region_3d.view_camera_zoom=13
    for f in [1,271,373,452,1]:
        scene.frame_set(f);bpy.context.view_layer.update()
        assert rig.matrix_world.translation.length<.001
    track.mute=False
    rig.update_tag()
    scene.frame_set(451);bpy.context.view_layer.update()
    scene.frame_set(452);rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    assert rig.evaluated_get(dg).matrix_world.translation.length>1400.
    track.mute=True
    rig.update_tag()
    rig.location=(0.,795.,340.);rig.rotation_quaternion=(1,0,0,0)
    scene.frame_set(2);scene.frame_set(1);rig.update_tag(refresh={'OBJECT'});bpy.context.view_layer.update()
    assert rig.matrix_world.translation.length<.001
    txt=bpy.data.texts.new('使用说明 • 白蛾')
    txt.write('''白蛾    Arctia nivis

这里单独保留《离塔》的白蛾。单位为米，1 帧是展翅姿态，1–576 帧有完整动作。
“文件 > 追加 > 白蛾_模型.blend > Collection” 里选择 02 开头、带 Arctia nivis 的顶层集合即可整体复用。
控制物体 MOTH_MASTER 的原点位于胸部附近。用它移动、旋转、等比缩放全身。
SILKMOTH / rig 的 NLA 轨道默认静音，保留原地扇翅与六足动作。取消该轨道静音可恢复原片世界位移。
胸部带动翅根和髋，两个触角各有五段弯曲控制。八节腹片和足节按父子关系联动，翅膜用形态键保存延迟回弹。
展台提供正面、头部和背面三台相机。只追加白蛾集合即可排除灯光和相机。
''')
    bpy.ops.file.pack_all()
    assert len([ob for ob in animal.all_objects if ob.type in ('LIGHT','CAMERA')])==0
    out=HERE/'白蛾_模型.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    print('Specimen',len(animal.all_objects),'objects',len(bpy.data.images),'images',out.stat().st_size,flush=True)
    return scene
if __name__=='__main__':mount()
