"""Body-led creature choreography, local units in metres and degrees.
The tables are the deliberate changes of support, not independent loops for each limb.
The rest of the animal is solved from them on a 96 Hz time base, then baked in Blender.
"""
import numpy as np
import math
P=np.asarray
T=np.arange(-3,27.0001,1/96)
def glide(t,a,b):
    w=np.clip((t-a)/(b-a),0.,1.)
    return w*w*(3.-2.*w)
def hit(t,a,b,c):return glide(t,a,b)*(1.-glide(t,b,c))
def follow(data,period,damp=.78):
    """Under-damped spring in a moving reference frame, integrated with an exact step."""
    pos=np.zeros_like(data,dtype=float)
    pos[0]=data[0]
    x=pos[0];v=0.*x
    w=math.tau/period; dt=1/96
    g=math.sqrt(1.-damp*damp)*w
    a=math.exp(-damp*w*dt)
    c=math.cos(g*dt);b=math.sin(g*dt)/g
    j=a*(c+damp*w*b);k=a*b;u=-a*b*w*w;r=a*(c-damp*w*b)
    for i in range(1,len(data)):
        goal=.5*(data[i-1]+data[i])
        d=x-goal
        x,v=goal+j*d+k*v,u*d+r*v
        pos[i]=x
    return pos
def table(rows,t=T):
    """Shape-preserving cubic interpolation. No overshoot beyond the keyed postures."""
    a=P(rows,float)
    x=a[:,0];y=a[:,1:]
    h=np.diff(x)
    sec=np.diff(y,axis=0)/h[:,None]
    grad=y*0.
    m,n=sec[:-1],sec[1:]
    v=(h[1:]*2+h[:-1])[:,None];w=(h[1:]+2*h[:-1])[:,None]
    valid=(m*n>1e-13)
    np.divide((v+w)*m*n,v*n+w*m,out=grad[1:-1],where=valid)
    j=np.clip(np.searchsorted(x,t)-1,0,len(x)-2)
    z=np.clip((t-x[j])/h[j],0,1)[:,None]
    return y[j]*(1-z)**2*(1+2*z)+y[j+1]*z**2*(3-2*z)+h[j,None]*z*(1-z)*((1-z)*grad[j]-z*grad[j+1])
def at(data,t):
    q=max(0.,min(len(T)-1.00001,(t+3)*96))
    k=int(q)
    return data[k]+(data[k+1]-data[k])*(q-k)
def delay(data,amount):
    t=np.clip((T+3-amount)*96,0,len(T)-1.0001)
    k=t.astype(int);w=(t-k).reshape((len(T),)+(1,)*(data.ndim-1))
    return data[k]+w*(data[k+1]-data[k])
def vec(x,y,z):return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

