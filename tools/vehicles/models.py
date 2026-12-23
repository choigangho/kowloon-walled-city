"""1980년대 홍콩 거리의 차 12종.

python3 tools/vehicles/models.py [이름 ...]  →  game/vehicles/*.gltf, data/vehicles.csv
성채 앞 東頭村道 사진(GW22835, GW22836, fl_bc1fcfc1, WM017)에 찍힌 차를 보고 모양을 잡았다. 상표와 차 이름은 넣지 않았다.
몸통과 네 바퀴가 따로 있어 나중에 바퀴를 굴리고 앞바퀴를 꺾을 수 있다.
"""
import csv
import json
import sys

import numpy as np
import shapely
from scipy.interpolate import PchipInterpolator
from shapely.geometry import Point, box

from parts import AMBER, CLEAR, STEEL, STOP, WARM, arches, flare, front, lamp, lines, mirror, plates, rear, round_lamp, seat, steering, under, well, wheel, wheels, wiper
from shell import BLACK, BOTH, DARK, ROOT, Car, Ring, V, rounded, rrect

ART = json.load(open(ROOT / "tools/vehicles/art.json"))
OUT = ROOT / "game/vehicles"
MODELS = {}
WHITE = (1, 1, 1)


def model(name, basis, note, colors, solid):
    """colors: [몸 색, 둘째 색]의 목록. solid: 부딪히는 상자 (뒤, 앞, 반너비, 아래, 위)의 목록"""
    def wrap(fn):
        MODELS[name] = dict(fn=fn, basis=basis, note=note, colors=colors, solid=solid)
        return fn
    return wrap


# --- 승용차 -------------------------------------------------------------------
def saloon(m, base, over, half, belt, roof, glass, rake, pillars, nose=-0.10, tail=-0.02, sill=0.21, tyre=(0.305, 0.18, 0.18), hatch=False, chrome=True, silver=False, cabin=(0.33, 0.27, 0.20), wheel_kind="cap", face="grille", lamps="quad", strip=True):
    """세 칸짜리 승용차와 해치백. glass는 창 아래쪽의 (뒤, 앞) x, rake는 지붕에서 물러난 거리, pillars는 (앞문 앞, 가운데 기둥, 뒷문 뒤) x"""
    x0, x1 = -base / 2 - over[1], base / 2 + over[0]
    g0, g1 = glass
    y, tw, rim = tyre
    ra = y + 0.045
    droop = PchipInterpolator([x0 - 0.2, x0 + 0.05, g0, g1, x1 - 0.25, x1 + 0.2], [tail - 0.02, tail, 0, 0, nose * 0.75, nose * 1.25])
    L = Ring(x0, x1, half, 0.13, [(sill, 0.955, -0.05, 0.05), (sill + 0.14, 0.985, -0.01, 0.01), (belt - 0.32, 1.0, 0, 0), (belt - 0.16, 0.992, -0.005, 0.005), (belt - 0.04, 0.965, -0.03, 0.02)], bow=(0.08, 0.05), power=9, lift=droop)
    hole = arches(L, base, y, ra)
    low = box(0, sill, L.end, L.v1)
    L.panel(m, "tint", low.difference(hole), color=WHITE)
    flare(L, m, base, y, ra, sill)
    for x in (base / 2, -base / 2):
        well(m, x, y, ra, half * 0.97)
    top = L.cap(m, "tint", 0.04, 0.035, color=WHITE)
    under(m, x0 + 0.25, x1 - 0.2, half - 0.30, 0.17, sill + 0.12)
    under(m, -base / 2 + ra + 0.02, base / 2 - ra - 0.02, half * 0.93, 0.18, sill + 0.04)

    # 유리칸
    gh, gv = half * 0.935, belt - 0.012
    G = Ring(g0, g1, gh, 0.10, [(gv, 1, 0, 0), (gv + (roof - 0.09 - gv) * 0.5, 0.935, -rake[0] * 0.5, rake[1] * 0.5), (roof - 0.09, 0.855, -rake[0], rake[1])], bow=(0.09, 0.07), power=1)
    a, b, c = pillars
    lo, hi = belt + 0.045, roof - 0.115
    su = G.side
    screen = front(G, G.a + 0.045, lo + 0.01, hi, 0.05)
    back = rear(G, G.a + 0.02, lo + 0.03, hi - 0.01, 0.06)
    slope = lambda v: 0.0
    one = rounded([(su(g1 - 0.17), lo), (su(b + 0.035), lo), (su(b + 0.035), hi), (su(g1 - 0.17), hi)], 0.03)
    two = rounded([(su(b - 0.035), lo), (su(c), lo), (su(c + 0.02), hi), (su(b - 0.035), hi)], 0.03)
    panes = [one, two]
    if hatch:
        panes.append(rounded([(su(c - 0.07), lo), (su(g0 + 0.17), lo + 0.02), (su(g0 + 0.20), hi), (su(c - 0.05), hi)], 0.04))
    holes = shapely.union_all([screen, back, *panes])
    shell = box(0, gv, G.end, G.v1).difference(holes)
    trim = "chrome" if chrome else "rubber"
    edge = (0.62, 0.62, 0.62) if chrome else (0.05, 0.05, 0.05)
    G.panel(m, "band", shell, color=WHITE)
    G.panel(m, "matt", shell, -0.022, inside=True, color=(0.42, 0.40, 0.36))
    G.cap(m, "band", 0.085, 0.035, color=WHITE)
    G.cap(m, "matt", 0.085, 0.035, color=(0.45, 0.43, 0.39), inside=True)
    G.window(m, screen, frame=edge, mat=trim)
    G.window(m, back, frame=edge, mat=trim)
    for p in panes:
        G.window(m, p, frame=edge, mat=trim, rim=0.012)
    G.panel(m, "matt", box(su(b + 0.03), lo, su(b - 0.03), hi), 0.004, color=BLACK)
    vent = su(g1 - 0.42)
    G.panel(m, trim, box(vent, lo, vent + 0.012, hi), 0.002, color=edge)

    # 문틈과 손잡이
    seat_line = L.v1 - 0.004
    for x in (a, b):
        L.seam(m, [(L.side(x), sill + 0.07), (L.side(x), seat_line)])
    L.seam(m, [(L.side(a), sill + 0.07), (L.side(-base / 2 + ra + 0.02), sill + 0.07)])
    k = np.linspace(0.12, 1.25, 9)
    curve = [(L.side(-base / 2 + (ra + 0.045) * np.cos(t)), y + (ra + 0.045) * np.sin(t)) for t in k]
    L.seam(m, [*curve, (L.side(c - 0.03), belt - 0.18), (L.side(c - 0.03), seat_line)])
    for x in (b + 0.17, c + 0.12):
        L.raised(m, "chrome" if chrome else "matt", rrect(L.side(x + 0.07), belt - 0.150, L.side(x - 0.07), belt - 0.118, 0.012), 0.022, color=(0.62, 0.62, 0.62) if chrome else BLACK)
    if strip:  # 옆구리의 고무 띠
        band = box(L.side(base / 2 - ra - 0.05), belt - 0.365, L.side(-base / 2 + ra + 0.05), belt - 0.325)
        L.raised(m, "matt", band.difference(shapely.union_all([box(L.side(x) - 0.006, 0, L.side(x) + 0.006, 2) for x in (a, b)])), 0.012, color=BLACK)
    L.seam(m, [(L.side(-base / 2 - 0.12), belt - 0.22), (L.side(-base / 2 - 0.27), belt - 0.22), (L.side(-base / 2 - 0.27), belt - 0.10), (L.side(-base / 2 - 0.12), belt - 0.10), (L.side(-base / 2 - 0.12), belt - 0.22)], 0.005, (-1,))

    # 앞: 라디에이터 그릴, 네모 등
    fv0, fv1 = 0.50, belt - 0.115
    ug = half * 0.46
    grille = front(L, ug - 0.01, fv0 + 0.02, fv1, 0.01)
    L.panel(m, "matt", front(L, L.a + 0.02, fv0, fv1 + 0.012, 0.015), 0.002, color=DARK)
    if face == "grille":
        L.raised(m, "chrome" if chrome else "matt", grille.buffer(0.012).difference(grille).intersection(box(0, 0, 9, 9)), 0.016, color=(0.6, 0.6, 0.6) if chrome else BLACK)
        for v in np.linspace(fv0 + 0.045, fv1 - 0.03, 5):
            L.raised(m, "chrome" if chrome else "matt", box(0, v - 0.004, ug - 0.015, v + 0.004), 0.010, color=(0.45, 0.45, 0.45) if chrome else (0.16, 0.16, 0.16))
        for u in np.linspace(0.07, ug - 0.07, 5):
            L.raised(m, "matt", box(u - 0.003, fv0 + 0.03, u + 0.003, fv1 - 0.01), 0.008, color=(0.16, 0.16, 0.16))
    else:
        L.raised(m, "matt", box(0, (fv0 + fv1) / 2 - 0.02, ug, (fv0 + fv1) / 2 + 0.02), 0.012, color=(0.14, 0.14, 0.14))
    ue = L.a - 0.02
    if lamps == "quad":
        mid = (ug + ue) / 2
        for p, q in ((ug + 0.012, mid - 0.008), (mid + 0.008, ue)):
            lamp(L, m, rrect(p, fv0 + 0.03, q, fv1 - 0.012, 0.012), WARM)
    else:
        lamp(L, m, rrect(ug + 0.012, fv0 + 0.03, ue, fv1 - 0.012, 0.02), WARM)
    lamp(L, m, rrect(ue + 0.022, fv0 + 0.03, L.b + 0.05, fv1 - 0.012, 0.012), AMBER, frame=False)

    # 뒤: 가로로 긴 등
    if hatch:
        rv0, rv1, ru = 0.56, belt - 0.11, L.back(half * 0.70)
    else:
        rv0, rv1, ru = 0.57, belt - 0.13, L.back(half * 0.44)
    wrap = L.c + 0.03
    cut = ru - (ru - wrap) * 0.34
    lamp(L, m, box(wrap, rv0, ru, rv1), STOP, 0.010, chrome)
    L.panel(m, "lens", box(wrap, rv0 + 0.01, wrap + (ru - wrap) * 0.33, rv1 - 0.01), 0.0125, color=AMBER)
    L.panel(m, "lens", box(cut, rv0 + 0.012, ru - 0.012, (rv0 + rv1) / 2), 0.0125, color=CLEAR)
    if not hatch:
        L.panel(m, "matt", rear(L, half * 0.42, rv0 - 0.01, rv1, 0.012), 0.002, color=(0.13, 0.13, 0.13))
        L.seam(m, [(L.back(half * 0.70), rv1 + 0.03), (L.back(0), rv1 + 0.03)])
    else:
        G.panel(m, "matt", rear(G, 0.02, lo - 0.02, lo + 0.03, 0.008), 0.012, color=BLACK)
        L.seam(m, [(L.back(half * 0.66), 0.50), (L.back(half * 0.66), L.v1)])
        L.seam(m, [(L.back(half * 0.66), 0.50), (L.back(0), 0.50)])
        wiper(G, m, G.back(0.0), lo + 0.01, G.back(0.32), lo + 0.05)

    # 범퍼
    bt = (0.60, 0.60, 0.60) if chrome else (0.11, 0.11, 0.115)
    bm = "chrome" if chrome else "matt"
    for shape in (box(0, 0.335, L.side(base / 2 + ra + 0.07), 0.475), box(L.side(-base / 2 - ra - 0.07), 0.335, L.end, 0.475)):
        L.raised(m, bm, shape, 0.055, color=bt)
        inner = shape.intersection(box(0, 0.355, L.end, 0.455))
        L.raised(m, bm, inner, 0.075, color=bt, base=0.05)
        L.raised(m, "matt", inner.intersection(box(0, 0.385, L.end, 0.425)), 0.088, color=BLACK, base=0.07)
    lamp(L, m, rrect(half * 0.60, 0.365, half * 0.80, 0.445, 0.01), AMBER, 0.092, False)

    # 보닛과 트렁크의 이음, 와이퍼 앞 공기 구멍
    edge_z = half * 0.86
    row = lambda xs, z: [(x, top(x, z) - 0.0005, z) for x in xs]
    for z in (edge_z, -edge_z):
        lines(m, row(np.linspace(g1 + 0.02, x1 - 0.12, 9), z))
        if not hatch:
            lines(m, row(np.linspace(x0 + 0.10, g0 - 0.03, 6), z))
    across = lambda x: [(x, top(x, z) - 0.0005, z) for z in np.linspace(-edge_z, edge_z, 9)]
    lines(m, across(g1 + 0.055))
    if not hatch:
        lines(m, across(g0 - 0.06))
    lines(m, [(g1 + 0.03, top(g1, z), z) for z in np.linspace(-edge_z * 0.8, edge_z * 0.8, 7)], 0.035, 0.001, (0.05, 0.05, 0.05))
    wiper(G, m, 0.12, lo - 0.01, 0.52, lo + 0.05, (1,))
    wiper(G, m, 0.50, lo - 0.01, 0.10, lo + 0.05, (-1,))
    mirror(m, g1 - 0.24, belt + 0.07, half * 0.90, 0.13, (0.05, 0.10, 0.17), BLACK)

    # 실내
    m.color(0.09, 0.085, 0.08)
    m.box("matt", (g1 - g0 - 0.12, 0.10, half * 1.72), ((g0 + g1) / 2, 0.30, 0), 0.0)
    m.color(*cabin)
    for s in BOTH:
        m.box("seat", (g1 - g0 - 0.3, belt - 0.40, 0.03), ((g0 + g1) / 2 - 0.05, (belt + 0.36) / 2, s * half * 0.86), 0)
    m.color(0.08, 0.08, 0.08)
    m.box("matt", (0.42, 0.24, half * 1.70), (g1 - 0.20, belt - 0.10, 0), 0.04)
    m.box("matt", (0.40, 0.05, half * 1.62), (g0 + 0.27, belt - 0.02, 0), 0.01)
    m.box("matt", (0.05, belt - 0.3, half * 1.66), (g0 + 0.10, (belt + 0.25) / 2, 0), 0)
    fx = b + 0.18
    for z in (-0.36, 0.36):
        seat(m, fx, 0.50, z, 0.54, cabin)
    seat(m, max(c - 0.02, g0 + 0.50), 0.50, 0, half * 1.55, cabin, 0.50, 0.46, False)
    steering(m, g1 - 0.42, belt - 0.01, 0.36)
    m.color(0.2, 0.2, 0.2)
    m.tube("matt", [(-base / 2 - 0.3, 0.22, 0.42), (x0 + 0.02, 0.22, 0.44)], 0.022, 10)
    m.color(0.5, 0.5, 0.5)
    m.rod("chrome", (g1 + 0.18, top(g1 + 0.18, 0.66) - 0.01, -half * 0.84), (g1 - 0.12, top(g1) + 0.62, -half * 0.86), 0.0025, 4)
    wheels(m, base, half * 2 - tw - 0.03, y, tw, rim, wheel_kind)
    return L, G, top


