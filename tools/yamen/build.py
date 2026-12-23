"""옛 관아와 옆 학교를 만든다. plan.py 다음에 실행한다.

입력: data/yamen.json(건물 자리와 높이), 땅 높이는 tools/graybox/ground.py
결과: game/data/yamen.bin, yamen.json, yamen_collide.bin, route.json의 Y01부터
좌표는 (u, v, z). u는 관아 앞면을 따라 동쪽, v는 안쪽(북쪽), z는 해발이다.
"""
import csv
import json
import math
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

sys.path.insert(0, "tools/graybox")
from ground import g1  # noqa: E402
from zone import city, promoted  # noqa: E402
from shapes import GREEN, IRON, WHITE, WOOD, block, column, door, gable, lawn, leaf, litter, parts, place, props, quad, rng, rod, roof, save, setup, solid, steps, tree, tri, tube, turn, wall, way, window, world  # noqa: E402

conf = json.load(open("data/yamen.json"))
OX, OY = conf["원점"]
EX, EY = conf["동쪽_방향"]
FLOOR, HOUSE = conf["바닥"], conf["건물"]
setup(conf)
rect = lambda h: (*HOUSE[h]["u"], *HOUSE[h]["v"])
area = {k: box(h["u"][0], h["v"][0], h["u"][1], h["v"][1]) for k, h in HOUSE.items()}
back = lambda x, y: ((x - OX) * EX + (y - OY) * EY, -(x - OX) * EY + (y - OY) * EX)
cells = {b["id"]: Polygon([back(*p) for p in b["poly"]], [[back(*p) for p in r] for r in b["holes"]]).buffer(0) for b in city()}
site = unary_union([Polygon(cells[k].exterior).buffer(0.3, join_style="mitre") for k in conf["대신하는_칸"]] + [area[k] for k in area] + [Polygon(conf["터"])]).buffer(-0.12, join_style="mitre")
others = unary_union([c for k, c in cells.items() if k not in conf["대신하는_칸"] and c.distance(site) < 5]).difference(unary_union(list(area.values())))
site = Polygon(site.exterior).difference(others.buffer(-0.05)) if site.geom_type == "Polygon" else site
site = max(getattr(site, "geoms", [site]), key=lambda g: g.area)
earth = lambda u, v: g1((OX + EX * u - EY * v, OY + EY * u + EX * v))
lane = lambda v: float(np.interp(v, [0, 43.8], [9.62, 12.75]))  # 학교와 관아 사이 길의 높이


def land(u, v):
    k = min(1, max(0, (v + 7) / 6))
    return earth(u, v) * (1 - k) + lane(max(0, v)) * k


# --- 땅과 마당 ----------------------------------------------------------------
YARD = {"앞마당": box(0.4, 7.4, 13.9, 20.7), "뒷마당": box(0.2, 28.1, 13.4, 43.8)}
built = unary_union([*area.values(), *YARD.values()])
garden = site.difference(built)
beds = unary_union([box(-1.0, -8.6, 4.9, -2.6), box(9.2, -8.8, 15.6, -1.6), box(-15.4, 6, -13.2, 41)]).intersection(garden)
lawn(garden.difference(beds), land, "paving")
lawn(beds, lambda u, v: land(u, v) + 0.05, "soil")
for k, y in YARD.items():
    if k == "뒷마당":
        y = y.difference(box(5.3, 28.0, 8.7, 29.02))  # 가운데채 뒷문의 계단 자리
    lawn(y, lambda u, v, z=FLOOR[k]: z, "paving", 2.0)
for u in (4.9, 8.7):  # 마당에 박힌 화강석 줄(WM078)
    for k, (v0, v1) in (("앞마당", (7.9, 19.6)), ("뒷마당", (29.4, 42.0))):
        block("granite", u, u + 0.32, v0, v1, FLOOR[k] - 0.1, FLOOR[k] + 0.012, hard=False)
for (u0, u1, v0, v1), z in ((rect("앞채"), FLOOR["앞채"]), (rect("가운데채"), FLOOR["가운데채"]), ((0.0, 13.4, 43.8, 48.8), FLOOR["뒤채"])):
    block("floor_brick", u0, u1, v0, v1, z - 1.6, z, (0.5,) * 3)

# --- 앞채 ----------------------------------------------------------------------
u0, u1, v0, v1 = rect("앞채")
f, e, r = FLOOR["앞채"], HOUSE["앞채"]["처마"], HOUSE["앞채"]["용마루"]
DARK = 0.42
for u, side in ((u0 + 0.16, "E"), (u1 - 0.16, "W")):
    wall("brick", "v", u, v0, v1, f - 1.2, f + e, inner={side: 0.6})
    gable("brick", "v", u, v0, v1, f + e, f + r)
wall("brick", "u", v0 + 1.9, u0, u1, f, f + e + 0.9, [(6.2, 7.7, f, f + 2.7)], inner={"N": DARK})  # 정문이 난 앞벽(WM073)
for x in (6.09, 7.81):
    block("granite", x - 0.13, x + 0.13, v0 + 1.68, v0 + 2.12, f, f + 2.7)
block("granite", 5.85, 8.05, v0 + 1.66, v0 + 2.14, f + 2.7, f + 3.12)
for x in (4.5, 9.4):
    column(x, v0 + 0.35, f, e - 0.1)
    column(x, v1 - 0.35, f, e - 0.1, 0.30, "render", (0.95, 0.95, 0.9))
for v in (v0 + 0.35, v1 - 0.35):
    block("wood", u0 + 0.3, u1 - 0.3, v - 0.09, v + 0.09, f + e - 0.32, f + e - 0.06, [c * 0.8 for c in WOOD], False)
