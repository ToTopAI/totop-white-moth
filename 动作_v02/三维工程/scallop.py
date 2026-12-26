"""Round the compressed right hindwing fan in material space. Units in metres.
Lift the free edge, curve it back at the tip and increase its local pleating.
Use a continuous displacement field to carry all down, scales and veins with the skin."""
import numpy as np
def soften(s):
    o=s.objects['E • hindwing / down & membrane']
    k=o.data.shape_keys.key_blocks[0]
    p=np.empty((len(o.data.vertices),3),'f')
    k.data.foreach_get('co',p.ravel())
    x,y,z=p.T.copy()
    fan=np.exp(-((x-741.)/134.)**2)
    crease=np.exp(-((z-119.)/127.)**2)
    end=np.exp(-((x-822.)/118.)**2)
    vein=z+.103*x+.04*y+3.2*np.cos(.046*x+.028*z)
    fillet=np.exp(-((x-713.)/89.)**2)
    lift=crease*(36.*fan+18.*fillet)
    p[:,2]+=lift
    p[:,1]+=(28.5*crease*fan-31.*end*np.exp(-((z-314.)/171.)**2))
    p[:,1]+=end*(10.2*np.cos(vein*.135)+4.6*np.sin(vein*.237)+1.7*np.sin(.46*vein+.04*x))
    p[:,2]+=4.9*fan*crease*np.cos(x*.188+.024*z)
    o.data.vertices.foreach_set('co',p.ravel())
    k.data.foreach_set('co',p.ravel())
    o.data.update()
def silk(s):
    # The brown eye lies between the creases, on a reinforced panel. Fit a local
    # tangent through the rest skin and retain low-amplitude ribs and the barbs.
    for side,cx,cz in [('W',-254.,593.),('E',382.,516.)]:
        o=s.objects[side+' • forewing / down & membrane']
        basis=o.data.shape_keys.key_blocks[0]
        p=np.empty((len(o.data.vertices),3),'f')
        basis.data.foreach_get('co',p.ravel())
        x,y,z=p.T.copy()
        dx=(x-cx)/151.; dz=(z-cz)/152.
        radius=dx**2+dz**2
        W=np.exp(-.78*radius)
        f=332*295
        X=np.column_stack((np.ones_like(dx),dx,dz,dx**2,dx*dz,dz**2))
        model=np.linalg.lstsq(X[:f]*W[:f,None],y[:f]*W[:f],rcond=1.e-5)[0]
        fitted=X@model
        # Keep texture stationary on the physical wing throughout the stroke.
        g=.896*np.exp(-.53*radius**2)
        p[:,1]+=(fitted-y)*g
        basis.data.foreach_set('co',p.ravel())
        o.data.vertices.foreach_set('co',p.ravel())
        o.data.update()

