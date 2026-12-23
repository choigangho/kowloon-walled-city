"""창과 돌출 철창 셋째 묶음. variety.py가 불러 만든다. 놓는 자리와 크기는 facade.py의 창, 철창과 같다."""
import numpy as np

from facade import TAU, GOLD, back_window, bars, cage_box, casement, curtain, dark, floor_plate, floor_slats, hood, pane, pots, prop, sash, sill, washing
from indoor import basin, carton, cloth_drape, shirt, shrub
from mesh import V, fillet, sag
from parts import cbox, clathe, ctube, disc, suitcase
from props import corrugated, plant, wire

WIN, CAGE = "window_steel", "cage_window"


def ring(m, mat, x, y, z, r, t=0.005, n=16, sides=4):
    m.tube(mat, [V(x + np.cos(a) * r, y + np.sin(a) * r, z) for a in np.linspace(0, TAU, n + 1)], t, sides, False)


def edge(m, mat, w, h, z, t=0.022, y=0.0, d=0.012):
    """덧댄 창살의 네 변과 벽에 박은 다리."""
    for s in (-1, 1):
        m.box(mat, (t, h, d), (s * w / 2, y + h / 2, z), 0.002)
        m.box(mat, (w, t, d), (0, y + h / 2 + s * h / 2, z), 0.002)
        for q in (0.08, h - 0.08):
            m.rod(mat, (s * w / 2, y + q, 0), (s * w / 2, y + q, z), 0.006, 5)


# --- 창 ---------------------------------------------------------------------
@prop("win_slide", WIN, 1.1, False, "추정", "은빛 알루미늄 미닫이창. 두 짝이 앞뒤 홈에 어긋나 있고 한쪽이 반쯤 열렸다")
def _(m):
    w, h = 1.12, 1.0
    dark(m, w, h)
    curtain(m, "cloth", 0.42, 0.93, -0.32, 0.97, 0.010, (0.56, 0.5, 0.36))
    sash(m, "steel", w, h, 1, 1, "open", t=0.045, z=0.032)
    for y in (0.012, 0.03):
        m.box("steel", (w, 0.006, 0.075), (0, y, 0.045), 0)
    sash(m, "steel", 0.57, 0.92, 1, 1, "clear", -0.25, 0.04, 0.03, 0.034)
    sash(m, "steel", 0.57, 0.92, 1, 1, "frost", -0.05, 0.04, 0.056, 0.034)
    cbox(m, (0.06, 0.06, 0.06), (0.012, 0.09, 0.012), (0.215, 0.5, 0.076))
    sill(m, 1.2, d=0.12)


@prop("win_slide_four", WIN, 1.1, False, "추정", "위에 작은 창이 줄지은 네 짝 알루미늄 미닫이창. 짝마다 유리가 다르다")
def _(m):
    w, h = 1.16, 1.2
    dark(m, w, h)
    sash(m, "steel", w, h, 1, 1, "open", t=0.04, z=0.035)
    m.box("steel", (w, 0.04, 0.05), (0, 0.86, 0.035), 0.002)
    sash(m, "steel", w - 0.06, 0.29, 4, 1, lambda i, j: "board" if i == 3 else "frost", 0, 0.88, 0.032, 0.02)
    for i, (x, kind) in enumerate(((-0.42, "frost"), (-0.17, "clear"), (0.13, "frost"), (0.4, "clear"))):
        sash(m, "steel", 0.3, 0.83, 1, 1, kind, x, 0.02, 0.028 + 0.024 * (i % 2), 0.026)
    m.color(0.5, 0.1, 0.08)
    m.box("cloth", (0.12, 0.17, 0.002), (0.13, 0.52, 0.056), 0)  # 유리에 붙인 붉은 종이
    m.color()
    sill(m, 1.22)


@prop("win_shutters", WIN, 1.1, False, "추정", "나무 살을 비스듬히 끼운 덧문 두 짝. 한 짝은 조금 열리고 살 하나가 빠졌다")
def _(m):
    w, h = 1.0, 1.22
    dark(m, w, h)
    sash(m, "wood_paint", w, h, 1, 1, "open", t=0.05, z=0.03)
    for s, angle in ((1, 4), (-1, 28)):
        with m.at((-s * 0.47, 0.04, 0.055), (0, -s * angle, 0)):
            for x in (0.02, 0.44):
                m.box("wood_paint", (0.045, 1.13, 0.03), (s * x, 0.565, 0), 0.003)
            for y in (0.02, 0.57, 1.11):
                m.box("wood_paint", (0.45, 0.055, 0.028), (s * 0.23, y, 0), 0.003)
            for k in range(20):
                if (s, k) == (-1, 6):
                    continue
                with m.at((s * 0.23, 0.075 + k * 0.0525, 0), (42, 0, 0)):
                    m.box("wood_paint", (0.38, 0.05, 0.007), (0, 0, 0), 0.001)
    sill(m, 1.12)


@prop("win_timber", WIN, 1.1, False, "추정", "여섯 칸 유리의 낡은 나무 여닫이창과 위쪽 가로창. 문살이 굵고 칠이 바랬다")
def _(m):
    w, h = 0.96, 1.24
    dark(m, w, h)
    m.color(0.8, 0.72, 0.6)
    sash(m, "wood", w, h, 1, 1, "open", t=0.065, z=0.03)
    m.box("wood", (w, 0.06, 0.05), (0, 0.9, 0.032), 0.004)
    m.color()
    sash(m, "wood", w - 0.1, 0.27, 3, 1, lambda i, j: "clear" if i else "paper", 0, 0.93, 0.032, 0.035)
    sash(m, "wood", 0.42, 0.85, 1, 3, lambda i, j: "frost" if j != 1 else "clear", -0.21, 0.03, 0.034, 0.045)
    casement(m, "wood", 0.42, 0.85, 3, "clear", 0.43, 0.03, 24, -1)
    hood(m, 1.14, h + 0.05, 0.12)
    sill(m, 1.1)


@prop("win_arched", WIN, 1.1, False, "추정", "위가 반원인 창. 부챗살과 둥근 시멘트 테. 아치 발코니(WM020 오른쪽)를 창 크기로 옮김")
def _(m):
    w, spring = 0.86, 0.72
    r = w / 2
    a = np.linspace(0, np.pi, 19)
    dark(m, w, spring)
    m.color(0.025, 0.028, 0.03)
    m.add("plain", [(0, spring, 0.005), *[(np.cos(t) * r, spring + np.sin(t) * r, 0.005) for t in a]], [(0, 0, 1)] * 20, [(0, 0)] * 20, [[0, k, k + 1] for k in range(1, 19)])
    m.color()
    m.tube("plaster", [V(np.cos(t) * (r + 0.04), spring + np.sin(t) * (r + 0.04), 0.03) for t in a], 0.05, 6)
    for s in (-1, 1):
        m.box("plaster", (0.09, spring, 0.07), (s * (r + 0.04), spring / 2, 0.035), 0.006)
    m.tube("paint_teal", [V(np.cos(t) * (r - 0.02), spring + np.sin(t) * (r - 0.02), 0.03) for t in a], 0.016, 4)
    for t in np.linspace(0, np.pi, 7)[1:-1]:
        m.bar("paint_teal", (np.cos(t) * 0.12, spring + np.sin(t) * 0.12, 0.03), (np.cos(t) * (r - 0.02), spring + np.sin(t) * (r - 0.02), 0.03), 0.014)
    m.tube("paint_teal", [V(np.cos(t) * 0.12, spring + np.sin(t) * 0.12, 0.03) for t in a[::2]], 0.009, 4)
    m.color(0.34, 0.42, 0.41)
    m.add("frost", [(0, spring, 0.022), *[(np.cos(t) * (r - 0.03), spring + np.sin(t) * (r - 0.03), 0.022) for t in a]], [(0, 0, 1)] * 20, [(np.cos(t), np.sin(t)) for t in (0, *a)], [[0, k, k + 1] for k in range(1, 19)])
    m.color()
    sash(m, "paint_teal", w, spring, 2, 2, lambda i, j: "clear" if (i, j) == (0, 1) else "frost", t=0.034)
    sill(m, 1.06)


