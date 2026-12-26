"""Optical flare and humid-air scatter for the river shot's two moving subpixel sources.
The emitters and their incident light are rendered by Cycles. This carries their
angular footprint into the lens, with the exact animated lamp phase and depth test.
"""
import numpy as np
from math import ceil
FIXTURES=[
 (-1,(-72.31,750.72,195.4),(4.79,7.54,10.32,13.14,15.86,18.63,21.42,23.48)),
 (1,(311.42,831.44,161.4),(12.46,15.21,17.96,20.69,22.36))]
def curve(flashes):
    row=[(-1.,0.)]
    for t in flashes:row.extend([(t-.131,0.),(t,25.2),(t+.38,23.9),(t+.595,.18)])
    return row
def scatter(rgb,z,air,meta):
    tr=np.array(meta['pose'])
    h,w=rgb.shape[:2]
    sec=(meta['f']-1)/24
    for side,pos,times in FIXTURES:
        diff=pos-tr[:3,3]
        x,y,depth=diff@tr[:3,:3]
        if depth>=-1:continue
        t,power=zip(*curve(times))
        intensity=np.interp(sec,t,power)/25.2
        if intensity<.008:continue
        # Physical image height and camera axis. Origin is pixel center.
        g=h*meta['lens']/(-36.*depth)
        a=w*.5+x*g-.5;b=h*.5-y*g-.5
        radius=ceil(55*g)
        x0=max(0,int(a)-radius);x1=min(w,int(a)+radius+1)
        y0=max(0,int(b)-radius);y1=min(h,int(b)+radius+1)
        if x0>=x1 or y0>=y1:continue
        sl=np.s_[y0:y1,x0:x1]
        j,i=np.ogrid[y0:y1,x0:x1]
        r=((i-a)**2+(j-b)**2).astype('f')
        footprint=np.exp(-.5*r/((2.2*g)**2+.376))
        # Cycles Z is the camera-axis depth. The Mist pass measures slant range.
        dist=-depth
        mask=np.clip((z[sl]-(dist-40.))/34.,0.,1.)
        visibility=float(np.sum(footprint*mask*air[sl][...,3])/max(.00001,float(footprint.sum())))
        if visibility<.003:continue
        # Integrate a narrow lens lobe plus a wider low-energy lobe due to moisture.
        def gaussian(m):
            q=(m*g)**2
            return (q/(q+.155))*np.exp(-.5*r/(q+.155))
        profile=(gaussian(2.69)*2.31+gaussian(6.85)*.244+gaussian(17.7)*.0317)
        rgb[sl]+=(intensity*visibility*profile)[...,None]*np.array([1.,.009,.003],'f')
