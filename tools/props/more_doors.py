"""집 문 셋째 묶음. variety.py가 불러 만든다. 문짝은 폭 w, 높이 h 안에 그리고 z는 0.1을 넘지 않는다(좁은 복도에서 몸에 걸린다)."""
import numpy as np

from facade import TAU, bars, curtain, entry, pane, sash
from mesh import V, fillet
from more_lane import padlock
from parts import cbox, disc
from props import wire

BRASS, DARK = (0.5, 0.38, 0.18), (0.03, 0.03, 0.032)


def slab(m, mat, w, h, z=0.016, t=0.024, rgb=None):
    if rgb:
        m.color(*rgb)
    m.box(mat, (w, h, t), (0, h / 2 + 0.03, z), 0.002)
    m.color()


def frame(m, mat, w, h, z, t=0.026, mids=()):
    for s in (-1, 1):
        m.box(mat, (t, h, t), (s * (w - t) / 2, h / 2 + 0.03, z), 0.003)
    for y in (0.03 + t / 2, *mids, h + 0.03 - t / 2):
        m.box(mat, (w - t, t, t), (0, y, z), 0.003)


def ring(m, mat, x, y, z, r, thick=0.005, sides=20):
    m.tube(mat, [V(x + np.cos(a) * r, y + np.sin(a) * r, z) for a in np.linspace(0, TAU, sides + 1)], thick, 5, False)


def swung(m, w, half):
    """두 짝 문을 양쪽으로 열어 둔 모습. half(m, s)는 한 짝을 x=0 가운데에 그린다."""
    for s in (-1, 1):
        with m.at((s * (w / 2 - 0.02), 0, -0.15 - w / 4), (0, -s * 86, 0)):
            half(m, s)


def leaf_poles(m, w, h):
    """굵은 나무 봉을 가로로 끼워 옆으로 미는 옛 광둥식 살문과 뒤의 두 짝 나무 문."""
    for s in (-1, 1):
        m.box("wood", (w / 2 - 0.006, h, 0.022), (s * w / 4, h / 2 + 0.03, 0.014), 0.003)
        ring(m, "chrome", s * 0.07, 1.05, 0.032, 0.028, 0.004)
    poles(m, w, h)


def poles(m, w, h):
    for s in (-1, 1):
        m.box("rosewood", (0.045, h, 0.05), (s * (w / 2 - 0.022), h / 2 + 0.03, 0.068), 0.005)
    for y in np.linspace(0.12, h - 0.06, 14):
        m.tube("rosewood", [(-w / 2 + 0.03, y, 0.068), (w / 2 - 0.03, y, 0.068)], 0.019, 10)


def ajar_poles(m, w, h):
    """나무 봉은 옆으로 밀려 벽 속에 들어가고 뒤의 두 짝만 열려 있다."""
    m.box("rosewood", (0.045, h, 0.05), (-w / 2 + 0.022, h / 2 + 0.03, 0.068), 0.005)
    for y in np.linspace(0.12, h - 0.06, 14):
        m.tube("rosewood", [(-w / 2 + 0.03, y, 0.068), (-w / 2 + 0.075, y, 0.068)], 0.019, 10)

    def half(m, s):
        m.box("wood", (w / 2 - 0.006, h, 0.022), (0, h / 2 + 0.03, 0.014), 0.003)
        ring(m, "chrome", -s * 0.13, 1.05, 0.032, 0.028, 0.004)
    swung(m, w, half)


def leaf_double(m, w, h):
    """좁은 두 짝 문. 짝마다 널 석 장을 끼우고 사자 고리 대신 쇠고리를 달았다."""
    for s in (-1, 1):
        with m.at((s * w / 4, 0, 0)):
            double_half(m, w, h, s)
    m.box("wood", (0.3, 0.05, 0.03), (0, 0.76, 0.05), 0.004)


def double_half(m, w, h, s):
    q = w / 2 - 0.008
    m.box("rosewood", (q, h, 0.02), (0, h / 2 + 0.03, 0.014), 0.002)
    for x in (-1, 1):
        m.box("rosewood", (0.05, h, 0.016), (x * (q / 2 - 0.025), h / 2 + 0.03, 0.03), 0.003)
    for y in (0.09, 0.62, 0.86, 1.5, h - 0.03):
        m.box("rosewood", (q - 0.1, 0.07, 0.016), (0, y, 0.03), 0.003)
    disc(m, "chrome", (-s * 0.15, 1.12, 0.038), 0.03, 0.008, "z", BRASS)
    ring(m, "chrome", -s * 0.15, 1.085, 0.052, 0.034, 0.005)


