"""건물 겉면과 골목의 창, 철창, 발코니, 에어컨, 배관, 문.

python3 tools/props/facade.py [이름 ...]  →  game/props/*.gltf 와 data/props_facade.csv

처음 만든 창·철창·오수관·에어컨 한 종씩이 수천 번 되풀이되어, 철거 전 사진에 찍힌 서로 다른 물건을 하나씩 새로 만들었다.
기준점은 props.py 와 같다. 벽이 z=0이고, "바꿀 것" 칸의 소품과 같은 자리·높이에 그대로 놓을 수 있다.
근거: 사진(모양 확인), 추정. 치수는 모두 추정이다.
"""
import csv
import sys

import numpy as np

import mesh
from indoor import basin, cloth_drape, shirt, shrub
from mesh import Mesh, V, fillet, sag
from props import FLOOR, OUT, ROOT, bracket, corrugated, gate_frame, plant, soil, strap, valve, wire

mesh.TEXTURED.update({k: k for k in ("paint_teal", "paint_sky", "paint_white", "tarp", "stripe", "floral", "frost")})
PROPS = {}
TAU = 2 * np.pi
GOLD = (0.56, 0.40, 0.17)


def prop(name, swap, y, solid, basis, note, mount="벽"):
    """swap: 자리와 크기가 맞아 바꿔 놓을 수 있는 기존 소품."""
    def wrap(fn):
        PROPS[name] = dict(fn=fn, swap=swap, mount=mount, y=y, solid=solid, basis=basis, note=note)
        return fn
    return wrap


# --- 창의 조각 ---------------------------------------------------------------
def dark(m, w, h, y=0.0, x=0.0, z=0.004):
    """방 안의 어둠."""
    m.color(0.025, 0.028, 0.03)
    m.box("plain", (w, h, 0.002), (x, y + h / 2, z), 0)
    m.color()


def pane(m, kind, w, h, x, y, z):
    """유리 한 칸. x, y는 가운데."""
    if kind == "open":
        return
    if kind == "clear":
        m.color(0.05, 0.065, 0.07)
        m.box("glass", (w, h, 0.003), (x, y, z), 0)
    elif kind == "board":
        m.color(*(np.array((0.82, 0.86, 0.80)) * m.rng.uniform(0.75, 1.0)))
        m.box("veneer", (w, h, 0.004), (x, y, z), 0)
    elif kind == "paper":
        m.color(*(np.array((0.58, 0.55, 0.45)) * m.rng.uniform(0.75, 1.05)))
        m.box("cloth", (w, h, 0.002), (x, y, z), 0)
    else:
        m.color(*(V(1, 1, 1) * m.rng.uniform(0.7, 1.0)))
        m.box("frost", (w, h, 0.004), (x, y, z), 0)
    m.color()


def sash(m, mat, w, h, cols, rows, glass, x=0.0, y=0.0, z=0.03, t=0.028):
    """창틀 하나. x는 가운데, y는 아래. glass(i, j)는 그 칸의 유리 종류."""
    for s in (-1, 1):
        m.box(mat, (t, h, t), (x + s * (w - t) / 2, y + h / 2, z), 0.002)
        m.box(mat, (w, t, t), (x, y + h / 2 + s * (h - t) / 2, z), 0.002)
    for i in range(1, cols):
        m.box(mat, (0.016, h, 0.02), (x - w / 2 + w * i / cols, y + h / 2, z), 0)
    for j in range(1, rows):
        m.box(mat, (w, 0.016, 0.02), (x, y + h * j / rows, z), 0)
    for i in range(cols):
        for j in range(rows):
            pane(m, glass if isinstance(glass, str) else glass(i, j), w / cols, h / rows, x - w / 2 + w * (i + 0.5) / cols, y + h * (j + 0.5) / rows, z - 0.004)


def casement(m, mat, w, h, rows, glass, hinge, y, angle, side, z=0.045):
    """바깥으로 여는 창짝. hinge는 경첩의 x, side=1이면 오른쪽으로 뻗는다."""
    with m.at((hinge, y, z), (0, -side * angle, 0)):
        sash(m, mat, w, h, 1, rows, glass, side * w / 2, 0, 0, 0.026)
        m.rod("iron", (side * w * 0.9, h * 0.45, -0.01), (side * w * 0.78, h * 0.45, -0.05), 0.005)


def sill(m, w, y=-0.045, d=0.10):
    m.box("plaster", (w, 0.06, d), (0, y, d / 2), 0.006)


def hood(m, w, y, d=0.16):
    m.box("plaster", (w, 0.055, d), (0, y, d / 2), 0.006)


def bars(m, mat, x0, x1, y0, y1, z, n, r=0.005):
    for x in np.linspace(x0, x1, n):
        m.rod(mat, (x, y0, z), (x, y1, z), r, 5)


def curtain(m, mat, w, h, x, top, z, rgb=(1, 1, 1)):
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 33), np.linspace(0, 1, 5))
    k = m.rng.uniform(0, 6)
    m.color(*rgb)
    m.grid(mat, np.dstack([x - u * w, top - v * h, z + 0.006 * np.sin(u * 46 + k) + 0.003 * np.sin(u * 17)]), double=False, shade=0.75 + 0.25 * np.cos(u * 46 + k))
    m.color()


# --- 창(window_steel 자리: 폭 1.1m, 높이 1.24m 안) --------------------------------------
@prop("win_cream", "window_steel", 1.1, False, "사진", "한 짝을 활짝 연 크림색 철창. 안쪽 네모 장식 창살, 위 칸에 내린 발. LOC_pmru06591 왼쪽 아래")
def _(m):
    w, h, mat = 0.95, 1.15, "paint_white"
    dark(m, w, h)
    bars(m, mat, -0.42, 0.42, 0.04, 0.82, 0.014, 2)
    for y in (0.13, 0.70):
        m.box(mat, (0.92, 0.012, 0.008), (0, y, 0.014), 0)
    for x in (-0.36, -0.24, -0.12, 0.10, 0.17, 0.31, 0.38):
        m.box(mat, (0.012, 0.57, 0.008), (x, 0.415, 0.014), 0)
    for x in (0.135, 0.345, -0.3):
        for y in (0.22, 0.56):
            m.box(mat, (0.075, 0.05, 0.008), (x, y, 0.016), 0)
    sash(m, mat, w, h, 1, 1, "open", t=0.034)
    m.box(mat, (w, 0.03, 0.034), (0, 0.84, 0.03), 0.002)
    m.box(mat, (0.03, 0.84, 0.034), (0, 0.42, 0.03), 0.002)
    m.color(0.55, 0.50, 0.40)
    for k in range(17):  # 위 칸의 발
        m.box("plain", (0.86, 0.012, 0.008), (0, 0.872 + k * 0.0148, 0.026), 0.001)
    m.color()
    sash(m, mat, 0.45, 0.81, 1, 3, lambda i, j: "clear", -0.235, 0.02, 0.034, 0.024)
    casement(m, mat, 0.45, 0.81, 3, "clear", 0.46, 0.02, 112, -1)
    sill(m, 1.08)


@prop("win_teal_open", "window_steel", 1.1, False, "사진", "두 짝을 바깥으로 반쯤 연 청록 창과 안쪽 가로 창살. LOC_pmru06592 왼쪽, WM019")
def _(m):
    w, h, mat = 1.0, 1.18, "paint_teal"
    dark(m, w, h)
    for y in np.linspace(0.1, 0.8, 6):
        m.rod("iron", (-w / 2, y, 0.016), (w / 2, y, 0.016), 0.005)
    bars(m, "iron", -0.25, 0.25, 0.03, 0.88, 0.02, 3)
    curtain(m, "cloth", 0.3, 0.84, 0.32, 0.88, 0.01, (0.45, 0.5, 0.52))
    sash(m, mat, w, h, 1, 1, "open", t=0.032)
    sash(m, mat, w - 0.04, 0.26, 2, 1, "frost", 0, h - 0.28, 0.034, 0.024)
    casement(m, mat, 0.46, 0.87, 4, "frost", -0.475, 0.02, 72, 1)
    casement(m, mat, 0.46, 0.87, 4, lambda i, j: "clear" if j == 1 else "frost", 0.475, 0.02, 96, -1)
    sill(m, 1.1)


@prop("win_board", "window_steel", 1.1, False, "사진", "유리 대신 주황빛 판자를 끼우고 한 칸만 연 창. WM020 가운데")
def _(m):
    w, h, mat = 1.06, 1.12, "paint_teal"
    dark(m, w, h)

    def kind(i, j):
        return "open" if i == 2 and j in (1, 2) else "board" if i != 2 or j == 0 else "clear"
    sash(m, mat, w, h, 4, 4, kind, t=0.034)
    with m.at((0.27, 0.55, 0.045), (-28, 0, 0)):  # 아래를 밀어 연 작은 창
        sash(m, mat, 0.26, 0.28, 1, 1, "clear", 0, -0.27, 0, 0.02)
    m.rod("iron", (0.2, 0.3, 0.03), (0.2, 0.34, 0.15), 0.004)
    m.color(0.6, 0.55, 0.42)
    m.grid("cloth", [[(-0.5, 0.60, 0.045), (-0.25, 0.61, 0.043)], [(-0.5, 0.42, 0.043), (-0.26, 0.40, 0.05)]])  # 덧댄 종이
    m.color()
    sill(m, 1.1)


@prop("win_rust", "window_steel", 1.1, False, "사진", "콘크리트 처마 밑 녹슨 갈색 창. 3줄 2칸의 뿌연 유리. WM019 왼쪽 끝")
def _(m):
    w, h = 0.78, 1.08
    dark(m, w, h)
    sash(m, "rust", w, h, 2, 3, lambda i, j: "clear" if (i, j) == (1, 0) else "frost", t=0.045)
    hood(m, 1.06, h + 0.055, 0.2)
    for s in (-1, 1):
        m.box("plaster", (0.07, h, 0.05), (s * (w / 2 + 0.035), h / 2, 0.025), 0.004)
    sill(m, 1.0, d=0.13)


@prop("win_floral", "window_steel", 1.1, False, "사진", "꽃무늬 커튼을 친 청록 창과 창살, 턱에 놓은 화분. LOC_pmru06592 오른쪽 아래")
def _(m):
    w, h, mat = 1.04, 1.15, "paint_teal"
    dark(m, w, h)
    curtain(m, "floral", 1.0, 0.84, 0, 0.87, 0.012)
    sash(m, mat, w, h, 3, 1, "open", t=0.034)
    sash(m, mat, w - 0.03, 0.27, 3, 1, lambda i, j: "paper" if i == 1 else "frost", 0, h - 0.29, 0.032, 0.022)
    for y in (0.22, 0.43, 0.64):
        m.box(mat, (w, 0.014, 0.02), (0, y, 0.03), 0)
    bars(m, mat, -0.47, 0.47, 0.03, 0.86, 0.05, 13, 0.004)
    sill(m, 1.1, d=0.2)
    for x, k in ((-0.3, 0.42), (0.28, 0.36)):
        with m.at((x, -0.012, 0.12), (0, 50, 0), k):
            plant(m)


