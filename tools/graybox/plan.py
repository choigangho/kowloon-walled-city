"""data/zone.json 과 data/city.json 으로 회색 상자 모형을 만든다. 층수, 계단 자리, 연결 층은 모두 추정이다.
높이는 해발(m)이다. 땅은 1961년 표고점을 이어 만들고, 구역 건물의 바닥은 층 높이 간격의 같은 눈금(Z0+층*H)에 맞춘다.
결과: game/data/{walls,slabs,stairs,bridges,context,collide}.bin (삼각형 float32), route.json(검사용 길)"""
import json,math,heapq,sys
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from shapely import affinity
H=2.7; T=.2; SL,SW,LA,LB=3.0,1.7,.75,.7      # 층 높이, 바닥 두께, 계단실 길이·폭, 층계참
Z=json.load(open('data/zone.json')); P={b['id']:Polygon(b['poly']).buffer(0) for b in Z['buildings']}; R={b['id']:b['floors'] for b in Z['buildings']}
DOT={k.split(':')[1]:v for k,v in json.load(open('data/stair_dots.json')).items() if k.split(':')[1] in P}
DOT['B24']=DOT.pop('B22')   # B22는 계단실이 안 들어가서 같은 건물(益興二期)로 보이는 B24에 둔다
# 자세히 만들지 않은 나머지 성채 건물(data/city.json). 구역 건물과 겹치는 부분은 뺀다
CITY=json.load(open('data/city.json'))['buildings']; _zone=unary_union(list(P.values())); _near=_zone.buffer(.15,join_style='mitre'); CTX=[]; CI=[]
for i,b in enumerate(CITY):
    q=Polygon(b['poly'],b['holes']).buffer(0)
    if q.intersection(_zone).area>.5*q.area: continue
    q=q.difference(_near) if q.intersects(_near) else q
    for g in getattr(q,'geoms',[q]):
        if g.geom_type=='Polygon' and g.area>1.5: CTX.append(g); CI.append((i,b))
# 땅: 1961년 측량도의 표고점을 잇는다
import csv
from scipy.interpolate import RBFInterpolator
_g=[(float(r['x']),float(r['y']),float(r['높이_m'])) for r in csv.DictReader(open('data/ground_points.csv',encoding='utf-8-sig'))]
_rbf=RBFInterpolator(np.array(_g)[:,:2],np.array(_g)[:,2],kernel='linear',smoothing=2,degree=1); _gx,_gy=np.arange(-5,306.),np.arange(10,291.); _gz=_rbf(np.stack(np.meshgrid(_gx,_gy,indexing='ij'),-1).reshape(-1,2)).reshape(len(_gx),len(_gy))
def gr(pts):          # 1m 격자로 옮겨 두고 읽는다
    q=np.asarray(pts,float).reshape(-1,2)-(-5,10); i=np.clip(q.astype(int),0,(len(_gx)-2,len(_gy)-2)); u,v=(q-i).T; i,j=i.T
    return _gz[i,j]*(1-u)*(1-v)+_gz[i+1,j]*u*(1-v)+_gz[i,j+1]*(1-u)*v+_gz[i+1,j+1]*u*v
g1=lambda p:float(gr([p])[0])
CAP=45.7; mix=lambda i:(0,1,1,2,2,3,4)[i*37%101%7]      # 고도 제한(150피트)과 거기서 몇 층 모자란지. 바깥쪽 건물에서 잰 흩어짐을 본뜬 추정
LINK=[('L1',3,['B40','B25','B24','B15']),('L2',4,['B06','B05','B09','B11']),('L3',5,['B27','B28','B35']),('L4',4,['B08','B12']),('L5',3,['B13','B31']),('L6',5,['B07','B10'])]
PH={r['id']:int(r['층수']) for r in csv.DictReader(open('data/photo_heights.csv',encoding='utf-8-sig'))}
def top_of(i,b,q):     # 옥상 해발: 사진에서 잰 층수가 있으면 그것, 낮은 건물은 정한 층수, 나머지는 고도 제한 아래로 추정
    g=g1(q.centroid.coords[0])
    if b['id'] in PH: return g+PH[b['id']]*H
    if b['floors'][1]<=3: return g+(1+i%3)*H
    return g+max(4,int((CAP-g)/H)-mix(i)-(q.area<18))*H