wall("render", "u", v1 - 0.3, 9.55, u1 - 0.3, f, f + e, [(11.0, 11.9, f + 0.9, f + 2.1)], 0.25, (0.9, 0.9, 0.84), {"S": DARK})
window("u", v1 - 0.175, 1, 11.45, f + 0.9, 0.9, 1.2)
roof("cement_sheet", "u", u0 - 0.15, 9.9, v0, v1, f + e, f + r, color=(1.7, 1.75, 1.6))  # 사진에서 서쪽 세 칸만 새 골판으로 밝다
roof("cement_sheet", "u", 9.9, u1 + 0.15, v0, v1, f + e - 0.14, f + r - 0.14, color=(0.72, 0.74, 0.74))
steps(4.9, 9.0, v0, land(7, -0.7), f, -1)
for a, b in ((u0, 4.9), (9.0, u1)):
    block("granite", a, b, v0 - 0.12, v0 + 0.25, f - 1.2, f + 0.01)

# --- 가운데채 --------------------------------------------------------------------
u0, u1, v0, v1 = rect("가운데채")
f, e, r = FLOOR["가운데채"], HOUSE["가운데채"]["처마"], HOUSE["가운데채"]["용마루"]
for u, side in ((u0 + 0.16, "E"), (u1 - 0.16, "W")):
    wall("brick", "v", u, v0, v1, f - 1.2, f + e, inner={side: 0.55})
    gable("brick", "v", u, v0, v1, f + e, f + r)
wall("brick", "u", v1 - 0.16, u0, u1, f - 1, f + e, [(5.5, 8.5, f, f + 2.9)], inner={"S": DARK})
wall("render", "u", v0 + 0.16, u0, 4.2, f - 1, f + e, [(1.7, 2.7, f + 1.0, f + 2.3)], color=(0.92, 0.92, 0.86), inner={"N": DARK})
wall("render", "u", v0 + 0.16, 9.8, u1, f - 1, f + e, [(11.3, 12.3, f + 1.0, f + 2.3)], color=(0.92, 0.92, 0.86), inner={"N": DARK})
for s in (2.2, 11.8):
    window("u", v0, -1, s, f + 1.0, 1.0, 1.3)
for x in (4.4, 9.6):
    for v in (v0 + 0.4, v0 + 2.6, v1 - 1.9):
        column(x, v, f, e + (0 if v < v0 + 1 else 1.2), 0.24, "wood", WOOD)
for x in (4.4, 9.6):
    block("wood", x - 0.1, x + 0.1, v0 + 0.3, v1 - 0.3, f + e - 0.2, f + e + 0.04, [c * 0.7 for c in WOOD], False)
for v in np.linspace(v0 + 0.7, v1 - 0.7, 7):  # 도리
    h = e + (r - e) * (1 - abs(v - (v0 + v1) / 2) / ((v1 - v0) / 2))
    block("wood", u0 + 0.3, u1 - 0.3, v - 0.07, v + 0.07, f + h - 0.2, f + h - 0.06, [c * 0.7 for c in WOOD], False)
roof("rust_sheet", "u", u0 - 0.15, u1 + 0.15, v0, v1, f + e, f + r, 0.55, (0.62, 0.64, 0.66))
steps(4.7, 9.3, v0, FLOOR["앞마당"], f, -1)
foot = steps(5.3, 8.7, v1 + 0.92, f, FLOOR["뒷마당"], -1)  # 뒷마당이 더 높다
for a, b in ((5.45, 6.2), (7.8, 8.55)):  # 열어 둔 나무 문짝
    block("wood", a, b, v1 + 0.0, v1 + 0.05, FLOOR["뒷마당"], f + 2.85, (0.13, 0.035, 0.025), False)

# --- 날개채 네 채 ------------------------------------------------------------------
WINGS = [("앞채 서쪽 날개", "앞마당", 1, "tile", "brick", (0.8, 0.86, 0.92)), ("앞채 동쪽 날개", "앞마당", -1, "cement_sheet", "render", (0.86, 0.86, 0.8)), ("뒤채 서쪽 날개", "뒷마당", 1, "tile", "brick", WHITE), ("뒤채 동쪽 날개", "뒷마당", -1, "tile", "brick", WHITE)]
for name, yard, side, top, skin, color in WINGS:
    u0, u1, v0, v1 = rect(name)
    f, e, r = FLOOR[yard], HOUSE[name]["처마"], HOUSE[name]["용마루"]
    face, rear = (u1, u0) if side > 0 else (u0, u1)
    n = 3
    bay = (v1 - v0) / n
    doors = [v0 + bay * (i + 0.30) for i in range(n)]
    panes = [v0 + bay * (i + 0.72) for i in range(n)]
    high = [v0 + bay * (i + 0.5) for i in range(n)]
    if top != "tile":
        doors, panes = doors[:2], panes
    holes = [(s - 0.475, s + 0.475, f, f + 2.15) for s in doors] + [(s - 0.42, s + 0.42, f + 1.05, f + 2.1) for s in panes]
    wall(skin, "v", face - side * 0.16, v0, v1, f - 1.2, f + 2.7, holes, color=color)
    wall(skin, "v", face - side * 0.16, v0, v1, f + 2.7, f + e, [(s - 0.4, s + 0.4, f + 3.1, f + 4.1) for s in high], color=color)
    for s in doors:
        door("v", face, side, s, f, color=WOOD if top == "tile" else GREEN)
    for s in panes:
        window("v", face, side, s, f + 1.05, color=WOOD if top == "tile" else GREEN)
    for s in high:
        window("v", face, side, s, f + 3.1, 0.8, 1.0, WOOD if top == "tile" else GREEN, False)
    wall(skin, "v", rear + side * 0.16, v0, v1, f - 1.2, f + e, color=color)
    for v in (v0 + 0.16, v1 - 0.16):
        white = skin if name != "앞채 서쪽 날개" else "render"  # 사진에서 서쪽 날개의 박공은 흰 회벽이다
        wall(white, "u", v, u0, u1, f - 1.2, f + e, color=WHITE if white == "render" else color)
        gable(white, "u", v, u0, u1, f + e, f + r, color=WHITE if white == "render" else color)
    if top != "tile":
        window("u", v1, 1, (u0 + u1) / 2 + 0.3, f + 3.4, 0.9, 1.1, GREEN)
    if top == "tile":
        for i in range(n + 1):  # 벽기둥(WM080)
            s = min(v1 - 0.17, max(v0 + 0.17, v0 + bay * i))
            block("brick", min(face, face + side * 0.12), max(face, face + side * 0.12), s - 0.17, s + 0.17, f - 0.3, f + e - 0.1)
    roof(top, "v", v0 + 0.1, v1 - 0.1, u0, u1, f + e, f + r, 0.38, WHITE if top == "tile" else (0.62, 0.64, 0.66))
    block("granite", min(face, face + side * 0.22), max(face, face + side * 0.22), v0, v1, f - 0.3, f + 0.05, hard=False)

