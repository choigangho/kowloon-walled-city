import numpy as np, cv2, json, csv
from scipy import ndimage as nd
exec(open('warp.py').read().split("H=W=1227")[0])
s=.06352; lab=np.load('work/lab.npy'); H,W=lab.shape; ALLEY=[1,6,90,34,206,217]
base=cv2.imread('ref/survey.png',0); x0=int((837552-837500.995)/s); y0=int((821600.019-821490)/s); c=base[y0:y0+H,x0:x0+W]
def game(X,Y): return X*s+x0*s+.995, 300-(Y*s+y0*s)+.019   # 게임 x=E-837500, y=N-821300
sz=nd.sum(np.ones_like(lab),lab,range(1,lab.max()+1))*s*s
bl=[i+1 for i,a in enumerate(sz) if a>2 and i+1 not in ALLEY]
# 접힌 자국으로 갈라진 칸 합치기
for a,b in((102,105),(113,116),(91,95)): lab[lab==b]=a; bl.remove(b)
name={82:'32',81:'3',74:'2',70:'1-2',60:'1',78:'29',75:'22',93:'6',91:'5 (Shr)',84:'(번지 없음)',103:'14 서',104:'14 동',100:'7-11',118:'12',124:'11',134:'10',129:'7',138:'9',144:'(번지 없음)',143:'6',119:'15',114:'16',107:'27A-27B',136:'9',127:'17',133:'27',137:'22-25A',102:'3·18·20',113:'1',110:'2',121:'6-8 / 18-19A',147:'3',126:'4-6',157:'19',152:'20',151:'21',163:'2-4',155:'25B',180:'6',189:'6A',190:'21-23',198:'5-6',173:'4',191:'12',195:'13',181:'1-3',174:'14',169:'12A',200:'14-15',199:'17-19',210:'58',108:'15',51:'1',208:'48',167:'1-4',83:'16-17·22'}
# 20번과 1번이 스캔 틈으로 붙은 것 떼기
yy,xx=np.nonzero(lab==51); q=(xs_:=xx*1.55<1392)&(yy*1.55<290); nk=lab.max()+1; lab[yy[q],xx[q]]=nk; bl.append(nk); name[nk]='20'
# 획의 가운데까지 넓힌 건물 영역
mk=np.isin(lab,bl+ALLEY); idx=nd.distance_transform_edt(~mk,return_indices=True)[1]; full=lab[idx[0],idx[1]]
gx0,gx1,gy0,gy1=60,120,120,180
YY,XX=np.mgrid[0:H,0:W]; GX,GY=game(XX,YY); inz=(GX>=gx0)&(GX<gx1)&(GY>=gy0)&(GY<gy1)
rows=[];polys={}
for k in bl:
    m=nd.binary_fill_holes(full==k); a=m.sum()*s*s; f=(m&inz).sum()*s*s/a
    if f<.5: continue
    cs,_=cv2.findContours(m.astype(np.uint8),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE); q=max(cs,key=cv2.contourArea)
    q=cv2.approxPolyDP(q,.3/s,True)[:,0]; p=[[round(float(v),2) for v in game(*t)] for t in q]
    cx,cy=game(q[:,0].mean(),q[:,1].mean()); polys[k]=(q,p)
    lo,hi=(10,13) if a>=60 else (8,12) if a>=30 else (6,10)
    rows.append([k,name.get(k,'?'),round(a,1),round(cx,1),round(cy,1),lo,hi])
rows.sort(key=lambda r:(-r[4],r[3])); ids={r[0]:f'B{i+1:02d}' for i,r in enumerate(rows)}
print(len(rows)); [print(ids[r[0]],r) for r in rows]
d=lambda *p:np.array(p,float)/1.55
S=[('S01','남북 큰 골목 북쪽 (大井街)',d((1035,650),(1120,850)),'열림'),('S02','남북 큰 골목 가운데 (大井街)',d((1140,1040),(1175,1200),(1180,1400)),'열림'),('S03','남북 큰 골목 남쪽 (大井街)',d((1190,1480),(1225,1590),(1325,1690)),'열림'),
('S04','가운데 남북 골목 북쪽',d((665,900),(735,1060)),'열림'),('S05','가운데 남북 골목 중간',d((770,1160),(825,1300)),'열림'),('S06','가운데 남북 골목 남쪽',d((840,1370),(885,1480)),'열림'),
('S07','7-11 남쪽 골목',d((725,775),(1010,670)),'열림'),('S08','15-27A 남쪽 골목',d((725,1005),(1090,875)),'열림'),('S09','6-9 남쪽 골목',d((540,1240),(740,1150)),'열림'),
('S10','22-25A 남쪽 골목',d((850,1330),(1140,1220)),'열림'),('S11','19-21 남쪽 골목',d((475,1475),(810,1335)),'열림'),('S12','2-4 남쪽 골목',d((900,1510),(1150,1430)),'열림'),
('S13','7-11 북쪽 통로',d((545,595),(890,455)),'덮임'),('S14','7-11 동쪽 통로',d((950,480),(995,625)),'덮임'),('S15','6A 남쪽 통로',d((530,1635),(735,1565)),'덮임'),('S16','4번 동쪽 통로',d((372,1300),(430,1460)),'덮임'),
('S17','4-6 남쪽 골목',d((140,1195),(320,1130)),'열림'),('S18','4-6 동쪽 골목',d((325,920),(345,985)),'열림'),('S19','3번 남쪽 골목 (서쪽에 계단)',d((215,1355),(335,1305)),'열림'),
('S20','12번 동쪽 골목',d((445,1500),(500,1625)),'열림'),('S21','32와 3 사이 틈',d((425,350),(495,545)),'열림'),('S22','18번 동쪽 골목',d((1375,600),(1455,800)),'열림'),('S23','6-8 북쪽 골목',d((1300,895),(1440,855)),'열림')]
al=np.isin(lab,ALLEY); isb=np.isin(lab,bl); seg=[]
def shoot(p,n):
    i=0; lastw=0
    while i<90:
        x,y=p+n*i
        if not(0<=int(x)<W and 0<=int(y)<H): return None
        if isb[int(y),int(x)]:
            j=i   # 뒤로 돌아가 획 두께
            while j>0 and c[int((p+n*j)[1]),int((p+n*j)[0])]<128 or (j>0 and j==i): j-=1
            return (i+j)/2
        i+=.5 if False else 1
    return None
for sid,nm,pl,kind in S:
    ws=[]; L=0
    for a,b in zip(pl[:-1],pl[1:]):
        t=(b-a); l=np.linalg.norm(t); L+=l; t/=l; n=np.array([-t[1],t[0]])
        for u in np.arange(0,l,2):
            r=[shoot(a+t*u,n),shoot(a+t*u,-n)]
            if None not in r: ws.append(sum(r)*s)
    ws=np.array(ws); st=game(*pl[0]); en=game(*pl[-1])
    seg.append([sid,nm,kind,round(L*s,1),round(float(np.median(ws)),1),round(float(np.percentile(ws,10)),1),round(float(np.percentile(ws,90)),1),*[round(float(v),1) for v in(*st,*en)]]); print(seg[-1])
