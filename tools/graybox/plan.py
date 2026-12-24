"""data/zone.json 과 data/city.json 으로 회색 상자 모형을 만든다. 층수, 계단 자리, 연결 층은 모두 추정이다.
높이는 해발(m)이다. 땅은 1961년 표고점을 이어 만들고, 구역 건물의 바닥은 층 높이 간격의 같은 눈금(Z0+층*H)에 맞춘다.
결과: game/data/{walls,slabs,stairs,bridges,context,collide}.bin (삼각형 float32. inside와 collide는 zlib으로 압축해 .z로 둔다), route.json(검사용 길)"""
import glob,json,math,heapq,os,sys,time,zlib
from multiprocessing import get_context
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point,box
from shapely.geometry.base import BaseGeometry
from shapely import affinity
H=2.7; T=.2; SL,SW,LA,LB=3.0,1.7,.75,.7      # 층 높이, 바닥 두께, 계단실 길이·폭, 층계참
from zone import buildings,city,dropped,special
sys.path.append('tools/roof'); from cross import crossings,gate,ladders
def sturdy(name):      # 거의 겹치는 변이 많아 도형 계산이 드물게 실패한다. 그때만 0.1mm 격자에 맞춰 다시 계산한다
    plain=getattr(BaseGeometry,name); exact=getattr(shapely,name)
    def run(a,b,**kw):
        try: return plain(a,b,**kw)
        except shapely.errors.GEOSException: return exact(a.buffer(0) if a.area else a,b.buffer(0) if b.area else b,grid_size=1e-4)
    setattr(BaseGeometry,name,run)
for name in('difference','intersection'): sturdy(name)
def unary_union(gs):
    gs=list(getattr(gs,'geoms',gs))
    try: return shapely.unary_union(gs)
    except shapely.errors.GEOSException: return shapely.unary_union([g.buffer(0) if g.area else g for g in gs],grid_size=1e-4)
from shaft import fit
P={b['id']:Polygon(b['poly']).buffer(0) for b in buildings()}
DOT={k.split(':')[1]:v for k,v in json.load(open('data/stair_dots.json')).items() if k.split(':')[1] in P}
MORE=json.load(open('data/promote.json'))['건물']; DOT|={r['id']:r['계단'] for r in MORE if '계단' in r}
WIDE={r['id']:r.get('폭',SW) for r in MORE}|{'B73':1.35}; wide=lambda k:WIDE.get(k,SW)      # 계단실 폭. 좁은 건물은 한쪽 약 0.6m(TU Delft 2024 그림 7)
AUTO={r['id'] for r in MORE if r.get('자동')}
SHARE={r['id']:r['함께'] for r in MORE if '함께' in r}      # 계단실이 들어가지 않아 옆 건물 계단을 같이 쓰는 건물
DOT['B24']=DOT.pop('B22')   # B22는 계단실이 안 들어가서 같은 건물(益興二期)로 보이는 B24에 둔다
# 자세히 만들지 않은 나머지 성채 건물(data/city.json). 구역 건물과 겹치는 부분은 뺀다
CITY=city(); _zone=unary_union(list(P.values())); _near=_zone.buffer(.15,join_style='mitre'); CTX=[]; CI=[]
for i,b in enumerate(CITY):
    q=Polygon(b['poly'],b['holes']).buffer(0)
    if q.intersection(_zone).area>.5*q.area: continue
    q=q.difference(_near) if q.intersects(_near) else q
    for g in getattr(q,'geoms',[q]):
        if g.geom_type=='Polygon' and g.area>1.5 and b['id'] not in dropped(): CTX.append(g); CI.append((i,b))
import csv
from ground import gr,g1     # 땅의 해발
CAP=45.7; mix=lambda i:(0,1,1,2,2,3,4)[i*37%101%7]      # 고도 제한(150피트)과 거기서 몇 층 모자란지. 바깥쪽 건물에서 잰 흩어짐을 본뜬 추정
LINK=[('L1',3,['B40','B25','B24','B15']),('L2',4,['B06','B05','B09','B11']),('L3',5,['B27','B28','B35']),('L4',4,['B08','B12']),('L5',3,['B13','B31','B53']),('L6',5,['B07','B10']),('L7',4,['B49','B50']),('L8',5,['B49','B50']),('L9',4,['B51','B52']),('L10',4,['B65','B66'])]
PH={r['id']:int(r['층수']) for r in csv.DictReader(open('data/photo_heights.csv',encoding='utf-8-sig'))}
HM={r['id']:float(r['땅에서_지붕_m']) for r in csv.DictReader(open('data/ortho_heights.csv',encoding='utf-8-sig'))}|{k:v*H for k,v in PH.items()}     # 땅에서 옥상까지(m). 1982년 정사사진 두 장으로 잰 값보다 1989년 사진에서 센 층수를 먼저 쓴다. 층 높이가 달라도 겉에서 보이는 높이가 맞도록 m로 맞춘다
def top_of(i,b,q):     # 옥상 해발: 사진에서 잰 높이가 있으면 그것, 낮은 건물은 정한 층수, 나머지는 고도 제한 아래로 추정
    g=g1(q.centroid.coords[0])
    if '높이' in b: return g+b['높이']
    if b['id'] in HM: return min(g+HM[b['id']],CAP+2*H)
    if b['floors'][1]<=3: return g+(1+i%3)*H
    return g+max(4,int((CAP-g)/H)-mix(i)-(q.area<18))*H
SITE,YARD=special()     # 옛 관아와 학교 터는 tools/yamen 이 따로 만든다. 길 찾기에서는 막힌 곳으로 둔다
CT=[top_of(i,b,q) for (i,b),q in zip(CI,CTX)]
allb=unary_union(list(P.values())+CTX+[YARD.buffer(.15,join_style='mitre')])
def fork(f,keys):      # 건물끼리는 서로 영향을 주지 않으므로 나눠 계산한다
    global WORK; WORK=f
    with get_context('fork').Pool(4) as pool: return pool.map(call,keys,chunksize=4)
def call(k): return WORK(k)
DEEP={r['id'] for r in MORE if r.get('깊게')}
def street(k): return P[k].exterior.difference(unary_union([p for h,p in P.items() if h!=k and p.distance(P[k])<.6]+[q for q in CTX if q.distance(P[k])<.6]).buffer(.5))
SH={}
for k,b in zip(DOT,fork(lambda k:fit(P[k],DOT[k],wide(k),k in AUTO,street(k) if k in DEEP else None),list(DOT))):
    if b is None: print('계단실 못 넣음',k); continue
    SH[k]=b
PIN={'B416':(-32.921,262.8,141.8),'B73':(-53.0507,167.9,228.33),'B309':(218.105,246.7,196.72),'B395':(18.012,183.2,146.57)}      # 층계참에서 남는 방으로 문을 낼 수 있게 자리를 조금 옮긴 계단(추정). 방향, 가운데 x, y
for k,(a,x,y) in PIN.items(): SH[k]=(0.,a,x,y,np.array([x-math.cos(math.radians(a))*(SL/2+.55),y-math.sin(math.radians(a))*(SL/2+.55)]))
def loc(k,u,v):   # 계단실 안 좌표(u: 앞→뒤 0..SL, v: 왼쪽 음수)
    _,a,x,y,_s=SH[k]; r=math.radians(a); u-=SL/2; return (x+u*math.cos(r)-v*math.sin(r),y+u*math.sin(r)+v*math.cos(r))
quad=lambda k,u0,u1,v0,v1:Polygon([loc(k,u0,v0),loc(k,u1,v0),loc(k,u1,v1),loc(k,u0,v1)])
SR={k:quad(k,0,SL,-wide(k)/2,wide(k)/2) for k in SH}
LD={k:quad(k,-1.12,.05,-wide(k)/2,wide(k)/2).intersection(P[k].buffer(-.12,join_style='mitre')).union(Point(SH[k][4]).buffer(.5,4)) if not P[k].buffer(-.12).contains(quad(k,-1.12,.05,-wide(k)/2,wide(k)/2)) else quad(k,-1.12,.05,-wide(k)/2,wide(k)/2) for k in SH}   # 층마다 문이 모이는 층계참
# 길 찾기 격자
G=.25; X0,Y0=14.,58.; n=int(268/G); gx=X0+(np.arange(n)+.5)*G; gy=Y0+(np.arange(n)+.5)*G; XX,YY=np.meshgrid(gx,gy)
pts=shapely.points(XX,YY); inner=unary_union([p.buffer(-.75) for p in P.values()]); wall=unary_union(list(P.values()))
shapely.prepare(inner); shapely.prepare(wall); inn=shapely.contains(inner,pts); inw=shapely.contains(wall,pts); 
def near(gs,r):     # 도형에서 r 안쪽인 칸
    u=unary_union(list(gs)).buffer(r); shapely.prepare(u); return shapely.contains(u,pts)