# --- 북쪽 긴 채: 동쪽 14m가 관아의 뒤채다 --------------------------------------------------
u0, u1, v0, v1 = rect("북쪽 긴 채")
f, e, r = FLOOR["뒤채"], HOUSE["북쪽 긴 채"]["처마"], HOUSE["북쪽 긴 채"]["용마루"]
wall("brick", "u", v0 + 0.16, 0.0, u1, f - 1.2, f + e, [(6.0, 7.6, f, f + 2.6)], inner={"N": DARK})
PALE = (0.8, 0.8, 0.74)
LANE_WINDOWS = [(v0 + 1.6, 1.0, 2.2, 1.4), (v0 + 5.2, 1.0, 2.4, 1.2)]  # 서쪽 골목으로 난 창: 자리, 폭, 바닥에서 높이, 높이
for a, b, lift in ((0.0, u1, 0.0), *HOUSE["북쪽 긴 채"]["서쪽_칸"]):  # 땅이 서쪽으로 높아져 칸마다 지붕이 올라간다
    g = f + lift
    middle = a == 0.0
    if not middle:
        bays = [a + (b - a) * (i + 0.5) / max(1, round((b - a) / 3)) for i in range(max(1, round((b - a) / 3)))]
        wall("render", "u", v0 + 0.16, a, b, f - 1.5, g + e, [(s - 0.5, s + 0.5, g + 1.2, g + 2.4) for s in bays], color=PALE)
        for s in bays:
            window("u", v0, -1, s, g + 1.2, 1.0, 1.2, GREEN)
    wall("render", "u", v1 - 0.16, a, b, f - 1.0, g + e, color=PALE)
    for u in (a + 0.16, b - 0.16):
        wall("brick" if u == 0.16 else "render", "v", u, v0, v1, f - 1.5, g + e, [(s - w / 2, s + w / 2, g + z, g + z + h) for s, w, z, h in LANE_WINDOWS] if a == u0 and u < a + 1 else (), color=PALE, inner={"E": DARK} if u < (a + b) / 2 else {"W": DARK})
        gable("render", "v", u, v0, v1, g + e, g + r, color=PALE)
    roof("cement_sheet", "u", a - 0.1, b + 0.1, v0, v1, g + e, g + r, 0.4, (0.72, 0.74, 0.74))
g = f + HOUSE["북쪽 긴 채"]["서쪽_칸"][-1][2]
for s, w, z, h in LANE_WINDOWS:
    window("v", u0, -1, s, g + z, w, h, GREEN)
wall("brick", "u", 48.6, 0.0, u1, f, f + e + 1.2, inner={"S": DARK})
steps(4.4, 9.2, v0, FLOOR["뒷마당"], f, -1)
for x in (5.92, 7.68):
    block("wood", x - 0.08, x + 0.08, v0 - 0.02, v0 + 0.3, f, f + 2.6, WOOD)
block("wood", 5.6, 8.0, v0 - 0.03, v0 + 0.3, f + 2.6, f + 2.74, WOOD)

# --- 학교 -----------------------------------------------------------------------
u0, u1, v0, v1 = rect("학교")
f, e, r = FLOOR["학교"], HOUSE["학교"]["처마"], HOUSE["학교"]["용마루"]
CREAM = (1.0, 0.94, 0.78)
at = [v0 + 1.9 + 3.05 * i for i in range(13)]
for u, side in ((u0, -1), (u1, 1)):
    for row, (z, h) in enumerate(((f + 1.1, 1.5), (f + 4.0, 1.4))):
        lo, hi = (f - 2.0, f + 3.3) if row == 0 else (f + 3.3, f + e)
        good = [s for s in at if row or land(u, s) < z - 0.2]
        wall("render", "v", u - side * 0.16, v0, v1, lo, hi, [(s - 0.55, s + 0.55, z, z + h) for s in good], color=CREAM)
        for s in good:
            window("v", u, side, s, z, 1.1, h, GREEN, False)
            block("render", min(u, u + side * 0.3), max(u, u + side * 0.3), s - 0.7, s + 0.7, z + h + 0.06, z + h + 0.13, CREAM, False)
    for s in np.arange(v0 + 3.4, v1, 6.1):  # 빗물 홈통
        block("iron", min(u, u + side * 0.1), max(u, u + side * 0.1), s - 0.05, s + 0.05, land(u, s), f + e, (0.16, 0.13, 0.11), False)
