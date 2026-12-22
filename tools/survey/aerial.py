"""1989년 비스듬한 항공사진(ref/wm017.jpg)의 촬영 위치를 측량도와 맞춰 찾고, 바깥쪽 건물에 높이 자를 그린다.
결과는 work/ 에만 둔다(사진이 들어 있어 커밋하지 않음). 자를 눈으로 읽어 data/photo_heights.csv 에 적었다.
자의 눈금으로 한 층이 약 2.55m로 읽혀, 층수 = 읽은 높이 / 2.55 로 바꿨다. tools/survey 에서 실행."""
import csv,json,os
import numpy as np,cv2
from scipy.interpolate import RBFInterpolator
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Ro
from shapely.geometry import Polygon,Point
from shapely.ops import unary_union
D='../../data/'; os.makedirs('work',exist_ok=True)
R=np.array([(float(r['x']),float(r['y']),float(r['높이_m'])) for r in csv.DictReader(open(D+'ground_points.csv',encoding='utf-8-sig'))])
G=RBFInterpolator(R[:,:2],R[:,2],kernel='linear',smoothing=2,degree=1); gr=lambda x,y:float(G([[x,y]])[0])
# 사진 화소(u,v)와 측량도 좌표(x,y), 해발(None 은 땅 높이, 'r' 은 모르는 지붕 높이), 가로·세로 무게
P=[('남서 모서리',870,1302,83.5,57.7,8,1,1),('흰 건물 왼쪽',676,1218,64.13,85.58,None,1,1),('흰 건물 오른쪽',711,1245,67.63,80.18,None,1,1),('초록 건물 왼쪽',734,1257,70.99,78.2,None,1,1),('초록 건물 오른쪽',833,1288,80.65,67.6,None,1,1),
('북서 탑',238.6,985,23.48,144.08,None,1,.2),('남쪽 틈 왼쪽',1158,1112,140.6,82.6,None,1,1),('남쪽 틈 오른쪽',1172,1117,143.66,81.89,None,1,1),('남쪽 골목',1079.5,1161,123.5,76.4,None,1,1),('72번지',1679,726,265.87,141,None,1,1),('1번지',1714,717,280,151.5,None,1,1),
('농구장',1745,755,276.5,132.5,6.5,1,1),('아파트 지붕',740,262,175,288,'r',1,1),('아파트 밑',743,345,175,288,17.7,1,1)]
P=[(*a[:5],gr(a[3],a[4]) if a[5] is None else a[5],*a[6:]) for a in P]
V=np.array([760.4,8903.]); K=[(200,900),(960,1000),(1700,600)]   # 사진의 세로 모서리 91개가 모이는 점과 확인 자리
UV=np.array([a[1:3] for a in P],float); W=np.array([a[6:8] for a in P],float)
def proj(p,X):
    q=(np.asarray(X,float)-p[3:6])@Ro.from_euler('zxy',p[:3]).as_matrix().T; return np.c_[p[8]+p[6]*q[:,0]/q[:,2],p[9]+p[6]*q[:,1]/q[:,2]]
err=lambda p:proj(p,[[a[3],a[4],p[7] if a[5]=='r' else a[5]] for a in P])-UV
def res(p):
    d=Ro.from_euler('zxy',p[:3]).as_matrix()@np.array([0,0,-1.]); v=np.array([p[8]+p[6]*d[0]/d[2],p[9]+p[6]*d[1]/d[2]]); t=lambda w,m:np.degrees(np.arctan2(w[0]-m[0],w[1]-m[1]))
    return np.r_[(err(p)*W).ravel(),[20*((t(v,m)-t(V,m)+90)%180-90) for m in K],(p[8]-960)/150,(p[9]-724.5)/150]
def start(C,T,f):
    d=np.array(T)-C; d=d/np.linalg.norm(d); x=np.cross(d,[0,0,1]); x/=np.linalg.norm(x); return [*Ro.from_matrix(np.array([x,np.cross(d,x),d])).as_euler('zxy'),*C,f,50,960,724.5]
p=min((least_squares(res,start(np.array([150,140,10])+np.array([-330.,-587,467])*f/5443,[140,150,10],f),x_scale=[.02,.02,.02,20,20,20,200,3,50,50],loss='soft_l1',f_scale=6,max_nfev=3000) for f in(2000,4000,5500)),key=lambda s:s.cost).x
print('촬영 위치 x,y,해발:',np.round(p[3:6]).astype(int)); [print(a[0],'어긋남(화소)',np.round(e).astype(int)) for a,e in zip(P,err(p))]
a0=cv2.convertScaleAbs(cv2.imread('ref/wm017.jpg'),alpha=1.25,beta=12); B=json.load(open(D+'city.json'))['buildings']
U=unary_union([Polygon(b['poly']).buffer(.4,join_style='mitre') for b in B]).buffer(1.2).buffer(-1.6); ex=max(getattr(U,'geoms',[U]),key=lambda g:g.area).exterior
def ruler(name,x0,y0,x1,y1,f,west):
    a=cv2.resize(a0[y0:y1,x0:x1],None,fx=f,fy=f,interpolation=cv2.INTER_CUBIC); q=lambda u:(int((u[0]-x0)*f),int((u[1]-y0)*f))
    for b in B:
        c=[t for t in b['poly'] if ex.distance(Point(t))<1.3]
        if not c: continue
        m=np.mean(c,0)
        if not(m[1]<158 and m[0]<83 and m[1]<172-1.35*(m[0]-20) if west else m[1]<150 and m[0]>=83 and m[1]<68+.47*(m[0]-80)): continue
        u=proj(p,[[*m,gr(*m)+h] for h in range(0,46,5)]); cv2.line(a,q(u[0]),q(u[-1]),(0,255,255),1,cv2.LINE_AA)
        for i,w in enumerate(u): x,y=q(w); cv2.line(a,(x-5,y),(x+5,y),(80,80,255),2); cv2.putText(a,str(i*5),(x+6,y+4),0,.4,(80,80,255),1,cv2.LINE_AA)
        x,y=q(u[0]); cv2.putText(a,b['id'],(x-18,y+16),0,.45,(255,255,255),1,cv2.LINE_AA)
    cv2.imwrite(f'work/{name}.png',a)
for i,v in enumerate([(110,760,560,1180,3.6,1),(480,900,900,1330,3.6,1),(840,900,1260,1330,3.6,0),(1140,720,1500,1110,3.9,0),(1380,500,1760,880,3.9,0)]): ruler(f'ruler{i}',*v)