@prop("win_lattice", "window_steel", 1.1, False, "사진", "흰 마름모꼴 격자 방범창. WM020 오른쪽 위와 왼쪽 위")
def _(m):
    w, h, mat = 1.0, 1.16, "paint_white"
    dark(m, w, h)
    sash(m, "iron", w, h, 2, 2, "frost", t=0.034)
    z, cx, cy = 0.066, w / 4, h / 4
    for s in (-1, 1):
        m.box(mat, (0.026, h, 0.014), (s * w / 2, h / 2, z), 0.002)
        m.box(mat, (w, 0.026, 0.014), (0, h / 2 + s * h / 2, z), 0.002)
        for y in (0.05, h - 0.05):
            m.rod(mat, (s * w / 2, y, 0), (s * w / 2, y, z), 0.006)
    for i in range(4):  # 칸마다 X와 가운데 육각
        for j in range(4):
            x, y = -w / 2 + cx * (i + 0.5), cy * (j + 0.5)
            hexa = [V(x + np.cos(a) * cx * 0.27, y + np.sin(a) * cx * 0.27, z) for a in np.linspace(0, TAU, 7)]
            m.tube(mat, hexa, 0.0055, 4, False)
            for sx in (-1, 1):
                for sy in (-1, 1):
                    m.rod(mat, (x + sx * cx * 0.14, y + sy * cx * 0.23, z), (x + sx * cx / 2, y + sy * cy / 2, z), 0.0055, 4)
            m.rod(mat, (x - cx / 2, y, z), (x - cx * 0.27, y, z), 0.0055, 4)
            m.rod(mat, (x + cx * 0.27, y, z), (x + cx / 2, y, z), 0.0055, 4)
    sill(m, 1.1)


@prop("win_louvre", "window_steel", 1.1, False, "사진", "유리 살을 비스듬히 연 창과 위쪽 어두운 유리. fl_a3224d4c 왼쪽 아래")
def _(m):
    w, h = 0.8, 1.1
    dark(m, w, h)
    sash(m, "iron", w, h, 1, 1, "open", t=0.04)
    m.box("iron", (w, 0.035, 0.035), (0, 0.62, 0.03), 0.002)
    pane(m, "clear", w - 0.06, 0.44, 0, 0.86, 0.03)
    for k in range(7):
        if k == 4:
            continue  # 빠진 살
        with m.at((0, 0.075 + k * 0.08, 0.04), (38 + m.rng.uniform(-9, 9), 0, 0)):
            pane(m, "frost", w - 0.09, 0.085, 0, 0, 0)
            for s in (-1, 1):
                m.box("steel", (0.012, 0.09, 0.012), (s * (w / 2 - 0.045), 0, 0), 0)
    m.tube("iron", [(w / 2 - 0.06, 0.05, 0.075), (w / 2 - 0.06, 0.55, 0.075)], 0.005, 5)
    hood(m, 0.98, h + 0.05, 0.13)
    sill(m, 0.95)


@prop("win_ochre", "window_steel", 1.1, False, "사진", "황토색 틀의 길쭉한 창. 다섯 줄 유리에 금 가고 종이 붙인 칸. fl_a3224d4c 오른쪽")
def _(m):
    w, h = 0.66, 1.17
    dark(m, w, h)
    m.color(1.0, 0.78, 0.42)
    kinds = {(0, 4): "paper", (1, 0): "paper", (2, 2): "clear", (1, 3): "clear"}
    sash(m, "paint_cream", w, h, 3, 5, "open", t=0.045)
    m.color()
    for i in range(3):
        for j in range(5):
            pane(m, kinds.get((i, j), "frost"), w / 3 - 0.015, h / 5 - 0.015, -w / 2 + w * (i + 0.5) / 3, h * (j + 0.5) / 5, 0.024)
    bars(m, "rust", -0.24, 0.24, 0.02, h - 0.02, 0.052, 4)
    sill(m, 0.8, d=0.07)


@prop("win_ac", "window_steel", 1.1, False, "사진", "반쪽에 에어컨을 끼우고 반쪽만 여는 창. WM019 위쪽, WM020 오른쪽")
def _(m):
    w, h, mat = 1.06, 1.16, "paint_teal"
    dark(m, w, h)
    sash(m, mat, w, h, 1, 1, "open", t=0.034)
    m.box(mat, (0.03, h, 0.034), (0.0, h / 2, 0.03), 0.002)
    with m.at((-0.27, 0.66, 0.0)):
        cooler_slots(m, 0.46, 0.34, 0.4)
    m.color(0.8, 0.72, 0.6)
    m.box("veneer", (0.5, 0.14, 0.012), (-0.265, 1.07, 0.03), 0)
    m.color()
    sash(m, mat, 0.5, 0.64, 1, 3, lambda i, j: "frost" if j else "board", -0.265, 0.02, 0.034, 0.022)
    for s in (-0.46, -0.08):
        m.bar("rust", (s, 0.645, 0.03), (s, 0.645, 0.42), 0.022)
        m.bar("rust", (s, 0.33, 0.045), (s, 0.63, 0.38), 0.018)
    for y in (0.2, 0.45, 0.7, 0.95):
        m.rod("iron", (0.02, y, 0.016), (w / 2, y, 0.016), 0.005)
    casement(m, mat, 0.49, 1.1, 5, "frost", 0.505, 0.03, 100, -1)
    sill(m, 1.1)


# 이어 붙이면 길게 이어지는 창. 넓은 벽에 쓴다.
def wide(m, mat, kind, opened):
    w, h = 2.2, 1.25
    dark(m, w, h)
    for y in np.linspace(0.12, 0.8, 5):
        m.rod("iron", (-w / 2, y, 0.015), (w / 2, y, 0.015), 0.005)
    sash(m, mat, w, h, 1, 1, "open", t=0.036)
    m.box(mat, (w, 0.03, 0.034), (0, 0.9, 0.03), 0.002)
    leaf = w / 5
    for i in range(5):
        x = -w / 2 + leaf * (i + 0.5)
        m.box(mat, (0.03, h, 0.034), (x + leaf / 2, h / 2, 0.03), 0.002)
        sash(m, mat, leaf - 0.02, 0.31, 1, 1, kind(i, 9), x, 0.92, 0.032, 0.02)
        if i in opened:
            casement(m, mat, leaf - 0.02, 0.87, 4, lambda a, j: kind(i, j), x + opened[i][1] * -(leaf / 2 - 0.01), 0.02, opened[i][0], opened[i][1])
        else:
            sash(m, mat, leaf - 0.02, 0.87, 1, 4, lambda a, j: kind(i, j), x, 0.02, 0.033, 0.022)
    sill(m, w + 0.1)


@prop("win_wide_teal", "", 1.0, False, "사진", "벽 한 칸을 채우는 다섯 짝 창. 두 짝 열림, 커튼. WM020 가운데, LOC_pmru06592 왼쪽. 폭 2.2m")
def _(m):
    curtain(m, "cloth", 0.8, 0.85, -0.6, 0.9, 0.010, (0.62, 0.58, 0.5))
    curtain(m, "floral", 0.42, 0.85, 0.88, 0.9, 0.010)
    wide(m, "paint_teal", lambda i, j: "clear" if i in (0, 1, 4) else "frost", {2: (88, -1), 3: (64, 1)})


@prop("win_wide_board", "", 1.0, False, "사진", "주황빛 판자로 거의 다 막은 넓은 창. WM020 가운데 층. 폭 2.2m")
def _(m):
    wide(m, "paint_teal", lambda i, j: "board" if i < 3 or j == 0 else "frost", {4: (110, -1)})


@prop("vent_blocks", "", 0.0, False, "사진", "계단실에 바람이 드는 마름모 구멍 콘크리트 벽. WM019 가운데 세로 띠. 한 층 높이라 위로 이어 쌓음")
def _(m):
    w, h = 0.62, FLOOR
    dark(m, w, h)
    for s in (-1, 1):
        m.box("plaster", (0.09, h, 0.13), (s * (w / 2 + 0.02), h / 2, 0.065), 0.004)
    m.box("plaster", (w, 0.14, 0.12), (0, 0.07, 0.06), 0.004)
    n = 5
    p = (w - 0.05) / n
    for j in range(int((h - 0.14) / p)):
        for i in range(n):
            x, y = -(w - 0.05) / 2 + p * (i + 0.5), 0.14 + p * (j + 0.5)
            for a, b in (((-1, 0), (0, 1)), ((0, 1), (1, 0)), ((1, 0), (0, -1)), ((0, -1), (-1, 0))):
                m.bar("plaster", (x + a[0] * p / 2, y + a[1] * p / 2, 0.055), (x + b[0] * p / 2, y + b[1] * p / 2, 0.055), 0.024)


# --- 철창의 조각 --------------------------------------------------------------
def scroll(m, mat, x, y, z, size, flip=1):
    """위에서 갈라져 말리는 하트 창살. LOC_pmru06591."""
    for s in (-1, 1):
        a = np.linspace(0, 1.55 * np.pi, 9)
        curl = [(x + s * size * (0.27 - 0.17 * np.cos(t) * (1 - t / 9)), y + flip * size * (0.86 + 0.17 * np.sin(t) * (1 - t / 9)), z) for t in a[::1]]
        path = [(x, y, z), (x + s * size * 0.2, y + flip * size * 0.45, z), (x + s * size * 0.44, y + flip * size * 0.82, z)] + [(2 * (x + s * size * 0.27) - c[0], c[1], z) for c in curl]
        m.tube(mat, path, 0.0045, 4)


def cage_box(m, mat, w, d, y0, y1, rails, pitch=0.11, sides=True, r=0.0055):
    """벽에서 내민 철창 틀. w는 반폭."""
    for y in (y0, *rails, y1):
        m.bar(mat, (-w, y, d), (w, y, d), 0.024)
        if sides:
            for s in (-1, 1):
                m.bar(mat, (s * w, y, 0), (s * w, y, d), 0.022)
    for s in (-1, 1):
        m.bar(mat, (s * w, y0, d), (s * w, y1, d), 0.028)
        if sides:
            for z in np.arange(pitch, d - 0.03, pitch):
                m.rod(mat, (s * w, y0, z), (s * w, y1, z), r, 5)
    n = int(round(2 * w / pitch))
    xs = np.linspace(-w, w, n + 1)[1:-1]
    for x in xs:
        m.rod(mat, (x, y0, d), (x, y1, d), r, 5)
    return xs