mid = (u0 + u1) / 2
wall("render", "u", v0 + 0.16, u0, u1, f - 2, f + e, [(mid - 0.9, mid + 0.9, f, f + 2.5), (mid - 3.6, mid - 2.4, f + 1.1, f + 2.6), (mid + 2.4, mid + 3.6, f + 1.1, f + 2.6), (mid - 0.6, mid + 0.6, f + 4.0, f + 5.4)][:3], color=CREAM)
door("u", v0, -1, mid, f, 1.8, 2.5, GREEN)
for s in (mid - 3, mid + 3):
    window("u", v0, -1, s, f + 1.1, 1.2, 1.5, GREEN, False)
wall("render", "u", v1 - 0.16, u0, u1, f - 1, f + e, color=CREAM)
for v in (v0 + 0.16, v1 - 0.16):
    gable("render", "u", v, u0, u1, f + e, f + r, color=CREAM)
roof("cement_sheet", "v", v0 + 0.1, v1 - 0.1, u0, u1, f + e, f + r, 0.45, (0.66, 0.68, 0.68))
low = land(mid, -2.2)  # 남쪽으로 벌어지는 계단(1974, 1987년 측량도)
n = 9
block("granite", mid - 1.5, mid + 1.5, v0 - 0.9, v0, low - 0.5, f)
for i in range(n):
    w, a = 1.5 + 0.2 * i, v0 - 0.9 - 0.32 * i
    block("granite", mid - w, mid + w, a - 0.32, a, low - 0.4, f - (f - low) / n * (i + 1) + 0.0, WHITE if i % 2 else (0.92,) * 3, False)
end = v0 - 0.9 - 0.32 * n
for t in ([(mid - 1.5, v0 - 0.9, f), (mid + 1.5, v0 - 0.9, f), (mid + 3.2, end, low)], [(mid - 1.5, v0 - 0.9, f), (mid + 3.2, end, low), (mid - 3.2, end, low)]):
    for p in t:
        solid.extend(world(p))

# --- 담, 문, 울타리 -----------------------------------------------------------------
c = FLOOR["앞마당"]
wall("brick", "v", 0.35, 7.4, 9.0, c - 1, c + 2.7, thick=0.3)
wall("brick", "v", 0.35, 19.2, 20.7, c - 1, c + 2.75, [(19.42, 20.5, lane(20) - 0.1, lane(20) + 1.95)], thick=0.3)  # 옆길로 나가는 작은 문(WM080)
for i in range(6):  # 옆문으로 오르는 계단
    z = c + (lane(20) - c) * (6 - i) / 6
    block("granite", 0.5 + 0.28 * i, 0.5 + 0.28 * (i + 1), 19.35, 20.6, c - 0.2, z, WHITE if i % 2 else (0.92,) * 3, False)
for t in ([(0.62, 19.3, lane(20)), (0.62, 20.65, lane(20)), (2.18, 20.65, c)], [(0.62, 19.3, lane(20)), (2.18, 20.65, c), (2.18, 19.3, c)], [(0.0, 19.3, lane(20)), (0.0, 20.65, lane(20)), (0.62, 20.65, lane(20))], [(0.0, 19.3, lane(20)), (0.62, 20.65, lane(20)), (0.62, 19.3, lane(20))]):
    for p in t:
        solid.extend(world(p))
wall("render", "v", 13.7, 18.9, 20.7, c - 1, c + 2.7, thick=0.3)
b = FLOOR["뒷마당"]
for u in (0.35, 13.1):
    for a0, a1 in ((28.1, 29.0), (39.6, 43.8)):
        wall("brick", "v", u, a0, a1, b - 1, b + 2.8, thick=0.3)


def grille(u0, u1, v, z, h, color=IRON):
    """세로 창살 울타리. 가까이서 보아 창살 하나하나를 만든다."""
    for u in np.arange(u0, u1 + 0.01, 0.13):
        rod((u, v, z), (u, v, z + h), 0.016, color)
    for q in (0.12, h - 0.15):
        rod((u0, v, z + q), (u1, v, z + q), 0.03, color)
    for p in ((u0, v, z), (u1, v, z), (u1, v, z + h)), ((u0, v, z), (u1, v, z + h), (u0, v, z + h)):
        for q in p:
            solid.extend(world(q))


# 앞마당을 가로지르는 울타리와 붉은 아치 문(사진 fl_2575b13f)
line = 11.2
grille(4.35, 5.9, line, c, 1.35)
grille(8.0, 9.95, line, c, 1.35)
for u in (5.95, 7.95):
    rod((u, line, c), (u, line, c + 2.3), 0.07, (0.12, 0.1, 0.09))
arc = [(5.95 + 2.0 * t, line, c + 2.3 + 0.45 * math.sin(math.pi * t)) for t in np.linspace(0, 1, 13)]
for a, b2 in zip(arc, arc[1:]):
    for dz in (0, 0.26):
        p, q = (a[0], line, a[2] + dz), (b2[0], line, b2[2] + dz)
        quad("iron", [(p[0], line - 0.02, p[2]), (q[0], line - 0.02, q[2]), (q[0], line - 0.02, q[2] + 0.05), (p[0], line - 0.02, p[2] + 0.05)], [(0, 0)] * 4, (0.24, 0.025, 0.02), normal=(0, -1, 0))
        quad("iron", [(p[0], line + 0.02, p[2]), (q[0], line + 0.02, q[2]), (q[0], line + 0.02, q[2] + 0.05), (p[0], line + 0.02, p[2] + 0.05)], [(0, 0)] * 4, (0.24, 0.025, 0.02), normal=(0, 1, 0))
    disc = (np.array(a) + b2) / 2  # 둥근 판
    block("iron", disc[0] - 0.07, disc[0] + 0.07, line - 0.012, line + 0.012, disc[2] + 0.07, disc[2] + 0.23, (0.28, 0.035, 0.025), False)
