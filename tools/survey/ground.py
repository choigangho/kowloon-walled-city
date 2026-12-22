"""1961년 1:600 측량도의 표고점(data/ground_points.csv)으로 건물별 땅 높이와 층수 상한을 계산한다.
결과: data/ground_buildings.csv. 표고점은 측량값, 건물 자리의 높이와 층수는 추정이다.
저장소 맨 위 폴더에서 실행: python3 tools/survey/ground.py (NumPy, SciPy, Shapely 필요)"""
import csv,json
import numpy as np
from scipy.interpolate import RBFInterpolator
from shapely.geometry import Polygon
H=2.7                      # 층 높이(m), 추정
CAP=(150*.3048,170*.3048)  # 공항 고도 제한(해발 m). 구역이 어느 쪽인지는 모름
R=list(csv.DictReader(open('data/ground_points.csv',encoding='utf-8-sig')))
xy=np.array([[float(r['x']),float(r['y'])] for r in R]); z=np.array([float(r['높이_m']) for r in R])
fit=lambda a,b:RBFInterpolator(a,b,kernel='linear',smoothing=2,degree=1)
f=fit(xy,z)
err=[abs(fit(np.delete(xy,i,0),np.delete(z,i))(xy[i:i+1])[0]-z[i]) for i in range(len(z))]
print(f'표고점 {len(z)}개, 하나씩 빼고 맞춘 오차: 중앙값 {np.median(err):.2f}m, 90% {np.quantile(err,.9):.2f}m, 최대 {max(err):.2f}m')
with open('data/ground_buildings.csv','w',encoding='utf-8-sig',newline='') as o:
    w=csv.writer(o); w.writerow(['id','땅_해발_m','층수상한_150ft','층수상한_170ft','근거'])
    for b in json.load(open('data/zone.json'))['buildings']:
        c=Polygon(b['poly']).buffer(0).centroid; g=float(f([[c.x,c.y]])[0])
        w.writerow([b['id'],f'{g:.1f}',*(int((h-g)/H) for h in CAP),'추정: 1961년 표고점 보간, 층 높이 2.7m'])