@prop("win_glassblock", WIN, 1.1, False, "추정", "두꺼운 유리벽돌 스물다섯 장을 쌓고 가운데 한 칸만 환기 창을 낸 것")
def _(m):
    n, p = 5, 0.2
    dark(m, n * p, n * p)
    for i in range(n):
        for j in range(n):
            x, y = (i - 2) * p, (j + 0.5) * p
            if (i, j) == (2, 3):
                sash(m, "rust", p, p, 1, 1, "open", x, j * p, 0.04, 0.02)
                with m.at((x, y + 0.08, 0.05), (-35, 0, 0)):
                    pane(m, "clear", 0.16, 0.16, 0, -0.08, 0)
                continue
            m.color(*(V(0.75, 0.95, 0.9) * m.rng.uniform(0.75, 1.1)))
            m.box("frost", (p - 0.018, p - 0.018, 0.05), (x, y, 0.03), 0.014)
            m.color()
    for k in range(n + 1):
        m.box("plaster", (n * p, 0.018, 0.045), (0, k * p, 0.0235), 0.002)
        m.box("plaster", (0.018, n * p, 0.045), ((k - 2.5) * p, n * p / 2, 0.0235), 0.002)
    for s in (-1, 1):
        m.box("plaster", (0.06, 1.1, 0.07), (s * 0.54, 0.5, 0.035), 0.005)
        m.box("plaster", (1.14, 0.06, 0.07), (0, 0.5 + s * 0.53, 0.035), 0.005)


@prop("win_breeze", WIN, 1.1, False, "추정", "동그란 구멍과 꽃잎 무늬의 시멘트 바람벽돌 아홉 장으로 막은 창. 계단실과 부엌 쪽")
def _(m):
    p = 0.34
    dark(m, p * 3, p * 3)
    for i in range(3):
        for j in range(3):
            x, y = (i - 1) * p, (j + 0.5) * p
            sash(m, "plaster", p - 0.006, p - 0.006, 1, 1, "open", x, y - p / 2, 0.05, 0.034)
            for s in (-1, 1):
                for q in (-1, 1):
                    m.tube("plaster", [V(x + s * (p / 2 - np.cos(a) * p * 0.42), y + q * (p / 2 - np.sin(a) * p * 0.42), 0.05) for a in np.linspace(0, np.pi / 2, 7)], 0.015, 5)
            ring(m, "plaster", x, y, 0.05, 0.06, 0.013, 12, 5)
    hood(m, 1.14, p * 3 + 0.03, 0.1)
    sill(m, 1.14, -0.03, 0.1)


@prop("win_sunburst", WIN, 1.1, False, "추정", "한쪽 아래에서 햇살처럼 퍼지는 흰 쇠창살. 뒤는 두 칸 유리창. 홍콩 옛집 창살에 흔한 무늬")
def _(m):
    w, h, z = 1.04, 1.16, 0.066
    dark(m, w, h)
    sash(m, "iron", w, h, 2, 2, lambda i, j: "clear" if i else "frost", t=0.034)
    edge(m, "paint_white", w, h, z)
    c = V(-w / 2, 0, z)
    for a in np.linspace(0.12, np.pi / 2 - 0.12, 8):
        d = V(np.cos(a), np.sin(a), 0)
        k = min(w / d[0], h / d[1])
        m.rod("paint_white", c + d * 0.3, c + d * k, 0.0055, 5)
    for r in (0.3, 0.2, 0.68):
        m.tube("paint_white", [c + V(np.cos(a) * r, np.sin(a) * r, 0.006) for a in np.linspace(0, np.pi / 2, 11)], 0.006, 4)
    sill(m, 1.14)


@prop("win_wavebars", WIN, 1.1, False, "추정", "물결처럼 휜 세로 살을 마주 보게 놓아 잎사귀 모양이 이어지는 초록 창살")
def _(m):
    w, h, z = 1.02, 1.14, 0.07
    dark(m, w, h)
    sash(m, "wood_paint", w, h, 2, 3, "frost", t=0.05)
    edge(m, "paint_green", w, h, z)
    t = np.linspace(0, 1, 25)
    for k in range(8):
        x = -w / 2 + w * (k + 0.5) / 8
        s = 1 if k % 2 else -1
        m.tube("paint_green", [V(x + s * 0.045 * np.sin(v * 3 * np.pi), v * h, z) for v in t], 0.0055, 5)
    for y in (h / 3, h * 2 / 3):
        m.box("paint_green", (w, 0.018, 0.008), (0, y, z - 0.004), 0)
    sill(m, 1.12)


@prop("win_squares", WIN, 1.1, False, "추정", "크고 작은 네모를 겹쳐 짠 크림색 쇠창살과 뒤의 레이스 커튼")
def _(m):
    w, h, z, mat = 1.06, 1.14, 0.068, "paint_cream"
    dark(m, w, h)
    curtain(m, "cloth", 1.0, 1.05, 0, 1.1, 0.010, (0.68, 0.66, 0.6))
    sash(m, "iron", w, h, 3, 1, "open", t=0.032)
    edge(m, mat, w, h, z)
    for x, y, a, b in ((-0.3, 0.8, 0.34, 0.5), (-0.3, 0.8, 0.18, 0.28), (0.18, 0.72, 0.5, 0.36), (0.18, 0.72, 0.3, 0.18), (-0.14, 0.27, 0.62, 0.34), (0.38, 0.3, 0.22, 0.4), (0.38, 0.3, 0.1, 0.2)):
        for s in (-1, 1):
            m.box(mat, (0.012, b, 0.01), (x + s * a / 2, y, z), 0)
            m.box(mat, (a, 0.012, 0.01), (x, y + s * b / 2, z), 0)
    for (x0, y0), (x1, y1) in (((-w / 2, 0.8), (-0.47, 0.8)), ((-0.13, 0.8), (-0.07, 0.8)), ((0.43, 0.72), (w / 2, 0.72)), ((-0.3, h), (-0.3, 1.05)), ((0.18, h), (0.18, 0.9)), ((-0.14, 0.44), (-0.14, 0)), ((0.38, 0.5), (0.38, 0.54)), ((0.17, 0.27), (0.27, 0.27)), ((0.38, 0.1), (0.38, 0)), ((-w / 2, 0.27), (-0.45, 0.27))):
        m.bar(mat, (x0, y0, z), (x1, y1, z), 0.012)
    sill(m, 1.14)


@prop("win_boxgrille", WIN, 1.1, False, "추정", "벽에서 한 뼘 나온 얕은 창살 상자. 바닥 살 위에 신발과 깡통 화분, 옷걸이를 걸었다")
def _(m):
    w, h, d = 1.04, 1.12, 0.2
    dark(m, w, h)
    sash(m, "paint_sky", w, h, 2, 2, lambda i, j: "frost" if j else "clear", t=0.034)
    cage_box(m, "iron", w / 2, d, 0.0, h, (h * 0.5,), 0.1)
    for z in (0.07, 0.13):
        m.rod("iron", (-w / 2, 0, z), (w / 2, 0, z), 0.006)
    for x, c in ((-0.36, (0.5, 0.12, 0.09)), (-0.24, (0.5, 0.12, 0.09))):
        cbox(m, c, (0.085, 0.035, 0.15), (x, 0.025, 0.11), 0.014)
    clathe(m, (0.55, 0.5, 0.36), [(0, 0), (0.055, 0), (0.055, 0.13), (0, 0.13)], 14, (0.1, 0.007, 0.11), "steel")
    shrub(m, V(0.1, 0.13, 0.13), 0.17, 30)
    shirt(m, (0.3, 1.03, 0.12), (0.62, 0.6, 0.55), 12, 0.6)
    sill(m, 1.12)


