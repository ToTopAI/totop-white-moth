"""Mix only: the eleven existing Sound effects in ./声音 supply every sample.
No new audio generation, music or narration.
"""
import json,sys,os,subprocess,math,shutil,re
from pathlib import Path
import numpy as np, soundfile as sf
from scipy import signal
from fractions import Fraction
HERE=Path(__file__).resolve().parent
WORK=HERE.parent/'工作'
SOUND=HERE/'声音'
INFO=HERE.parent/'制作记录'
R=48000
DURATION=24
TRACK='June_Snow_Mix.wav'
PREFIX=''
TOTAL=R*DURATION
master=np.zeros((TOTAL,2),np.float64)
stems={}
log=[]
def start(film='A'):
    global DURATION,TRACK,PREFIX,INFO,TOTAL,master,stems,log
    from delivery import SHOWS
    title,eng,TRACK,DURATION,PREFIX,times=SHOWS[film]
    INFO=HERE.parent/'制作记录'
    if film!='A':INFO=INFO/title
    INFO.mkdir(exist_ok=True,parents=True)
    WORK.mkdir(exist_ok=True,parents=True)
    TOTAL=R*DURATION;master=np.zeros((TOTAL,2),np.float64)
    stems={};log=[]
def filt(x,lo=None,hi=None):
    if lo:x=signal.sosfilt(signal.butter(2,lo,'highpass',fs=R,output='sos'),x,axis=0)
    if hi:x=signal.sosfilt(signal.butter(2,hi,'lowpass',fs=R,output='sos'),x,axis=0)
    return x
def paste(stem,name,out,cue,tail,level,pan=0.,speed=1.,hp=None,lp=None,attack=.035,release=.25,env=None,width=1.,note=''):
    source,sr=sf.read(SOUND/(name+'.wav'),always_2d=True)
    assert sr==R and source.shape[1]==2
    x=source[round(cue*R):round(tail*R)]
    if speed!=1.:
        q=Fraction(1./speed).limit_denominator(500)
        x=signal.resample_poly(x,q.numerator,q.denominator,axis=0)
    x=filt(x,hp,lp)
    # Some stereo takes have anticorrelated ambience. Anchor the direct transient in the mid channel.
    corr=np.corrcoef(x.T)[0,1]
    if corr<.0:
        k=int(np.argmax(np.sum(x*x,axis=0)))
        mid=x[:,k]*.86+.14*x[:,1-k]
        side=(x[:,0]-x[:,1])*.173*width
    else:
        mid=.5*(x[:,0]+x[:,1])
        side=.5*(x[:,0]-x[:,1])*width
    x=np.stack((mid+side,mid-side),axis=1)
    x=x/(np.max(np.abs(x))+1e-12)
    start=round(out*R)
    t=np.arange(len(x))/R
    up=np.clip(t/max(.001,attack),0,1)
    down=np.clip((t[-1]-t)/max(.001,release),0,1)
    gain=10.**(.05*level)*(up*up*(3-2*up))*(down*down*(3-2*down))
    if env:
        gain*=10.**(.05*np.interp(t+out,*zip(*env)))
    if isinstance(pan,(tuple,list)):p=np.interp(t/t[-1],[.04,.94],pan)
    else:p=np.full_like(t,pan)
    x*=np.stack([gain*np.sqrt(1.-p),gain*np.sqrt(1.+p)],axis=1)
    if stem not in stems:stems[stem]=np.zeros_like(master)
    first=max(start,0);end=min(TOTAL,start+len(x))
    stems[stem][first:end]+=x[first-start:end-start]
    log.append({'layer':stem,'source':name,'select':[cue,tail],'position_s':out,'speed':speed,'peak_db':level,'band_hz':[hp,lp],'fade_s':[attack,release],'pan':pan,'width':width,'gain_envelope':env,'description':note})
