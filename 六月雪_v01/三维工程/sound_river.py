"""Liftoff: edit real Sound layers only. The shore receives the first pressure front at 18.3 s."""
from mix import start,paste,bake
def edit():
    start('C')
    hush=[(0.,.0),(3.,.553),(7.1,-.21),(10.,.17),(12.,-.8),(14.313,-.34),(16.797,-2.6),(17.93,-4.2),(18.39,-12.7),(20.1,-11.),(20.893,-5.59),(22.992,-.33),(24.,.06)]
    paste('bank','riprap',0.,0.,15.994,-19.2,pan=(-.296,.043),speed=.946,attack=.051,release=2.19,hp=47,lp=15870,env=hush,note='Small wavelets on the bank')
    paste('bank','riprap',13.744,2.083,13.908,-19.3,pan=(-.16,.087),speed=1.03,attack=2.4,release=.74,hp=53,lp=14840,env=hush,note='The opposite side of the slipway')
    paste('bank','tide',0.,.04,23.99,-19.214,pan=(-.37,.165),speed=.967,hp=81,lp=17600,attack=.061,release=.45,env=hush,note='Low gurgling from under the step')
    paste('near','tide',20.834,.588,4.121,-17.342,pan=-.224,speed=.997,attack=1.113,release=.353,hp=133,note='Last ripple on the same step')
    paste('city','rooftop',0.,.06,25.53,-23.71,pan=(.165,.002),speed=1.052,hp=95,lp=2404,attack=.11,release=.53,width=.58,env=hush,note='Hum from the far side of the sound')
    paste('engine','ferry',0.,0.,23.674,-17.773,pan=(-.411,.327),speed=.956,hp=39,lp=2700,width=.516,attack=.063,release=.416,
          env=[(0,-1.431),(4.21,.023),(10.03,.812),(13.36,1.031),(16.97,-1.43),(17.97,-2.51),(18.41,-6.2),(20.56,-6.711),(22.96,.37),(24,-.367)],note='Constant-speed crossing to the east')
    # Both releases are seen before they can be heard at this distance.
    paste('clasp','buckling',9.173,1.731,5.918,-23.061,pan=-.079,speed=.944,hp=39,lp=683,attack=.324,release=.978,width=.507,note='West fascia at 3.69 s plus travel time')
    paste('clasp','fascia',9.954,2.147,4.432,-29.5,pan=.084,speed=.581,hp=112,lp=2010,attack=.074,release=.437,note='Release of the second tine')
    paste('clasp','fascia',17.589,2.173,4.842,-26.723,pan=.236,speed=.786,hp=118,lp=1841,attack=.084,release=.497,note='East grip is the last to lift')
    paste('load','windwall',1.371,1.233,17.441,-22.2,pan=(.249,-.133),speed=.852,hp=39,lp=917,attack=1.11,release=2.487,
          env=[(1.36,-2.2),(5.184,-2.941),(8.7,-3.126),(11.,-.8),(14.,.894),(17.5,-1.517)],note='Wind moving around a wide waterfront, no early wing impact')
    paste('pressure','downdraft',17.539,0.,7.524,-8.83,pan=(-.02,.127),speed=.978,hp=29,lp=1811,attack=.32,release=.71,width=.766,note='Pressure arrives at 18.32 s, six seconds after the motion starts')
    # A quieter, band-limited return off the glass frontage. Keep the pressure on small speakers.
    paste('return','downdraft',17.709,.0,5.92,-14.36,pan=(.116,-.175),speed=1.037,hp=142,lp=914,attack=.622,release=1.143,width=.505,note='Midrange reflection off waterfront facades')
    paste('membrane','powder',17.686,.0,4.33,-11.701,pan=(.218,-.23),speed=.829,hp=58,lp=3543,attack=.26,release=.813,note='Flex of the wing, audible high portion at 18.58 s')
    paste('slipstream','windwall',17.848,2.29,10.538,-10.76,pan=(.268,-.428),speed=1.326,hp=33,lp=8412,attack=.498,release=1.592,
          env=[(17.848,-2.),(18.991,.751),(20.541,.462),(21.826,-2.98),(23.,-6.71)],note='Air displacement and second soft billow fade down the river')
    paste('slipstream','powder',19.248,3.028,8.61,-22.677,pan=(.107,-.538),speed=1.162,hp=517,lp=7021,attack=.676,release=1.436,note='Treble edge to the retreating air')
    bake()
if __name__=='__main__':edit()