@prop("win_tophung", WIN, 1.1, False, "추정", "경첩이 위에 있는 통유리 창을 막대로 받쳐 연 것. 작업장 창")
def _(m):
    w, h = 0.94, 0.96
    dark(m, w, h)
    for y in (0.24, 0.48, 0.72):
        m.rod("iron", (-w / 2, y, 0.018), (w / 2, y, 0.018), 0.006)
    sash(m, "paint_grey", w, h, 1, 1, "open", t=0.045)
    with m.at((0, h - 0.03, 0.05), (-17, 0, 0)):
        sash(m, "paint_grey", w - 0.03, 0.9, 1, 1, "clear", 0, -0.9, 0, 0.045)
        m.color(0.55, 0.53, 0.45)
        for a, b in (((-0.3, -0.8), (0.3, -0.2)), ((-0.3, -0.2), (0.3, -0.8))):
            m.bar("cloth", (*a, 0.004), (*b, 0.004), 0.03)  # 깨지지 않게 붙인 테이프
        m.color()
    m.rod("wood", (0.34, 0.03, 0.05), (0.34, 0.12, 0.29), 0.009)
    hood(m, 1.1, h + 0.06, 0.14)
    sill(m, 1.06, d=0.14)


@prop("win_plastic", WIN, 1.1, False, "추정", "유리가 없는 창에 우유빛 비닐을 덧대고 졸대로 못 박은 것. 아래가 찢겨 늘어졌다")
def _(m):
    w, h = 1.06, 1.18
    dark(m, w, h)
    sash(m, "wood", w, h, 2, 2, "open", t=0.05, z=0.025)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 15), np.linspace(0, 1, 15))
    puff = 0.028 * np.sin((u + 0.5) * np.pi * 2) ** 2 * np.sin(v * np.pi * 2) ** 2
    m.color(0.52, 0.55, 0.51)
    cut = 1 - 0.28 * np.clip(u * 2.2 + 0.1, 0, 1) - 0.05 * np.abs(np.sin(u * 17))
    m.grid("frost", np.dstack([u * w, h - v * h * cut, 0.055 + puff + 0.03 * v ** 6]))
    m.color()
    for (x, y, a, b, t) in ((0, h - 0.03, w + 0.04, 0.035, 0.6), (-w / 2 + 0.02, h / 2, 0.035, h, 0.4), (w / 2 - 0.02, h * 0.62, 0.035, h * 0.74, -0.7), (0, h * 0.52, w, 0.03, -1.2)):
        with m.at((x, y, 0.07), (0, 0, t)):
            m.box("wood", (a, b, 0.014), (0, 0, 0), 0.002)
    sill(m, 1.12)


@prop("win_tinflue", WIN, 1.1, False, "추정", "골함석으로 막고 굽은 연통을 뽑은 창. 연통 끝에 갓이 있고 주위가 그을렸다")
def _(m):
    w, h = 1.08, 1.16
    sash(m, "wood", w, h, 1, 1, "open", t=0.055, z=0.025)
    x = np.linspace(-w / 2 + 0.02, w / 2 - 0.02, 85)
    m.grid("zinc", [[(a, y, 0.04 + 0.009 * np.sin(a / 0.076 * TAU)) for a in x] for y in (0.02, h - 0.02)], double=False)
    m.box("rust", (0.32, 0.32, 0.006), (-0.2, 0.7, 0.055), 0)
    m.tube("zinc", fillet([(-0.2, 0.7, 0.04), (-0.2, 0.7, 0.2), (-0.2, 1.18, 0.2)], 0.08, 6), 0.055, 14)
    for y in (0.86, 1.04):
        m.tube("zinc", [(-0.2, y, 0.2), (-0.2, y + 0.02, 0.2)], 0.061, 14)
    m.lathe("rust", [(0.1, 0), (0.0, 0.07)], 16, (-0.2, 1.22, 0.2), double=True)
    for a in (0, 2.1, 4.2):
        m.rod("iron", (-0.2 + np.cos(a) * 0.05, 1.16, 0.2 + np.sin(a) * 0.05), (-0.2 + np.cos(a) * 0.06, 1.235, 0.2 + np.sin(a) * 0.06), 0.003)
    m.box("wood", (w, 0.05, 0.014), (0, 0.4, 0.06), 0.002)
    sill(m, 1.12)


@prop("win_exhaust", WIN, 1.1, False, "추정", "위 칸에 환풍기를 끼우고 그 밑으로 기름때가 흘러내린 부엌 창. 아래는 두 칸 유리")
def _(m):
    w, h = 0.98, 1.2
    dark(m, w, h)
    sash(m, "paint_grey", w, h, 1, 1, "open", t=0.036)
    m.box("paint_grey", (w, 0.034, 0.04), (0, 0.72, 0.03), 0.002)
    sash(m, "paint_grey", w - 0.05, 0.69, 2, 2, lambda i, j: "paper" if (i, j) == (0, 0) else "frost", 0, 0.02, 0.032, 0.024)
    m.box("veneer", (0.42, 0.42, 0.01), (0.25, 0.95, 0.03), 0)
    with m.at((-0.22, 0.95, 0.03)):
        m.box("rust", (0.42, 0.42, 0.012), (0, 0, 0), 0.002)
        ring(m, "iron", 0, 0, 0.05, 0.175, 0.014, 20, 6)
        for k in range(4):
            with m.at((0, 0, 0.03), (0, 0, k * 90 + 20)):
                with m.at((0.085, 0, 0), (28, 0, 0)):
                    m.box("iron", (0.13, 0.09, 0.003), (0, 0, 0), 0.001)
        for r in (0.06, 0.12):
            ring(m, "iron", 0, 0, 0.065, r, 0.003)
        for a in np.arange(6) * np.pi / 3:
            m.rod("iron", (0, 0, 0.065), (np.cos(a) * 0.175, np.sin(a) * 0.175, 0.06), 0.003, 4)
    m.color(0.05, 0.04, 0.03)
    for x, l in ((-0.34, 0.5), (-0.28, 0.72), (-0.2, 0.62), (-0.12, 0.4)):
        m.box("rubber", (0.035, l, 0.002), (x, 0.74 - l / 2, 0.05), 0)
    m.color()
    sill(m, 1.06)


@prop("win_newspaper", WIN, 1.1, False, "추정", "안에서 신문지를 붙여 가린 창. 금 간 유리에 테이프를 별 모양으로 붙였다")
def _(m):
    w, h = 1.1, 1.08
    dark(m, w, h)
    for i in range(3):
        for j in range(3):
            if (i, j) == (2, 2):
                continue
            with m.at((-0.35 + i * 0.35, 0.18 + j * 0.35, 0.012 + 0.002 * ((i + j) % 2)), (0, 0, m.rng.uniform(-4, 4))):
                cbox(m, tuple(V(0.52, 0.49, 0.38) * m.rng.uniform(0.75, 1.1)), (0.37, 0.37, 0.001), (0, 0, 0), 0, "cloth")
                m.color(0.17, 0.16, 0.14)
                for k in range(5):
                    m.box("plain", (0.13, 0.011, 0.0006), (-0.08 + 0.16 * (k % 2), 0.12 - k * 0.055, 0.001), 0)
                m.color()
    m.color(0.42, 0.5, 0.48)
    m.box("clear", (w, h, 0.002), (0, h / 2, 0.026), 0)
    m.color()
    sash(m, "paint_green", w, h, 2, 2, "open", t=0.04)
    m.color(0.5, 0.42, 0.26)
    for a in (15, 75, 135):
        with m.at((-0.26, 0.8, 0.036), (0, 0, a)):
            m.box("plain", (0.42, 0.03, 0.001), (0, 0, 0), 0)
    m.color()
    bars(m, "rust", -0.44, 0.44, 0.0, h, 0.065, 7, 0.007)
    sill(m, 1.16)


