"""Fit just the near (screen-right) prothoracic leg. All changes are rotations.
The four rods retain their measured 3D lengths. The launch contact, camera,
wing action and body are inputs, not animation controls."""
from pathlib import Path
import numpy as np, json, sys
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.spatial.transform import Rotation as Rot
from scipy.spatial.distance import cdist
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
D=Path(__file__).resolve().parent;G=D.parent;Q=G/'review';W=G/'work';F=G.parent;M=F.parent;R=M.parents[1]
sys.path.insert(0,str(F/'edit'))
from stance import u,norm,pr,rot
T=np.load(W/'rig-C.npz')
V=np.load(R/'work/volume_C.npz')
O=np.load(F/'work/take-flight.npz')
frames=T['frames'].astype(int); origins=T['core'][:,:3,3]; chest=T['core'][:,:3,:3]
B=Rot.from_euler('z',24.,degrees=True).as_matrix()
MATS=chest@B
def index(f):return int(f-273)
def loc(x,i):return (x-origins[i])@MATS[i]
def wld(x,i):return x@MATS[i].T+origins[i]
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)
def ease(f,a,b):
    x=np.clip((f-a)/(b-a),0.,1.)
    return x*x*(3.-2.*x)
def angle(a,b):return np.degrees(np.arccos(np.clip((unit(a)*unit(b)).sum(axis=-1),-1.,1.)))
def local_rots(name):
    ro=T[name+'mat'][:,:,:3,:3]
    return np.swapaxes(np.concatenate((chest[:,None],ro[:,:-1]),axis=1),2,3)@ro
origQ={k:local_rots(k) for k in ['E','R1']}
origP={k:T[k].copy() for k in ['E','R1']}
for k in origP:
    for j in range(277,373):
        origP[k][index(j)]=O[k][j-277]
        origQ[k][index(j)]=O[k+'angles'][j-277]
j0=index(303);first=loc(origP['E'][j0],j0)
firstD=np.diff(first,axis=0);lens=norm(firstD)
BASE=[]
product=B.T
for v in origQ['E'][j0]:
    product=product@v;BASE.append(product.copy())