def saloon_plates(L, rear_y=0.56, front_y=0.40):
    fx = L.at(0, 0.40)[0][0] + 0.095
    rx = L.at(L.end, 0.60)[0][0]
    return {"front": [fx, front_y], "rear": [rx - 0.012, rear_y + 0.075]}


CREAM = (0.80, 0.76, 0.64)


def taxi_gear(m, G, L, roof, a, b, belt):
    """지붕 표시등, 문의 글씨, 앞유리의 빈 차 깃발"""
    m.color(0.86, 0.85, 0.76)
    m.box("matt", (0.13, 0.13, 0.42), (0.02, roof + 0.075, 0), 0.02)
    m.color(*BLACK)
    m.box("matt", (0.10, 0.03, 0.46), (0.02, roof + 0.008, 0), 0.005)
    for s in BOTH:
        x, z = 0.02 + s * 0.0665, s * 0.195
        m.cell(ART["taxi_roof"], [(x, roof + 0.022, z), (x, roof + 0.022, -z), (x, roof + 0.128, -z), (x, roof + 0.128, z)], (s, 0, 0))
        u, w = L.side((a + b) / 2), 0.17
        x_mid = (a + b) / 2
        p = [L.at(L.side(x_mid - w * s * e), v, 0.004)[0] * (1, 1, s) for e, v in ((1, belt - 0.30), (-1, belt - 0.30), (-1, belt - 0.13), (1, belt - 0.13))]
        m.cell(ART["taxi_door"], p, (0, 0, s))
    p = [G.at(u, v, -0.05)[0] * (1, 1, -1) for u, v in ((0.42, belt + 0.09), (0.66, belt + 0.09), (0.66, belt + 0.16), (0.42, belt + 0.16))]
    m.cell(ART["for_hire"], p, (1, 0.3, 0))


TAXI = [[(0.52, 0.045, 0.035), (0.62, 0.63, 0.63)]]


@model("taxi", "사진", "빨간 몸에 은색 지붕의 큰 세단 택시. 네모 등 네 개와 도금 범퍼(GW22836 오른쪽). 은색 지붕은 1974년부터의 도색 기록", TAXI, [(-2.42, 2.22, 0.85, 0.2, 0.95), (-1.35, 0.55, 0.75, 0.95, 1.45)])
def _(m):
    L, G, top = saloon(m, 2.69, (0.84, 1.10), 0.845, 0.90, 1.43, (-1.62, 0.92), (0.66, 0.44), (0.80, -0.16, -1.02), nose=-0.065)
    taxi_gear(m, G, L, 1.445, 0.80, -0.16, 0.90)
    return saloon_plates(L)


@model("taxi_small", "사진", "조금 작은 네 자리 세단 택시. 가로로 긴 뒷등(GW22836 가운데 뒷모습). 1980년대 초에 작은 차가 들어왔다는 기록", TAXI, [(-2.25, 2.08, 0.83, 0.2, 0.92), (-1.25, 0.55, 0.72, 0.92, 1.4)])
def _(m):
    L, G, top = saloon(m, 2.50, (0.83, 0.98), 0.825, 0.88, 1.385, (-1.52, 0.86), (0.70, 0.52), (0.76, -0.16, -0.96), nose=-0.13, chrome=False, lamps="wide", tyre=(0.29, 0.175, 0.17), cabin=(0.12, 0.12, 0.13))
    taxi_gear(m, G, L, 1.40, 0.76, -0.16, 0.88)
    return saloon_plates(L)


SEDANS = [[(0.80, 0.80, 0.77)] * 2, [(0.30, 0.42, 0.52)] * 2, [(0.52, 0.53, 0.53)] * 2, [(0.55, 0.47, 0.34)] * 2, [(0.10, 0.12, 0.17)] * 2, [(0.32, 0.07, 0.07)] * 2]


@model("sedan", "사진", "흰 세단. 검은 범퍼와 가로로 긴 뒷등(GW22836 앞쪽 가운데). 흰색 밖의 색은 추정", SEDANS, [(-2.15, 1.98, 0.82, 0.2, 0.9), (-1.25, 0.5, 0.7, 0.9, 1.38)])
def _(m):
    L, G, top = saloon(m, 2.40, (0.80, 0.95), 0.82, 0.89, 1.38, (-1.44, 0.82), (0.72, 0.46), (0.74, -0.18, -0.94), nose=-0.15, tail=0.02, chrome=False, face="plain", lamps="wide", tyre=(0.285, 0.17, 0.165), cabin=(0.20, 0.21, 0.24), wheel_kind="cover")
    return saloon_plates(L)


HATCHES = [[(0.62, 0.075, 0.05)] * 2, [(0.78, 0.77, 0.72)] * 2, [(0.20, 0.33, 0.50)] * 2, [(0.66, 0.60, 0.40)] * 2]