CT=[top_of(i,b,q) for (i,b),q in zip(CI,CTX)]
allb=unary_union(list(P.values())+CTX)
def shaft(k):
    p=P[k]; q=p.buffer(-.15); d=Point(DOT[k]); c=list(p.minimum_rotated_rectangle.exterior.coords); a0=math.degrees(math.atan2(c[1][1]-c[0][1],c[1][0]-c[0][0])); best=None
    x0,y0,x1,y1=p.bounds
    for a in(a0,a0+90,a0+180,a0+270):
        for x in np.arange(x0,x1,.3):
            for y in np.arange(y0,y1,.3):
                cost=d.distance(Point(x,y))
                if best and cost>=best[0]: continue
                r=affinity.translate(affinity.rotate(box(-SL/2,-SW/2,SL/2,SW/2),a,origin=(0,0)),x,y)
                if not q.contains(r): continue
                e=np.array([math.cos(math.radians(a)),math.sin(math.radians(a))]); s=np.array([x,y])-e*(SL/2+.55)
                if not q.contains(Point(s).buffer(.5)): continue
                best=(cost,a,x,y,s)
    return best
SH={}
for k in DOT:
    b=shaft(k)
    if b is None: print('계단실 못 넣음',k); continue
    SH[k]=b
def loc(k,u,v):   # 계단실 안 좌표(u: 앞→뒤 0..SL, v: 왼쪽 음수)
    _,a,x,y,_s=SH[k]; r=math.radians(a); u-=SL/2; return (x+u*math.cos(r)-v*math.sin(r),y+u*math.sin(r)+v*math.cos(r))
quad=lambda k,u0,u1,v0,v1:Polygon([loc(k,u0,v0),loc(k,u1,v0),loc(k,u1,v1),loc(k,u0,v1)])
SR={k:quad(k,0,SL,-SW/2,SW/2) for k in SH}
# 길 찾기 격자
G=.25; X0,Y0=51.,111.; n=int(78/G); gx=X0+(np.arange(n)+.5)*G; gy=Y0+(np.arange(n)+.5)*G; XX,YY=np.meshgrid(gx,gy)
pts=shapely.points(XX,YY); inner=unary_union([p.buffer(-.75) for p in P.values()]); wall=unary_union(list(P.values()))
inn=shapely.contains(inner,pts); inw=shapely.contains(wall,pts); clear=shapely.distance(allb,pts)
sh_obs=shapely.distance(unary_union(list(SR.values())),pts)<.5; ctx=shapely.distance(unary_union(CTX),pts)<.6
def path(s,goal,ground=False):
    cost=np.where(inn,1.,np.where(inw,5.,4.)); bad=sh_obs|ctx
    if ground: cost=np.where(inn,1.,np.where(inw,5.,.5))
    ij=lambda p:(int((p[1]-Y0)/G),int((p[0]-X0)/G)); a=ij(s); t=None if goal is None else ij(goal)
    D={a:0.}; pr={}; hq=[(0.,a)]
    while hq:
        d,c=heapq.heappop(hq)
        if d>D[c]: continue
        if (t is None and clear[c]>.5) or c==t:
            o=[c]
            while c in pr: c=pr[c]; o.append(c)
            q=[(float(gx[j]),float(gy[i])) for i,j in o[::-1]]; q[0]=tuple(map(float,s))
            if t: q[-1]=tuple(map(float,goal))
            return list(LineString(q).simplify(.13).coords)
        for di in(-1,0,1):
            for dj in(-1,0,1):
                e=(c[0]+di,c[1]+dj)
                if e==c or not(0<=e[0]<n and 0<=e[1]<n): continue
                if bad[e] and e!=t and math.dist((gx[e[1]],gy[e[0]]),s)>.4 and not(t and math.dist((gx[e[1]],gy[e[0]]),goal)<.4): continue
                nd=d+math.hypot(di,dj)*cost[e]
                if nd<D.get(e,1e9): D[e]=nd; pr[e]=c; heapq.heappush(hq,(nd,e))
