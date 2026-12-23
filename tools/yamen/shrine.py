"""社公街의 작은 사당, 大井街의 우물 두 곳과 그 옆 사당, 머리 위 수도관을 만든다. 골목 바닥 위에 얹으므로 바닥은 만들지 않는다.

입력: data/shrine.json. 결과: game/data/shrine.bin, shrine.json, shrine_collide.bin
"""
import json
import math
import sys

import numpy as np
from shapely.geometry import LineString

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from shapes import RED, block, lantern, litter, place, quad, rng, rod, save, setup, shrine, solid, tri, turn, way, world  # noqa: E402

conf = json.load(open("data/shrine.json"))
setup(conf)
DARK = (0.05, 0.03, 0.02)
ground = lambda u, v: g1(way([(u, v, 0)])[0][:2])


# --- 社公街: 8A번과 13번 사이의 빈칸 ---------------------------------------------------
Z = ground(1.7, 0.6)
block("paving", 0.35, 3.05, 1.55, 3.75, Z - 0.5, Z + 0.16, (0.8, 0.8, 0.78))
for u0, u1, a0, a1 in ((0.12, 0.62, 0.0, 3.5), (2.98, 3.1, 0.0, 3.4)):  # 양쪽 벽 아래의 그을린 판
    s = 1 if u0 < 1 else -1
    quad("render", [(u0 + s * 0.03, a0, Z), (u1 + s * 0.03, a1, Z), (u1 + s * 0.03, a1, Z + 2.9), (u0 + s * 0.03, a0, Z + 2.9)], [(0, 0), (3.5, 0), (3.5, 2.9), (0, 2.9)], (0.5, 0.47, 0.42), normal=(s, 0, 0))
quad("brick", [(0.4, 3.5, Z), (3.2, 3.5, Z), (3.2, 3.5, Z + 2.9), (0.4, 3.5, Z + 2.9)], [(0, 0), (2.8, 0), (2.8, 2.9), (0, 2.9)], (0.5, 0.42, 0.38), normal=(0, -1, 0))
# 토지신의 돌단. 1922년 측량도의 겹겹이 네모난 단과 둥근 담을 1987년에 남은 폭으로 줄였다(높이와 담 모양은 추정)
P = Z + 0.16
TIERS = ((0.72, 2.88, 1.95, 0.0, 0.22), (0.98, 2.62, 2.4, 0.22, 0.44), (1.3, 2.3, 2.8, 0.44, 0.72))
for k, (u0, u1, v0, z0, z1) in enumerate(TIERS):
    block("granite", u0, u1, v0, 3.48, P + z0, P + z1, (0.60 - 0.04 * k, 0.59 - 0.04 * k, 0.55 - 0.04 * k))
turns = np.linspace(0, math.pi, 15)  # 단을 감싸는 팔걸이 모양 담
for a, b in zip(turns, turns[1:]):
    p = lambda r, q, z: (1.8 + r * math.cos(q), 2.52 + r * math.sin(q), z)
    m = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0)
    ha, hb = (P + 0.62 + 0.75 * math.sin(q) ** 1.5 for q in (a, b))
    quad("granite", [p(0.8, a, P), p(0.8, b, P), p(0.8, b, hb), p(0.8, a, ha)], [(a, 0), (b, 0), (b, hb - P), (a, ha - P)], (0.46, 0.44, 0.40), normal=(-m[0], -m[1], 0))
    quad("granite", [p(0.96, a, P), p(0.96, b, P), p(0.96, b, hb), p(0.96, a, ha)], [(a, 0), (b, 0), (b, hb - P), (a, ha - P)], (0.5, 0.49, 0.45), True, m)
    quad("granite", [p(0.8, a, ha), p(0.8, b, hb), p(0.96, b, hb), p(0.96, a, ha)], [(a, 0), (b, 0), (b, 0.16), (a, 0.16)], (0.6, 0.58, 0.54), True, (0, 0, 1))