@prop("win_blind", WIN, 1.1, False, "사진", "창 바깥에 내린 대나무 발. 반쯤 말아 올려 끈으로 묶었다. 발은 LOC_pmru06590 다섯째 층 가운데")
def _(m):
    w, h = 1.04, 1.18
    dark(m, w, h)
    sash(m, "paint_teal", w, h, 3, 3, lambda i, j: "clear" if j == 0 else "frost", t=0.034)
    top, low = h + 0.04, 0.5
    for k, y in enumerate(np.arange(low, top, 0.021)):
        cbox(m, tuple(V(0.46, 0.33, 0.17) * m.rng.uniform(0.7, 1.1)), (1.1, 0.015, 0.006), (m.rng.uniform(-0.006, 0.006), y, 0.095 + 0.004 * np.sin(k * 0.7)), 0, "bamboo")
    m.tube("bamboo", [(-0.56, low - 0.04, 0.1), (0.56, low - 0.03, 0.1)], 0.045, 12)
    m.box("wood", (1.14, 0.035, 0.05), (0, top + 0.01, 0.085), 0.003)
    m.color(0.5, 0.44, 0.3)
    for x in (-0.38, 0.38):
        m.tube("cloth", [(x, top, 0.104), (x, low - 0.03, 0.15), (x, low - 0.09, 0.1), (x + 0.01, 0.2, 0.09)], 0.004, 4)
    m.color()
    sill(m, 1.12)


@prop("win_ragcurtain", WIN, 1.1, False, "추정", "창틀 없이 쇠막대만 박은 구멍에 헌 이불보를 친 것. 천이 막대 사이로 삐져나온다")
def _(m):
    w, h = 0.92, 1.02
    dark(m, w, h)
    for s in (-1, 1):
        m.box("plaster", (0.08, h + 0.12, 0.06), (s * (w / 2 + 0.03), h / 2, 0.03), 0.012)
    hood(m, w + 0.14, h + 0.03, 0.07)
    m.tube("bamboo", [(-w / 2, h - 0.05, 0.03), (w / 2, h - 0.06, 0.03)], 0.012, 7)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 31), np.linspace(0, 1, 9))
    m.grid("floral", np.dstack([u * 0.9, h - 0.06 - v * (0.82 + 0.1 * np.sin(u * 5)), 0.03 + 0.012 * np.sin(u * 40) + 0.085 * v * np.exp(-((u - 0.18) / 0.13) ** 2)]))
    bars(m, "rust", -0.36, 0.36, 0.0, h, 0.045, 5, 0.009)
    sill(m, 1.04, d=0.14)


@prop("win_twins", WIN, 1.1, False, "사진", "기둥을 사이에 둔 길쭉한 쌍창. 한쪽은 열리고 한쪽은 판자를 댔다. 옆벽의 좁은 창(LOC_pmru06592 옆벽)")
def _(m):
    h = 1.24
    for s in (-1, 1):
        x = s * 0.33
        dark(m, 0.4, h, 0, x)
        for e in (-1, 1):
            m.box("plaster", (0.05, h + 0.08, 0.08), (x + e * 0.225, h / 2, 0.04), 0.005)
        m.box("plaster", (0.5, 0.05, 0.12), (x, h + 0.03, 0.06), 0.005)
        m.box("plaster", (0.5, 0.05, 0.14), (x, -0.03, 0.07), 0.005)
        sash(m, "iron", 0.4, h, 1, 1, "open", x, t=0.03)
    sash(m, "iron", 0.36, h - 0.04, 2, 5, lambda i, j: "clear" if (i + j) % 3 else "frost", -0.33, 0.02, 0.034, 0.02)
    casement(m, "iron", 0.36, 0.8, 3, "frost", 0.51, 0.42, 34, -1)
    pane(m, "board", 0.36, 0.38, 0.33, 0.21, 0.03)


@prop("win_toilet", WIN, 1.35, False, "추정", "변소의 작은 창. 위로 젖힌 유리 한 장과 그 아래 물통 넘침관, 옆의 환기 구멍")
def _(m):
    dark(m, 0.46, 0.4, 0.42)
    sash(m, "rust", 0.46, 0.4, 1, 1, "open", 0, 0.42, 0.03, 0.035)
    with m.at((0, 0.45, 0.045), (24, 0, 0)):
        sash(m, "rust", 0.42, 0.34, 1, 1, "frost", 0, 0, 0, 0.024)
    bars(m, "iron", -0.15, 0.15, 0.43, 0.81, 0.02, 3, 0.006)
    m.tube("pvc", fillet([(-0.1, 0.16, 0), (-0.1, 0.16, 0.13), (-0.1, 0.06, 0.13)], 0.03), 0.018, 10)
    with m.at((0.36, 0.7, 0.0), (90, 0, 0)):
        m.lathe("zinc", [(0.065, 0), (0.065, 0.05), (0.055, 0.05), (0.055, 0.01), (0, 0.01)], 16)
    for y in (0.67, 0.7, 0.73):
        m.rod("iron", (0.31, y, 0.045), (0.41, y, 0.045), 0.003)
    m.box("plaster", (0.58, 0.05, 0.1), (0, 0.38, 0.05), 0.006)


@prop("win_ledge", WIN, 1.1, False, "추정", "창턱을 널판으로 넓혀 살림을 늘어놓은 창. 간장병, 말리는 그릇, 파 화분과 낮은 난간")
def _(m):
    w, h = 1.02, 1.1
    dark(m, w, h)
    sash(m, "paint_sky", w, h, 2, 1, "open", t=0.036)
    sash(m, "paint_sky", 0.5, h - 0.04, 1, 4, "frost", -0.24, 0.02, 0.034, 0.024)
    curtain(m, "floral", 0.46, 0.5, 0.25, 1.06, 0.012)
    m.box("wood", (1.16, 0.022, 0.3), (0, -0.02, 0.16), 0.003)
    for x in (-0.45, 0.45):
        m.bar("rust", (x, -0.26, 0.012), (x, -0.035, 0.26), 0.02)
    m.rod("rust", (-0.57, 0.12, 0.3), (0.57, 0.12, 0.3), 0.006)
    for x in (-0.57, 0, 0.57):
        m.rod("rust", (x, -0.02, 0.3), (x, 0.12, 0.3), 0.006)
    for k, x in enumerate((-0.48, -0.4, -0.31)):
        clathe(m, [(0.16, 0.08, 0.04), (0.10, 0.2, 0.1), (0.5, 0.4, 0.2)][k], [(0, 0), (0.032, 0), (0.032, 0.15), (0.012, 0.2), (0.012, 0.25), (0, 0.25)], 12, (x, -0.008, 0.18 + 0.02 * k), "glass")
    for k in range(4):
        with m.at((-0.12 + 0.05 * k, 0.07, 0.17), (0, 0, 70)):
            clathe(m, (0.66, 0.65, 0.58), [(0, 0), (0.05, 0.004), (0.08, 0.02), (0.075, 0.02), (0, 0.008)], 16)
    cbox(m, (0.66, 0.66, 0.62), (0.34, 0.14, 0.18), (0.36, 0.06, 0.17), 0.012)
    for k in range(14):
        x = 0.36 + m.rng.uniform(-0.14, 0.14)
        ctube(m, (0.16, 0.36, 0.12), [(x, 0.12, 0.17), (x + m.rng.uniform(-0.05, 0.05), 0.12 + m.rng.uniform(0.15, 0.3), 0.17 + m.rng.uniform(-0.05, 0.08))], [0.005, 0.002], 4)


@prop("win_screen", WIN, 1.1, False, "추정", "초록 나무 틀의 모기장 창. 한쪽 귀퉁이가 뜯겨 말렸고 가운데를 천으로 기웠다")
def _(m):
    w, h = 1.02, 1.14
    dark(m, w, h)
    sash(m, "paint_green", w, h, 2, 1, "open", t=0.055, z=0.035)
    m.box("paint_green", (w, 0.05, 0.04), (0, 0.42, 0.035), 0.003)
    m.color(0.2, 0.24, 0.2)
    for x in np.arange(-w / 2 + 0.05, w / 2 - 0.04, 0.02):
        m.box("plain", (0.0022, h - 0.1 if x < 0.22 else 0.66, 0.001), (x, h / 2 if x < 0.22 else 0.39, 0.045), 0)
    for y in np.arange(0.05, h - 0.04, 0.02):
        m.box("plain", (w - 0.1 if y < 0.72 else 0.68, 0.0022, 0.001), (0 if y < 0.72 else -0.12, y, 0.0455), 0)
    u, v = np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 7))
    m.grid("plain", np.dstack([0.22 + 0.2 * u * v, 0.72 + 0.3 * v - 0.16 * u, 0.05 + 0.1 * u * v]))
    m.color(0.4, 0.42, 0.5)
    m.box("cloth", (0.17, 0.13, 0.003), (-0.27, 0.66, 0.048), 0)
    m.color()
    sill(m, 1.12)