def floor_slats(m, w, d, y, mat="rust"):
    for z in np.linspace(0.06, d - 0.05, 5):
        m.bar(mat, (-w, y, z), (w, y, z), 0.018)
    for x in np.linspace(-w * 0.8, w * 0.8, 3):
        m.bar(mat, (x, y - 0.02, 0), (x, y - 0.02, d), 0.03)


def floor_plate(m, w, d, y, mat):
    m.box(mat, (2 * w + 0.03, 0.03, d), (0, y - 0.02, d / 2), 0.004)
    m.box(mat, (2 * w + 0.03, 0.09, 0.012), (0, y - 0.03, d + 0.012), 0.002)
    for x in np.linspace(-w * 0.9, w * 0.9, 4):
        m.bar("rust", (x, y - 0.06, 0), (x, y - 0.04, d), 0.032)


def pots(m, places, y, z, scale=0.75):
    for k, x in enumerate(places):
        with m.at((x, y, z + m.rng.uniform(-0.03, 0.03)), (0, k * 70, 0), scale * m.rng.uniform(0.8, 1.15)):
            if k % 2:
                plant(m)
            else:
                m.color(*[(0.55, 0.2, 0.12), (0.62, 0.6, 0.54), (0.16, 0.34, 0.3)][(k // 2) % 3])
                m.lathe("plain", [(0, 0), (0.075, 0), (0.105, 0.17), (0.115, 0.17), (0.115, 0.19), (0.1, 0.19), (0.09, 0.15), (0, 0.15)], 14)
                m.color()
                shrub(m, V(0, 0.15, 0), 0.32, 34)


def back_window(m, mat="paint_teal", glass="frost", w=1.2, h=1.1):
    dark(m, w, h)
    sash(m, mat, w, h, 3, 3, glass, t=0.034)
    sill(m, w + 0.1)


def washing(m, x0, x1, y, z, scale=0.85, step=0.17):
    """장대 하나에 빽빽이 건 빨래. 웃옷, 바지, 수건을 섞는다. LOC_pmru06591."""
    x = x0
    while x < x1:
        rgb = [(0.68, 0.68, 0.64), (0.66, 0.66, 0.6), (0.2, 0.36, 0.55), (0.6, 0.1, 0.08), (0.62, 0.5, 0.2), (0.24, 0.46, 0.42), (0.6, 0.44, 0.46), (0.16, 0.19, 0.3), (0.5, 0.45, 0.34)][m.rng.integers(9)]
        kind = m.rng.random()
        if kind < 0.6:
            shirt(m, (x, y - 0.045, z), rgb, m.rng.uniform(25, 75), scale)
        elif kind < 0.8:
            for s in (0, 0.1):
                cloth_drape(m, 0.1, 0.7 * scale, (x + s - 0.05, y, z), rgb, folds=7, amp=0.012)
        else:
            cloth_drape(m, 0.24, 0.5 * scale, (x, y, z), rgb, folds=9)
        x += step * m.rng.uniform(0.8, 1.3)


# --- 철창(cage_window 자리: 폭 1.68m, 튀어나온 깊이 0.61m 안) ---------------------------------
@prop("cage_heart", "cage_window", 2.1, False, "사진", "세 줄 가로대마다 금빛 하트를 넣은 청록 철창과 빨래. LOC_pmru06591 둘째 층")
def _(m):
    back_window(m, "paint_white", "frost")
    w, d, y0, y1, mat = 0.76, 0.46, -0.12, 1.3, "paint_teal"
    cage_box(m, mat, w, d, y0, y1, (0.36, 0.84))
    m.color(*GOLD)
    for x in np.linspace(-w + 0.17, w - 0.17, 5):
        for y in (-0.08, 0.40, 0.90):
            scroll(m, "plain", x, y, d + 0.008, 0.36)
    m.color()
    corrugated(m, 1.66, 0.6, (0, y1 + 0.1, 0), 20)
    floor_slats(m, w, d, y0)
    m.tube("wood", [(-w, 1.15, 0.24), (w, 1.17, 0.24)], 0.012, 7)
    washing(m, -0.6, 0.62, 1.16, 0.24, 0.72)
    basin(m, V(-0.4, y0 + 0.015, 0.25), 0.17, 0.1, (0.5, 0.1, 0.08))


@prop("cage_mesh", "cage_window", 2.1, False, "사진", "아래는 철망, 가운데 선반에 화분과 잡동사니, 위에는 찢어진 비닐을 늘어뜨린 철창. LOC_pmru06591 맨 위층")
def _(m):
    back_window(m, "paint_teal", "clear")
    w, d, y0, y1, mat = 0.76, 0.48, -0.12, 1.3, "paint_teal"
    cage_box(m, mat, w, d, y0, y1, (0.52, 0.95), 0.17)
    m.color(0.34, 0.36, 0.30)
    for x in np.arange(-w, w, 0.042):
        m.tube("plain", [(x, y0, d - 0.012), (x, 0.52, d - 0.012)], 0.0016, 3, False)
    for y in np.arange(y0, 0.52, 0.042):
        m.tube("plain", [(-w, y, d - 0.012), (w, y, d - 0.012)], 0.0016, 3, False)
    m.color()
    m.box("wood", (1.46, 0.02, 0.3), (0, 0.53, 0.31), 0.002)
    pots(m, (-0.6, -0.36, -0.12, 0.14, 0.38), 0.54, 0.34, 0.8)
    basin(m, V(0.6, 0.54, 0.32), 0.12, 0.09, (0.6, 0.58, 0.52))
    for x, k in ((-0.5, 0.26), (-0.05, 0.32), (0.45, 0.24)):
        m.box("carton", (0.34, k, 0.26), (x, y0 + k / 2 + 0.02, 0.24), 0.004)
    floor_slats(m, w, d, y0)
    m.box("wood", (1.6, 0.02, 0.55), (0, y1 + 0.05, 0.27), 0.002)
    u, v = np.meshgrid(np.linspace(0, 1, 29), np.linspace(0, 1, 6))  # 지붕에 덮은 비닐의 너덜너덜한 끝
    ragged = 0.12 + 0.16 * np.abs(np.sin(u * 9 + 1)) * np.abs(np.sin(u * 23))
    m.color(0.5, 0.47, 0.38)
    m.grid("cloth", np.dstack([-0.82 + u * 1.64, y1 + 0.075 - v * ragged, 0.50 + 0.05 * np.sin(u * 30) * v + 0.06 * np.sqrt(v)]))
    m.grid("cloth", np.dstack([-0.82 + u * 1.64, y1 + 0.068 + 0.012 * np.sin(u * 14 + v * 4), v * 0.5]))
    m.color()


@prop("cage_lattice", "cage_window", 2.1, False, "사진", "세로 살 사이에 접이문처럼 엇갈린 금빛 살을 넣은 철창. LOC_pmru06592 가운데")
def _(m):
    back_window(m)
    w, d, y0, y1, mat = 0.76, 0.46, -0.12, 1.32, "paint_teal"
    cage_box(m, mat, w, d, y0, y1, (0.6,), 0.127)
    m.color(*GOLD)
    n = 6
    p = 2 * w / n
    for i in range(n):
        for y in np.arange(y0, y1 - 0.2, 0.24):
            a, b = -w + p * i, -w + p * (i + 1)
            m.rod("plain", (a, y, d + 0.012), (b, y + 0.24, d + 0.012), 0.0045, 4)
            m.rod("plain", (b, y, d + 0.016), (a, y + 0.24, d + 0.016), 0.0045, 4)
    m.color()
    floor_plate(m, w, d, y0, "paint_teal")
    corrugated(m, 1.66, 0.58, (0, y1 + 0.08, 0), 20)
    cloth_drape(m, 0.7, 0.75, (-0.3, 1.2, 0.36), (0.55, 0.36, 0.34), folds=16)
    pots(m, (0.25, 0.55), y0, 0.3, 0.75)


@prop("cage_arch", "cage_window", 2.1, False, "사진", "위쪽을 둥근 아치와 부챗살로 꾸민 초록 철창. LOC_pmru06590 가운데 오른쪽")
def _(m):
    back_window(m, "paint_white", "clear")
    w, d, y0, y1, mat = 0.78, 0.44, -0.12, 1.32, "paint_green"
    for y in (y0, 0.42, y1):
        m.bar(mat, (-w, y, d), (w, y, d), 0.026)
        for s in (-1, 1):
            m.bar(mat, (s * w, y, 0), (s * w, y, d), 0.022)
    for x in (-w, 0, w):
        m.bar(mat, (x, y0, d), (x, y1, d), 0.028)
    for s in (-1, 1):
        for z in (0.11, 0.22, 0.33):
            m.rod(mat, (s * w, y0, z), (s * w, y1, z), 0.0055)
        cx, spring, r = s * w / 2, 0.88, w / 2 - 0.02
        arc = [V(cx + np.cos(a) * r, spring + np.sin(a) * r, d) for a in np.linspace(0, np.pi, 17)]
        m.tube(mat, arc, 0.008, 5)
        for a in np.linspace(0.12, 0.88, 6) * np.pi:
            m.rod(mat, (cx + np.cos(a) * 0.1, spring + np.sin(a) * 0.1, d), (cx + np.cos(a) * r, spring + np.sin(a) * r, d), 0.0045, 4)
        m.tube(mat, [V(cx + np.cos(a) * 0.1, spring + np.sin(a) * 0.1, d) for a in np.linspace(0, TAU, 15)], 0.0055, 4, False)
        for x in np.linspace(cx - r, cx + r, 6):  # 아치 바깥 모서리의 말린 살
            m.rod(mat, (x, 0.42, d), (x, spring, d), 0.0055)
        for x in np.linspace(cx - r + 0.07, cx + r - 0.07, 3):
            scroll(m, mat, x, y0 + 0.03, d + 0.006, 0.3)
            m.rod(mat, (x, 0.32, d), (x, 0.42, d), 0.005)
        m.bar(mat, (cx - r, spring, d), (cx + r, spring, d), 0.016)
        for t in (-1, 1):
            m.tube(mat, [V(cx + t * (r - 0.06) + np.cos(a) * 0.045, y1 - 0.07 + np.sin(a) * 0.045, d) for a in np.linspace(0, TAU, 11)], 0.0045, 4, False)
    corrugated(m, 1.66, 0.56, (0, y1 + 0.09, 0), 20)
    floor_slats(m, w, d, y0)
    m.box(mat, (0.8, 0.016, 0.18), (0.05, 0.98, d + 0.03), 0.002)
    pots(m, (-0.25, -0.02, 0.2, 0.4), 0.99, d + 0.02, 0.5)


@prop("cage_blue", "cage_window", 2.1, False, "사진", "굵은 파란 살과 하트 몇 개, 햇빛 가리개로 걸친 회색 천. LOC_pmru06590 오른쪽 위")
def _(m):
    back_window(m, "paint_sky", "frost")
    w, d, y0, y1, mat = 0.76, 0.42, -0.12, 1.3, "paint_sky"
    cage_box(m, mat, w, d, y0, y1, (0.36, 0.88), 0.127, r=0.0085)
    m.color(*GOLD)
    for x in (-0.57, -0.19, 0.19, 0.57):
        scroll(m, "plain", x, y0 + 0.05, d + 0.01, 0.38)
    m.color()
    for x0, x1, drop in ((-0.74, -0.05, 0.62), (0.12, 0.72, 0.5)):
        u, v = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, 9))
        swag = 0.22 * np.sin(np.pi * u) * (1 - 0.6 * v)
        m.color(0.42, 0.37, 0.34)
        m.grid("cloth", np.dstack([x0 + (x1 - x0) * u, 1.22 - swag - v * drop * (0.75 + 0.35 * np.sin(u * 4 + x0)), d + 0.02 + 0.03 * np.sin(u * 12 + v * 3)]), shade=0.8 + 0.2 * np.cos(u * 12 + v * 3))
    m.color()
    floor_slats(m, w, d, y0, "rust")
    corrugated(m, 1.66, 0.56, (0, y1 + 0.1, 0), 20)
    m.color(0.62, 0.6, 0.52)
    with m.at((0.35, 0.05, 0.3), (90, 0, 0)):
        m.lathe("plain", [(0, 0), (0.15, 0.0), (0.17, 0.05), (0.165, 0.05), (0.14, 0.01)], 20)  # 세워 둔 대야
    m.color()


@prop("cage_white", "cage_window", 2.1, False, "사진", "흰 살대에 붉은 바닥, 아래 절반을 판으로 막고 화분을 늘어놓은 철창. WM020 오른쪽")
def _(m):
    back_window(m, "paint_teal", "clear")
    w, d, y0, y1, mat = 0.76, 0.5, -0.12, 1.22, "paint_white"
    cage_box(m, mat, w, d, y0, y1, (0.34, 0.42), 0.09, r=0.007)
    floor_plate(m, w, d, y0, "paint_red")
    m.box("wood", (1.4, 0.018, 0.22), (0, 0.4, d - 0.1), 0.002)
    pots(m, (-0.62, -0.4, -0.2, 0.02, 0.26, 0.48, 0.66), 0.41, d - 0.1, 0.55)
    corrugated(m, 1.66, 0.6, (0, y1 + 0.09, 0), 20)
    for x, h in ((-0.4, 0.4), (0.3, 0.32)):
        m.box("paint_cream", (0.4, h, 0.28), (x, y0 + h / 2, 0.2), 0.006)


@prop("cage_shut", "cage_window", 2.1, False, "사진", "함석과 창을 덧대 방처럼 막은 돌출 철창. LOC_pmru06592 오른쪽 위의 함석 칸")
def _(m):
    w, d, y0, y1 = 0.78, 0.48, -0.12, 1.3
    u = np.linspace(0, 1, 125)
    for a, b in (((-w, 0), (-w, d)), ((w, d), (w, 0))):
        m.box("zinc", (0.006, y1 - y0, d), (a[0], (y0 + y1) / 2, d / 2), 0)
    m.grid("zinc", [[(-w + t * 2 * w, y, d + 0.008 * np.sin(t * 2 * w / 0.076 * TAU)) for t in u] for y in (y0, 0.36)], double=False)
    m.box("paint_white", (2 * w, 0.14, 0.012), (0, y1 - 0.07, d), 0.002)
    dark(m, 2 * w, 0.82, 0.36, 0, d - 0.02)
    sash(m, "paint_teal", 2 * w, 0.82, 5, 3, lambda i, j: "clear" if (i, j) in ((1, 1), (3, 0)) else "paper" if i == 4 else "frost", 0, 0.36, d + 0.006, 0.03)
    floor_plate(m, w, d, y0, "rust")
    corrugated(m, 1.66, 0.6, (0, y1 + 0.1, 0), 20)
    m.tube("zinc", fillet([(0.6, 0.1, d), (0.6, 0.1, d + 0.08), (0.6, -0.12, d + 0.08)], 0.03), 0.018, 8)


@prop("rack_plants", "cage_window", 2.1, False, "사진", "받침쇠 위 창살 바닥에 화분을 빽빽이 올린 꽃 선반과 창. WM019 가운데, LOC_pmru06592 왼쪽")
def _(m):
    back_window(m, "paint_teal", "frost", 1.3, 1.12)
    w, d, y = 0.78, 0.46, -0.1
    for z in np.linspace(0.04, d, 8):
        m.bar("rust", (-w, y, z), (w, y, z), 0.014)
    for x in (-0.6, 0, 0.6):
        m.bar("rust", (x, y - 0.02, 0), (x, y - 0.02, d), 0.026)
        m.bar("rust", (x, y - 0.38, 0.01), (x, y - 0.03, d * 0.8), 0.022)
    m.rod("rust", (-w, y + 0.16, d), (w, y + 0.16, d), 0.007)
    for x in np.linspace(-w, w, 5):
        m.rod("rust", (x, y, d), (x, y + 0.16, d), 0.006)
    pots(m, np.linspace(-0.66, 0.66, 6), y + 0.01, 0.33, 0.85)
    pots(m, np.linspace(-0.55, 0.6, 4), y + 0.01, 0.2, 0.5)


# --- 에어컨(ac_window 자리: 폭 0.54m, 아래 받침까지) -----------------------------------------
def cooler_slots(m, w, h, d):
    """앞면이 가로 틈인 에어컨. WM019 가운데."""
    m.box("enamel", (w, h, d), (0, h / 2, d / 2), 0.012)
    m.color(0.03, 0.03, 0.03)
    m.box("plain", (w - 0.06, h - 0.07, 0.004), (0, h / 2, d + 0.001), 0)
    m.color()
    for k in range(6):
        with m.at((0, 0.055 + k * (h - 0.11) / 5, d + 0.008), (-24, 0, 0)):
            m.box("enamel", (w - 0.05, 0.03, 0.006), (0, 0, 0), 0.001)
    for s in (-1, 1):
        m.color(0.03, 0.03, 0.03)
        for k in range(5):
            m.box("plain", (0.004, 0.012, d * 0.45), (s * w / 2, h * 0.35 + k * 0.034, d * 0.6), 0)
        m.color()


@prop("ac_slots", "ac_window", 2.35, False, "사진", "가로 틈 앞면의 에어컨과 나무 틀, 삼각 받침. WM019 가운데 왼쪽")
def _(m):
    m.box("wood", (0.60, 0.43, 0.035), (0, 0.18, 0.015), 0.004)
    cooler_slots(m, 0.5, 0.36, 0.46)
    bracket(m, 0.44, 0.44)
    m.color(0.33, 0.21, 0.12)  # 흘러내린 녹물 막이 판
    m.box("rust", (0.52, 0.006, 0.44), (0, -0.004, 0.22), 0)
    m.color()


@prop("ac_brown", "ac_window", 2.35, False, "사진", "앞면이 세 칸으로 나뉜 갈색 대형 에어컨. WM019 위쪽 왼편")
def _(m):
    w, h, d = 0.62, 0.42, 0.5
    m.color(0.52, 0.38, 0.28)
    m.box("paint_cream", (w, h, d), (0, h / 2, d / 2), 0.008)
    m.color()
    for k in (-1, 0, 1):
        m.color(0.07, 0.05, 0.04)
        m.box("plain", (w / 3 - 0.03, h - 0.06, 0.004), (k * w / 3, h / 2, d + 0.001), 0)
        m.color(0.2, 0.14, 0.1)
        for j in range(13):
            m.box("plain", (w / 3 - 0.035, 0.006, 0.01), (k * w / 3, 0.045 + j * (h - 0.09) / 12, d + 0.005), 0)
        m.color()
    m.box("rust", (w + 0.03, 0.02, d + 0.02), (0, -0.01, d / 2), 0.002)
    bracket(m, 0.48, 0.52)


@prop("ac_cross", "ac_window", 2.35, False, "사진", "좁은 골목에 매달린 흰 에어컨. 앞 철망을 X자 살이 받치고 고인 물통에 배수관. GW17592")
def _(m):
    w, h, d = 0.46, 0.40, 0.40
    m.box("paint_white", (w, h, d), (0, h / 2, d / 2), 0.006)
    m.color(0.09, 0.09, 0.09)
    m.box("plain", (w - 0.05, h - 0.05, 0.004), (0, h / 2, d + 0.001), 0)
    m.color(0.5, 0.5, 0.47)
    for x in np.linspace(-w / 2 + 0.03, w / 2 - 0.03, 22):
        m.tube("plain", [(x, 0.03, d + 0.006), (x, h - 0.03, d + 0.006)], 0.0015, 3, False)
    for y in np.linspace(0.03, h - 0.03, 18):
        m.tube("plain", [(-w / 2 + 0.03, y, d + 0.006), (w / 2 - 0.03, y, d + 0.006)], 0.0015, 3, False)
    m.color()
    for s in (-1, 1):
        m.bar("paint_white", (-s * (w / 2 - 0.03), 0.03, d + 0.012), (s * (w / 2 - 0.03), h - 0.03, d + 0.012), 0.012)
        m.box("paint_white", (0.03, h, 0.02), (s * (w / 2 - 0.015), h / 2, d + 0.008), 0.002)
        m.box("paint_white", (w, 0.03, 0.02), (0, h / 2 + s * (h / 2 - 0.015), d + 0.008), 0.002)
        m.bar("rust", (s * 0.19, h, 0.36), (s * 0.19, h + 0.45, 0.01), 0.016)  # 위에서 당겨 매단 쇠
        m.bar("rust", (s * 0.19, -0.012, 0), (s * 0.19, -0.012, d), 0.024)
    m.color(0.42, 0.42, 0.38)
    m.tube("plain", fillet([(0.1, 0.0, 0.3), (0.1, -0.1, 0.3), (0.13, -0.3, 0.05), (0.13, -0.8, 0.03)], 0.06), 0.008, 6)
    m.color()


# --- 배관(pipe_soil 자리: 한 층 2.7m, 위아래로 이어짐) ----------------------------------------
@prop("pipe_soil_wires", "pipe_soil", 0, True, "사진", "굵은 오수관에 전선 다발을 끈으로 묶어 올린 모습. fl_a3224d4c 오른쪽 기둥")
def _(m):
    soil(m, (0, 0, 0.09), (0, FLOOR, 0.09))
    for y in (0.6, 1.95):
        strap(m, 0, y, 0.09, 0.055)
    for k in range(9):
        x, z = 0.075 + 0.014 * (k % 4), 0.03 + 0.017 * (k // 3)
        wob = m.rng.uniform(-0.022, 0.022, 4)
        rgb = [(0.05, 0.05, 0.05), (0.32, 0.30, 0.12), (0.10, 0.17, 0.12), (0.42, 0.41, 0.37)][k % 4]
        m.color(*rgb)
        m.tube("rubber", [(x, 0, z), (x + wob[0], 0.5, z + 0.004), (x + wob[1], 1.1, z), (x + wob[2], 1.7, z + 0.006), (x + wob[3], 2.25, z), (x, FLOOR, z)], 0.0055 + 0.002 * (k % 3), 5)
    m.color(0.45, 0.42, 0.32)
    for y in (0.35, 0.95, 1.5, 2.3):
        m.tube("cloth", [V(0.045 + np.cos(a) * 0.115, y + 0.01 * np.sin(2 * a), 0.075 + np.sin(a) * 0.075) for a in np.linspace(0, TAU, 15)], 0.004, 4, False)
    m.color()


@prop("pipe_pair_slim", "pipe_soil", 0, True, "사진", "나란한 가는 관 둘. 하나는 아래에서 네모나게 꺾여 돌아감. GW17592 왼쪽 벽")
def _(m):
    m.tube("iron", [(0.05, 0, 0.07), (0.05, FLOOR, 0.07)], 0.034, 12)
    m.tube("iron", [(-0.09, FLOOR, 0.055), (-0.09, 0, 0.055)], 0.024, 10)
    m.tube("zinc", fillet([(-0.09, 2.2, 0.055), (-0.2, 2.2, 0.055), (-0.2, 0.42, 0.055), (-0.09, 0.42, 0.055)], 0.05), 0.02, 10)
    for y in (0.42, 2.2):
        m.tube("iron", [(-0.09, y - 0.045, 0.055), (-0.09, y + 0.045, 0.055)], 0.032, 10)
    for y in (0.3, 1.15, 2.0):
        m.tube("iron", [(0.05, y, 0.07), (0.05, y + 0.07, 0.07)], 0.043, 12)
        strap(m, 0.05, y + 0.25, 0.07, 0.034)
        strap(m, -0.09, y + 0.4, 0.055, 0.024)


@prop("pipe_cross", "pipe_soil", 0, True, "사진", "세로 오수관에 가로 관이 받아 들어가고 벽 쪽으로 굽은 모습. fl_7fd654cb의 교차한 관")
def _(m):
    soil(m, (0, 0, 0.09), (0, FLOOR, 0.09))
    m.tube("iron", fillet([(0.62, 1.72, 0.0), (0.62, 1.72, 0.1), (0.3, 1.62, 0.1), (0.0, 1.38, 0.09)], 0.08), 0.042, 12)
    m.tube("iron", [(0.1, 1.47, 0.093), (0.04, 1.42, 0.09)], 0.056, 12)
    m.tube("iron", fillet([(-0.34, 2.2, 0.0), (-0.34, 2.2, 0.08), (-0.2, 2.12, 0.09), (0.0, 1.92, 0.09)], 0.07), 0.034, 10)
    m.tube("iron", [(-0.07, 1.99, 0.09), (-0.02, 1.94, 0.09)], 0.046, 10)
    with m.at((0, 0.6, 0.145), (90, 0, 0)):  # 청소 구멍 뚜껑
        m.lathe("iron", [(0, 0.022), (0.036, 0.022), (0.045, 0.012), (0.045, -0.02)], 14)
        for a in (0.6, 2.7, 4.8):
            m.tube("rust", [(np.cos(a) * 0.036, 0.02, np.sin(a) * 0.036), (np.cos(a) * 0.036, 0.032, np.sin(a) * 0.036)], 0.007, 6)
    for x, y in ((0, 0.9), (0, 2.45), (0.45, 1.67)):
        strap(m, x, y, 0.09, 0.055 if x == 0 else 0.042)


@prop("pipe_soil_mended", "pipe_soil", 0, True, "추정", "새는 이음을 천과 철사로 동여매고 한 토막을 회색 플라스틱 관으로 바꾼 오수관. 고친 모양은 추정")
def _(m):
    soil(m, (0, 1.62, 0.09), (0, FLOOR, 0.09))
    m.tube("pvc", [(0, 0, 0.09), (0, 1.62, 0.09)], 0.052, 16)
    for y in (0.0, 0.78, 1.52):
        m.tube("pvc", [(0, y, 0.09), (0, y + 0.12, 0.09)], 0.062, 16)
    m.color(0.38, 0.35, 0.28)
    y = np.linspace(1.6, 1.9, 9)
    m.tube("cloth", [(0, a, 0.09) for a in y], list(0.066 + m.rng.uniform(-0.004, 0.012, 9)), 14)
    m.color()
    for a in np.linspace(1.63, 1.87, 5):
        m.tube("rust", [V(np.cos(t) * 0.076, a + 0.012 * np.sin(t), 0.09 + np.sin(t) * 0.076) for t in np.linspace(0, TAU, 13)], 0.002, 4, False)
    for a in (0.45, 1.2, 2.3):
        strap(m, 0, a, 0.09, 0.055)


@prop("cable_riser", "pipe_soil", 0, False, "사진", "벽 모서리를 타고 내려오는 전선과 물 호스 다발. LOC_pmru06590 오른쪽, fl_a3224d4c 양옆")
def _(m):
    for k in range(17):
        x0, z = m.rng.uniform(-0.07, 0.07), m.rng.uniform(0.012, 0.06)
        n = 9
        y = np.linspace(0, FLOOR, n)
        w = m.rng.normal(0, 0.017, n) + 0.03 * np.sin(y * 2.2 + k)
        w[0] = w[-1] = 0
        z2 = z + np.abs(m.rng.normal(0, 0.012, n)) + (0.07 * np.sin(np.pi * y / FLOOR) if k in (3, 11) else 0)
        z2[0] = z2[-1] = z
        m.color(*[(0.04, 0.04, 0.045), (0.04, 0.05, 0.05), (0.40, 0.38, 0.32), (0.11, 0.20, 0.13), (0.45, 0.36, 0.12)][k % 5])
        m.tube("rubber", [(x0 + a, b, c) for a, b, c in zip(w, y, z2)], float(m.rng.choice([0.004, 0.005, 0.007, 0.011])), 5)
    m.color(0.4, 0.37, 0.28)
    for y in (0.5, 1.35, 2.2):
        m.tube("cloth", [V(np.cos(a) * 0.085, y + 0.012 * np.sin(a), 0.042 + np.sin(a) * 0.045) for a in np.linspace(0, TAU, 13)], 0.004, 4, False)
    m.color()


# --- 집 문(home_door_* 자리: 폭 0.92m, 높이 2.04m) ----------------------------------------
def entry(name, note, basis, frame, leaf, w=0.8, ajar=None):
    """닫힌 문(home_door_)과 방 안으로 연 문(home_open_)을 함께 등록한다. 경첩 문이 아니면 ajar가 연 모습을 그린다."""
    h = 1.98

    def surround(m):
        for s in (-1, 1):
            m.box(frame, (0.06, h + 0.06, 0.07), (s * 0.43, (h + 0.06) / 2, 0.035), 0.004)
        m.box(frame, (0.92, 0.06, 0.07), (0, h + 0.03, 0.035), 0.004)
        m.box("plaster", (0.92, 0.05, 0.09), (0, 0.025, 0.045), 0.006)

    def shut(m):
        surround(m)
        leaf(m, w, h)

    def opened(m):
        surround(m)
        if ajar:
            return ajar(m, w, h)
        with m.at((-w / 2 + 0.02, 0, -0.15 - w / 2), (0, 86, 0)):
            leaf(m, w, h)
    prop(f"home_door_{name}", "home_door_*", 0, True, basis, note)(shut)
    prop(f"home_open_{name}", "home_open_*", 0, False, basis, note + (". 열어 둔 모습" if ajar else ". 방 안쪽으로 열어 둔 모습"))(opened)


def perforated(m, w, h, n, x=0.0, z=0.05, mat="paint_white", mark=5, holes=0.62):
    """위쪽에 네모 구멍 무늬를 낸 세로 골 철판. WM019의 흰 문, WM031의 회색 문."""
    p = w / n
    for i in range(n):
        cx = x - w / 2 + p * (i + 0.5)
        m.box(mat, (p - 0.012, h, 0.012), (cx, h / 2 + 0.03, z), 0.004)
        m.box("iron", (0.012, h, 0.01), (cx + p / 2, h / 2 + 0.03, z - 0.004), 0.002)
        m.color(0.015, 0.015, 0.015)
        for j in range(int(holes / 0.052)):
            y = h - 0.10 - j * 0.052
            if j % mark == mark - 1:
                continue
            for s in (-1, 1):
                m.box("plain", (p * 0.2, 0.026, 0.002), (cx + s * p * 0.2, y, z + 0.0065), 0)
            m.box("plain", (p * 0.1, 0.012, 0.002), (cx, y + 0.026, z + 0.0065), 0)
        m.color()


def leaf_perforated(m, w, h):
    m.color(0.5, 0.42, 0.36)
    m.box("wood", (w, h, 0.02), (0, h / 2 + 0.03, 0.02), 0.002)
    m.color()
    perforated(m, w, h, 7, mat="paint_white")
    m.box("iron", (0.1, 0.035, 0.03), (0.3, 1.02, 0.068), 0.004)
    m.color(0.5, 0.42, 0.16)
    m.box("plain", (0.04, 0.05, 0.016), (0.3, 0.98, 0.085), 0.005)  # 자물쇠
    m.color()


def leaf_teal(m, w, h):
    m.box("paint_teal", (w, h, 0.03), (0, h / 2 + 0.03, 0.02), 0.002)
    for y0, y1 in ((0.12, 0.62), (0.72, 1.12)):
        m.box("paint_teal", (w - 0.18, y1 - y0, 0.008), (0, (y0 + y1) / 2, 0.038), 0.004)
    for i in range(2):
        for j in range(3):
            pane(m, "frost" if (i, j) != (1, 0) else "paper", 0.27, 0.2, -0.145 + i * 0.29, 1.33 + j * 0.22, 0.038)
    sash(m, "paint_teal", 0.62, 0.7, 2, 3, "open", 0, 1.21, 0.044, 0.03)
    m.tube("steel", [(0.34, 1.02, 0.03), (0.34, 1.02, 0.07), (0.27, 1.02, 0.075)], 0.009, 8)


def leaf_bars(m, w, h):
    """세로 살 철문과 뒤의 갈색 문. 살 모양은 발코니 창살을 따랐다."""
    m.color(0.75, 0.55, 0.42)
    m.box("veneer", (w, h, 0.02), (0, h / 2 + 0.03, 0.02), 0.002)
    m.color()
    z = 0.06
    for s in (-1, 1):
        m.bar("paint_teal", (s * (w / 2 - 0.015), 0.04, z), (s * (w / 2 - 0.015), h + 0.02, z), 0.026)
    for y in (0.055, 0.62, 1.32, h + 0.01):
        m.bar("paint_teal", (-w / 2, y, z), (w / 2, y, z), 0.024)
    for x in np.linspace(-w / 2, w / 2, 9)[1:-1]:
        m.rod("paint_teal", (x, 0.05, z), (x, h, z), 0.006, 6)
    m.color(*GOLD)
    for x in (-0.2, 0.2):
        for y in (0.12, 0.72, 1.4):
            scroll(m, "plain", x, y, z + 0.008, 0.42)
    m.color()
    m.box("iron", (0.05, 0.14, 0.035), (w / 2 - 0.03, 0.98, z + 0.012), 0.004)


def leaf_planks(m, w, h):
    """세로 널에 가로대를 댄 주황빛 나무 문. LOC_pmru06591 발코니 안쪽 벽널."""
    for i in range(6):
        m.color(*(V(0.78, 0.76, 0.66) * m.rng.uniform(0.75, 1.0)))
        m.box("veneer", (w / 6 - 0.006, h, 0.022), (-w / 2 + w * (i + 0.5) / 6, h / 2 + 0.03, 0.022), 0.003)
    m.color(0.8, 0.6, 0.45)
    for y in (0.22, 1.05, 1.82):
        m.box("wood", (w - 0.03, 0.09, 0.016), (0, y, 0.041), 0.003)
    m.color()
    m.box("zinc", (w - 0.02, 0.24, 0.003), (0, 0.16, 0.0505), 0)
    m.tube("iron", fillet([(0.32, 0.98, 0.04), (0.32, 0.98, 0.08), (0.32, 1.14, 0.08), (0.32, 1.14, 0.04)], 0.015), 0.007, 6)
    m.box("iron", (0.16, 0.022, 0.012), (0.3, 1.3, 0.042), 0.003)


entry("perf", "위쪽에 구멍 무늬를 낸 흰 골 철문을 덧댄 문. 철문 모양은 WM019 가운데(가게 문), 집에 쓴 것은 추정", "추정", "paint_white", leaf_perforated)
entry("teal", "유리 여섯 칸을 낸 청록 나무 문. 발코니 안쪽 청록 문(LOC_pmru06591)의 색을 따랐고 유리 칸은 추정", "추정", "paint_teal", leaf_teal)
entry("bars", "하트 창살 철문을 덧댄 갈색 문. 창살은 LOC_pmru06591, 문에 쓴 것은 추정", "추정", "paint_teal", leaf_bars)
entry("planks", "주황빛 널문. 널의 색과 나눔은 LOC_pmru06591 발코니 안쪽, 문에 쓴 것은 추정", "추정", "wood", leaf_planks)


# --- 골목과 가게의 문 -----------------------------------------------------------
@prop("gate_white", "gate_slat", 0, True, "사진", "두 짝씩 맞닫는 흰 골 철문. 위쪽 절반에 네모 구멍 무늬. WM019 가운데 가게. 폭 1.9m는 추정")
def _(m):
    w, h = 1.9, 2.2
    gate_frame(m, w, h + 0.05, "paint_white")
    dark(m, w, h)
    for s in (-1, 1):
        perforated(m, w / 2 - 0.02, h, 7, s * w / 4, 0.05, holes=0.75)
        m.tube("steel", fillet([(s * 0.06, 0.95, 0.055), (s * 0.06, 0.95, 0.095), (s * 0.06, 1.12, 0.095), (s * 0.06, 1.12, 0.055)], 0.015), 0.007, 6)
    m.box("plaster", (w + 0.3, 0.1, 0.3), (0, 0.0, 0.15), 0.008)


@prop("gate_folded", "gate_scissor", 0, True, "사진", "반쯤 접어 둔 마름모 철문과 뒤의 유리 가게창. WM019 왼쪽 끝. 폭 1.6m는 추정")
def _(m):
    w, h = 1.6, 2.2
    gate_frame(m, w, h, "paint_white")
    dark(m, w, h)
    m.box("paint_cream", (w, 0.78, 0.03), (0, 0.4, 0.02), 0.003)
    sash(m, "paint_white", w, 1.3, 2, 1, "open", 0, 0.8, 0.03, 0.05)
    curtain(m, "cloth", w - 0.1, 0.75, 0, 1.6, 0.012, (0.42, 0.55, 0.54))
    m.color(0.5, 0.65, 0.65)
    m.box("clear", (w - 0.08, 1.22, 0.003), (0, 1.45, 0.034), 0)
    m.color()
    xs = np.concatenate([np.linspace(-w / 2 + 0.03, -0.32, 9), np.linspace(-0.2, w / 2 - 0.03, 7)])  # 왼쪽은 접혀 촘촘하다
    for x in xs:
        for z in (0.06, 0.082):
            m.box("paint_white", (0.016, h - 0.05, 0.009), (x, h / 2, z), 0.002)
    for i in range(len(xs) - 2):
        rise = 0.62 if xs[i] < -0.35 else 0.42
        for y in (0.10, 0.80, 1.5):
            m.bar("paint_white", (xs[i], y, 0.068), (xs[i + 2], y + rise, 0.068), 0.006)
            m.bar("paint_white", (xs[i + 2], y, 0.075), (xs[i], y + rise, 0.075), 0.006)
    m.box("iron", (0.04, 0.12, 0.03), (xs[-1] - 0.02, 1.05, 0.095), 0.004)


@prop("shutter_brown", "shutter", 0, True, "사진", "넓은 살의 갈색 셔터. 위에 두루마리 통이 드러나고 고리쇠가 늘어섬. LOC_pmru06590 맨 아래. 폭 2.2m는 추정")
def _(m):
    w, h = 2.2, 2.3
    gate_frame(m, w, h, "rust")
    n = 21
    for k in range(n):
        y = 0.05 + (h - 0.05) * (k + 0.5) / n
        m.color(*(V(0.62, 0.44, 0.32) * m.rng.uniform(0.9, 1.05)))
        m.tube("paint_cream", [(-w / 2, y, 0.03), (w / 2, y, 0.03)], (h - 0.05) / n * 0.5, 8)
    m.color()
    m.tube("zinc", [(-w / 2 - 0.05, h + 0.24, 0.16), (w / 2 + 0.05, h + 0.24, 0.16)], 0.13, 18)
    m.box("rust", (w + 0.16, 0.03, 0.34), (0, h + 0.395, 0.17), 0.003)
    for x in np.linspace(-0.9, 0.9, 5):
        m.bar("rust", (x, h + 0.08, 0.0), (x, h + 0.08, 0.3), 0.024)
        m.tube("rust", fillet([(x, h + 0.08, 0.3), (x, h - 0.02, 0.3), (x + 0.04, h - 0.02, 0.3)], 0.02), 0.007, 5)
    m.box("iron", (w, 0.06, 0.05), (0, 0.045, 0.045), 0.004)
    for s in (-1, 1):
        m.box("iron", (0.1, 0.05, 0.05), (s * 0.7, 0.08, 0.075), 0.006)


@prop("gate_leaf_dark", "door_sheet", 0, True, "사진", "두 짝짜리 어두운 철판 문. 한 짝 위쪽에 창살, 분필로 쓴 듯한 흰 자국과 찢긴 종이. GW17592 왼쪽과 WM019 오른쪽")
def _(m):
    w, h = 1.16, 2.12
    gate_frame(m, w, h)
    for s in (-1, 1):
        x = s * w / 4
        m.box("iron", (w / 2 - 0.012, h, 0.028), (x, h / 2 + 0.01, 0.03), 0.003)
        for y in (0.06, 0.7, 1.35, h - 0.05):
            m.box("iron", (w / 2 - 0.03, 0.04, 0.014), (x, y, 0.05), 0.003)
        for e in (-1, 1):
            m.box("iron", (0.036, h - 0.03, 0.012), (x + e * (w / 4 - 0.03), h / 2, 0.05), 0.003)
    m.color(0.01, 0.01, 0.012)
    m.box("plain", (0.42, 0.52, 0.004), (w / 4, 1.7, 0.046), 0)
    m.color()
    bars(m, "rust", w / 4 - 0.18, w / 4 + 0.18, 1.42, 1.98, 0.054, 6, 0.006)
    m.color(0.45, 0.45, 0.42)
    for pts in ([(-0.44, 1.16), (-0.36, 1.16), (-0.36, 1.08), (-0.44, 1.07)], [(-0.45, 1.02), (-0.34, 1.02)], [(-0.44, 0.96), (-0.43, 0.88), (-0.35, 0.88)]):
        m.tube("plain", [(a, b, 0.0445) for a, b in pts], 0.004, 4)
    m.color(0.62, 0.58, 0.46)
    m.grid("cloth", [[(-0.24, 1.26, 0.046), (-0.12, 1.28, 0.05)], [(-0.22, 1.1, 0.045), (-0.1, 1.05, 0.07)]])
    m.color()
    m.tube("iron", fillet([(-0.05, 1.0, 0.05), (-0.05, 1.0, 0.1), (-0.05, 1.18, 0.1), (-0.05, 1.18, 0.05)], 0.02), 0.008, 6)
    m.box("iron", (0.2, 0.03, 0.02), (0.02, 0.92, 0.066), 0.003)
    m.box("plaster", (w + 0.3, 0.12, 0.26), (0, 0.0, 0.13), 0.01)


# --- 발코니(폭 3m, 한 층) ---------------------------------------------------------
def balcony(m, mat, d=0.62, w=1.5, h=2.35, floor="plaster", rails=(0.85, 1.6)):
    """내민 바닥과 뒷벽의 문, 철창 앞면. 살 자리를 돌려준다."""
    m.box(floor, (2 * w + 0.06, 0.1, d + 0.04), (0, 0.0, d / 2), 0.008)
    for x in np.linspace(-w * 0.9, w * 0.9, 5):
        m.bar("rust", (x, -0.075, 0), (x, -0.06, d + 0.05), 0.045)
    corrugated(m, 2 * w + 0.12, d + 0.14, (0, h + 0.12, 0), 40, 0.12)
    for s in (-1, 1):
        for z in np.arange(0.12, d, 0.12):
            m.rod(mat, (s * w, 0.05, z), (s * w, h, z), 0.0055, 5)
        for y in (0.07, *rails, h):
            m.bar(mat, (s * w, y, 0), (s * w, y, d), 0.022)
    for y in (0.07, *rails, h):
        m.bar(mat, (-w, y, d), (w, y, d), 0.026)
    for x in np.linspace(-w, w, 4):
        m.bar(mat, (x, 0.05, d), (x, h, d), 0.03)


def back_wall(m, door=(0.24, 0.5, 0.45), plank=True):
    """발코니 안쪽 벽: 문, 창, 널."""
    dark(m, 0.8, 1.95, 0.05, -0.9)
    m.color(*door)
    m.box("paint_cream", (0.76, 1.9, 0.02), (-0.9, 1.0, 0.02), 0.003)
    m.color()
    with m.at((0.35, 0.95, 0.0)):
        dark(m, 1.1, 1.0)
        sash(m, "paint_white", 1.1, 1.0, 3, 3, lambda i, j: "clear" if i == 1 else "frost", t=0.034)
    if plank:
        for k in range(6):
            m.color(*(V(0.82, 0.84, 0.72) * m.rng.uniform(0.75, 1.0)))
            m.box("veneer", (0.3, 0.84, 0.014), (-0.36 + k * 0.305, 0.48, 0.015), 0.003)
        m.color()


@prop("balcony_heart", "cage_balcony", 0, True, "사진", "살림이 들어찬 청록 하트 창살 발코니. 빨래, 대야, 화분 선반. LOC_pmru06591 가운데 층")
def _(m):
    d = 0.62
    balcony(m, "paint_teal", d)
    back_wall(m)
    for x in np.linspace(-1.5, 1.5, 28)[1:-1]:
        m.rod("paint_teal", (x, 0.07, d), (x, 2.35, d), 0.0055, 5)
    m.color(*GOLD)
    for x in np.linspace(-1.33, 1.33, 9):
        for y in (0.16, 0.98, 1.78):
            scroll(m, "plain", x, y, d + 0.01, 0.4)
    m.color()
    m.tube("wood", [(-1.45, 2.08, 0.3), (1.45, 2.05, 0.3)], 0.014, 7)
    washing(m, -1.3, 1.35, 2.065, 0.3)
    m.tube("wood", [(-1.45, 1.92, 0.48), (1.45, 1.95, 0.48)], 0.012, 7)
    washing(m, -0.2, 1.3, 1.935, 0.48, 0.7, 0.3)
    m.box("wood", (1.1, 0.02, 0.24), (-0.85, 0.86, d - 0.13), 0.002)
    pots(m, (-1.25, -1.0, -0.75, -0.5), 0.87, d - 0.13, 0.7)
    basin(m, V(0.5, 0.05, 0.36), 0.22, 0.14, (0.5, 0.09, 0.07))
    with m.at((1.0, 0.3, d - 0.08), (82, 0, 0)):
        basin(m, V(0, 0, 0), 0.24, 0.12, (0.17, 0.3, 0.45))


@prop("balcony_arch", "cage_balcony", 0, True, "사진", "큰 아치 두 개를 넣은 붉은 발코니 창살과 위쪽 천 가리개. LOC_pmru06590 왼쪽")
def _(m):
    d, mat = 0.6, "paint_red"
    balcony(m, mat, d, rails=(0.8,))
    back_wall(m, (0.6, 0.5, 0.36), False)
    for cx in (-0.75, 0.75):
        r, spring = 0.70, 1.55
        for rr in (r, r - 0.09):
            m.tube(mat, [V(cx + np.cos(a) * rr, spring + np.sin(a) * rr, d) for a in np.linspace(0, np.pi, 23)], 0.009, 5)
        for a in np.linspace(0.06, 0.94, 9) * np.pi:
            m.tube(mat, [V(cx + np.cos(a) * (r - 0.045) + np.cos(t) * 0.036, spring + np.sin(a) * (r - 0.045) + np.sin(t) * 0.036, d) for t in np.linspace(0, TAU, 9)], 0.004, 4, False)
        for x in np.linspace(-r, r, 11):
            top = spring + np.sqrt(max((r - 0.09) ** 2 - x * x, 0))
            m.rod(mat, (cx + x, 0.07, d), (cx + x, top, d), 0.0055, 5)
        for x in np.linspace(-0.5, 0.5, 4):
            scroll(m, mat, cx + x, 1.2, d + 0.008, 0.3)
        m.bar(mat, (cx - r, 1.18, d), (cx + r, 1.18, d), 0.014)
    u, v = np.meshgrid(np.linspace(0, 1, 33), np.linspace(0, 1, 6))
    m.color(0.52, 0.46, 0.36)
    m.grid("cloth", np.dstack([-1.45 + 2.9 * u, 2.32 - v * (0.24 + 0.09 * np.sin(u * 8)), d - 0.05 + 0.025 * np.sin(u * 40) * v]), shade=0.8 + 0.2 * np.cos(u * 40))
    m.color()
    m.box("paint_cream", (0.55, 0.85, 0.35), (1.1, 0.475, 0.25), 0.01)
    m.tube("wood", [(-1.45, 1.98, 0.32), (1.45, 1.96, 0.32)], 0.013, 7)
    washing(m, -0.35, 1.2, 1.97, 0.32, 0.8)
    pots(m, (-1.3, -1.05), 0.06, 0.45, 0.9)


@prop("balcony_tarp", "cage_balcony", 0, True, "사진", "파랑·하양 줄무늬 비닐로 해를 가린 발코니. LOC_pmru06591 셋째 층 오른쪽")
def _(m):
    d = 0.62
    balcony(m, "paint_teal", d)
    back_wall(m, (0.2, 0.36, 0.42), False)
    for x in np.linspace(-1.5, 1.5, 24)[1:-1]:
        m.rod("paint_teal", (x, 0.07, d), (x, 2.35, d), 0.0055, 5)
    for x0, x1, top, drop, z, k in ((-1.42, -0.25, 2.28, 1.95, d - 0.04, 0.0), (0.05, 1.56, 2.2, 1.18, d + 0.05, 2.0)):
        u, v = np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 13))
        fold = np.sin(u * 19 + k + v * 1.5)
        swag = 0.10 * np.sin(np.pi * u) * (1 - v)
        hem = 1 - 0.14 * u * (k > 1)
        m.grid("tarp", np.dstack([x0 + (x1 - x0) * u + 0.02 * np.sin(v * 7), top - swag - v * drop * hem, z + 0.022 * fold * (0.3 + v)]), shade=0.82 + 0.18 * np.cos(u * 19 + k + v * 1.5))
    m.tube("wood", [(-0.3, 2.14, 0.68), (1.62, 2.2, 0.69)], 0.014, 7)
    basin(m, V(0.75, 0.05, 0.36), 0.22, 0.14, (0.55, 0.2, 0.07))
    m.box("carton", (0.5, 0.42, 0.36), (0.1, 0.26, 0.26), 0.004)


