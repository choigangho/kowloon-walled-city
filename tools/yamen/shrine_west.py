"""서쪽 大井五巷 5번의 福德廟(토지신 사당)를 만든다. 벽에서 0.6m 안쪽으로만 나와 골목을 막지 않는다.

입력: data/shrine_west.json. 결과: game/data/shrine_west.bin, shrine_west.json, shrine_west_collide.bin
"""
import json
import math
import sys

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from shapes import GOLD, RED, SOOT, block, lantern, litter, place, quad, rng, rod, save, setup, shrine, solid, turn, way, world  # noqa: E402

setup(json.load(open("data/shrine_west.json")))
ground = lambda u, v: g1(way([(u, v, 0)])[0][:2])
C = 2.23  # 사당 가운데
Z = ground(C, -0.3)
W = -0.02  # 벽면

# 붉게 칠한 벽과 향 그을음
quad("render", [(C - 1.4, W, Z), (C + 1.4, W, Z), (C + 1.4, W, Z + 2.3), (C - 1.4, W, Z + 2.3)], [(0, 0), (2.8, 0), (2.8, 2.3), (0, 2.3)], (0.42, 0.10, 0.07), normal=(0, -1, 0))
quad("render", [(C - 0.55, W - 0.006, Z + 1.35), (C + 0.55, W - 0.006, Z + 1.35), (C + 0.42, W - 0.006, Z + 2.28), (C - 0.42, W - 0.006, Z + 2.28)], [(0, 0), (1.1, 0), (1, 0.9), (0.1, 0.9)], SOOT, normal=(0, -1, 0))
shrine(C, W, Z, 0.95, 0.31, 1.42)

# 양쪽 기둥과 현판, 골함석 처마
for e in (-1, 1):
    block("wood", C + e * 1.33 - 0.06, C + e * 1.33 + 0.06, W - 0.14, W, Z - 0.1, Z + 2.36, RED)
    block("wood", C + e * 1.19 - 0.055, C + e * 1.19 + 0.055, W - 0.03, W, Z + 0.75, Z + 2.0, (0.45, 0.03, 0.02), False)  # 글귀를 붙이는 붉은 판. 글은 알 수 없어 비움
    lantern(C + e * 0.86, W - 0.3, Z + 1.72)
    block("granite", C + e * 0.9 - 0.2, C + e * 0.9 + 0.2, W - 0.3, W, Z - 0.1, Z + 0.3, (0.6, 0.58, 0.54))
    place("plant_pot" if e < 0 else "shrine_door", C + e * 0.9, W - (0.27 if e < 0 else 0.03), Z + 0.3, (0, -1))
block("wood", C - 1.39, C + 1.39, W - 0.12, W, Z + 2.36, Z + 2.48, RED, False)
block("wood", C - 0.62, C + 0.62, W - 0.16, W - 0.12, Z + 2.02, Z + 2.38, (0.10, 0.02, 0.015), False)
for z in (2.02, 2.36):
    block("wood", C - 0.64, C + 0.64, W - 0.17, W - 0.12, Z + z - 0.015, Z + z + 0.02, GOLD, False)
high, low = Z + 2.78, Z + 2.55
for d, shade, n in ((0, 0.8, (0, -0.3, 1)), (-0.02, 0.35, (0, 0.3, -1))):
    quad("rust_sheet", [(C - 1.55, W - 0.62, low + d), (C + 1.55, W - 0.62, low + d), (C + 1.55, W, high + d), (C - 1.55, W, high + d)], [(0, 0), (3.1, 0), (3.1, 0.66), (0, 0.66)], (shade, shade * 0.94, shade * 0.88), normal=n)
for e in (-1, 1):
    rod((C + e * 1.33, W - 0.58, low - 0.03), (C + e * 1.33, W, low - 0.03), 0.035)
place("lamp_tube_short", C, W - 0.01, Z + 1.42, (0, -1))
litter(lambda: ((u := rng.uniform(C - 1.2, C + 1.2)), (v := rng.uniform(-0.75, -0.4)), ground(u, v) + 0.012), 26, 0.05, 0.4)  # 향 재와 종이 조각

yaw = round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)
print("大井五巷 福德廟", save("shrine_west", many={}, label={"text": "福德廟", "size": 0.0046, "color": [0.75, 0.5, 0.12], "at": world((C, W - 0.165, Z + 2.2)), "yaw": yaw}), "충돌", len(solid) // 9)