for u, s in ((5.98, -1), (7.92, 1)):  # 북쪽으로 열린 문짝
    for k in np.linspace(0, 0.95, 8):
        rod((u + s * 0.12 * k, line + k, c + 0.08), (u + s * 0.12 * k, line + k, c + 2.1), 0.018)
    for q in (0.12, 1.0, 2.05):
        rod((u, line, c + q), (u + s * 0.12, line + 0.95, c + q), 0.03)

# 남쪽 담과 문(1987년 측량도의 울타리선, 28번 옆 문 표시)
edge = -9.55
for a, b2 in ((-15.6, 2.5), (8.3, 16.4)):
    for s in np.arange(a, b2, 3.0):
        t = min(b2, s + 3.0)
        z = min(earth(s, edge), earth(t, edge))
        block("render", s, t, edge - 0.12, edge + 0.12, z - 0.5, z + 1.0, (0.8, 0.8, 0.74))
        grille(s + 0.05, t, edge, z + 1.0, 0.95, (0.10, 0.16, 0.13))
for u in (5.45, 8.2):
    z = earth(u, edge)
    block("render", u - 0.22, u + 0.22, edge - 0.22, edge + 0.22, z - 0.5, z + 2.5, (0.9, 0.9, 0.84))
z = earth(4, -8.4)  # 문간채(28번)
wall("render", "u", -9.5, 2.6, 5.2, z - 0.5, z + 2.5, [(3.4, 4.2, z + 1.0, z + 1.9)], 0.2)
window("u", -9.6, -1, 3.8, z + 1.0, 0.8, 0.9, GREEN)
wall("render", "u", -7.1, 2.6, 5.2, z - 0.5, z + 2.5, thick=0.2)
wall("render", "v", 2.7, -9.6, -7.0, z - 0.5, z + 2.5, thick=0.2)
wall("render", "v", 5.1, -9.6, -7.0, z - 0.5, z + 2.5, [(-8.7, -7.9, z, z + 2.0)], 0.2)
door("v", 5.2, 1, -8.3, z, 0.8, 2.0, GREEN)
block("cement_sheet", 2.3, 5.5, -9.9, -6.7, z + 2.5, z + 2.62, (0.7,) * 3)


# --- 풀과 나무 --------------------------------------------------------------------
def banana(u, v, height):
    z = land(u, v)
    tube((u, v, z - 0.1), (u + 0.1, v, z + height * 0.5), 0.10, 0.06, (0.24, 0.27, 0.12))
    for i in range(8):
        a = math.tau * i / 8 + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.5, 1.2)
        base, long = np.array([u + 0.1, v, z + height * 0.5]), height * rng.uniform(0.55, 0.75)
        shade = float(rng.uniform(0.7, 1.15))
        prev = None
        for k in range(8):
            t = k / 7
            c0 = base + np.array([math.cos(a) * long * t * lean * 0.8, math.sin(a) * long * t * lean * 0.8, long * (1.1 * t - 1.0 * lean * t * t)])
            w = 0.27 * math.sin(math.pi * min(1, 0.12 + t * 0.95)) ** 0.6
            s = np.array([-math.sin(a), math.cos(a), 0]) * w
            row = (c0 - s + (0, 0, 0.05), c0, c0 + s + (0, 0, 0.05))
            if prev:
                for j in (0, 1):
                    quad("leaf", [tuple(prev[j]), tuple(prev[j + 1]), tuple(row[j + 1]), tuple(row[j])], [(0.5, 0.5)] * 4, (0.085 * shade, 0.145 * shade, 0.04 * shade), normal=(0, 0, 1))
            prev = row


for u, v, h, s in ((-0.4, -4.6, 6.5, 2.0), (2.2, -4.0, 4.0, 1.5), (12.0, -5.2, 6.0, 1.9), (14.7, -7.4, 4.8, 1.5), (-14.4, 12, 4.0, 1.0), (-14.4, 25, 5.0, 1.1), (-11.5, -6.6, 5.5, 1.8)):
    tree(u, v, land(u, v), h, s, 1900)
for u, v, h in ((3.6, -3.3, 3.2), (4.4, -4.4, 2.6), (10.3, -3.0, 3.0), (9.9, -6.8, 2.8), (13.2, -3.2, 3.3), (0.9, -6.4, 2.6), (-14.2, 18, 2.6)):
    banana(u, v, h)
for g in getattr(beds, "geoms", [beds]):  # 화단의 낮은 풀
    x0, y0, x1, y1 = g.bounds
    for _ in range(int(g.area * 42)):
        p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
        if g.contains(Point(p)):
            d = rng.normal(size=3)
            d[2] = abs(d[2]) + 0.6
            d /= np.linalg.norm(d)
            k = float(rng.uniform(0.6, 1.2))
            leaf((*p, land(*p) + 0.03), d, (0.2, 1, 0.1), rng.uniform(0.12, 0.38), rng.uniform(0.03, 0.08), (0.075 * k, 0.105 * k, 0.04 * k))

