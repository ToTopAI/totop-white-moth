"""Reopen each native scene and audit the saved data, asset hierarchy and flight controls."""
from pathlib import Path
import bpy,sys
import json
ROOT=Path(__file__).resolve().parent
QC=ROOT.parent/'制作记录'
OUT=ROOT.parent/'工作'
def inspect(name,proof=False):
    file=ROOT/(name+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False)
    scene=bpy.context.scene
    animal=next(c for c in bpy.data.collections if 'Arctia nivis' in c.name)
    rig=animal.all_objects['SILKMOTH / rig']
    wing=[m for m in animal.all_objects if ' / down & membrane' in m.name and m.type=='MESH']
    imgs=[im.name for im in bpy.data.images if im.source=='FILE' and im.type=='IMAGE']
    assert all(bpy.data.images[n].packed_file for n in imgs)
    assert len(wing)==4 and 'Ivory.png' in imgs
    assert (len(imgs)==1 if proof else ('rooms.png' in imgs and len(imgs)>=5))
    assert len([ob for ob in animal.all_objects if 'bone_length' in ob.keys()])==28
    assert all(m.name in animal.all_objects for m in list(scene.objects) if m.name in ('Eye L','Eye R','Antenna / W','Antenna / E'))
    assert len([m for m in animal.all_objects if m.name in ('Eye L','Eye R','Antenna / W','Antenna / E')])==4
    assert not any(obj.type in ('CAMERA','LIGHT') for obj in animal.all_objects)
    info={'scene':scene.name,'file':file.name,'bytes':file.stat().st_size,'objects':len(scene.objects),'creature':len(animal.all_objects),
          'wings':{obj.name:len(obj.data.shape_keys.key_blocks)-1 for obj in wing},
          'strands':sum(len(m.data.curves) for m in animal.all_objects if m.type=='CURVES'),
          'creature_vertices':sum(len(m.data.vertices) for m in animal.all_objects if m.type=='MESH'),
          'images':imgs,'frames':scene.frame_end,'fps':scene.render.fps,'master_camera':scene.camera.name,
          'constant_length_links':28,'towers_and_sections':scene.get('constructed_towers',0),'architectural_solids':scene.get('architectural_solids',0),'glazing_and_reveals':scene.get('glazing_and_reveals',0),'markers':{str(m.frame):m.name for m in scene.timeline_markers}}
    def location(f):
        scene.frame_set(f)
        return rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world.translation.copy()
    if proof:
        assert animal.asset_data
        assert location(1).length<.01 and location(373).length<.01 and location(462).length<.01
        assert rig.animation_data.nla_tracks[0].mute
        assert scene.render.resolution_x==1920
        assert len([m for m in scene.objects if m.type=='CAMERA'])==3
    else:
        assert scene.render.resolution_x==1080 and scene.render.resolution_y==1920
        assert scene.render.fps==24
        assert scene.frame_end==(432 if name=='对视' else 576)
        if name=='离塔':
            position=location(452)
            assert position.length>1700. and position.z>1540.
    print(name,info['creature'],info['strands'],info['images'],info['frames'],'OK',flush=True)
    if proof and '--proof' in sys.argv:
        scene.frame_set(1)
        scene.cycles.device='CPU'
        scene.cycles.denoising_use_gpu=False
        scene.cycles.samples=13
        scene.cycles.adaptive_min_samples=5
        scene.cycles.adaptive_threshold=.045
        scene.render.resolution_percentage=46
        scene.render.filepath=str(OUT/'test'/'specimen001.png')
        bpy.ops.render.render(write_still=True)
    return info
if __name__=='__main__':
    if '--asset' in sys.argv:
        inspect('白蛾_模型',True)
    else:
        data={n:inspect(n,n=='白蛾_模型') for n in ['六月雪','对视','离塔','白蛾_模型']}
        (QC/'工程检查.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