# --- 층 눈금: 구역 건물은 모두 Z0+층*H 에 바닥을 둔다. 맨 아래층만 높이를 2.2~3.2m로 바꿔 골목 높이에 맞추고, 남는 차이(최대 약 0.9m)는 문 안쪽 경사로로 잇는다 ---
GP={k:path(SH[k][4],None,True) for k in SH}
wallz=unary_union([p.buffer(-.05) for p in P.values()])
def door(k):           # 계단실에서 골목으로 완전히 나오는 지점까지의 길이
    L=LineString(GP[k]); s=np.arange(0,L.length,.1); i=[j for j,t in enumerate(s) if wallz.contains(L.interpolate(t))]; return L,min(L.length,s[max(i)]+.15 if i else .3)
DR={k:door(k) for k in SH}; DG={k:g1(L.interpolate(e).coords[0]) for k,(L,e) in DR.items()}
def base(z0,g):        # 골목 높이 g 에 맞는 첫 층 번호와 바닥 해발
    m=math.ceil((g+1.35-z0)/H); t=z0+m*H-g; return m-1,z0+m*H-min(3.2,max(2.2,t))
def rise(z0): return max(abs(g-base(z0,g)[1])/max(.3,DR[k][1]-min(.65,DR[k][1]*.4)) for k,g in DG.items())
Z0=float(min(np.arange(0,H,.05),key=rise)); FL=lambda l:Z0+l*H
BB={k:base(Z0,DG[k] if k in DG else g1(P[k].centroid.coords[0])) for k in P}; B0={k:v[0] for k,v in BB.items()}
BZ=lambda k,l:BB[k][1] if l==B0[k] else FL(l)      # 건물 k 의 l층 바닥 해발
# 옥상: 고도 제한 아래로. 위층으로 이어진 묶음은 옥상도 같은 높이로 둔다
TI={k:int((CAP-Z0)/H)-mix(int(k[1:])) for k in P}
for g,off in(('B08 B12 B11 B15 B18 B19 B14',1),('B27 B28 B35 B32 B36 B34 B29 B23 B21 B20 B33',2),('B07 B10 B09 B03',1),('B04 B05 B06',0)):
    for k in g.split(): TI[k]=int((CAP-Z0)/H)-off
N={k:TI[k]-B0[k] for k in P}; LV={}
for nm,_,bs in LINK: LV[nm]=max(B0[b] for b in bs if b in SH)+(3 if nm in('L3','L6') else 2)
print('눈금',round(Z0,2),'문앞 경사 최대',round(rise(Z0),2),'층수',min(N.values()),'~',max(N.values()),'연결 해발',{k:round(FL(v),1) for k,v in LV.items()})
void={k:[] for k in P}; bridges=[]; route=[]; ramps=[]     # void: (평면, 아래, 위)
def body_door(L):
    ins=unary_union([p.buffer(-.2) for p in P.values()]); out=L.difference(ins); body=L.buffer(.55).intersection(ins)
    d=unary_union([g.buffer(.5,cap_style='flat').union(Point(g.coords[0]).buffer(.4)).union(Point(g.coords[-1]).buffer(.4)) for g in getattr(out,'geoms',[out]) if g.length>.01]) if not out.is_empty else Polygon()
    return body.union(d)
def cut(poly,z0,z1):
    for k,p in P.items():
        v=poly.intersection(p)
        if v.area>.01: void[k].append((v,z0,z1))
