"""June Snow | Christmas soundtrack
J. Pierpont, Jingle Bells, arr. G. W. Bemis, O. Ditson & Co. 1888,
printed p.109, chorus in G. Source facsimile (Hawaii State Archives)
https://files.hawaii.gov/dags/archives/M93/M93-17-135_o.pdf#page=112
All parts are rendered from the historical score. No recording or sample library.
Run from any directory using Python plus NumPy, SciPy, soundfile and FFmpeg.
"""
from pathlib import Path
import hashlib,json,sys,os,re,shutil,subprocess,math
import numpy as np
from scipy import signal, ndimage
import soundfile as sf

HERE=Path(__file__).resolve().parent
OUT=HERE.parent/'成片'
SOURCE=OUT/'六月雪_1080p.mp4'
DEST=OUT/'六月雪_圣诞版_1080p.mp4'
WAV=HERE/'声音'
TEMP=HERE.parent/'工作'/'christmas'
DOC=HERE.parent/'制作记录'/'圣诞版'
SCORE=WAV/'Jingle_Bells_1888.wav'
MIX=WAV/'June_Snow_Christmas_Mix.wav'
for p in (TEMP,DOC):p.mkdir(exist_ok=True,parents=True)
FF=shutil.which('ffmpeg') or os.environ.get('FFMPEG','ffmpeg')
R=48000
N=24*R
twopi=2.0*np.pi
rng=np.random.default_rng(18881225)
u=rng.uniform
g=rng.normal
def hz(n):return 440.*2.**((n-69.)/12.)
def sec(t):return int(round(t*R))
def tt(end):return np.arange(sec(end),dtype='d')/R
def db(d):return 10.**(np.asarray(d)/20.)
def level(x):return 10.*np.log10(1.e-15+np.mean(x*x))
def filt(x,f,k='lowpass',o=2):
    return signal.sosfilt(signal.butter(o,f,btype=k,fs=R,output='sos'),x,axis=0)
def rect(t,a):return 1.-np.exp(-t/a)
def ring(t,f):return np.sin(twopi*t*f)
def new():return np.zeros((N,2),dtype='d')
def note(bus,time,x,pan,gain):
    pan=np.clip(pan,-.95,.95)
    a=sec(time)
    left,right=np.sqrt([(1-pan)/2,(1+pan)/2])*gain
    for ch,(dt,vol) in enumerate([(max(0,sec(.00049*pan)),left),(max(0,sec(-.00049*pan)),right)]):
        i=a+dt
        n=min(N-i,len(x))
        if n>0:bus[max(i,0):i+n,ch]+=vol*x[max(0,-i):n]
def pulse_note(t,h,dh,amp,tau,phase=0):
    return amp*np.sin(twopi*t*(h+dh)+phase)*np.exp(-t/tau)
def normalized(x,rms,window=.120):
    return x*(rms/np.sqrt(np.mean(x[:sec(window)]**2)+1e-12))
def beater(t,lo,hi,decay):
    m=min(len(t),sec(.075))
    y=np.zeros(len(t))
    y[:m]=filt(g(size=m),(lo,hi),'bandpass')*np.exp(-t[:m]/decay)*rect(t[:m],.00038)
    return y
def key(n,d,bright):
    # Felt hammer against tuned steel; two close modes in the plate.
    f=hz(n)*2.**(g(0,.65)/1200.)
    t=tt(min(2.18,d+1.06))
    stretch=u(.976,1.027)
    x=pulse_note(t,f,.0,1.,.74*stretch)
    x+=pulse_note(t,f,1.16,.25,.43*stretch)
    for m,amp,tau in [(2.003,.144,.24),(3.987,.385,.135),(6.284,.115,.073),(9.33,.050,.048),(12.51,.023,.030)]:
        if m*f<17400:x+=pulse_note(t,f*m,u(-.72,.72),amp*bright,tau*stretch,u(-.68,.68))
    x*=rect(t,.00196)*np.exp(-np.maximum(0.,t-d-.036)/.136)
    x+=.30*bright*beater(t,840,6440,.009)+.22*beater(t,196,1100,.021)
    return normalized(x,1.)