@model("hatch", "사진", "다섯 문 해치백. 크고 비스듬한 뒷유리와 뒷와이퍼, 양끝의 호박색 등(GW22836 맨 앞의 빨간 차). 빨간색 밖의 색은 추정", HATCHES, [(-1.95, 1.93, 0.82, 0.2, 0.9), (-1.8, 0.5, 0.72, 0.9, 1.38)])
def _(m):
    L, G, top = saloon(m, 2.40, (0.78, 0.76), 0.82, 0.90, 1.39, (-1.89, 0.80), (0.70, 0.42), (0.72, -0.20, -0.98), nose=-0.16, tail=0.0, hatch=True, chrome=False, face="plain", lamps="wide", tyre=(0.285, 0.17, 0.165), cabin=(0.22, 0.20, 0.19))
    return saloon_plates(L, 0.50)


# --- 승합차 -------------------------------------------------------------------
def van(m, police=False):
    base, y, ra, half, sill = 2.34, 0.315, 0.37, 0.845, 0.27
    x0, x1 = -base / 2 - 1.13, base / 2 + 0.96
    top_v = 1.76
    R = Ring(x0, x1, half, 0.17, [(sill, 0.95, -0.07, 0.05), (0.42, 0.99, -0.01, 0.0), (0.92, 1.0, 0, 0), (1.02, 0.995, -0.03, 0.01), (1.40, 0.94, -0.26, 0.06), (top_v, 0.875, -0.52, 0.13)], bow=(0.08, 0.05), power=3)
    lo, hi = 1.06, 1.68
    su = R.side
    hole = arches(R, base, y, ra)
    screen = front(R, R.a + 0.05, lo, hi, 0.07)
    back = rear(R, R.a - 0.02, lo + 0.04, hi - 0.03, 0.08)
    a, b, c = x1 - 0.30, x1 - 1.18, x1 - 2.28
    door = rounded([(su(a), lo), (su(b), lo), (su(b), hi), (su(a + 0.05), hi)], 0.04)
    vent = su(a - 0.20)
    mid = rrect(su(b - 0.12), lo + 0.02, su(c + 0.04), hi - 0.01, 0.06)
    tail = rrect(su(c - 0.06), lo + 0.02, su(x0 + 0.26), hi - 0.01, 0.06)
    panes = [door, mid, tail]
    body = box(0, sill, R.end, top_v).difference(shapely.union_all([hole, screen, back, *panes]))
    if police:
        R.panel(m, "tint", body.intersection(box(0, 0, R.end, hi + 0.02)), color=WHITE)
        R.panel(m, "band", body.intersection(box(0, hi + 0.02, R.end, 3)), color=WHITE)
    else:
        R.panel(m, "tint", body, color=WHITE)
    R.panel(m, "matt", body.intersection(box(0, 0.7, R.end, 3)), -0.025, inside=True, color=(0.45, 0.44, 0.40))
    top = R.cap(m, "band", 0.09, 0.045, color=WHITE)
    R.cap(m, "matt", 0.09, 0.045, color=(0.45, 0.44, 0.40), inside=True)
    for p in (screen, back, *panes):
        R.window(m, p)
    R.panel(m, "rubber", box(vent - 0.008, lo, vent + 0.008, hi), 0.0, color=BLACK)
    m_u = su((b - 0.12 + c + 0.04) / 2)
    R.panel(m, "rubber", box(m_u - 0.012, lo + 0.02, m_u + 0.012, hi - 0.01), 0.0, color=BLACK)
    flare(R, m, base, y, ra, sill)
    for x in (base / 2, -base / 2):
        well(m, x, y, ra, half * 0.98, 0.30)
    under(m, x0 + 0.2, x1 - 0.15, half - 0.32, 0.20, sill + 0.14)
    under(m, -base / 2 + ra + 0.02, base / 2 - ra - 0.02, half * 0.92, 0.22, sill + 0.05)
    # 문틈: 앞문, 왼쪽 미닫이문, 뒷문
    for x in (a + 0.10, b - 0.04):
        R.seam(m, [(su(x), 0.40 if x < base / 2 - ra else y + ra + 0.04), (su(x), hi + 0.04)])
    R.seam(m, [(su(a + 0.10), hi + 0.04), (su(b - 0.04), hi + 0.04)])
    R.seam(m, [(su(b - 0.04), 0.40), (su(base / 2 - ra - 0.01), 0.40)])
    R.seam(m, [(su(c), 0.38), (su(c), hi + 0.04), (su(b - 0.08), hi + 0.04), (su(b - 0.08), 0.38), (su(-base / 2 + ra + 0.05), 0.38)], sides=(-1,))
    R.raised(m, "matt", box(su(c), 0.985, su(x0 + 0.24), 1.005), 0.004, (-1,), DARK)
    R.seam(m, [(R.back(half * 0.86), 0.50), (R.back(half * 0.86), hi + 0.05), (R.back(0), hi + 0.05)])
    R.seam(m, [(R.back(half * 0.86), 0.50), (R.back(0), 0.50)])
    for x, s in ((b + 0.06, BOTH), (b - 0.20, (-1,))):
        R.raised(m, "matt", rrect(su(x + 0.07), 0.90, su(x - 0.07), 0.935, 0.01), 0.022, s, BLACK)
    R.raised(m, "matt", rear(R, 0.08, 0.86, 0.90, 0.01), 0.025, color=BLACK)
    # 앞: 낮은 그릴, 둥근 등을 네모 테에
    R.panel(m, "matt", front(R, R.a + 0.03, 0.60, 0.80, 0.03), 0.003, color=DARK)
    for v in (0.64, 0.68, 0.72, 0.76):
        R.raised(m, "matt", box(0, v - 0.005, half * 0.52, v + 0.005), 0.010, color=(0.2, 0.2, 0.2))
    lamp(R, m, rrect(half * 0.56, 0.62, R.a + 0.01, 0.785, 0.03), WARM)
    lamp(R, m, rrect(R.a + 0.03, 0.63, R.b + 0.03, 0.775, 0.02), AMBER, frame=False)
    lamp(R, m, box(R.c + 0.05, 0.60, R.back(half * 0.72), 0.90), STOP, frame=False)
    R.panel(m, "lens", box(R.c + 0.05, 0.80, R.back(half * 0.72), 0.89), 0.0125, color=AMBER)
    for shape in (box(0, 0.36, su(base / 2 + ra + 0.08), 0.50), box(su(-base / 2 - ra - 0.14), 0.36, R.end, 0.48)):
        R.raised(m, "matt", shape, 0.05, color=(0.70, 0.70, 0.68) if not police else (0.12, 0.12, 0.12))
        R.raised(m, "matt", shape.intersection(box(0, 0.40, R.end, 0.45)), 0.065, color=BLACK, base=0.04)
    wiper(R, m, 0.10, lo - 0.01, 0.56, lo + 0.08, (1,))
    wiper(R, m, 0.55, lo - 0.01, 0.10, lo + 0.08, (-1,))
    mirror(m, x1 - 0.36, 1.18, half * 0.98, 0.14, (0.05, 0.22, 0.14), BLACK, 0.09)
    # 실내
    m.color(0.10, 0.10, 0.10)
    m.box("matt", (x1 - x0 - 0.35, 0.06, half * 1.75), ((x0 + x1) / 2 - 0.02, 0.62, 0), 0)
    m.color(0.07, 0.07, 0.07)
    m.box("matt", (0.30, 0.26, half * 1.72), (x1 - 0.30, 0.94, 0), 0.04)
    for z in (-0.40, 0.40):
        seat(m, x1 - 0.95, 0.80, z, 0.50, (0.13, 0.14, 0.17))
    steering(m, x1 - 0.62, 1.10, 0.40, 0.20, 40)
    if police:
        for x in (-0.10, -0.95):
            seat(m, x, 0.80, 0, half * 1.5, (0.10, 0.11, 0.14), 0.5, 0.42, False)
        m.color(0.06, 0.06, 0.06)
        m.box("matt", (0.10, 0.04, 1.12), (0.72, top(0.7) + 0.05, 0), 0.01)
        for z, c in ((-0.42, (0.05, 0.12, 0.62)), (0.42, (0.05, 0.12, 0.62))):
            m.color(*c)
            m.lathe("lens", [(0.075, 0), (0.075, 0.09), (0.05, 0.13), (0, 0.14)], 16, (0.72, top(0.7) + 0.07, z))
        m.color(0.75, 0.75, 0.72)
        with m.at((0.70, top(0.7) + 0.15, 0), (0, 0, -90)):
            m.lathe("matt", [(0.03, -0.12), (0.035, 0.0), (0.09, 0.10)], 16, double=True)
        m.color(0.75, 0.76, 0.76)
        for x in (0.1, -0.5, -1.1, -1.7):
            m.rod("matt", (x, top(x) + 0.06, -0.62), (x, top(x) + 0.06, 0.62), 0.012)
        for z in (-0.62, 0.62):
            m.rod("matt", (0.1, top(0) + 0.06, z), (-1.7, top(0) + 0.06, z), 0.014)
            for x in (0.1, -0.8, -1.7):
                m.rod("matt", (x, top(x, z) - 0.01, z), (x, top(0) + 0.06, z), 0.012)
    else:  # 짐칸의 상자
        m.color(0.9, 0.9, 0.9)
        for x, h, z in ((-0.55, 0.34, -0.30), (-0.60, 0.30, 0.32), (-1.25, 0.42, 0.10), (-0.58, 0.28, -0.28)):
            m.box("carton", (0.52, h, 0.56), (x, 0.65 + h / 2 + (0.34 if h == 0.28 else 0), z), 0.005)
    m.color(0.2, 0.2, 0.2)
    m.tube("matt", [(-base / 2 - 0.4, 0.24, 0.5), (x0 + 0.02, 0.24, 0.5)], 0.022, 10)
    wheels(m, base, half * 2 - 0.21, y, 0.17, 0.18, "cap", color=(0.72, 0.72, 0.70))
    return {"front": [R.at(0, 0.43)[0][0] + 0.07, 0.43], "rear": [R.at(R.end, 0.62)[0][0] - 0.012, 0.66]}