clear=~near([allb],.5); sh_obs=near(SR.values(),.5); ctx=near(CTX,.6)
def placed():          # data/places 에 손으로 놓은 물건 가운데 몸이 부딪히는 것. 추정으로 놓은 계단의 입구가 비켜 간다
    size={}
    for f in sorted(glob.glob('data/props*.csv')):
        for r in csv.DictReader(open(f,encoding='utf-8-sig')):
            if r.get('부딪힘')=='예': size.setdefault(r['이름'],float(r['폭_m']))
    size|={'crate':.85,'planks':1.1}
    return [Point(float(r['x']),float(r['y'])).buffer(size[r['소품']]/2+.55) for f in sorted(glob.glob('data/places/*.csv')) for r in csv.DictReader(open(f,encoding='utf-8-sig')) if r['소품'] in size]+[Polygon(p).buffer(.4) for n in('막는_곳','비울_곳') for p in json.load(open('data/shrine.json'))[n]]
HAND=unary_union(placed()); hand=near([HAND],.01)
GRID=pts; NG=n      # 뒤에서 pts와 n을 다른 데 쓴다
def path(s,goal,ground=False,only=None,shy=False):     # shy: 손으로 놓은 물건을 비켜 간다
    only is None or shapely.prepare(only)
    cost=np.where(inn,1.,np.where(inw,5.,4.)); bad=sh_obs|ctx if only is None else sh_obs|~shapely.contains(only,GRID)      # only: 이 안으로만 지나간다
    if ground: cost=np.where(inn,1.,np.where(inw,5.,.5))
    if shy: cost=cost+40*hand
    ij=lambda p:(int((p[1]-Y0)/G),int((p[0]-X0)/G)); a=ij(s); t=None if goal is None else ij(goal)
    D={a:0.}; pr={}; hq=[(0.,a)]
    while hq:
        d,c=heapq.heappop(hq)
        if d>D[c]: continue
        if (t is None and clear[c]) or c==t:
            o=[c]
            while c in pr: c=pr[c]; o.append(c)
            q=[(float(gx[j]),float(gy[i])) for i,j in o[::-1]]; q[0]=tuple(map(float,s))
            if t: q=[q[0],*q[1:-1],tuple(map(float,goal))]      # 시작과 끝이 같은 칸이어도 두 점은 남긴다
            return list(LineString(q).simplify(.13 if only is None else .06).coords)
        for di in(-1,0,1):
            for dj in(-1,0,1):
                e=(c[0]+di,c[1]+dj)
                if e==c or not(0<=e[0]<NG and 0<=e[1]<NG): continue
                if bad[e] and e!=t and math.dist((gx[e[1]],gy[e[0]]),s)>.4 and not(t and math.dist((gx[e[1]],gy[e[0]]),goal)<.4): continue
                nd=d+math.hypot(di,dj)*cost[e]
                if nd<D.get(e,1e9): D[e]=nd; pr[e]=c; heapq.heappush(hq,(nd,e))
# --- 층 눈금: 구역 건물은 모두 Z0+층*H 에 바닥을 둔다. 맨 아래층만 높이를 2.2~3.2m로 바꿔 골목 높이에 맞추고, 남는 차이(최대 약 0.9m)는 문 안쪽 경사로로 잇는다 ---
GP=dict(zip(SH,fork(lambda k:path(SH[k][4],None,True,shy=k in AUTO),list(SH))))
SHAFTS=unary_union([quad(k,LA,SL,-wide(k)/2,wide(k)/2) for k in SH])
HOMES=[]     # 들어갈 수 있는 집: 층계참이나 복도 벽에 문을 내고 2.8 x 4m 안팎의 방을 판다
def rectangle(a,d,n,u0,u1,v0,v1): return Polygon([(a[0]+d[0]*u+n[0]*v,a[1]+d[1]*u+n[1]*v) for u,v in((u0,v0),(u1,v0),(u1,v1),(u0,v1))])
def homes():
    for k,(rooms,doors) in zip(HOUSED,fork(homes_of,HOUSED)): HOMES.extend(rooms); void[k]+=doors
def flats(found,space,floor,busy,pipes,skin,narrow=.5,least=4.2):     # 네모난 방이 안 들어가고 남은 자리. 실측 평면(TU Delft 2024 그림 7)처럼 계단을 뺀 한 층이 집 하나다
    for g in sorted(polys(space),key=lambda g:-g.area):
        for r in polys(g.buffer(-narrow,join_style='mitre').buffer(narrow,join_style='mitre').intersection(g).simplify(.01)):
            if r.interiors and least<4:        # 계단을 빙 두른 집은 가장 좁은 곳을 얇은 벽으로 막는다
                for q in list(r.interiors): r=r.difference(LineString([v.coords[0] for v in shapely.ops.nearest_points(q,r.exterior)]).buffer(.05,cap_style='square'))
                r=max(polys(r),key=lambda q:q.area)
            if r.area<least or r.interiors: continue
            best=None; stand=floor.buffer(.02).difference(SHAFTS)      # 문 앞에 설 자리
            for p in polys(floor.buffer(.01,join_style='mitre').buffer(-.01,join_style='mitre').simplify(.02)):
                c=list(shapely.geometry.polygon.orient(p,1).exterior.coords)
                for a,b in zip(c,c[1:]):
                    L=math.dist(a,b)
                    if L<.9: continue
                    d=((b[0]-a[0])/L,(b[1]-a[1])/L); n=(d[1],-d[0])
                    if r.distance(LineString([a,b]))>.25: continue
                    for s in np.arange(.45,L-.44,.1):
                        mid=Point(a[0]+d[0]*s,a[1]+d[1]*s); door=rectangle(a,d,n,s-.42,s+.42,-.03,skin)
                        if not r.contains(rectangle(a,d,n,s-.42,s+.42,skin+.04,.75)) or busy.intersection(rectangle(a,d,n,s-.42,s+.42,.03,.12)).area>1e-3 or any(q.distance(mid)<.7 for q in pipes) or not stand.contains(rectangle(a,d,n,s-.25,s+.25,-.72,-.03)): continue
                        reach=-abs(s-L/2)
                        if best is None or reach>best[0]: best=(reach,a,d,n,s,None,0,0,r,door)
            if best: found.append(best)