from shapely.ops import substring
for k in SH:           # 땅에서 계단실까지
    L,e=DR[k]; zf=BB[k][1]; r=DG[k]-zf; s0=min(.65,e*.4); ns=max(1,int(np.ceil((e-s0)/.3))); area=body_door(L)
    zat=lambda t:zf+r*min(1,max(0,(t-s0)/(e-s0)))
    cut(area.intersection(substring(L,0,s0).buffer(.56)),zf,FL(B0[k]+1)-T); prof=[(0,zf)]
    for i in range(ns):
        t0,t1=s0+(e-s0)*i/ns,s0+(e-s0)*(i+1)/ns; g=substring(L,t0,t1); lo=min(zat(t0),zat(t1)); cut(area.intersection(g.buffer(.56)),lo-.1,lo+2.35); prof.append((t0,zat(t0)))
    prof.append((e,zat(e))); tail=[(t,g1(L.interpolate(t).coords[0])) for t in np.arange(e+.5,L.length,1.)]+[(L.length,g1(L.coords[-1]))] if L.length>e+.3 else []
    for t in np.arange(e,L.length,.5):       # 나머지 골목 구간에서 벽에 걸리는 모서리
        g=substring(L,t,min(L.length,t+.5)); z=g1(L.interpolate(t).coords[0]); cut(area.intersection(g.buffer(.56)),z-.15,z+2.35)
    vt=[(L.project(Point(c)),) for c in L.coords]; ts=sorted({round(t,3) for t,_ in prof+tail}|{round(v[0],3) for v in vt}); pz=np.array(prof+tail)
    end=min(L.length,e+.4); ramps.append((area.intersection(substring(L,0,end).buffer(.58,cap_style='flat').union(Point(L.coords[0]).buffer(.58))),L,pz))
    down=[[*L.interpolate(t).coords[0],float(np.interp(t,pz[:,0],pz[:,1]))] for t in ts]; pts=down[::-1]
    for l in range(B0[k],TI[k]):
        z=BZ(k,l); t=FL(l+1); pts+=[[*loc(k,LA/2,-SW/4),z],[*loc(k,SL-LB/2,-SW/4),(z+t)/2],[*loc(k,SL-LB/2,SW/4),(z+t)/2],[*loc(k,LA/2,SW/4),t]]
    pts.append([*map(float,SH[k][4]),FL(TI[k])]); route.append({'id':k,'kind':'stair','pts':pts})
    for l in range(B0[k],TI[k]):
        for q in(SR[k],Point(SH[k][4]).buffer(.55).intersection(P[k].buffer(-.12)),quad(k,-.6,.05,-SW/2+.1,SW/2-.1).intersection(P[k].buffer(-.12))): void[k].append((q,BZ(k,l),FL(l+1)-T))
    void[k].append((quad(k,LA,SL,-SW/2,SW/2),BB[k][1],FL(TI[k])))
for nm,_,bs in LINK:
    lv=LV[nm]; bs=[b for b in bs if b in SH]; done=[bs[0]]; left=bs[1:]
    while left:
        a,b=min(((a,b) for a in done for b in left),key=lambda t:math.dist(SH[t[0]][4],SH[t[1]][4])); q=path(SH[a][4],SH[b][4]); assert q,(a,b); L=LineString(q); area=body_door(L); cut(area,FL(lv),FL(lv+1)-T)
        low=unary_union([P[k] for k in P if TI[k]>=lv]); br=L.buffer(.6,cap_style='flat').union(area.difference(low)).difference(low.buffer(-.02))
        if br.area>.05: bridges.append((lv,br,L))
        route.append({'id':nm,'kind':'link','level':lv,'a':a,'b':b,'pts':[[*c,FL(lv)] for c in L.coords]}); done.append(b); left.remove(b)
# --- 형상 ---
O={g:[] for g in('walls','slabs','stairs','bridges','context','ground','collide')}
def tri(g,a,b,c,col=True):
    f=lambda p:(p[0]-90,p[2],-(p[1]-150)); t=[*f(a),*f(b),*f(c)]
    if g: O[g].extend(t)
    if col: O['collide'].extend(t)