@prop("balcony_room", "cage_balcony", 0, True, "사진", "널과 함석, 넓은 창으로 막아 방으로 쓰는 발코니. LOC_pmru06590 여섯째 층, WM020 왼쪽 아래")
def _(m):
    d, w, h = 0.62, 1.5, 2.35
    balcony(m, "paint_green", d, rails=(0.95,))
    for s in (-1, 1):
        m.box("zinc", (0.008, h, d), (s * (w - 0.02), h / 2 + 0.05, d / 2), 0)
    for k in range(11):
        zinc = k in (3, 4, 9)
        m.color(*((1, 1, 1) if zinc else V(0.80, 0.84, 0.76) * m.rng.uniform(0.7, 1.0)))
        m.box("zinc" if zinc else "veneer", (2 * w / 11 - 0.004, 0.88, 0.012), (-w + 2 * w * (k + 0.5) / 11, 0.5, d - 0.03), 0.002)
    m.color()
    with m.at((0, 0.98, d - 0.04)):
        dark(m, 2 * w, 1.32)
        sash(m, "paint_green", 2 * w - 0.04, 1.3, 7, 3, lambda i, j: "board" if i in (0, 5) else "clear" if (i + j) % 4 == 1 else "paper" if i == 6 else "frost", t=0.036)
        casement(m, "paint_green", 0.4, 0.84, 2, "frost", 0.62, 0.02, 70, -1)
    for x in np.linspace(-1.35, 1.35, 5):
        m.rod("paint_green", (x, 0.07, d), (x, h, d), 0.0055, 5)