def homes_of(k):
        found,holes=[],[]; body=P[k].buffer(-.15,join_style='mitre'); memo={}; own=k in SH; w2=wide(k)/2
        for l in range(B0[k],TI[k]):
            z,top=BZ(k,l),FL(l+1)-T
            if top-z<2.2: continue
            core=unary_union([LD[k],quad(k,0,LA,-w2,w2)]) if own else Polygon(); hall=[a.intersection(P[k]) for lv,a,_ in HALL if lv==l] if own else [a for lv,a in GUEST[k] if lv==l]
            busy=unary_union([q for q,a,b in void[k] if a<top+.12 and b>z-.12]); free=body.difference(busy.buffer(.12,join_style='mitre')); key=(round(free.area,2),sum(h.area for h in hall)>.01); loose=k in AUTO and P[k].area<45
            if key not in memo:
                pipes=[Point(loc(k,.6,v*w2)) for v in(-1,1)] if own else []; floor=unary_union([core,*hall]); stand=floor.buffer(.02).difference(SHAFTS); plans=[]
                for tight in(True,False):      # 벽에 딱 맞는 방은 계산 오차로 빠질 때가 있다. 그 오차만큼 넉넉히 본 나눔이 집 넓이를 눈에 띄게 늘릴 때만 그쪽을 쓴다
                    rooms=[]; space=free
                    for limit,zone in((2,core),(max(5,min(9,int(P[k].area/16))),floor)):
                        snug=0
                        while len(rooms)<limit and not loose:
                            best=None; fits=space.buffer(snug,join_style='mitre') if snug else space; shapely.prepare(fits)
                            for g in polys(space):
                                if g.area<6: space=space.difference(g.buffer(.01))
                            for p in polys(floor.buffer(.01,join_style='mitre').buffer(-.01,join_style='mitre').simplify(.02)):
                                c=list(shapely.geometry.polygon.orient(p,1).exterior.coords)
                                for a,b in zip(c,c[1:]):
                                    L=math.dist(a,b)
                                    if L<.95 or zone.distance(LineString([a,b]))>.05: continue
                                    d=((b[0]-a[0])/L,(b[1]-a[1])/L); n=(d[1],-d[0])      # n은 벽 속으로
                                    for s in np.arange(.47,L-.46,.15):
                                        door=rectangle(a,d,n,s-.42,s+.42,-.03,.15); mid=Point(a[0]+d[0]*s,a[1]+d[1]*s)
                                        if busy.intersection(rectangle(a,d,n,s-.42,s+.42,.03,.12)).area>1e-3 or any(q.distance(mid)<.75 for q in pipes) or zone.distance(mid)>.05 or k in AUTO and not stand.contains(rectangle(a,d,n,s-.25,s+.25,-.72,-.03)): continue
                                        for w in(3.2,2.8,2.4,2.1):
                                            for dp in(5.2,4.6,4.0,3.4,2.8,2.4):
                                                if best and w*dp<=best[0]+.01: break
                                                for t in(.55,w-.55,w/2):
                                                    r=rectangle(a,d,n,s-t,s-t+w,.12,.12+dp)
                                                    if fits.contains(r): best=(w*dp,a,d,n,s,t,w,dp,r,door); break
                            if not best:
                                if snug or tight: break
                                snug=1e-6; continue
                            rooms.append(best); space=space.difference(best[8].buffer(.1,join_style='mitre')).difference(best[9].buffer(.1))
                    if k in AUTO: flats(rooms,space,floor,busy,pipes,.15 if own else .19)
                    if not rooms: flats(rooms,space,floor if own else unary_union([floor,*(a.intersection(P[k]) for lv,a,_ in HALL if lv==l)]),busy,pipes,.15 if own else .19,.36,3.4)      # 계단 옆의 좁은 자리까지 한 집으로 쓴다
                    plans.append((sum(v[8].area for v in rooms),rooms))
                memo[key]=plans[1][1] if plans[1][0]>plans[0][0]*1.15+1 else plans[0][1]
            for _,a,d,n,s,t,w,dp,r,door in memo[key]:
                if t is None:        # 남은 자리를 통째로 쓰는 집
                    us=[(c[0]-a[0])*d[0]+(c[1]-a[1])*d[1] for c in r.exterior.coords]; vs=[(c[0]-a[0])*n[0]+(c[1]-a[1])*n[1] for c in r.exterior.coords]; u0=min(us)
                    holes+=[(r,z,top),(door,z,z+2.02)]; found.append({'house':k,'level':l,'z':z,'high':top,'room':r,'origin':(a[0]+d[0]*u0+n[0]*.12,a[1]+d[1]*u0+n[1]*.12),'d':d,'n':n,'w':max(us)-u0,'depth':max(vs)-.12,'door':s-u0,'nook':-1,'free':True}); continue
                o=(a[0]+d[0]*(s-t)+n[0]*.12,a[1]+d[1]*(s-t)+n[1]*.12); room=r; nook=dp>=4 and w>=2.4        # 안쪽 구석에 변소 칸막이(TU Delft 그림 7)
                side=1 if t<w/2 else 0       # 문에서 먼 쪽
                if nook: x=(w-1.06,w) if side else (0,1.06); room=room.difference(rectangle(o,d,n,*x,dp-1.13,dp-1.05)); xs=(w-1.06,w-.98) if side else (.98,1.06); room=room.difference(rectangle(o,d,n,*xs,dp-1.13,dp-.65))
                holes+=[(room,z,top),(door,z,z+2.02)]; found.append({'house':k,'level':l,'z':z,'high':top,'room':room,'origin':o,'d':d,'n':n,'w':w,'depth':dp,'door':t,'nook':side if nook else -1})
        return found,holes
wallz=unary_union([p.buffer(-.05) for p in P.values()]); shapely.prepare(wallz)
def door(k):           # 계단실에서 골목으로 완전히 나오는 지점까지의 길이
    L=LineString(GP[k]); s=np.arange(0,L.length,.1); i=[j for j,t in enumerate(s) if wallz.contains(L.interpolate(t))]; return L,min(L.length,s[max(i)]+.15 if i else .3)
CORE={k:unary_union([LD[k],SR[k]]) for k in SH}
def straight(k):       # 새 건물은 층계참에서 골목까지 되도록 곧게 나간다. 짧은 경사로가 꺾이면 안쪽 모서리가 걷지 못할 만큼 가파르다
    L,e=door(k); c=list(L.coords); b=L.interpolate(min(L.length,e+.05)); q=LineString([c[0],b.coords[0]]); hit=lambda g:sum(g.intersection(p).length for h,p in P.items() if h!=k and p.intersects(g))
    if L.length-e<.1 or q.distance(SR[k])<.4 or q.intersects(HAND) or hit(q)>hit(LineString([c[0],*[v for v in c[1:] if L.project(Point(v))<e],b.coords[0]]))+.02: return GP[k]
    return [c[0],b.coords[0],*[v for v in c[1:] if L.project(Point(v))>e+.1]]
GP.update({k:straight(k) for k in SH if k in AUTO})
DR={k:door(k) for k in SH}; DG={k:g1(L.interpolate(e).coords[0]) for k,(L,e) in DR.items()}
def base(z0,g):        # 골목 높이 g 에 맞는 첫 층 번호와 바닥 해발
    m=math.ceil((g+1.35-z0)/H); t=z0+m*H-g; return m-1,z0+m*H-min(3.2,max(2.2,t))
def rise(z0): return max(abs(g-base(z0,g)[1])/max(.3,DR[k][1]-min(.65,DR[k][1]*.4)) for k,g in DG.items())
Z0=1.5     # 처음 구역에서 문 앞 경사가 가장 작았던 눈금. 넓힐 때마다 앞 구역의 층이 움직이지 않게 고정한다
FL=lambda l:Z0+l*H
BB={k:base(Z0,DG[k] if k in DG else g1(P[k].centroid.coords[0])) for k in P}; B0={k:v[0] for k,v in BB.items()}
def eave(k):          # 문까지 가는 길이 계단이나 층계참 밑을 벗어나는 지점
    L,e=DR[k]; o=unary_union([LD[k],SR[k]]); s=np.arange(0,e,.05); i=[t for t in s if o.distance(L.interpolate(t))<.36]; return max(i,default=0)
FLAT={k:min(.65,DR[k][1]*.4) for k in SH}      # 층계참에서 평평하게 나가는 길이
for k in SH:           # 새 건물은 머리 위 1.8m와 완만한 문앞 경사가 함께 되는 첫 층을 고른다
    L,e=DR[k]; g=DG[k]
    if k not in AUTO:  # 경사가 급하면 평평한 길이를 줄인다
        r=abs(g-BB[k][1])/.72; FLAT[k]=min(.65,e*.4,max(.1,e-r))
        if e-min(.65,e*.4)<r: print('가파른 입구',k,round(e,2),round(g-BB[k][1],2),round(FLAT[k],2))
        continue
    u=eave(k); best=None
    for m in(base(Z0,g)[0]+1,base(Z0,g)[0]+2):
        for t in np.arange(2.2,3.31,.1):
            zf=Z0+m*H-t; r=g-zf
            for s0 in sorted({.1,min(.65,e*.4),min(max(.4,u),e-.3)}):
                if s0<=0: continue
                hd=t-.08-max(0,r*min(1,max(0,(u-s0)/(e-s0)))); sl=abs(r)/(e-s0); c=(max(0,1.85-hd)*20+max(0,sl-.8)*20+sl+max(0,t-3.2)*3+(m-base(Z0,g)[0]-1)*.3,m-1,zf,s0,hd,sl)
                if best is None or c<best: best=c
    BB[k]=(best[1],best[2]); B0[k]=best[1]; FLAT[k]=best[3]
    if best[4]<1.75 or best[5]>1.: print('입구가 불편한 곳',k,'머리',round(best[4],2),'경사',round(best[5],2),'길',round(e,2))