def leaf_half(m, w, h):
    """위아래로 나뉜 문. 아래 반은 양철을 덧댄 널이고 위 반은 천을 댄 유리창."""
    m.box("wood_paint", (w, 0.95, 0.026), (0, 0.505, 0.017), 0.003)
    m.box("zinc", (w - 0.08, 0.6, 0.003), (0, 0.36, 0.032), 0)
    for x in np.linspace(-w / 2 + 0.07, w / 2 - 0.07, 7):
        for y in (0.08, 0.64):
            disc(m, "steel", (x, y, 0.033), 0.006, 0.003, "z", sides=6, edge=0.001)
    m.box("wood_paint", (w + 0.0, 0.035, 0.07), (0, 1.0, 0.045), 0.004)
    m.box("wood_paint", (w, 0.12, 0.024), (0, h - 0.03, 0.017), 0.003)
    sash(m, "wood_paint", w, h - 1.13, 2, 2, "frost", 0, 1.035, 0.02, 0.05)
    curtain(m, "floral", w - 0.12, 0.42, 0, 1.52, 0.032)
    m.tube("steel", [(-w / 2 + 0.05, 1.525, 0.042), (w / 2 - 0.05, 1.525, 0.042)], 0.004, 5)
    m.box("iron", (0.12, 0.022, 0.014), (w / 2 - 0.08, 0.9, 0.036), 0.003)


def leaf_panels(m, w, h):
    """돋을판 넷을 짠 크림색 문. 놋쇠 손잡이, 우편 구멍, 들여다보는 구멍."""
    slab(m, "paint_cream", w, h)
    for x in (-1, 1):
        for y, t in ((0.45, 0.62), (1.4, 0.86)):
            m.box("paint_cream", (w / 2 - 0.11, t, 0.006), (x * (w / 4 - 0.015), y, 0.03), 0.002)
            m.box("paint_cream", (w / 2 - 0.2, t - 0.1, 0.018), (x * (w / 4 - 0.015), y, 0.032), 0.008)
    m.color(*BRASS)
    m.box("chrome", (0.24, 0.05, 0.006), (0, 0.88, 0.032), 0.002)
    m.color(*DARK)
    m.box("plain", (0.19, 0.016, 0.002), (0, 0.88, 0.036), 0)
    m.color()
    disc(m, "chrome", (w / 2 - 0.06, 0.98, 0.028), 0.026, 0.006, "z", BRASS)
    disc(m, "chrome", (w / 2 - 0.06, 0.98, 0.034), 0.022, 0.045, "z", BRASS, edge=0.014)
    disc(m, "glass", (0, 1.62, 0.028), 0.01, 0.006, "z", DARK, 10, 0.002)


def leaf_broken(m, w, h):
    """속 빈 합판 문. 발로 찬 아래쪽이 뚫려 속 종이가 보이고, 위에 널쪽을 덧댔다."""
    slab(m, "veneer", w, h, rgb=(0.95, 0.85, 0.7))
    m.color(*DARK)
    a = np.linspace(0, TAU, 14)
    r = 0.13 * (1 + 0.3 * np.sin(a * 3 + 1) + 0.15 * np.sin(a * 5))
    r[-1] = r[0]
    m.grid("plain", [[(-0.1 + np.cos(t) * q * k, 0.42 + np.sin(t) * q * k * 1.2, 0.0295) for t, q in zip(a, r)] for k in (1, 0.01)])
    m.color(0.6, 0.5, 0.34)
    for k in range(5):
        with m.at((-0.18 + 0.04 * k, 0.42, 0.03), (0, 0, 35)):
            m.box("cloth", (0.004, 0.16, 0.006), (0, 0, 0), 0)
    m.color()
    for k in range(9):  # 갈라진 나뭇결
        t = k * TAU / 9 + 0.2
        with m.at((-0.1 + np.cos(t) * 0.15, 0.42 + np.sin(t) * 0.18, 0.033), (0, 0, np.degrees(t))):
            m.box("wood", (0.07, 0.006, 0.003), (0, 0, 0), 0)
    with m.at((0.05, 1.42, 0.034), (0, 0, -7)):
        m.box("wood", (0.62, 0.11, 0.014), (0, 0, 0), 0.002)
    m.tube("rubber", [(w / 2 - 0.05, 1.0, 0.03), (w / 2 - 0.05, 0.97, 0.06), (w / 2 - 0.05, 0.9, 0.055), (w / 2 - 0.05, 0.88, 0.03)], 0.006, 6)  # 손잡이 대신 묶은 끈