# Time, chest offset xyz, pitch bank yaw, optical head bearing (in body flight axes),
# left and right leading-edge action, signed sampling of the air with the left antenna.
# A starts in the VERY narrow reflected field. Preserve the position of the eye until the impact.
A=[
(-.5,0,0,0,0,0,0, 3,2,0, 0,0,2),
(1.11,1,1,3,1,.4,-.3, 6,4,-1, 1,-.5,9),
(3.51,4,7,9,-1.3,1.6,1.8, 2,1.4,4.1, .2,-1,-1),
(5.48,13,12,14,-3.6,4.8,3, -1.8,1.4,3.5, -4.8,2.8,-2),
(6.09,16,12,17,-3.3,5.4,1.6, -.8,2.3,-1.5, -5,3.8,5),
(6.98,4,1,12,1.6,1.5,-2.1, 9.6,-3.1,-8.4, 1.4,1.2,2),
(7.49,-8,-9,1,3.8,-1.2,-4.8, 13.2,-1.4,-11.5, 4.7,-.4,-4),
(7.94,-25,-18,-25,6.1,-5.83,-6.2, 15.2,-.3,-11.9, 7.9,-.4,-8),
(8.33,-28,-20,-29,5.5,-6.4,-5.8, 13.5,1,-11.5, 4.1,-1.8,-8),
(8.93,-20,-16,-19,3.1,-3.9,-4.8, 10.2,.4,-9.4, 1.9,-1.2,-7),
(10.24,-13,-8,-12,.6,-2.1,-3.3, 6.3,-.1,-7.8, 1.,-.5,2.5),
(11.76,-9,-5,-5,-1.5,-1.8,-1.8, 3.2,1,-4.2, .4,.2,5),
(13.1,-2,-2,1,-.35,.65,-.2, 2.8,.6,-1.4, -.5,.7,-1),
(14.44,1,-2,3,.2,1.45,.2, 3.9,-.6,-.4, -1.5,.8,8.5),
(15.38,1,-4,2,.1,1.4,.7, 3,-1.9,1.1, -1.8,.6,10.4),
(15.96,-1,-5,1,.32,1.16,.45, 1.2,-4.2,-1.4, -.8,.2,20.1),
(16.52,-5,-10,-1,1.4,.58,-.84, 8.2,1.1,-19.8, .8,1,13),
(16.87,-12,-18,-5,3,-1.23,-3.8, 10.9,3.2,-24.2, 2.1,.7,5),
(17.52,-21,-24,-12,3.93,-3.55,-6.28, 9.9,1.4,-21.53, 2.7,-1.3,3),
(18.37,-19,-24,-12,3.26,-3.2,-6.2, 9.5,1.6,-21, 2,-.6,1.8),
(19.15,-8,-17,-22,4.88,-4.8,-4.93, 11,2,-20.24, -.9,.5,-3.7),
(19.52,-3,-18,-25.1,5.4,-5.7,-4.7, 10.4,1,-17.9, -.4,.7,-4.1),
(20.34,-17,-11,6,-2.9,5.1,-2.14, 4.4,-2,-14.8, 9.9,2.4,1),
(20.72,-19,-7,8,-3.2,6,-1.3, 2.6,-2,-13.8, 6.1,3.2,5.6),
(21.48,-5,-9,-12,1.4,-3.8,.8, 8.8,-.4,-10.2, -6.1,-2.1,-3.3),
(21.87,-1,-10,-14,2.5,-4.6,1.7, 10,-1.3,-8.2, -6.3,-2.7,-3.8),
(22.91,-6,-5,-3,-.5,.48,.28, 6.4,.1,-10.7, 1.45,.55,1.1),
(24.29,-8,-7,-5,.74,-1.18,-.27, 6,1.55,-12.3, -.18,-.3,3.4)]
B=[
(-1,0,2,0,.5,.3,0, 1,1,1, .2,0,-1),
(2.46,-1,-3,-4,.87,-.84,.1, 3,1,-2, .07,.45,2.2),
(4.53,1,-4,1,-.4,-.4,-.4, 1,.5,.5, -.27,.3,-.7),
(6.32,-2,-2,-1,.23,-.14,-.37, 1,-.1,.7, .4,-.2,.45),
(7.62,-2,-2,-2,.62,.35,-.4, 1,.7,1.64, -.06,.05,7.26),
(8.88,0,2,2,-1.12,.94,-.58, .3,-1.1,1.7, -.65,.43,4.44),
(9.78,1,6,4,-1.66,1.67,-.61, -.6,-1.84,2.4, .2,1.48,-2),
(10.99,-.3,4,1,-.72,.07,-.31, 1.4,-1.12,2., .24,.19,1.32),
(11.76,-1,1,1,-.39,-.11,.16, 1.9,-2.7,1.1, 0,0,6.7),
(12.31,-1,-2,-.7,.27,-.8,.3, 1.37,-4,-1.84, .15,-.36,16),
(12.65,.54,-3,-2,.66,-.33,1.48, 1,-6.9,.84, -.37,.13,19.6),
(13.04,1.1,-4,-2.5,.79,.3,1.68, 1.84,-7.1,-4.7, -.58,.26,8.1),
(13.61,-4,-9,-4.1,1.83,.13,-1.68, 5.83,1.3,-36.7, .7,1.4,-1.1),
(13.97,-8,-12,-4.5,1.77,-1.3,-4.38, 6.5,2.2,-47.44, 1.45,1.1,-4.5),
(14.47,-13.1,-14,-7.6,.1,-3.56,-7.91, 2.4,-3.5,-51.95, 2.25,-1.1,-4),
(14.96,-14.6,-12.8,-6.3,-1.01,-3.35,-8.6, 1.22,-6.51,-50.81, 1.26,-.9,.12),
(15.39,-14.1,-12.1,-5.8,-.44,-2.53,-8.22, 1.51,-5.5,-50.59, .77,-.53,1.38),
(15.97,-15.6,-15.9,-9.4,.67,-2.83,-8.43, 4.45,-9.84,-47.76, 1.31,-.2,-2.3),
(16.75,-17.3,-19,-10,1.25,-3.23,-8.11, 4.72,-9.13,-46.45, 2.26,-.42,-.3),
(18.1,-12,-13,-6,.42,-1.51,-6.17, 3.96,-7.7,-42.24, .54,-.24,5)]
C=[
(-1,0,0,0,0,0,0, .6,1.5,1, .2,.4,.1),
(1.31,-1,1,2,-.34,.53,-.28, 1.3,.2,-1.1, .44,-.41,2.4),
(1.98,-4,-3,-2,1.64,-1.5,-.8, 4.71,-2,-5.58, .95,-.49,10.1),
(2.87,-7,-8,-11,2.7,-2.47,1.65, 6,-4.5,-.7, 1.71,-2.41,6.7),
(3.46,3,-7,-6,.16,1.3,2.2, 3,1.1,3, -.1,.43,-2.4),
(4.17,15,4,6,-3.36,4.6,2.9, -1.5,-1,6, -2.1,1.77,-3),
(4.87,21,12,7,-3.96,5.6,4.1, -.53,-3.2,6.78, -2.47,1.7,2.4),
(5.58,18,7,-.67,-.45,2.4,3.82, 3.7,-2.17,2.74, -.5,.4,4.6),
(6.59,9,5,-7,1.18,.76,.71, 4.64,2.1,-13.12, .93,-1,-3.4),
(7.48,1,2,-10,2.91,-1.22,-2.81, 2.77,.75,-16.76, .96,-1.73,-6.8),
(8.52,-4,2,-1,-.82,-2.37,-3.16, -5.12,.36,-15.84, 1.32,.33,-2.6),
(9.57,0,6,5,-2.3,-1.6,-1.9, -6.7,2,-15.86, .45,2.1,2.4),
(10.57,6,0,-4,.76,-1.13,-.2, -4.13,2.57,-18.7, -.52,.49,10.26),
(11.34,9,-11,-20,3.64,-2.22,-1.51, 2.9,1.7,-22.64, -1.36,-.2,7.82),
(11.82,11,-16,-27.43,5.27,-3.46,-2.66, 4.38,-1,-21.64, -1.52,-.67,3.4),
(12.14,5.7,-18,-21.3,4.78,-3.22,-3.1, 2.75,-.54,-23.42, -.7,.51,-2.31),
(12.68,-8,-23,18,-2.2,1.72,-4.33, -.16,2.2,-26, 2.51,2.44,-7.78),
(13.34,-16,-24,30.2,-5.33,3.57,-4.88, 8.3,2.77,-28.32, .66,3.61,-3.8),
(14.11,-17,-19,20,-3.88,3,-3, 15.2,2.3,-29.32, -1.3,2.26,-3.29),
(15.13,-6,-8,4,.94,1.61,-1.84, 22,-1.4,-35.45, -.71,-1.21,-5.2),
(15.96,7,0,-12,3.53,-1.72,1.3, 23.3,-4,-40.1, 2.32,-1.72,-7.3),
(16.46,13,-4,-8,2.15,-2.74,1.57, 21.5,-3.11,-39.85, 3.12,-1.27,-3.47),
(17.61,11,-17,12,-2.47,-4.97,2.7, 13.3,.6,-33.47, .67,.26,1.73),
(18.86,-3,-23,11,-3.82,-1.74,-.52, 7.8,1.17,-28.9, -1.1,1.17,-3.6),
(20.61,-4,-3,-14,2.47,3.7,-1.8, 5.9,3.2,-28.94, 1.38,-1.4,-4.7),
(21.85,7,0,11,.46,2.24,-1.6, -1.57,3.1,-29.47, -.67,1.67,1.4),
(23.618,0,-15,-3,-1.26,-2.53,1.6, 4.31,-.5,-32.52, -.76,.6,1.36),
(25.34,1,-7,3,.42,-.63,.42, 4.22,-.53,-34.74, .9,-.43,-4)]
class Score:
    def __init__(self,film):
        self.film=film
        t=T
        data=table({'A':A,'B':B,'C':C}[film])
        self.posture=data
        # Expansion is small, not a regular mammal-like pant. Group and phase changes.
        air=table([(-2,.43),(-.42,-.57),(1.22,.66),(2.84,-.65),(3.81,.22),(5.23,-.37),
              (6.44,.35),(7.13,-.23),(8.4,-.62),(9.24,.71),(10.41,.28),(11.44,-.63),(12.42,.48),
              (13.91,-.46),(14.82,.45),(15.33,.43),(16.54,-.74),(17.53,.33),(18.78,-.54),
              (20.13,.4),(21.33,-.31),(22.74,.78),(24.52,-.41),(26.,.32)])[:,0]
        self.air=air
        self.body=follow(data[:,:6],.362,.793)
        self.body[:,:3]+=vec(.88*air,1.39*air,3.2*air)
        self.body[:,3:]+=vec(-.47*air,-.125*air,.077*air)
        self.gaze=follow(data[:,6:9],.236,.712)
        self.flap=follow(data[:,9:11],.456,.72)
        self.flick=follow(data[:,11],.267,.642)
        if film=='A':
            # Keep the original optical alignment before the drop reaches the puddle.
            g=glide(t,1.77,3.48)[:,None]
            old=P([2.18*np.sin(.85*t-.31),2.5*np.sin(.62*t),4.1*np.sin(.77*t-.35)+1.5*np.sin(1.26*t),1.4*np.sin(.72*t+.2),1.3*np.sin(.69*t+.5),1.1*np.sin(.65*t-1)]).T
            self.body=old*(1.-g)+g*self.body
            b=hit(t,-.77,.57,2.63)
            a=vec(2.67*np.sin(.66*t)+6*b,2.6*np.cos(.61*t)+2.7*b,2.13*np.sin(.9*t+.2)-2.4*b)
            self.gaze=(old[:,3:]+a)*(1.-g)+g*self.gaze
            from fanning import muscles
            muscles(self)
        if film=='C':
            # From the first launch the thoracic elevation moves with the pressure pulse.
            lift=table([(10.,0.),(11.92,0.),(12.31,.19),(13.251,.804),(14.25,-.791),
                        (15.38,1.),(16.29,-.77),(17.21,1.18),(18.09,-.664),
                        (18.86,.941),(19.71,-.729),(20.51,.74),(21.27,-.598),
                        (21.944,.794),(22.813,-.581),(23.51,.728),(24.34,-.31)])[:,0]
            self.thrust=follow(lift,.327,.75)
            self.body[:,2]+=15.21*self.thrust
            self.body[:,1]+=3.712*self.thrust
            self.body[:,3]-=1.924*self.thrust
            self.gaze[:,0]-=.821*delay(self.thrust,.126)
            self.flick+=delay(self.thrust,.093)*3.942
        self.shoulder=self.body[:,3:].copy()
        self.lean=self.body[:,:3]
        self.load=follow(self.body,.973,.634)-self.body
        self.drag=follow(self.body,1.77,.75)-self.body
        self.headLag=follow(self.gaze,.799,.55)-self.gaze
        self.wingLag=follow(self.flap,.764,.692)-self.flap
        self.airload=follow(self.flick,.851,.553)-self.flick
        self.fly=glide(t,12.4,16.74) if film=='C' else 0.*t
        self.drive=hit(t,11.89,13.85,16.37) if film=='C' else (hit(t,19.49,20.42,21.78) if film=='A' else .24*hit(t,12.44,13.8,15.26))
        if film=='A':self.drive=self.thrust
        if film=='C':self.drive=.74*self.drive+.61*self.thrust
    def antenna(self,sign):
        # Root points toward the stimulus, the flagellum keeps travelling when the neck arrests.
        t=T;w=sign<0
        tap=self.flick if w else -.68*delay(self.flick,.195)+.19*self.airload
        wind=self.fly
        base=vec(.36*tap-3.9*wind+.38*self.load[:,3],.78*tap+sign*(7.8*wind+1.72*self.air),-.4*sign*tap+sign*(10.72*wind-3.41*self.drive))
        if self.film=='A':
            g=glide(t,1.63,3.42)[:,None]
            st=hit(t,-.18,.52,1.86)
            old=vec(3.2*np.sin(1.06*t+sign)+4*st,sign*(3.15*np.sin(t*.92+sign)+(-14.5 if w else -5.8)*st)+1.8,4.1*np.sin(t*.69)+sign*4*st)
            base=g*base+(1.-g)*old
        # Normal stress propagates from the scape towards the flagellum.
        driver=base+self.gaze+vec(.12*self.lean[:,2],-.087*self.lean[:,0],.057*self.lean[:,1])
        level=follow(driver,.88 if w else .76,.479)-driver
        bend=level*P([.82,1.08,.79])+vec(-4.6*self.drive,sign*(-5.8*wind+2.78*self.drive),-sign*6.6*wind)
        if self.film=='A':bend*=glide(t,1.1,2.85)[:,None]
        torsions=[]
        for i in range(5):
            d=i/4
            torsions.append((.16+.08*d)*delay(bend,.05+.27*d+(.037 if w else 0.))+.036*d*delay(self.headLag,.32*d))
        return base,torsions
    def abdomen(self):
        # A traveling abdominal bend. The unladen end follows the change of support.
        t=T;off=self.lean;rot=self.shoulder
        z=off[:,2];roll=rot[:,1];yaw=rot[:,2];pitch=rot[:,0]
        wave=vec(-.39*pitch-.072*z+1.46*self.air, -.31*roll, -.82*yaw+.417*roll-.093*off[:,0])
        if self.film=='C':
            brace=glide(t,.68,3.72)-.34*glide(t,7.15,10.77)-.66*glide(t,11.05,13.61)
            lift=hit(t,11.49,13.89,15.82);curl=hit(t,14.29,16.47,19.84)
            # The abdomen swings behind the supporting side. This opens sky between the first foot and tower.
            unpin=glide(t,1.23,3.74)*(1.-glide(t,5.09,8.72))
            wave+=vec(.53*unpin,-7.15*unpin,-8.1*unpin)
            wave+=vec(-10.4*brace-10.6*lift+18.5*curl-4.1*hit(t,17.27,18.71,21.5),-5.8*lift+6.2*curl,-37.1*brace-7.4*lift+8.5*curl-11.8*hit(t,16.54,18.69,21.6))
        elif self.film=='A':
            wave+=vec(-3.1*hit(t,6.73,7.88,9.86)-4.1*delay(self.thrust,.08),1.97*self.drive,3.46*delay(self.thrust,.027)-2.73*self.committed)
        hidden=vec(self.drag[:,2]*.178+.53*self.drag[:,3],self.drag[:,4]*.62,-self.drag[:,0]*.159+.27*self.drag[:,5])
        a=follow(wave,.58,.79)
        turns=[]
        for i in range(8):
            u=i/7
            wave_i=delay(a,.013+u*.82)+delay(hidden,.488*u)*u
            weight=[.644,.144,.116,.101,.099,.086,.072,.058][i]
            turns.append(wave_i*weight)
        return turns