VANS = [[(0.80, 0.79, 0.74)] * 2, [(0.80, 0.79, 0.74)] * 2, [(0.62, 0.64, 0.60)] * 2, [(0.22, 0.36, 0.46)] * 2, [(0.68, 0.62, 0.42)] * 2]


@model("van", "사진", "흰 승합차. 네모난 뒷유리와 세로 뒷등(GW22835 왼쪽). 길이·너비·높이는 1981년 판매 제원의 4.34~4.69×1.69×1.92m에 맞춤. 앞모습과 다른 색은 추정", VANS, [(-2.3, 2.1, 0.86, 0.25, 1.88)])
def _(m):
    return van(m)


@model("van_police", "사진", "남색 몸에 흰 지붕, 지붕 위 등을 단 승합차(GW22836 가운데). 글씨와 휘장은 사진에서 읽히지 않아 넣지 않음. 지붕 선반과 확성기는 추정", [[(0.035, 0.05, 0.11), (0.78, 0.78, 0.75)]], [(-2.3, 2.1, 0.86, 0.25, 1.95)])
def _(m):
    return van(m, True)


# --- 짐차 --------------------------------------------------------------------
def cab(m, x1, long, half, floor, belt, top_v, base, tyre_r, black_face=True, two_tone=None):
    """엔진 위에 앉은 납작한 앞머리. x1이 앞 끝"""
    ra = tyre_r + 0.075
    x0 = x1 - long
    R = Ring(x0, x1, half, 0.13, [(floor, 0.97, -0.03, 0), (floor + 0.25, 1.0, 0, 0), (belt, 0.995, -0.02, 0), (top_v, 0.885, -0.30, 0.02)], bow=(0.07, 0.0), power=1.5)
    su, lo, hi = R.side, belt + 0.05, top_v - 0.06
    arch = Point(su(base / 2), tyre_r).buffer(ra, quad_segs=14)
    screen = front(R, R.a + 0.02, lo, hi, 0.05)
    door = rounded([(su(x1 - 0.22), lo), (su(x0 + 0.24), lo), (su(x0 + 0.24), hi), (su(x1 - 0.20), hi)], 0.04)
    back = rear(R, half * 0.62, lo + 0.06, hi - 0.03, 0.04)
    body = box(0, floor, R.end, top_v).difference(shapely.union_all([arch, screen, door, back]))
    if black_face:
        mask = box(-1, 0, R.a + 0.06, floor + 0.27)
        R.panel(m, "matt", body.intersection(mask), color=(0.09, 0.09, 0.09))
        R.panel(m, "tint", body.difference(mask), color=WHITE)
    else:
        R.panel(m, "tint", body, color=WHITE)
    R.panel(m, "matt", body, -0.022, inside=True, color=(0.35, 0.34, 0.31))
    top = R.cap(m, "tint", 0.075, 0.03, color=WHITE)
    R.cap(m, "matt", 0.075, 0.03, color=(0.35, 0.34, 0.31), inside=True)
    for p in (screen, door, back):
        R.window(m, p)
    vent = su(x1 - 0.42)
    R.panel(m, "rubber", box(vent - 0.008, lo, vent + 0.008, hi), 0.0, color=BLACK)
    a = arch.buffer(0.02).difference(arch).intersection(box(0, floor, R.end, 3))
    R.raised(m, "tint", a, 0.012, color=WHITE)
    for s in BOTH:  # 바퀴 위 흙받기
        t = np.linspace(-0.1, np.pi + 0.1, 13)
        m.color(*DARK)
        m.grid("matt", np.array([[(base / 2 + ra * np.cos(q), tyre_r + ra * np.sin(q), s * z) for q in t] for z in (half - 0.015, half - 0.32)]))
    R.seam(m, [(su(x1 - 0.16), hi + 0.03), (su(x1 - 0.13), belt - 0.10), (su(base / 2 + ra * 0.72), tyre_r + ra * 0.72)])
    R.seam(m, [(su(x0 + 0.13), floor + 0.03), (su(x0 + 0.13), hi + 0.03), (su(x1 - 0.16), hi + 0.03)])
    R.raised(m, "matt", rrect(su(x0 + 0.34), belt - 0.13, su(x0 + 0.20), belt - 0.095, 0.01), 0.022, color=BLACK)
    R.seam(m, [(0, belt - 0.02), (R.a + 0.06, belt - 0.02)], 0.006)
    R.raised(m, "tint", front(R, half * 0.30, belt - 0.24, belt - 0.215, 0.008), 0.006, color=WHITE)
    lamp(R, m, rrect(R.a - 0.10, belt - 0.30, R.b - 0.02, belt - 0.16, 0.02), AMBER)
    p = R.at(np.array([half * 0.66]), np.array([floor + 0.16]))[0][0]
    for z in (half * 0.80, half * 0.62):
        x = R.at(np.array([min(z, R.a)]), np.array([floor + 0.15]))[0][0][0]
        round_lamp(m, x + 0.004, floor + 0.15, z, 0.070)
    for v in (floor + 0.10, floor + 0.15, floor + 0.20):
        R.raised(m, "matt", box(0, v - 0.006, half * 0.46, v + 0.006), 0.008, color=(0.22, 0.22, 0.22))
    wiper(R, m, 0.14, lo - 0.01, 0.58, lo + 0.05, (1,))
    wiper(R, m, 0.56, lo - 0.01, 0.12, lo + 0.05, (-1,))
    m.color(0.11, 0.11, 0.11)  # 쇠 범퍼
    bx = R.at(0, floor)[0][0]
    m.box("matt", (0.09, 0.17, half * 2.02), (bx + 0.03, floor - 0.09, 0), 0.02)
    m.box("matt", (0.30, 0.17, 0.04), (bx - 0.12, floor - 0.09, half), 0.015)
    m.box("matt", (0.30, 0.17, 0.04), (bx - 0.12, floor - 0.09, -half), 0.015)
    mirror(m, x1 - 0.22, lo + 0.22, half * 0.96, 0.22, (0.04, 0.30, 0.17), BLACK, 0.16)
    m.color(0.09, 0.09, 0.09)
    m.box("matt", (long - 0.08, 0.05, half * 1.85), ((x0 + x1) / 2 - 0.02, floor + 0.15, 0), 0)
    m.box("matt", (0.24, 0.22, half * 1.75), (x1 - 0.30, belt - 0.05, 0), 0.03)
    m.box("matt", (0.6, 0.28, half * 0.6), (x0 + 0.5, floor + 0.28, 0), 0.03)
    for z in (-half * 0.52, half * 0.52):
        seat(m, x0 + 0.46, belt - 0.32, z, half * 0.78, (0.12, 0.12, 0.13), 0.52, 0.44, False)
    steering(m, x1 - 0.52, belt + 0.02, half * 0.52, 0.21, 38)
    s = -1
    u = su(x0 + 0.62)
    q = [R.at(u + e * 0.13, v, 0.003)[0] * (1, 1, s) for e, v in ((-1, floor + 0.30), (1, floor + 0.30), (1, floor + 0.40), (-1, floor + 0.40))]
    m.cell(ART["weight"], q, (0, 0, -1))
    return R, top, bx + 0.08


def chassis(m, base, x0, x1, y, r, half):
    """틀, 축, 연료통, 배터리, 뒷등과 흙받기"""
    m.color(*DARK)
    for z in (-0.38, 0.38):
        m.box("matt", (x1 - x0, 0.17, 0.07), ((x0 + x1) / 2, y, z), 0.005)
    for x in np.linspace(x0 + 0.1, x1 - 0.3, 5):
        m.box("matt", (0.07, 0.12, 0.76), (x, y, 0), 0.005)
    for x in (base / 2, -base / 2):
        m.rod("matt", (x, r, -half + 0.3), (x, r, half - 0.3), 0.055, 10)
    m.lathe("matt", [(0, -0.17), (0.12, -0.15), (0.17, 0), (0.12, 0.15), (0, 0.17)], 14, (-base / 2, r, 0))
    m.rod("matt", (base / 2 - 0.5, y - 0.05, 0), (-base / 2, r + 0.05, 0), 0.04, 8)
    for s in BOTH:  # 겹판 스프링
        for k in range(4):
            m.tube("matt", [(-base / 2 - 0.5 + k * 0.08, y - 0.10 - k * 0.014, s * 0.45), (-base / 2, r + 0.09 - k * 0.014, s * 0.45), (-base / 2 + 0.5 - k * 0.08, y - 0.10 - k * 0.014, s * 0.45)], 0.018, 4)
    m.color(0.14, 0.14, 0.14)
    with m.at((0.05, y - 0.10, 0.68), (0, 0, 90)):
        m.lathe("matt", [(0, -0.32), (0.17, -0.32), (0.19, -0.30), (0.19, 0.30), (0.17, 0.32), (0, 0.32)], 18)
    m.box("matt", (0.42, 0.26, 0.24), (0.10, y - 0.08, -0.68), 0.015)
    m.color(0.12, 0.12, 0.12)
    for s in BOTH:
        m.box("matt", (0.012, 0.30, 0.36), (-base / 2 - r - 0.10, y - 0.24, s * (half - 0.24)), 0)
    m.box("matt", (0.05, 0.13, half * 1.8), (x0 - 0.02, y - 0.10, 0), 0.01)
    for s in BOTH:
        for k, c in enumerate((STOP, AMBER, CLEAR)):
            m.color(*c)
            m.box("lens", (0.03, 0.10, 0.10), (x0 - 0.055, y - 0.10, s * (half * 0.84 - k * 0.115)), 0.006)


