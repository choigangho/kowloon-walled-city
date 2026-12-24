"""방 안쪽 벽의 창. variety.py가 불러 만든다. 놓는 자리와 크기는 facade.py의 창과 같고, 방 안에서 보는 모습이라 깊이 0.4m를 넘지 않는다."""
import numpy as np

from facade import TAU, bars, curtain, dark, pane, prop, sash, sill
from mesh import V, fillet
from more_windows import ring
from parts import clathe, ctube, cup, disc
from props import wire

WIN = "window_steel"


@prop("win_shelf", WIN, 1.1, False, "추정", "창 앞에 유리 선반을 대고 칫솔 컵, 양념병, 작은 화분을 줄지어 둔 창")
def _(m):
    w, h = 1.0, 1.15
    dark(m, w, h)
    sash(m, "paint_white", w, h, 3, 3, lambda i, j: "frost" if j else "clear", t=0.04)
    for y in (0.36, 0.76):
        m.color(0.55, 0.68, 0.64)
        m.box("glass", (w + 0.04, 0.007, 0.13), (0, y, 0.115), 0.001)
        m.color()
        for s in (-1, 1):
            m.tube("steel", fillet([(s * 0.44, y - 0.09, 0.045), (s * 0.44, y - 0.006, 0.05), (s * 0.44, y - 0.006, 0.175), (s * 0.44, y + 0.02, 0.178)], 0.01), 0.004, 6)
    tones = [(0.32, 0.12, 0.05), (0.5, 0.42, 0.2), (0.08, 0.16, 0.08), (0.55, 0.1, 0.06), (0.6, 0.58, 0.5)]
    for y, xs in ((0.364, (-0.4, -0.29, -0.2, 0.06, 0.3, 0.4)), (0.764, (-0.36, -0.1, 0.0, 0.1, 0.36))):
        for k, x in enumerate(xs):
            t, r = m.rng.uniform(0.09, 0.2), m.rng.uniform(0.022, 0.036)
            clathe(m, tones[(k + int(y * 10)) % 5], [(0, t), (r * 0.45, t), (r * 0.45, t * 0.8), (r, t * 0.62), (r, 0), (0, 0)], 14, (x, y, 0.115), "glass" if k % 2 else "plain")
    cup(m, (0.19, 0.364, 0.12))
    for k in range(3):
        ctube(m, [(0.6, 0.12, 0.1), (0.12, 0.3, 0.5), (0.6, 0.58, 0.5)][k], [(0.19, 0.38, 0.12), (0.17 + 0.02 * k, 0.52, 0.105 + 0.012 * k)], 0.003, 5)
    sill(m, 1.12)


@prop("win_pivot", WIN, 1.1, False, "추정", "가운데 축으로 도는 큰 유리 한 장짜리 쇠창. 비스듬히 돌려 막대로 받쳤다")
def _(m):
    w, h = 1.04, 1.1
    dark(m, w, h)
    sash(m, "paint_grey", w, h, 1, 1, "open", t=0.05)
    with m.at((0, h / 2, 0.14), (-17, 0, 0)):
        sash(m, "paint_grey", w - 0.12, h - 0.14, 1, 1, "frost", 0, -(h - 0.14) / 2, 0, 0.03)
        m.box("paint_grey", (0.02, 0.05, 0.03), (0.3, -0.46, 0.02), 0.002)
    for s in (-1, 1):
        m.box("iron", (0.05, 0.09, 0.12), (s * 0.475, h / 2, 0.085), 0.004)
        disc(m, "steel", (s * 0.475, h / 2, 0.145), 0.018, 0.008, "z", sides=10)
    m.tube("iron", [(0.3, 0.05, 0.04), (0.3, 0.09, 0.26)], 0.006, 6)
    sill(m, 1.16)