def leaf_expanded(m, w, h):
    """위쪽에 늘인 철망, 아래에 발판 쇠판을 댄 회색 철문."""
    frame(m, "paint_grey", w, h, 0.03, 0.045, (1.02,))
    m.box("paint_grey", (w - 0.06, 0.95, 0.006), (0, 0.54, 0.028), 0)
    for y in (0.3, 0.78):
        m.bar("paint_grey", (-w / 2 + 0.04, y, 0.034), (w / 2 - 0.04, y, 0.034), 0.016)
    m.box("steel", (w - 0.1, 0.2, 0.003), (0, 0.17, 0.034), 0)
    m.color(*DARK)
    m.box("plain", (w - 0.08, h - 1.06, 0.002), (0, (h + 1.08) / 2, 0.01), 0)
    m.color()
    cols, rows = 13, 12
    x0, y0, dx, dy = -w / 2 + 0.045, 1.045, (w - 0.09) / cols, (h - 1.08) / rows
    for i in range(cols):
        for j in range(rows):
            a, b = (x0 + i * dx, y0 + (j + 0.5) * dy), (x0 + (i + 1) * dx, y0 + (j + 0.5) * dy)
            t, u = (x0 + (i + 0.5) * dx, y0 + (j + 1) * dy), (x0 + (i + 0.5) * dx, y0 + j * dy)
            for p, q in ((a, t), (t, b), (b, u), (u, a)):
                m.bar("paint_grey", (*p, 0.03), (*q, 0.034), 0.004)
    m.box("iron", (0.09, 0.15, 0.04), (w / 2 - 0.07, 1.02, 0.055), 0.004)
    m.tube("steel", fillet([(w / 2 - 0.07, 1.0, 0.07), (w / 2 - 0.07, 1.0, 0.095), (w / 2 - 0.17, 1.0, 0.095)], 0.01), 0.008, 7)


def leaf_porthole(m, w, h):
    """둥근 유리창을 낸 푸른 문. 진료소에서 떼어 온 듯한 밀판이 붙었다."""
    slab(m, "paint_blue", w, h)
    c = (0, 1.45)
    disc(m, "frost", (*c, 0.027), 0.15, 0.004, "z", sides=30, edge=0.001)
    ring(m, "chrome", *c, 0.032, 0.155, 0.012, 32)
    for a in np.linspace(0, TAU, 9)[:-1]:
        disc(m, "steel", (c[0] + np.cos(a) * 0.155, c[1] + np.sin(a) * 0.155, 0.042), 0.005, 0.004, "z", sides=6, edge=0.001)
    m.box("steel", (w - 0.04, 0.26, 0.003), (0, 0.18, 0.03), 0)
    m.box("steel", (0.09, 0.32, 0.003), (w / 2 - 0.08, 1.02, 0.03), 0)
    m.tube("chrome", fillet([(w / 2 - 0.08, 0.9, 0.03), (w / 2 - 0.08, 0.9, 0.075), (w / 2 - 0.08, 1.14, 0.075), (w / 2 - 0.08, 1.14, 0.03)], 0.015), 0.009, 8)


def leaf_office(m, w, h):
    """위 반이 철망 유리인 사무실 문. 유리에 금이 가 테이프를 붙였다."""
    m.box("veneer", (w, 1.0, 0.026), (0, 0.53, 0.017), 0.003)
    for s in (-1, 1):
        m.box("veneer", (0.1, h - 1.0, 0.026), (s * (w / 2 - 0.05), (h + 1.06) / 2, 0.017), 0.003)
    m.box("veneer", (w, 0.1, 0.027), (0, h - 0.02, 0.017), 0.003)
    m.box("frost", (w - 0.18, h - 1.1, 0.004), (0, (h + 0.96) / 2, 0.016), 0)
    m.color(0.2, 0.21, 0.2)
    for x in np.arange(-w / 2 + 0.12, w / 2 - 0.1, 0.04):
        m.box("plain", (0.0012, h - 1.1, 0.001), (x, (h + 0.96) / 2, 0.019), 0)
    for y in np.arange(1.06, h - 0.07, 0.04):
        m.box("plain", (w - 0.18, 0.0012, 0.001), (0, y, 0.019), 0)
    m.color(0.62, 0.5, 0.28)
    for x, y, t, l in ((-0.1, 1.5, 52, 0.42), (0.06, 1.36, -30, 0.3)):
        with m.at((x, y, 0.0205), (0, 0, t)):
            m.box("cloth", (l, 0.028, 0.0008), (0, 0, 0), 0)
    m.color()
    m.box("veneer", (w - 0.24, 0.62, 0.006), (0, 0.5, 0.032), 0.002)
    disc(m, "chrome", (w / 2 - 0.05, 1.0, 0.03), 0.024, 0.05, "z", edge=0.012)
    m.box("steel", (0.045, 0.17, 0.003), (w / 2 - 0.05, 0.98, 0.031), 0.001)


