"""Cleanup and cut the user's microphone take. No voice synthesis or time/pitch changes."""
from pathlib import Path
import numpy as np
import soundfile as sf
import scipy.signal as sg
import scipy.ndimage as ndi
import json,sys
M=Path(__file__).resolve().parents[1];W=M/'work';Q=M/'review';R=M.parents[1]
sr=48000
def db(x):return 20*np.log10(np.maximum(x,1e-12))
def lin(d):return 10**(np.asarray(d)/20)
def ramp(t,a,b):
    return .5-.5*np.cos(np.pi*np.clip((t-a)/(b-a),0,1))
def bell(t,a,b,c,d):return ramp(t,a,b)*(1-ramp(t,c,d))
def env(tt,x):
    v=np.asarray(x);return np.interp(tt,v[:,0],v[:,1])
def filt(a,x):
    return sg.sosfiltfilt(sg.butter(4,a,fs=sr,btype='highpass',output='sos'),x,axis=0)
def clean(x,mode):
    # Two channel noise prior. Late room tone includes the background that changed after the recorder moved.
    N=1536;H=144
    f,t,z=sg.stft(x.T,sr,nperseg=N,noverlap=N-H,nfft=N*2)
    p=abs(z)**2
    def bg(a,b):
        d=p[:,:,(t>a)&(t<b)]
        return ndi.gaussian_filter1d(np.median(d,axis=-1)/.693,1.45,axis=1)
    bg1=bg(.14,1.23);bg2=bg(2.934,3.134);bg3=bg(4.49,4.94)
    mid=np.clip(bg2,bg1*.45,bg1*5)
    late=np.clip(bg3,bg1*.45,bg1*6)
    gains=.78*ramp(t,1.62,2.5);gainl=.53*ramp(t,3.1,4.2)
    n=bg1[:,:,None]*(1-gains)+mid[:,:,None]*gains
    n=n*(1-gainl)+late[:,:,None]*gainl
    n=np.maximum(n,1.e-14)
    # Equalise the two capsule responses for a joint speech presence estimate.
    nr=p/n
    vv=nr.mean(0)
    smooth=ndi.gaussian_filter(vv,[1.45,1.16])
    wide=ndi.gaussian_filter(vv,[4.,1.85])
    f=f[:,None]
    # A handling tap under the first syllables: preserve stable, pitched partials.
    tap=bell(t,1.61,1.638,1.676,1.720)
    net=ndi.gaussian_filter(vv,[9,1])
    floor=(np.clip(net*.62,1,33)-1)*tap
    floor*=np.where(f>6510,4.5,np.where(f<420,4,.91))
    smooth=smooth/(1+floor); wide=wide/(1+floor)
    # In the original take the second formant and some fricatives live outside the harmonics.
    soft=ramp(f,2000,4400)
    denom=2.0 if mode==0 else 3.35
    w=np.maximum(smooth*.84,.41*wide)
    snr=np.maximum(.035,w-1)
    g0=(snr/(snr+denom))**(.88+.10*mode)
    g1=np.maximum(.015,wide-.9)/(np.maximum(.015,wide-.9)+denom*.84)
    g=ndi.gaussian_filter(g0*(1-.39*soft)+g1*.39*soft,[1.04,1.1])
    # Wideband high consonants, including the soft xue/xie. Control sounds outside the recorded syllables.
    sibilants=[(1.724,1.756,1.835,1.86),(2.082,2.115,2.171,2.197),(2.239,2.276,2.34,2.37),(2.474,2.513,2.599,2.66),(3.261,3.296,3.375,3.417),(3.927,3.975,4.06,4.109)]
    s=np.sum([bell(t,*a) for a in sibilants],axis=0)
    g=np.maximum(g,.68*s*ramp(f,5700,6800)*np.clip((wide-1.3)/5,0,1))
    g=np.maximum(g,.022)
    # Frequency-specific tap attenuation, avoid processing adjacent syllables.
    g*=lin(tap*(-10*ramp(f,3800,5300)-18*(1-ramp(f,333,530))))
    g*=lin(-16*bell(t,3.814,3.826,3.846,3.855)*(1-ramp(f,390,580)))
    # Suppress handling noise and ultrasonic junk. Restore bite in the weak consonants.
    eq=env(f,[(0,-60),(170,-58),(241,-23),(298,-4),(350,0),(445,.5),(540,0),(680,-2),(800,-1.4),(1200,1),(1600,1.6),(2400,4),(3100,5.4),(4400,4.9),(5500,5.8),(6960,8.3),(8300,8.2),(9200,6.7),(10300,-4),(12400,-29),(15000,-52)])
    eq=eq+(1-ramp(f,416,505))*(-16)*tap
    # Single reference phase to avoid mono cancellation.
    a=z[1] if mode!=2 else z[0]
    out=sg.istft(a*g*lin(eq),sr,nperseg=N,noverlap=N-H,nfft=N*2)[1][:len(x)]
    return out
