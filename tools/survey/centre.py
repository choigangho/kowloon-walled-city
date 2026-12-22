"""구역 건물의 벽을 1987년 도면에 그린 선의 가운데로 옮길 거리를 재고, 같은 벽을 1974년 도면에서도 찾아 비교한다.

처음 윤곽(data/zone.json)은 굵은 선의 안쪽 가장자리에서 뽑아 골목이 실제 도면보다 넓었다.
tools/survey/ref/에 survey.png(1987년 5월판)와 s1974.png(1974년 4월판, 1:600)를 넣고 저장소 맨 위에서 실행한다.
결과: data/edge_offsets.csv. 변 번호는 zone.json 꼭짓점 순서이고 바깥쪽이 +이다.
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as nd
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

Image.MAX_IMAGE_PIXELS = None
REF = Path(__file__).parent / "ref"
STEP = 0.02


def sheet(name):
    image = nd.gaussian_filter(np.asarray(Image.open(REF / name).convert("L")).astype(np.float32), 1.2)
    scale = 300 / image.shape[1]
    return lambda p: nd.map_coordinates(image, [(300 - p[:, 1]) / scale, (p[:, 0] - 0.995) / scale], order=1, mode="nearest") < 128


def lines(sample, at, normal, low, high):
    """벽에 수직으로 훑어 만난 선들의 (가운데, 굵기)."""
    t = np.arange(low, high, STEP)
    dark = sample(np.array(at) + t[:, None] * np.array(normal))
    label, _ = nd.label(dark)
    return [((s.start + s.stop) / 2 * STEP + low, (s.stop - s.start) * STEP) for (s,) in nd.find_objects(label)]


new, old = sheet("survey.png"), sheet("s1974.png")
zone = json.load(open("data/zone.json"))["buildings"]
shapes = {b["id"]: Polygon(b["poly"]).buffer(0) for b in zone}
rows, normals = [], []
for b in zone:
    poly = b["poly"]
    sign = 1 if Polygon(poly).exterior.is_ccw else -1
    others = unary_union([s for k, s in shapes.items() if k != b["id"]])
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        length = math.dist(p, q)
        if length < 0.4:
            continue
        d = ((q[0] - p[0]) / length, (q[1] - p[1]) / length)
        n = (d[1] * sign, -d[0] * sign)
        a87, a74, total = [], [], 0
        for t in np.arange(min(0.35, length / 3), length - min(0.3, length / 3), 0.2):
            at = (p[0] + d[0] * t, p[1] + d[1] * t)
            total += 1
            if any(others.contains(Point(at[0] + n[0] * g, at[1] + n[1] * g)) for g in (0.1, 0.3, 0.55)):
                continue
            hit = [c for c, w in lines(new, at, n, -0.5, 1.1) if 0.35 < w < 0.85 and -0.15 < c < 0.75]
            if not hit:
                continue
            a87.append(hit[0])
            past = [c for c, w in lines(old, at, n, -1.0, 1.6) if 0.12 < w < 0.4]
            if past:
                a74.append(min(past, key=lambda c: abs(c - hit[0])) - hit[0])
        if len(a87) < max(2, total * 0.35):
            continue
        move = float(np.median(a87))
        past = f"{np.median(a74):.2f}" if len(a74) > len(a87) / 2 else ""
        normals.append(n)
        rows.append([b["id"], i, f"{length:.1f}", f"{move:.2f}", past])
# 두 도면은 좌표가 조금 어긋난다. 벽 전체에 공통인 밀림과 굵기 차이를 빼고 남은 것만 벽의 차이로 본다.
seen = [i for i, r in enumerate(rows) if r[4]]
A = np.array([(*normals[i], 1) for i in seen])
y = np.array([float(rows[i][4]) for i in seen])
good = np.abs(y) < 0.7
for _ in range(5):
    fit = np.linalg.lstsq(A[good], y[good], rcond=None)[0]
    good = np.abs(y - A @ fit) < 0.35
print("도면 사이 밀림(동, 북)과 굵기 차이", fit.round(2))
for i, v in zip(seen, y - A @ fit):
    rows[i][4] = f"{v:.2f}"
with open("data/edge_offsets.csv", "w", encoding="utf-8") as f:
    f.write("건물,변,길이_m,옮길_거리_m,1974년_벽과의_차이_m\n")
    f.writelines(",".join(map(str, r)) + "\n" for r in rows)
move = np.array([float(r[3]) for r in rows])
past = np.array([float(r[4]) for r in rows if r[4]])
print("변", len(rows), "옮길 거리 중앙값", np.median(move), "범위", move.min(), move.max())
print("1974년과 비교한 변", len(past), "0.3m 안", int((abs(past) <= 0.3).sum()), "넘는 변", [(r[0], r[1], r[2], r[4]) for r in rows if r[4] and abs(float(r[4])) > 0.3])