def leaf_circles(m, w, h):
    """크고 작은 동그라미를 이어 붙인 흰 창살문과 뒤의 초록 문."""
    slab(m, "paint_green", w, h)
    z = 0.066
    frame(m, "paint_white", w, h, z, 0.026, (1.0,))
    for y0, y1 in ((0.06, 0.985), (1.015, h)):
        n, c = 3, (y1 - y0) / 3
        for j in range(n):
            y = y0 + c * (j + 0.5)
            for x in (-0.19, 0.19):
                ring(m, "paint_white", x, y, z, c / 2 - 0.004, 0.0065, 24)
                ring(m, "paint_white", x, y, z, c / 4, 0.005, 18)
            ring(m, "paint_white", 0, y, z, 0.045, 0.005, 14)
        for x in (-0.36, 0, 0.36):
            if x:
                m.rod("paint_white", (x, y0, z), (x, y1, z), 0.006, 6)
    m.box("iron", (0.05, 0.15, 0.03), (w / 2 - 0.035, 1.0, 0.078), 0.004)


def leaf_pipes(m, w, h):
    """쇠파이프를 세로로 세운 바깥 문에 우편함을 용접하고, 뒤에 합판을 댄 문."""
    slab(m, "wood", w, h, rgb=(0.7, 0.62, 0.5))
    z = 0.064
    for x in np.linspace(-w / 2 + 0.02, w / 2 - 0.02, 10):
        m.tube("rust" if m.rng.random() < 0.25 else "paint_grey", [(x, 0.04, z), (x, h + 0.02, z)], 0.0125, 9)
    for y in (0.16, 1.24, h - 0.08):
        m.box("paint_grey", (w, 0.035, 0.012), (0, y, z + 0.016), 0.002)
    m.box("paint_red", (0.25, 0.32, 0.045), (-0.16, 0.86, 0.0755), 0.004)
    m.color(*DARK)
    m.box("plain", (0.18, 0.014, 0.002), (-0.16, 0.96, 0.0985), 0)
    m.color()
    m.box("iron", (0.13, 0.05, 0.016), (w / 2 - 0.08, 1.05, 0.08), 0.003)
    padlock(m, w / 2 - 0.08, 0.99, 0.09)


def leaf_folding(m, w, h):
    """아코디언처럼 접히는 비닐 문. 위 레일에서 고리 몇 개가 빠져 한쪽이 처졌다."""
    n = 15
    x = np.linspace(-w / 2 + 0.03, w / 2 - 0.05, 2 * n + 1)
    dip = np.interp(x, [-w / 2, 0.1, 0.3, w / 2], [0, 0, 0.05, 0.02])
    m.color(0.66, 0.58, 0.42)
    z = 0.042 + 0.024 * np.where(np.arange(2 * n + 1) % 2, 1, -1)
    for i in range(2 * n):
        m.grid("plain", [[(x[i], y, z[i]), (x[i + 1], y1, z[i + 1])] for y, y1 in ((0.045, 0.045), (h - 0.03 - dip[i], h - 0.03 - dip[i + 1]))], double=True)
    m.color()
    m.box("steel", (w, 0.035, 0.04), (0, h + 0.01, 0.042), 0.003)
    m.color(0.5, 0.42, 0.28)
    m.box("plain", (0.035, h - 0.08, 0.06), (w / 2 - 0.03, h / 2 + 0.02, 0.042), 0.004)
    m.color()
    m.tube("chrome", fillet([(w / 2 - 0.03, 0.94, 0.072), (w / 2 - 0.03, 0.94, 0.092), (w / 2 - 0.03, 1.06, 0.092), (w / 2 - 0.03, 1.06, 0.072)], 0.008), 0.004, 6)
    cbox(m, (0.62, 0.5, 0.28), (0.012, 0.5, 0.0015), (-0.12, 1.2, 0.068), 0, "cloth")


def ajar_folding(m, w, h):
    """왼쪽으로 밀어 접어 둔 비닐 문."""
    x = np.linspace(-w / 2 + 0.02, -w / 2 + 0.15, 21)
    z = 0.042 + 0.03 * np.where(np.arange(21) % 2, 1, -1)
    m.color(0.66, 0.58, 0.42)
    for i in range(20):
        m.grid("plain", [[(x[i], y, z[i]), (x[i + 1], y, z[i + 1])] for y in (0.045, h - 0.03)], double=True)
    m.color(0.5, 0.42, 0.28)
    m.box("plain", (0.035, h - 0.08, 0.06), (-w / 2 + 0.17, h / 2 + 0.02, 0.042), 0.004)
    m.color()
    m.box("steel", (w, 0.035, 0.04), (0, h + 0.01, 0.042), 0.003)


