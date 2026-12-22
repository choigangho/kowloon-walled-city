"""社公街의 작은 사당, 大井街의 우물과 그 옆 사당을 만든다. 골목 바닥 위에 얹으므로 바닥은 만들지 않는다.

입력: data/shrine.json. 결과: game/data/shrine.bin, shrine.json, shrine_collide.bin
"""
import json
import math
import sys

import numpy as np

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from shapes import GOLD, block, lantern, litter, place, quad, rng, rod, save, setup, solid, tri, turn, way, world  # noqa: E402

setup(json.load(open("data/shrine.json")))
RED, DARK, SOOT = (0.36, 0.035, 0.025), (0.05, 0.03, 0.02), (0.13, 0.11, 0.10)
ground = lambda u, v: g1(way([(u, v, 0)])[0][:2])


def shrine(u, back, z, w, deep, high):
    """벽돌 턱 위의 작은 사당. 앞은 -v를 본다. 신상은 알 수 없어 붉은 신위만 둔다."""
    front = back - deep
    base = 0.24 * high
    block("granite", u - w / 2 - 0.12, u + w / 2 + 0.12, front - 0.28, back, z - 0.4, z + base, (0.62, 0.6, 0.56))
    for e in (-1, 1):
        block("brick", u + e * (w / 2 - 0.05) - 0.05, u + e * (w / 2 - 0.05) + 0.05, front, back, z + base, z + high * 0.8, (0.75, 0.42, 0.36))
    block("brick", u - w / 2, u + w / 2, back - 0.1, back, z + base, z + high * 0.8, SOOT)
    for k in range(2):  # 앞으로 기운 두 겹 지붕
        o, y = 0.13 - 0.07 * k, z + high * (0.8 + 0.09 * k)
        quad("tile", [(u - w / 2 - o, front - o, y), (u + w / 2 + o, front - o, y), (u + w / 2 + o, back, y + 0.16), (u - w / 2 - o, back, y + 0.16)], [(0, 0), (w, 0), (w, deep), (0, deep)], (0.55, 0.6, 0.55), True, (0, -0.2, 1))
        block("wood", u - w / 2 - o, u + w / 2 + o, front - o - 0.02, front - o + 0.03, y - 0.05, y + 0.03, GOLD if k else RED, False)
        quad("wood", [(u - w / 2 - o, front - o, y - 0.02), (u + w / 2 + o, front - o, y - 0.02), (u + w / 2 + o, back, y + 0.13), (u - w / 2 - o, back, y + 0.13)], [(0, 0), (w, 0), (w, deep), (0, deep)], SOOT, normal=(0, 0.2, -1))
    top = z + base
    t = min(0.34, w * 0.32)
    block("wood", u - t / 2 - 0.04, u + t / 2 + 0.04, back - 0.2, back - 0.1, top, top + high * 0.42, GOLD, False)
    block("wood", u - t / 2, u + t / 2, back - 0.22, back - 0.19, top + 0.03, top + high * 0.39, RED, False)
    for e in (-1, 1):  # 붉은 초와 등
        rod((u + e * w * 0.3, front + 0.12, top), (u + e * w * 0.3, front + 0.12, top + 0.16), 0.03, (0.5, 0.04, 0.03))
        block("wood", u + e * w * 0.3 - 0.012, u + e * w * 0.3 + 0.012, front + 0.108, front + 0.132, top + 0.17, top + 0.2, (1.0, 0.6, 0.2), False)
    block("iron", u - 0.1, u + 0.1, front - 0.02, front + 0.14, top, top + 0.12, (0.3, 0.2, 0.06), False)
    for _ in range(12):
        x, y = u + rng.uniform(-0.07, 0.07), front + 0.06 + rng.uniform(-0.05, 0.05)
        rod((x, y, top + 0.1), (x, y, top + rng.uniform(0.2, 0.32)), 0.006, (0.4, 0.08, 0.05))
    for x in (-0.2, -0.13, 0.17, 0.24):  # 귤
        block("wood", u + x * w - 0.03, u + x * w + 0.03, front - 0.16, front - 0.1, top, top + 0.055, (0.75, 0.28, 0.03), False)