@prop("win_acbox", WIN, 1.1, False, "추정", "아래를 널판으로 막아 에어컨을 끼우고 위만 유리로 남긴 창. 에어컨 위에 함석 갓")
def _(m):
    w, h = 1.0, 1.24
    dark(m, w, h)
    for k in range(4):
        m.color(*(V(0.75, 0.8, 0.72) * m.rng.uniform(0.7, 1.05)))
        m.box("wood", (w - 0.02, 0.165, 0.02), (0, 0.09 + k * 0.17, 0.028), 0.003)
    m.color()
    sash(m, "wood", w, h, 1, 1, "open", t=0.045)
    sash(m, "paint_cream", w - 0.06, 0.5, 4, 2, lambda i, j: "clear" if (i * 3 + j) % 4 == 1 else "frost", 0, 0.71, 0.034, 0.024)
    m.box("enamel", (0.56, 0.4, 0.29), (0.06, 0.32, 0.17), 0.02)
    cbox(m, (0.05, 0.05, 0.05), (0.34, 0.3, 0.004), (-0.02, 0.32, 0.316), 0)
    for k in range(17):
        m.box("steel", (0.008, 0.3, 0.012), (-0.18 + k * 0.02, 0.32, 0.32), 0)
    for y in (0.4, 0.28):
        disc(m, "iron", (0.25, y, 0.315), 0.024, 0.02)
    with m.at((0.06, 0.6, 0.02), (14, 0, 0)):
        m.box("zinc", (0.72, 0.003, 0.33), (0, 0, 0.165), 0)
    sill(m, 1.1)


@prop("win_factory", WIN, 1.1, False, "추정", "열여섯 칸 공장 철창. 가운데 네 칸이 한 판으로 아래쪽이 들려 열리고 깨진 칸은 판자로 막았다")
def _(m):
    w, h = 1.16, 1.2
    dark(m, w, h)
    kind = lambda i, j: "open" if i in (1, 2) and j in (1, 2) else "board" if (i, j) == (3, 0) else "paper" if (i, j) == (0, 3) else "frost" if (i + j) % 2 else "clear"
    sash(m, "rust", w, h, 4, 4, kind, t=0.03)
    dark(m, 0.56, 0.58, 0.31, 0, 0.012)
    with m.at((0, 0.9, 0.05), (-22, 0, 0)):
        sash(m, "rust", w / 2, h / 2, 2, 2, "frost", 0, -h / 2, 0, 0.022)
    m.color(0.3, 0.3, 0.27)
    m.tube("chrome", sag((0.05, 0.37, 0.2), (0.05, 0.05, 0.04), 0.02), 0.004, 4)
    m.color()
    sill(m, 1.22, d=0.14)


@prop("win_planks", WIN, 1.1, False, "추정", "길이도 두께도 제각각인 널을 비스듬히 못 박아 막은 창. 틈으로 어둠이 보인다")
def _(m):
    w, h = 1.0, 1.12
    dark(m, w, h)
    sash(m, "wood", w, h, 1, 1, "open", t=0.06, z=0.02)
    y = 0.05
    while y < h - 0.05:
        t = m.rng.uniform(0.08, 0.17)
        with m.at((m.rng.uniform(-0.03, 0.03), y + t / 2, 0.05 + m.rng.uniform(0, 0.01)), (0, 0, m.rng.uniform(-3.5, 3.5))):
            m.color(*(np.array([(1, .9, .75), (.7, .8, .78), (.85, .6, .5), (.6, .6, .58)][int(m.rng.integers(4))]) * m.rng.uniform(0.6, 1)))
            m.box(str(m.rng.choice(["wood", "wood", "veneer"])), (w + m.rng.uniform(-0.03, 0.14), t, m.rng.uniform(0.012, 0.024)), (0, 0, 0), 0.002)
        y += t + m.rng.uniform(0.0, 0.05)
    m.color()
    with m.at((0.05, 0.56, 0.078), (0, 0, 47)):
        m.box("wood", (1.25, 0.08, 0.018), (0, 0, 0), 0.002)
    sill(m, 1.1)


@prop("win_halfwall", WIN, 1.1, False, "추정", "아래 반을 벽돌로 쌓아 막고 위에만 낮은 미닫이를 남긴 창. 줄눈이 거칠다")
def _(m):
    w, h = 1.1, 1.18
    dark(m, w, 0.52, 0.64)
    m.box("plaster", (w, 0.62, 0.02), (0, 0.31, 0.012), 0)
    for j in range(8):
        for i in range(-3, 4):
            x = i * 0.225 + (0.1125 if j % 2 else 0)
            a, b = max(x - 0.106, -w / 2), min(x + 0.106, w / 2)
            if b - a > 0.03:
                m.box("brick", (b - a, 0.063, 0.02 + m.rng.uniform(0, 0.01)), ((a + b) / 2, 0.04 + j * 0.076, 0.034), 0.004)
    m.box("plaster", (w + 0.04, 0.045, 0.09), (0, 0.64, 0.045), 0.006)
    sash(m, "steel", w, 0.52, 1, 1, "open", 0, 0.66, 0.034, 0.034)
    sash(m, "steel", 0.5, 0.45, 1, 1, "frost", -0.26, 0.695, 0.03, 0.026)
    sash(m, "steel", 0.5, 0.45, 1, 1, "clear", -0.02, 0.695, 0.05, 0.026)
    hood(m, 1.2, h + 0.04, 0.2)


@prop("win_eyebrow", WIN, 1.1, False, "사진", "좌우와 위를 두꺼운 시멘트 틀로 두른 창과 처마 끝 물끊기. 창짝은 네 칸. WM019 왼쪽 벽의 깊은 창")
def _(m):
    w, h, d = 0.9, 1.06, 0.26
    dark(m, w, h)
    for s in (-1, 1):
        m.box("plaster", (0.09, h + 0.1, d), (s * (w / 2 + 0.045), h / 2, d / 2), 0.008)
    m.box("plaster", (w + 0.32, 0.075, d + 0.07), (0, h + 0.07, (d + 0.07) / 2), 0.008)
    m.box("plaster", (w + 0.2, 0.07, d + 0.03), (0, -0.045, (d + 0.03) / 2), 0.008)
    sash(m, "paint_teal", w, h, 2, 1, "open", t=0.034)
    sash(m, "paint_teal", 0.43, h - 0.04, 1, 4, lambda i, j: "clear" if j == 2 else "frost", -0.22, 0.02, 0.034, 0.024)
    casement(m, "paint_teal", 0.43, h - 0.04, 4, "clear", 0.43, 0.02, 40, -1)


# --- 돌출 철창 ------------------------------------------------------------------
@prop("cage_sun", CAGE, 2.1, False, "추정", "앞면 가운데에서 살이 사방으로 퍼지는 흰 철창. 가운데 고리 셋, 바닥은 함석판")
def _(m):
    back_window(m, "paint_white", "frost")
    w, d, y0, y1, mat = 0.78, 0.44, -0.12, 1.32, "paint_white"
    cage_box(m, mat, w, d, y0, y1, (), 3)
    for s in (-1, 1):
        for z in (0.15, 0.29):
            m.rod(mat, (s * w, y0, z), (s * w, y1, z), 0.0055)
    c = V(0, (y0 + y1) / 2, d)
    for a in np.arange(28) * TAU / 28:
        e = V(np.cos(a), np.sin(a), 0)
        k = min(w / max(abs(e[0]), 1e-6), (y1 - y0) / 2 / max(abs(e[1]), 1e-6))
        m.rod(mat, c + e * 0.16, c + e * k, 0.005, 4)
    for r in (0.16, 0.09, 0.44):
        ring(m, mat, c[0], c[1], d + 0.006, r, 0.0065, 28)
    floor_plate(m, w, d, y0, "zinc")
    corrugated(m, 1.66, 0.58, (0, y1 + 0.09, 0), 20)
    pots(m, (-0.5, -0.1, 0.45), y0, 0.25, 0.8)
    cloth_drape(m, 0.5, 0.6, (0.32, 1.24, 0.2), (0.24, 0.32, 0.42), folds=12)


