"""Analytic fixed-length articulated limbs, pinned grips, transported pole vectors."""
from base import *
import liftoff as air
import lepidoptera as moth
from score import at, Score, T, vec, follow, delay, hit
from functools import lru_cache
CHEST=moth.CHEST
FRONT=[
 [(18,706,319),(29,639,265),(-4,597,312),(-58,725,230),(-66,747,210)],
 [(100,747,320),(114,702,232),(197,711,274),(278,814,199),(296,833,175)]]
REAR=[
 [(-38,785,306),(-91,751,255),(-85,726,329),(-218,832,221),(-312,885,68),(-339,905,27)],
 [(58,835,282),(137,840,245),(166,861,282),(194,882,193),(188,860,84),(176,877,76)],
 [(-15,864,299),(-46,926,266),(-158,943,315),(-286,1115,237),(-391,1145,65),(-399,1169,22)],
 [(75,876,300),(96,928,267),(175,982,277),(279,1046,176),(317,1179,61),(299,1208,33)]]
def rotation(a,b):
    return A(V(a).rotation_difference(V(b)).to_matrix())
def Rv(a):return R(*a)
def softbox(q,low,high,w):
    # Continuous onset of an angular limit before the linkage is fully extended.
    if q<low+w:
        return low if q<low-w else low+((q-low+w)**2)/(4*w)
    if q>high-w:
        return high if q>high+w else high-((q-high-w)**2)/(4*w)
    return q
def hinge(a,b,length,ideal,lower,upper):
    # Find the nearest proximal orientation for which a two-link reach is possible.
    joint=a+length*unit(ideal-a)
    d=np.linalg.norm(joint-b)
    s=softbox(d,lower,upper,12.)
    if abs(d-s)<1.e-7:return joint
    v=b-a;D=np.linalg.norm(v);v=v/D
    x=(length*length+D*D-s*s)/(2*D)
    h=sqrt(max(.0,length*length-x*x))
    n=unit(ideal-a-v*np.dot(ideal-a,v))
    return a+x*v+h*n
