"""天后廟와 앞마당을 만든다. plan.py 다음에 실행한다.

입력: data/temple.json. 결과: game/data/temple.bin, temple.json, temple_collide.bin, route.json의 T01
"""
import json
import math
import sys

import numpy as np
import shapely
from shapely.geometry import Point, Polygon

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from shapes import IRON, WHITE, WOOD, block, door, gable, litter, place, quad, rng, rod, roof, save, setup, solid, steps, tri, turn, wall, way, window, world  # noqa: E402

conf = json.load(open("data/temple.json"))
setup(conf)
site = Polygon(conf["터"])
C, F, R = conf["바닥"]["마당"], conf["바닥"]["사당"], conf["바닥"]["뒤"]
EAVE, RIDGE, NET = conf["처마"], conf["용마루"], conf["철망"]
RED, GOLD, DARK = (0.36, 0.035, 0.025), (0.62, 0.40, 0.09), (0.12, 0.10, 0.09)
W0, W1, W2, W3 = 0.12, 1.15, 5.5, 6.9  # 서쪽 곁방, 본채 서쪽 벽과 동쪽 벽, 동쪽 곁방


def flat(kind, u0, u1, v0, v1, z, color=WHITE):
    """터 모양에 맞춰 자른 평평한 바닥. 옆 건물 밑으로 조금 넣어 틈을 없앤다."""
    for v in np.arange(v0, v1 - 0.01, 1.5):
        cell = site.buffer(0.3, join_style="mitre").intersection(shapely.box(u0, v, u1, min(v + 1.5, v1)))
        for t in shapely.constrained_delaunay_triangles(cell).geoms:
            c = [q[:2] for q in t.exterior.coords[:3]]
            tri(kind, [(*q, z) for q in c], c, color, True, (0, 0, 1))


# --- 바닥 ----------------------------------------------------------------------
flat("paving", -2, 8, -9.05, 0.2, C)
flat("floor_brick", W0, W3, 0.0, 6.8, F, (0.85, 0.8, 0.76))
for u0, u1, v0, v1 in ((-2, 8, 6.9, 9.2), (-2, W1, 3.95, 6.9), (W2, 8, 4.25, 6.9)):  # 뒤와 양옆의 좁은 마당
    flat("paving", u0, u1, v0, v1, R, (0.6, 0.6, 0.58))
steps(1.9, 4.75, -0.12, C, F, -1)
block("granite", W0, 1.9, -0.45, 0.0, C - 0.3, F)
block("granite", 4.75, W3, -0.45, 0.0, C - 0.3, F)

# --- 본채와 곁방 ------------------------------------------------------------------
wall("brick", "u", 0.0, W1, W2, F - 0.5, EAVE, [(2.5, 4.15, F, F + 2.5)], inner={"N": 0.5})
wall("brick", "u", 6.8, W1, W2, F - 0.5, EAVE, inner={"S": 0.45})
for u, face in ((W1, "E"), (W2, "W")):
    wall("brick", "v", u, 0.0, 6.8, F - 0.5, EAVE, [(1.0, 1.85, F, F + 2.05)], inner={face: 0.5})
    gable("brick", "v", u, -0.1, 6.9, EAVE, RIDGE + 0.05)
roof("tile", "u", W1 - 0.1, W2 + 0.1, 0.0, 6.8, EAVE, RIDGE, 0.55)
for a, b, end in ((W0, W1, 3.9), (W2, W3, 4.2)):
    mid = (a + b) / 2
    wall("render", "u", 0.0, a, b, F - 0.5, F + 2.7, [(mid - 0.33, mid + 0.33, F + 0.95, F + 1.85)], thick=0.2, color=(0.62, 0.6, 0.54))
    window("u", -0.1, -1, mid, F + 0.95, 0.66, 0.9, IRON)
    wall("render", "u", end, a, b, F - 0.5, F + 2.7, thick=0.2, color=(0.55, 0.54, 0.5))
    wall("render", "v", a if a < 1 else b, 0.0, end, F - 0.5, F + 2.7, thick=0.12, color=(0.5, 0.49, 0.46))
    z0, z1 = F + 2.72, F + 3.0  # 곁방의 양철 지붕
    quad("rust_sheet", [(a - 0.1, -0.4, z0), (b + 0.05, -0.4, z0), (b + 0.05, end + 0.2, z1), (a - 0.1, end + 0.2, z1)], [(0, 0), (b - a, 0), (b - a, end), (0, end)], (0.8, 0.75, 0.7), normal=(0, -0.05, 1))
    quad("boards", [(a, 0, z0 - 0.04), (b, 0, z0 - 0.04), (b, end, z1 - 0.04), (a, end, z1 - 0.04)], [(0, 0), (b - a, 0), (b - a, end), (0, end)], (0.3,) * 3, normal=(0, 0.05, -1))

