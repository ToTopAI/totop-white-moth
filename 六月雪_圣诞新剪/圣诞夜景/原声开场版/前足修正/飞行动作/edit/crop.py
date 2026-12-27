"""Use the original camera to bound the old & changed silhouette plus defocus
and motion blur. Render a full-resolution overscan margin."""
from kinetics import *
def crop(taglist):
    takes=[np.load(W/f'take-{t}.npz') for t in taglist]
    boxes={}
    for f in range(303,442):
        i=index(f)
        hull=[]
        for j in [f-1,f,f+1]:
            u=index(j);P=V['P'][j-285]
            for group in [T,*takes]:
                hull.extend(pr(group['E'][u],P))
                if f<331:hull.extend(pr(group['R1'][u],P))
        a=np.array(hull)
        x0,y0=(np.floor((a.min(axis=0)-[138,149])/8)*8).astype(int)
        x2,y2=(np.ceil((a.max(axis=0)+[148,168])/8)*8).astype(int)
        boxes[f]=[int(max(0,x0)),int(max(0,y0)),int(min(1080,x2)),int(max(136,min(1920,y2)))]
    (W/'border.json').write_text(json.dumps(boxes,indent=1),encoding='utf8')
    print([boxes[f] for f in [303,320,351,385,402,415,430,439]])
if __name__=='__main__':crop(sys.argv[1:] or ['lift','close'])

