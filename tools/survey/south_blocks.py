"""남쪽과 서쪽 동네의 집 한 채씩의 윤곽과 높이를 측량도와 항공사진에서 읽어 data/around/south_buildings.csv 를 만든다.

동쪽(x 0 이상)은 1987년 5월 측량도(11-NE-11A), 그 서쪽 x -84까지와 y -118 위는 1974년 측량도(180-NW-1).
더 서쪽은 도면이 없어 1982년 정사사진에서 읽은 거리 구획(BLOCKS)을 4.6m 남짓한 폭으로 나눈다(추정).
높이는 stereo.py 와 같은 방법으로 정사사진 두 장의 어긋남에서 재고, 흐리면 비워 둔다.
ref/ 에 원본 다섯 장을 넣고 저장소 맨 위에서 `python3 tools/survey/south_blocks.py` 로 실행한다. 필요: numpy scipy opencv shapely."""
import csv
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as nd
from shapely import contains_xy
from shapely.geometry import Polygon

REF = Path("tools/survey/ref")
S87 = ("HP1C-11NE11A-198705.tif", 0.063528, -45.19, 344.735)
S74 = ("T600-180NW01-197404.tif", 0.038113, -116.548, 299.493)


def sheet(source, x0, x1, y0, y1, erase=()):
    """검은 선으로 둘러싸인 칸마다 다각형 하나"""
    name, s, ox, oy = source
    a = cv2.imread(str(REF / name), 0)[int((oy - y1) / s):int((oy - y0) / s), int((x0 - ox) / s):int((x1 - ox) / s)] < 128
    a = nd.binary_closing(a, np.ones((3, 3)))
    for bx in erase:  # 도면 격자선
        a[int((y1 - bx[3]) / s):int((y1 - bx[2]) / s), int((bx[0] - x0) / s):int((bx[1] - x0) / s)] = False
    lab, n = nd.label(~a)
    area = np.bincount(lab.ravel(), minlength=n + 1) * s * s
    lab[~((area > 6) & (area < 3500))[lab]] = 0
    far, (i, j) = nd.distance_transform_edt(lab == 0, return_indices=True)
    grown = np.where(far < 0.42 / s, lab[i, j], 0)
    r = int(0.55 / s)
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    out = []
    for k, where in enumerate(nd.find_objects(lab), 1):
        if where is None:
            continue
        m = int(2 / s)
        v, u = (slice(max(q.start - m, 0), q.stop + m) for q in where)
        q = nd.binary_fill_holes(grown[v, u] == k).astype(np.uint8)
        q = cv2.morphologyEx(cv2.copyMakeBorder(q, r, r, r, r, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, ker)
        c = max(cv2.findContours(q, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
        c = cv2.approxPolyDP(c, 0.33 / s, True)[:, 0, :] - r
        if len(c) > 2:
            p = Polygon([(x0 + (a0 + u.start + 0.5) * s, y1 - (b0 + v.start + 0.5) * s) for a0, b0 in c]).buffer(0)
            out.append(max(getattr(p, "geoms", [p]), key=lambda g: g.area))
    return out


# 1982년 정사사진에서 읽은 구획: 북서, 북동, 남동, 남서 모서리(집의 앞줄). 가운데에 폭 2.6m 뒷골목이 있다
BLOCKS = [
    [(-174.5, -13), (-131.5, -13.5), (-137.5, -183.5), (-180, -183)],
    [(-116.5, -16), (-96.2, -16.5), (-101.5, -186), (-122, -185.5)],
    [(-93.6, -118.5), (-76.8, -118.5), (-79, -187), (-98.9, -186.5)],
    [(-91.5, -16.5), (-73.5, -17), (-76.8, -118), (-95, -118)],
    [(-59.5, -20.5), (-41.6, -21), (-43.5, -73.5), (-61, -73)],
    [(-61.8, -118.5), (-16.2, -118.5), (-18.4, -189), (-64.6, -188)],
    [(-183, -199), (-138, -201), (-143, -300), (-186, -300)],
    [(-121, -201), (-78.5, -202), (-80, -300), (-124, -300)],
    [(-63, -203), (-19, -204), (-22, -300), (-66, -300)],
]
MARKET = [(-122, -235), (-102, -235), (-102.5, -278), (-123, -278)]  # 큰 외지붕 한 채(1982년 정사사진)


def split(corners, rng):
    nw, ne, se, sw = map(np.array, corners)
    single = np.linalg.norm(ne - nw) < 24
    rows = [(nw, sw, ne, se)] if single else [
        (nw, sw, (nw + ne) / 2 - (1.3, 0), (sw + se) / 2 - (1.3, 0)), (ne, se, (nw + ne) / 2 + (1.3, 0), (sw + se) / 2 + (1.3, 0))]
    for a, b, c, d in rows:  # 앞줄 a-b, 뒷줄 c-d
        t, long = 0.0, np.linalg.norm(b - a)
        while t < 0.999:
            w = rng.choice([4.5, 4.7, 5.0, 9.2, 13.8], p=[0.33, 0.27, 0.2, 0.15, 0.05]) / long
            e = 1.0 if t + w * 1.6 > 1 else t + w
            yield Polygon([a + (b - a) * t, a + (b - a) * e, c + (d - c) * e, c + (d - c) * t])
            t = e


def ortho():
    """x -330~470, y -305~110 의 정사사진 두 장(0.2m 화소)"""
    def join(names, s, oy, west):
        a, b = (cv2.imread(str(REF / n), 0) for n in names)
        k = int((-west - 330) / s)
        y = slice(int((oy - 110) / s), int((oy + 305) / s))
        im = np.hstack([a[y, k:], b[y]])[:, :int(800 / s)]
        im = np.vstack([im, np.repeat(im[-1:], max(0, int(415 / s) - im.shape[0]), 0)])
        return cv2.resize(im, (4000, 2075), interpolation=cv2.INTER_AREA if s < 0.2 else cv2.INTER_CUBIC)
    return join(("82D11NW15B00.tif", "82D11NE11A00.tif"), 0.1, 300, -750), join(("82D11NWB00.tif", "82D11NEA00.tif"), 0.3, 2700, -3750)


# 사진기 아래 점(x, y)과 비행 높이. 집 40~60채로 찾은 값. 거리의 동쪽과 서쪽은 서로 다른 사진이다
CAMERA = {"동": ((489, -351, 1280), (186, -184, 3048)), "서": ((-212, -348, 1288), (143, -199, 3048))}


def heights(units):
    """집마다 (땅에서 지붕까지 m, 뚜렷함) 또는 None"""
    sys.path.insert(0, "tools/survey")
    import stereo

    def prepare(a, blur):
        a = cv2.GaussianBlur(a, (0, 0), blur)
        e = cv2.createCLAHE(3, (12, 12)).apply(a).astype(np.float32)
        return a, e, cv2.Sobel(e, cv2.CV_32F, 1, 0) / 8, cv2.Sobel(e, cv2.CV_32F, 0, 1) / 8

    low, high = ortho()
    pair = prepare(low, 1.6), prepare(high, 1.2)
    stereo.at = lambda im, x, y: cv2.remap(im, ((x + 330) / 0.2 - 0.5).astype(np.float32), ((110 - y) / 0.2 - 0.5).astype(np.float32), cv2.INTER_LINEAR)
    grid, out = np.arange(3, 46, 0.25), []
    for p in units:
        if p.area < 40 or p.centroid.y < -292:
            out.append(None)
            continue
        x0, y0, x1, y1 = p.bounds
        x, y = np.meshgrid(np.arange(x0, x1, 0.4), np.arange(y0, y1, 0.4))
        m, e, t = contains_xy(p.buffer(0.6), x, y), p.exterior, np.arange(0, p.exterior.length, 0.4)
        a, b, c = (np.array([e.interpolate((v + k) % e.length).coords[0] for v in t]) for k in (0, 0.2, -0.2))
        d = (b - c) / (np.linalg.norm(b - c, axis=1)[:, None] + 1e-6)
        item = {"c": np.array(p.centroid.coords[0]), "P": np.c_[x[m], y[m]], "e": a, "n": np.c_[d[:, 1], -d[:, 0]]}
        same, edge = stereo.score(item, pair, CAMERA["동" if p.centroid.x > -14 else "서"], grid)
        s = same + edge
        i = int(s.argmax())
        clear = float(s[i] - s[np.abs(grid - grid[i]) > 3].max())
        out.append((float(grid[i]), clear) if clear > 0.12 and same[i] > 0.35 else None)
    return out


def main():
    units = []
    for p in sheet(S87, -0.5, 412, -300.5, -20):
        units.append((p, "1987년 측량도"))
    for p in sheet(S74, -84.5, -12.2, -117.5, -18):
        if p.centroid.x > -62.5 and p.area < 400 and p.bounds[2] < -12.9:
            units.append((p, "1974년 측량도"))
    rng = np.random.default_rng(1974)
    market = Polygon(MARKET)
    units.append((market, "1982년 정사사진"))
    for b in BLOCKS:
        for p in split(b, rng):
            p = p.difference(market.buffer(1.0))
            for q in getattr(p, "geoms", [p]):
                if q.area > 20:
                    units.append((q, "추정: 구획만 1982년 정사사진에서 읽고 나눔"))
    tall = heights([p for p, _ in units])
    with open("data/around/south_buildings.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["번호", "윤곽", "면적_m2", "땅에서_지붕_m", "뚜렷함", "근거"])
        for i, (p, why) in enumerate(units):
            w.writerow([f"S{i + 1:03d}", " ".join(f"{x:.2f},{y:.2f}" for x, y in p.exterior.coords[:-1]), round(p.area, 1), *((round(tall[i][0], 1), round(tall[i][1], 2)) if tall[i] else ("", "")), why])
    print(len(units), "칸, 높이를 잰 칸", sum(t is not None for t in tall))


if __name__ == "__main__":
    main()