for e in (-1, 1):
    block("granite", 1.8 + e * 0.88 - 0.09, 1.8 + e * 0.88 + 0.09, 2.42, 2.54, P, P + 0.66, (0.55, 0.53, 0.5))
T = P + 0.72
block("granite", 1.62, 1.98, 3.02, 3.14, T, T + 0.5, (0.42, 0.40, 0.37))  # 글을 새긴 돌
block("wood", 1.655, 1.945, 3.005, 3.02, T + 0.03, T + 0.46, RED, False)
block("iron", 1.68, 1.92, 2.84, 2.98, T, T + 0.11, (0.3, 0.2, 0.06), False)
for _ in range(16):
    x, y = 1.8 + rng.uniform(-0.09, 0.09), 2.91 + rng.uniform(-0.05, 0.05)
    rod((x, y, T + 0.1), (x, y, T + rng.uniform(0.2, 0.34)), 0.006, (0.4, 0.08, 0.05))
for e in (-1, 1):  # 초와 찻잔, 귤
    rod((1.8 + e * 0.4, 2.92, T), (1.8 + e * 0.4, 2.92, T + 0.15), 0.03, (0.5, 0.04, 0.03))
    block("wood", 1.8 + e * 0.4 - 0.012, 1.8 + e * 0.4 + 0.012, 2.908, 2.932, T + 0.155, T + 0.19, (1.0, 0.6, 0.2), False)
for k in range(3):
    block("wood", 1.62 + k * 0.15, 1.67 + k * 0.15, 2.55, 2.6, P + 0.44, P + 0.48, (0.7, 0.68, 0.6), False)
    block("wood", 1.66 + k * 0.1, 1.725 + k * 0.1, 2.66, 2.725, P + 0.44, P + 0.5, (0.75, 0.28, 0.03), False)
high, low = Z + 3.05, Z + 2.75  # 빈칸을 덮은 골함석
quad("rust_sheet", [(0.05, -0.25, low), (3.1, -0.25, low), (3.25, 3.7, high), (0.6, 3.7, high)], [(0, 0), (3, 0), (3, 3.9), (0, 3.9)], (0.8, 0.75, 0.7), normal=(0, -0.05, 1))
quad("rust_sheet", [(0.05, -0.25, low - 0.02), (3.1, -0.25, low - 0.02), (3.25, 3.7, high - 0.02), (0.6, 3.7, high - 0.02)], [(0, 0), (3, 0), (3, 3.9), (0, 3.9)], (0.35, 0.32, 0.3), normal=(0, 0.05, -1))
for v in (0.0, 1.8, 3.4):
    rod((0.2 + v * 0.15, v, low - 0.06 + v * 0.08), (3.0, v, low - 0.06 + v * 0.08), 0.05, DARK)
for u in (0.85, 2.75):
    lantern(u, 1.7, Z + 1.95)
block("wood", 0.9, 2.7, -0.02, 0.04, low - 0.5, low - 0.1, RED, False)
place("lamp_tube", 1.8, 3.46, Z + 2.5, (0, -1))
place("plant_pot", 0.75, 1.75, Z + 0.16, (0, -1))
place("plant_pot", 2.8, 2.1, Z + 0.16, (0, -1))
place("bin_broom", 2.7, 0.75, Z, (-1, 0))
litter(lambda: (rng.uniform(0.6, 2.9), rng.uniform(0.2, 1.4), Z + 0.012), 40, 0.05, 0.4)

# --- 大井街 우물 마당 -----------------------------------------------------------------
def local(p):
    x, y = p[0] - conf["원점"][0], p[1] - conf["원점"][1]
    e, n = conf["동쪽_방향"]
    return x * e + y * n, -x * n + y * e