def polys(g): return [p for p in getattr(g,'geoms',[g]) if p.geom_type=='Polygon' and p.area>=1e-5]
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
def solid(k):          # 건물에서 빈 곳을 뺀 높이별 단면
    p=P[k]; lo=min(gr([c[:2] for c in p.exterior.coords]).min(),BB[k][1])-.8; hi=FL(TI[k]); zs=sorted({round(z,3) for _,a,b in void[k] for z in(a,b) if lo<z<hi}|{round(lo,3),round(hi,3)}); out=[]
    for a,b in zip(zs,zs[1:]):
        v=[q for q,x,y in void[k] if x<b-1e-3 and y>a+1e-3]; u=unary_union(v).buffer(.03,join_style='mitre').buffer(-.02,join_style='mitre') if v else Polygon()
        d=p.difference(u); out.append((a,b,d.buffer(-.02,join_style='mitre').buffer(.02,join_style='mitre') if v else p))
    return out
SEC={k:solid(k) for k in P}
for k,sec in SEC.items():
    for i,(a,b,q) in enumerate(sec):
        sides('walls',q,a,b); up=sec[i+1][2] if i+1<len(sec) else Polygon(); dn=sec[i-1][2] if i else Polygon()
        cap('slabs',q.difference(up),b,1); cap('slabs',q.difference(dn),a,0)
RG=Polygon()
for rg,L,pz in ramps:  # 문에서 계단실까지의 바닥: 길을 따라 높이가 이어지는 면
    rg=rg.difference(RG); RG=RG.union(rg); x0,y0,x1,y1=rg.bounds; zf=lambda q:np.interp([L.project(Point(v[:2])) for v in q],pz[:,0],pz[:,1])
    for x in np.arange(x0,x1,.25):
        for y in np.arange(y0,y1,.25): cap('slabs',rg.intersection(box(x,y,x+.25,y+.25)),zf,1)
roofs={}
for k in P: roofs.setdefault(TI[k],[]).append(k)
for lv,ks in roofs.items():       # 난간: 높이가 같은 옥상끼리는 트고 바깥 가장자리만 막는다
    u=unary_union([P[k].buffer(.13,join_style='mitre') for k in ks]).buffer(-.13,join_style='mitre'); hi=unary_union([P[k] for k in P if TI[k]>lv])
    prism('walls',u.difference(u.buffer(-.12)).difference(hi),FL(lv),FL(lv)+1.0)
    for k in ks:
        if k in SH: prism('walls',quad(k,LA,SL+.1,-SW/2-.1,SW/2+.1).difference(quad(k,0,SL,-SW/2,SW/2)),FL(lv),FL(lv)+1.0)
for k in SH:
    for l in range(B0[k],TI[k]):
        z=BZ(k,l); h=FL(l+1)-z
        for v0,v1,u0,u1,za,zb in((-SW/2,-.04,LA,SL-LB,z,z+h/2),(.04,SW/2,SL-LB,LA,z+h/2,z+h)):
            m=7
            for i in range(m):
                a=u0+(u1-u0)*i/m; b=u0+(u1-u0)*(i+1)/m; prism('stairs',quad(k,min(a,b),max(a,b),v0,v1),za+(zb-za)*i/m-.04,za+(zb-za)*(i+1)/m,False)
            A,B,C,Dd=loc(k,u0,v0),loc(k,u1,v0),loc(k,u1,v1),loc(k,u0,v1)
            for d in(0,-.16):
                tri('stairs' if d else None,(*A,za+d),(*B,zb+d),(*C,zb+d)); tri('stairs' if d else None,(*A,za+d),(*C,zb+d),(*Dd,za+d))
        prism('stairs',quad(k,SL-LB,SL,-SW/2,SW/2),z+h/2-.12,z+h/2); prism('stairs',quad(k,LA,SL-LB,-.04,.04),z,z+h-T,True)
for lv,b,L in bridges:
    z=FL(lv); prism('bridges',b,z-T,z); side=b.difference(L.buffer(.5,cap_style='flat')).difference(L.buffer(.49)); prism('bridges',side,z,z+1.0)
