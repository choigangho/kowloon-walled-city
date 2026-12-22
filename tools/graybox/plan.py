"""data/zone.json 으로 회색 상자 모형을 만든다. 층수, 계단 자리, 연결 층은 모두 추정이다.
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
CITY=json.load(open('data/city.json'))['buildings']; _zone=unary_union(list(P.values())); _near=_zone.buffer(.15,join_style='mitre'); CTX=[]; CN=[]
for i,b in enumerate(CITY):
    q=Polygon(b['poly'],b['holes']).buffer(0)
    if q.intersection(_zone).area>.5*q.area: continue
    q=q.difference(_near) if q.intersects(_near) else q
    for g in getattr(q,'geoms',[q]):
        if g.geom_type=='Polygon' and g.area>1.5: CTX.append(g); CN.append(b['floors'][0]+i*7%(b['floors'][1]-b['floors'][0]+1))
# 층수: 범위 안에서 정한다. 같은 묶음은 옥상이 이어지게 같은 층수로 둔다.
N={k:R[k][0]+(int(k[1:])*7)%(R[k][1]-R[k][0]+1) for k in P}
for g,n in(('B08 B12 B11 B15 B18 B19 B14',11),('B27 B28 B35 B32 B36 B34 B29 B23 B21 B20 B33',10),('B07 B10 B09 B03',11),('B04 B05 B06',12)):
    for k in g.split(): N[k]=min(max(n,R[k][0]),R[k][1])
LINK=[('L1',3,['B40','B25','B24','B15']),('L2',4,['B06','B05','B09','B11']),('L3',5,['B27','B28','B35']),('L4',4,['B08','B12']),('L5',3,['B13','B31']),('L6',5,['B07','B10'])]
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
void={k:{} for k in P}; bridges=[]; route=[]
def carve(q,lv,name):
    L=LineString(q)
    ins=unary_union([p.buffer(-.2) for p in P.values()]); out=L.difference(ins)
    body=L.buffer(.55).intersection(ins); door=unary_union([g.buffer(.5,cap_style='flat').union(Point(g.coords[0]).buffer(.4)).union(Point(g.coords[-1]).buffer(.4)) for g in getattr(out,'geoms',[out]) if g.length>.01]) if not out.is_empty else Polygon()
    for k,p in P.items():
        if lv>=N[k]: continue
        v=body.union(door).intersection(p)
        if v.area>.01: void[k].setdefault(lv,[]).append(v)
    if lv: 
        low=unary_union([P[k] for k in P if N[k]>lv or N[k]==lv]); b=L.buffer(.6,cap_style='flat').union(door).difference(low.buffer(-.02))
        if b.area>.05: bridges.append((lv,b,L,low))
for k in SH:
    q=path(SH[k][4],None,True); carve(q,0,k); route.append({'id':k,'kind':'stair','ground':q,'floors':N[k],'start':list(map(float,SH[k][4])),'st':[loc(k,LA/2,-SW/4),loc(k,SL-LB/2,-SW/4),loc(k,SL-LB/2,SW/4),loc(k,LA/2,SW/4)],'mid':loc(k,LA/2,0)})
for nm,lv,bs in LINK:
    bs=[b for b in bs if b in SH]
    done=[bs[0]]; left=bs[1:]
    while left:
        a,b=min(((a,b) for a in done for b in left),key=lambda t:math.dist(SH[t[0]][4],SH[t[1]][4])); q=path(SH[a][4],SH[b][4]); assert q,(a,b); carve(q,lv,nm); route.append({'id':nm,'kind':'link','level':lv,'a':a,'b':b,'path':q}); done.append(b); left.remove(b)
for k in SH:
    for lv in range(N[k]): void[k].setdefault(lv,[]).extend([SR[k],Point(SH[k][4]).buffer(.55).intersection(P[k].buffer(-.12)),quad(k,-.6,.05,-SW/2+.1,SW/2-.1).intersection(P[k].buffer(-.12))])
# --- 형상 ---
O={g:[] for g in('walls','slabs','stairs','bridges','context','collide')}
def tri(g,a,b,c,col=True): 
    f=lambda p:(p[0]-90,p[2],-(p[1]-150)); t=[*f(a),*f(b),*f(c)]
    if g: O[g].extend(t)
    if col: O['collide'].extend(t)
def prism(g,poly,z0,z1,col=True):
    for p in getattr(poly,'geoms',[poly]):
        if p.geom_type!='Polygon' or p.area<.004: continue
        p=shapely.geometry.polygon.orient(p,1)
        for t in shapely.constrained_delaunay_triangles(p).geoms:
            t=shapely.geometry.polygon.orient(t,1); a,b,c=list(t.exterior.coords)[:3]
            tri(g,(*a,z1),(*b,z1),(*c,z1),col); tri(g,(*a,z0),(*c,z0),(*b,z0),col)
        for r in(p.exterior,*p.interiors):
            q=list(r.coords)
            for a,b in zip(q,q[1:]): tri(g,(*a,z0),(*b,z0),(*b,z1),col); tri(g,(*a,z0),(*b,z1),(*a,z1),col)
roofs={}   # vs 를 조금 넓혔다 줄여 틈에 남는 얇은 벽을 없앤다
for k,p in P.items():
    vs={l:unary_union(v).buffer(.03,join_style='mitre').buffer(-.02,join_style='mitre') for l,v in void[k].items()}; hole=quad(k,LA,SL,-SW/2,SW/2) if k in SH else Polygon()
    if not vs: prism('walls',p,0,N[k]*H)
    else:
        l=0
        while l<N[k]:
            if l not in vs and k not in SH:
                m=l
                while m<N[k] and m not in vs: m+=1
                prism('walls',p,l*H,m*H); l=m; continue
            prism('walls',p.difference(vs[l]).buffer(-.02,join_style='mitre').buffer(.02,join_style='mitre'),l*H,(l+1)*H-T); prism('slabs',p.difference(hole),(l+1)*H-T,(l+1)*H); l+=1
    roofs.setdefault(N[k],[]).append(k)
for lv,ks in roofs.items():       # 난간: 높이가 같은 옥상끼리는 트고 바깥 가장자리만 막는다
    u=unary_union([P[k].buffer(.13,join_style='mitre') for k in ks]).buffer(-.13,join_style='mitre'); hi=unary_union([P[k] for k in P if N[k]>lv])
    prism('walls',u.difference(u.buffer(-.12)).difference(hi),lv*H,lv*H+1.0)
    br=[b for l,b,_,_ in bridges if l==lv]
    for k in ks:
        if k in SH: prism('walls',quad(k,LA,SL+.1,-SW/2-.1,SW/2+.1).difference(quad(k,0,SL,-SW/2,SW/2)),lv*H,lv*H+1.0)
for k in SH:
    for l in range(N[k]):
        z=l*H
        for v0,v1,u0,u1,za,zb in((-SW/2,-.04,LA,SL-LB,z,z+H/2),(.04,SW/2,SL-LB,LA,z+H/2,z+H)):
            m=7
            for i in range(m):
                a=u0+(u1-u0)*i/m; b=u0+(u1-u0)*(i+1)/m; prism('stairs',quad(k,min(a,b),max(a,b),v0,v1),za+(zb-za)*i/m-.04,za+(zb-za)*(i+1)/m,False)
            A,B,C,Dd=loc(k,u0,v0),loc(k,u1,v0),loc(k,u1,v1),loc(k,u0,v1)
            for d in(0,-.16):
                tri('stairs' if d else None,(*A,za+d),(*B,zb+d),(*C,zb+d)); tri('stairs' if d else None,(*A,za+d),(*C,zb+d),(*Dd,za+d))
        prism('stairs',quad(k,SL-LB,SL,-SW/2,SW/2),z+H/2-.12,z+H/2)
        prism('stairs',quad(k,LA,SL-LB,-.04,.04),z,z+H-T,True) if l<N[k] else None
for lv,b,L,low in bridges:
    z=lv*H; prism('bridges',b,z-T,z); side=b.difference(L.buffer(.5,cap_style='flat')).difference(L.buffer(.49)); prism('bridges',side,z,z+1.0)
# 측량도에 덮인 통로로 표시된 네 곳: 1층 위를 막는다
import csv
free=lambda g:g.difference(unary_union(list(P.values())+CTX))
for r in csv.DictReader(open('data/alleys.csv',encoding='utf-8-sig')):
    if r['덮임']=='덮임':
        l=LineString([(float(r['시작_x']),float(r['시작_y'])),(float(r['끝_x']),float(r['끝_y']))]); top={'S13':4,'S14':4,'S15':3,'S16':3}[r['id']]
        prism('slabs',free(l.buffer(float(r['폭_중앙값_m'])*.62,cap_style='flat')),H,top*H-T if top<4 else top*H-T)
for q,m in zip(CTX,CN): prism('context',q,0,m*H)
prism('slabs',box(0,20,300,285),-.3,0)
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
    q=route_through_array(cost,a,b,fully_connected=True)[0]; route.append({'id':f'G{i+1:02d}','kind':'link','level':0,'a':'골목','b':'골목','path':list(LineString([(cx[r],cy[r]) for r in q]).simplify(.05).coords)})
for g,v in O.items(): np.array(v,'<f4').tofile(f'game/data/{g}.bin')
json.dump({'h':H,'routes':route},open('game/data/route.json','w'),ensure_ascii=False)
with open('data/graybox_floors.csv','w',encoding='utf-8-sig') as f:
    f.write('id,쓴_층수,계단실,근거\n'); [f.write(f"{k},{N[k]},{'있음' if k in SH else ''},추정\n") for k in P]
print('계단실',len(SH),'연결',sum(r['kind']=='link' and r['level']>0 for r in route),'골목 길',sum(r['kind']=='link' and r['level']==0 for r in route),'다리',len(bridges),{g:len(v)//9 for g,v in O.items()})
if '--check' in sys.argv:      # 길에 남은 벽이 있는지 평면에서 확인
    for r in route:
        lv=r.get('level',0); q=LineString(r.get('path') or r['ground']); 
        for k,p in P.items():
            if lv<N[k]:
                s=p.difference(unary_union(void[k].get(lv,[])) if lv in void[k] else Polygon()).intersection(q.buffer(.24))
                if s.area>1e-4: print(r['id'],r.get('a'),r.get('b'),'벽',k,round(s.area,3),[round(v,2) for v in s.bounds],'길 시작',[round(v,2) for v in q.coords[0]])
        c=unary_union(CTX).intersection(q.buffer(.24)).area
        if c>1e-4: print(r['id'],'배경 건물',c)