BZ=lambda k,l:BB[k][1] if l==B0[k] else FL(l)      # 건물 k 의 l층 바닥 해발
# 옥상: 고도 제한 아래로. 위층으로 이어진 묶음은 옥상도 같은 높이로 둔다
TI={k:int((CAP-Z0)/H)-mix(int(k[1:])) for k in P}
for r in MORE:     # 사진에서 잰 층수가 있는 건물은 그 높이에 가장 가까운 층까지
    if r.get('칸') in HM: TI[r['id']]=round((min(g1(P[r['id']].centroid.coords[0])+HM[r['칸']],CAP+2*H)-Z0)/H)
    elif r.get('높이')=='칸' and '칸' in r:       # 겉모습만 있던 때의 높이를 지킨다
        i,b=next((i,b) for i,b in enumerate(CITY) if b['id']==r['칸']); TI[r['id']]=round((top_of(i,b,P[r['id']])-Z0)/H)
    TI[r['id']]=max(TI[r['id']],B0[r['id']]+1)
for g,off in(('B08 B12 B11 B15 B18 B19 B14',1),('B27 B28 B35 B32 B36 B34 B29 B23 B21 B20 B33',2),('B07 B10 B09 B03',1),('B04 B05 B06',0),('B49 B50',0),('B51 B52',1)):
    for k in g.split(): TI[k]=int((CAP-Z0)/H)-off
N={k:TI[k]-B0[k] for k in P}; LV={}
for nm,_,bs in LINK: LV[nm]=max(B0[b] for b in bs if b in SH)+{'L3':3,'L6':3,'L8':6}.get(nm,2)
print('눈금',round(Z0,2),'문앞 경사 최대',round(max(abs(DG[k]-BB[k][1])/max(.3,DR[k][1]-FLAT[k]) for k in SH),2),'층수',min(N.values()),'~',max(N.values()),'연결 해발',{k:round(FL(v),1) for k,v in LV.items()})
void={k:[] for k in P}; head=[]; HALL=[]; ENTER={}; bridges=[]; route=[]; ramps=[]     # void: (평면, 아래, 위)
INS=unary_union([p.buffer(-.2) for p in P.values()])
def body_door(L):
    ins=INS.intersection(L.buffer(1.2).envelope); out=L.difference(ins); body=L.buffer(.55,cap_style='square',join_style='mitre').intersection(ins)
    d=unary_union([g.buffer(.5,cap_style='flat').union(Point(g.coords[0]).buffer(.4)).union(Point(g.coords[-1]).buffer(.4)) for g in getattr(out,'geoms',[out]) if g.length>.01]) if not out.is_empty else Polygon()
    return body.union(d)
def polys(g): return [p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>=1e-5]
def cut(poly,z0,z1):
    for k,p in P.items():
        v=poly.intersection(p)
        if v.area>.01: void[k].append((v,z0,z1))
from shapely.ops import substring
for k in SH:           # 땅에서 계단실까지
    w4=wide(k)/4; L,e=DR[k]; near_core=unary_union([CORE[o] for o in SH if o!=k and CORE[o].distance(L)<1])
    def under(q,lo):        # 옆 건물 계단 밑을 지날 때는 그 계단의 바닥을 뚫지 않는다
        o=q.intersection(near_core); cut(q.difference(near_core),lo-.3,lo+2.35)
        if o.area>.001: cut(o,lo-.3,min(lo+2.35,Z0+math.ceil((lo+1.83-Z0)/H)*H-.08))
    zf=BB[k][1]; r=DG[k]-zf; s0=FLAT[k]; ns=max(1,int(np.ceil((e-s0)/.3))); area=body_door(L)
    zat=lambda t:zf+r*min(1,max(0,(t-s0)/(e-s0)))
    over=unary_union([LD[k],SR[k]]).buffer(.13,join_style='mitre')     # 바로 위층의 층계참과 계단 밑. 문 높이로 뚫으면 위층 바닥까지 뚫린다
    cut(area.intersection(substring(L,0,s0).buffer(.56,cap_style='square',join_style='mitre')),zf,FL(B0[k]+1)-T); prof=[(0,zf)]
    for i in range(ns):
        t0,t1=s0+(e-s0)*i/ns,s0+(e-s0)*(i+1)/ns; g=substring(L,t0,t1); lo=min(zat(t0),zat(t1)); q=area.intersection(g.buffer(.56,cap_style='square',join_style='mitre')); hang=q.intersection(over); under(q.difference(over),lo)
        if hang.area>.01: cut(hang,lo-.3,min(lo+2.35,FL(B0[k]+1)-.03)); head.append((FL(B0[k]+1)-.03-max(zat(L.project(Point(c))) for h in polys(hang) for c in h.exterior.coords),k))
        prof.append((t0,zat(t0)))
    prof.append((e,zat(e))); tail=[(t,g1(L.interpolate(t).coords[0])) for t in np.arange(e+.5,L.length,1.)]+[(L.length,g1(L.coords[-1]))] if L.length>e+.3 else []
    for t in np.arange(e,L.length,.5):       # 나머지 골목 구간에서 벽에 걸리는 모서리
        g=substring(L,t,min(L.length,t+.5)); z=g1(L.interpolate(t).coords[0]); q=area.intersection(g.buffer(.56,cap_style='square',join_style='mitre')); under(q.difference(over),z); cut(q.intersection(over),z-.3,min(z+2.35,FL(B0[k]+1)-.03))
    vt=[(L.project(Point(c)),) for c in L.coords]; ts=sorted({round(t,3) for t,_ in prof+tail}|{round(v[0],3) for v in vt}); pz=np.array(prof+tail)
    ENTER[k]=(area,L,e,pz); end=min(L.length,e+.4); ramps.append((area.intersection(substring(L,0,end).buffer(.58,cap_style='flat',join_style='mitre').union(substring(L,0,.3).buffer(.58,cap_style='square',join_style='mitre'))),L,pz))
    down=[[*L.interpolate(t).coords[0],float(np.interp(t,pz[:,0],pz[:,1]))] for t in ts]; pts=down[::-1]
    for l in range(B0[k],TI[k]):
        z=BZ(k,l); t=FL(l+1); pts+=[[*loc(k,LA/2,-w4),z],[*loc(k,SL-LB/2,-w4),(z+t)/2],[*loc(k,SL-LB/2,w4),(z+t)/2],[*loc(k,LA/2,w4),t]]
    pts.append([*map(float,SH[k][4]),FL(TI[k])]); route.append({'id':k,'kind':'stair','pts':pts})
    for l in range(B0[k],TI[k]):
        for q in(SR[k],LD[k]): void[k].append((q,BZ(k,l),FL(l+1)-T))
    void[k].append((quad(k,LA,SL,-2*w4,2*w4),BB[k][1],FL(TI[k])))
print('입구 머리 위 가장 낮은 곳',[(round(float(h),2),k) for h,k in sorted(head)[:6]])
for nm,_,bs in LINK:
    lv=LV[nm]; bs=[b for b in bs if b in SH]; done=[bs[0]]; left=bs[1:]
    while left:
        a,b=min(((a,b) for a in done for b in left),key=lambda t:math.dist(SH[t[0]][4],SH[t[1]][4])); q=path(SH[a][4],SH[b][4]); assert q,(a,b); L=LineString(q); area=body_door(L); cut(area,FL(lv),FL(lv+1)-T); HALL.append((lv,area,L))
        low=unary_union([P[k] for k in P if TI[k]>=lv]); br=L.buffer(.6,cap_style='flat').union(area.difference(low)).difference(low.buffer(-.02))
        if br.area>.05: bridges.append((lv,br,L))
        route.append({'id':nm,'kind':'link','level':lv,'a':a,'b':b,'pts':[[*c,FL(lv)] for c in L.coords]}); done.append(b); left.remove(b)
def corridor(k,l,area,L,name,a,b):
    cut(area,FL(l),FL(l+1)-T); HALL.append((l,area,L)); route.append({'id':f'{name}/{l}','kind':'hall','a':a,'b':b,'pts':[[*c,FL(l)] for c in L.coords]})