BASE=np.asarray(BASE)
def keydir(f,variant):
    # Rows in the insect's own sideways / caudal / dorsal frame.
    # Extend through push-off, abduct at the femur, then flex the shank and
    # bring the tarsus towards the side of the breast while tracking the air stream.
    k=[
        [299,firstD],
        [303,firstD],
        [308,[[89,-15,-45],[34,-85,14],[77,106,-79],[16,15,-28]]],
        [316,[[76,-31,-53],[53,-64,40],[48,113,-93],[12,18,-28]]],
        [325,[[62,-42,-64],[72,-43,43],[23,117,-93],[4,19,-29]]],
        [338,[[53,-44,-75],[76,-38,47],[7,124,-86],[-4,23,-27]]],
        [351,[[46,-43,-80],[76,-36,43],[4,128,-80],[-10,24,-24]]],
        [367,[[44,-43,-83],[74,-34,44],[1,131,-74],[-10,26,-22]]],
        [389,[[39,-49,-81],[75,-32,39],[-5,135,-68],[-12,27,-19]]],
        [412,[[34,-50,-82],[73,-32,43],[-12,136,-61],[-13,28,-17]]],
        [436,[[37,-48,-82],[75,-29,42],[-11,137,-59],[-13,28,-17]]],
        [459,[[37,-48,-82],[75,-29,42],[-11,137,-59],[-13,28,-17]]]]
    if variant in ('sweep','brace','silk','lean','settle','return','soar','aero'):
        k=[
          [299,firstD],[303,firstD],
          [308,[[87,-22,-43],[38,-84,12],[85,91,-82],[17,12,-29]]],
          [316,[[60,-56,-58],[57,-60,40],[89,71,-98],[13,14,-29]]],
          [324,[[35,-78,-53],[69,-43,47],[91,53,-105],[8,14,-31]]],
          [333,[[26,-85,-49],[70,-47,41],[85,29,-122],[14,17,-28]]],
          [346,[[23,-87,-49],[66,-53,37],[76,38,-126],[9,25,-26]]],
          [359,[[28,-78,-59],[65,-58,34],[64,65,-116],[5,28,-23]]],
          [372,[[28,-78,-62],[69,-53,40],[55,68,-118],[7,27,-20]]],
          [387,[[29,-79,-59],[68,-48,41],[41,69,-123],[6,25,-20]]],
          [405,[[26,-74,-66],[73,-42,34],[32,63,-131],[1,22,-26]]],
          [423,[[15,-65,-77],[81,-33,32],[21,84,-124],[-5,27,-22]]],
          [447,[[15,-65,-77],[80,-32,36],[19,92,-122],[-6,26,-21]]],
          [459,[[15,-65,-77],[80,-32,36],[19,92,-122],[-6,26,-21]]]]
    times=[kk[0] for kk in k];ret=PchipInterpolator(times,unit(np.array([kk[1] for kk in k])),axis=0)(np.clip(f,299.,459.))
    # Soft, damped response to measured thorax acceleration. Motion travels
    # outward through the four joints and does not run on a separate cycle.
    a=gaussian_filter1d(origins[:,2],1.65,order=2);a=a/np.percentile(abs(a),95)
    for i in range(4):
        lag=[.9,1.4,2.2,3.3][i]
        lean=np.interp(f-lag,frames,a)*ease(f,304,315)
        ret[:,i,1]+=lean*[.007,.011,.013,.025][i]
        ret[:,i,2]+=lean*[.013,.017,.023,.04][i]
    if variant in ('lift','close','fold','flex','draw','rest'):
        # The femur turns away from the eye. The shank starts to retract a beat
        # later, the ankle points caudally, and the heel follows under drag.
        ret+=ease(f,306.,336.)[:,None,None]*np.array([[.025,-.11,.035],[.028,-.107,.073],[.278,-.142,-.11],[.337,-.09,-.01]])
        ret+=ease(f,339.,392.)[:,None,None]*np.array([[-.018,-.066,.047],[-.045,-.118,.059],[-.073,-.16,-.147],[-.12,-.14,-.012]])
    if variant in ('close','fold','flex','draw','rest'):
        ret+=ease(f,310.,344.)[:,None,None]*np.array([[-.139,-.135,.038],[-.085,-.11,.147],[.014,-.105,-.039],[.04,.066,-.007]])
    if variant in ('brace','silk'):
        a=ease(f,309.,330.)[:,None,None]
        b=ease(f,341.,391.)[:,None,None]
        ret+=a*np.array([[.069,.07,-.046],[.015,-.11,.015],[-.25,.02,-.095],[-.14,.1,.01]])
        ret+=b*np.array([[-.015,-.03,.06],[.036,-.022,.023],[.131,.15,.03],[-.06,-.06,-.034]])
    if variant in ('soar','aero'):
        push=ease(f,304.,318.)[:,None,None]
        close=ease(f,318.,348.)[:,None,None]
        swing=ease(f,347.,373.)[:,None,None]
        shelter=ease(f,372.,406.)[:,None,None]
        tail=ease(f,403.,428.)[:,None,None]
        ret+=push*np.array([[.005,-.044,.06],[-.016,-.034,.047],[-.016,-.033,.008],[.009,.051,.012]])
        ret+=close*np.array([[-.069,-.1,.07],[-.058,-.042,.042],[-.037,-.052,-.006],[-.096,.088,.04]])
        ret+=swing*np.array([[.007,.02,-.044],[.026,-.032,.061],[-.024,-.068,-.04],[-.05,.054,.014]])
        ret+=shelter*np.array([[0,.03,-.065],[-.027,.016,-.094],[-.096,-.044,-.044],[-.035,-.096,.01]])
        ret+=tail*np.array([[.006,.022,-.069],[.027,.022,-.048],[.003,.213,.048],[.012,-.093,-.015]])
        if variant=='aero':
            # Secondary flexion after the leg has cleared the parapet.
            fold=ease(f,313.,343.)[:,None,None]
            ret+=fold*np.array([[-.024,-.023,.065],[-.068,-.144,.096],[-.082,-.25,.04],[-.06,.006,-.024]])
            ret-=tail*np.array([[-.024,-.023,.065],[-.068,-.144,.096],[-.082,-.25,.04],[-.06,.006,-.024]])*.89
    if variant=='tuck':
        blend=ease(f,308,346)[:,None,None]
        ret+=blend*np.array([[-.08,-.03,.04],[.05,-.18,.04],[-.1,.06,.135],[-.18,.12,.14]])
    return unit(ret)
def orient(f,j,tag):
    # Swing the metatarsus around its transverse axis. Its four finger actions
    # from the original scene still open and close on top of this rotation.
    a=ease(f,305,327);b=ease(f,323,360);c=ease(f,353,399)
    val=[12*a+24*b+16*c,2.*a+12*b+9*c, -9.*a+12.*b+8*c]
    if tag in ('soar','aero','silk','glide'):
        lead=ease(f,306,325);rebound=ease(f,324,345);steady=ease(f,342,385)
        val=[24*lead+30*rebound+7*steady,-5*lead+2*rebound+3*steady,16*lead-4*rebound+3*steady]
    return Rot.from_euler('xyz',val,degrees=True).as_matrix()@BASE[-1]