@prop("win_round", WIN, 1.1, False, "추정", "둥근 창. 시멘트 테 안에 십자 살과 유리 네 쪽이 있고 한 쪽은 종이로 때웠다")
def _(m):
    r, c = 0.45, 0.6
    a = np.linspace(0, TAU, 49)
    disc(m, "plain", (0, c, 0.002), r + 0.03, 0.004, "z", (0.025, 0.028, 0.03), 40, 0.001)
    m.tube("plaster", [V(np.cos(t) * (r + 0.05), c + np.sin(t) * (r + 0.05), 0.036) for t in a], 0.06, 8, False)
    m.tube("paint_teal", [V(np.cos(t) * (r - 0.02), c + np.sin(t) * (r - 0.02), 0.035) for t in a], 0.02, 6, False)
    for k in range(4):
        b = np.linspace(k * TAU / 4, (k + 1) * TAU / 4, 11)
        n = 12
        m.color(*((0.5, 0.46, 0.36) if k == 2 else V(1, 1, 1) * m.rng.uniform(0.7, 1.0)))
        m.add("cloth" if k == 2 else "frost", [(0, c, 0.025), *[(np.cos(t) * (r - 0.02), c + np.sin(t) * (r - 0.02), 0.025) for t in b]], [(0, 0, 1)] * n, [(0, 0), *[(np.cos(t), np.sin(t)) for t in b]], [[0, i, i + 1] for i in range(1, n - 1)])
        m.color()
    m.box("paint_teal", (2 * r - 0.04, 0.028, 0.026), (0, c, 0.035), 0.002)
    m.box("paint_teal", (0.028, 2 * r - 0.04, 0.026), (0, c, 0.035), 0.002)
    ring(m, "paint_teal", 0, c, 0.035, 0.14, 0.01, 28, 6)


@prop("win_hung", WIN, 1.1, False, "추정", "위아래로 미는 창. 아래 짝을 올리고 나무토막으로 괴었다. 옆에 도르래 줄이 보인다")
def _(m):
    w, h = 0.86, 1.24
    dark(m, w, h)
    for s in (-1, 1):
        m.box("wood_paint", (0.1, h, 0.06), (s * (w / 2 + 0.02), h / 2, 0.03), 0.004)
        disc(m, "steel", (s * (w / 2 - 0.045), h - 0.1, 0.075), 0.022, 0.012, "z", sides=16)
        m.tube("cloth", [(s * (w / 2 - 0.045), h - 0.1, 0.09), (s * (w / 2 - 0.045), 0.94, 0.09)], 0.004, 5)
    m.box("wood_paint", (w + 0.2, 0.1, 0.07), (0, h - 0.02, 0.035), 0.004)
    m.box("wood_paint", (w + 0.2, 0.05, 0.12), (0, 0.02, 0.06), 0.005)
    sash(m, "wood_paint", w - 0.06, 0.6, 2, 2, "frost", 0, 0.58, 0.025, 0.045)
    sash(m, "wood_paint", w - 0.06, 0.6, 2, 2, lambda i, j: "board" if (i, j) == (1, 0) else "clear", 0, 0.34, 0.065, 0.045)
    with m.at((0.22, 0.19, 0.065), (0, 0, 4)):
        m.box("wood", (0.045, 0.29, 0.035), (0, 0, 0), 0.003)
    bars(m, "rust", -0.36, 0.36, 0.05, 0.36, 0.014, 6, 0.006)


@prop("win_hoppers", WIN, 1.1, False, "추정", "세 단으로 나뉘어 안으로 젖혀지는 쇠창. 쇠사슬로 벌어진 만큼 붙든다")
def _(m):
    w, h = 1.06, 1.2
    dark(m, w, h)
    sash(m, "rust", w, h, 1, 3, "open", t=0.04)
    for k, turn in enumerate((-24, 0, -13)):
        with m.at((0, 0.025 + k * 0.4, 0.045), (-turn, 0, 0)):
            sash(m, "rust", w - 0.07, 0.36, 3, 1, lambda i, j: "paper" if (i, k) == (2, 1) else "frost", 0, 0, 0, 0.026)
        if turn:
            t = np.radians(-turn)
            for s in (-1, 1):
                wire(m, [V(s * 0.46, 0.38 + k * 0.4, 0.04), V(s * 0.46, 0.33 + k * 0.4, 0.05 + 0.13 * np.sin(t)), V(s * 0.46, 0.025 + k * 0.4 + 0.34 * np.cos(t), 0.05 + 0.34 * np.sin(t))], 0.0025, "steel", 0.4)
        m.box("iron", (0.05, 0.03, 0.02), (0, 0.36 + k * 0.4, 0.05 + 0.33 * np.sin(np.radians(max(0, -turn)))), 0.002)
    sill(m, 1.16)