def glock(n,d):
    f=hz(n)*2.**(g(0,1.07)/1200)
    t=tt(min(2.24,d+1.88))
    x=np.zeros(len(t))
    for m,drop,tau in [(1,1.,.676),(1.0018,.29,.52),(2.706,.24,.15),(4.083,.117,.126),(5.33,.079,.060),(8.912,.047,.022)]:
        if m*f<16500:x+=pulse_note(t,f*m,0,drop,tau,u(-.32,.32))
    x*=rect(t,.00085)*np.exp(-np.maximum(t-.49-d,0)/.40)
    x+=.095*beater(t,1800,10800,.008)
    return normalized(x,1.)
def string(n,d,body,pluck=.21):
    # Free decay and muted release of a plucked string above a resonant body.
    bass=(body=='low')
    f=hz(n)*2**(g(0,1.6)/1200)
    t=tt(d+(.54 if bass else .31))
    x=np.zeros(len(t))
    a=u(.166,.217) if bass else pluck+u(-.017,.017)
    bounce=(.37 if bass else .24)*(.5+61./n*.5)
    bend=(.00038 if bass else .00012)*(1.-np.exp(-42*t))
    for k in range(1,min(22,int(9850./f))):
        freq=f*k*(1.+(.000036 if bass else .000066)*k*k)
        gain=(np.sin(np.pi*k*a)/(k**1.22))*np.exp(-freq*.00010)
        gain*=1.+.24*np.cos(freq*.030)+.16*np.sin(freq*.049)
        y=np.sin(twopi*freq*(t+bend)+u(-.076,.076))
        x+=gain*y*np.exp(-t/bounce*(.67+.19*(k-1)**1.27))
    x*=rect(t,.0046 if bass else .0014)*np.exp(-np.maximum(t-d,0)/(.061 if bass else .042))
    x+=beater(t,163,960,.013)*.32+beater(t,780,3900,.009)*(.122 if bass else .182)
    if not bass:x+=pulse_note(t,202,u(-6,6),.088,.020)*rect(t,.0019)
    return normalized(x,1.)
def bowed(n,d):
    # Soft bow doubles the printed voice in thin octaves on the repeat.
    t=tt(d+.55)
    y=np.zeros(len(t))
    for cents in [-5.7,3.9,1.14]:
        f=hz(n)*2.**((cents+u(-2.2,2.2))/1200)
        vib=2.**((u(4.7,9.)*np.sin(twopi*u(4.6,5.8)*t+u(0,6.28))*rect(t,.103))/1200.)
        phase=twopi*np.cumsum(vib*f)/R+u(0,twopi)
        for k in range(1,min(16,int(8200./f))):
            a=(1+.218*np.cos(f*k*.0214)+.32*np.sin(f*k*.014))/(k**1.18)
            y+=a*np.sin(phase*k+u(-.57,.57))
    y+=.085*beater(t,460,8000,.075)
    y*=rect(t,.051)**1.55*np.exp(-np.maximum(t-d,0)/.084)
    return normalized(y,1.,.175)
def cluster():
    # A slight backwards/forwards movement of a group of metal bells.
    t=tt(.43)
    x=np.zeros(len(t))
    for i,f in enumerate([2188,3093,3762,4541,5330,6291,8058,9812]):
        f*=u(.997,1.003)
        for j in range(2+(i%2)):
            st=sec((.001 if j==0 else j*.037)+abs(g(0,.015))+i*.001)
            w=t[:len(t)-st]
            z=np.zeros(len(w))
            for k,level in [(1.,1.),(1.015,.44),(1.398,.37),(1.689,.36),(2.588,.18)]:
                if f*k<16900:z+=pulse_note(w,f*k,u(-5,5),level,u(.027,.076),u(0,twopi))
            x[st:]+=(z*rect(w,.00053)+1.22*beater(w,3700,14700,.010))*u(.5,1.)*(.70**j)
    return normalized(filt(x,1900,'highpass'),1.,.113)
