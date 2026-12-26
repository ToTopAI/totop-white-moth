"""Load the three packed original projects and reauthor the animation. Never write to the original directory."""
import os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from animate import *
import membrane, json
def reset(film):
    base.S=bpy.context.scene
    s=base.S
    s.name=NAMES[film]+' • 02'
    s['motion']='02 / 静止时着地的足钩保持位置。由胸带动翅根和髋，腿节等长。触角与腹端按惯性弯曲。'
    s.render.filepath='//../工作/'+('' if film=='A' else film+'_')+'render/direct_'
    s.render.engine='CYCLES'
    s.render.resolution_percentage=100
    s.cycles.samples=144
    s.cycles.adaptive_threshold=.018
    s.cycles.adaptive_min_samples=16
    s.cycles.use_adaptive_sampling=True
    s.cycles.use_denoising=True
    s.render.use_motion_blur=True
    s.render.motion_blur_shutter=.436
    bpy.context.preferences.filepaths.save_version=0
    s.frame_set(1)
    return s
def run(film,version,stage):
    origin=SOURCE/(NAMES[film]+'.blend')
    bpy.ops.wm.open_mainfile(filepath=str(origin),load_ui=False)
    s=reset(film);stamp('Loaded',film,stage)
    disabled=[]
    for o in s.objects:
        if o.type=='CURVES':
            for m in o.modifiers:
                if m.show_viewport:
                    m.show_viewport=False;disabled.append(m)
    a=Animal(film)
    times=np.arange(-10,s.frame_end+12,1.)/24.
    body=motion(a,times)
    if film=='A':
        import scallop
        scallop.soften(s)
    elif film=='C':
        import scallop
        scallop.silk(s)
    membrane.flutter(a,body,times)
    if a.danger:raise ValueError(a.danger[0])
    if stage!='check':
        import powders
        powders.apply(a,s)
        if stage!='rig':
            import district
            district.rebuild(a,s)
            if film=="A":
                import grasp
                grasp.rephase(s)
            import lacquer
            lacquer.apply(s,film)
            import seating
            seating.seat(s,film)
            if film=='A':
                import meniscus
                meniscus.dress(s)
            if film=='C':
                import wash
                wash.dress(s)
            import fitout
            fitout.dress(s,film)
    for m in disabled:m.show_viewport=True
    s.frame_set({'A':410,'B':346,'C':239}[film])
    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:obj.select_set(False)
    s.view_layers[0].objects.active=body
    for sc in bpy.data.screens:
        for area in sc.areas:
            if area.type=='VIEW_3D':
                vp=area.spaces.active
                vp.overlay.show_overlays=False;vp.region_3d.view_perspective='CAMERA'
                vp.shading.type='SOLID';vp.shading.color_type='MATERIAL'
                vp.clip_end=24000
    out=HERE/(NAMES[film]+version+'.blend')
    bpy.ops.file.pack_all()
    stamp('Packing',len(s.objects),str(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    stamp('Saved',out.stat().st_size)
if __name__=='__main__':
    films,version,stage=sys.argv[sys.argv.index('--')+1:]
    for film in films:run(film,'' if version=='MASTER' else version,stage)