@prop("balcony_slab", "railing", 0, True, "사진", "두꺼운 콘크리트 바닥과 X자 초록 난간, 안쪽 화분 줄, 늘어진 전선. fl_a3224d4c. 폭 2.4m, 깊이 0.6m는 추정")
def _(m):
    w, d, h, mat = 1.2, 0.6, 1.0, "paint_green"
    m.box("plaster", (2 * w + 0.12, 0.17, d + 0.06), (0, -0.085, d / 2), 0.02)
    for s in (-1, 1):
        m.bar(mat, (s * w, 0, d), (s * w, h, d), 0.034)
        for y in (0.08, h):
            m.bar(mat, (s * w, y, 0), (s * w, y, d), 0.026)
        for z in (0.15, 0.3, 0.45):
            m.rod(mat, (s * w, 0.08, z), (s * w, h, z), 0.0065)
    for y in (0.08, h):
        m.bar("rust" if y == h else mat, (-w, y, d), (w, y, d), 0.03)
    xs = np.linspace(-w, w, 17)
    for x in xs[1:-1]:
        m.rod(mat, (x, 0.08, d), (x, h, d), 0.0065)
    for i in (3, 8, 13):
        a, b = xs[i] - 0.15, xs[i] + 0.15
        for y0, y1 in ((0.08, 0.385), (0.385, 0.69), (0.69, h)):
            m.rod(mat, (a, y0, d + 0.009), (b, y1, d + 0.009), 0.004, 4)
            m.rod(mat, (b, y0, d + 0.009), (a, y1, d + 0.009), 0.004, 4)
    pots(m, np.linspace(-1.0, 1.0, 8), 0.0, d - 0.14, 0.95)
    for k in range(5):
        wire(m, sag((-w, h + 0.02 - 0.012 * k, d + 0.03), (w, h + 0.03 - 0.01 * k, d + 0.03), 0.05 + 0.035 * k, 14), 0.006 + 0.002 * (k % 3), tone=[0.05, 0.12, 0.04, 0.2, 0.05][k])