def hall(stem,seconds,predelay):
    # Shared stereo reflections with a narrow low end, decorrelated treble.
    wet=new()
    t=tt(seconds)
    mono=stem.mean(axis=1)
    for side in range(2):
        ir=np.zeros(len(t))
        for x,v in [(13,.38),(23,.43),(31,.35),(42,.26),(57,.18),(72,.12)]:
            ir[sec((x+u(-2.1,2.1))*.001)]=v
        a=np.maximum(t-predelay,0)
        noise=g(size=len(t))
        late=filt(noise,8900)*np.exp(-a*10.4/seconds)+1.33*filt(noise,3500)*np.exp(-a*7.1/seconds)
        late*=np.exp(-a*1.5)*rect(a,.053)
        ir+=late*(1.19/np.linalg.norm(late))
        ir=filt(filt(ir,152,'highpass'),7710)
        wet[:,side]=signal.fftconvolve(.4*mono+.6*stem[:,side],ir)[:N]
    return wet

# Each count here is a printed eighth note. Dotted-eighth + sixteenth,
# short repeated B's and the two bar endings follow this particular plate.
B1=[(71,1),(71,1),(71,2)]*2
B2=[(71,1),(74,1),(67,1.5),(69,.5),(71,3),(None,1)]
B3=[(72,1),(72,1),(72,1.5),(72,.5),(72,1),(71,1),(71,1),(71,.5),(71,.5)]
B4=[(71,1),(69,1),(69,1),(67,1),(69,1),(74,3)]
B8=[(74,1),(74,1),(72,1),(69,1),(67,3),(None,1)]
VOICE=[B1,B2,B3,B4,B1,B2,B3,B8]
# Guitar sounds one octave under notation.
G=(55,59,67)
C=(55,60,64)
A7=(57,61,67)
D7=(57,60,66)
GG=[(43,),G,G,G]*2
CG=[(48,),C,C,C]+GG[:4]
AD=[(45,),A7,A7,A7,(50,62,66),(60,64),(59,62),(57,60)]
DG=[(50,),D7,D7,D7,(43,),G,G,()]
GUITAR=[GG,GG,CG,AD,GG,GG,CG,DG]
# Small conductor rubato aligned with picture. Each beat retains a new attack.
GRID=np.array([0,2,4,8,12,16,20,24,26,28,29,32,36,40,44,48,52,56,60,62,64])
TIMES=np.array([.033,.756,1.515,3.005,4.465,5.932,7.391,8.938,9.696,10.432,10.815,11.985,13.47,14.996,16.48,17.935,19.463,20.974,22.397,23.138,23.965])
def pos(b):return float(np.interp(b,GRID,TIMES))
def smooth(arr):
    return np.interp(np.arange(N)/R,*zip(*arr))[:,None]