# --- 위에서 떨어진 쓰레기(사진: 동쪽 날개 지붕의 서쪽 비탈, 담 밑) ---------------------------------------


def on_roof(name, yard, west, bias):
    u0, u1, v0, v1 = rect(name)
    f, e, r = FLOOR[yard], HOUSE[name]["처마"], HOUSE[name]["용마루"]

    def at():
        t = rng.beta(1.2, bias)
        half = (u1 - u0) / 2
        u = u0 - 0.2 + t * half if west else u1 + 0.2 - t * half
        return u, rng.beta(2, 1.6) * (v1 - v0) + v0, f + e + (r - e) * (t * half - 0.2) / half + 0.16
    return at


litter(on_roof("앞채 동쪽 날개", "앞마당", True, 1.6), 900)
litter(on_roof("앞채 동쪽 날개", "앞마당", False, 1.6), 200)
litter(on_roof("뒤채 동쪽 날개", "뒷마당", True, 1.6), 260)
litter(on_roof("학교", "학교", False, 1.0), 160)
litter(on_roof("학교", "학교", True, 1.0), 260)
spots = [p for p in (rng.uniform((-16, -9.3), (16, 42), (60000, 2)))]
edges = garden.buffer(-0.1)
near = [p for p in spots if edges.contains(Point(p)) and edges.exterior.distance(Point(p)) < rng.exponential(0.5)]
index = iter(near[:1500])
litter(lambda: (lambda p: (*p, land(*p) + 0.05))(next(index)), min(1500, len(near)), 0.2)

# --- 물건 ----------------------------------------------------------------------
def bench(u, v, z, along):
    """긴 나무 의자(사진의 앞채 처마 밑)"""
    a, b2 = (0.7, 0.14) if along == "u" else (0.14, 0.7)
    block("wood", u - a, u + a, v - b2, v + b2, z + 0.42, z + 0.46, (0.28, 0.16, 0.09))
    for s in (-0.8, 0.8):
        x, y = (u + a * s, v) if along == "u" else (u, v + b2 * s)
        w, d = (0.03, b2 * 0.9) if along == "u" else (a * 0.9, 0.03)
        block("wood", x - w, x + w, y - d, y + d, z, z + 0.42, (0.22, 0.12, 0.07), False)


f = FLOOR["앞채"]
for u, v in ((2.6, 6.3), (10.9, 6.3), (2.6, 3.1), (11.2, 3.0)):
    bench(u, v, f, "u")
f = FLOOR["가운데채"]
for u in (2.0, 3.1, 10.9, 12.0):
    for v in (22.6, 24.2, 25.8):
        bench(u, v, f, "v")
place("table_meal", 2.4, 27.0, f, (0, -1))
place("altar_home", 11.7, 27.77, f + 1.4, (0, -1))
place("clock_calendar", 3.4, 27.77, f + 1.7, (0, -1))
place("lamp_tube", 0.45, 24.4, f + 3.1, (1, 0))
place("lamp_tube", 13.55, 24.4, f + 3.1, (-1, 0))
place("lamp_tube", 3.0, 2.08, FLOOR["앞채"] + 3.2, (0, 1))
place("shoe_rack", 0.45, 5.0, FLOOR["앞채"], (1, 0))
place("tub_blue", 9.6, 17.9, FLOOR["앞마당"], (-1, 0))  # 사진: 동쪽 날개 벽 앞의 푸른 통
place("tub_blue", 4.9, 30.6, FLOOR["뒷마당"], (1, 0))
place("barrel_red", 8.7, 39.0, FLOOR["뒷마당"], (-1, 0))
for u, v in ((4.7, 9.6), (4.7, 13.7), (9.6, 13.0), (4.9, 33.0), (8.6, 35.0), (8.6, 31.0)):
    place("plant_pot", u, v, FLOOR["앞마당" if v < 20 else "뒷마당"], (1 if u < 7 else -1, 0))
place("laundry_across", 6.8, 36.0, FLOOR["뒷마당"] + 2.35, (0, 1))


# --- 뒤채의 청소년 센터(青年中心) ---------------------------------------------------
# 확인: 골목 지도의 青年中心, 주민 회고(thenewslens 98486)의 입구 오른쪽 탁구대, 정면 카운터, 안쪽 장난감과 책과 장기방,
# 거리 기록(lichokiu)의 신문 보는 방, 康樂棋, 놀이방. 추정: 1987년에도 그대로였다는 것, 크기와 생김새, 자리
def legs(u0, u1, v0, v1, z, top, color, r=0.03):
    for u in (u0 + 0.12, u1 - 0.12):
        for v in (v0 + 0.1, v1 - 0.1):
            block("wood", u - r, u + r, v - r, v + r, z, top, color, False)


def stool(u, v, z):
    block("wood", u - 0.15, u + 0.15, v - 0.15, v + 0.15, z + 0.41, z + 0.45, (0.2, 0.09, 0.05))
    legs(u - 0.23, u + 0.23, v - 0.21, v + 0.21, z, z + 0.41, (0.16, 0.08, 0.05), 0.018)


f = FLOOR["뒤채"]
pu, pv, top = 10.75, 46.2, f + 0.76  # 탁구대 2.74 x 1.525m
block("wood", pu - 1.37, pu + 1.37, pv - 0.7625, pv + 0.7625, top - 0.03, top, (0.025, 0.085, 0.055))
legs(pu - 1.37, pu + 1.37, pv - 0.7625, pv + 0.7625, f, top - 0.03, (0.12, 0.09, 0.06))
for a in (-0.7625, 0.7425):  # 가장자리와 가운데의 흰 줄
    block("render", pu - 1.37, pu + 1.37, pv + a, pv + a + 0.02, top, top + 0.002, (1.2,) * 3, False)