# --- 빨래걸이와 차양 -------------------------------------------------------------
def arms(m, w, d, y=0.0):
    """벽에서 내민 ㄱ자 받침쇠 둘."""
    for s in (-1, 1):
        m.bar("rust", (s * w, y, 0), (s * w, y, d), 0.02)
        m.bar("rust", (s * w, y - 0.34, 0.012), (s * w, y - 0.01, d * 0.72), 0.016)
        m.bar("rust", (s * w, y - 0.4, 0.01), (s * w, y + 0.06, 0.01), 0.022)
        m.bar("rust", (s * w, y, d), (s * w, y + 0.07, d), 0.016)


@prop("rack_shirts", "laundry_poles", 3.4, False, "사진", "창 밑 받침쇠에 건 장대 하나와 줄지어 말리는 옷. LOC_pmru06592 왼쪽 가운데")
def _(m):
    arms(m, 0.92, 0.55)
    m.tube("paint_teal", [(-1.0, 0.03, 0.5), (1.0, 0.03, 0.5)], 0.013, 8)
    m.color(0.5, 0.42, 0.25)
    m.tube("plain", [(-1.05, 0.03, 0.28), (0, 0.022, 0.29), (1.02, 0.03, 0.28)], 0.014, 7)
    m.color()
    x = -0.86
    for k in range(9):
        rgb = [(0.68, 0.68, 0.64), (0.66, 0.66, 0.6), (0.2, 0.32, 0.5), (0.7, 0.7, 0.67), (0.6, 0.48, 0.16), (0.68, 0.66, 0.62), (0.16, 0.2, 0.36), (0.66, 0.66, 0.63), (0.45, 0.2, 0.22)][k]
        if k in (2, 6):  # 바지
            for s in (0, 1):
                cloth_drape(m, 0.12, 0.62, (x + 0.07 + s * 0.11, 0.03, 0.5), rgb, folds=9, amp=0.012)
            x += 0.27
        else:  # 옷걸이째 비스듬히 건 웃옷
            shirt(m, (x + 0.09, 0.0, 0.5), rgb, m.rng.uniform(35, 65), 0.9)
            x += 0.195