# --- 社公街: 8A번과 13번 사이의 빈칸 ---------------------------------------------------
Z = ground(1.7, 0.6)
block("paving", 0.35, 3.05, 1.55, 3.75, Z - 0.5, Z + 0.16, (0.8, 0.8, 0.78))
for u0, u1, a0, a1 in ((0.12, 0.62, 0.0, 3.5), (2.98, 3.1, 0.0, 3.4)):  # 양쪽 벽 아래의 그을린 판
    s = 1 if u0 < 1 else -1
    quad("render", [(u0 + s * 0.03, a0, Z), (u1 + s * 0.03, a1, Z), (u1 + s * 0.03, a1, Z + 2.9), (u0 + s * 0.03, a0, Z + 2.9)], [(0, 0), (3.5, 0), (3.5, 2.9), (0, 2.9)], (0.5, 0.47, 0.42), normal=(s, 0, 0))
quad("brick", [(0.4, 3.5, Z), (3.2, 3.5, Z), (3.2, 3.5, Z + 2.9), (0.4, 3.5, Z + 2.9)], [(0, 0), (2.8, 0), (2.8, 2.9), (0, 2.9)], (0.5, 0.42, 0.38), normal=(0, -1, 0))
shrine(1.8, 3.45, Z + 0.16, 1.45, 0.95, 1.85)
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
WU, WV = 9.35, -8.75
Y = ground(WU, WV)
angles = np.linspace(0, math.tau, 25)
for a, b in zip(angles, angles[1:]):
    p = lambda r, q, h: (WU + r * math.cos(q), WV + r * math.sin(q), Y + h)
    m = (math.cos((a + b) / 2), math.sin((a + b) / 2), 0)
    s = 0.6
    quad("granite", [p(s, a, -0.3), p(s, b, -0.3), p(s, b, 0.62), p(s, a, 0.62)], [(a * s, -0.3), (b * s, -0.3), (b * s, 0.62), (a * s, 0.62)], (0.6, 0.6, 0.56), True, m)
    quad("granite", [p(0.45, a, 0.0), p(0.45, b, 0.0), p(0.45, b, 0.62), p(0.45, a, 0.62)], [(a, 0), (b, 0), (b, 0.62), (a, 0.62)], (0.22, 0.23, 0.2), normal=(-m[0], -m[1], 0))
    quad("granite", [p(0.45, a, 0.62), p(0.45, b, 0.62), p(s, b, 0.62), p(s, a, 0.62)], [(a, 0), (b, 0), (b, 0.15), (a, 0.15)], (0.72, 0.72, 0.68), True, (0, 0, 1))
    tri("glass", [(WU, WV, Y + 0.1), p(0.46, a, 0.1), p(0.46, b, 0.1)], [(0, 0), (1, 0), (1, 1)], (0.02, 0.03, 0.03), normal=(0, 0, 1))
for k in range(3):  # 반쯤 덮은 널빤지
    block("boards", WU - 0.62, WU + 0.62, WV + 0.04 + 0.2 * k, WV + 0.22 + 0.2 * k, Y + 0.62, Y + 0.65, (0.5 - 0.06 * k,) * 3)
block("iron", WU - 0.3, WU - 0.06, WV - 0.62, WV - 0.4, Y + 0.62, Y + 0.86, (0.35, 0.36, 0.36), False)  # 양철 두레박
rod((WU - 0.18, WV - 0.51, Y + 0.86), (WU - 0.18, WV - 0.51, Y + 0.98), 0.012)
S = ground(10.1, -7.3)
shrine(10.1, -6.78, S, 0.8, 0.55, 1.35)
place("lamp_tube", 10.0, -6.8, Y + 2.35, (0, -1))
place("tub_blue", 8.35, -7.5, Y, (0, -1))
place("water_cans", 11.35, -7.9, ground(11.35, -7.9), (-1, 0))
place("plant_pot", 9.2, -7.15, S, (0, -1))
place("plant_pot", 10.95, -7.15, S, (0, -1))
litter(lambda: ((u := rng.uniform(8.0, 11.6)), (v := rng.uniform(-11.0, -7.4)), ground(u, v) + 0.012), 70, 0.05, 0.45)

yaw = round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)
print("社公街 사당과 우물", save("shrine", many={}, label={"text": "社公", "size": 0.0052, "color": [0.75, 0.5, 0.12], "at": world((1.8, -0.035, low - 0.3)), "yaw": yaw}), "충돌", len(solid) // 9)
