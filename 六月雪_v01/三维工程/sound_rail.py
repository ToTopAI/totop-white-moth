"""Location edit for the six non-musical Sound takes heard from inside the railway car."""
from mix import start,paste,bake

def edit():
    start('B')
    # The axle noise and carriage ventilation are continuous through all three openings.
    paste('bogie','viaduct',0.,0.,18.,-11.54,pan=.014,hp=37,lp=11500,attack=.026,release=.051,
          env=[(0,.62),(2.,.43),(3.5,1.),(4.8,-1.),(7.,-.3),(8.,.22),(11.,-1.5),(14.1,-2.2),(15.55,-1.1),(16.75,-.21),(17.08,-3.4),(17.79,-3.01)],note='Closed side glass, same moving train for the duration')
    paste('tread','joints',-.26,1.32,11.97,-16.33,hp=111,lp=9460,pan=(.071,-.024),attack=.21,release=1.56,width=.843,
          env=[(.0,-.17),(2.,-.56),(4.23,.9),(6.,-1.),(7.73,.03),(8.93,.35),(10.15,-.18)],note='Steel rolling on the viaduct')
    paste('tread','joints',8.755,2.05,11.973,-17.25,hp=82,lp=7390,pan=(-.06,.12),attack=1.51,release=.84,speed=.994,width=.778,
          env=[(8.753,.54),(10.91,.1),(12.68,-1.32),(14.82,-3.9),(15.5,-2.98),(16.19,-.64),(18.,.77)],note='Rail hiss remains under the gaze')
    # A few isolated expansion joints match the small jolts in the suspended camera path.
    for i,t in enumerate([2.141,5.46,6.99,11.791,14.333,16.049,17.61]):
        pair=(6.025,6.41,6.16) if i in [0,2,6] else (7.357,7.745,7.48)
        speed=[.962,.91,.958,.896,.846,.95,.943][i]
        paste('joints','joints',t-(pair[2]-pair[0])/speed,pair[0],pair[1],[-21.87,-22.98,-21.49,-23.76,-25.81,-20.96,-22.42][i],
              hp=74,lp=3517,speed=speed,pan=(.249,-.11),attack=.044,release=.051,width=.791,note='Axle pair, carriage impulse at %.3f s'%t)
    paste('cabin','draught',-.114,1.32,13.86,-24.32,speed=.861,hp=230,lp=6104,attack=.126,release=2.43,pan=-.091,note='Ventilation through the upper louvre')
    paste('cabin','draught',11.96,3.4,10.3,-25.2,speed=1.031,hp=207,lp=6410,attack=2.04,release=.55,pan=.03,note='Inside air')
    paste('pressure','windwall',0.,.104,17.99,-17.61,hp=31,lp=441,attack=.12,release=.66,speed=.982,pan=-.016,width=.68,
          env=[(0,-1.),(.58,-3.8),(1.6,-3.1),(2.46,1.1),(3.6,.4),(4.48,-3.4),(5.78,-3.3),(6.69,.61),(7.94,-.41),(9.54,-3.15),(11.1,-1.56),(13.,.43),(14.99,2.05),(16.7,1.56)],note='Air pressure behind the sealed window')
    # Reflections of the running gear return from the brief, very close street canyons.
    for t,sd,speed in [(1.84,.371,1.069),(5.92,2.632,1.034)]:
        paste('return','girder',t,sd,sd+2.52,-21.61,hp=76,lp=2130,pan=(.358,-.423),attack=.417,release=.398,speed=speed,width=.608,note='Shallow exterior reflection as facade occludes the wing')
    paste('pane','glazing',1.913,.12,.963,-27.01,hp=167,lp=5100,pan=.294,speed=1.11,attack=.054,release=.151,note='Rubber channel gives')
    paste('pane','glazing',6.477,2.255,3.221,-28.11,hp=221,lp=5660,pan=.27,speed=1.206,attack=.083,release=.081,note='Frame rubs near the corner')
    paste('pane','glazing',13.855,3.697,4.917,-20.62,hp=202,lp=6400,pan=.373,speed=1.04,attack=.11,release=.193,width=.69,note='Small dry double tick as the head finishes turning')
    paste('bridge','girder',15.727,.113,3.485,-13.42,hp=55,lp=6240,pan=(.21,-.13),speed=1.399,attack=.24,release=.087,note='Through truss, the gaps between braces last just under half a second')
    paste('bridge','girder',15.473,1.854,4.966,-19.98,hp=35,lp=472,pan=(-.112,.26),speed=.843,attack=.476,release=.294,width=.641,note='Long low tail of the steel deck')
    bake()
if __name__=='__main__':edit()