for a in (-1.37, 1.35):
    block("render", pu + a, pu + a + 0.02, pv - 0.7625, pv + 0.7625, top, top + 0.002, (1.2,) * 3, False)
block("render", pu - 1.37, pu + 1.37, pv - 0.002, pv + 0.002, top, top + 0.002, (1.2,) * 3, False)
block("wood", pu - 0.006, pu + 0.006, pv - 0.88, pv + 0.88, top + 0.01, top + 0.14, (0.05, 0.08, 0.07), False)
block("render", pu - 0.009, pu + 0.009, pv - 0.88, pv + 0.88, top + 0.14, top + 0.155, (1.2,) * 3, False)
for a, b2 in ((-0.9, -0.25), (0.8, 0.3)):  # 놓아 둔 라켓
    block("wood", pu + a - 0.08, pu + a + 0.08, pv + b2 - 0.075, pv + b2 + 0.075, top + 0.002, top + 0.014, (0.24, 0.03, 0.02), False)
    block("wood", pu + a + 0.08, pu + a + 0.18, pv + b2 - 0.014, pv + b2 + 0.014, top + 0.002, top + 0.02, (0.3, 0.2, 0.11), False)
block("wood", 5.0, 8.6, 47.75, 48.2, f, f + 1.02, (0.075, 0.12, 0.095))  # 놀이 기구를 빌려주는 카운터
block("wood", 4.95, 8.65, 47.68, 48.24, f + 1.02, f + 1.06, (0.27, 0.17, 0.09))
block("render", 5.5, 5.8, 47.8, 48.05, f + 1.06, f + 1.075, (1.1, 1.08, 0.95), False)  # 빌려 간 사람을 적는 장부
place("clock_calendar", 7.6, 48.42, f + 1.75, (0, -1))
for i, u in enumerate((2.1, 3.5)):  # 康樂棋: 구멍 뚫린 네모 판
    v, c2 = (45.4, 47.0)[i], f + 0.78
    block("boards", u - 0.45, u + 0.45, v - 0.45, v + 0.45, c2 - 0.04, c2, (0.75, 0.6, 0.4))
    legs(u - 0.45, u + 0.45, v - 0.45, v + 0.45, f, c2 - 0.04, (0.14, 0.08, 0.05))
    for a, w, b2, d in ((0, 0.45, -0.43, 0.02), (0, 0.45, 0.43, 0.02), (-0.43, 0.02, 0, 0.45), (0.43, 0.02, 0, 0.45)):
        block("wood", u + a - w, u + a + w, v + b2 - d, v + b2 + d, c2, c2 + 0.05, (0.18, 0.07, 0.04), False)
    for a in (-0.35, 0.35):
        for b2 in (-0.35, 0.35):
            block("wood", u + a - 0.035, u + a + 0.035, v + b2 - 0.035, v + b2 + 0.035, c2, c2 + 0.002, (0.01,) * 3, False)
    for _ in range(9):
        a, b2 = rng.uniform(-0.28, 0.28, 2)
        block("wood", u + a - 0.018, u + a + 0.018, v + b2 - 0.018, v + b2 + 0.018, c2, c2 + 0.012, (0.3, 0.03, 0.02) if rng.random() < 0.5 else (0.03, 0.08, 0.05), False)
    stool(u - 0.75, v, f)
    stool(u + 0.72, v, f)
for z in (0.05, 0.5, 0.95, 1.4, 1.8):  # 서쪽 벽의 책과 장난감 선반
    block("wood", 0.33, 0.63, 44.5, 46.9, f + z, f + z + 0.03, (0.25, 0.15, 0.08), False)
for v in (44.5, 45.7, 46.88):
    block("wood", 0.33, 0.63, v, v + 0.025, f, f + 1.83, (0.25, 0.15, 0.08))
for z in (0.53, 0.98, 1.43):
    v = 44.56
    while v < 46.8:
        w = rng.uniform(0.015, 0.045)
        if abs(v - 45.7) > 0.07 and rng.random() < 0.9:
            block("wood", 0.36, 0.36 + rng.uniform(0.14, 0.2), v, v + w, f + z, f + z + rng.uniform(0.2, 0.29), [(0.3, 0.05, 0.04), (0.05, 0.1, 0.22), (0.4, 0.35, 0.2), (0.06, 0.18, 0.1), (0.42, 0.42, 0.38)][int(rng.integers(5))], False)
        v += w + 0.004
for v in (44.8, 45.2, 46.0, 46.5):
    block("wood", 0.38, 0.6, v, v + 0.26, f + 0.08, f + 0.3, [(0.35, 0.2, 0.04), (0.05, 0.13, 0.25), (0.3, 0.05, 0.04)][int(rng.integers(3))], False)
place("lamp_tube", 0.45, 45.7, f + 2.9, (1, 0))
place("lamp_tube", 12.95, 46.2, f + 2.9, (-1, 0))
place("lamp_tube", 6.8, 48.42, f + 2.6, (0, -1))

# --- 마당을 둘러싼 높은 건물의 창살, 빨래, 차양(사진). 자리는 지어낸 것이고 외벽 그림(facade.gdshader)의 칸에 맞춘다 ----
many = {}
CAGES = ("cage_heart", "cage_mesh", "cage_lattice", "cage_arch", "cage_blue", "cage_white", "cage_shut", "rack_plants")


def habit(name):
    """건물마다 다른 철창의 비율"""
    w = np.random.default_rng(sum(map(ord, name)) * 31).random(len(CAGES)) ** 3 + 0.03
    return w / w.sum()


