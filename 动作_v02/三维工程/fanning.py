"""Perched flurry, in the same world and 24 fps camera as the landing.

The torqued free edge reverses after the costa, the two wing pairs share the thoracic
impulse, and the feet remain on their supports. This is an art-directed large animal.
"""
import numpy as np
# Time, elevation, chord rotation around X, fore/aft sweep around the support, loading pulse.
# Each downstroke has a distinct duration. A brief preparatory tremor precedes the first large stroke.
EVENTS=[
 (17.62,0.,0.,0.,0.),
 (17.97,2.5,1.7,-.66,.04),
 (18.13,8.4,6.9,.9,-.22),
 (18.307,1.45,-1.13,1.31,.27),
 (18.51,7.73,4.6,.74,-.21),
 (18.632,4.28,2.7,-.03,.11),
 (18.973,22.4,25.8,-3.21,-.68),
 (19.29,36.6,29.5,.32,-.39),
 (19.43,33.6,17.7,3.1,.13),
 (19.819,1.46,-5.8,.64,.86),
 (19.966,-1.51,1.1,1.2,.68),
 (20.204,14.1,21.6,-3.38,-.58),
 (20.55,41.7,34.8,-.26,-.56),
 (20.686,36.9,23.1,3.68,.53),
 (21.021,1.72,-7.3,.26,1.04),
 (21.123,-.55,.4,.44,.88),
 (21.44,26.7,33.6,-3.6,-.92),
 (21.68,42.35,34.23,.34,-.517),
 (21.849,34.1,16.6,3.91,.72),
 (22.17,1.71,-6.41,.386,1.05),
 (22.271,1.1,1.92,-.16,.806),
 (22.54,26.4,29.01,-3.72,-.911),
 (22.726,37.,28.4,.11,-.426),
 (22.894,25.6,7.2,4.1,.724),
 (23.148,2.33,-7.61,1.71,1.187),
 (23.24,-.18,1.3,.93,.683),
 (23.537,30.38,34.9,-4.62,-1.12),
 (23.715,43.22,36.77,-.47,-.261),
 (23.938,22.,6.71,4.74,.98),
 (24.175,1.89,-6.45,.41,1.211),
 (24.299,.56,-.71,.27,.72),
 (24.707,21.2,17.97,-3.2,-.525),
 (25.31,2.,1.5,0.,.1)]
# Peak pressures occur at the end of the power strokes. Distance and sound travel are handled separately.
PEAKS=np.array([19.814,21.024,22.147,23.119,24.133])
def muscles(score):
    from score import table,T,follow,vec,glide,delay,hit
    t=T
    data=table(EVENTS)
    score.burst=data
    engage=glide(t,17.64,18.665)
    force=follow(data[:,3],.346,.705)
    score.thrust=force
    score.committed=engage
    p=glide(t,17.86,19.35)
    relax=glide(t,21.41,23.23)
    tilted=follow(data[:,2],.664,.662)
    # Weight moves over the two fixed feet. The shoulder rises through a pressure stroke.
    trunk=vec(-17.46+9.6*p-5.7*relax-3.2*force+.142*tilted,
             -22.-9.61*p-11.4*relax+5.74*force+.051*tilted,
             -11.71+3.71*p+5.11*relax+20.71*force-1.24*score.air)
    pitch=vec(2.58-2.13*p-3.331*force+.229*score.air,
             -2.76+2.3*p-1.97*relax-.83*force-1.115*score.air,
             -6.3+3.439*p-3.6*relax+.782*force-.044*tilted)
    target=np.hstack([trunk,pitch])
    shoulder=follow(target,.384,.694)
    score.body+=engage[:,None]*(shoulder-score.body)
    # The head stays almost level with a short lag. The antennae see faster recoil.
    gaze=vec(8.6-2.72*p-.9*relax+1.37*delay(force,.098)+.34*score.air,
             1.9-.8*p-.62*relax-.942*delay(force,.066),
             -21.+3.9*p-5.9*relax-.713*delay(force,.079)+.43*score.air)
    score.gaze+=engage[:,None]*(gaze-score.gaze)
    score.flick+=engage*(-2.27-1.91*score.air+3.7*delay(force,.064)-score.flick)
    score.flap*=1.-engage[:,None]
def kinematics(a,name,drive,whole,u):
    """World-compensated sweep with synchronous fore- and hindwings at the thorax.
    The pressure wave travels across the span. Use a short retarded twist through each reversal."""
    from score import follow,delay,vec,glide,T
    front=name[1]=='F';side=-1 if name[0]=='L' else 1
    s=a.score
    # One trigger. No opposite-phase take-up at separate leading and trailing pivots.
    lag=(.009 if side>0 else .0)+(.0 if front else .029)
    interval=(.096 if front else .119)*u**1.31
    angle=delay(s.burst,interval+lag)
    swing=delay(s.burst,interval*1.34+lag+.034*u)
    roll=angle[:,0]
    pitch=swing[:,1]
    sweep=angle[:,2]
    # The longer power strokes close the white silhouette overhead and
    # open it again below the skyline. The hindwing keeps the street clear.
    press=glide(T,18.64,19.24)
    load=glide(angle[:,3],.07,.785)
    roll=roll*(1.+.314*press)-press*load*(6.4 if front else 2.47)
    pitch=pitch*(1.+.116*press)
    sweep=sweep*(1.+.31*press)
    # At the lower turning point, the rear lobe of the membrane must clear the streets.
    if not front:
        roll=.838*roll+1.45*s.committed
        pitch=pitch*.742
    if side>0:roll*=.979
    # Rotate about the span into the return stroke. The tip turns over a little more than the shoulder.
    recoil=(angle[:,1]-swing[:,1])*(.48 if front else .23)
    pitch=pitch*(.913+.12*u)+recoil+.067*u*roll
    # Sweep in the horizontal plane reverses twice per stroke.
    heading=-side*(sweep+.046*roll)
    target=vec(pitch-.81*s.shoulder[:,0],-side*roll-.936*s.shoulder[:,1],heading-.349*s.shoulder[:,2])
    target=follow(target,.147 if front else .161,.714)
    mix=glide(T,17.662,18.127)[:,None]
    return drive*(1.-mix)+mix*target
