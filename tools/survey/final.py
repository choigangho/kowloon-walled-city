exec(open('build.py').read())
from links import *; from PIL import Image,ImageDraw,ImageFont; import os
inv=lambda P: g(np.c_[np.array(P,float)[:,0]/4+90,np.array(P,float)[:,1]/4+150])
g=R(src,dst,kernel='thin_plate_spline',smoothing=2.0)
sd=inv(st); near=[]
for i,(x,y) in enumerate(sd):
    k=int(full[int(y),int(x)]) if 0<=int(y)<H and 0<=int(x)<W else 0
    if k not in ids:   # 골목 위에 찍히면 가장 가까운 구역 안 건물
        dd={q:-cv2.pointPolygonTest(polys[q][0].astype(np.int32),(float(x),float(y)),True)*s for q in ids}; k=min(dd,key=dd.get); near.append((i,ids[k],round(dd[k],1)))
    st[i]=(st[i],ids[k])
st[19]=(st[19][0],'구역밖(16-17·22)'); st[2]=(st[2][0],'B22')
ln['L1']+=ln.pop('L2')  # 두 선이 한 점에서 만남
print('가까운 건물로 옮긴 점',near); print([(i,a,b) for i,(a,b) in enumerate(st)])
L={}
for k,v in ln.items():
    pts=[p for q in v for p in q]; L[k]=[i for i,(p,b) in enumerate(st) if p in pts]
L={f'L{i+1}':v for i,v in enumerate(L.values())}
print(L)
D='../..'; os.makedirs(D+'/data',exist_ok=True); os.makedirs(D+'/docs',exist_ok=True)
def wr(n,h,rs):
    with open(f'{D}/data/{n}','w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f); w.writerow(h); w.writerows(rs)
wr('buildings.csv',['id','번지(측량도)','면적_m2','중심_x','중심_y','층수_하한','층수_상한','윤곽_근거','층수_근거'],[[ids[r[0]],*r[1:],'확인: 1987-05 측량도에서 측정','추정: 최대 14층 기록과 1989 항공사진의 지붕 높이, 면적으로 나눈 범위'] for r in rows])
wr('alleys.csv',['id','설명','덮임','길이_m','폭_중앙값_m','폭_하위10%_m','폭_상위10%_m','시작_x','시작_y','끝_x','끝_y','근거'],[[*q,'확인: 1987-05 측량도에서 측정(오차 약 ±0.3m)' if q[2]!='덮임' else '폭 확인, 위가 덮인 것은 측량도의 점선·X 표시로 판단'] for q in seg])
lk=[]
for k,v in L.items():
    bs=sorted({st[i][1] for i in v}); lk.append([k,' '.join(bs),len(v),'추정: 1980년대 골목 지도 전시물의 빨간 선. 범례가 없어 위층 통로로 해석했고 몇 층인지는 모름'])
wr('links.csv',['id','이어지는_건물','계단_점_수','근거'],lk)
json.dump({'crs':'EPSG:2326','origin':[837500,821300],'zone':[60,120,120,180],'buildings':[{'id':ids[r[0]],'no':r[1],'floors':[r[5],r[6]],'poly':polys[r[0]][1]} for r in rows]},open(D+'/data/zone.json','w'),ensure_ascii=False,indent=1,default=float)
# 구역 밖 이웃 건물(배경용)
ctx=[]
for k in bl:
    if k in ids: continue
    m=nd.binary_fill_holes(full==k); cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); q=cv2.approxPolyDP(max(cs,key=cv2.contourArea),.3/s,True)[:,0]
    if len(q)>2: ctx.append([[round(float(v),2) for v in game(*t)] for t in q])
json.dump(ctx,open(D+'/data/context.json','w'))
json.dump({ids_i:[round(float(v),2) for v in game(*sd[i])] for i,ids_i in [(i,f'{i}:{b}') for i,(p,b) in enumerate(st)]},open(D+'/data/stair_dots.json','w'),ensure_ascii=False)
# 지도
Z=22; ox,oy=54,186; P=lambda x,y:((x-ox)*Z+40,(oy-y)*Z+150); im=Image.new('RGB',(int(72*Z)+80,int(72*Z)+330),'#f6f3ec'); dr=ImageDraw.Draw(im)
FP='/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'; F=lambda n:ImageFont.truetype(FP,n)
for r in rows:
    q=[P(*p) for p in polys[r[0]][1]]; col={10:'#b9c3cc',8:'#d0d7dc',6:'#e6e9ea'}[r[5]]
    dr.polygon(q,fill=col); dr.line(q+[q[0]],fill='#3b444b',width=3)
for q in seg:
    pl=[p for p in S if p[0]==q[0]][0][2]; pts=[P(*game(*p)) for p in pl]
    dr.line(pts,fill='#c98a00' if q[2]=='열림' else '#7a3fb0',width=5)
used=set()
for k,v in L.items():
    pts=[P(*game(*sd[i])) for i in v]; left=list(range(1,len(pts))); con=[0]
    while left:
        a,b=min(((a,b) for a in con for b in left),key=lambda t:np.hypot(*np.subtract(pts[t[0]],pts[t[1]]))); con.append(b); left.remove(b)
        A_,B_=np.array(pts[a]),np.array(pts[b]); n=int(np.hypot(*(B_-A_))//14)
        for j in range(0,n,2): dr.line([tuple(A_+(B_-A_)*j/n),tuple(A_+(B_-A_)*min(j+1,n)/n)],fill='#d11f2f',width=5)
for x,y in sd:
    X,Y=P(*game(x,y)); dr.ellipse([X-9,Y-9,X+9,Y+9],fill='#d11f2f')
for r in rows:
    X,Y=P(*game(*np.array(nd.center_of_mass(full==r[0]))[::-1])); dr.text((X,Y),ids[r[0]],fill='#1d2328',font=F(24),anchor='mm',stroke_width=3,stroke_fill='#ffffff')
for q in seg:
    pl=[p for p in S if p[0]==q[0]][0][2]; m=pl[len(pl)//2] if len(pl)==3 else pl.mean(0); X,Y=P(*game(*m))
    dr.text((X,Y),f'{q[4]:.1f}',fill='#5a3a00' if q[2]=='열림' else '#4b1f78',font=F(23),anchor='mm',stroke_width=4,stroke_fill='#fff6d6')
a,b=P(60,180),P(120,120); dr.rectangle([*a,*b],outline='#1769aa',width=4)
dr.text((40,24),'구룡성채 핵심 구역 (C5~D6, 60×60m, 1987년 5월)',fill='#1d2328',font=F(44)); dr.text((40,90),'위쪽이 북쪽. 숫자는 골목 폭(m), B번호는 건물',fill='#444',font=F(28))
y=int(72*Z)+175; X=40
for c1,t in(('#c98a00','골목'),('#7a3fb0','위가 덮인 통로'),('#d11f2f','위층 연결·계단 (추정)'),('#1769aa','구역 경계')):
    dr.rectangle([X,y+8,X+44,y+20],fill=c1); dr.text((X+56,y),t,fill='#222',font=F(28)); X+=100+int(dr.textlength(t,font=F(28)))
dr.text((40,y+50),'건물 색이 진할수록 높게 추정한 건물 (6~10층, 8~12층, 10~13층)',fill='#222',font=F(28))
dr.text((40,y+96),'윤곽·폭 출처: Lands Department, HKSAR Government, via DATA.GOV.HK',fill='#666',font=F(24))
im.save(D+'/docs/zone_map.png'); print(im.size,len(seg),len(lk))