WU, WV = local(conf["큰_우물"])
Y = ground(WU, WV)
for e in range(4):  # 네모난 돌 턱. 1950년대에 막은 우물이라 시멘트 판을 덮었다
    a, b, c, d = ((-0.7, 0.7, -0.7, -0.52), (-0.7, 0.7, 0.52, 0.7), (-0.7, -0.52, -0.52, 0.52), (0.52, 0.7, -0.52, 0.52))[e]
    for k in range(2):
        block("granite", WU + a, WU + b, WV + c, WV + d, Y - 0.35 + 0.42 * k, Y + 0.07 + 0.42 * k - 0.012, (0.58 - 0.05 * ((e + k) % 2),) * 2 + (0.52,))
block("render", WU - 0.76, WU + 0.76, WV - 0.76, WV + 0.76, Y + 0.49, Y + 0.6, (0.62, 0.61, 0.57))
block("render", WU - 0.3, WU + 0.3, WV - 0.3, WV + 0.3, Y + 0.6, Y + 0.635, (0.5, 0.49, 0.46), False)
for e in (-1, 1):  # 뚜껑의 쇠고리
    rod((WU + e * 0.16 - 0.05, WV, Y + 0.65), (WU + e * 0.16 + 0.05, WV, Y + 0.65), 0.016)
place("tub_blue", WU + 0.45, WV + 0.42, Y + 0.6, (0, -1))
place("water_cans", WU - 0.4, WV + 0.5, Y + 0.6, (0, -1))
place("bin_broom", WU + 0.98, WV + 0.35, Y, (-1, 0))

# 3번과 2A번 사이 모퉁이의 둥근 둘째 우물
CU, CV = local(conf["둘째_우물"])
C = ground(CU, CV)
ring = np.linspace(0, math.tau, 21)
for k, (a, b) in enumerate(zip(ring, ring[1:])):
    p = lambda r, q, z: (CU + r * math.cos(q), CV + r * math.sin(q), z)
    m = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0)
    c = (0.56 - 0.05 * (k % 3), 0.55 - 0.05 * (k % 3), 0.5 - 0.05 * (k % 3))
    quad("granite", [p(0.55, a, C - 0.3), p(0.55, b, C - 0.3), p(0.55, b, C + 0.5), p(0.55, a, C + 0.5)], [(a * 0.55, 0), (b * 0.55, 0), (b * 0.55, 0.8), (a * 0.55, 0.8)], c, True, m)
    tri("render", [(CU, CV, C + 0.5), p(0.55, a, C + 0.5), p(0.55, b, C + 0.5)], [(0, 0), (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))], (0.52, 0.51, 0.47), True, (0, 0, 1))
for k in range(4):  # 덮은 널
    block("boards", CU - 0.5 + 0.06 * (k % 2), CU + 0.48 - 0.05 * (k % 3), CV - 0.44 + 0.22 * k, CV - 0.24 + 0.22 * k, C + 0.5, C + 0.53, (0.5 - 0.05 * k,) * 3)
place("plant_pot", CU - 0.1, CV + 0.22, C + 0.53, (0, 1))
place("water_cans", CU + 0.05, CV - 0.02, C + 0.53, (0, 1))
for x, z in ((-0.36, 0.0), (-0.36, 0.07), (-0.14, 0.0)):
    block("brick", CU + x, CU + x + 0.2, CV - 0.4, CV - 0.3, C + 0.53 + z, C + 0.595 + z, (0.7, 0.4, 0.34), False)


# --- 大井街 위의 수도관과 생선살 공장까지 이은 호스 -------------------------------------------
def pipe(points, r, color, sides=7):
    """이어진 관. points는 (u, v, z)"""
    points = [np.array(p, float) for p in points]
    rings = []
    for i, p in enumerate(points):
        d = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        x = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
        x /= np.linalg.norm(x)
        y = np.cross(d, x)
        rings.append([(p + (x * math.cos(q) + y * math.sin(q)) * r, x * math.cos(q) + y * math.sin(q)) for q in np.linspace(0, math.tau, sides + 1)])
    for one, two in zip(rings, rings[1:]):
        for k in range(sides):
            quad("iron", [tuple(one[k][0]), tuple(one[k + 1][0]), tuple(two[k + 1][0]), tuple(two[k][0])], [(0, 0), (0.1, 0), (0.1, 1), (0, 1)], color, normal=one[k][1] + one[k + 1][1])