def ajar_cloth(m, w, h):
    """발을 한쪽으로 몰아 끈으로 묶어 두었다."""
    m.tube("bamboo", [(-w / 2 + 0.005, h - 0.08, 0.05), (w / 2 - 0.005, h - 0.08, 0.05)], 0.012, 8)
    u, v = np.meshgrid(np.linspace(-0.5, 0.5, 41), np.linspace(0, 1, 15))
    wide = np.interp(v, [0, 0.45, 0.55, 0.65, 1], [0.24, 0.13, 0.085, 0.12, 0.15])
    fold = np.sin(u * 40)
    m.color(0.13, 0.17, 0.23)
    m.grid("cloth", np.dstack([-w / 2 + 0.01 + (u + 0.5) * wide, h - 0.075 - v * 1.15, 0.05 + 0.016 * fold]), thick=0.0015, shade=0.75 + 0.25 * fold)
    m.color(0.5, 0.44, 0.32)
    m.box("cloth", (0.1, 0.025, 0.045), (-w / 2 + 0.05, h - 0.075 - 0.55 * 1.15, 0.05), 0.006)
    m.color()


def leaf_cloth(m, w, h):
    """문간에 반만 내린 무명 발과 열린 듯 어두운 안쪽, 무릎 높이의 막음 널."""
    m.color(0.05, 0.045, 0.04)
    m.box("plain", (w, h, 0.004), (0, h / 2 + 0.03, 0.006), 0)
    m.color()
    m.box("wood", (w, 0.42, 0.024), (0, 0.24, 0.024), 0.003)
    for x in (-0.25, 0.25):
        m.box("wood", (0.06, 0.4, 0.014), (x, 0.24, 0.042), 0.002)
    m.tube("bamboo", [(-w / 2 + 0.005, h - 0.08, 0.05), (w / 2 - 0.005, h - 0.08, 0.05)], 0.012, 8)
    for s, long in ((-1, 1.18), (1, 1.12)):
        u, v = np.meshgrid(np.linspace(-0.5, 0.5, 29), np.linspace(0, 1, 9))
        k = m.rng.uniform(0, 6)
        m.color(0.13, 0.17, 0.23)
        fold = np.sin(u * 21 + k)
        m.grid("cloth", np.dstack([s * (w / 4 - 0.004) + u * (w / 2 - 0.02) * (1 + 0.03 * v), h - 0.075 - v * long, 0.052 + 0.014 * fold * (0.4 + 0.6 * v)]), thick=0.0015, shade=0.78 + 0.22 * fold)
        m.color(0.8, 0.77, 0.68)
        disc(m, "cloth", (s * w / 4, 1.32, 0.07), 0.07, 0.001, "z", (0.8, 0.77, 0.68), 24, 0)
    m.color()


def leaf_sheet(m, w, h):
    """각목 틀에 골함석을 못 박은 문. Z자 버팀목이 앞으로 나와 있다."""
    x = np.linspace(-w / 2, w / 2, 97)
    m.grid("zinc", [[(a, y, 0.02 + 0.007 * np.sin(a * TAU / 0.076)) for a in x] for y in (0.04, 1.0, h + 0.02)], double=True)
    m.color(0.9, 0.55, 0.4)
    m.grid("rust", [[(a, y, 0.0215 + 0.007 * np.sin(a * TAU / 0.076)) for a in x[52:88]] for y in (0.04, 0.45)], double=False)
    m.color()
    for y in (0.24, 1.0, 1.78):
        m.box("wood", (w - 0.02, 0.085, 0.022), (0, y, 0.044), 0.003)
    for y0, y1 in ((0.28, 0.96), (1.04, 1.74)):
        a, b = V(-w / 2 + 0.06, y0, 0.044), V(w / 2 - 0.06, y1, 0.044)
        with m.at((a + b) / 2, (0, 0, np.degrees(np.arctan2(b[1] - a[1], b[0] - a[0])))):
            m.box("wood", (np.linalg.norm(b - a), 0.075, 0.02), (0, 0, 0), 0.003)
    wire(m, [V(w / 2 - 0.06, 1.12, 0.05), V(w / 2 - 0.02, 1.08, 0.075), V(w / 2 + 0.01, 1.12, 0.06), V(w / 2 - 0.06, 1.16, 0.05)], 0.003, "steel", 0.4)