def dropsides(m, x0, x1, y, half, high, mat="tint", gate="steel"):
    """짐칸 바닥과 접는 옆판. 쇠판에 가로 골과 세로 기둥"""
    m.color(0.75, 0.72, 0.66)
    m.box("wood", (x1 - x0, 0.045, half * 2), ((x0 + x1) / 2, y, 0), 0.004)
    m.color(*DARK)
    for x in np.linspace(x0 + 0.15, x1 - 0.15, 7):
        m.box("matt", (0.06, 0.09, half * 1.92), (x, y - 0.065, 0), 0.004)
    wall = lambda size, at: (m.color(), m.box(mat, size, at, 0.006))
    n = max(2, round((x1 - x0) / 1.4))
    for s in BOTH:
        for k in range(n):
            a, b = x0 + (x1 - x0) * k / n + 0.03, x0 + (x1 - x0) * (k + 1) / n - 0.03
            wall((b - a, high, 0.022), ((a + b) / 2, y + high / 2 + 0.02, s * half))
            for t in (0.06, 0.5, 0.94):
                wall((b - a, 0.05, 0.05), ((a + b) / 2, y + high * t + 0.02, s * (half + 0.008)))
            m.color(0.25, 0.25, 0.25)
            for x in (a + 0.12, b - 0.12):
                m.box("matt", (0.05, 0.12, 0.03), (x, y - 0.01, s * (half + 0.022)), 0.004)
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n
            wall((0.05, high + 0.06, 0.055), (x, y + high / 2 + 0.03, s * half))
    wall((0.03, high + 0.30, half * 2), (x1, y + (high + 0.30) / 2, 0))
    for z in np.linspace(-half, half, 5):
        wall((0.05, high + 0.30, 0.05), (x1 + 0.01, y + (high + 0.30) / 2, z * 0.97))
    # 뒷문: 세 칸으로 나뉜 쇠판(GW22836)
    wall((0.022, high, half * 1.96), (x0, y + high / 2 + 0.02, 0))
    for t in (0.04, 0.36, 0.66, 0.96):
        wall((0.055, 0.045, half * 1.96), (x0 - 0.008, y + high * t + 0.02, 0))
    for z in np.linspace(-half * 0.97, half * 0.97, 4):
        wall((0.055, high, 0.05), (x0 - 0.008, y + high / 2 + 0.02, z))


def cargo(m, x0, x1, y, half, high, seed):
    """짐칸에 쌓은 상자와 자루"""
    r = np.random.default_rng(seed)
    x = x0 + 0.06
    while x < x1 - 0.5:
        deep = r.uniform(0.42, 0.56)
        z = -half + 0.05
        while z < half - 0.35:
            w = r.uniform(0.38, 0.55)
            w = min(w, half - 0.04 - z)
            h, top = y + 0.025, y + high * r.uniform(0.75, 1.0)
            while h < top - 0.12:
                t = min(r.uniform(0.28, 0.40), top - h)
                m.color(*(V(1, 1, 1) * r.uniform(0.72, 1.0)))
                with m.at((x + deep / 2, h + t / 2, z + w / 2), (0, r.uniform(-3, 3), 0)):
                    m.box("carton", (deep - 0.03, t - 0.006, w - 0.03), (0, 0, 0), 0.006)
                h += t
            z += w
        x += deep


GREENS = [[(0.13, 0.17, 0.13), (0.62, 0.70, 0.60)], [(0.16, 0.17, 0.17), (0.5, 0.52, 0.5)], [(0.20, 0.28, 0.30), (0.62, 0.72, 0.62)], [(0.36, 0.33, 0.25), (0.55, 0.62, 0.5)]]


@model("lorry_canvas", "사진", "쇠테에 풀빛 천막을 씌운 짐차. 세 칸으로 나뉜 쇠 뒷문과 그 위로 보이는 상자(GW22836 왼쪽, GW22835 왼쪽 줄). 앞머리는 GW22835의 짐차를 따름", GREENS, [(-2.75, 1.55, 1.02, 0.35, 2.55), (1.55, 2.62, 0.88, 0.35, 2.02)])
def _(m):
    base, r, half = 3.0, 0.37, 1.0
    x0, x1, y, high = -2.72, 1.08, 0.88, 0.62
    R, top, bx = cab(m, 2.60, 1.42, 0.86, 0.58, 1.16, 1.88, base, r)
    chassis(m, base, x0 + 0.1, 2.2, 0.68, r, half)
    dropsides(m, x0, x1, y, half, high)
    # 쇠테와 천
    arch = np.array([(-half - 0.035, y + 0.42), (-half - 0.035, y + 1.32), (-half + 0.05, y + 1.52), (-half + 0.30, y + 1.64), (0, y + 1.69), (half - 0.30, y + 1.64), (half - 0.05, y + 1.52), (half + 0.035, y + 1.32), (half + 0.035, y + 0.42)])
    step = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arch, axis=0), axis=1))]
    f = PchipInterpolator(step, arch)
    t = np.unique(np.r_[np.linspace(0, 0.9, 7), np.linspace(0.9, step[-1] - 0.9, 17), np.linspace(step[-1] - 0.9, step[-1], 7)])
    bows = np.linspace(x0 + 0.02, x1 - 0.02, 5)
    xs = np.linspace(x0 - 0.04, x1 + 0.02, 41)
    gap = np.abs((xs - bows[0]) / (bows[1] - bows[0]) % 1 - 0.5) * 2  # 테 사이에서 천이 처진다
    cloth = np.array([[(x, 0, 0) for _ in t] for x in xs], float)
    for i, x in enumerate(xs):
        q = f(t)
        dip = 0.035 * (1 - gap[i] ** 2) + 0.006 * np.sin(x * 23 + t * 5)
        n = np.c_[q[:, 0], (q[:, 1] - (y + 0.9)) * 1.1]
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        q = q - n * dip[:, None]
        q[[0, -1], 1] += 0.02 * np.sin(x * 9)
        cloth[i, :, 1:] = q[:, ::-1]
    shade = np.repeat((0.86 + 0.14 * gap)[:, None], len(t), 1)
    m.color(0.20, 0.25, 0.17)
    m.grid("seat", cloth, (0.6, 0.6), True, 0.008, shade)
    end = cloth[-1]  # 앞막이 천
    mid = np.array([[(x1 + 0.02, p[1] * (1 - k) + (y + 0.42) * k, p[2]) for p in end] for k in np.linspace(0, 1, 4)])
    m.grid("seat", mid, (0.6, 0.6), True)
    m.color(0.30, 0.31, 0.30)
    for x in bows:
        m.tube("matt", [(x, q[1] - 0.045, q[0] * 0.965) for q in f(np.linspace(0, step[-1], 19))], 0.016, 6)
    for z, h in ((0, y + 1.64), (-0.62, y + 1.57), (0.62, y + 1.57)):
        m.rod("matt", (x0, h, z), (x1, h, z), 0.014, 5)
    # 말아 올린 뒤쪽 천과 묶은 끈
    m.color(0.17, 0.21, 0.15)
    roll = [(x0 - 0.05, q[1] + 0.01, q[0] * 0.97) for q in f(np.linspace(1.25, step[-1] - 1.25, 15))]
    m.tube("seat", roll, 0.055, 10)
    m.color(0.62, 0.60, 0.50)
    for s in BOTH:
        m.rod("matt", (x0 - 0.05, y + 1.35, s * (half + 0.03)), (x0 - 0.04, y + 0.02, s * (half + 0.03)), 0.022, 6)
        for x in np.linspace(x0 + 0.3, x1 - 0.3, 7):
            m.rod("matt", (x, y + 0.44, s * (half + 0.045)), (x, y + 0.10, s * (half + 0.04)), 0.004, 4)
    cargo(m, x0 + 0.03, x0 + 1.8, y, half - 0.06, 1.15, 5)
    wheels(m, base, 1.46, r, 0.19, 0.215, "front", "rear", True, (0.42, 0.42, 0.40), 1.76)
    return {"front": [bx + 0.002, 0.49], "rear": [x0 + 0.02, 0.44]}


@model("lorry_open", "추정", "옆판이 낮은 짐차. 자루와 상자를 싣고 천을 반쯤 덮음. 앞머리는 lorry_canvas와 같고 짐은 추정", [[(0.18, 0.34, 0.44), (0.5, 0.5, 0.5)], [(0.62, 0.60, 0.52), (0.5, 0.5, 0.5)], [(0.20, 0.32, 0.22), (0.5, 0.5, 0.5)]], [(-2.45, 1.45, 0.98, 0.35, 1.7), (1.45, 2.42, 0.86, 0.35, 1.98)])
def _(m):
    base, r, half = 2.75, 0.36, 0.95
    x0, x1, y, high = -2.42, 0.98, 0.86, 0.40
    R, top, bx = cab(m, 2.40, 1.36, 0.85, 0.57, 1.14, 1.84, base, r)
    chassis(m, base, x0 + 0.1, 2.0, 0.66, r, half)
    dropsides(m, x0, x1, y, half, high)
    cargo(m, x0 + 0.05, -0.75, y, half - 0.05, 0.80, 11)
    rng = np.random.default_rng(3)
    for k in range(3):  # 자루 더미
        for i in range(3):
            for j in range(3 - (k == 2)):
                m.color(*(V(1, 1, 1) * rng.uniform(0.75, 1.0)))
                c = (-0.42 + i * 0.52 + rng.uniform(-0.03, 0.03), y + 0.13 + k * 0.17, -0.60 + j * 0.60 + rng.uniform(-0.03, 0.03))
                a, b = np.meshgrid(np.linspace(0, 2 * np.pi, 19), np.linspace(-np.pi / 2, np.pi / 2, 9))
                p = lambda q, e: np.sign(q) * np.abs(q) ** e
                m.grid("sack", np.dstack([c[0] + 0.25 * p(np.cos(b), 0.5) * p(np.cos(a), 0.6), c[1] + 0.10 * p(np.sin(b), 0.8), c[2] + 0.31 * p(np.cos(b), 0.5) * p(np.sin(a), 0.6)]), double=False)
    m.color(0.42, 0.50, 0.62)
    u, v = np.meshgrid(np.linspace(x0 + 0.02, -0.95, 13), np.linspace(-half + 0.0, half - 0.0, 21))
    h = y + 0.86 + 0.025 * np.sin(u * 7) * np.sin(v * 6) - 0.55 * np.clip((np.abs(v) - 0.84) / 0.11, 0, 1) ** 1.5
    m.grid("tarp", np.dstack([u, h, v]), (0.7, 0.7), True)
    m.color(0.65, 0.60, 0.42)
    for x in (-2.2, -1.65, -1.1):
        m.tube("matt", [(x, y + 0.25, -half - 0.04), (x, y + 0.84, -half + 0.08), (x, y + 0.90, 0), (x, y + 0.84, half - 0.08), (x, y + 0.25, half + 0.04)], 0.007, 5)
    wheels(m, base, 1.44, r, 0.185, 0.21, "front", "rear", True, (0.42, 0.42, 0.40), 1.68)
    return {"front": [bx + 0.002, 0.48], "rear": [x0 + 0.02, 0.42]}