def play():
    lead,high,low,pick,shake,strings=(new() for _ in range(6))
    for j,bar in enumerate(VOICE):
        beat=j*8
        for idx,(n,l) in enumerate(bar):
            if n is not None:
                du=pos(beat+l)-pos(beat)
                on=pos(beat)+g(0,.0032)
                weight={0:1.06,1:.86,2:.97,3:.77,4:1.04,5:.86,6:.99,7:.79}.get(beat%8,.71)
                weight*=u(.966,1.056)
                if j==7 and n==67:weight*=1.148
                pan=(n-71)*.025
                note(lead,on,key(n,du*(.87 if l>1 else .70),u(.87,1.13)),pan,weight)
                note(high,on+u(.001,.010),glock(n+12,du*.64),-.10+pan,(.36 if j<4 else .446)*weight)
                # A quieter lower piano-like double keeps the line legible on phone speakers.
                note(pick,on+u(.003,.009),string(n-12,du*.81,'small',.164),.153+pan,.276*weight)
                if j>=4 or (j in (1,3) and l>1.5):
                    note(strings,on-.047,bowed(n,du+.038),-.265,(.233 if j>=4 else .149)*weight)
                    note(strings,on-.036,bowed(n-12,du+.019),.28,(.237 if j>=4 else .149)*weight)
            beat+=l
        assert beat==(j+1)*8
    for j,bar in enumerate(GUITAR):
        for k,chord in enumerate(bar):
            beat=j*8+k
            on=pos(beat)+g(0,.0043)
            if not chord:continue
            isbass=k in (0,4)
            for i,n in enumerate(chord):
                if isbass and not i:
                    long=j==7 and k==4
                    note(low,on,string(n,.71 if long else .417,'low'),.01,.86)
                    note(low,on+.007,string(n-12,.622 if long else .445,'low'),-.018,.381 if j<4 else .476)
                else:
                    for p,factor in ((-.37,.207),(.49,.138)):
                        p0=p+g(0,.032)
                        roll=i*.0041 if k%2 else (len(chord)-i-1)*.0037
                        note(pick,on+roll+u(.002,.011)+(p>0)*.012,
                             string(n,.244 if k%2 else .175,'small',.178 if p<0 else .231),p0,
                             factor*(1.12 if k%2 else .791)*u(.93,1.056))
                if j>=4 and i>0 and k in (1,5):
                    note(strings,on-.039,bowed(n,.844 if beat<60 else .436),(-.51 if i==1 else .52),.135)
            # Soft jingles double the printed pulse.
            a=[1.15,.58,.86,.55,1.12,.6,.97,.57][k]
            if j==7 and k>=5:a*=.59
            for side in (-1,1):
                note(shake,on-.017+u(-.009,.009),cluster(),side*u(.29,.69),a*(.107 if j<4 else .142))
    lead=filt(lead,105,'highpass')
    high=filt(high,9450)
    pick=filt(pick,135,'highpass')
    low=filt(low,42,'highpass')
    strings=filt(filt(strings,129,'highpass'),6400)
    bands={'key':lead,'chime':high,'guitar':pick,'bass':low,'sleigh':shake,'strings':strings}
    # Ear level, modest stereo and a real decay after the last note.
    for b,x in bands.items():print(b,round(level(x),2))
    a=.95*lead+.956*high
    b=1.05*pick+.852*low+1.169*shake+.838*strings
    space=hall(.69*a+.55*strings+.2*shake+.115*low,2.04,.023)*.409+hall(pick,1.30,.014)*.253
    song=filt(a+b+space,14200)
    song*=smooth([(0,0),(.012,1.),(22.94,1.),(23.39,.82),(23.785,.375),(23.987,0.)])
    return song

def meter(path):
    p=subprocess.run([FF,'-hide_banner','-nostats','-i',str(path),'-map','0:a:0','-af','loudnorm=I=-16:TP=-1.6:LRA=11:print_format=json','-f','null','-'],capture_output=True,check=True)
    res=re.search(r'\{[^{}]*"input_i"[^{}]*\}',p.stderr.decode('utf8','replace'))
    return {k:float(v) for k,v in json.loads(res.group()).items() if k.startswith('input')}
def limit(x,peak=-1.96):
    # Stereo-linked lookahead gain. Symmetric finite windows, no time displacement.
    a=np.max(np.abs(signal.resample_poly(x,4,1,axis=0)).reshape(N,8),axis=1)
    high=ndimage.maximum_filter1d(a,size=sec(.028)+1)
    log=20*np.log10(1.e-9+high)-peak
    overd=np.maximum(log,0.)
    gain=np.where(abs(log)<1.5,(log+1.5)**2/6.,overd)
    hold=signal.lfilter([.00053],[1.,-.99947],gain)
    g0=np.maximum(hold,gain)
    for _ in range(3):g0=ndimage.uniform_filter1d(g0,sec(.006)+1)
    print('gain reduction',*[round(q,2) for q in np.percentile(g0,[50,95,100])])
    return x*db(-g0)[:,None]
def vid_digest(name):
    return subprocess.check_output([FF,'-v','error','-nostdin','-i',str(name),'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-']).decode().strip().split('=')[-1]
