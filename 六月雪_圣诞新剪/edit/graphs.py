"""Explicit workbench plans; paths are relative to project root."""
from pathlib import Path
import json
R=Path(__file__).resolve().parents[1]
for name,width,text,dest in [('draft',540,'en','review/draft.mp4'),('reels',1080,'en','成片/六月雪_圣诞新剪_英文版.mp4'),('clean',1080,'','成片/六月雪_圣诞新剪_无字版.mp4')]:
    h=width*16//9
    inp=[f'work/flight{width}.nut','work/bells_and_air.wav']
    g=['[0:v]settb=1/24,setpts=N,format=rgb24[base]']
    last='base'
    if text:
        for k,(start,end,nfade) in enumerate([(0,84,6),(108,182,7)]):
            inp.append(f'edit/type/{text}-{k}.png')
            scaletxt=f'scale={width}:{h}:flags=lanczos,' if width!=1080 else ''
            g.append(f'[{2+k}:v]{scaletxt}format=rgba,loop=loop=287:size=1:start=0,settb=1/24,setpts=N,fade=t=out:s={end-nfade}:n={nfade}:alpha=1[t{k}]')
            g.append(f"[{last}][t{k}]overlay=x=0:y=0:format=rgb:alpha=straight:enable='between(n,{start},{end-1})':eof_action=pass:repeatlast=0[c{k}]")
            last=f'c{k}'
    g+=[f'[{last}]scale={width}:{h}:flags=lanczos+accurate_rnd+full_chroma_int:in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,setsar=1,setparams=range=limited:colorspace=bt709:color_primaries=bt709:color_trc=bt709[vout]',
        '[1:a]aresample=48000,atrim=start_sample=0:end_sample=576000,asetpts=PTS-STARTPTS[aout]']
    graph=f'filtergraphs/{name}.ffgraph'
    (R/graph).write_text(';\n'.join(g)+'\n',encoding='utf-8')
    args=['-preset','medium' if width==540 else 'slow','-crf','15.0' if width==540 else '14.5','-profile:v','high','-level:v','4.2','-g','48','-keyint_min','12','-force_key_frames','4.5','-bf','3','-threads','10','-x264-params','aq-mode=3:aq-strength=0.88:deblock=-1,-1:psy-rd=1.0,0.04','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-video_track_timescale','24000','-maxrate','30M','-bufsize','48M','-map_metadata','-1','-map_chapters','-1']
    plan=dict(version=1,inputs=inp,filtergraph=graph,output=dest,work_dir=f'review/{name}',video_map='[vout]',audio_map='[aout]',video=dict(codec='libx264',args=args,pixel_format='yuv420p',fps='24',width=width,height=h),audio=dict(codec='aac',args=['-b:a','256k','-ac','2'],sample_rate=48000),validation=dict(duration=12,duration_tolerance=.027,codec='h264',profile='100',pixel_formats=['yuv420p'],lufs=-16,true_peak=-1.3,loudness_range=11))
    (R/f'render-{name}.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