def bake():
    for name,m in stems.items():
        u=np.arange(len(m))/R
        if name in ['air','street']:
            g=np.interp(u,[0,.58,1.3,3.84,5.55,7.26,8.87,10.05,11.62,13.34,15.82,18.58,20.47,22.61,24.],
              [-4.,-5.1,-4.,-.5,-.61,-3.98,-5.1,-6.46,-4.47,-3.3,-4.71,-.41,-1.34,-4.4,-3.2])
            m*=10.**(.05*g[:,None])
        master[:]+=m
    t=np.arange(len(master),dtype=float)/R
    fade=np.clip(t/.035,0,1)*np.clip((DURATION-t)/.091,0,1)
    master[:]*=fade[:,None]
    raw=WORK/(PREFIX+'mix_input.wav')
    sf.write(raw,master,R,subtype='FLOAT')
    peak=20*math.log10(abs(master).max())
    print('Program before normalization %.2f peak, channel correlation %.3f'%(peak,np.corrcoef(master.T)[0,1]))
    (INFO/'音效时间表.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf-8')
    ff=shutil.which('ffmpeg') or os.environ.get('FFMPEG')
    if not ff:raise RuntimeError('Set FFMPEG or add it to PATH for a two-pass loudness conform')
    spec='loudnorm=I=-16:TP=-1.75:LRA=10.5:print_format=json'
    def run(i,af,out):
        cmd=[ff,'-v','info','-hide_banner','-nostats','-y','-i',str(i),'-af',af]+out
        r=subprocess.run(cmd,capture_output=True,check=True)
        s=r.stderr.decode('utf-8',errors='replace')
        match=re.search(r'\{[^{}]*"input_i"[^{}]*\}',s)
        if not match:raise RuntimeError(s[-2000:])
        return json.loads(match.group(0))
    scan=run(raw,spec,['-f','null','-'])
    spec+=':measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true'.format(**scan)
    end=run(raw,spec+f',aresample=48000,apad=whole_dur={DURATION},atrim=start=0:end={DURATION},asetpts=PTS-STARTPTS',['-c:a','pcm_s24le',str(SOUND/TRACK)])
    print('Loudness conform',end)
    (INFO/'响度处理.json').write_text(json.dumps({'in':scan,'mix':end},indent=2),encoding='utf-8')
    m,sr=sf.read(SOUND/TRACK)
    print('Samples',len(m),'true peak before AAC',20*np.log10(np.abs(m).max()))
    assert sr==R and len(m)==TOTAL