@prop("rack_bare", "laundry_poles", 3.4, False, "사진", "빈 받침쇠와 대나무 장대 셋, 동그란 양말 걸이. LOC_pmru06592, LOC_pmru06591 오른쪽 위")
def _(m):
    arms(m, 0.8, 0.7)
    m.color(0.52, 0.42, 0.22)
    for z, t in ((0.2, 0.05), (0.45, -0.04), (0.66, 0.02)):
        m.tube("plain", [(-1.05, 0.026 + t * 0.3, z), (0, 0.022, z + 0.01), (1.12, 0.03, z + t)], 0.013, 7)
    m.color(0.62, 0.5, 0.14)
    c = V(0.3, -0.2, 0.45)
    m.tube("plain", [c + V(np.cos(a) * 0.17, 0, np.sin(a) * 0.17) for a in np.linspace(0, TAU, 21)], 0.006, 5, False)
    for a in np.arange(4) * TAU / 4:
        m.tube("plain", [c + V(np.cos(a) * 0.17, 0, np.sin(a) * 0.17), c + V(0, 0.2, 0)], 0.002, 4)
    m.color()
    for k, a in enumerate(np.linspace(0, TAU, 11)[:-1]):
        p = c + V(np.cos(a) * 0.17, -0.01, np.sin(a) * 0.17)
        cloth_drape(m, 0.075, 0.2 + 0.05 * (k % 3), p, [(0.66, 0.66, 0.62), (0.2, 0.22, 0.3), (0.55, 0.42, 0.42)][k % 3], folds=5, amp=0.008, turn=np.degrees(-a) + 90)


