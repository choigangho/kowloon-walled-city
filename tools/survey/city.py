"""1987-05 측량도에서 성채 전체의 건물 칸과 골목을 뽑아 data/city.json, city_buildings.csv, docs/city_map.png 을 만든다."""
import csv,json
import numpy as np,cv2
from scipy import ndimage as nd
from PIL import Image,ImageDraw,ImageFont
s=.06352; im=cv2.imread('ref/survey.png',0); x0,x1,y0,y1=int(12/s),int(287/s),int(30/s),int(245/s)
c=im[y0:y1,x0:x1]; ink=(c<128).astype(np.uint8)
ink=cv2.morphologyEx(ink,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
f=.62
# 선이 끊겨 골목과 붙은 두 곳을 손으로 막는다(확대 그림 좌표)
for pl in([(1150+566,610),(1150+628,700)],[(1095,330+1470),(1058,330+1484)]): cv2.polylines(ink,[(np.array(pl)/f).astype(np.int32)],False,1,5)
lab,n=nd.label(ink==0); ar=nd.sum(np.ones_like(lab),lab,range(1,n+1))*s*s
game=lambda X,Y:((X+x0)*s+.995,300-(Y+y0)*s+.019)
# 골목과 길로 확인한 칸의 안쪽 한 점씩(그림을 보고 고름)
A=[(209, 299), (641, 775), (2135, 141), (2315, 3137), (2837, 719), (2680, 914), (2845, 1021), (3018, 1114), (3032, 988), (2910, 829), (3442, 933), (3520, 1037), (3579, 1081), (2955, 953), (863, 1117), (1929, 1064), (2899, 1686), (2724, 1915), (2871, 1943), (3198, 1683), (1508, 1257), (1488, 1445), (1630, 1366), (1510, 2695), (1558, 2571), (1598, 2698), (1275, 2916), (232, 1690), (2002, 1571), (2433, 2260), (2213, 761)]
A+=[(int((1150+x)/f),int(y/f)) for x,y in((535,582),(590,655),(600,672),(575,632))]+[(int(1045/f),int((330+1450)/f))]
al={int(lab[y,x]) for x,y in A if lab[y,x]}
G=lambda x,y:int(lab[int(y),int(x)])
W=lambda p,X,Y:(X+p[0]/1.6,Y+p[1]/1.6)       # 확인 그림 좌표
al|={G(*W(p,1850,700)) for p in((1019,1200),(182,905),(175,680),(690,1240),(850,1760))}   # 학교 바깥 골목 두 줄, 학교 안마당 두 곳
al.discard(G(*W((312,700),2650,600)))      # 9번지와 17A번지 사이의 건물
LOW={G(*W(p,1850,700)) for p in((758,1100),(925,1300),(238,1220),(1109,1690))}-{0}   # 학교(옛 아문·양로원)와 진료소. 항공사진에서 주변보다 푹 꺼진 자리
# 도면을 접은 자국(가로 2, 세로 2)이 가른 칸을 합친다. 골목이 아닌 두 칸이 자국을 따라 길게 맞닿은 경우만
par=list(range(n+1))
def top(k):
    while par[k]!=k: k=par[k]
    return k
for L,at in((lab,1370),(lab,2943),(lab.T,1100),(lab.T,2674)):
    u,v=L[:,at-8],L[:,at+8]; side=lambda w,k:max(1,int((w==k).sum()))
    for p,q in {(int(p),int(q)) for p,q in zip(u,v) if p and q and p!=q}:
        t=int(((u==p)&(v==q)).sum())
        if p not in al and q not in al and t>12 and t>.6*min(side(u,p),side(v,q)): par[top(q)]=top(p); print('합침',p,q,round(t*s,1),'m')
lab=np.array([top(k) for k in range(n+1)])[lab]; ar=nd.sum(np.ones_like(lab),lab,range(1,n+1))*s*s
al={top(k) for k in al}; LOW={top(k) for k in LOW}
# 길 이름 글자가 벽 선에 붙어 골목이 끊긴 네 곳: 두 벽 선의 가운데를 따라 골목 폭만큼 연다(자리와 폭은 도면에서 읽음)
def gap(cx,cy,pts): X,Y=(cx-.995)/s-x0,(300.019-cy)/s-y0; return [(X+(u-320)/2,Y+(v-320)/2) for u,v in pts]
strips=[(gap(191,221,[(270,60),(600,560)]),2.1),(gap(229,214,[(262,230),(485,525),(600,678)]),1.7),(gap(189,148,[(140,100),(255,410),(335,640)]),1.7),([W(p,1950,0) for p in((800,985),(1060,1330))],1.6)]
road=G(1500,300) if G(1500,300) in al else next(iter(al)); m=np.zeros(lab.shape,np.uint8)
for q,w in strips: cv2.polylines(m,[np.array(q).astype(np.int32)],False,1,int(w/s))
lab[m>0]=road
mk=nd.binary_dilation(lab>0,iterations=1); big=np.zeros(n+1,bool); big[1:]=ar>2; ok=big[lab]
near=nd.distance_transform_edt(~ok,return_indices=True)[1]; full=lab[near[0],near[1]]
C=np.array([(95,812),(430,745),(650,630),(890,455),(1100,262),(1180,215),(1230,185),(1310,225),(1410,310),(1480,395),(1520,500),(1610,640),(1715,740),(1810,955),(1735,1005),(1360,1175),(1130,1285),(920,1415),(530,1565),(485,1520),(430,1425),(300,1235),(105,970)])*4722/1932
C=(C-[x0,y0]).astype(np.float32)
rows=[]; cnt={}
for k in range(1,n+1):
    if ar[k-1]<=2 or k in al: continue
    ys,xs=np.nonzero(full==k)
    if not cv2.pointPolygonTest(C,(float(xs.mean()),float(ys.mean())),False)>0: continue
    m=np.zeros((np.ptp(ys)+3,np.ptp(xs)+3),np.uint8); m[ys-ys.min()+1,xs-xs.min()+1]=1; raw=m; m=nd.binary_fill_holes(m).astype(np.uint8); holes=[]
    hl,hn=nd.label((m>0)&(raw==0))
    for h in range(1,hn+1):      # 안마당은 구멍으로 남기고 글자 자국 같은 구멍은 메운다
        hy,hx=np.nonzero(hl==h); ids=np.unique(lab[hy+ys.min()-1,hx+xs.min()-1])
        if any(int(v) in al for v in ids): holes.append([[round(float(v),2) for v in game(*(t+[xs.min()-1,ys.min()-1]))] for t in cv2.approxPolyDP(max(cv2.findContours((hl==h).astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea),.25/s,True)[:,0]]); m[hl==h]=0
    q=max(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); q=cv2.approxPolyDP(q,.25/s,True)[:,0]+[xs.min()-1,ys.min()-1]
    if len(q)<3: continue
    a=m.sum()*s*s; gx,gy=game(xs.mean(),ys.mean()); rows.append([k,a,gx,gy,[[round(float(v),2) for v in game(*t)] for t in q],holes])
rows.sort(key=lambda r:(-int(r[3]//30),int(r[2]//30),-r[3])); out=[]
for k,a,gx,gy,poly,holes in rows:
    cell='ABCDEFGHIJ'[int(gx//30)]+str(int(gy//30)+1); cnt[cell]=cnt.get(cell,0)+1
    lo,hi=(10,13) if a>=60 else (8,12) if a>=30 else (6,10)
    if k in LOW: lo,hi=1,3
    out.append({'id':f'{cell}-{cnt[cell]:02d}','area':round(float(a),1),'x':round(float(gx),1),'y':round(float(gy),1),'floors':[lo,hi],'poly':poly,'holes':holes})
D='../../'; json.dump({'crs':'EPSG:2326','origin':[837500,821300],'buildings':out},open(D+'data/city.json','w'))
with open(D+'data/city_buildings.csv','w',newline='',encoding='utf-8-sig') as h:
    w=csv.writer(h); w.writerow(['id','면적_m2','중심_x','중심_y','층수_하한','층수_상한','윤곽_근거','층수_근거']); [w.writerow([b['id'],b['area'],b['x'],b['y'],*b['floors'],'확인: 1987-05 측량도','추정: 면적으로 나눈 임시값']) for b in out]
print('낮은 칸',[(k,round(float(ar[k-1]))) for k in LOW]); print('칸',len(out),'면적',round(sum(b['area'] for b in out)),'골목 라벨',len(al))
Z=9; P=lambda x,y:((x-10)*Z+30,(262-y)*Z+130); I=Image.new('RGB',(2540,2130),'#f6f3ec'); d=ImageDraw.Draw(I); F=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',n)
rng=['#b9c3cc','#d0d7dc','#e6e9ea']
for b in out:
    q=[P(*p) for p in b['poly']]; d.polygon(q,fill={10:rng[0],8:rng[1],6:rng[2],1:'#fdfdf8'}[b['floors'][0]]); d.line(q+[q[0]],fill='#3b444b',width=2)
    for h in b['holes']:
        q=[P(*p) for p in h]; d.polygon(q,fill='#f6f3ec'); d.line(q+[q[0]],fill='#3b444b',width=2)
a,b=P(60,180),P(120,120); d.rectangle([*a,*b],outline='#d11f2f',width=6)
d.text((30,22),'구룡성채 전체 (1987년 5월 측량도에서 뽑은 건물 윤곽)',fill='#1d2328',font=F(52)); d.text((30,2010),f'건물 칸 {len(out)}개. 빨간 네모는 계단과 통로까지 만든 구역. 색이 진할수록 높게 추정한 건물',fill='#333',font=F(36)); d.text((30,2065),'출처: Lands Department, HKSAR Government, via DATA.GOV.HK',fill='#666',font=F(28))
I.save(D+'docs/city_map.png')
