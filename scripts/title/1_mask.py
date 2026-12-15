from PIL import Image, ImageOps, ImageFilter
import numpy as np
from scipy import ndimage as nd
im=Image.open('/mnt/user-data/uploads/10ac75e5-35251.jpg').convert('L')
k=642/554
boxes=[(35,355),(380,720),(748,1128),(1152,1562),(1588,1972)]
masks=[]
for i,(a,b) in enumerate(boxes):
    t=im.crop((int(72*k)+8,int(a*k)+10,int(476*k)-8,int(b*k)-14))
    if i==3: t=ImageOps.invert(t)
    t=ImageOps.autocontrast(t,cutoff=1).filter(ImageFilter.MedianFilter(3))
    g=np.asarray(t).astype(float)/255
    g=nd.gaussian_filter(g,1.0)
    m=g>0.55
    m=nd.binary_opening(m,iterations=1)
    if i==1:
        lab,n=nd.label(m); sizes=nd.sum(m,lab,range(1,n+1)); fr=lab==(np.argmax(sizes)+1)
        rows=fr.sum(1); top=np.argmax(rows>0.4*rows.max())
        m[:top-3,:]=False
        # trim spike stub: keep only rows >= top-3
    lab,n=nd.label(m); sizes=nd.sum(m,lab,range(1,n+1)); big=sizes.max()
    keep=np.zeros(n+1,bool)
    for j,sz in enumerate(sizes,1):
        if sz>=max(600,big*0.03): keep[j]=True
    m=keep[lab]
    m=nd.binary_closing(m,iterations=2)
    m=nd.binary_fill_holes(m)&(nd.binary_closing(m,iterations=2)) if False else m
    masks.append(m)
    lab,n=nd.label(m)
    print(i,m.shape,[(int(s), [int(v) for v in nd.center_of_mass(m,lab,j)]) for j,s in enumerate(nd.sum(m,lab,range(1,n+1)),1)])
np.save('masks.npy',np.array(masks,dtype=object),allow_pickle=True)
# preview each with labels
for i,m in enumerate(masks):
    Image.fromarray((~m*255).astype(np.uint8)).save(f'm{i}.png')