@prop("cage_belly", CAGE, 2.1, False, "추정", "아래가 배처럼 불룩한 철창. 휜 세로 살 바닥에 화분을 놓는다")
def _(m):
    back_window(m, "paint_teal", "clear")
    w, d, y0, y1, mat = 0.74, 0.32, -0.12, 1.22, "paint_black"
    t = np.linspace(0, 1, 13)
    z = lambda v: d + 0.24 * np.exp(-((v - 0.2) / 0.17) ** 2)
    curve = [(y0 + v * (y1 - y0), z(v)) for v in t]
    for x in np.linspace(-w, w, 13):
        m.tube(mat, [(x, y0, 0.02), (x, y0 - 0.005, z(0) - 0.03), *[(x, y, q) for y, q in curve]], 0.0065, 5)
    for v in (0, 0.2, 0.48, 1):
        y, q = y0 + v * (y1 - y0), z(v)
        m.bar(mat, (-w, y, q), (w, y, q), 0.02)
        for s in (-1, 1):
            m.bar(mat, (s * w, y, 0), (s * w, y, q), 0.018)
    for x in np.linspace(-0.55, 0.55, 5):
        for s in (-1, 1):
            a = np.linspace(0, 1.4 * np.pi, 8)
            m.tube(mat, [V(x + s * (0.055 - 0.055 * np.cos(q) * (1 - q / 8)), 1.05 + 0.06 * np.sin(q) * (1 - q / 8), d + 0.01) for q in a], 0.0045, 4)
    pots(m, np.linspace(-0.6, 0.6, 5), y0 + 0.01, 0.34, 0.8)
    corrugated(m, 1.6, 0.5, (0, y1 + 0.12, 0), 20)


@prop("cage_basket", CAGE, 2.1, False, "사진", "창 아래쪽만 두른 낮은 쇠 바구니. 위는 트였고 함지와 파를 담았다. LOC_pmru06592 왼쪽 건물의 낮은 받침")
def _(m):
    back_window(m, "paint_sky", "frost", 1.3, 1.2)
    w, d, y0, y1, mat = 0.8, 0.5, -0.14, 0.3, "rust"
    cage_box(m, mat, w, d, y0, y1, (), 0.09)
    floor_slats(m, w, d, y0)
    for x in (-0.55, 0.55):
        m.bar("rust", (x, y0 - 0.32, 0.01), (x, y0 - 0.02, d * 0.85), 0.024)
    cbox(m, (0.66, 0.66, 0.62), (0.5, 0.26, 0.34), (-0.45, y0 + 0.14, 0.27), 0.02)
    m.color(0.09, 0.06, 0.04)
    m.box("plain", (0.44, 0.01, 0.28), (-0.45, y0 + 0.265, 0.27), 0)
    m.color()
    shrub(m, V(-0.55, y0 + 0.26, 0.27), 0.36, 40)
    shrub(m, V(-0.35, y0 + 0.26, 0.27), 0.28, 34)
    basin(m, V(0.15, y0 + 0.015, 0.27), 0.18, 0.12, (0.5, 0.12, 0.09))
    basin(m, V(0.15, y0 + 0.07, 0.27), 0.16, 0.12, (0.2, 0.34, 0.5))
    clathe(m, (0.2, 0.13, 0.08), [(0, 0), (0.13, 0), (0.16, 0.16), (0.12, 0.3), (0.1, 0.3), (0, 0.27)], 18, (0.58, y0 + 0.01, 0.27))
    casement(m, "paint_sky", 0.42, 1.05, 4, "frost", 0.63, 0.06, 80, -1)


@prop("cage_glazed", CAGE, 2.1, False, "추정", "철창 자리에 알루미늄 미닫이를 둘러 방을 넓힌 것. 앞뒤 유리 안으로 짐이 비친다")
def _(m):
    w, d, y0, y1 = 0.8, 0.5, -0.12, 1.3
    dark(m, 1.5, 1.35, -0.08)
    m.box("enamel", (2 * w, 0.42, 0.02), (0, y0 + 0.21, d), 0.003)
    for s in (-1, 1):
        m.box("enamel", (0.02, 0.42, d), (s * w, y0 + 0.21, d / 2), 0.003)
        with m.at((s * w, 0.3, d / 2), (0, s * 90, 0)):
            sash(m, "steel", d, y1 - 0.3, 1, 1, "frost", 0, 0, 0, 0.03)
    for i, (x, kind) in enumerate(((-0.58, "clear"), (-0.2, "frost"), (0.2, "clear"), (0.56, "frost"))):
        sash(m, "steel", 0.42, 0.96, 1, 1, kind if i % 2 else "open", x, 0.31, d + 0.018 * (i % 2 * 2 - 1), 0.028)
    m.box("steel", (2 * w + 0.03, 0.04, 0.07), (0, 0.3, d), 0.003)
    m.box("steel", (2 * w + 0.03, 0.05, 0.07), (0, y1, d), 0.003)
    carton(m, 0.36, 0.34, 0.28, (-0.52, 0.3, 0.22), 6)
    suitcase(m, (0.4, 0.26, 0.24), (0.2, 0.3, 0.22), (0.4, 0.2, 0.12), 4)
    m.box("zinc", (2 * w + 0.12, 0.012, d + 0.14), (0, y1 + 0.05, d / 2 + 0.05), 0.002)
    floor_plate(m, w, d, y0, "zinc")


@prop("cage_timber", CAGE, 2.1, False, "추정", "각목 틀에 세로 나무 살을 댄 돌출 창. 한쪽은 판자로 막고 함석을 얹었다")
def _(m):
    back_window(m, "wood", "paper", 1.1, 1.0)
    w, d, y0, y1 = 0.78, 0.48, -0.12, 1.28
    for y in (y0, 0.42, y1):
        m.box("wood", (2 * w, 0.055, 0.045), (0, y, d), 0.003)
        for s in (-1, 1):
            m.box("wood", (0.045, 0.055, d), (s * w, y, d / 2), 0.003)
    for x in (-w, 0.1, w):
        m.box("wood", (0.05, y1 - y0, 0.05), (x, (y0 + y1) / 2, d), 0.003)
    for x in np.arange(-w + 0.09, 0.06, 0.08):
        m.color(*(V(1, 0.9, 0.8) * m.rng.uniform(0.6, 1)))
        m.box("wood", (0.028, y1 - y0, 0.018), (x, (y0 + y1) / 2, d + 0.025), 0.002)
    for k in range(4):
        m.color(*(V(0.7, 0.8, 0.78) * m.rng.uniform(0.6, 1)))
        m.box("veneer", (0.168, y1 - y0 - m.rng.uniform(0, 0.12), 0.012), (0.19 + k * 0.172, (y0 + y1) / 2, d + 0.03), 0.002)
    m.color()
    for s in (-1, 1):
        for z in np.arange(0.08, d, 0.1):
            m.box("wood", (0.014, y1 - y0, 0.026), (s * w, (y0 + y1) / 2, z), 0.002)
        m.bar("wood", (s * 0.6, y0 - 0.34, 0.012), (s * 0.6, y0 - 0.02, d * 0.9), 0.045)
    for z in np.linspace(0.05, d - 0.05, 5):
        m.box("wood", (2 * w, 0.018, 0.075), (0, y0 + 0.02, z), 0.002)
    corrugated(m, 1.7, 0.6, (0, y1 + 0.12, 0), 20, 0.2)