def leaf_bolted(m, w, h):
    """두꺼운 쇠판 문. 둘레에 볼트를 박고 눈구멍 덮개와 빗장 셋을 달았다."""
    slab(m, "iron", w, h, 0.02, 0.03)
    for s in (-1, 1):
        m.box("iron", (0.07, h, 0.01), (s * (w / 2 - 0.035), h / 2 + 0.03, 0.04), 0.002)
        for y in np.linspace(0.12, h - 0.06, 12):
            disc(m, "steel", (s * (w / 2 - 0.035), y, 0.045), 0.011, 0.008, "z", sides=8, edge=0.003)
    for y in (0.07, h - 0.01):
        m.box("iron", (w - 0.14, 0.07, 0.01), (0, y, 0.04), 0.002)
    m.box("rust", (0.24, 0.1, 0.008), (0, 1.55, 0.04), 0.002)
    m.color(*DARK)
    m.box("plain", (0.1, 0.045, 0.002), (-0.05, 1.55, 0.045), 0)
    m.color()
    m.box("steel", (0.12, 0.075, 0.005), (0.05, 1.55, 0.048), 0.001)
    for y in (0.55, 1.02, 1.36):
        m.tube("steel", [(0.05, y, 0.055), (w / 2, y, 0.055)], 0.012, 9)
        for x in (0.12, 0.29):
            m.box("iron", (0.03, 0.05, 0.035), (x, y, 0.052), 0.004)
        m.tube("steel", [(0.2, y, 0.055), (0.2, y - 0.03, 0.09)], 0.007, 6)


def leaf_news(m, w, h):
    """틈을 막느라 신문지와 달력 종이를 겹쳐 바른 널문. 귀퉁이가 뜯겨 말렸다."""
    for i in range(5):
        m.box("wood", (w / 5 - 0.008, h, 0.02), (-w / 2 + w * (i + 0.5) / 5, h / 2 + 0.03, 0.014), 0.002)
    k = 0
    for y in np.arange(0.3, h - 0.1, 0.36):
        for x in (-0.24, 0.02, 0.26):
            k += 1
            if m.rng.random() < 0.14:
                continue
            q = m.rng.uniform(0.75, 1.0)
            t, u = m.rng.uniform(0.24, 0.3), m.rng.uniform(0.34, 0.4)
            with m.at((np.clip(x + m.rng.uniform(-0.02, 0.02), -w / 2 + t / 2 + 0.01, w / 2 - t / 2 - 0.01), y, 0.0255 + 0.0006 * (k % 4)), (0, 0, m.rng.uniform(-3, 3))):
                m.color(0.62 * q, 0.58 * q, 0.46 * q)
                m.box("cloth", (t, u, 0.0005), (0, 0, 0), 0)
                m.color(0.16, 0.155, 0.14)
                m.box("plain", (t * 0.8, 0.024, 0.0004), (0, u * 0.4, 0.0005), 0)
                for c in range(4):
                    for r in range(9):
                        if r < 4 and c in (1, 2):
                            continue
                        m.box("plain", (t * 0.18, 0.005, 0.0004), (t * (c - 1.5) * 0.22, u * 0.3 - r * 0.026, 0.0005), 0)
                m.box("plain", (t * 0.4, 0.09, 0.0004), (0, u * 0.18, 0.0005), 0)
                m.color()
    m.box("wood", (w, 0.08, 0.018), (0, 0.13, 0.034), 0.003)
    m.box("wood", (w, 0.08, 0.018), (0, h - 0.07, 0.034), 0.003)
    m.tube("rust", fillet([(w / 2 - 0.07, 0.94, 0.03), (w / 2 - 0.07, 0.94, 0.07), (w / 2 - 0.07, 1.1, 0.07), (w / 2 - 0.07, 1.1, 0.03)], 0.012), 0.006, 6)


def leaf_transom(m, w, h):
    """낮은 문 위에 살을 친 빛창을 둔 문. 빛창 한쪽에 작은 환풍기가 돈다."""
    top = 1.62
    m.box("paint_teal", (w, top - 0.03, 0.024), (0, top / 2 + 0.015, 0.016), 0.002)
    for y in (0.34, 0.86, 1.36):
        m.box("paint_teal", (w - 0.18, 0.4, 0.012), (0, y, 0.031), 0.007)
    m.box("wood_paint", (w, 0.06, 0.05), (0, top + 0.025, 0.028), 0.004)
    m.color(*DARK)
    m.box("plain", (w, h - top, 0.002), (0, (h + top) / 2 + 0.03, 0.006), 0)
    m.color()
    pane(m, "frost", 0.4, h - top - 0.05, -0.19, (h + top) / 2 + 0.04, 0.012)
    bars(m, "iron", -w / 2 + 0.05, 0.0, top + 0.05, h + 0.02, 0.03, 6, 0.005)
    c = (0.21, (h + top) / 2 + 0.04)
    ring(m, "paint_grey", *c, 0.03, 0.145, 0.012, 28)
    for k in range(4):
        with m.at((*c, 0.022), (0, 0, 90 * k + 20)):
            with m.at((0.07, 0, 0), (28, 0, 0)):
                m.box("steel", (0.11, 0.06, 0.002), (0, 0, 0), 0)
    disc(m, "iron", (*c, 0.018), 0.026, 0.018, "z")
    for a in (0.5, 2.07, 3.64, 5.2):
        m.tube("iron", [(c[0], c[1], 0.044), (c[0] + np.cos(a) * 0.145, c[1] + np.sin(a) * 0.145, 0.04)], 0.004, 5)
    disc(m, "chrome", (w / 2 - 0.06, 0.95, 0.028), 0.024, 0.045, "z", BRASS, edge=0.012)