tops = {r["id"]: float(r["옥상_해발"]) for path in ("data/city_heights.csv", "data/graybox_floors.csv") for r in csv.DictReader(open(path, encoding="utf-8-sig"))}
cells |= {b["id"]: Polygon([back(*p) for p in b["poly"]]).buffer(0) for b in promoted()}  # 계단실까지 만드는 건물
reach = site.buffer(1.2)
for k, cell in cells.items():
    if k in conf["대신하는_칸"] or k not in tops or cell.distance(site) > 1.0:
        continue
    ring = list(shapely.geometry.polygon.orient(cell, 1).exterior.coords)
    for a, b2 in zip(ring, ring[1:]):
        long = math.dist(a, b2)
        if long < 1.5:
            continue
        d = ((b2[0] - a[0]) / long, (b2[1] - a[1]) / long)
        n = (d[1], -d[0])
        p, q, m = world((*a, 0)), world((*b2, 0)), turn((*n, 0))
        along = (m[2], -m[0])
        coord = lambda w: w[0] * along[0] + w[2] * along[1] + m[0] * 3.7 + m[2] * 1.9
        lo, hi = coord(p), coord(q)
        for i in range(math.floor(min(lo, hi) / 2.3), math.ceil(max(lo, hi) / 2.3)):
            t = ((i + 0.5) * 2.3 - lo) / (hi - lo) * long
            if not 0.85 < t < long - 0.85:
                continue
            spot = (a[0] + d[0] * t, a[1] + d[1] * t)
            front = (spot[0] + n[0] * 0.8, spot[1] + n[1] * 0.8)
            if not reach.contains(Point(front)) or others.contains(Point(front)):
                continue
            tall = unary_union([area[h] for h in area]).distance(Point(front)) < 0.6
            for s in range(40):
                z = tops[k] - (s + 1) * 2.7
                if z < earth(*spot) + (8.5 if tall else 2.6):
                    break
                pick = rng.random()
                yaw = round(math.degrees(math.atan2(m[0], m[2])), 2)
                put = lambda prop, h, side=0.0: many.setdefault(prop, []).append([round(c, 3) for c in world((spot[0] + d[0] * side + n[0] * 0.02, spot[1] + d[1] * side + n[1] * 0.02, z + h))] + [yaw])
                # 사진 fl_2575b13f: 층마다 이어 단 철창에 골판 차양, 넘칠 듯한 화분과 빨래. 건물마다 많이 쓰는 철창이 다르다(고르는 비율은 추정)
                if pick < 0.56:
                    put(str(rng.choice(CAGES, p=habit(k))), 0.9)
                elif pick < 0.76:
                    put(str(rng.choice(("win_teal_open", "win_floral", "win_cream", "win_rust"))), 0.95)
                    put(str(rng.choice(("awning_long", "awning_zinc", "awning_stripe"), p=(0.55, 0.35, 0.1))), 2.2)
                elif pick < 0.84:
                    put(str(rng.choice(("ac_slots", "ac_brown", "ac_cross"))), 1.35, 0.3)
                if rng.random() < 0.3:
                    put(str(rng.choice(("rack_shirts", "laundry_line"))), 1.75 if pick >= 0.76 else 2.45)

# --- 걷는 길 --------------------------------------------------------------------
A, M, Y1, Y2, B = FLOOR["앞채"], FLOOR["가운데채"], FLOOR["앞마당"], FLOOR["뒷마당"], FLOOR["뒤채"]
main = way([(6.8, -9.2, land(6.8, -9.2)), (6.95, -5, land(6.95, -5)), (6.95, -1.6, land(6.95, -1.6)), (6.95, 0.6, A), (6.95, 4.5, A), (6.95, 9.0, Y1), (6.95, 13, Y1), (7.0, 18.9, Y1), (7.0, 21.6, M), (7.0, 26.8, M), (7.0, 29.6, Y2), (6.8, 35, Y2), (6.8, 41.8, Y2), (6.8, 45.0, B), (6.8, 46.9, B)])
side = way([(7.0, 18.2, Y1), (3.0, 19.97, Y1), (-0.8, 19.97, lane(20)), (-0.85, 10, lane(10)), (-0.85, 1.0, lane(1)), (-1.2, -1.2, land(-1.2, -1.2)), (4.4, -1.7, land(4.4, -1.7)), (6.9, -2.2, land(6.9, -2.2))])
north = way([(-0.85, 19.97, lane(20)), (-0.85, 30, lane(30)), (-0.85, 42.6, lane(42.6))])
hall = way([(5.3, -1.9, land(5.3, -1.9)), (0, -1.6, land(0, -1.6)), (-4.0, -4.0, land(-4, -4)), (mid, -4.6, land(mid, -4.6)), (mid, 0.35, FLOOR["학교"])])
route = json.load(open("game/data/route.json"))
route["routes"] = [r for r in route["routes"] if r["kind"] != "yamen"] + [{"id": f"Y{i + 1:02d}", "kind": "yamen", "pts": p} for i, p in enumerate((main, side, north, hall))]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)

count = save("yamen", many=many, label={"text": "ALMSHOUSE", "size": 0.0036, "color": [0.05, 0.045, 0.04], "at": world((6.95, 1.655, FLOOR["앞채"] + 2.91)), "yaw": round(math.degrees(math.atan2(*[turn((0, -1, 0))[i] for i in (0, 2)])), 2)})
print("관아", count, "충돌", len(solid) // 9, "소품", len(props), "둘레 외벽", {k: len(v) for k, v in many.items()}, "쓰레기 자리", len(near))
