import numpy as np, cv2, json
from scipy import ndimage as nd
im=cv2.imread('ref/survey.png',0); s=0.06352; E0,N0=837500.995-0.0,821600.019
def px(E,N): return int((E-E0)/s),int((N0-N)/s)
x0,y1=px(837552,821412); x1,y0=px(837630,821490)   # C-D x 5-6, 여유 8~10m
c=im[y0:y1,x0:x1]; ink=(c<128).astype(np.uint8)
print(c.shape, np.unique(im)[:5])
closed=cv2.morphologyEx(ink,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
lab,n=nd.label(closed==0)
sz=nd.sum(np.ones_like(lab),lab,range(1,n+1))*s*s
keep=[i+1 for i in range(n) if sz[i]>2.0]
rng=np.random.default_rng(2); vis=cv2.cvtColor(c,cv2.COLOR_GRAY2BGR)
for k in keep:
    m=lab==k; col=rng.integers(90,255,3); vis[m]=(vis[m]*.35+col*.65).astype(np.uint8)
big=cv2.resize(vis,None,fx=1.55,fy=1.55,interpolation=cv2.INTER_AREA)
for k in keep:
    m=nd.distance_transform_edt(lab==k); y,x=np.unravel_index(m.argmax(),m.shape)
    cv2.putText(big,str(k),(int(x*1.55)-12,int(y*1.55)+8),0,.75,(0,0,255),2)
# 60 m 경계
for E in(837560,837590,837620):
    X=int((px(E,821450)[0]-x0)*1.55); cv2.line(big,(X,0),(X,9999),(255,0,0),1)
for N in(821420,821450,821480):
    Y=int((px(837590,N)[1]-y0)*1.55); cv2.line(big,(0,Y),(9999,Y),(255,0,0),1)
cv2.imwrite('work/seg.png',big); np.save('work/lab.npy',lab); print({k:round(sz[k-1],1) for k in keep})
cv2.imwrite('work/raw.png',cv2.resize(c,None,fx=1.55,fy=1.55,interpolation=cv2.INTER_AREA))