@prop("win_inward", WIN, 1.1, False, "추정", "두 짝을 방 안으로 연 창. 문틀에 흰 가림 천을 반만 치고, 밖에는 가는 쇠살이 있다")
def _(m):
    w, h, mat = 0.94, 1.15, "paint_cream"
    dark(m, w, h)
    bars(m, "iron", -0.4, 0.4, 0.03, h - 0.03, 0.014, 9, 0.006)
    for y in (0.35, 0.8):
        m.box("iron", (w, 0.022, 0.006), (0, y, 0.014), 0)
    sash(m, mat, w, h, 1, 1, "open", t=0.055, z=0.035)
    for s, turn in ((-1, 58), (1, 67)):
        with m.at((s * 0.42, 0.04, 0.06), (0, s * turn, 0)):
            sash(m, mat, 0.36, h - 0.09, 1, 3, "clear" if s > 0 else "frost", -s * 0.18, 0, 0, 0.034)
    m.tube("steel", [(-0.44, 0.63, 0.052), (0.44, 0.63, 0.052)], 0.004, 5)
    curtain(m, "cloth", 0.8, 0.52, 0, 0.635, 0.056, (0.62, 0.6, 0.52))
    sill(m, 1.06, d=0.14)


@prop("win_coloured", WIN, 1.1, False, "추정", "마름모로 짠 나무 살에 붉고 푸른 유리를 끼운 옛 광둥식 창")
def _(m):
    w, h = 0.96, 1.2
    dark(m, w, h)
    sash(m, "rosewood", w, h, 1, 1, "open", t=0.06, z=0.03)
    m.box("rosewood", (0.05, h, 0.035), (0, h / 2, 0.032), 0.003)
    tones = [(0.34, 0.05, 0.04), (0.05, 0.13, 0.3), (0.42, 0.3, 0.05), (0.05, 0.22, 0.12), (0.3, 0.34, 0.33)]
    for s in (-1, 1):
        x0, pw, ph = s * 0.225, 0.39, h - 0.12
        cols, rows = 2, 5
        dx, dy = pw / cols, ph / rows
        at = lambda u, v: (x0 - pw / 2 + np.clip(u, 0, cols) * dx, 0.06 + np.clip(v, 0, rows) * dy)
        for i in range(2 * cols + 1):
            for j in range(2 * rows + 1):
                if (i + j) % 2 == 0:
                    continue
                u, v = i / 2, j / 2
                q = [at(u - 0.5, v), at(u, v - 0.5), at(u + 0.5, v), at(u, v + 0.5)]
                m.color(*(V(*tones[(i * 2 + j * 3 + (s > 0)) % 5]) * m.rng.uniform(0.8, 1.2)))
                m.add("frost", [(*p, 0.024) for p in q], [(0, 0, 1)] * 4, q, [[0, 1, 2], [0, 2, 3]])
                m.color()
                for a, b in ((q[0], q[1]), (q[1], q[2]), (q[2], q[3]), (q[3], q[0])):
                    if np.hypot(a[0] - b[0], a[1] - b[1]) > 0.02 and a[0] != b[0] and a[1] != b[1]:
                        m.bar("rosewood", (*a, 0.03), (*b, 0.03), 0.012)
    m.box("iron", (0.03, 0.12, 0.02), (0, 0.55, 0.058), 0.003)
    sill(m, 1.08)