@model("lorry_box", "사진", "앞머리 위까지 상자가 나온 빨간 짐차. 검은 앞판의 둥근 등 네 개와 호박색 네모 등(GW22835 가운데). 상호는 지어냄", [[(0.62, 0.09, 0.06), (0.62, 0.09, 0.06)]], [(-2.45, 1.15, 0.98, 0.35, 2.45), (1.15, 2.42, 0.86, 0.35, 2.45)])
def _(m):
    base, r, half = 2.75, 0.36, 0.96
    R, top, bx = cab(m, 2.40, 1.30, 0.86, 0.56, 1.08, 1.72, base, r)
    x0, y = -2.44, 0.78
    chassis(m, base, x0 + 0.1, 2.0, 0.62, r, half)
    B = Ring(x0, 1.04, half, 0.05, [(y, 1, 0, 0), (1.86, 1, 0, 0)], bow=(0, 0))
    P = Ring(x0, 2.16, half, 0.07, [(1.86, 1, 0, 0), (2.10, 1, 0.02, 0), (2.36, 0.985, -0.10, 0)], bow=(0.05, 0), power=9)
    gate = rear(B, half - 0.09, y + 0.05, 1.859, 0.01)
    B.panel(m, "tint", box(0, y, B.end, 1.86), color=WHITE)
    P.panel(m, "tint", box(0, 1.86, P.end, P.v1), color=WHITE)
    P.cap(m, "tint", 0.08, 0.10, color=WHITE)
    m.color()
    m.box("tint", (1.14, 0.03, half * 1.96), (1.58, 1.855, 0), 0.0)
    m.color(*DARK)
    m.box("matt", (3.4, 0.06, half * 1.9), (x0 + 1.72, y - 0.03, 0), 0)
    # 옆판의 세로 골, 모서리 쇠
    for x in np.arange(x0 + 0.40, 0.95, 0.42):
        B.raised(m, "tint", box(B.side(x) - 0.012, y + 0.02, B.side(x) + 0.012, 1.85), 0.008, color=WHITE)
    B.raised(m, "matt", box(B.side(1.0), y - 0.0, B.side(x0 + 0.05), y + 0.05), 0.014, color=(0.35, 0.35, 0.35))
    P.raised(m, "tint", box(P.side(2.02), 1.86, P.end, 1.90), 0.010, color=WHITE)
    # 뒷문 두 짝과 빗장
    B.seam(m, [(B.back(0), y + 0.05), (B.back(0), 1.86)], 0.02)
    B.seam(m, [(B.back(half - 0.08), y + 0.05), (B.back(half - 0.08), 1.86)], 0.01)
    B.seam(m, [(B.back(half - 0.08), y + 0.05), (B.back(0), y + 0.05)], 0.01)
    m.color(0.45, 0.45, 0.45)
    for s in BOTH:
        m.rod("matt", (x0 - 0.03, y + 0.06, s * 0.10), (x0 - 0.03, 2.2, s * 0.10), 0.013, 6)
        m.rod("matt", (x0 - 0.035, 1.25, s * 0.10), (x0 - 0.05, 1.20, s * 0.32), 0.011, 6)
        for h in (0.95, 1.35, 1.75):
            m.box("matt", (0.03, 0.05, 0.14), (x0 - 0.012, h, s * (half - 0.10)), 0.004)
    for s in BOTH:
        a, b = (-2.05, 0.65) if s > 0 else (0.65, -2.05)
        z = s * (half + 0.0095)
        m.cell(ART["lorry_side"], [(a, 1.02, z), (b, 1.02, z), (b, 1.80, z), (a, 1.80, z)], (0, 0, s))
    ys = (1.93, 2.33)
    P.decal(m, ART["lorry_peak"], 0.72, -0.72, *ys)
    wheels(m, base, 1.44, r, 0.185, 0.21, "front", "rear", True, (0.40, 0.40, 0.40), 1.68)
    return {"front": [bx + 0.002, 0.47], "rear": [x0 + 0.02, 0.40]}


@model("lorry_paper", "사진", "흰 상자 짐차. 뒷문에 빨간 글씨, 아래에 주황 띠(fl_bc1fcfc1 오른쪽). 상호는 지어냄", [[(0.86, 0.85, 0.82), (0.66, 0.20, 0.06)]], [(-3.02, 1.6, 1.08, 0.4, 2.95), (1.6, 2.92, 0.9, 0.4, 2.1)])
def _(m):
    base, r, half = 3.35, 0.40, 1.06
    R, top, bx = cab(m, 2.88, 1.46, 0.88, 0.62, 1.22, 1.96, base, r)
    x0, x1, y, hi = -3.0, 1.34, 0.95, 2.84
    chassis(m, base, x0 + 0.1, 2.4, 0.75, r, half)
    B = Ring(x0, x1, half, 0.07, [(y, 1, 0, 0), (hi, 1, 0, 0)], bow=(0, 0))
    B.panel(m, "tint", box(0, y + 0.24, B.end, hi), color=WHITE)
    B.panel(m, "band", box(0, y, B.end, y + 0.24), color=WHITE)
    B.cap(m, "tint", 0.06, 0.04, color=WHITE)
    m.color(*DARK)
    m.box("matt", (x1 - x0 - 0.06, 0.06, half * 1.94), ((x0 + x1) / 2, y - 0.03, 0), 0)
    for v in (y + 0.0, hi - 0.05):
        B.raised(m, "chrome", box(0, v, B.end, v + 0.05), 0.012, color=(0.5, 0.5, 0.5))
    for x in np.arange(x0 + 0.25, x1 - 0.1, 0.62):
        B.raised(m, "tint", box(B.side(x) - 0.01, y + 0.05, B.side(x) + 0.01, hi - 0.05), 0.006, color=WHITE)
    for u in (0.0, half - 0.10):
        B.seam(m, [(B.back(u), y + 0.06), (B.back(u), hi - 0.06)], 0.014)
    m.color(0.42, 0.42, 0.42)
    for s in BOTH:
        m.rod("matt", (x0 - 0.03, y + 0.02, s * 0.12), (x0 - 0.03, hi - 0.03, s * 0.12), 0.014, 6)
        m.rod("matt", (x0 - 0.035, 1.42, s * 0.12), (x0 - 0.05, 1.36, s * 0.36), 0.012, 6)
        for h in (1.15, 1.60, 2.05, 2.6):
            m.box("matt", (0.03, 0.06, 0.16), (x0 - 0.012, h, s * (half - 0.11)), 0.004)
        a, b = (-2.7, 1.05) if s > 0 else (1.05, -2.7)
        z = s * (half + 0.0075)
        m.cell(ART["lorry_long"], [(a, 1.55, z), (b, 1.55, z), (b, 2.42, z), (a, 2.42, z)], (0, 0, s))
    z = 0.84
    m.cell(ART["lorry_rear"], [(x0 - 0.004, 1.24, -z), (x0 - 0.004, 1.24, z), (x0 - 0.004, 2.74, z), (x0 - 0.004, 2.74, -z)], (-1, 0, 0))
    wheels(m, base, 1.50, r, 0.20, 0.23, "front", "rear", True, (0.42, 0.42, 0.40), 1.84)
    return {"front": [bx + 0.002, 0.53], "rear": [x0 + 0.02, 0.48]}