def ride(out,mode):
    t=np.arange(len(out))/sr
    x=out*bell(t,1.49,1.512,4.209,4.305)
    # Clip gain rides for this specific reading; the phone raised its own gain in several places.
    ride=[(1.47,2),(1.589,2.5),(1.639,-1),(1.709,-.2),(1.755,5),(1.852,2),(1.923,2),(1.972,-1.7),(2.045,-1.2),(2.09,6.6),(2.22,7.5),(2.31,2),(2.345,-.2),(2.392,-.7),(2.45,5.1),(2.50,6.1),(2.575,7.9),(2.639,10),(2.703,11),(2.81,7),(2.915,-2),(3.018,-7),(3.115,-3.2),(3.241,-4.6),(3.272,-1.4),(3.33,3.8),(3.419,7),(3.465,2),(3.51,-.9),(3.551,2.3),(3.595,3.2),(3.66,5.5),(3.726,6.7),(3.789,6.9),(3.893,8.8),(3.954,6.5),(4.033,4.9),(4.072,8.8),(4.164,10.1),(4.291,4)]
    x*=lin(ndi.gaussian_filter1d(env(t,ride)[::48],6).repeat(48)[:len(x)])
    x*=1-.90*bell(t,2.814,2.981,3.072,3.145)
    # Gentle crest control with a short lookahead. No removal of intra-sentence time.
    x=x[round(sr*1.467):round(sr*4.467)]
    x=x/np.sqrt(np.mean(x*x))*.109
    pad=np.pad(x,(0,(-len(x))%48))
    p=np.max(np.abs(pad.reshape(-1,48)),axis=1)
    lim=ndi.maximum_filter1d(p,17,origin=-3)
    target=lin(-np.maximum(0,db(lim)+7)*.78)
    g=ndi.gaussian_filter1d(target,3.)
    x*=np.interp(np.arange(len(x))/48,np.arange(len(g)),g)
    x*=.109/np.sqrt(np.mean(x*x))
    if np.max(abs(x))>.8:x*=.8/np.max(abs(x))
    assert len(x)==144000
    return x
def runs():
    x,fs=sf.read(W/'room-original.wav')
    assert fs==sr
    z=filt(210,x)
    versions=[]
    for mode in (0,1,2):
        o=ride(clean(z,mode),mode)
        print(mode,'peak',round(db(np.max(abs(o))),2),'RMS',round(db(np.sqrt(np.mean(o**2))),2),'100ms levels',np.round(db(np.sqrt(np.mean(o.reshape(-1,4800)**2,axis=1)))).astype(int),flush=True)
        sf.write(W/f'polish{mode}.wav',o,sr,subtype='PCM_24')
        versions.append(o)
    sf.write(W/'compare.wav',np.concatenate(versions),sr,subtype='PCM_24')
if __name__=='__main__':runs()
