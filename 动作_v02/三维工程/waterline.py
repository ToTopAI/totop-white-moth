"""Sample the rendered sea surface under the two hull panels.
Project five hull stations per side into the evaluated water grid. A positive
freeboard and a negative keel-to-water clearance must persist through the gust."""
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from contact_test import *
from wash import arrival
def check(ver):
    title=NAMES['C']+ver
    bpy.ops.wm.open_mainfile(filepath=str(HERE/(title+'.blend')),load_ui=False)
    s=bpy.context.scene
    for ob in s.objects:
        if ob.type=='CURVES':
            for mod in ob.modifiers:mod.show_viewport=False
    ocean=s.objects['Water / Gerstner surface']
    hull=next(o for o in s.objects if o.name.startswith('Passenger ferry'))
    hulls=[o for o in hull.children if o.name.startswith('Hull / ')]
    assert len(hulls)==2
    h=hulls[0]
    coords=[pts(o).reshape((83,8,3))[15:70:12] for o in hulls]
    samples=[]
    d=np.sort(np.r_[np.geomspace(2.41,1235.,363),np.linspace(259.,326.,62)])
    for f in range(1,577):
        s.frame_set(f)
        dg=bpy.context.evaluated_depsgraph_get()
        wave=pts(ocean.evaluated_get(dg)).reshape(425,466,3).astype('d')
        ship=np.concatenate([world(o,c)for o,c in zip(hulls,coords)])
        xy=ship[:,3,:2]
        def lerp(z):
            xi=(z[:,0]+26.)/(z[:,1]+1216.)
            u=(xi+1.16)*465./2.32
            v=np.interp(z[:,1]+1216.,d,np.arange(425))
            i=u.astype(int);j=v.astype(int)
            a=(v-j)[:,None];b=(u-i)[:,None]
            return ((1-a)*wave[j,i]+a*wave[j+1,i])*(1-b)+((1-a)*wave[j,i+1]+a*wave[j+1,i+1])*b
        x=xy.copy()
        for it in range(3):x+=xy-lerp(x)[:,:2]
        q=lerp(x)
        bound=np.max(np.abs(q[:,:2]-xy))
        bottom=np.min(q[:,2]-ship[:,0,2])
        top=np.min(ship[:,-1,2]-q[:,2])
        p=A(hull.matrix_world.translation)
        samples.append([f,*p.tolist(),*np.rad2deg(A(hull.rotation_euler)).tolist(),bottom,top,bound])
        if f%144==0:stamp('River frame',f)
    col=A(samples)
    report={'measurement':'Actual hull and evaluated water. Five stations each side, depth at the projected waterline of the hull. Yaw, pitch and roll in degrees.',
        'frames':len(col),'minimum_draught_m':round(float(np.min(col[:,7])),4),'minimum_freeboard_m':round(float(np.min(col[:,8])),4),
        'max_river_grid_error_m':round(float(np.max(col[:,9])),5),'roll_degrees':[round(float(x),3)for x in [np.min(col[:,4]),np.max(col[:,4])]],
        'crossing_distance_m':round(float(col[-1,1]-col[0,1]),3),'wave_onset_hull_s':round(float(arrival(-20.,-921.)),3),
        'wave_onset_bank_s':round(float(arrival(-26.,-1216.)),3)}
    stamp(report)
    (HERE.parent/'制作记录'/(title+'_吃水检查.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    assert report['minimum_draught_m']>0. and report['minimum_freeboard_m']>0.
if __name__=='__main__':
    check('' if sys.argv[-1]=='MASTER' else sys.argv[-1])