TALL=[(k,v[0],float(max(v[3][:,1]))+2.35) for k,v in ENTER.items()]
def over_door(l,area): return any(h>FL(l)-T and a.intersection(area).area>.01 for _,a,h in TALL)     # 골목이 높은 입구는 머리 위 공간이 위층 바닥을 뚫는다. 그 자리의 복도는 한 층 위부터 낸다
for r in MORE:         # 큰 건물의 안쪽 복도: 층계참에서 가장 길게 뻗는 곧은 길. 자리는 추정
    k=r['id']
    if '복도' not in r or k not in SH: continue
    _,a,x,y,s0=SH[k]; body=P[k].buffer(-.7,join_style='mitre').difference(SR[k].buffer(.68,join_style='mitre')); best=None
    for t in(0,90,180,270):
        e=(math.cos(math.radians(a+t)),math.sin(math.radians(a+t))); q=LineString([s0,(s0[0]+e[0]*30,s0[1]+e[1]*30)]).difference(P[k].exterior.buffer(.7)).difference(SR[k].buffer(.6)); g=min(getattr(q,'geoms',[q]),key=lambda g:g.distance(Point(s0)),default=None)
        if g is None or g.is_empty or g.distance(Point(s0))>.7: continue
        end=max(g.coords,key=lambda c:math.dist(c,s0)); g=LineString([tuple(map(float,s0)),end]); n=min(g.length,11.)
        if best is None or n>best[0]+.05: best=(n,LineString([g.coords[0],g.interpolate(n).coords[0]]))
    if best and best[0]>1.6:
        for l in range(B0[k]+1,TI[k]):
            if not over_door(l,body_door(best[1]).intersection(P[k])): corridor(k,l,body_door(best[1]).intersection(P[k].buffer(-.12)),best[1],'복도'+k,k,'끝')
seals=[]
SMALL={'B272','B292','B293','B472'}      # 복도가 아무 데나 닿으면 문을 낼 수 없는 작은 건물
GUEST={}; VIA={}      # 복도 모양, 계단이 있는 건물까지 거쳐 가는 건물
for k,hosts in SHARE.items():       # 옆 건물 층계참에서 벽을 뚫고 이 건물 벽까지 오는 복도
    room=next((q for q in(P[k].buffer(-v) for v in(.85,.75,.65,.5)) if not q.is_empty),None); best=None
    for h in hosts:
        way=[h] if h in SH else VIA.get(h)
        if room is None or way is None: continue
        s0=SH[way[-1]][4]; only=unary_union([P[v] for v in(k,*way)]).buffer(.2,join_style='mitre').buffer(-.2,join_style='mitre'); q=None; ring=list(shapely.geometry.polygon.orient(P[k],1).exterior.coords); spots=[]
        for a,b in zip(ring,ring[1:]):       # 벽에 똑바로 닿을 수 있는 자리. 비스듬히 닿으면 문 낼 폭이 안 나온다
            m=math.dist(a,b)
            if m<1.3: continue
            d=((b[0]-a[0])/m,(b[1]-a[1])/m)
            for t in np.arange(.65,m-.64,.3):
                c=(a[0]+d[0]*t,a[1]+d[1]*t); o,i=((c[0]+d[1]*v,c[1]-d[0]*v) for v in(.6,-.4))
                if only.buffer(-.3).contains(Point(o)) and P[way[0]].buffer(.1).contains(Point(o)): spots.append((k in SMALL and not P[k].buffer(-.14,join_style='mitre').contains(rectangle(c,d,(-d[1],d[0]),-.44,.44,.19,.77)),math.dist(o,s0),o,i))      # 문을 열고 들어설 자리가 있는 곳부터
        spots=[v[1:] for v in sorted(spots)[:8]]
        for inset in(.5,.4,.3):      # 벽에서 되도록 멀리 지난다
            room_in=only.buffer(-inset)
            for _,o,i in spots:
                q=path(s0,o,only=room_in)
                if q: q=[*q,i]; break
            if not q: q=path(s0,shapely.ops.nearest_points(room,Point(s0))[0].coords[0],only=room_in)
            if q: break
        if q and (best is None or LineString(q).length<best[1].length): best=(way,LineString(q))
    if best is None: print('같이 쓸 계단 없음',k,hosts); continue
    way,L=best; h=way[-1]; VIA[k]=[k,*way]; SHARE[k]=h; area=max(polys(body_door(L).union(L.buffer(.4).intersection(unary_union([P[v].buffer(-.08) for v in way]))).difference(P[k].buffer(-.02))),key=lambda g:g.area); q=L.intersection(area); L=min(getattr(q,'geoms',[q]),key=lambda g:g.distance(Point(L.coords[0])))
    lo,hi=max(B0[v] for v in(k,*way))+1,min(TI[v] for v in(k,*way)); levels=[l for l in range(lo,hi) if not over_door(l,area)]; GUEST[k]=[(l,area) for l in levels]; both=unary_union([P[v] for v in(k,*way)]); gap=area.difference(both)
    for l in levels:
        corridor(k,l,area,substring(L,0,max(.3,L.length-.4)),f'{h}-{k}',h,k)      # 벽에 몸이 닿기 전에 멈춘다
        if gap.area>.001: seals.append((l,L.buffer(.6,cap_style='flat').union(gap).difference(both.buffer(-.02)),L)); bridges.append((l,gap,None))
HOUSED=[*SH,*(k for k,h in SHARE.items() if isinstance(h,str))]
# --- 형상 ---
FACADE={'walls':[],'context':[]}     # 외벽 삼각형마다 건물 번호(0~1), 땅 해발, 옥상 해발
O={g:[] for g in('walls','roofs','inside','slabs','stairs','bridges','context','ground','collide')}
ROOM={}      # 건물 안에서 보이는 면: (건물, 층) → 삼각형. 꼭짓점마다 바닥에서 잰 높이를 붙인다
def room_tri(k,z,pts,off=(0,0,0)):
    m=Point(sum(p[0] for p in pts)/3,sum(p[1] for p in pts)/3); u=next((i for a,b,q,i in INSIDE.get(k,()) if a-.06<z<b+.06 and q.contains(m)),-1)
    l=max(B0[k],min(TI[k]-1,math.floor((z-Z0)/H+1e-6))); l=B0[k] if z<FL(B0[k]+1)-T-1e-3 else l; z0=BZ(k,l); s=H/(FL(l+1)-z0)
    for (x,y,h),o in zip(pts,off): ROOM.setdefault((k,l,u),[]).extend((x-90,h,-(y-150),(h-z0)*s-o))
def tri(g,a,b,c,col=True):
    f=lambda p:(p[0]-90,p[2],-(p[1]-150)); t=[*f(a),*f(b),*f(c)]
    if g: O[g].extend(t)
    if g in FACADE: FACADE[g].extend(LOOK)
    if col: O['collide'].extend(t)
def cap(g,poly,z,up,col=True):
    zf=z if callable(z) else (lambda c:[z]*len(c))
    for p in polys(poly):
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            q=list(shapely.geometry.polygon.orient(t,1).exterior.coords)[:3]; h=zf(q); q=[(*c[:2],float(v)) for c,v in zip(q,h)]
            tri(g,*(q if up else (q[0],q[2],q[1])),col)
def sides(g,poly,z0,z1,col=True):
    for p in polys(poly):
        p=shapely.geometry.polygon.orient(p,1)
        for r in(p.exterior,*p.interiors):
            q=list(r.coords)
            for a,b in zip(q,q[1:]): a,b=a[:2],b[:2]; tri(g,(*a,z0),(*b,z0),(*b,z1),col); tri(g,(*a,z0),(*b,z1),(*a,z1),col)
def prism(g,poly,z0,z1,col=True): cap(g,poly,z1,1,col); cap(g,poly,z0,0,col); sides(g,poly,z0,z1,col)
homes()
def front(k):          # 방이 하나도 없는 건물의 맨 아래층: 골목으로 바로 문을 낸다. 바닥이 문 앞 땅과 거의 같을 때만
    up=FL(B0[k]+1); body=P[k].buffer(-.15,join_style='mitre'); other=allb.difference(P[k].buffer(.02)); best=None; c=list(shapely.geometry.polygon.orient(P[k],1).exterior.coords)
    for a,b in zip(c,c[1:]):
        L=math.dist(a,b)
        if L<1.1: continue
        d=((b[0]-a[0])/L,(b[1]-a[1])/L); n=(-d[1],d[0])
        for s in np.arange(.55,L-.54,.1):
            out=rectangle(a,d,n,s-.45,s+.45,-1.1,-.03); door=rectangle(a,d,n,s-.42,s+.42,-.03,.19); g=[float(g1((a[0]+d[0]*s-n[0]*v,a[1]+d[1]*s-n[1]*v))) for v in(.2,.6,1.)]
            if other.intersects(out) or HAND.intersects(out) or max(g)-min(g)>.25: continue
            z=BB[k][1] if k in SH or k in GUEST and any(l==B0[k] for l,_ in GUEST[k]) else max(g)+.02; top=up-T if up-T-z>=2.2 else min(up,z+2.25)
            if abs(z-g[0])>.28 or top-z<2.05 or z-min(g)>.3: continue
            busy=unary_union([q for q,x,y in void[k] if x<top+.12 and y>z-.12]+[q for q in void_doors if q.distance(P[k])<1]); free=body.difference(busy.buffer(.12,join_style='mitre'))
            for q in polys(free):
                for v in polys(q.buffer(-.36,join_style='mitre').buffer(.36,join_style='mitre').intersection(q).simplify(.01)):
                    if v.area<3.4 or v.interiors or not v.contains(rectangle(a,d,n,s-.42,s+.42,.2,.75)): continue
                    score=(round(v.area,1),-abs(z-g[0])-.05*abs(s-L/2))
                    if best is None or score>best[0]: best=(score,a,d,n,float(s),v,door,z,top,g)
    return best