def leaf_rail(m, w, h):
    """위쪽 쇠 레일에 바퀴로 매달아 옆으로 미는 널문."""
    m.box("iron", (w + 0.04, 0.045, 0.014), (0, h - 0.02, 0.075), 0.002)
    for x in (-0.27, 0.27):
        disc(m, "steel", (x, h + 0.012, 0.062), 0.036, 0.02, "z", sides=20)
        m.box("iron", (0.045, 0.34, 0.008), (x, h - 0.16, 0.09), 0.002)
        for y in (h - 0.18, h - 0.28):
            disc(m, "steel", (x, y, 0.092), 0.01, 0.006, "z", sides=6, edge=0.002)
    for i in range(7):
        m.color(*(V(0.8, 0.85, 0.82) * m.rng.uniform(0.7, 1)))
        m.box("wood_paint", (w / 7 - 0.005, h - 0.1, 0.022), (-w / 2 + w * (i + 0.5) / 7, (h - 0.1) / 2 + 0.035, 0.045), 0.003)
    m.color()
    for y in (0.3, 1.5):
        m.box("wood_paint", (w - 0.02, 0.1, 0.018), (0, y, 0.065), 0.003)
    m.tube("iron", fillet([(w / 2 - 0.08, 0.8, 0.055), (w / 2 - 0.08, 0.8, 0.09), (w / 2 - 0.08, 1.1, 0.09), (w / 2 - 0.08, 1.1, 0.055)], 0.015), 0.009, 7)


def leaf_sunray(m, w, h):
    """아래 귀퉁이에서 햇살이 퍼지는 노란 창살문과 뒤의 크림색 문."""
    slab(m, "paint_cream", w, h)
    z, mat = 0.064, "plain"
    m.color(0.5, 0.36, 0.1)
    frame(m, mat, w, h, z, 0.024, (1.04,))
    m.color(0.5, 0.36, 0.1)
    for y0, y1, side in ((0.05, 1.03, -1), (1.05, h + 0.01, 1)):
        o = V(side * (w / 2 - 0.02), y0)
        for a in np.linspace(0.06, np.pi / 2 - 0.06, 9):
            d = V(-side * np.cos(a), np.sin(a))
            far = min((w - 0.04) / max(abs(d[0]), 1e-6), (y1 - y0) / max(d[1], 1e-6))
            m.rod(mat, (*(o + d * 0.14), z), (*(o + d * far), z), 0.0055, 6)
        m.tube(mat, [(o[0] - side * np.cos(a) * 0.14, o[1] + np.sin(a) * 0.14, z) for a in np.linspace(0, np.pi / 2, 9)], 0.007, 6)
        m.tube(mat, [(o[0] - side * np.cos(a) * 0.46, o[1] + np.sin(a) * 0.46, z) for a in np.linspace(0, np.pi / 2, 15)], 0.0055, 6)
    m.color()
    m.box("iron", (0.045, 0.13, 0.03), (w / 2 - 0.035, 0.98, 0.077), 0.004)


def leaf_slats(m, w, h):
    """유리 살을 비스듬히 끼운 위쪽과 꽃무늬 벽지를 바른 아래쪽 문."""
    m.box("paint_white", (w, 1.12, 0.024), (0, 0.59, 0.016), 0.002)
    m.box("floral", (w - 0.12, 0.92, 0.002), (0, 0.58, 0.029), 0)
    for s in (-1, 1):
        m.box("paint_white", (0.07, h - 1.1, 0.034), (s * (w / 2 - 0.035), (h + 1.16) / 2, 0.021), 0.002)
        m.box("steel", (0.012, h - 1.24, 0.03), (s * (w / 2 - 0.076), (h + 1.16) / 2, 0.04), 0)
    m.box("paint_white", (w, 0.07, 0.034), (0, h - 0.005, 0.021), 0.002)
    m.color(*DARK)
    m.box("plain", (w - 0.12, h - 1.16, 0.002), (0, (h + 1.16) / 2, 0.006), 0)
    m.color()
    n = 8
    for k in range(n):
        y = 1.21 + (h - 1.3) * k / (n - 1)
        if k == 4:
            continue  # 한 장이 빠졌다
        with m.at((0, y, 0.036), (38, 0, 0)):
            m.box("frost", (w - 0.17, 0.1, 0.005), (0, 0, 0), 0)
    m.tube("chrome", fillet([(-w / 2 + 0.06, 0.98, 0.028), (-w / 2 + 0.06, 0.98, 0.07), (-w / 2 + 0.16, 0.98, 0.07)], 0.012), 0.008, 7)