class Animal:
    def __init__(self,film):
        self.film=film;self.score=Score(film)
        self.front=A(FRONT,float);self.rear=A(REAR,float)
        if film=='B':self.rear[0,:3]=[(-32.,737.,308.),(-127.,719.,220.),(-119.,705.,321.)]
        self.air=film=='C'
        self.rot=R
        self.hinges=[air.trailing(i,p) for i,p in enumerate(self.rear)] if self.air else []
        self.danger=[]
        self.deltas=[]
        # Signal at the haunch. A change in support does not travel instantaneously to the claws.
        self.hind=[]
        for j in range(5):
            u=(j+1)/5
            wind=follow(self.score.body,.43+.968*u,.641)-self.score.body
            angles=vec(.073*wind[:,1]+.034*wind[:,2]+.46*wind[:,3],
                     -.063*wind[:,0]+.42*wind[:,4]+.042*wind[:,2],
                     .078*wind[:,0]+.701*wind[:,5])
            self.hind.append(delay(angles,.04+j*.069))
    @lru_cache(None)
    def core(self,t):
        p=at(self.score.body,t)
        return CHEST+p[:3],R(*p[3:])
    def local(self,x,t):
        c,m=self.core(t);return CHEST+m.T@(x-c)
    def place(self,x,t):
        c,m=self.core(t);r=c+m@(x-CHEST)
        return air.world(r,t) if self.air else r
    def flight(self,t):
        return air.rig(t)[1] if self.air else np.eye(3)
    def plant(self,side,t):
        # Ground and swing targets in chest-local coordinates. Orientational as well as positional lock.
        west=side<0;tag=self.film;u=0 if west else 1
        anchor=self.front[u,4].copy()
        ankle=np.eye(3);unloaded=0.
        slope=0.
        if tag=='A' and west:
            import grasp
            anchor+=grasp.approach(t)+A([-94.,-11.3,3.2])*(1.-smooth(3.09,7.35,t))
            slope=1.-smooth(6.42,7.378,t)
            ankle=R(-9*slope,11*slope,-6*slope)
        elif tag=='B':
            if west:anchor[2]-=1.46
        elif self.air:
            start,end=(4.02,6.558) if west else (12.175,14.49)
            free0,free1=(4.059,5.305) if west else (12.18,12.97)
            unloaded=smooth(start,end,t)
            bend=smooth(free0,free1,t)
            last=anchor.copy()
            if west:last[2]-=1.46
            anchor=air.forefoot(side,t)
            if t<free0:
                # Clamp while supporting the load. Release in the world frame before drawing the wrist back.
                anchor=air.inv(last,t)
            elif t<free0+.22:
                anchor=air.inv(last,t)+(anchor-air.inv(last,t))*smooth(free0,free0+.22,t)
            carry=self.local(anchor,t)
            d=at(self.score.drag,t)
            p=unloaded*(anchor-carry)+unloaded*(.25*d[:3])
            if west:
                p+=A([-16.,-25.,19.])*pulse(4.08,5.36,7.34,t)+A([8.,-9.,-14.])*pulse(8.27,11.81,13.93,t)
                # Fold in front of the middle coxa. Carry the hook under, then aft of the sternum.
                p+=A([18.,-43.,-37.])*smooth(12.03,14.15,t)+A([1.6,14.1,-1.6])*smooth(15.81,17.15,t)
            else:
                p+=A([6.,-22.,25.])*pulse(12.24,13.61,15.83,t)
                # Draw the fore tarsus in front of the second joint before folding.
                p+=A([4.,-41.,5.])*pulse(14.46,16.21,17.51,t)
            swing=pulse(13.27,15.47,17.73,t)
            p+=A([-side*20.,32.,11.])*swing+A([-side*7.3,27.,16.])*smooth(13.,17.24,t)
            rot=air.ankle(side,t)*180/pi
            twist=Rv(rot+[side*4.*swing,-side*6.7*swing,side*7.1*swing])
            flying=self.flight(t)@self.core(t)[1]
            rest=Quaternion((1,0,0,0)).slerp(Matrix(flying).to_quaternion(),bend)
            # Return the ankle as a global orientation, later converted to a local hinge.
            ankle=A(rest.to_matrix())@twist
            return carry+p,ankle,unloaded
        return self.local(anchor,t),ankle,unloaded
    @lru_cache(None)
    def fore(self,side,t):
        west=side<0
        p=self.front[0 if west else 1]
        length=np.linalg.norm(np.diff(p,axis=0),axis=1)
        first,L,M,last=length
        toes,orientation,free=self.plant(side,t)
        brace=at(self.score.body,t)
        joint=at(self.score.load,t)
        press=-brace[2]*.123
        fly=smooth(12.71,16.66,t) if self.air else 0.
        # The wrist approaches the rail with an arced path. The coxa leads the humerus as the body turns.
        pre=1.-smooth(5.79,7.85,t) if west and self.film=='A' else 0.
        strike=pulse(6.14,7.38,8.74,t) if west and self.film=='A' else 0.
        spread=smooth(8.76,12.57,t) if west and self.film=='B' else 0.
        upper=R(3.1*free+13.6*fly+.46*press-1.4*pre,side*(8.6*free+4.*fly-3.4*strike)+.38*brace[4],
             -side*(7.81*free+14.*fly)-10.*spread-18.3*pre-4.9*strike+.42*brace[5]+.36*joint[5])
        lower=R(-12.26*free+15.7*fly+3.2*pre+.77*press,side*8.42*free-4.8*strike,side*6.78*free+.62*joint[4]-1.3*press)
        root=p[0]
        shoe=toes+lower@(p[3]-p[4])
        # Keep the last pin within the reach cone even at the deepest crouch.
        shoe=hinge(toes,root,last,shoe,.1,np.sum(length[:3])-3.1)
        shoulder=hinge(root,shoe,first,root+upper@(p[1]-root),abs(L-M)+5.,L+M-5.)
        if west:
            pole=shoulder+A([-33.,-42.,47.])+A([-24.,-26.,1.])*free+A([-13.,21.,-12.])*fly
            pole+=A([-17.,-20.,13.])*pre+A([-27.,-4.,-8.])*spread+A([-9.,-12.,-3.7])*strike
        else:
            pole=shoulder+A([43.54,-24.9,58.2])+A([-14.,-39.,19.])*free+A([-24.,-7.,-4.])*fly
            # Sweep the loaded elbow clear of the turning cheek before tucking the foot under the keel.
            if self.air:pole+=A([30.,0.,-24.])*pulse(12.62,15.61,17.87,t)
        pole+=A([-.68*brace[0],-.21*brace[1],-.45*brace[2]])+.3*joint[:3]
        axis=unit(shoe-shoulder);lengthPole=np.linalg.norm(np.cross(pole-shoulder,axis))
        mid=air.two_bone(shoulder,shoe,pole,L,M)
        q=A([root,shoulder,mid,shoe,toes])
        err=max(abs(np.linalg.norm(np.diff(q,axis=0),axis=1)-length))
        self.deltas.append([t,side,err,lengthPole])
        if err>.0006 or lengthPole<5.:self.danger.append((round(t,4),side,round(float(err),3),round(float(lengthPole),2)))
        r=A([rotation(a,b) for a,b in zip(np.diff(p,axis=0),np.diff(q,axis=0))])
        ankle=self.core(t)[1].T@self.flight(t).T@orientation
        return q,r,ankle
    @lru_cache(None)
    def back(self,i,t):
        side=-1 if i%2==0 else 1
        p=self.rear[i]
        ref=self.hinges[i](t) if self.air else p
        q=[p[0]];r=[]
        rot=self.core(t)[1]
        grip=at(self.score.body,t)
        balance=(1.-smooth(12.52,15.62,t)) if self.air else 1.
        flight=smooth(12.46,16.78,t) if self.air else 0.
        # The four free legs fold in toward the keel. The tibia follows, the claws trail last.
        pull=smooth(12.2+.135*i,15.78+.17*i,t) if self.air else 0.
        for j,d in enumerate(np.diff(ref,axis=0)):
            st=t-(.09*i+.072*j)
            f=(j+1)/5
            delayed=at(self.hind[j],st)
            hold=at(self.score.body,st)
            push=at(self.score.drive,st)
            angles=delayed*(.57+.52*f)
            angles+=balance*A([-.62*hold[3]-.06*hold[2],-.47*hold[4]-.042*hold[0],-.7*hold[5]])
            angles+=A([-1.4*push+pull*(2.2+4.35*j),side*(.29+.4*f)*push+side*(4.2+f*5.6)*pull,side*(.68*push+2.1*pull)])
            if i==0 and self.film=='B':
                angles+=A([1.2,-2.4,-5.3])*smooth(11.8,14.64,t)
            if i==1 and j>=2:
                # The nearer unweighted tarsus hangs in clear air between the tower and the foreground roof.
                # Tibia under the abdomen, tarsal hook curled inward, delayed response to a change of support.
                weight=1.-smooth(12.42,15.66,t) if self.air else 1.
                fold=at(self.score.body,st-.16)
                tuck=A([-6.3,14.8,1.9]) if j==2 else A([-8.1,22.,-3.]) if j==3 else A([8.4,30.3,6.2])
                angles+=weight*(tuck+A([.112*fold[2],-.48*fold[4]-.117*fold[2],.21*fold[0]]))
            if i>=2:
                angles+=A([-.64*push,-side*1.8*push,side*3.2*push])
            if self.air and i<=1:
                # Middle pair clears the two longer hind tarsi in flight. The femur opens
                # on the first power stroke. Successive tibial flexions damp before exit.
                open_angle=smooth(12.63+.079*i,14.48+.047*i,st)
                recover=pulse(13.83+.111*i,15.37+.1*i,17.46+.06*i,st)
                drive=pulse(14.95,16.18,17.22,st)-.63*pulse(16.59,17.48,18.44,st)
                sidebend=([0.,1.8,12.3,17.4,13.] if i==0 else [0.,2.4,27.6,36.7,14.])[j]
                angles[1]-=side*sidebend*(open_angle+.113*recover+.176*drive)
                angles[0]+=(-1. if i else 1.)*open_angle*([0.,0.,6.,11.,13.][j])*(.76+drive*.64)
                angles[2]+=side*recover*[0.,0.,4.21,9.73,11.7][j]
            new=Rv(angles)@d
            # Trailing pair closes ahead of the soft abdominal plates and stays on its own side of the tail.
            run=smooth(12.05,15.46,t) if self.air else 0.
            if i==2:
                new=R(0,0,[30.6,14.,1.,0.,0.][j]+[32.,15.,23.,9.,3.][j]*run)@new
            if i==0 and self.air:
                new=R(0,0,[0.,7.1,45.6,43.,13.][j]*run)@new
            q.append(q[-1]+new)
            r.append(rotation(p[j+1]-p[j],new))
        return A(q),A(r)