void_doors=[ENTER[k][0] for k in ENTER]; FRONT=[k for k in P if not any(h['house']==k for h in HOMES)]
for k,b in zip(FRONT,fork(front,FRONT)):
    if b is None: continue
    _,a,d,n,s,room,door,z,top,g=b; dot=lambda c,v:(c[0]-a[0])*v[0]+(c[1]-a[1])*v[1]; us=[dot(c,d) for c in room.exterior.coords]; vs=[dot(c,n) for c in room.exterior.coords]; u0=min(us); at=lambda v:[a[0]+d[0]*s+n[0]*v,a[1]+d[1]*s+n[1]*v]
    if k not in SH: BB[k]=(BB[k][0],z)
    void[k]+=[(room,z,top),(door,z,z+2.02)]; HOMES.append({'house':k,'level':B0[k],'z':z,'high':top,'room':room,'origin':(a[0]+d[0]*u0+n[0]*.12,a[1]+d[1]*u0+n[1]*.12),'d':d,'n':n,'w':max(us)-u0,'depth':max(vs)-.12,'door':s-u0,'nook':-1,'free':True,'front':True})
    route.append({'id':f'F{sum(r["kind"]=="front" for r in route)+1:02d}','kind':'front','house':k,'pts':[[*at(-.9),g[2]],[*at(-.3),g[0]],[*at(.6),z]]})
print('골목에 바로 난 집',[(h['house'],round(h['room'].area,1),round(h['z'],2),round(h['high']-h['z'],2)) for h in HOMES if 'front' in h]); print('집',len(HOMES),'넓이',sorted({round(h['w']*h['depth'],1) for h in HOMES}))
INSIDE={}
for i,h in enumerate(HOMES): INSIDE.setdefault(h['house'],[]).append((h['z'],h['high'],h['room'].buffer(.012,join_style='mitre'),i)); shapely.prepare(INSIDE[h['house']][-1][2])
def solid(k):          # 건물에서 빈 곳을 뺀 높이별 단면
    p=P[k]; lo=min(gr([c[:2] for c in p.exterior.coords]).min(),BB[k][1])-.8; hi=FL(TI[k]); zs=sorted({round(z,3) for _,a,b in void[k] for z in(a,b) if lo<z<hi}|{round(lo,3),round(hi,3)}); out=[]
    for a,b in zip(zs,zs[1:]):
        v=[q for q,x,y in void[k] if x<b-1e-3 and y>a+1e-3]; u=unary_union(v).buffer(.03,join_style='mitre').buffer(-.02,join_style='mitre') if v else Polygon()
        d=p.difference(u); d=d.buffer(-.02,join_style='mitre').buffer(.02,join_style='mitre') if v else p; out.append((a,b,d if d.is_valid else d.buffer(0)))
    return out
SEC=dict(zip(P,fork(solid,list(P))))
def inner_sides(k,poly,z0,z1):     # 바깥벽은 walls, 안쪽 벽은 방으로 나눠 담는다. 계단 옆벽은 디딤판을 따라 높이를 잰다
    _,ang,cx,cy,_s=SH.get(k,(0,0,0,0,0)); ca,sa=math.cos(math.radians(ang)),math.sin(math.radians(ang)); ring=P[k].exterior
    for p in polys(poly):
        p=shapely.geometry.polygon.orient(p,1)
        for r in(p.exterior,*p.interiors):
            q=[c[:2] for c in r.coords]
            for a,b in zip(q,q[1:]):
                m=((a[0]+b[0])/2,(a[1]+b[1])/2)
                if ring.distance(Point(m))<.03: tri('walls',(*a,z0),(*b,z0),(*b,z1)); tri('walls',(*a,z0),(*b,z1),(*a,z1)); continue
                f=lambda t:((t[0]-cx)*ca+(t[1]-cy)*sa+SL/2,-(t[0]-cx)*sa+(t[1]-cy)*ca); ts=[0.,1.]; stair=k in SH and SR[k].exterior.distance(Point(m))<.05 and f(m)[0]>.1
                ua,ub=f(a)[0],f(b)[0]
                if stair and abs(ua-ub)>.05: ts=sorted({0.,1.}|{min(1.,max(0.,(u-ua)/(ub-ua))) for u in(LA,SL-LB)})
                def off(t):
                    if not stair: return 0
                    u,v=f(t); w=min(1,max(0,(u-LA)/(SL-LB-LA))); return H/2*w if v<0 else H-H/2*w
                for t0,t1 in zip(ts,ts[1:]):
                    if t1-t0<1e-4: continue
                    c,d=[(a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t) for t in(t0,t1)]; oc,od=off(c),off(d); zm=(z0+z1)/2
                    tri(None,(*c,z0),(*d,z0),(*d,z1)); tri(None,(*c,z0),(*d,z1),(*c,z1)); room_tri(k,zm,((*c,z0),(*d,z0),(*d,z1)),(oc,od,od)); room_tri(k,zm,((*c,z0),(*d,z1),(*c,z1)),(oc,od,oc))
def inner_cap(k,poly,z,up,ref):    # 방의 바닥(up)과 천장. 집마다 재질이 달라 집 모양대로 나눈다
    rooms=[q for a,b,q,_ in INSIDE.get(k,()) if a-.06<ref<b+.06 and q.intersects(poly)]
    if rooms:
        for q in rooms: inner_part(k,poly.intersection(q),z,up,ref)
        poly=poly.difference(unary_union(rooms))
    inner_part(k,poly,z,up,ref)
def inner_part(k,poly,z,up,ref):
    for p in polys(poly):
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            q=[(*c[:2],float(z)) for c in list(shapely.geometry.polygon.orient(t,1).exterior.coords)[:3]]; q=q if up else [q[0],q[2],q[1]]; tri(None,*q); room_tri(k,ref,q)
look=lambda name,ring,top:(sum((i+3)*ord(c)*37 for i,c in enumerate(name))%997/997,float(gr([c[:2] for c in ring]).max()),float(top))
def emit(f,keys):       # 건물마다 만든 면을 차례로 모은다
    def one(k):
        for v in(*O.values(),*FACADE.values()): v.clear()
        ROOM.clear(); f(k); return {g:np.array(v,'<f4') for g,v in O.items() if v},{g:np.array(v,'<f4') for g,v in FACADE.items() if v},{g:np.array(v,'<f4') for g,v in ROOM.items()}
    for o,fa,ro in fork(one,keys):
        for g,v in o.items(): O[g].extend(v)
        for g,v in fa.items(): FACADE[g].extend(v)
        for g,v in ro.items(): ROOM.setdefault(g,[]).extend(v)
def shell(k):
    global LOOK; sec=SEC[k]; LOOK=look(k,P[k].exterior.coords,FL(TI[k]))
    for i,(a,b,q) in enumerate(sec):
        inner_sides(k,q,a,b); up=sec[i+1][2] if i+1<len(sec) else Polygon(); dn=sec[i-1][2] if i else Polygon()
        if i+1<len(sec): inner_cap(k,q.difference(up),b,1,b+.3)
        else: cap('slabs',q,b,1)
        if i: inner_cap(k,q.difference(dn),a,0,a-.3)
        else: cap('slabs',q,a,0)
