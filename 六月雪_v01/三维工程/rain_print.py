from finish import *
class Glass(Grade):
    def develop(self,x,meta):
        # Atmospheric scattering through a wet low-contrast optic. Diffusion increases with the ray's path.
        amount=np.clip(self.distance/684.,0.,1.)**1.64
        amount=blur(amount,1.5)[:,:,None]
        p=self.w/1080.
        soft=(blur(x,1.39*p)*.64+blur(x,3.7*p)*.36)
        x=x*(1.-.385*amount)+soft*.385*amount
        x=x*.948+blur(x,9.7*p)*.052
        x=x*np.array([1.,.971,.922],'f')*1.08
        return super().develop(x,meta)
if __name__=='__main__':
    stage=None
    for src in sys.argv[1:]:
        path=WORK/'test'/(src+'.exr')
        raw,z,m,meta=load(path)
        h,w=raw.shape[:2]
        if stage is None or stage.w!=w:
            stage=Atmosphere(w,h,181,'G')
            lens=Glass(w,h)
        lens.distance=z
        screen=single(path,stage,lens)
        dst=path.with_name('Grade'+src+'.png')
        cv2.imencode('.png',(65535*screen[...,::-1]+.5).astype('uint16'))[1].tofile(dst)
        print(dst.name,flush=True)