# --- 앞문: 붉은 문틀, 열린 문짝, 현판 -------------------------------------------------
door("u", -0.16, -1, 3.325, F, 1.65, 2.4, RED, False)
for u, s in ((2.5, -1), (4.15, 1)):
    block("wood", min(u, u + s * 0.05), max(u, u + s * 0.05), 0.1, 0.92, F + 0.05, F + 2.35, RED)
    block("wood", u - 0.17 + s * 0.45, u + 0.17 + s * 0.45, -0.2, -0.16, F + 0.5, F + 2.3, RED, False)  # 문 옆의 붉은 판. 글은 알 수 없어 비워 둔다
block("wood", 2.42, 4.23, -0.26, -0.18, F + 2.52, F + 2.96, (0.05, 0.03, 0.02), False)
block("wood", 2.38, 4.27, -0.25, -0.17, F + 2.48, F + 3.0, GOLD, False)


def lantern(u, v, z):
    """붉은 등"""
    ring = [(math.cos(a), math.sin(a)) for a in np.linspace(0, math.tau, 13)]
    shape = [(0.07, 0), (0.15, 0.06), (0.18, 0.15), (0.15, 0.24), (0.07, 0.30)]
    for (r0, h0), (r1, h1) in zip(shape, shape[1:]):
        for (x0, y0), (x1, y1) in zip(ring, ring[1:]):
            quad("wood", [(u + r0 * x0, v + r0 * y0, z + h0), (u + r0 * x1, v + r0 * y1, z + h0), (u + r1 * x1, v + r1 * y1, z + h1), (u + r1 * x0, v + r1 * y0, z + h1)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.5, 0.04, 0.03), normal=(x0 + x1, y0 + y1, 0.02))
    for h in (0, 0.29):
        block("wood", u - 0.07, u + 0.07, v - 0.07, v + 0.07, z + h - 0.02, z + h + 0.03, GOLD, False)
    rod((u, v, z + 0.3), (u, v, z + 0.62), 0.012)
    rod((u, v, z - 0.22), (u, v, z), 0.02, (0.5, 0.05, 0.03))


for u in (2.0, 4.65):
    lantern(u, -0.42, F + 2.0)

# --- 안: 제단, 향로, 방석, 감는 향 -----------------------------------------------------
block("wood", 1.9, 4.75, 5.35, 6.6, F, F + 1.05, RED)
block("wood", 1.85, 4.8, 5.3, 6.62, F + 1.05, F + 1.12, (0.2, 0.05, 0.03))
for i, (u, w, h) in enumerate(((3.325, 0.5, 1.55), (2.35, 0.36, 1.2), (4.3, 0.36, 1.2))):  # 감실 세 칸
    z = F + 1.12
    block("wood", u - w, u + w, 6.35, 6.6, z, z + h, (0.16, 0.02, 0.015), False)
    for e in (-1, 1):
        block("wood", u + e * w - 0.05, u + e * w + 0.05, 5.95, 6.35, z, z + h, GOLD, False)
    block("wood", u - w - 0.06, u + w + 0.06, 5.9, 6.4, z + h, z + h + 0.12, GOLD, False)
    block("wood", u - w + 0.05, u + w - 0.05, 6.0, 6.34, z, z + 0.2, RED, False)
    s = h * 0.42  # 앉은 신상. 얼굴과 옷은 알 수 없어 덩어리만 둔다
    block("wood", u - s * 0.36, u + s * 0.36, 6.08, 6.32, z + 0.2, z + 0.2 + s * 0.55, GOLD, False)
    block("wood", u - s * 0.24, u + s * 0.24, 6.12, 6.3, z + 0.2 + s * 0.55, z + 0.2 + s * 0.95, RED, False)
    block("wood", u - s * 0.12, u + s * 0.12, 6.14, 6.28, z + 0.2 + s * 0.95, z + 0.2 + s * 1.25, (0.45, 0.28, 0.16), False)
    block("iron", u - 0.09, u + 0.09, 5.5, 5.68, z, z + 0.13, (0.3, 0.2, 0.06), False)
    for k in range(7):
        x, y = u + rng.uniform(-0.05, 0.05), 5.59 + rng.uniform(-0.05, 0.05)
        rod((x, y, z + 0.12), (x, y, z + 0.32), 0.006, (0.4, 0.08, 0.05))