emit(shell,list(P))
RG=Polygon(); ramp_of={id(v[1]):k for k,v in ENTER.items()}
for rg,L,pz in ramps:  # 문에서 계단실까지의 바닥: 길을 따라 높이가 이어지는 면
    rg=rg.difference(RG); RG=RG.union(rg); x0,y0,x1,y1=rg.bounds; zf=lambda q:np.interp([L.project(Point(v[:2])) for v in q],pz[:,0],pz[:,1])
    for x in np.arange(x0,x1,.25):
        for y in np.arange(y0,y1,.25):
            for p in polys(rg.intersection(box(x,y,x+.25,y+.25))):
                for t in shapely.constrained_delaunay_triangles(p).geoms: q=list(shapely.geometry.polygon.orient(t,1).exterior.coords)[:3]; q=[(*c[:2],float(v)) for c,v in zip(q,zf(q))]; tri(None,*q); room_tri(ramp_of[id(L)],BB[ramp_of[id(L)]][1]+.3,q)
roofs={}; ROOFS=[]; wkt=lambda g:shapely.to_wkt(g,4)
for k in P: roofs.setdefault(TI[k],[]).append(k)
HI={lv:unary_union([P[k] for k in P if TI[k]>lv]) for lv in roofs}; TOPS={lv:unary_union([P[k].buffer(.13,join_style='mitre') for k in ks]).buffer(-.13,join_style='mitre') for lv,ks in roofs.items()}
for lv,ks in roofs.items():
    u,hi=TOPS[lv],HI[lv]; ROOFS+=[{'level':lv,'z':FL(lv),'poly':wkt(p),'houses':[k for k in ks if P[k].intersection(p).area>1]} for p in polys(u.difference(hi)) if p.area>3]
flat_roofs=[{**r,'shape':shapely.from_wkt(r['poly'])} for r in ROOFS]; near_stairs=unary_union([quad(k,-.9,SL+.3,-wide(k)/2-.3,wide(k)/2+.3) for k in P if k in SH])
CROSS=crossings(flat_roofs,near_stairs,HI.get); LADDERS=ladders(flat_roofs,near_stairs)      # 좁은 틈에 걸친 널, 한 층 높은 옥상으로 오르는 사다리
for lv,ks in roofs.items():       # 난간: 높이가 같은 옥상끼리는 트고 바깥 가장자리만 막는다. 널과 사다리가 놓인 자리도 튼다
    u,hi=TOPS[lv],HI[lv]; prism('roofs',u.difference(u.buffer(-.12)).difference(hi).difference(unary_union([gate(c) for c in CROSS+LADDERS if lv in(ROOFS[c['a']]['level'],ROOFS[c['b']]['level'])])),FL(lv),FL(lv)+1.0)
    prism('roofs',u.difference(hi).difference(unary_union([P[k] for k in ks]).buffer(-.02)).buffer(-.005),FL(lv)-T,FL(lv))       # 맞붙은 건물 사이의 틈을 메운다
    for k in ks:
        if k in SH:       # 계단실 출입구: 올라온 쪽만 열린 작은 집
            prism('roofs',quad(k,LA-.1,SL+.1,-wide(k)/2-.1,wide(k)/2+.1).difference(quad(k,LA,SL,-wide(k)/2,wide(k)/2)).difference(quad(k,LA-.2,LA,.0,wide(k)/2)),FL(lv),FL(lv)+2.25)
            prism('roofs',quad(k,LA-.35,SL+.2,-wide(k)/2-.2,wide(k)/2+.2),FL(lv)+2.25,FL(lv)+2.37); prism('roofs',quad(k,LA,SL-LB,-.04,.04),FL(lv)-T,FL(lv)+1.0)
def room_prism(k,poly,z0,z1,ref,col=True):   # 계단의 한 덩어리. 높이가 크게 음수면 칠하지 않은 시멘트라는 표시
    for up,z in((1,z1),(0,z0)):
        for p in polys(poly):
            for t in shapely.constrained_delaunay_triangles(p).geoms:
                q=[(*c[:2],float(z)) for c in list(shapely.geometry.polygon.orient(t,1).exterior.coords)[:3]]; q=q if up else [q[0],q[2],q[1]]; room_tri(k,ref,q,(99,)*3); tri(None,*q) if col else None
    q=list(shapely.geometry.polygon.orient(poly,1).exterior.coords)
    for a,b in zip(q,q[1:]):
        for t in(((*a,z0),(*b,z0),(*b,z1)),((*a,z0),(*b,z1),(*a,z1))): room_tri(k,ref,t,(99,)*3); tri(None,*t) if col else None
def steps(k):
    SW=wide(k)
    for l in range(B0[k],TI[k]):
        z=BZ(k,l); h=FL(l+1)-z; ref=z+.3
        for v0,v1,u0,u1,za,zb in((-SW/2,-.04,LA,SL-LB,z,z+h/2),(.04,SW/2,SL-LB,LA,z+h/2,z+h)):
            m=7; dz=(zb-za)/m
            for i in range(m):
                a=u0+(u1-u0)*i/m; b=u0+(u1-u0)*(i+1)/m; room_prism(k,quad(k,min(a,b),max(a,b),v0,v1),za+dz*i-.06,za+dz*(i+1),ref,False)
            A,B,C,Dd=loc(k,u0,v0),loc(k,u1,v0),loc(k,u1,v1),loc(k,u0,v1)
            tri(None,(*A,za),(*B,zb),(*C,zb)); tri(None,(*A,za),(*C,zb),(*Dd,za))
            for t in(((*A,za-.16),(*C,zb-.16),(*B,zb-.16)),((*A,za-.16),(*Dd,za-.16),(*C,zb-.16))): tri(None,*t); room_tri(k,ref,t)     # 계단 밑면
        room_prism(k,quad(k,SL-LB,SL,-SW/2,SW/2),z+h/2-.12,z+h/2,ref)
        hi=z+h-(T if l==TI[k]-1 else 0)
        for v,o0,o1 in((-.04,0,H/2),(.04,H,H/2)):       # 두 계단 사이의 벽. 칠한 띠가 디딤판을 따라 오르내린다
            a,b=loc(k,LA,v),loc(k,SL-LB,v)
            for t,o in((((*a,z),(*b,z),(*b,hi)),(o0,o1,o1)),(((*a,z),(*b,hi),(*a,hi)),(o0,o1,o0))): t,o=(t,o) if v<0 else ((t[0],t[2],t[1]),(o[0],o[2],o[1])); room_tri(k,ref,t,o); tri(None,*t)
        for u,o in((LA,0),(SL-LB,H/2)):
            a,b=loc(k,u,-.04),loc(k,u,.04); a,b=(b,a) if u==LA else (a,b)
            for t in(((*a,z),(*b,z),(*b,hi)),((*a,z),(*b,hi),(*a,hi))): room_tri(k,ref,t,(o,)*3); tri(None,*t)
emit(steps,list(SH))
WAYS={}
for lv,_,L in HALL: WAYS.setdefault(lv,[]).append(L.buffer(.5,cap_style='flat')); WAYS[lv].append(L.buffer(.49))
for h in HOMES: o,d,n=h['origin'],h['d'],h['n']; WAYS.setdefault(h['level'],[]).append(rectangle(o,d,n,h['door']-.42,h['door']+.42,-.85,.1))      # 틈에 바로 난 집 문
WAYS={lv:unary_union(v) for lv,v in WAYS.items()}     # 다른 복도가 지나는 자리에는 옆벽을 세우지 않는다
for lv,b,L in seals:      # 맞붙은 두 건물 사이의 틈을 바닥, 옆, 천장까지 막는다
    z,up=FL(lv),FL(lv+1)-T; prism('bridges',b,z-T,z); prism('bridges',b,up,up+T); prism('bridges',b.difference(L.buffer(.5,cap_style='flat')).difference(WAYS[lv]),z,up)
for lv,b,L in bridges:
    if L is None: continue
    z=FL(lv); prism('bridges',b,z-T,z); side=b.difference(L.buffer(.5,cap_style='flat')).difference(WAYS[lv]) if L else Polygon(); prism('bridges',side,z,z+1.0)
# 측량도에 덮인 통로로 표시된 네 곳: 1층 위를 막는다
city=unary_union(list(P.values())+CTX)
for r in csv.DictReader(open('data/alleys.csv',encoding='utf-8-sig')):
    if r['덮임']=='덮임':
        l=LineString([(float(r['시작_x']),float(r['시작_y'])),(float(r['끝_x']),float(r['끝_y']))]); top={'S13':4,'S14':4,'S15':3,'S16':3}[r['id']]; g=gr(l.coords)
        prism('slabs',l.buffer(float(r['폭_중앙값_m'])*.62,cap_style='flat').difference(city),float(g.max())+2.8,min([float(g.mean())+top*H-T]+[FL(lv)-T for lv,b,_ in bridges if b.distance(l)<1.5]))