def solve(tag):
    data={'frames':frames.copy(),'R1':origP['R1'].copy(),'R1angles':origQ['R1'].copy()}
    # Keep the other five legs exactly as in the previous master.
    if tag=='glide':
        t=frames.astype(float)
        a=keydir(t,'sweep');b=keydir(t,'soar')
        # The coxa stays on the chest. The wrist follows the lift in the knee.
        x=.60+.18*ease(t,310,329)-.12*ease(t,336,354)+.13*ease(t,358,377)-.42*ease(t,383,411)
        blend=x[:,None,None]*np.array([.52,.88,1.,1.05])[None,:,None]
        dd=unit(a+blend*(b-a))
        g=ease(t,314,340)-ease(t,355,394)
        dd[:,0,0]+=.033*g;dd[:,0,2]-=.036*g
        dd[:,2,0]+=.036*(ease(t,307,318)-ease(t,320,335))-.043*(ease(t,325,344)-ease(t,351,373))
        dd[:,3,2]+=.057*(ease(t,323,340)-ease(t,345,366))
        dd=unit(dd)
    else:
        dd=keydir(frames.astype(float),tag)
    pts=origP['E'].astype('d');ma=origQ['E'].astype('d');jump=[]
    for i in range(index(303),len(frames)):
        f=frames[i];root=loc(origP['E'][i,0],i)
        v=dd[i]*lens[:,None]
        pts[i]=wld(np.vstack((root,root+np.cumsum(v,axis=0))),i)
        bone=[rot(a,b)@base for a,b,base in zip(firstD,v,BASE)]
        bone.append(orient(f,i,tag))
        parent=B.T
        for j,r in enumerate(bone):
            ma[i,j]=parent.T@r;parent=r
    data.update(E=pts,Eangles=ma)
    if tag in ('soar','aero','silk','glide'):
        # Curl the four independent tarsal hooks with a small lag after release.
        tips=np.array([[19,-3.1,-39],[1,-3.8,-34],[-20,21,-17],[32,17,-36]],float)
        home=unit(np.array([[.29,-.064,-1.],[0.,-.158,-1.],[-.42,.455,-1.],[.37,.41,-1.]],float))
        contact=np.swapaxes(T['Emat'][:,-1:,:3,:3],2,3)@T['Econtact'][:,:,:3,:3]
        fingers=np.empty((len(frames),4,3));peak=.92 if tag=='aero' else .8
        for j in range(4):
            delay=[1.2,0,2.65,1.84][j]
            for i,f in enumerate(frames):
                initial=contact[i,j]
                q=ease(f,313.+delay,350.+delay)*peak
                dv=initial@tips[j]
                final=rot(dv,(1.-q)*u(dv)+q*home[j])@initial
                fingers[i,j]=Rot.from_matrix(final).as_euler('xyz')
        data['curl']=fingers
    np.savez(W/f'take-{tag}.npz',**data)
    return data
def sequence(co,step=18):
    return np.concatenate([a+(b-a)*np.linspace(0.,1.,step,endpoint=False)[:,None] for a,b in zip(co[:-1],co[1:])]+[co[-1:]])
def scores(data,tag='clear'):
    rows=[]
    for f in range(303,438):
        i=index(f);d=f-285
        P=V['P'][d];pc=data['E'][i];pt=pr(pc,P);A=sequence(pc[1:])
        pp=pr(A,P);oc=V['shell'][d];r=V['radii'][d];uv=pr(oc,P)
        mouth=uv[8]
        def gap(a,b):return float(cdist(a,b).min())
        middle=sequence(data['R1'][i]);hind=sequence(T['R3'][i]);leg=np.concatenate((middle,hind))
        w=V['wings'][d].reshape(-1,3)
        ws=cKDTree(w)
        wing=float(ws.query(A)[0].min())
        normdist=np.linalg.norm((A[:,None,:]-oc[None,:,:])/r[None,:,:],axis=2)
        proxy=float(normdist.min())
        bend=angle(np.diff(pc,axis=0)[1:],np.diff(pc,axis=0)[:-1])
        new={'frame':f,'screen':np.round(pt,1).tolist(),'offset_from_eye_x':pt[2,0]-uv[10,0],'eye_screen_clearance':gap(pp,uv[9:11]),'to_front_of_head':gap(pp,mouth[None,:]),'middle_projection':gap(pr(sequence(pc[2:]),P),pr(leg,P)),'middle_world':gap(A,leg),'wing_proxy':wing,'torso_ratio':proxy,'flexion':np.round(bend,2).tolist()}
        rows.append(new)
    for key in ['offset_from_eye_x','eye_screen_clearance','to_front_of_head','middle_projection','middle_world','wing_proxy','torso_ratio']:
        a=np.array([k[key] for k in rows]);print(key,a.min().round(2),int(a.argmin()+303),'/ median',np.median(a).round(2))
    print('flexion range',np.min([r['flexion'] for r in rows],axis=0),np.max([r['flexion'] for r in rows],axis=0))
    print('bone length error',np.max(np.abs(norm(np.diff(data['E'][30:],axis=1))-lens)))
    (Q/f'poses-{tag}.json').write_text(json.dumps(rows,indent=1,default=float),encoding='utf8')
    return rows
if __name__=='__main__':
    for tag in sys.argv[1:] or ['grace','tuck']:
        print(tag);scores(solve(tag),tag)