def mix():
    start()
    paste('rain','runoff',.561,0.,2.52,-11.7,pan=(.03,.15),hp=60,attack=.04,release=.43,width=.79,note='First impact reaches its peak at 0.763 s')
    paste('rain','drips',.019,1.514,2.01,-25.3,pan=-.31,hp=176,lp=9450,attack=.038,release=.087,note='Tiny offscreen hit under the canopy')
    paste('rain','drips',1.438,3.50,4.315,-24.2,pan=.26,speed=.87,hp=135,lp=10100,release=.08,note='Secondary bead')
    paste('air','rooftop',0.,1.26,25.79,-15.9,pan=(-.12,.03),hp=36,attack=.06,release=.39,env=[(0,-2),(1.31,-4),(3.7,1.4),(6.56,1),(9.09,-2.6),(11.66,-3),(13.51,-1.2),(15.38,-3.5),(19.2,-.36),(21.3,.32),(23.8,-2.)],note='Continuous ventilation and low city noise, full length')
    paste('air','draught',0.,.15,13.61,-17.9,pan=(-.15,.15),hp=112,lp=11300,attack=.06,release=2.46,env=[(0,-3),(1.21,-4),(3.4,2.2),(6.88,-1.1),(9.28,-2.3),(11.62,.32)],note='Soft drain and wind off the handrail')
    paste('air','draught',10.4,.72,13.992,-17.3,pan=(.21,-.11),speed=.9,hp=106,lp=7800,attack=1.69,release=1.11,env=[(10.88,-1),(13.1,1.),(16.7,-2.),(20.9,1.35)],note='Wind changes perspective outside the canopy')
    paste('street','pavement',1.21,.38,8.78,-20.1,pan=(.47,-.28),hp=50,lp=3980,attack=1.91,release=2.435,note='Wet road below')
    paste('street','pavement',14.22,0.,8.99,-20.15,pan=(.38,-.41),speed=.968,hp=48,lp=5160,attack=2.16,release=2.258,note='Vehicle in the room left by the metal tail')
    paste('near','flick',1.619,.414,1.17,-31.29,pan=(.21,-.01),speed=.93,hp=350,lp=8900,attack=.116,release=.125,note='A scale brushes the sill')
    paste('near','flick',4.29,1.045,2.682,-30.12,pan=(-.5,.18),speed=.826,hp=750,lp=7400,attack=.14,release=.42,note='Two shivers of dry scales crossing wet air')
    paste('near','flick',10.73,3.674,5.973,-32.15,pan=(-.41,.29),speed=1.077,hp=462,lp=8700,attack=.133,release=.259,note='Clearing the roof edge')
    paste('pressure','windwall',1.21,.18,11.94,-21.45,pan=-.05,speed=1.166,hp=37,attack=1.155,release=2.01,note='Air moving around the service floor')
    paste('pressure','windwall',8.52,.19,17.99,-13.85,pan=.017,speed=.876,hp=31,attack=1.22,release=2.93,env=[(10.,-3.),(12.96,.3),(15.12,1.1),(17.44,-2.),(20.17,-.17),(23.,.85)],note='Slow displaced air, heard after the load shift')
    paste('crown','buckling',9.416,1.824,8.99,-12.67,pan=(-.11,-.17),speed=1.048,hp=44,lp=968,attack=.18,release=.681,env=[(9.42,-.48),(12.68,1.08),(13.29,-1.14),(15.2,-2.81)],note='Main steel flex, two seconds after the first hook takes the load')
    paste('crown','fascia',9.363,2.187,4.89,-18.42,pan=-.146,speed=.538,hp=105,lp=3180,attack=.11,release=.42,note='Roof edge snaps after 2.2 seconds of travel time')
    paste('crown','fascia',9.588,2.24,3.41,-28.27,pan=-.109,speed=.713,hp=120,lp=2250,attack=.081,release=.38,note='Short reflection off the same contact')
    paste('near','flick',20.237,3.42,5.91,-29.92,pan=(-.32,.065),speed=.827,hp=690,lp=6830,attack=.22,release=.342,note='Dry flutter')
    paste('wake','powder',19.773,2.477,6.53,-22.88,pan=(-.285,.07),speed=.917,hp=321,lp=7500,attack=.46,release=.416,note='First dust from the near air')
    # The strongest wing movements happen far across the street. The leading
    # edges of the first two gusts reach the listener before the 24 second cut.
    paste('wake','powder',20.923,0.,2.679,-12.38,pan=(-.19,.128),speed=.768,hp=32,lp=4340,attack=.13,release=.55,
          env=[(20.94,-3),(21.996,1.29),(22.61,-3.19),(23.4,-2.16)],note='First downstroke behind the crown')
    paste('wake','downdraft',21.265,.433,1.956,-16.49,pan=(.035,-.127),speed=.847,hp=41,lp=1613,attack=.439,release=.471,
          env=[(21.28,-3),(22.011,.67),(22.411,-1.6),(22.74,-5.)],note='First gust spreading down the street')
    paste('wake','downdraft',22.695,.749,3.572,-11.96,pan=(.22,-.125),speed=.83,hp=29,lp=3317,attack=.24,release=.461,
          env=[(22.69,-3),(23.078,1.45),(23.44,-1.42),(23.67,.49),(23.91,-.83)],note='Delayed second wave from the opposite wing')
    paste('wake','powder',22.489,2.795,5.446,-17.945,pan=(-.226,.328),speed=.852,hp=188,lp=6090,attack=.261,release=.291,
          note='Dry scales falling against the rail during the second gust')
    paste('wake','powder',21.365,3.981,7.104,-20.82,pan=(-.29,.46),speed=1.071,hp=630,attack=.32,release=.32,note='Small impacts on the wet roof')
    bake()
if __name__=='__main__':mix()