# --- 버스 --------------------------------------------------------------------
@model("minibus", "사진", "열네 자리 소형버스. 크림색 몸에 색 띠, 넓은 뒷유리 하나(fl_bc1fcfc1의 뒷모습). 빨간 띠와 초록 띠는 기록으로 확인. 앞모습, 행선판, 창 나눔은 추정", [[(0.77, 0.71, 0.55), (0.55, 0.05, 0.035)], [(0.77, 0.71, 0.55), (0.05, 0.27, 0.13)]], [(-3.05, 2.72, 1.0, 0.3, 2.45)])
def _(m):
    base, r, ra, half, sill = 3.20, 0.375, 0.45, 0.985, 0.34
    x0, x1, hi = -3.02, 2.68, 2.24
    R = Ring(x0, x1, half, 0.20, [(sill, 0.96, -0.05, 0.05), (0.55, 0.995, 0, 0), (1.12, 1.0, 0, 0), (1.70, 0.975, -0.14, 0.05), (hi, 0.92, -0.32, 0.14)], bow=(0.10, 0.06), power=5)
    su, lo, up = R.side, 1.20, 2.00
    hole = arches(R, base, r, ra)
    screen = front(R, R.a + 0.10, lo - 0.04, up + 0.03, 0.08)
    back = rear(R, R.a - 0.02, lo + 0.12, up - 0.02, 0.09)
    edges = np.linspace(1.42, x0 + 0.28, 5)
    right = [rrect(su(x1 - 0.42), lo, su(1.50), up, 0.06)] + [rrect(su(a - 0.035), lo, su(b + 0.035), up, 0.06) for a, b in zip(edges, edges[1:])]
    dx = (1.60, 0.92)  # 왼쪽 앞문
    door = [rrect(su(dx[0] - 0.06), 0.72, su((dx[0] + dx[1]) / 2 + 0.03), up + 0.04, 0.03), rrect(su((dx[0] + dx[1]) / 2 - 0.03), 0.72, su(dx[1] + 0.06), up + 0.04, 0.03)]
    e2 = np.linspace(0.86, x0 + 0.28, 5)
    left = [rrect(su(x1 - 0.42), lo, su(dx[0] + 0.06), up, 0.06)] + [rrect(su(a - 0.035), lo, su(b + 0.035), up, 0.06) for a, b in zip(e2, e2[1:])]
    # 앞바퀴는 문보다 앞에 있다
    band = box(0, 0.76, R.end, 0.98)
    for s, panes in ((1, right), (-1, left + door)):
        body = box(0, sill, R.end, hi).difference(shapely.union_all([hole, screen, back, *panes]))
        R.panel(m, "tint", body.difference(band), sides=(s,), color=WHITE)
        R.panel(m, "band", body.intersection(band), sides=(s,), color=WHITE)
        R.panel(m, "matt", body, -0.025, (s,), True, (0.50, 0.48, 0.40))
        for p in panes:
            R.window(m, p, (s,))
        for p in panes[1:5]:  # 미닫이 창의 가운데 살
            a, _, b, _ = p.bounds
            R.panel(m, "chrome", box((a + b) / 2 - 0.012, lo, (a + b) / 2 + 0.012, up), 0.0, (s,), color=(0.5, 0.5, 0.5))
            R.panel(m, "chrome", box(a, lo + 0.52, b, lo + 0.54), 0.0, (s,), color=(0.5, 0.5, 0.5))
    for p in (screen, back):
        R.window(m, p)
    R.panel(m, "rubber", box(0, lo, 0.012, up), 0.0, color=BLACK)
    top = R.cap(m, "tint", 0.13, 0.05, color=WHITE)
    R.cap(m, "matt", 0.13, 0.05, color=(0.50, 0.48, 0.40), inside=True)
    flare(R, m, base, r, ra, sill)
    for x in (base / 2, -base / 2):
        well(m, x, r, ra, half * 0.98, 0.42)
    under(m, x0 + 0.2, x1 - 0.2, half - 0.45, 0.24, sill + 0.16)
    under(m, -base / 2 + ra + 0.02, base / 2 - ra - 0.02, half * 0.93, 0.28, sill + 0.05)
    R.seam(m, [(su(dx[0]), 0.42), (su(dx[0]), up + 0.08), (su(dx[1]), up + 0.08), (su(dx[1]), 0.42), (su(dx[0]), 0.42)], 0.012, (-1,))
    R.seam(m, [(su((dx[0] + dx[1]) / 2), 0.42), (su((dx[0] + dx[1]) / 2), up + 0.08)], 0.012, (-1,))
    for v in (0.755, 0.985, 1.13):
        R.raised(m, "chrome", box(R.b, v, R.c, v + 0.012).difference(hole).difference(box(su(dx[0]), 0, su(dx[1]), 3)), 0.005, color=(0.5, 0.5, 0.5))
    # 앞
    R.raised(m, "matt", front(R, half * 0.50, 0.62, 0.74, 0.02), 0.006, color=DARK)
    for v in (0.65, 0.68, 0.71):
        R.raised(m, "matt", box(0, v - 0.004, half * 0.47, v + 0.004), 0.012, color=(0.3, 0.3, 0.3))
    x = R.at(np.array([half * 0.70]), np.array([0.68]))[0][0][0]
    round_lamp(m, x - 0.005, 0.68, half * 0.70, 0.085)
    lamp(R, m, rrect(R.a + 0.04, 0.62, R.b, 0.74, 0.02), AMBER)
    lamp(R, m, box(R.c + 0.10, 0.64, R.back(half * 0.70), 0.74), STOP)
    R.panel(m, "lens", box(R.c + 0.10, 0.65, R.c + 0.19, 0.73), 0.0125, color=AMBER)
    for shape in (box(0, 0.36, su(base / 2 + ra + 0.10), 0.54), box(su(-base / 2 - ra - 0.15), 0.36, R.end, 0.54)):
        R.raised(m, "matt", shape, 0.055, color=(0.66, 0.66, 0.63))
        R.raised(m, "matt", shape.intersection(box(0, 0.42, R.end, 0.48)), 0.07, color=BLACK, base=0.04)
    R.seam(m, [(R.back(half * 0.55), 0.62), (R.back(half * 0.55), up + 0.06), (R.back(0), up + 0.06)])
    wiper(R, m, 0.12, lo - 0.05, 0.62, lo + 0.05, (1,))
    wiper(R, m, 0.62, lo - 0.05, 0.12, lo + 0.05, (-1,))
    mirror(m, x1 - 0.40, 1.62, half * 0.97, 0.20, (0.05, 0.30, 0.16), BLACK, 0.12)
    # 글자판: 지붕 앞의 표지, 앞유리 안의 행선판, 옆 글씨
    tx, ty = x1 - 0.62, top(x1 - 0.62) + 0.01
    m.color(0.80, 0.80, 0.74)
    m.box("matt", (0.10, 0.22, 1.30), (tx, ty + 0.10, 0), 0.015)
    m.cell(ART["plb_sign"], [(tx + 0.052, ty + 0.005, 0.62), (tx + 0.052, ty + 0.005, -0.62), (tx + 0.052, ty + 0.195, -0.62), (tx + 0.052, ty + 0.195, 0.62)], (1, 0, 0))
    q = [R.at(u, v, -0.05)[0] * (1, 1, -1) for u, v in ((0.16, 1.21), (0.74, 1.21), (0.74, 1.41), (0.16, 1.41))]
    m.cell(ART["plb_board_a"], q, (1, 0.2, 0))
    for s, c in ((1, 0.35), (-1, -0.30)):
        q = [R.at(su(c - e * s * 0.60), v, 0.007)[0] * (1, 1, s) for e, v in ((1, 1.005), (-1, 1.005), (-1, 1.115), (1, 1.115))]
        m.cell(ART["plb_side"], q, (0, 0, s))
    q = [R.at(su(1.80 + e * 0.10), v, 0.006)[0] * (1, 1, -1) for e, v in ((1, 1.0), (-1, 1.0), (-1, 1.11), (1, 1.11))]
    m.cell(ART["plb_seats"], q, (0, 0, -1))
    # 실내: 네 줄 의자
    m.color(0.20, 0.19, 0.17)
    m.box("matt", (x1 - x0 - 0.4, 0.05, half * 1.86), ((x0 + x1) / 2 - 0.02, 0.70, 0), 0)
    m.color(0.08, 0.08, 0.08)
    m.box("matt", (0.35, 0.28, half * 1.75), (x1 - 0.36, 1.05, 0), 0.05)
    for x in (0.55, -0.25, -1.05, -1.85, -2.55):
        for z in (-0.50, 0.50) if x < 0.3 else (0.50,):
            seat(m, x, 1.06, z, 0.78, (0.40, 0.10, 0.07), 0.55, 0.42, False)
    seat(m, 1.78, 1.06, 0.46, 0.50, (0.12, 0.12, 0.13), 0.6, 0.44, False)
    steering(m, x1 - 0.60, 1.26, 0.46, 0.22, 30)
    m.color(0.6, 0.6, 0.6)
    m.rod("chrome", (1.2, 2.18, 0.0), (-2.6, 2.18, 0.0), 0.014, 6)
    m.rod("chrome", (0.84, 0.72, -0.55), (0.84, 2.20, -0.55), 0.014, 6)
    wheels(m, base, 1.72, r, 0.19, 0.215, "front", "rear", True, (0.60, 0.60, 0.57), 1.90 - 0.19)
    return {"front": [R.at(0, 0.45)[0][0] + 0.075, 0.45], "rear": [R.at(R.end, 0.86)[0][0] - 0.012, 0.87]}