@prop("awning_stripe", "awning_zinc", 2.35, False, "사진", "초록·크림 줄무늬 천 차양과 톱니 끝단. LOC_pmru06590 다섯째 층 왼쪽. 폭 1.8m는 추정")
def _(m):
    w, d = 0.9, 0.72
    u, v = np.meshgrid(np.linspace(-1, 1, 41), np.linspace(0, 1, 7))
    m.grid("stripe", np.dstack([u * w, 0.4 - 0.4 * v - 0.03 * np.sin(np.pi * v) * np.cos(u * 5), v * d]), shade=0.9 + 0.1 * np.cos(u * 5))
    u, v = np.meshgrid(np.linspace(-1, 1, 109), np.linspace(0, 1, 3))
    m.grid("stripe", np.dstack([u * w, -v * (0.12 + 0.05 * np.abs(np.sin(u * w * np.pi / 0.2))), d + 0.004 + 0.01 * np.sin(u * 13) * v]))
    m.tube("steel", [(-w, 0.0, d), (w, 0.0, d)], 0.013, 8)
    m.tube("steel", [(-w, 0.4, 0.02), (w, 0.4, 0.02)], 0.02, 8)
    for s in (-1, 1):
        m.tube("rust", fillet([(s * w, -0.02, 0.01), (s * w, 0.14, 0.36), (s * w, 0.0, d)], 0.1), 0.01, 6)


@prop("awning_canvas", "awning_zinc", 2.35, False, "사진", "끈으로 당겨 맨 빛바랜 초록 천막과 쇠 파이프. WM019 오른쪽 가게. 폭 1.8m는 추정")
def _(m):
    w, d = 0.92, 0.8
    for s in (-1, 1):
        m.tube("rust", [(s * w, 0.36, 0.01), (s * w, -0.05, d)], 0.014, 7)
        m.tube("rust", [(s * w, -0.32, 0.01), (s * w, 0.02, d * 0.8)], 0.011, 7)
    m.tube("rust", [(-w - 0.08, -0.05, d), (w + 0.08, -0.05, d)], 0.016, 8)
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 11))
    droop = 0.09 * np.sin(np.pi * v) * np.cos(u * np.pi / 2) + 0.02 * np.sin(u * 7 + v * 4)
    m.color(0.42, 0.52, 0.42)
    m.grid("sack", np.dstack([u * w, 0.38 - 0.42 * v - droop, 0.01 + v * (d + 0.02)]), shade=0.85 + 0.15 * np.sin(u * 7 + v * 4))
    u, v = np.meshgrid(np.linspace(-1, 1, 25), np.linspace(0, 1, 4))
    m.grid("sack", np.dstack([u * w, -0.045 - v * (0.1 + 0.05 * np.sin(u * 6) ** 2), d + 0.025 + 0.02 * v * np.sin(u * 15)]))
    m.color(0.55, 0.52, 0.42)
    for x in np.linspace(-0.85, 0.85, 7):
        m.tube("cloth", [V(x + np.cos(a) * 0.004, -0.05 + np.sin(a) * 0.028, d + np.cos(a) * 0.028) for a in np.linspace(0, TAU, 9)], 0.004, 4, False)
    m.color()


@prop("awning_long", "awning_zinc", 2.35, False, "사진", "밑에서 격자 쇠틀이 받치는 낡은 골함석 차양. 가장자리가 들리고 돌을 눌러 둠. WM019 가운데. 폭 1.8m는 추정")
def _(m):
    w, d = 0.9, 0.78
    corrugated(m, 1.8, 0.8, (0, 0.28, 0), 24, 0.3, lambda u, v: -0.05 * np.exp(-((u - 0.85) / 0.1) ** 2) * v * -1.6)
    for z in (0.03, 0.27, 0.51, 0.75):
        y = 0.255 - 0.3 * z
        m.bar("rust", (-w, y, z), (w, y, z), 0.022)
    for x in np.linspace(-w, w, 5):
        m.bar("rust", (x, 0.235, 0.02), (x, 0.235 - 0.3 * d, d), 0.022)
    for x in (-w, 0, w):
        m.bar("rust", (x, -0.24, 0.01), (x, 0.06, 0.6), 0.02)
    for x, z in ((-0.6, 0.4), (0.15, 0.55), (0.5, 0.3)):
        with m.at((x, 0.32 - 0.3 * z, z), tuple(m.rng.uniform(-14, 14, 3))):
            m.box("plaster", (0.13, 0.07, 0.1), (0, 0.02, 0), 0.02)


@prop("antenna_wall", "", 3.0, False, "사진", "창가 벽에서 내민 텔레비전 안테나와 늘어진 선. WM019 왼쪽 아래, LOC_pmru06592, fl_a3224d4c")
def _(m):
    m.bar("rust", (0, 0, 0), (0, 0.02, 0.35), 0.022)
    m.bar("rust", (0, -0.25, 0.01), (0, 0.0, 0.28), 0.016)
    m.tube("zinc", [(-0.62, 0.1, 0.36), (0.62, 0.02, 0.4)], 0.011, 7)
    for i, t in enumerate(np.linspace(0.02, 0.98, 10)):
        p = V(-0.62 + 1.24 * t, 0.1 - 0.08 * t, 0.36 + 0.04 * t)
        half = 0.2 - 0.009 * i
        m.tube("steel", [p + V(0.02, half, 0.02), p, p + V(-0.02, -half, -0.02)], 0.0035, 5)
    wire(m, fillet([(-0.3, 0.07, 0.37), (-0.25, -0.2, 0.3), (0.05, -0.32, 0.1), (0.1, -0.9, 0.012)], 0.12), 0.0035)


@prop("lamp_tube_short", "lamp_tube", 2.35, False, "사진", "비스듬히 매단 짧은 형광등과 삐져나온 선. GW17592 왼쪽 위. 길이 0.6m는 추정")
def _(m):
    with m.at((0, 0, 0.02), (0, 0, -9)):
        m.box("enamel", (0.64, 0.05, 0.05), (0, 0, 0.05), 0.006)
        for s in (-1, 1):
            m.box("enamel", (0.02, 0.045, 0.05), (s * 0.31, -0.02, 0.095), 0.004)
            wire(m, [(s * 0.2, 0.02, 0.05), (s * 0.2, 0.16, 0.02), (s * 0.16, 0.2, -0.015)], 0.0025)
        m.tube("tube", [(-0.3, -0.02, 0.105), (0.3, -0.02, 0.105)], 0.0165, 12)
    wire(m, fillet([(0.3, -0.03, 0.05), (0.42, -0.14, 0.05), (0.5, 0.1, 0.02), (0.55, 0.5, 0.012)], 0.08), 0.004)
    wire(m, sag((-0.3, 0.03, 0.05), (-0.5, 0.42, 0.012), 0.12), 0.0035)


@prop("box_red", "", 1.4, False, "사진", "기둥에 단 붉은 상자. WM019 셔터 옆. 용도는 사진으로 알 수 없음. 크기는 추정")
def _(m):
    m.color(1.0, 0.75, 0.55)
    m.box("paint_red", (0.19, 0.29, 0.11), (0, 0.15, 0.055), 0.006)
    m.box("paint_red", (0.21, 0.02, 0.14), (0, 0.302, 0.065), 0.004)
    m.color(0.6, 0.35, 0.2)
    m.box("plain", (0.12, 0.15, 0.003), (0, 0.15, 0.111), 0)
    m.color()
    m.box("iron", (0.02, 0.04, 0.015), (0.075, 0.15, 0.115), 0.003)


def main():
    only, rows = sys.argv[1:], []
    for i, (name, p) in enumerate(PROPS.items()):
        m = Mesh(400 + i, fine=True)
        p["fn"](m)
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["swap"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert name.startswith("home_open") or lo[2] > -0.03, f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
    with open(ROOT / "data/props_facade.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "바꿀 것", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    for r in rows:
        print(*r[:2], *r[4:7], r[8])
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows))


if __name__ == "__main__":
    main()