def make_music():
    tune=play()
    tune*=db(-20.-level(tune))
    sf.write(TEMP/'raw.wav',tune,R,subtype='FLOAT')
    gain=-16.5-meter(TEMP/'raw.wav')['input_i']
    tune=limit(tune*db(gain),-2.3)
    sf.write(SCORE,tune,R,subtype='PCM_24')
    print('Instruments',meter(SCORE))
def dub():
    tune,sr=sf.read(SCORE)
    sfx,sr0=sf.read(WAV/'June_Snow_Mix.wav')
    assert sr==sr0==R and tune.shape==sfx.shape==(N,2)
    mx=smooth([(0,-.15),(.485,-.17),(.72,-.25),(.92,-.92),(1.4,-.28),(4.95,-.10),
               (7.11,-.2),(7.389,-.83),(7.663,-.54),(8.86,-.4),(9.37,-1.84),
               (9.71,-1.56),(10.602,-.61),(11.83,-.52),(12.12,-.2),(17.28,-.08),(18.43,-.18),
               (20.844,-.23),(21.835,-.72),(22.194,-.16),(22.402,.88),(22.746,.93),(23.16,.46),(23.96,-3.)])
    fx=smooth([(0,-3.77),(.39,-3.49),(.717,-4.47),(1.21,-3.38),(1.75,-4.56),(5.91,-5.78),
               (7.18,-5.28),(8.91,-4.57),(9.38,-3.11),(9.921,-3.28),(10.98,-4.99),
               (12.38,-6.21),(17.41,-5.81),(19.74,-5.06),(21.12,-4.87),(21.844,-6.93),
               (22.246,-7.57),(22.48,-8.16),(23.047,-7.23),(23.513,-5.63),(23.882,-3.94)])
    mix=tune*db(mx)+sfx*db(fx)
    sf.write(TEMP/'before.wav',mix,R,subtype='FLOAT')
    m=meter(TEMP/'before.wav')
    gain=-16.03-m['input_i']
    y=limit(mix*db(gain))
    sf.write(MIX,y,R,subtype='PCM_24')
    print('Final mix',meter(MIX))
def export():
    path=TEMP/'Jingle_Bells_1888.mp4'
    subprocess.run([FF,'-v','error','-nostdin','-y','-i',str(SOURCE),'-i',str(MIX),
                    '-map','0:v:0','-map','1:a:0','-map_metadata','-1',
                    '-c:v','copy','-c:a','aac','-b:a','288k','-ar','48000','-ac','2','-t','24',
                    '-metadata','title=六月雪 | Jingle Bells','-metadata','comment=J. Pierpont / G. W. Bemis, chorus of Jingle Bells (1888 edition). Instrumental.',
                    '-movflags','+faststart+write_colr',str(path)],check=True)
    source_hash=vid_digest(SOURCE)
    output_hash=vid_digest(path)
    assert source_hash==output_hash
    loud=meter(path)
    print('Encoded',loud)
    assert abs(loud['input_i']+16)<.68 and loud['input_tp']<=-1.3
    record={'source':SOURCE.name,'export':DEST.name,'edition':'J. Pierpont, arr. G. W. Bemis. Jingle Bells, O. Ditson & Co., 1888, p.109. Chorus, G major.',
            'facsimile':'https://files.hawaii.gov/dags/archives/M93/M93-17-135_o.pdf#page=112','score':SCORE.name,
            'master':MIX.name,'format':'48 kHz 24-bit stereo / 24 seconds','conductor':list(zip(GRID.tolist(),TIMES.tolist())),
            'original_video_payload_sha256':source_hash,'output_video_payload_sha256':output_hash,
            'encoded_loudness':loud,'mp4_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    os.replace(path,DEST)
    (DOC/'导出记录.json').write_text(json.dumps(record,indent=2,ensure_ascii=False),encoding='utf-8')
    print(DEST,output_hash)
if __name__=='__main__':
    steps=sys.argv[1:] or ['music','mix','export']
    if 'music' in steps:make_music()
    if 'mix' in steps:dub()
    if 'export' in steps:export()