def strung(line, shift, high, step=1.0):
    """길을 따라 shift만큼 옆으로 비켜 난 점들. high(i)는 땅에서의 높이"""
    line = LineString([local(p) for p in line])
    out = []
    for i in range(max(2, round(line.length / step)) + 1):
        s = min(i * step, line.length)
        p, q = line.interpolate(max(0, s - 0.6)), line.interpolate(min(line.length, s + 0.6))
        c, n = ((p.x + q.x) / 2, (p.y + q.y) / 2), p.distance(q)
        u, v = c[0] - (q.y - p.y) / n * shift, c[1] + (q.x - p.x) / n * shift
        level = np.mean([ground(*line.interpolate(np.clip(s + t, 0, line.length)).coords[0]) for t in (-1, 0, 1)])
        out.append((u, v, level + high(i)))
    return out


ZINC = [(0.30, 0.31, 0.31), (0.23, 0.23, 0.22), (0.17, 0.12, 0.09), (0.34, 0.33, 0.30)]
for number, line in enumerate(conf["수도관"]):
    many = 12 - 3 * number
    for k in range(many):
        shift, high = 0.075 * (k % 6 - 2.5) + rng.uniform(-0.012, 0.012), 2.98 + 0.085 * (k // 6) + rng.uniform(-0.02, 0.02)
        bend = rng.uniform(-0.02, 0.02, 60)
        run = strung(line, shift, lambda i: high + bend[i])
        run = run[: len(run) - int(rng.integers(0, 6))] if k % 3 else run  # 가다가 집으로 갈라져 들어가 줄어든다
        r, tone = float(rng.choice([0.011, 0.014, 0.018])), ZINC[int(rng.integers(4))]
        pipe(run, r, tone)
        for p, q in list(zip(run, run[1:]))[k % 3 :: 4]:  # 이음쇠
            p, q = np.array(p), np.array(q)
            pipe([p + (q - p) * 0.4, p + (q - p) * 0.4 + (q - p) / np.linalg.norm(q - p) * 0.07], r * 1.5, [c * 0.8 for c in tone])
    for p in strung(line, 0, lambda i: 2.93, 2.2)[1:-1]:  # 관을 받치는 쇠막대와 매단 철사
        a = np.array(p)
        block("iron", a[0] - 0.33, a[0] + 0.33, a[1] - 0.015, a[1] + 0.015, a[2] - 0.015, a[2] + 0.015, (0.12, 0.07, 0.05), False)
        for e in (-1, 1):
            rod((a[0] + e * 0.3, a[1], a[2]), (a[0] + e * 0.3, a[1], a[2] + 0.7), 0.006)
sway = rng.uniform(-0.05, 0.03, 80)
hose = strung(conf["호스"], 0.0, lambda i: 2.62 + (0.07 if i % 3 == 0 else -0.05) + sway[i])
pipe(hose, 0.016, (0.05, 0.16, 0.08), 8)
S = ground(10.1, -7.3)
shrine(10.1, -6.78, S, 0.8, 0.55, 1.35)
place("lamp_tube", 10.0, -6.8, Y + 2.35, (0, -1))
place("water_cans", 11.35, -7.9, ground(11.35, -7.9), (-1, 0))
place("plant_pot", 9.2, -7.15, S, (0, -1))
place("plant_pot", 10.95, -7.15, S, (0, -1))
litter(lambda: ((u := rng.uniform(8.0, 11.6)), (v := rng.uniform(-11.0, -7.4)), ground(u, v) + 0.012), 70, 0.05, 0.45)

yaw = round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)
print("社公街 사당과 우물", save("shrine", many={}, label={"text": "社\n公", "size": 0.0026, "color": [0.75, 0.5, 0.12], "at": world((1.8, 3.0, T + 0.25)), "yaw": yaw}), "충돌", len(solid) // 9)
