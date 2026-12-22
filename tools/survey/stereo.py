"""1982년 10월 정사 항공사진 두 장(DOP1000: 낮은 비행, DOP5000: 약 10000ft)의 어긋남으로 지붕 높이를 잰다.

정사사진은 땅만 제자리에 놓으므로 높은 지붕은 사진기 바로 아래 점에서 멀어지는 쪽으로 밀린다.
밀린 거리 = (건물 자리 - 사진기 아래 점) x 높이 / (비행 높이 - 높이). 두 장은 사진기 자리가 달라 밀림도 다르다.
건물 윤곽을 높이마다 옮겨 보며 두 사진의 무늬가 같고 윤곽이 지붕 가장자리와 맞는 높이를 고른다.
ref/ 에 dop1000_1982.png, dop5000_1982.png(E837351 N821150 부터 600m)를 넣고 tools/survey 에서 실행한다.
`stereo.py fit` 은 사진기 자리를 다시 찾아 출력만 한다. 필요: numpy, scipy, shapely, opencv."""
import csv, json, sys
import cv2, numpy as np, shapely
from shapely.geometry import Polygon

G = .2                                   # 비교할 때 쓰는 화소 크기(m)
CAM = (429, 752, 1220), (180, -185, 3048)  # 두 사진의 사진기 아래 점(x, y)과 비행 높이. fit 으로 찾은 값. 3048 은 기록된 값
FLOOR = 3.1                              # 1989년 사진의 층수와 견줘 얻은 한 층 높이(지붕 난간과 높은 1층까지 나눠 담은 값)
HS = np.arange(2, 48.1, .25)
SKIP = {'E7-07': '맞배지붕의 낮은 건물', 'E7-07W': '담', 'H5-03': '공중변소', 'H6-16': '공중변소', 'E6-01': '낮은 건물', 'E6-04': '빈 땅', 'F6-04': '관아와 학교', 'F6-03': '한 층'}

def load(path, blur):
    n = int(600 / G); a = cv2.imread(path, 0)
    if a is None: sys.exit(path + ' 없음')
    a = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA if a.shape[0] > n else cv2.INTER_CUBIC)
    a = cv2.GaussianBlur(a, (0, 0), blur)
    e = cv2.createCLAHE(3, (12, 12)).apply(a).astype(np.float32)
    return a.astype(np.float32), e, cv2.Sobel(e, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(e, cv2.CV_32F, 0, 1) / 8

def at(img, x, y):
    return cv2.remap(img, ((x + 149) / G - .5).astype(np.float32), ((450 - y) / G - .5).astype(np.float32), cv2.INTER_LINEAR)

def buildings(path):
    out = []
    for b in json.load(open(path))['buildings']:
        p = Polygon(b['poly']).buffer(0)
        if p.geom_type != 'Polygon': p = max(p.geoms, key=lambda g: g.area)
        if p.area < 14 or p.buffer(-.4).is_empty: continue
        x0, y0, x1, y1 = p.bounds; X, Y = np.meshgrid(np.arange(x0, x1, .4), np.arange(y0, y1, .4))
        m = shapely.contains_xy(p.buffer(.6), X, Y); L = p.exterior; t = np.arange(0, L.length, .4)
        e, f, d = [np.array([L.interpolate((v + k) % L.length).coords[0] for v in t]) for k in (0, .2, -.2)]
        T = f - d; T /= np.linalg.norm(T, axis=1)[:, None] + 1e-6
        out.append(dict(id=b['id'], area=p.area, c=np.array(p.centroid.coords[0]), P=np.c_[X[m], Y[m]], e=e, n=np.c_[T[:, 1], -T[:, 0]]))
    return out

def shift(cam, c, h): return (c - np.array(cam[:2])) * (h / (cam[2] - h))[:, None]

def score(b, img, cam, hs=HS):
    """높이마다 (두 사진 무늬의 상관, 두 사진에서 윤곽이 가장자리와 맞는 정도의 합)"""
    v, edge = [], 0
    for (_, e, gx, gy), c, k in zip(img, cam, (40, 30)):
        s = shift(c, b['c'], hs)
        w = at(e, b['P'][None, :, 0] + s[:, :1], b['P'][None, :, 1] + s[:, 1:]); v.append(w - w.mean(1, keepdims=True))
        x, y = b['e'][None, :, 0] + s[:, :1], b['e'][None, :, 1] + s[:, 1:]
        edge = edge + np.minimum(np.abs(at(gx, x, y) * b['n'][:, 0] - at(gy, x, y) * b['n'][:, 1]) / k, 1).mean(1)
    return (v[0] * v[1]).sum(1) / np.sqrt((v[0] ** 2).sum(1) * (v[1] ** 2).sum(1) + 1), edge

def fit(bs, img):
    from scipy.optimize import minimize
    bs = [b for b in bs if b['area'] > 55 and b['id'] not in SKIP and sum(score(b, img, CAM)).max() > 1.15]; hs = np.arange(22, 48, .7)
    def f(v):
        v = v * 100; return -np.mean([sum(score(b, img, ((v[0], v[1], v[4]), (v[2], v[3], 3048)), hs)).max() for b in bs])
    x = np.array([*CAM[0][:2], *CAM[1][:2], CAM[0][2]]) / 100
    r = minimize(f, x, method='Nelder-Mead', options=dict(maxfev=230, initial_simplex=np.vstack([x, x + np.diag([.6, .6, .8, .8, .8])]), xatol=.02, fatol=1e-4))
    print('낮은 비행 사진 x, y / 높은 비행 사진 x, y / 낮은 비행 높이:', (r.x * 100).round(), '건물', len(bs))

def main():
    img = load('ref/dop1000_1982.png', 1.6), load('ref/dop5000_1982.png', 1.2)
    bs = buildings('../../data/city.json')
    if sys.argv[1:] == ['fit']: return fit(bs, img)
    dark = [np.percentile(i[0][1000:1950, 750:2100], 22) for i in img]; rows = []   # 그늘로 볼 밝기
    for b in bs:
        n, e = score(b, img, CAM); t = n + e; i = t.argmax(); h = HS[i]
        margin = t[i] - t[np.abs(HS - h) > 3].max()
        if b['id'] in SKIP or not 5 < h < 44 or n[i] < .45 or margin < .22 or abs(h - HS[n.argmax()]) > 1.6: continue
        lum = [np.median(at(im[0], *(b['P'] + shift(c, b['c'], np.array([h]))).T[:, None])) for im, c in zip(img, CAM)]
        if lum[0] < dark[0] or lum[1] < dark[1]: continue        # 그늘진 낮은 칸은 이웃 지붕의 가장자리에 잘못 맞는다
        if b['c'][0] > 246 and b['c'][1] > 128 or b['c'][0] > 232 and b['c'][1] > 190: continue            # 東正道 옆 임시 건물
        rows.append([b['id'], round(b['area'], 1), h, round(h / FLOOR), round(float(margin), 2), '추정: 1982년 정사사진 두 장의 어긋남에서 잼'])
    with open('../../data/ortho_heights.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(['id', '면적_m2', '땅에서_지붕_m', '층수_환산', '뚜렷함', '근거']); w.writerows(rows)
    print(len(rows), '칸 /', len(bs))

if __name__ == '__main__': main()
