"""A single, physically traversed camera path over the parapet.
Continuous POV with a controlled lens pull from a detail to the wide discovery.
"""
from base import *
def curve(anchors,x):
    t=np.array([a[0] for a in anchors],float)
    y=np.array([a[1] for a in anchors],float)
    if x>=t[-1]:return y[-1]
    if x<=t[0]:return y[0]
    i=np.searchsorted(t,x)-1
    h=np.diff(t);m=np.diff(y)/h
    def grad(j):
        if j<=0:return m[0]
        if j>=len(m):return m[-1]
        v,w=m[j-1],m[j]
        if v*w<=0:return 0.
        a=2*h[j]+h[j-1];b=h[j]+2*h[j-1]
        return (a+b)/(a/v+b/w)
    u=(x-t[i])/h[i]
    return y[i]*(1-u)**2*(1+2*u)+y[i+1]*u**2*(3-2*u)+h[i]*u*(1-u)*((1-u)*grad(i)-u*grad(i+1))
def direct(cam):
    d=cam.data
    d.dof.use_dof=True;d.dof.aperture_blades=9
    d.dof.aperture_ratio=1.
    # One shoulder-height move. A handrail and eave really occlude the view.
    loc=[(-.5,-.003,-.001,.001),(0.,-.001,-.001,.0006),(.75,0.,0.,0.),
        (1.43,.002,.005,.003),(2.23,.018,.005,.011),(2.84,.005,.021,.086),
        (3.35,-.036,.045,.329),(4.06,-.094,.082,.529),(4.43,-.125,.076,.514),
        (5.42,-.158,.085,.53),(6.56,-.162,.109,.533),(8.06,-.134,.109,.519),
        (9.79,-.113,.113,.532),(10.27,-.034,.131,.546),(10.82,.212,.175,.494),
        (11.36,.514,.231,.563),(11.89,.732,.286,.537),(12.66,.843,.32,.577),
        (13.39,.863,.361,.585),(14.96,.886,.375,.603),(16.67,.871,.353,.586),
        (19.82,.875,.341,.591),(21.13,.913,.354,.61),(22.8,.914,.344,.594),(24.31,.883,.333,.592)]
    # Time, azimuth (+east), elevation, roll, focal length, focus, T-stop
    key=[(-.3,.027,-.628,-.183,69.,730.,10.6),(0.,.041,-.606,-.161,75.,724.,10.6),
       (.53,.119,-.511,-.109,103.,712.,10.6),(.74,.126,-.483,-.089,108.,711.,10.6),
       (.813,.1258,-.4826,-.081,110,.804,12.4),(.965,.1228,-.4808,-.0647,105.,.684,10.7),
       (1.26,.1186,-.475,-.0444,89.,.666,5.61),(1.62,.1164,-.4536,-.0314,72.,.65,3.4),
       (2.19,.0962,-.386,-.0187,58.,.737,2.61),(2.64,.073,-.31,-.011,48.,.876,2.8),
       (3.23,.03,-.264,-.024,43.,.935,2.58),(3.68,.009,-.252,-.019,42.,1.25,2.91),
       (4.09,-.048,-.215,-.006,45.,64.,4.81),(4.44,-.077,-.202,.002,48.,296.,5.82),
       (5.08,-.109,-.139,.0095,53.,495.,6.8),(5.94,-.097,.012,.0033,61.,697.,7.81),
       (6.59,-.091,.136,-.0088,67.,756.,7.63),(7.29,-.087,.194,-.0026,79.,761.,8.24),
       (8.17,-.087,.219,.0016,89.,754.,7.66),(9.19,-.084,.217,.005,92.,750.,7.64),
       (9.99,-.079,.224,-.00184,88.,763.,7.65),(10.46,-.076,.242,-.0193,83.,745.,7.31),
       (10.99,-.056,.283,-.029,73.,698.,7.15),(11.55,-.028,.366,-.025,65.,679.,7.41),
       (12.12,.043,.429,-.011,55.,664.,7.89),(12.77,.109,.512,.008,47.,711.,8.83),
       (13.19,.121,.544,.016,40.,748.,9.5),(13.84,.082,.449,.019,30.,833.,9.6),
       (14.56,.014,.291,.008,23.,836.,9.5),(15.25,-.005,.19,-.0016,19.86,803.,8.92),
       (15.93,.002,.196,.0017,20.,812.,8.29),(17.43,.012,.2,.004,20.39,855.,7.82),
       (19.4,.008,.193,.0031,20.23,834.,7.83),(20.18,-.004,.201,.0018,20.,811.,7.92),
       (20.93,-.021,.213,-.0032,19.85,805.,7.93),(21.71,-.042,.22,-.009,19.63,783.,8.),
       (22.64,-.061,.196,-.0051,19.65,756.,8.),(24.2,-.047,.181,.004,19.89,762.,8.)]
    def arrays(rows):return [[(p[0],p[j]) for p in rows] for j in range(1,len(rows[0]))]
    paths=arrays(loc);orient=arrays(key);orient[4]=[(t,1./f) for t,f in orient[4]]
    tlist=np.arange(-.333333,24.42,1./24)
    locs=[];poses=[];lenses=[];focus=[];iris=[]
    for t in tlist:
        x,y,z=[curve(v,t)for v in paths]
        x+=.531*smooth(10.66,12.94,t)
        y+=.125*smooth(11.3,13.05,t)
        az,elev,roll,lens,inv,ap=[curve(v,t) for v in orient]
        # Small, deliberate observer drift without artificial phone shake.
        amt=(.23+smooth(1.5,3.31,t)*.66+.52*pulse(2.4,3.45,4.24,t)+.98*pulse(9.6,11.27,12.53,t))
        def w(n):
            return .73*sin(3.65*t+n)+.44*sin(6.64*t+1.71*n)+.27*sin(10.9*t-1.63*n)+.144*sin(17.48*t+2.73*n)+.077*sin(29.76*t+n)
        x+=.0028*amt*w(1);y+=.0021*amt*w(.62);z+=.0024*amt*w(2.4)
        elev+=amt*.00276*w(.34)
        az+=amt*.0021*w(2.02)
        roll+=amt*.00224*w(3.512)
        # optical-axis roll, not world bank
        e=(Matrix.Rotation(-az,3,'Z') @ Matrix.Rotation(pi/2+elev,3,'X') @ Matrix.Rotation(roll,3,'Z')).to_euler('XYZ')
        locs.append((t,(x,y,z)));poses.append((t,e))
        lenses.append((t,lens));focus.append((t,1./max(.001,inv)));iris.append((t,ap))
    keys(cam,'location',locs);keys(cam,'rotation_euler',poses);keys(d,'lens',lenses)
    keys(d.dof,'focus_distance',focus);keys(d.dof,'aperture_fstop',iris)