@model("bus", "사진", "빨간 이층버스(WM017 위쪽 길). 길이 9.7m와 앞 엔진, 문 두 개는 1979~1983년 도입 기록으로 확인. 너비·높이, 크림색 띠, 창 나눔, 행선판은 추정", [[(0.50, 0.045, 0.03), (0.78, 0.71, 0.54)]], [(-4.88, 4.82, 1.25, 0.35, 4.35)])
def _(m):
    base, r, ra, half, sill = 4.90, 0.49, 0.59, 1.235, 0.36
    x0, x1, hi = -4.85, 4.80, 4.16
    R = Ring(x0, x1, half, 0.16, [(sill, 0.985, -0.03, 0.02), (0.7, 1, 0, 0), (2.4, 1, -0.03, 0), (3.5, 0.995, -0.10, 0.02), (hi, 0.96, -0.24, 0.08)], bow=(0.10, 0.03), power=12)
    su = R.side
    hole = arches(R, base, r, ra)
    l0, l1, h0, h1 = 1.32, 2.06, 2.86, 3.56
    screen = front(R, R.a + 0.06, 1.28, 2.22, 0.08)
    peak = front(R, R.a + 0.04, h0 - 0.04, h1 + 0.03, 0.07)
    back = rear(R, 0.72, l0 + 0.05, l1, 0.07)
    exit_ = rear(R, 0.86, h0 + 0.02, h1, 0.07)
    row = lambda xs, a, b: [rrect(su(p - 0.04), a, su(q + 0.04), b, 0.06) for p, q in zip(xs, xs[1:])]
    upper = row(np.linspace(x1 - 0.30, x0 + 0.30, 8), h0, h1)
    pitch = np.linspace(x1 - 0.30, x0 + 0.30, 8)
    d1, d2 = (4.34, 3.18), (1.02, -0.20)  # 왼쪽의 앞문과 가운데 문
    leaf = lambda d: [rrect(su(d[0] - (d[0] - d[1]) * k / 4 - 0.035), 0.58, su(d[0] - (d[0] - d[1]) * (k + 1) / 4 + 0.035), 2.14, 0.03) for k in range(4)]
    right = row([x1 - 0.30, x1 - 1.35], l0 - 0.12, l1 + 0.05) + row(np.linspace(x1 - 1.50, x0 + 0.30, 7), l0, l1)
    left = leaf(d1) + leaf(d2) + row([3.06, 2.10, 1.14], l0, l1) + row([-0.32, -1.5, -2.7, -3.75, x0 + 0.30], l0, l1)
    cream = shapely.union_all([box(0, l0 - 0.10, R.end, l1 + 0.10), box(0, h0 - 0.10, R.end, h1 + 0.10)])
    for s, panes in ((1, right), (-1, left)):
        body = box(0, sill, R.end, hi).difference(shapely.union_all([hole, screen, peak, back, exit_, *upper, *panes]))
        R.panel(m, "tint", body.difference(cream), sides=(s,), color=WHITE, step=0.25)
        R.panel(m, "band", body.intersection(cream), sides=(s,), color=WHITE, step=0.25)
        R.panel(m, "matt", body, -0.03, (s,), True, (0.48, 0.46, 0.38), step=0.3)
        for p in upper + panes:
            R.window(m, p, (s,))
        for p in upper + (right[1:] if s > 0 else left[8:]):  # 위쪽 여닫이 살
            a, b, c, d = p.bounds
            R.panel(m, "chrome", box(a, d - 0.24, c, d - 0.215), 0.0, (s,), color=(0.5, 0.5, 0.5))
    for p in (screen, peak, back, exit_):
        R.window(m, p)
    for a, b in ((1.28, 2.22), (h0, h1)):
        R.panel(m, "matt", box(0, a, 0.035, b), 0.002, color=DARK)
    R.cap(m, "band", 0.17, 0.05, color=WHITE)
    R.cap(m, "matt", 0.17, 0.05, color=(0.48, 0.46, 0.38), inside=True)
    flare(R, m, base, r, ra, sill, "matt", BLACK, 0.03, 0.02)
    for x in (base / 2, -base / 2):
        well(m, x, r, ra, half * 0.985, 0.55, 0.22)
    under(m, x0 + 0.3, x1 - 0.3, half - 0.55, 0.30, sill + 0.20)
    for a, b in ((-base / 2 + ra + 0.02, base / 2 - ra - 0.02), (base / 2 + ra + 0.02, x1 - 0.1), (x0 + 0.1, -base / 2 - ra - 0.02)):
        under(m, a, b, half * 0.95, 0.32, sill + 0.06)
    for d in (d1, d2):
        R.seam(m, [(su(d[0]), 0.42), (su(d[0]), 2.22), (su(d[1]), 2.22), (su(d[1]), 0.42), (su(d[0]), 0.42)], 0.016, (-1,))
        R.seam(m, [(su(sum(d) / 2), 0.42), (su(sum(d) / 2), 2.22)], 0.02, (-1,))
    for v in (l0 - 0.10, l1 + 0.10, h0 - 0.10, h1 + 0.10, 0.62):
        R.raised(m, "chrome", box(0, v - 0.01, R.end, v + 0.01).difference(hole).difference(shapely.union_all([box(su(d[0]) - 0.05, 0, su(d[1]) + 0.05, 2.3) for d in (d1, d2)])), 0.008, color=(0.45, 0.45, 0.43))
    for x in (2.6, 0.9, -0.9, -3.9):
        R.seam(m, [(su(x), 0.66), (su(x), l0 - 0.12)], 0.006, (1,))
        R.seam(m, [(su(x), l1 + 0.12), (su(x), h0 - 0.12)], 0.006)
    # 앞: 그릴, 등, 행선판
    R.raised(m, "matt", front(R, 0.52, 0.66, 1.10, 0.03), 0.012, color=DARK)
    for v in np.linspace(0.71, 1.05, 8):
        R.raised(m, "chrome", box(0, v - 0.006, 0.49, v + 0.006), 0.022, color=(0.45, 0.45, 0.45))
    x = R.at(np.array([0.86]), np.array([0.82]))[0][0][0]
    round_lamp(m, x, 0.82, 0.86, 0.095)
    round_lamp(m, R.at(np.array([0.64]), np.array([0.82]))[0][0][0], 0.82, 0.64, 0.075)
    lamp(R, m, rrect(0.99, 0.76, 1.07, 0.88, 0.02), AMBER)
    R.raised(m, "matt", box(0, 0.36, su(x1 - 0.35), 0.56), 0.05, color=(0.60, 0.60, 0.57))
    R.raised(m, "matt", box(su(x0 + 0.35), 0.40, R.end, 0.56), 0.05, color=(0.60, 0.60, 0.57))
    lamp(R, m, box(R.back(1.10), 0.80, R.back(0.98), 1.18), STOP)
    R.panel(m, "lens", box(R.back(1.10), 1.06, R.back(0.98), 1.17), 0.0125, color=AMBER)
    R.seam(m, [(R.back(0.76), 0.70), (R.back(0.76), l1 + 0.05), (R.back(0), l1 + 0.05)], 0.008)
    R.raised(m, "matt", front(R, 0.98, 2.36, 2.68, 0.03), 0.02, color=DARK)
    R.decal(m, ART["bus_blind"], 0.84, -0.44, 2.39, 2.65, 0.024)
    R.decal(m, ART["bus_number"], -0.50, -0.90, 2.39, 2.65, 0.024)
    for s, key in ((1, "bus_ad_a"), (-1, "bus_ad_b")):  # 옆구리 광고판
        a, b = (-2.6, 2.6) if s > 0 else (2.6, -2.6)
        z = s * (half + 0.012)
        m.cell(ART[key], [(a, 2.24, z), (b, 2.24, z), (b, 2.70, z), (a, 2.70, z)], (0, 0, s))
    wiper(R, m, 0.55, 1.26, 0.35, 1.85)
    wiper(R, m, 0.55, 1.26, 0.35, 1.85, (-1,))
    mirror(m, x1 - 0.10, 2.05, half * 0.98, 0.20, (0.05, 0.34, 0.18), BLACK, 0.14)
    # 실내: 두 층 바닥, 의자, 손잡이
    m.color(0.22, 0.20, 0.17)
    m.box("matt", (x1 - x0 - 0.3, 0.06, half * 1.9), ((x0 + x1) / 2, 0.66, 0), 0)
    m.box("matt", (x1 - x0 - 0.3, 0.10, half * 1.92), ((x0 + x1) / 2, 2.40, 0), 0)
    green = (0.10, 0.24, 0.20)
    for x in np.arange(x0 + 0.75, x1 - 0.8, 0.82):
        for z in (-0.72, 0.72):
            seat(m, x, 2.80, z, 0.86, green, 0.48, 0.40, False, 8)
            if not (z < 0 and (d2[1] - 0.6 < x < d2[0] + 0.3 or x > 2.6)) and x < 3.1:
                seat(m, x, 1.06, z, 0.86, green, 0.48, 0.40, False, 8)
    seat(m, x1 - 1.05, 1.15, 0.70, 0.52, (0.10, 0.10, 0.11), 0.6, 0.44, False)
    m.color(0.09, 0.09, 0.09)
    m.box("matt", (0.40, 0.34, 1.10), (x1 - 0.42, 1.12, 0.58), 0.05)
    m.box("matt", (1.00, 0.50, 0.75), (x1 - 0.85, 0.92, -0.12), 0.08)
    steering(m, x1 - 0.62, 1.38, 0.70, 0.27, 20)
    m.color(0.6, 0.6, 0.6)
    for x in (3.0, 1.15, -0.32, -1.9):
        m.rod("chrome", (x, 0.68, -0.32), (x, 2.36, -0.32), 0.016, 6)
    m.rod("chrome", (3.0, 2.22, 0.32), (-4.3, 2.22, 0.32), 0.014, 6)
    wheels(m, base, 2.12, r, 0.27, 0.29, "front", "rear", True, (0.50, 0.06, 0.045), 2.14)
    return {"front": [R.at(0, 0.46)[0][0] + 0.062, 0.46], "rear": [R.at(R.end, 0.90)[0][0] - 0.012, 0.66]}


def main():
    only, rows, info = sys.argv[1:], [], {}
    old = OUT / "models.json"
    for name, p in MODELS.items():
        m = Car(1987)
        meta = p["fn"](m)
        plates(m, meta)
        lo, hi = m.size()
        assert -0.01 < lo[1] < 0.02, f"{name}: 바닥에서 {lo[1]:.3f}"
        if not only or name in only:
            m.save(OUT, name)
        w = {k: at for k, (at, _) in m.nodes.items() if k != "body"}
        base, track = 2 * w["wheel_fr"][0], w["wheel_fr"][2] * 2
        info[name] = {"colors": p["colors"], "solid": p["solid"], "base": round(base, 3), "track": round(track, 3), "radius": w["wheel_fr"][1], "rear": round(float(lo[0]), 3), "front": round(float(hi[0]), 3), "half": round(max(q[2] for q in p["solid"]), 3)}
        rows.append([name, *(f"{v:.2f}" for v in (hi - lo)[[0, 2, 1]]), f"{base:.2f}", w["wheel_fr"][1], len(p["colors"]), m.total(), p["basis"], p["note"]])
        print(rows[-1][:9])
    json.dump(info, open(old, "w"), ensure_ascii=False, indent=1)
    with open(ROOT / "data/vehicles.csv", "w", newline="", encoding="utf-8-sig") as f:
        q = csv.writer(f)
        q.writerow(["이름", "길이_m", "너비_m(거울 포함)", "높이_m", "축 사이_m", "바퀴 반지름_m", "색 수", "삼각형", "근거", "설명"])
        q.writerows(rows)


if __name__ == "__main__":
    main()