block("wood", 2.55, 4.1, 4.2, 4.75, F, F + 0.82, (0.17, 0.05, 0.03))
block("iron", 3.1, 3.55, 4.32, 4.62, F + 0.82, F + 1.02, (0.28, 0.19, 0.06), False)
for u in (2.75, 3.325, 3.9):
    block("wood", u - 0.2, u + 0.2, 3.3, 3.62, F, F + 0.13, (0.32, 0.05, 0.03), False)
for u, v in ((2.3, 2.6), (3.325, 2.1), (4.35, 2.6), (2.8, 4.0), (3.85, 4.0)):  # 천장에 매단 감는 향
    p = [(u + r * math.cos(a), v + r * math.sin(a), F + 2.95 - 0.55 * (r / 0.3)) for a, r in zip(np.linspace(0, 6 * math.tau, 120), np.linspace(0.03, 0.3, 120))]
    for a, b in zip(p, p[1:]):
        quad("iron", [a, b, (*b[:2], b[2] + 0.014), (*a[:2], a[2] + 0.014)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.30, 0.13, 0.06))
    rod((u, v, F + 2.95), (u, v, F + 3.5), 0.006)

# --- 마당 양옆: 옆 건물의 벽 아랫부분. 물이 흘러내린 미장벽이다 -----------------------------
for (u0, v0), (u1, v1), s in (((0.07, 0.0), (-0.98, -9.2), 1), ((6.78, 0.0), (6.93, -9.2), -1)):
    long = math.dist((u0, v0), (u1, v1))
    for i in range(5):
        a, b = [(u0 + (u1 - u0) * t, v0 + (v1 - v0) * t) for t in (i / 5, (i + 1) / 5)]
        tone = (0.60, 0.60, 0.55) if s > 0 else (0.56, 0.60, 0.58)
        quad("render", [(*a, C - 0.4), (*b, C - 0.4), (*b, NET + 0.1), (*a, NET + 0.1)], [(long * i / 5, 0), (long * (i + 1) / 5, 0), (long * (i + 1) / 5, NET - C), (long * i / 5, NET - C)], tone, True, (s, 0, 0))
place("pipe_soil_branch", -0.08, -2.2, C, (1, -0.11))
place("pipe_soil", 6.84, -4.4, C, (-1, 0))
place("pipe_soil", 6.84, -7.4, C, (-1, 0))
place("pipe_bundle", -0.62, -6.6, C, (1, -0.11))
for h in (0, 2.7):
    place("pipe_soil", 6.84, -4.4, C + 2.7 + h * 0.9, (-1, 0))

# --- 마당 앞 담과 쇠문 ---------------------------------------------------------------
wall("brick", "u", -9.05, -1.2, 7.3, C - 0.6, C + 2.3, [(2.4, 4.1, C - 0.1, C + 2.3)], thick=0.26, color=(0.9, 0.86, 0.8))
for u in (2.25, 4.25):
    block("render", u - 0.18, u + 0.18, -9.25, -8.85, C - 0.6, C + 2.75, (0.5, 0.12, 0.08))
block("render", 2.05, 4.45, -9.2, -8.9, C + 2.75, C + 3.15, (0.5, 0.12, 0.08))
block("granite", 2.4, 4.1, -9.42, -8.8, C - 0.6, C + 0.012, (0.7, 0.7, 0.67), False)  # 문지방 돌. 걷는 판정은 바닥의 비탈을 쓴다
for u, s in ((2.45, 1), (4.05, -1)):  # 안으로 열린 쇠문
    for v in np.arange(-8.9, -8.12, 0.11):
        rod((u, v, C + 0.06), (u, v, C + 2.1), 0.016, (0.05, 0.11, 0.08))
    for z in (0.1, 1.1, 2.08):
        rod((u, -8.9, C + z), (u, -8.12, C + z), 0.035, (0.05, 0.11, 0.08))
    for p in ((-8.9, C), (-8.12, C), (-8.12, C + 2)), ((-8.9, C), (-8.12, C + 2), (-8.9, C + 2)):
        for v, z in p:
            solid.extend(world((u, v, z)))