@prop("win_slits", WIN, 1.1, False, "추정", "벽돌 벽에 세로로 길게 낸 좁은 틈 셋. 하나는 헝겊으로 막았다")
def _(m):
    w, h = 1.06, 1.12
    m.box("plaster", (w, 0.12, 0.06), (0, 0.06, 0.03), 0.006)
    m.box("plaster", (w, 0.12, 0.06), (0, h - 0.06, 0.03), 0.006)
    for x, t in ((-0.46, 0.14), (-0.17, 0.2), (0.17, 0.2), (0.46, 0.14)):
        m.box("plaster", (t, h - 0.24, 0.06), (x, h / 2, 0.03), 0.006)
    for k, x in enumerate((-0.33, 0.0, 0.33)):
        dark(m, 0.13, h - 0.24, 0.12, x)
        if k == 2:
            for j in range(5):
                m.color(*[(0.3, 0.32, 0.36), (0.42, 0.34, 0.26)][j % 2])
                m.box("cloth", (0.125, 0.16, 0.07), (x, 0.2 + j * 0.165, 0.035), 0.03)
                m.color()
            continue
        pane(m, "frost", 0.13, h - 0.24, x, h / 2, 0.014)
        for y in (0.35, 0.6, 0.85):
            m.tube("rust", [(x - 0.07, y, 0.03), (x + 0.07, y, 0.03)], 0.007, 6)


@prop("win_taped", WIN, 1.1, False, "추정", "태풍에 깨질까 봐 유리마다 X자로 종이테이프를 붙인 쇠창. 테이프 끝이 말려 있다")
def _(m):
    w, h, mat = 1.08, 1.14, "paint_green"
    dark(m, w, h)
    sash(m, mat, w, h, 2, 2, "clear", t=0.04)
    m.box(mat, (0.035, h, 0.034), (0, h / 2, 0.034), 0.002)
    for i in range(2):
        for j in range(2):
            cx, cy = (i - 0.5) * w / 2, (j + 0.5) * h / 2
            a = np.degrees(np.arctan2(h / 2 - 0.08, w / 2 - 0.08))
            for s in (-1, 1):
                if (i, j, s) == (1, 0, 1):
                    continue
                m.color(*(V(0.55, 0.46, 0.27) * m.rng.uniform(0.8, 1.1)))
                with m.at((cx, cy, 0.029 + 0.0008 * s), (0, 0, s * a)):
                    m.box("cloth", (0.64, 0.045, 0.0008), (0, 0, 0), 0)
                m.color()
    m.color(0.5, 0.42, 0.25)
    m.grid("cloth", [[(0.12 + 0.1 * t + d, 0.1 + 0.12 * t - d, 0.03 + 0.05 * (1 - t) ** 2) for d in (-0.016, 0.016)] for t in np.linspace(0, 1, 7)])
    m.color()
    for s in (-1, 1):
        m.tube("iron", fillet([(s * 0.05, 0.5, 0.045), (s * 0.05, 0.5, 0.08), (s * 0.05, 0.4, 0.085)], 0.012), 0.006, 6)
    sill(m, 1.16)


@prop("win_hatch", WIN, 1.1, False, "추정", "유리 없이 널판 덧문만 있는 창. 위 경첩으로 들어 올려 막대로 받쳐 놓았다")
def _(m):
    w, h = 0.98, 1.0
    dark(m, w, h)
    for s in (-1, 1):
        m.box("wood", (0.07, h + 0.12, 0.05), (s * (w / 2 + 0.02), h / 2, 0.025), 0.004)
        m.box("wood", (w + 0.14, 0.07, 0.05), (0, h / 2 + s * (h / 2 + 0.03), 0.026), 0.004)
    bars(m, "bamboo", -0.38, 0.38, 0.0, h, 0.02, 6, 0.012)
    with m.at((0, h - 0.01, 0.06), (-22, 0, 0)):
        for k in range(5):
            m.color(*(V(0.9, 0.85, 0.75) * m.rng.uniform(0.7, 1.05)))
            m.box("wood", (w / 5 - 0.006, 0.62, 0.018), ((k - 2) * w / 5, -0.31, 0), 0.002)
        m.color()
        for y in (-0.1, -0.52):
            m.box("wood", (w - 0.04, 0.07, 0.016), (0, y, 0.017), 0.002)
        for x in (-0.3, 0.3):
            m.box("iron", (0.03, 0.16, 0.005), (x, -0.06, 0.028), 0.001)
    m.tube("bamboo", [(0.34, 0.0, 0.055), (0.32, 0.43, 0.285)], 0.011, 8)