# 측량도에 덮인 통로로 표시된 네 곳: 1층 위를 막는다
city=unary_union(list(P.values())+CTX)
for r in csv.DictReader(open('data/alleys.csv',encoding='utf-8-sig')):
    if r['덮임']=='덮임':
        l=LineString([(float(r['시작_x']),float(r['시작_y'])),(float(r['끝_x']),float(r['끝_y']))]); top={'S13':4,'S14':4,'S15':3,'S16':3}[r['id']]; g=gr(l.coords)
        prism('slabs',l.buffer(float(r['폭_중앙값_m'])*.62,cap_style='flat').difference(city),float(g.max())+2.5,min([float(g.mean())+top*H-T]+[FL(lv)-T for lv,b,_ in bridges if b.distance(l)<1.5]))
for q,z in zip(CTX,CT): prism('context',q,float(gr([c[:2] for c in q.exterior.coords]).min())-.8,z)
# 땅: 건물이 없는 곳만 3m 칸으로 나눠 표고를 입힌다
sh=shapely.prepared.prep(city); inner_city=city.buffer(-.03).union(RG)
for x in np.arange(0,300,3.):
    for y in np.arange(20,285,3.):
        c=box(x,y,x+3,y+3)
        if sh.contains(c): continue
        cap('ground',c.difference(inner_city) if sh.intersects(c) else c,lambda q:gr([v[:2] for v in q]),1)
# 성채 전체의 바깥 골목을 이어 걷는 길: 갈 수 있는 바닥에서 서로 먼 곳을 골라 차례로 잇는다
from skimage.graph import route_through_array
from scipy import ndimage as nd
g2=.25; nx,ny=int(270/g2),int(230/g2); cx,cy=np.meshgrid(15+(np.arange(nx)+.5)*g2,35+(np.arange(ny)+.5)*g2)
near=shapely.distance(allb,shapely.points(cx,cy)); hull=shapely.contains(shapely.concave_hull(allb,.12),shapely.points(cx,cy))
lab,m=nd.label((near>.36)&hull,np.ones((3,3))); size=nd.sum(np.ones_like(lab),lab,range(1,m+1)); big=lab==1+int(np.argmax(size)); print('골목 바닥',round(size.sum()*g2*g2),'m2, 이어진 부분',round(100*size.max()/size.sum(),1),'%')
ok=(near>.42)&big; lab,m=nd.label(ok,np.ones((3,3))); ok=lab==1+int(np.argmax(nd.sum(ok,lab,range(1,m+1)))); ii=np.argwhere(ok); cs=[ii[0]]; far=np.full(len(ii),1e9)
for _ in range(23): far=np.minimum(far,np.hypot(*(ii-cs[-1]).T)); cs.append(ii[far.argmax()])
left=cs[1:]; order=[cs[0]]
while left: j=min(range(len(left)),key=lambda j:np.hypot(*(left[j]-order[-1]))); order.append(left.pop(j))
cost=np.where(ok,1+.3/near.clip(.3),-1.)
for i,(a,b) in enumerate(zip(order,order[1:])):
    q=route_through_array(cost,a,b,fully_connected=True)[0]; L=LineString([(cx[r],cy[r]) for r in q]).simplify(.05).segmentize(1.); route.append({'id':f'G{i+1:02d}','kind':'alley','pts':[[*c,float(z)] for c,z in zip(L.coords,gr(L.coords))]})
for g,v in O.items(): np.array(v,'<f4').tofile(f'game/data/{g}.bin')
json.dump({'h':H,'routes':[{**r,'pts':[[round(v,3) for v in q] for q in r['pts']]} for r in route]},open('game/data/route.json','w'),ensure_ascii=False)
with open('data/graybox_floors.csv','w',encoding='utf-8-sig') as f:
    f.write('id,쓴_층수,바닥_해발,옥상_해발,계단실,근거\n'); [f.write(f"{k},{N[k]},{BB[k][1]:.1f},{FL(TI[k]):.1f},{'있음' if k in SH else ''},추정\n") for k in P]
with open('data/city_heights.csv','w',encoding='utf-8-sig') as f:
    f.write('id,땅_해발,옥상_해발,쓴_층수,근거\n'); seen=set()
    for (i,b),q,z in zip(CI,CTX,CT):
        if b['id'] in seen: continue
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