for (_,b),q,z in zip(CI,CTX,CT):
    if b['id'] in SITE: continue
    LOOK=look(b['id'],q.exterior.coords,z); prism('context',q,float(gr([c[:2] for c in q.exterior.coords]).min())-.8,z)
# 땅: 건물이 없는 곳만 3m 칸으로 나눠 표고를 입힌다
sh=shapely.prepared.prep(city); inner_city=city.buffer(-.03).union(RG).union(unary_union([Polygon(q.exterior) for (_,b),q in zip(CI,CTX) if b['id'] in SITE]+[YARD]).buffer(.15,join_style='mitre').buffer(-.15,join_style='mitre').difference(unary_union([q for (_,b),q in zip(CI,CTX) if b['id'] not in SITE]))); DONE=unary_union([Polygon(v['region']) for v in json.load(open('data/alley.json')).values()])     # 실제 모습으로 만든 골목은 충돌만 두고 바닥은 tools/alley 가 만든다
EDGE=unary_union([Polygon(q.exterior) for q in polys(city.buffer(4).buffer(-3.7))])     # 성채 바깥의 땅은 tools/street 가 만든다
for x in np.arange(0,300,3.):
    for y in np.arange(20,285,3.):
        c=box(x,y,x+3,y+3)
        if sh.contains(c) or not EDGE.intersects(c): continue
        c=c.intersection(EDGE).difference(inner_city); zf=lambda q:gr([v[:2] for v in q]); cap('ground',c.difference(DONE),zf,1); cap(None,c.intersection(DONE),zf,1)
# 성채 전체의 바깥 골목을 이어 걷는 길: 갈 수 있는 바닥에서 서로 먼 곳을 골라 차례로 잇는다
from skimage.graph import route_through_array
from scipy import ndimage as nd
g2=.25; nx,ny=int(270/g2),int(230/g2); cx,cy=np.meshgrid(15+(np.arange(nx)+.5)*g2,35+(np.arange(ny)+.5)*g2)
near=shapely.distance(allb,shapely.points(cx,cy)); hull=shapely.contains(shapely.concave_hull(allb,.12).intersection(EDGE.buffer(-.1)),shapely.points(cx,cy))
lab,m=nd.label((near>.30)&hull,np.ones((3,3))); size=nd.sum(np.ones_like(lab),lab,range(1,m+1)); big=lab==1+int(np.argmax(size)); print('골목 바닥',round(size.sum()*g2*g2),'m2, 이어진 부분',round(100*size.max()/size.sum(),1),'%')
ok=(near>.30)&big; lab,m=nd.label(ok,np.ones((3,3))); ok=lab==1+int(np.argmax(nd.sum(ok,lab,range(1,m+1)))); ii=np.argwhere(ok&(near>.55)); cs=[ii[0]]; far=np.full(len(ii),1e9)
for _ in range(23): far=np.minimum(far,np.hypot(*(ii-cs[-1]).T)); cs.append(ii[far.argmax()])
left=cs[1:]; order=[cs[0]]
while left: j=min(range(len(left)),key=lambda j:np.hypot(*(left[j]-order[-1]))); order.append(left.pop(j))
cost=np.where(ok,1+.3/near.clip(.3),-1.)
for i,(a,b) in enumerate(zip(order,order[1:])):
    q=route_through_array(cost,a,b,fully_connected=True)[0]; L=LineString([(cx[r],cy[r]) for r in q]).simplify(.05).segmentize(1.); route.append({'id':f'G{i+1:02d}','kind':'alley','pts':[[*c,float(z)] for c,z in zip(L.coords,gr(L.coords))]})
O.pop('stairs'); O.pop('inside'); flat=[]; index=[]
for (k,l,u),v in sorted(ROOM.items()): index.append({'id':k,'level':l,'home':u,'start':len(flat)//4,'count':len(v)//4}); flat+=v
def pack(name,v):      # 큰 파일은 압축해 저장한다. 그대로 두면 GitHub의 파일 하나 한도(100MB)에 가까워진다
    open(f'game/data/{name}.z','wb').write(zlib.compress(np.array(v,'<f4').tobytes(),6)); old=f'game/data/{name}.bin'; os.path.exists(old) and os.remove(old)
pack('inside',flat); json.dump(index,open('game/data/inside.json','w'))
os.makedirs('tools/graybox/work',exist_ok=True)      # 물건을 놓을 때 쓰는 방 모양(tools/interior/build.py)
json.dump({'edge':wkt(EDGE),'done':wkt(DONE),'city':wkt(city)},open('tools/graybox/work/street.json','w'))
json.dump({'homes':[{**h,'room':wkt(h['room'])} for h in HOMES],'roofs':ROOFS,'crossings':CROSS,'ladders':LADDERS,'others':[{'id':b['id'],'z':float(z),'ground':g1(q.centroid.coords[0]),'poly':wkt(q)} for (_,b),q,z in zip(CI,CTX,CT) if b['id'] not in SITE],'H':H,'T':T,'SL':SL,'SW':SW,'LA':LA,'LB':LB,'Z0':Z0,'houses':{k:{'shape':wkt(P[k]),'first':B0[k],'top':TI[k],'floor':BB[k][1],**({'at':[float(v) for v in SH[k][1:4]],'wide':wide(k),'landing':wkt(LD[k]),'shaft':wkt(SR[k]),'enter':{'area':wkt(ENTER[k][0]),'line':wkt(ENTER[k][1]),'door':float(ENTER[k][2]),'z':ENTER[k][3].tolist()}} if k in SH else {})} for k in P},
 'halls':[{'level':lv,'area':wkt(a),'line':wkt(L)} for lv,a,L in HALL],'bridges':[{'level':lv,'area':wkt(b)} for lv,b,_ in bridges]},open('tools/graybox/work/rooms.json','w'))
for g,v in FACADE.items(): np.array(v,'<f4').tofile(f'game/data/{g}_look.bin')
pack('collide',O.pop('collide'))
for g,v in O.items(): np.array(v,'<f4').tofile(f'game/data/{g}.bin')
json.dump({'h':H,'routes':[{**r,'pts':[[round(v,3) for v in q] for q in r['pts']]} for r in route]},open('game/data/route.json','w'),ensure_ascii=False)
with open('data/graybox_floors.csv','w',encoding='utf-8-sig') as f:
    f.write('id,쓴_층수,바닥_해발,옥상_해발,계단실,근거\n'); [f.write(f"{k},{N[k]},{BB[k][1]:.1f},{FL(TI[k]):.1f},{'있음' if k in SH else ''},추정\n") for k in P]
with open('data/city_heights.csv','w',encoding='utf-8-sig') as f:
    f.write('id,땅_해발,옥상_해발,쓴_층수,근거\n'); seen=set()
    for (i,b),q,z in zip(CI,CTX,CT):
        if b['id'] in seen or b['id'] in SITE: continue
        seen.add(b['id']); g=g1(q.centroid.coords[0]); f.write(f"{b['id']},{g:.1f},{z:.1f},{round((z-g)/H)},{'추정: 항공사진에서 잼' if b['id'] in PH else '추정: 고도 제한 아래 임시값'}\n")
kinds=lambda k:sum(r['kind']==k for r in route); print('계단실',kinds('stair'),'연결',kinds('link'),'골목 길',kinds('alley'),'다리',len(bridges),{g:len(v)//9 for g,v in O.items()})
if '--check' in sys.argv:      # 걷는 길에 남은 벽이 있는지 높이별 단면에서 확인
    for r in route:
        for (x0,y0,a),(x1,y1,b) in zip(r['pts'],r['pts'][1:]):
            q=LineString([(x0,y0),(x1,y1)]).buffer(.23)
            for k,p in P.items():
                if not p.intersects(q): continue
                for lo,hi,sec in SEC[k]:
                    if lo<min(a,b)+1.6 and hi>max(a,b)+.35 and sec.intersection(q).area>2e-3: print(r['id'],r.get('a',''),r.get('b',''),'벽',k,round(lo,2),round(hi,2),'길',round(a,2),[round(v,2) for v in(x0,y0,x1,y1)],round(sec.intersection(q).area,3))