def ajar_double(m, w, h):
    swung(m, w, lambda m, s: double_half(m, w, h, s))


def ajar_rail(m, w, h):
    """문짝을 왼쪽 벽 앞으로 밀어 두어 문간에는 레일과 문짝 끝만 보인다."""
    m.box("iron", (w + 0.04, 0.045, 0.014), (0, h - 0.02, 0.075), 0.002)
    m.color(0.68, 0.72, 0.7)
    m.box("wood_paint", (0.075, h - 0.1, 0.022), (-w / 2 + 0.04, (h - 0.1) / 2 + 0.035, 0.045), 0.003)
    m.color()
    m.tube("iron", fillet([(-w / 2 + 0.04, 0.8, 0.055), (-w / 2 + 0.04, 0.8, 0.09), (-w / 2 + 0.04, 1.1, 0.09), (-w / 2 + 0.04, 1.1, 0.055)], 0.015), 0.009, 7)


AJAR = {"poles": ajar_poles, "double": ajar_double, "folding": ajar_folding, "cloth": ajar_cloth, "rail": ajar_rail}

for name, note, surround, leaf in (
        ("poles", "굵은 나무 봉을 가로로 끼운 옛 광둥식 미는 살문과 뒤의 두 짝 나무 문", "rosewood", leaf_poles),
        ("double", "널 석 장씩 짠 좁은 두 짝 나무 문. 쇠고리와 나무 빗장", "rosewood", leaf_double),
        ("half", "위아래로 나뉜 문. 아래는 양철을 덧댄 널, 위는 꽃무늬 천을 친 유리창", "wood_paint", leaf_half),
        ("panels", "돋을판 넷을 짠 크림색 문. 놋쇠 손잡이와 우편 구멍", "paint_cream", leaf_panels),
        ("broken", "속 빈 합판 문. 아래가 뚫리고 위에 널쪽을 덧댔다", "wood", leaf_broken),
        ("expanded", "위에 늘인 철망, 아래에 발판 쇠판을 댄 회색 철문", "paint_grey", leaf_expanded),
        ("porthole", "둥근 유리창을 낸 푸른 문. 밀판과 발판을 댔다", "paint_blue", leaf_porthole),
        ("office", "위 반이 철망 유리인 사무실 문. 금 간 유리에 테이프를 붙였다", "veneer", leaf_office),
        ("circles", "동그라미를 이어 붙인 흰 창살문과 뒤의 초록 문", "paint_white", leaf_circles),
        ("pipes", "쇠파이프를 세로로 세운 바깥 문에 붉은 우편함을 단 것", "paint_grey", leaf_pipes),
        ("folding", "아코디언처럼 접히는 비닐 문. 한쪽이 레일에서 빠져 처졌다", "paint_white", leaf_folding),
        ("cloth", "문간에 반만 내린 쪽빛 무명 발과 무릎 높이의 막음 널", "wood", leaf_cloth),
        ("sheet", "각목 틀에 골함석을 못 박고 Z자로 버틴 문", "wood", leaf_sheet),
        ("bolted", "둘레에 볼트를 박은 두꺼운 쇠판 문. 눈구멍 덮개와 빗장 셋", "iron", leaf_bolted),
        ("news", "틈을 막느라 신문지를 겹쳐 바른 널문", "wood", leaf_news),
        ("transom", "낮은 문 위에 살 친 빛창과 작은 환풍기를 둔 문", "wood_paint", leaf_transom),
        ("rail", "위쪽 쇠 레일에 바퀴로 매달아 미는 널문", "wood_paint", leaf_rail),
        ("sunray", "햇살처럼 퍼지는 노란 창살문과 뒤의 크림색 문", "paint_cream", leaf_sunray),
        ("slats", "위에 유리 살을 비스듬히 끼우고 아래에 꽃무늬 벽지를 바른 문", "paint_white", leaf_slats)):
    entry(name, note, "추정", surround, leaf, ajar=AJAR.get(name))
