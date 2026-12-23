"""1980년대 골목 지도(WM047)를 모형 좌표에 맞추고 붉은 점(계단)과 세모(입구)를 읽는다.

입력: tools/survey/ref/wm047.jpg(위키미디어 Streets_in_Kowloon_Walled_City.jpg. 저장소에는 없다)
결과: data/map_marks.csv

지도의 보라색 길 가운데 선을 모형의 골목 가운데 선에 겹친다. 처음에는 모서리 열 곳으로 대강 맞추고 가까운 선끼리
당기기를 되풀이한다. 맞춘 뒤 길의 어긋남은 중앙값 약 0.3m지만 길에서 먼 건물 안쪽은 1~3m 틀릴 수 있다.
지도에는 범례가 없다. 점을 계단, 세모를 입구로 읽은 것은 해석이다(docs/research.md 3절).
"""
import csv
import sys

import cv2
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union
from skimage.morphology import skeletonize

sys.path.insert(0, "tools/graybox")
from zone import buildings, city, dropped  # noqa: E402

SCALE, TOP = 4, 285  # 맞출 때 쓰는 그림: 1m에 4화소, 위쪽 끝의 y
# 지도 화소 x, y, 모형 x, y
CORNERS = np.array([(563, 330, 132.9, 169.7), (535, 475, 140.5, 138), (893, 393, 206.5, 191.3), (100, 190, 25, 151), (1065, 655, 275, 155), (150, 680, 83, 64), (985, 50, 198, 266), (100, 85, 28, 175), (393, 690, 150, 90), (700, 690, 208, 121)], float)

shapes = [(b["id"], Polygon(b["poly"]).buffer(0)) for b in buildings()]
done = unary_union([p for _, p in shapes])
for b in city():
    p = Polygon(b["poly"], b["holes"]).buffer(0)
    if b["id"] not in dropped() and p.intersection(done).area <= 0.5 * p.area:
        shapes.append((b["id"], p))

image = cv2.imread("tools/survey/ref/wm047.jpg")
hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
street = ((hsv[..., 0] > 130) & (hsv[..., 0] < 165) & (hsv[..., 1] > 45)).astype(np.uint8)
street[:, 1130:] = 0
street[:70] = 0
street = cv2.morphologyEx(cv2.morphologyEx(street, cv2.MORPH_OPEN, np.ones((3, 3))), cv2.MORPH_CLOSE, np.ones((7, 7)))
built = np.zeros((250 * SCALE + 40, 300 * SCALE), np.uint8)
for _, p in shapes:
    for g in getattr(p, "geoms", [p]):
        cv2.fillPoly(built, [((np.array(g.exterior.coords) - [0, TOP]) * [SCALE, -SCALE]).round().astype(np.int32)], 255)
closed = cv2.morphologyEx(built, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (30, 30)))
gap = cv2.morphologyEx(((closed > 0) & (built == 0)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3)))
drawn = np.argwhere(skeletonize(street > 0))[::3, ::-1].astype(float)
lanes = np.argwhere(skeletonize(gap > 0))[:, ::-1] / SCALE
lanes = np.c_[lanes[:, 0], TOP - lanes[:, 1]]
tree = cKDTree(lanes)


def plane(matrix):
    return lambda q: cv2.perspectiveTransform(np.array(q, float).reshape(-1, 1, 2), matrix)[:, 0]


def bent(q, r):
    spline = RBFInterpolator(q / 1000, r, kernel="thin_plate_spline", smoothing=0.003)
    return lambda q: spline(np.array(q, float) / 1000)


place = plane(cv2.findHomography(CORNERS[:, :2], CORNERS[:, 2:], cv2.RANSAC, 15.0)[0])
for turn in range(40):
    gaps, i = tree.query(place(drawn))
    near = gaps < max(1.2, 8 * 0.88**turn)
    if turn < 20:
        place = plane(cv2.findHomography(drawn[near], lanes[i[near]], 0)[0])
    else:
        some = np.flatnonzero(near)[::4]
        place = bent(drawn[some], lanes[i[some]])
print("길의 어긋남 중앙값", round(float(np.median(tree.query(place(drawn))[0])), 2), "m")

big = cv2.cvtColor(cv2.resize(image, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2HSV)
red = (((big[..., 0] > 166) | (big[..., 0] < 6)) & (big[..., 1] > 120) & (big[..., 2] > 95)).astype(np.uint8)
red = cv2.morphologyEx(red, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (10, 10)))  # 가는 선을 지운다
_, labels, stats, centres = cv2.connectedComponentsWithStats(red)
inside = unary_union([p for _, p in shapes]).buffer(7)
rows = []
for n in range(1, len(stats)):
    size = stats[n, 4]
    if not 110 <= size <= 520:
        continue
    x, y = place([centres[n] / 4])[0]
    here = Point(x, y)
    if not inside.contains(here):
        continue
    x0, y0, w, h = stats[n, :4]
    outline = max(cv2.findContours((labels[y0 : y0 + h, x0 : x0 + w] == n).astype(np.uint8), 0, 1)[0], key=cv2.contourArea)
    round_ = size / (np.pi * cv2.minEnclosingCircle(outline)[1] ** 2)
    away, name, shape = min(((p.distance(here), k, p) for k, p in shapes), key=lambda t: t[0])
    dot = size >= 340 and round_ >= 0.78 and away == 0 and shape.exterior.distance(here) > 0.3
    if dot or away < 3:
        rows.append(["점" if dot else "세모", round(float(x), 1), round(float(y), 1), name, round(float(away), 1)])
with open("data/map_marks.csv", "w", encoding="utf-8-sig", newline="") as f:
    csv.writer(f).writerows([["종류", "x", "y", "가까운_건물", "건물까지_m"], *sorted(rows)])
print({k: sum(r[0] == k for r in rows) for k in ("점", "세모")})