block("granite", 2.9, 3.75, -3.3, -2.5, C, C + 0.75, (0.8, 0.8, 0.78))  # 마당의 큰 향로
block("iron", 2.98, 3.67, -3.2, -2.6, C + 0.75, C + 1.1, (0.16, 0.12, 0.05), False)

# --- 머리 위 철망과 거기 걸린 쓰레기 ----------------------------------------------------
sag = lambda u, v: NET - 0.22 * math.sin(math.pi * min(1, max(0, (v % 3.0) / 3.0))) * math.sin(math.pi * min(1, max(0, (u + 0.5) / 7.8)))
U0, U1, V0, V1 = -0.9, 7.2, -9.0, 8.7
for v in np.arange(V0, V1 + 0.1, 3.0):
    rod((U0, v, NET + 0.02), (U1, v, NET + 0.02), 0.06, DARK)


def wire(points):
    for a, b in zip(points, points[1:]):
        a, b = np.array(a), np.array(b)
        side = np.cross(b - a, (0, 0, 1))
        side = side / np.linalg.norm(side) * 0.007
        quad("iron", [tuple(a - side), tuple(b - side), tuple(b + side), tuple(a + side)], [(0, 0), (1, 0), (1, 1), (0, 1)], (0.2, 0.17, 0.14))


for u in np.arange(U0, U1, 0.2):
    wire([(u, v, sag(u, v)) for v in np.arange(V0, V1 + 0.1, 0.75)])
for v in np.arange(V0, V1, 0.2):
    wire([(u, v, sag(u, v)) for u in np.linspace(U0, U1, 8)])
heaps = [(rng.uniform(U0 + 0.4, U1 - 0.4), rng.uniform(V0 + 0.4, V1 - 0.4), rng.uniform(0.25, 1.0)) for _ in range(34)]


def fallen():
    if rng.random() < 0.35:
        u, v = rng.uniform(U0, U1), rng.uniform(V0, V1)
    else:
        h = heaps[int(rng.integers(len(heaps)))]
        u, v = np.clip(rng.normal(h[0], h[2] * 0.5), U0, U1), np.clip(rng.normal(h[1], h[2] * 0.5), V0, V1)
    return u, v, sag(u, v) + rng.uniform(0.01, 0.07)


litter(fallen, 3400, 0.4, 1.35)
litter(lambda: (rng.uniform(0.2, 6.9), rng.uniform(-8.8, -0.9), C + 0.015), 260, 0.08, 0.6)

# --- 물건 ----------------------------------------------------------------------
place("lamp_tube", 3.325, 0.18, F + 2.85, (0, 1))
place("lamp_tube", 5.3, -0.12, F + 2.35, (0, -1))
place("clock_calendar", 1.33, 3.0, F + 1.7, (1, 0))
for u, v, n in ((0.7, -1.4, 1), (6.4, -1.5, -1), (0.0, -5.2, 1), (6.5, -6.0, -1), (0.2, -4.6, 1)):
    place("plant_pot", u, v, C, (n, 0))
place("water_cans", 6.3, -3.6, C, (-1, 0))
place("bin_broom", 0.3, -7.6, C, (1, 0))

ground = lambda u, v: g1(way([(u, v, 0)])[0][:2])
route = json.load(open("game/data/route.json"))
walk = way([(3.25, -10.2, ground(3.25, -10.2)), (3.25, -9.0, C), (3.25, -7.0, C), (2.2, -3.0, C), (3.3, -1.2, C), (3.325, 0.4, F), (3.325, 2.9, F)])
route["routes"] = [r for r in route["routes"] if r["id"] != "T01"] + [{"id": "T01", "kind": "temple", "pts": walk}]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)
yaw = round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)
print("天后廟", save("temple", many={}, label={"text": "天后廟", "size": 0.006, "color": [0.75, 0.5, 0.12], "at": world((3.325, -0.275, F + 2.74)), "yaw": yaw}), "충돌", len(solid) // 9)