@prop("cage_birds", CAGE, 2.1, False, "추정", "새장 둘을 매단 가는 철창. 아래에 모이통과 접은 신문. 새장은 단면도에 나오고 창에 단 것은 추정")
def _(m):
    back_window(m, "paint_green", "clear")
    w, d, y0, y1 = 0.76, 0.5, -0.12, 1.32
    cage_box(m, "paint_sky", w, d, y0, y1, (0.2, 1.1), 0.15, r=0.0045)
    m.tube("bamboo", [(-w, 1.26, 0.27), (w, 1.25, 0.27)], 0.013, 7)
    for x, top, r, h in ((-0.35, 1.12, 0.16, 0.36), (0.32, 1.06, 0.135, 0.46)):
        base = top - h
        m.color(0.5, 0.3, 0.13)
        for y in (base, base + h * 0.45, base + h * 0.72):
            m.tube("plain", [V(x + np.cos(a) * r, y, 0.27 + np.sin(a) * r) for a in np.linspace(0, TAU, 19)], 0.0045, 4, False)
        for a in np.arange(20) * TAU / 20:
            e = V(np.cos(a), 0, np.sin(a)) * r
            m.tube("plain", [V(x, base, 0.27) + e, V(x, base + h * 0.72, 0.27) + e, V(x, base + h * 0.93, 0.27) + e * 0.5, V(x, top, 0.27)], 0.002, 3, False)
        m.lathe("plain", [(0, 0), (r, 0), (r, 0.012), (0, 0.012)], 18, (x, base, 0.27))
        m.tube("plain", [(x - r, base + h * 0.35, 0.27), (x + r, base + h * 0.35, 0.27)], 0.005, 5)
        m.color()
        m.tube("chrome", [(x, top, 0.27), (x, 1.26, 0.27)], 0.003, 4)
        clathe(m, (0.4, 0.34, 0.1) if x < 0 else (0.13, 0.13, 0.12), [(0, 0), (0.022, 0.012), (0.026, 0.04), (0.012, 0.065), (0.014, 0.08), (0, 0.095)], 10, (x + 0.02, base + h * 0.36, 0.27))
    floor_slats(m, w, d, y0)
    cbox(m, (0.5, 0.47, 0.38), (0.3, 0.05, 0.22), (-0.3, y0 + 0.04, 0.25), 0.003, "cloth")
    clathe(m, (0.5, 0.42, 0.2), [(0, 0), (0.06, 0), (0.06, 0.14), (0, 0.14)], 14, (0.2, y0 + 0.01, 0.26), "steel")
    pots(m, (0.5,), y0, 0.28, 0.8)
    corrugated(m, 1.66, 0.6, (0, y1 + 0.09, 0), 20)


@prop("cage_storage", CAGE, 2.1, False, "사진", "창이 안 보이게 상자, 여행 가방, 둥근 대야, 이불 보따리를 쌓은 철창. LOC_pmru06591의 짐 찬 칸")
def _(m):
    dark(m, 1.2, 1.1)
    w, d, y0, y1 = 0.78, 0.52, -0.12, 1.34
    cage_box(m, "rust", w, d, y0, y1, (0.6,), 0.13)
    floor_slats(m, w, d, y0)
    carton(m, 0.46, 0.36, 0.38, (-0.5, y0, 0.27), 3)
    carton(m, 0.4, 0.3, 0.36, (-0.52, y0 + 0.36, 0.26), -5)
    suitcase(m, (0.52, 0.2, 0.36), (0.06, y0, 0.27), (0.3, 0.12, 0.08), 0)
    suitcase(m, (0.48, 0.17, 0.34), (0.05, y0 + 0.2, 0.27), (0.16, 0.24, 0.32), 4)
    for k, c in enumerate(((0.55, 0.14, 0.1), (0.2, 0.42, 0.36), (0.6, 0.56, 0.44))):
        with m.at((0.55, y0 + 0.24, 0.12 + 0.09 * k), (78, 0, 0)):
            basin(m, V(0, 0, 0), 0.2 - 0.012 * k, 0.1, c)
    from parts import pillow
    pillow(m, "ticking", (0.62, 0.34, 0.38), (0.08, y0 + 0.57, 0.27), None, 0.6)
    pillow(m, "cloth", (0.44, 0.28, 0.34), (0.5, y0 + 0.62, 0.27), (0.36, 0.2, 0.2), 0.7)
    m.color(0.45, 0.4, 0.28)
    m.tube("cloth", [V(0.08 + np.cos(a) * 0.32, y0 + 0.57 + np.sin(a) * 0.175, 0.27) for a in np.linspace(0, TAU, 17)], 0.006, 4, False)
    m.color()
    m.box("wood", (1.5, 0.02, 0.42), (0, 0.94, 0.27), 0.002)
    for k in range(5):
        m.color(*[(0.35, 0.28, 0.16), (0.14, 0.2, 0.26), (0.5, 0.48, 0.4)][k % 3])
        m.box("plain", (0.2, m.rng.uniform(0.1, 0.27), 0.28), (-0.58 + k * 0.28, 1.05, 0.27), 0.004)
    m.color()
    corrugated(m, 1.68, 0.62, (0, y1 + 0.09, 0), 20)


@prop("cage_kitchen", CAGE, 2.1, False, "추정", "부엌으로 쓰는 철창. 화덕에 솥을 올리고 양철판으로 바람을 막고 국자를 걸었다")
def _(m):
    dark(m, 1.2, 1.1)
    w, d, y0, y1 = 0.78, 0.56, -0.12, 1.32
    cage_box(m, "iron", w, d, y0, y1, (0.5,), 0.12)
    floor_plate(m, w, d, y0, "zinc")
    m.box("zinc", (0.75, 0.6, 0.006), (-0.38, y0 + 0.32, d - 0.02), 0)
    m.box("tile_white", (1.5, 0.05, 0.42), (0, 0.24, 0.24), 0.004)
    for x in (-0.7, 0.7):
        m.box("wood", (0.05, 0.34, 0.36), (x, 0.05, 0.24), 0.003)
    clathe(m, (1, 1, 1), [(0, 0), (0.13, 0), (0.15, 0.1), (0.12, 0.1), (0.1, 0.03), (0, 0.03)], 18, (-0.35, 0.265, 0.24), "iron")
    clathe(m, (1, 1, 1), [(0, 0), (0.12, 0.0), (0.13, 0.03), (0.13, 0.17), (0.14, 0.175), (0.02, 0.22), (0.02, 0.24), (0, 0.24)], 20, (-0.35, 0.37, 0.24), "steel")
    clathe(m, (0.5, 0.42, 0.3), [(0, 0), (0.09, 0.02), (0.12, 0.1), (0.115, 0.14), (0.03, 0.17), (0, 0.18)], 18, (0.05, 0.265, 0.24))
    m.color(0.18, 0.28, 0.36)
    m.lathe("plain", [(0, 0), (0.13, 0), (0.15, 0.03), (0.15, 0.27), (0.11, 0.32), (0.05, 0.33), (0.05, 0.36), (0, 0.36)], 18, (0.45, y0, 0.26))
    m.color()
    ctube(m, (0.42, 0.14, 0.07), sag((0.45, 0.22, 0.26), (-0.25, 0.3, 0.3), 0.1), 0.009, 6)
    m.rod("rust", (-w, 1.05, 0.3), (w, 1.05, 0.3), 0.006)
    from parts import ladle
    for k, x in enumerate((0.15, 0.25, 0.36, 0.5)):
        ladle(m, (x, 1.05, 0.3), 0.26, k % 3)
    m.tube("zinc", fillet([(-0.35, 0.95, 0.3), (-0.35, 1.2, 0.3), (-0.35, 1.2, d + 0.03)], 0.05), 0.05, 12)
    m.lathe("rust", [(0.2, 0), (0.05, 0.14)], 18, (-0.35, 0.82, 0.3), double=True)
    corrugated(m, 1.68, 0.6, (0, y1 + 0.09, 0), 20)