@prop("win_blinds", WIN, 1.1, False, "추정", "먼지 앉은 얇은 금속 발. 한쪽 줄이 끊겨 비스듬히 처지고 살 몇 개가 꺾였다")
def _(m):
    w, h = 1.0, 1.15
    dark(m, w, h)
    sash(m, "steel", w, h, 2, 1, "frost", t=0.035, z=0.025)
    m.box("paint_white", (w + 0.04, 0.035, 0.04), (0, h - 0.01, 0.075), 0.003)
    n = 27
    for k in range(n):
        y = h - 0.05 - k * 0.032
        tilt = -max(0, k - 12) * 0.55
        m.color(*(V(0.56, 0.55, 0.48) * m.rng.uniform(0.8, 1.05)))
        if k in (9, 10, 17):
            x = 0.12 + 0.1 * (k % 3)
            for x0, x1, drop in ((-w / 2 + 0.02, x, 0.0), (x, w / 2 - 0.02, 0.05)):
                m.grid("plain", [[(x0, y, 0.066), (x1, y - 0.03, 0.066)], [(x0, y + 0.008, 0.088), (x1, y - 0.022, 0.09)]] if not drop else [[(x0, y - 0.03, 0.066), (x1, y, 0.066)], [(x0, y - 0.022, 0.09), (x1, y + 0.008, 0.088)]])
        else:
            with m.at((0, y, 0.077), (24, 0, tilt)):
                m.box("plain", (w - 0.04, 0.0015, 0.025), (0, 0, 0), 0)
        m.color()
    with m.at((0, h - 0.05 - n * 0.032, 0.077), (0, 0, -8)):
        m.box("paint_white", (w - 0.03, 0.02, 0.028), (0, 0, 0), 0.003)
    for x in (-0.36, 0.36):
        m.tube("cloth", [(x, h - 0.02, 0.091), (x, h - 0.05 - n * 0.032 - x * 0.14, 0.091)], 0.0016, 4)
    m.tube("cloth", [(0.45, h - 0.03, 0.098), (0.455, 0.6, 0.1), (0.45, 0.24, 0.1)], 0.0016, 4)


@prop("win_drying", WIN, 1.1, False, "추정", "창틀 위에 대나무 막대를 걸고 셔츠와 수건을 널어 창을 반쯤 가린 것")
def _(m):
    w, h, mat = 1.04, 1.12, "paint_sky"
    dark(m, w, h)
    sash(m, mat, w, h, 2, 1, "open", t=0.045)
    sash(m, mat, 0.48, 0.74, 1, 1, "frost", -0.25, 0.03, 0.036, 0.03)
    sash(m, mat, 0.48, 0.74, 1, 1, "clear", 0.25, 0.03, 0.036, 0.03)
    m.box(mat, (w, 0.035, 0.03), (0, 0.8, 0.034), 0.002)
    for i in range(4):
        pane(m, "frost", 0.24, 0.27, (i - 1.5) * 0.25, 0.955, 0.03)
    for s in (-1, 1):
        m.tube("steel", fillet([(s * 0.5, 1.12, 0.03), (s * 0.5, 1.12, 0.16), (s * 0.5, 1.16, 0.17)], 0.02), 0.005, 6)
    m.tube("bamboo", [(-0.56, 1.135, 0.15), (0.56, 1.13, 0.15)], 0.012, 8)
    sill(m, 1.14)
    for x0, x1, drop, rgb in ((-0.45, -0.15, 0.62, (0.5, 0.48, 0.42)), (-0.1, 0.12, 0.4, (0.42, 0.2, 0.2)), (0.17, 0.47, 0.72, (0.2, 0.28, 0.38))):
        u, v = np.meshgrid(np.linspace(0, 1, 17), np.linspace(0, 1, 7))
        k = m.rng.uniform(0, 6)
        for side, long in ((1, drop), (-1, drop * 0.7)):
            m.color(*rgb)
            fold = np.sin(u * 15 + k)
            m.grid("cloth", np.dstack([x0 + (x1 - x0) * u, 1.148 - v * long, 0.15 + side * (0.014 + 0.006 * fold * v)]), thick=0.0015, shade=0.8 + 0.2 * fold)
        m.color()
