from PIL import Image
import numpy as np
from scipy import ndimage as nd
masks=list(np.load('masks.npy',allow_pickle=True))
# remove 志 speck
m=masks[2]; lab,n=nd.label(m)
for j in range(1,n+1):
    cy,cx=nd.center_of_mass(m,lab,j)
    if (lab==j).sum()<800 and cy<120 and cx>290: m[lab==j]=False
out=[]
for i,m in enumerate(masks):
    holes=nd.binary_fill_holes(m)&~m
    hl,hn=nd.label(holes)
    for j,s in enumerate(nd.sum(holes,hl,range(1,hn+1)),1):
        if s<200: m[hl==j]=True
    ys,xs=np.where(m); m=m[ys.min():ys.max()+1, xs.min():xs.max()+1]
    # upsample 3x, smooth, antialias
    f=nd.zoom(m.astype(float),3,order=1)
    f=nd.gaussian_filter(f,4.0)
    a=np.clip((f-0.5)*4+0.5,0,1)
    out.append(Image.fromarray((a*255).astype(np.uint8)))
cell=1380; H=1200
fac=[0.80,0.92,1.0,1.0,1.0]
W=cell*5; alpha=Image.new('L',(W,cell),0)
hs=[];glyphs=[]
for i,A in enumerate(out):
    w,h=A.size; sc=min(H/h,(cell-120)/w)*fac[i]
    if i<3: hs.append(h*sc)
    else: sc=800/h
    A2=A.resize((round(w*sc),round(h*sc)),Image.LANCZOS)
    print(i,A2.size)
    glyphs.append(A2)
gap=170; W=sum(g.width for g in glyphs)+gap*4+200; alpha=Image.new('L',(W,cell),0); x=100
for g in glyphs:
    alpha.paste(g,(x,(cell-g.height)//2)); x+=g.width+gap
bb=alpha.getbbox(); alpha=alpha.crop((bb[0]-40,bb[1]-40,bb[2]+40,bb[3]+40))
img=Image.new('RGBA',alpha.size,(20,18,16,255)); img.putalpha(alpha)
big=img.resize((1520,round(1520*img.height/img.width)),Image.LANCZOS); big.save('title.png',optimize=True)
sm=img.resize((round(68*img.width/img.height),68),Image.LANCZOS); sm.save('title-small.png',optimize=True)
print(big.size,sm.size)
bg=Image.new('RGBA',big.size,(248,244,236,255)); bg.alpha_composite(big); bg.convert('RGB').save('prev3.png')
