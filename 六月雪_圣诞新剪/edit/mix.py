"""Rebalance the project's own ten recorded/rendered stems against the source picture.
The Christmas cue is a single contiguous excerpt, with an 80 ms pickup on the first chime.
"""
import numpy as np, soundfile as sf, json, re, subprocess, shutil
from pathlib import Path
from scipy.signal import butter, sosfiltfilt
from scipy.ndimage import maximum_filter1d, gaussian_filter1d,uniform_filter1d
R=Path(__file__).resolve().parents[1]
ST=R/'../动作_v02/三维工程/声音'
W=R/'work'; RATE=48000; D=12; L=D*RATE
t=np.arange(L)/RATE
db=lambda d:10**(np.asarray(d)/20.)
def ease(a,b,x):
    q=np.clip((x-a)/(b-a),0.,1.)
    return q*q*(3-2*q)
def env(rows,x=t):
    a,b=np.array(rows).T
    return db(np.interp(x,a,b))[:,None]
def get(n):
    x,sr=sf.read(ST/(n+'.wav'),always_2d=True)
    assert sr==RATE and x.shape[1]==2
    return x
def band(x,hp,lp=None):
    if hp:x=sosfiltfilt(butter(2,hp,fs=RATE,btype='highpass',output='sos'),x,axis=0)
    if lp:x=sosfiltfilt(butter(2,lp,fs=RATE,btype='lowpass',output='sos'),x,axis=0)
    return x
def place(n,pos,cue,dur,gain,fade=(.03,.24),hp=38,lp=14800,pan=0.,drift=0.,speed=1.):
    # All times relative to the output, no shift of the source mix across the edit.
    s=get(n);start=round(pos*RATE); sel=np.arange(round(dur*RATE))
    z=sel/RATE
    addr=cue*RATE+speed*sel
    data=np.column_stack([np.interp(addr,np.arange(len(s)),ch,left=0.,right=0.) for ch in s.T])
    data=band(data,hp,lp)
    fg=ease(0.,fade[0],z)*ease(dur,dur-fade[1],z)
    theta=(1.+pan+drift*z/dur)*np.pi*.25
    data*=np.column_stack((np.cos(theta),np.sin(theta)))*(fg*db(gain)*np.sqrt(2.))[:,None]
    a=np.zeros((L,2))
    mask=(start+sel>=0)&(start+sel<L)
    a[start+sel[mask]]=data[mask]
    return a
music=place('Jingle_Bells_1888',0.,11.905,12.,0.,(.008,.166),24,None)
music*=env([(0,-.75),(.15,-1.15),(.44,-1.9),(.91,-.22),(1.34,-.44),(3.54,-.42),
            (4.4,-.04),(5.2,-1.15),(5.96,-.12),(6.61,-.08),(7.43,-.82),(8.17,-.3),
            (8.82,-.36),(9.19,-1.07),(9.74,-.2),(10.23,.24),(10.74,.18),(11.85,-1.15)])
a=place('June_Snow_Mix',0.,19.5,4.5,-5.65,(.014,.15),31,15400)
a*=env([(0,.13),(.86,.55),(1.35,-.37),(2.14,-2.48),(2.71,-1.81),(3.02,.15),(3.61,-2.46),(4.35,-1.3)])
b=place('Liftoff_Mix',4.13,12.255,7.87,-4.81,(.47,.49),29,15800)
b*=env([(4.4,-1.1),(5.3,-.48),(6.47,.37),(8.21,.18),(9.51,.4),(10.19,-2.27),(10.49,-3.05),(11.52,-2.67)])
# The low air pressure is heard here at the spectator. The powder has a different, dry high end.
air=place('downdraft',-.29,.48,1.55,-5.5,(.29,.54),46,2360,-.18,.23,1.019)
air+=place('powder',-.065,.527,1.52,-1.72,(.13,.51),420,10500,-.287,.36,1.086)
air+=place('flick',.456,4.31,.85,11.73,(.052,.24),970,11720,.21,-.45)
air+=place('windwall',1.067,3.9,3.85,-3.05,(.45,1.05),82,9310,.147,-.23)
air+=place('powder',4.244,.141,2.43,-1.27,(.36,.76),116,5830,.287,-.28,.881)
air+=place('flick',5.064,1.7,1.08,12.6,(.25,.37),650,9790,-.32,.57)
air+=place('downdraft',6.731,.417,1.58,-7.32,(.35,.62),35,1920,.14,-.28,.95)
air+=place('powder',7.011,2.98,2.26,1.99,(.19,.69),257,6620,-.24,.56,.879)
air+=place('windwall',8.119,4.94,3.88,-3.8,(.46,.5),130,5800,-.24,.4,.87)
air+=place('powder',9.22,4.1,2.78,5.9,(.62,.62),620,10400,.41,-.32)
air+=place('flick',10.55,3.81,1.31,12.6,(.14,.25),760,10300,.2,-.53)
def meter(x):
    ff=shutil.which('ffmpeg')
    p=subprocess.run([ff,'-hide_banner','-nostats','-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0','-af','loudnorm=I=-16:TP=-1.8:LRA=11:print_format=json','-f','null','-'],input=x.astype('<f4').tobytes(),capture_output=True)
    if p.returncode:raise RuntimeError(p.stderr[-500:])
    return json.loads(re.findall(r'\{\s*"input_i".*?\}',p.stderr.decode(errors='replace'),flags=re.S)[-1])
def limit(x):
    mx=np.max(np.abs(x),axis=1)
    max90=maximum_filter1d(mx,size=733)
    gain=np.minimum(db(-2.06)/(1e-8+max90),1.)
    gain=uniform_filter1d(gain,size=389)
    gain=np.minimum(gain,uniform_filter1d(minimum(gain),1361)*1.006)
    return x*gain[:,None]
def minimum(v):return 1.-maximum_filter1d(1.-v,size=1367)
all_fx=a+b+air
base=band(music+all_fx,29)
base*=(ease(0.,.009,t)*ease(12.,11.852,t))[:,None]
level=0.;log=[]
for k in range(4):
    m=limit(base*db(level)); result=meter(m)
    print('lufs',result['input_i'],'dBTP',result['input_tp'],'LRA',result['input_lra'],flush=True)
    log.append(dict(gain=level,reading=result))
    delta=-16.04-float(result['input_i'])
    if abs(delta)<.035:break
    level+=delta
sf.write(W/'bells_and_air.wav',m,RATE,subtype='PCM_24')
(R/'review/audio-meter.json').write_text(json.dumps(log,indent=2))