@prop("cage_mended", CAGE, 2.1, False, "추정", "살이 여러 개 빠지고 휘어 철사와 대나무로 얽어 맨 녹슨 철창")
def _(m):
    back_window(m, "rust", "paper", 1.0, 1.0)
    w, d, y0, y1 = 0.77, 0.46, -0.12, 1.3
    for y in (y0, 0.55, y1):
        droop = -0.06 if y == y0 else 0
        m.bar("rust", (-w, y, d), (w, y + droop, d), 0.022)
        for s in (-1, 1):
            m.bar("rust", (s * w, y, 0), (s * w, y + (droop if s > 0 else 0), d), 0.02)
    for s in (-1, 1):
        m.bar("rust", (s * w, y0, d), (s * w, y1, d), 0.025)
    for k, x in enumerate(np.linspace(-w, w, 16)[1:-1]):
        if k in (4, 5, 10):
            continue
        b = 0.05 * (k in (3, 9)) - 0.06 * (k == 11)
        m.tube("rust", [(x, y0, d), (x + b, 0.2, d + abs(b)), (x, 0.55, d), (x, y1, d)], 0.006, 5)
    m.color(0.8, 0.7, 0.5)
    m.tube("bamboo", [(-0.4, y0 - 0.05, d + 0.02), (-0.2, y1 + 0.02, d + 0.02)], 0.014, 7)
    m.tube("bamboo", [(-0.74, 0.3, d + 0.03), (0.72, 0.42, d + 0.03)], 0.014, 7)
    m.color(0.35, 0.34, 0.3)
    for y in np.linspace(0, 1.2, 9):
        m.tube("plain", [(0.18, y, d + 0.005), (0.3, y + 0.09, d + 0.012), (0.42, y - 0.02, d + 0.005)], 0.0025, 3)
    m.color()
    floor_slats(m, w, d - 0.05, y0)
    m.color(0.5, 0.48, 0.42)
    m.grid("frost", [[(-0.8 + 1.62 * u, y1 + 0.08 - 0.09 * v + 0.03 * np.sin(u * 13) * v, v * 0.55) for u in np.linspace(0, 1, 19)] for v in np.linspace(0, 1, 5)])
    m.color()


@prop("cage_canvas", CAGE, 2.1, False, "사진", "앞을 줄무늬 비닐과 천으로 거의 다 가린 철창. 끈으로 살에 묶었다. LOC_pmru06591 셋째 층 오른쪽")
def _(m):
    dark(m, 1.2, 1.1)
    w, d, y0, y1 = 0.78, 0.46, -0.12, 1.34
    cage_box(m, "paint_teal", w, d, y0, y1, (0.36, 0.86), 0.13)
    u, v = np.meshgrid(np.linspace(0, 1, 27), np.linspace(0, 1, 11))
    m.grid("tarp", np.dstack([-0.79 + u * 1.05, y1 - 0.02 - v * (1.18 + 0.05 * np.sin(u * 9)), d + 0.03 + 0.02 * np.sin(u * 15 + v * 2) + 0.05 * v * np.sin(np.pi * u)]))
    m.color(0.46, 0.42, 0.36)
    m.grid("cloth", np.dstack([0.24 + u * 0.55, y1 - 0.1 - v * (0.66 + 0.1 * u), d + 0.025 + 0.018 * np.sin(u * 19 + v * 3)]), shade=0.8 + 0.2 * np.cos(u * 19 + v * 3))
    for x in (-0.76, -0.4, 0.0, 0.26, 0.76):
        m.tube("cloth", [(x, y1 - 0.04, d + 0.03), (x + 0.02, y1 + 0.03, d), (x, y1 - 0.02, d - 0.02)], 0.004, 4)
    m.color()
    floor_slats(m, w, d, y0)
    pots(m, (0.4, 0.62), y0, 0.3, 0.75)
    corrugated(m, 1.66, 0.58, (0, y1 + 0.09, 0), 20)


@prop("cage_shelves", CAGE, 2.1, False, "사진", "세 층 선반에 분재와 작은 화분만 가득한 철창. 지붕 없이 살로 막았다. LOC_pmru06591 맨 위층의 화분 줄")
def _(m):
    back_window(m, "paint_teal", "clear")
    w, d, y0, y1 = 0.76, 0.46, -0.12, 1.24
    cage_box(m, "paint_green", w, d, y0, y1, (), 0.19)
    for k, (y, z) in enumerate(((y0 + 0.02, 0.26), (0.36, 0.36), (0.82, 0.38))):
        for q in (-0.07, 0, 0.07):
            m.box("wood", (2 * w - 0.03, 0.018, 0.055), (0, y, z + q), 0.002)
        for i, x in enumerate(np.linspace(-0.62, 0.62, 5 - k % 2)):
            r = m.rng.uniform(0.055, 0.09)
            clathe(m, [(0.42, 0.18, 0.1), (0.2, 0.3, 0.3), (0.55, 0.5, 0.4), (0.3, 0.14, 0.09)][(i + k) % 4], [(0, 0), (r * 0.75, 0), (r, r * 1.1), (r * 0.85, r * 1.1), (0, r)], 12, (x, y + 0.01, z))
            shrub(m, V(x, y + r, z), m.rng.uniform(0.16, 0.3), 22)
    for z in np.linspace(0, d, 6):
        m.rod("paint_green", (-w, y1, z), (w, y1, z), 0.006)


@prop("cage_narrow", CAGE, 2.1, False, "사진", "창 하나 폭의 좁고 높은 철창 둘을 나란히 단 것. 하나는 비었고 하나는 빨래가 찼다. 옆벽의 좁은 창(LOC_pmru06592)")
def _(m):
    for s, mat in ((-1, "rust"), (1, "paint_white")):
        x = s * 0.44
        dark(m, 0.56, 1.2, 0, x)
        sash(m, "paint_teal", 0.56, 1.2, 2, 4, lambda i, j: "frost" if (i + j) % 2 else "clear", x)
        with m.at((x, 0, 0)):
            cage_box(m, mat, 0.34, 0.36, -0.1, 1.3, (0.4, 0.85), 0.085)
            for z in (0.1, 0.2, 0.3):
                m.rod(mat, (-0.34, -0.1, z), (0.34, -0.1, z), 0.007)
            m.box("zinc", (0.78, 0.008, 0.46), (0, 1.35, 0.22), 0.002)
            if s > 0:
                m.tube("bamboo", [(-0.34, 1.2, 0.2), (0.34, 1.2, 0.2)], 0.01, 6)
                washing(m, -0.22, 0.26, 1.2, 0.2, 0.75, 0.13)


@prop("cage_expanded", CAGE, 2.1, False, "추정", "늘인 철판 그물을 앵글 틀에 끼운 철창. 가운데에 자물쇠 달린 작은 비상문")
def _(m):
    back_window(m, "paint_white", "clear")
    w, d, y0, y1 = 0.78, 0.42, -0.12, 1.32
    cage_box(m, "paint_grey", w, d, y0, y1, (), 3)
    m.color(0.33, 0.34, 0.32)
    p, q = 0.09, 0.05
    for k in np.arange(-30, 34):
        for s in (-1, 1):
            a, b = V(k * p, y0), V(k * p + s * (y1 - y0) / q * p / 2 * 1.0, y1)
            t0, t1 = 0.0, 1.0
            dx = b[0] - a[0]
            for lim, sg in ((-w, 1), (w, -1)):
                fa, fb = sg * (a[0] - lim), sg * (b[0] - lim)
                if fa < 0 and fb < 0:
                    t0, t1 = 1, 0
                elif fa < 0:
                    t0 = max(t0, fa / (fa - fb))
                elif fb < 0:
                    t1 = min(t1, fa / (fa - fb))
            if t1 - t0 > 0.02:
                m.tube("plain", [(a[0] + dx * t0, y0 + (y1 - y0) * t0, d), (a[0] + dx * t1, y0 + (y1 - y0) * t1, d)], 0.0025, 3, False)
    m.color()
    with m.at((0.2, 0.15, d + 0.02)):
        sash(m, "paint_grey", 0.56, 0.8, 1, 1, "open", 0, 0, 0, 0.028)
        cbox(m, (0.42, 0.33, 0.12), (0.045, 0.05, 0.02), (-0.27, 0.4, 0.03), 0.005)
    floor_plate(m, w, d, y0, "paint_grey")
    basin(m, V(-0.45, y0, 0.22), 0.17, 0.12, (0.2, 0.36, 0.34))
    m.tube("bamboo", [(-w, 1.2, 0.26), (w, 1.2, 0.26)], 0.012, 7)
    washing(m, -0.6, 0.0, 1.2, 0.26, 0.7)
    corrugated(m, 1.66, 0.55, (0, y1 + 0.09, 0), 20)
