"""흔적을 벽에 붙일 자리. python3 tools/surface/place.py  →  game/data/marks.z, marks.json

구운 배치(game/data/alley*.json, interior.json)와 벽면(alley*.bin, inside.z)을 읽어 자리를 정하므로 골목과 실내를 구운 뒤에 돌린다.
- 물건에서 나온 자국: 에어컨·창·철창·배관 아래의 녹물과 물때, 환풍기 기름때, 화덕과 제단 위 그을음, 스위치 둘레 손때
- 문 둘레: 붉은 종이, 겹쳐 붙은 알림, 뗀 자국. 문짝의 딱지와 낙서
- 벽 자체: 아래와 위의 띠, 모서리의 때와 깨진 자리, 덧바른 시멘트, 떨어진 미장, 벽에 쓴 글
모든 자국은 같은 평면의 벽면으로 오려 내어 벽 밖으로 나가지 않는다. 자리마다의 난수는 좌표에서 만들어, 다른 곳이 바뀌어도 그대로다.
빈도와 자리는 추정이다. 근거는 docs/surfaces.md의 "덧붙인 흔적"에 있다.
"""
import collections
import glob
import json
import math
import zlib
from functools import lru_cache
from multiprocessing import Pool

import numpy as np

from decals import CELLS, PAPERS, PX, STAINS, TRIMS

DATA, PROPS = "game/data/", "game/props/"
SHEETS = {"stains": (0, STAINS), "trims": (1, TRIMS), "papers": (2, PAPERS)}
LIFT = {"papers": 0.0025, "stains": 0.0045, "trims": 0.0035}  # 벽에서 띄우는 거리(m)
BLOCK = (6.0, 2.5)  # 골목에서 메시 하나의 크기: 얼룩, 종이. 종이는 빛을 받으므로 등이 여덟 개를 넘지 않게 작게 나눈다
DOORS = ("home_door", "gate_", "shutter", "door_", "home_open")
COOL = ("ac_",)
GLASS = ("win_", "cage_", "window_steel", "balcony_")
PAPERY = ("sign", "plate_", "picture", "clock_calendar", "chart_", "blackboard")


def dice(*key):
    return np.random.default_rng(zlib.crc32(repr(key).encode()))


@lru_cache(None)
def model(name):
    """소품의 경계 상자와 삼각형"""
    g = json.load(open(f"{PROPS}{name}.gltf"))
    raw = open(PROPS + g["buffers"][0]["uri"], "rb").read()
    out = []
    for mesh in g["meshes"]:
        for p in mesh["primitives"]:
            def read(k, kind, width):
                a = g["accessors"][k]
                v = g["bufferViews"][a["bufferView"]]
                start = v.get("byteOffset", 0) + a.get("byteOffset", 0)
                return np.frombuffer(raw, kind, a["count"] * width, start).reshape(-1, width)
            points = read(p["attributes"]["POSITION"], "<f4", 3)
            kind = {5121: "u1", 5123: "<u2", 5125: "<u4"}[g["accessors"][p["indices"]]["componentType"]]
            out.append(points[read(p["indices"], kind, 1)[:, 0]].reshape(-1, 3, 3))
    tris = np.concatenate(out)
    return tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0), tris


@lru_cache(None)
def front(name):
    """문짝을 정면에서 본 깊이(2cm 칸)와 왼쪽 아래 자리"""
    low, high, tris = model(name)
    nx, ny = (np.ceil((high - low)[:2] / 0.02).astype(int) + 1)
    deep = np.full((ny, nx), -1.0)
    for t in tris:
        a, b, c = t
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-7:
            continue
        i0, j0 = np.maximum(((t[:, :2].min(0) - low[:2]) / 0.02).astype(int), 0)
        i1, j1 = ((t[:, :2].max(0) - low[:2]) / 0.02).astype(int) + 1
        x, y = np.meshgrid(low[0] + np.arange(i0, min(i1, nx - 1) + 1) * 0.02, low[1] + np.arange(j0, min(j1, ny - 1) + 1) * 0.02)
        u = ((b[0] - x) * (c[1] - y) - (b[1] - y) * (c[0] - x)) / area
        v = ((c[0] - x) * (a[1] - y) - (c[1] - y) * (a[0] - x)) / area
        ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        z = np.where(ok, u * a[2] + v * b[2] + (1 - u - v) * c[2], -1)
        spot = np.s_[j0 : j0 + z.shape[0], i0 : i0 + z.shape[1]]
        deep[spot] = np.maximum(deep[spot], z)
    return deep, low


def clip(poly, cutter):
    """볼록한 poly를 볼록한 cutter(시계 반대 방향)로 오린다. 점은 (s, y, u, v)."""
    for k in range(len(cutter)):
        ax, ay = cutter[k - 1][:2]
        bx, by = cutter[k][:2]
        ex, ey = bx - ax, by - ay
        side = [ex * (p[1] - ay) - ey * (p[0] - ax) for p in poly]
        if min(side) >= -1e-9:
            continue
        out = []
        for i in range(len(poly)):
            p, q, sp, sq = poly[i - 1], poly[i], side[i - 1], side[i]
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append(tuple(a + (b - a) * t for a, b in zip(p, q)))
            if sq >= 0:
                out.append(q)
        poly = out
        if len(poly) < 3:
            return []
    return poly


def inside(poly, s, y):
    return all((poly[k][0] - poly[k - 1][0]) * (y - poly[k - 1][1]) - (poly[k][1] - poly[k - 1][1]) * (s - poly[k - 1][0]) >= -1e-6 for k in range(len(poly)))


class Walls:
    """한 구역(골목 구역이나 방 하나)의 세로 벽면. 평면마다 (s, y) 좌표의 볼록한 조각으로 갖는다. s는 벽을 마주 보고 왼쪽에서 오른쪽."""

    def __init__(self, layer, indoor, name=""):
        self.layer, self.indoor, self.name = layer, indoor, name
        self.planes = collections.defaultdict(list)  # 조각: (점들, d, s 범위, y 범위)
        self.items = collections.defaultdict(list)  # 물건이 가린 네모
        self.out = []

    @staticmethod
    def key(turn, d):
        return round(turn / 2.0) % 180, round(d / 0.04)

    def add(self, turn, d, points):
        area = sum(points[k - 1][0] * points[k][1] - points[k][0] * points[k - 1][1] for k in range(len(points)))
        if abs(area) < 1e-4:
            return
        if area < 0:
            points = points[::-1]
        s, y = [p[0] for p in points], [p[1] for p in points]
        self.planes[self.key(turn, d)].append((points, turn, d, min(s), max(s), min(y), max(y)))

    def merge(self):
        """한 변을 나눠 갖는 삼각형 둘을 볼록한 네모로 잇는다. 오려 낸 조각이 반으로 준다."""
        for key, faces in self.planes.items():
            table, gone, fresh = {}, set(), []
            for i, f in enumerate(faces):
                if len(f[0]) != 3:
                    continue
                corner = [(round(a, 2), round(b, 2)) for a, b in f[0]]
                for k in range(3):
                    j, m = table.get((corner[k], corner[k - 1]), (None, 0))
                    if j is None or j in gone or i in gone:
                        table[corner[k - 1], corner[k]] = (i, k)
                        continue
                    a, b = f[0], faces[j][0]
                    quad = [a[k], a[(k + 1) % 3], a[k - 1], b[(m + 1) % 3]]
                    turns = [(q[0] - p[0]) * (o[1] - q[1]) - (q[1] - p[1]) * (o[0] - q[0]) for p, q, o in zip(quad, quad[1:] + quad[:1], quad[2:] + quad[:2])]
                    if min(turns) >= -1e-6:
                        gone |= {i, j}
                        x, y = [p[0] for p in quad], [p[1] for p in quad]
                        fresh.append((quad, f[1], f[2], min(x), max(x), min(y), max(y)))
            self.planes[key] = [f for i, f in enumerate(faces) if i not in gone] + fresh

    def near(self, table, turn, d):
        a, b = self.key(turn, d)
        for i in (a - 1, a, a + 1):
            for j in (b - 1, b, b + 1):
                yield from table.get((i % 180, j), ())

    def faces(self, turn, d, s0, s1, y0, y1):
        """네모와 겹치는 조각을 (점들, 방향, d, 밀림)으로 낸다. 방향이 조금만 달라도 원점에서 먼 벽은 (s, d)가 크게 달라지므로, 조각의 가운데를 turn에서 다시 재어 같은 자리인지 본다. 점들은 turn에서 본 s이고, 밀림을 더하면 조각의 s가 된다."""
        for f in self.near(self.planes, turn, d):
            if abs((f[1] - turn + 180) % 360 - 180) >= 1.2 or f[5] >= y1 or f[6] <= y0:
                continue
            middle = (f[3] + f[4]) / 2
            s, e = frame(turn, *place(f[1], middle, f[2]))
            slip = middle - s
            if abs(e - d) < 0.05 and f[3] - slip < s1 and f[4] - slip > s0:
                yield [(p[0] - slip, p[1]) for p in f[0]], f[1], f[2], slip

    def busy(self, turn, d, s0, s1, y0, y1):
        for t, e, a, b, c, h, _ in self.near(self.items, turn, d):
            if abs((t - turn + 180) % 360 - 180) < 3 and abs(e - d) < 0.08 and a < s1 and b > s0 and c < y1 and h > y0:
                return True
        return False

    def covered(self, turn, d, s0, s1, y0, y1):
        """네모가 벽 안에 온전히 들어가는지. 다섯 점으로 본다."""
        spots = [(s0, y0), (s1, y0), (s0, y1), (s1, y1), ((s0 + s1) / 2, (y0 + y1) / 2)]
        found = list(self.faces(turn, d, s0, s1, y0, y1))
        return all(any(inside(f[0], *p) for f in found) for p in spots)

    def put(self, turn, d, cell, corners, strength=1.0, flip=False, span=None, corner=None):
        """corners는 왼쪽 아래, 오른쪽 아래, 오른쪽 위, 왼쪽 위의 (s, y). span을 주면 띠의 가로 무늬를 (처음, 끝) 비율로 되풀이한다. corner는 모서리의 s. 띄운 만큼 벌어진 틈을 메운다."""
        sheet = next(k for k in CELLS if cell in CELLS[k])
        x, y, w, h = CELLS[sheet][cell]
        number, (sw, sh) = SHEETS[sheet]
        u0, u1 = span or ((x + 1) / sw, (x + w - 1) / sw)
        v0, v1 = (y + 1.5) / sh, (y + h - 1.5) / sh
        if flip:
            u0, u1 = u1, u0
        poly = [(*c, u, v) for c, u, v in zip(corners, (u0, u1, u1, u0), (v1, v1, v0, v0))]
        s, t = [c[0] for c in corners], [c[1] for c in corners]
        done = []
        for f in self.faces(turn, d, min(s), max(s), min(t), max(t)):
            piece = clip(poly, f[0])
            if len(piece) < 3:
                continue
            ms, my = sum(p[0] for p in piece) / len(piece), sum(p[1] for p in piece) / len(piece)
            if any(inside(q, ms, my) for q in done):  # 두 건물의 벽이 겹친 곳에 두 번 칠하지 않는다
                continue
            done.append(piece)
            if corner is not None:
                step = LIFT[sheet] if corner > ms else -LIFT[sheet]
                piece = [(p[0] + step if abs(p[0] - corner) < 0.004 else p[0], *p[1:]) for p in piece]
            self.out.append((number, f[1], f[2] + LIFT[sheet], [(p[0] + f[3], *p[1:]) for p in piece], strength))
        return bool(done)

    def loose(self, turn, d, cell, corners, strength=1.0):
        """벽이 아니라 문짝에 붙인다."""
        x, y, w, h = CELLS["papers"][cell]
        number, (sw, sh) = SHEETS["papers"]
        self.out.append((number, turn, d, [(*c, u / sw, v / sh) for c, u, v in zip(corners, (x + 1, x + w - 1, x + w - 1, x + 1), (y + h - 1, y + h - 1, y + 1, y + 1))], strength))


def box(s, y, w, h, tilt=0.0):
    """가운데가 (s, y)인 네모의 네 귀퉁이. tilt는 도."""
    c, n = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    return [(s + a * w * c - b * h * n, y + a * w * n + b * h * c) for a, b in ((-0.5, -0.5), (0.5, -0.5), (0.5, 0.5), (-0.5, 0.5))]


def frame(turn, x, z):
    """벽을 보는 방향(도)과 자리에서 (s, d)"""
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return x * c - z * n, x * n + z * c


def place(turn, s, d):
    """frame의 반대. (s, d)에서 자리"""
    c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return s * c + d * n, d * c - s * n


def size(cell):
    _, _, w, h = CELLS["papers"][cell]
    return w / PX, h / PX


def paper(walls, turn, d, r, cell, s, y, tilt=2.0, scale=1.0, strength=1.0, over=False):
    """종이 한 장. 물건에 가리거나 벽 밖으로 나가면 붙이지 않는다."""
    w, h = (v * scale for v in size(cell))
    if not over and walls.busy(turn, d, s - w / 2, s + w / 2, y - h / 2, y + h / 2):
        return False
    if not walls.covered(turn, d, s - w / 2, s + w / 2, y - h / 2, y + h / 2):
        return False
    return walls.put(turn, d, cell, box(s, y, w, h, float(r.normal(0, tilt))), strength)


def pick(r, name, count):
    return f"{name}_{int(r.integers(count))}"


def run(walls, turn, d, r, kind, s, top, w, h, strength):
    walls.put(turn, d, pick(r, kind, 8), [(s - w / 2, top - h), (s + w / 2, top - h), (s + w / 2, top), (s - w / 2, top)], strength, r.random() < 0.5)


def cluster(walls, turn, d, r, s, y, count):
    """겹쳐 붙은 전단지. 뗀 자국 위에 새것을 붙인다(fl_bc1fcfc1 문 옆)."""
    if r.random() < 0.7:
        paper(walls, turn, d, r, pick(r, "scraps", 8), s, y, 1.5, float(r.uniform(0.8, 1.3)))
    for _ in range(count):
        paper(walls, turn, d, r, pick(r, "leaflet", 14), s + float(r.normal(0, 0.13)), y + float(r.normal(0, 0.15)), 3.0, float(r.uniform(0.62, 1.0)))


def from_prop(walls, name, at, yaw):
    low, high, _ = model(name)
    turn = yaw % 360
    s, d = frame(turn, at[0], at[2])
    y = at[1]
    r = dice(name, round(at[0], 2), round(at[1], 2), round(at[2], 2))
    chance = lambda p: r.random() < p
    wide, bottom = float(high[0] - low[0]), y + float(low[1])
    some = lambda a, b: float(r.uniform(a, b))
    outdoor = not walls.indoor
    if name.startswith(COOL):
        if chance(0.8):
            run(walls, turn, d, r, "wet", s + some(-0.15, 0.15), bottom + 0.05, some(0.35, 0.7), some(0.8, 2.3), some(0.45, 0.95))
        for side in (-1, 1):
            if chance(0.5):
                run(walls, turn, d, r, "rust", s + side * wide * 0.42, bottom + 0.08, some(0.16, 0.36), some(0.4, 1.3), some(0.5, 1.0))
    elif name.startswith(GLASS):
        for side in (-1, 1):
            if chance(0.55):
                run(walls, turn, d, r, "wet", s + side * wide * some(0.38, 0.49), bottom + 0.04, some(0.18, 0.40), some(0.5, 1.6), some(0.35, 0.85))
            if chance(0.45):
                run(walls, turn, d, r, "rust", s + side * wide * some(0.2, 0.47), bottom + 0.05, some(0.14, 0.34), some(0.3, 1.1), some(0.4, 1.0))
    elif name.startswith("pipe_") or name == "cable_riser":
        if chance(0.35):
            run(walls, turn, d, r, "wet", s + some(-0.12, 0.12), y + some(0.8, 2.6), some(0.3, 0.6), some(0.8, 2.0), some(0.35, 0.8))
        if name != "cable_riser" and chance(0.35):
            run(walls, turn, d, r, "rust", s + some(-0.1, 0.1), y + some(0.3, 2.5), some(0.2, 0.4), some(0.4, 1.0), some(0.5, 1.0))
        if name == "pipe_elbow" and chance(0.5):
            walls.put(turn, d, pick(r, "bloom", 4), box(s, y - 0.1, some(0.5, 0.9), some(0.5, 0.9)), some(0.5, 0.9))
    elif name.startswith("awning"):
        for side in (-1, 1):
            if chance(0.5):
                run(walls, turn, d, r, "rust", s + side * wide * 0.46, bottom + 0.35, some(0.16, 0.3), some(0.5, 1.2), some(0.4, 0.9))
    elif name in ("fan_exhaust", "roast_oven", "oven_brick", "oven_deck", "pots_burner"):
        walls.put(turn, d, pick(r, "grease", 2), box(s, y + (0.0 if name == "fan_exhaust" else 1.3), some(0.9, 1.4), some(1.0, 1.6)), some(0.6, 1.0))
    elif name in ("kitchen_stand", "kitchen_counter", "kitchen_slab", "altar_floor", "altar_home", "boiler"):
        base = {"altar_floor": 1.0, "altar_home": 0.1, "boiler": 1.3}.get(name, 0.8)
        w, h = some(0.7, 1.2), some(0.8, 1.3)
        if chance(0.8):
            walls.put(turn, d, pick(r, "soot", 2), box(s + some(-0.15, 0.15), y + base + h / 2, w, h), some(0.35, 0.85))
        if name.startswith("kitchen") and chance(0.6):
            walls.put(turn, d, pick(r, "grease", 2), box(s + some(-0.2, 0.2), y + 1.15, some(0.7, 1.1), some(0.6, 1.0)), some(0.25, 0.65))
    elif name in ("switchboard", "switch_boxes", "mailboxes", "pipe_meters", "medicine_cabinet"):
        walls.put(turn, d, pick(r, "hand", 4), box(s, y + float(high[1]) * 0.4, wide + some(0.3, 0.6), float(high[1]) + some(0.2, 0.5)), some(0.4, 0.8))
        if chance(0.5):
            paper(walls, turn, d, r, pick(r, "sticker", 8), s + (1 if chance(0.5) else -1) * (wide / 2 + 0.12), y + some(0.1, 0.6), 4)
        if outdoor and chance(0.4):
            run(walls, turn, d, r, "rust", s + some(-0.3, 0.3) * wide, bottom + 0.03, some(0.15, 0.3), some(0.3, 0.8), some(0.5, 0.9))
    elif name in ("basin_mirror", "washer_tub", "toilet_tank", "toilet_squat", "heater_gas", "wash_tub", "bathtub"):
        if chance(0.6):
            walls.put(turn, d, pick(r, "bloom", 4), box(s + some(-0.2, 0.2), y + some(0.3, 0.9), some(0.7, 1.2), some(0.7, 1.1)), some(0.4, 0.9))
    elif name.startswith(DOORS):
        door(walls, name, turn, s, d, y, r)


def door(walls, name, turn, s, d, y, r):
    low, high, _ = model(name)
    chance = lambda p: r.random() < p
    half = {-1: -float(low[0]), 1: float(high[0])}
    top = y + float(high[1])
    home = name.startswith("home_")
    own = name in ("home_door_paper", "home_open_paper")
    if name == "home_door_paper":  # 소품에 이미 붙은 무늬 없는 붉은 종이에 글을 얹는다
        walls.loose(turn, d + 0.0485, pick(r, "lucky", 3), box(s, y + 1.52, 0.37, 0.37))
        pair = 2 * int(r.integers(2))
        for side in (-1, 1):
            walls.loose(turn, d + 0.0745, f"verse_{pair + (side < 0)}", box(s + side * 0.43, y + 1.3, 0.055, 1.05))
    if not own and chance(0.34 if home else 0.2):  # 양옆의 붉은 종이와 문 위의 가로 종이
        base = y + float(r.uniform(1.05, 1.4))
        scale = float(r.uniform(0.8, 1.0))
        first = int(r.integers(8))
        for side in (-1, 1):
            if chance(0.88):
                paper(walls, turn, d, r, f"couplet_{(first + (side > 0) * int(r.integers(1, 4))) % 8}", s + side * (half[side] + 0.14), base, 0.7, scale)
        if chance(0.6):
            paper(walls, turn, d, r, pick(r, "lintel", 4), s, top + 0.10, 0.8, scale * 0.95)
    if chance(0.5):
        side = 1 if chance(0.6) else -1
        cluster(walls, turn, d, r, s + side * (half[side] + float(r.uniform(0.24, 0.42))), y + float(r.uniform(1.25, 1.75)), int(r.integers(1, 5 if not walls.indoor else 3)))
    if chance(0.7):
        side = 1 if chance(0.5) else -1
        walls.put(turn, d, pick(r, "hand", 4), box(s + side * (half[side] + 0.08), y + 1.1, 0.5, float(r.uniform(0.6, 1.0))), float(r.uniform(0.35, 0.8)))
    if name.startswith("home_open"):
        return
    deep, corner = front(name)
    names = []  # 문짝에 붙은 것. 흰 낙서와 종이는 GW17592 왼쪽 쇠문
    if not own and chance(0.35):
        names.append((pick(r, "lucky", 4), 1.45, 0.8))
    if chance(0.45):
        names += [(pick(r, "sticker", 8), 1.3, 1.0) for _ in range(int(r.integers(1, 4)))]
    if chance(0.2 if home else 0.5):
        names.append((f"mark_{int(r.integers(4, 7))}", 1.5, 1.2))
    if chance(0.25 if home else 0.35):
        names.append((pick(r, "leaflet", 14), 1.4, 0.8))
    if walls.indoor and home and chance(0.06):
        names.append(("poster_0", 1.4, 1.0))
    used = [(0.0, 1.52, 0.4, 0.4)] if own else []
    for cell, height, scale in names:
        w, h = (v * scale for v in size(cell))
        for _ in range(12):
            x = float(r.uniform(low[0] + w / 2 + 0.04, max(low[0] + w / 2 + 0.05, high[0] - w / 2 - 0.04)))
            up = float(np.clip(r.normal(height, 0.3), 0.5 + h / 2, high[1] - h / 2 - 0.05))
            i0, i1 = int((x - w / 2 - corner[0]) / 0.02), int((x + w / 2 - corner[0]) / 0.02) + 2
            j0, j1 = int((up - h / 2 - corner[1]) / 0.02), int((up + h / 2 - corner[1]) / 0.02) + 2
            part = deep[max(j0, 0) : j1, max(i0, 0) : i1]
            if part.size == 0 or part.min() < 0 or np.ptp(part) > 0.006 or any(abs(x - a) < (w + c) / 2 and abs(up - b) < (h + e) / 2 for a, b, c, e in used):
                continue
            used.append((x, up, w, h))
            walls.loose(turn, d + float(part.max()) + 0.002, cell, box(s + x, y + up, w, h, float(r.normal(0, 2.5))), 1.0)
            break


def edges(walls, turn, d, a, b, use):
    """바닥에 닿은 벽 한 줄. a, b는 (s, 바닥 높이, 벽 높이)이고 a가 왼쪽이다."""
    (s0, y0, h0), (s1, y1, h1) = a, b
    long = s1 - s0
    if long < 0.12:
        return
    r = dice("edge", round(turn), round(d, 1), round(s0, 1), round(y0, 1))
    chance = lambda p: r.random() < p
    outdoor = not walls.indoor
    dirty = {"alley": 0.75, "stairs": 0.6, "home": 0.35, "dentist": 0.2}.get(use, 0.6)
    ground = lambda s: y0 + (y1 - y0) * (s - s0) / long
    begin = float(r.random())
    span = (begin + s0 / 3.6, begin + s1 / 3.6)
    high = float(r.uniform(0.28, 0.62))
    if chance(0.85):
        walls.put(turn, d, pick(r, "foot", 4), [(s0, y0 - 0.01), (s1, y1 - 0.01), (s1, y1 + high), (s0, y0 + high)], float(r.uniform(0.6, 1.15)) * dirty, span=span)
    if not outdoor and min(h0, h1) > 1.9 and chance(0.55):
        deep = float(r.uniform(0.25, 0.7))
        walls.put(turn, d, pick(r, "top", 2), [(s0, y0 + h0 - deep), (s1, y1 + h1 - deep), (s1, y1 + h1), (s0, y0 + h0)], float(r.uniform(0.35, 1.0)) * min(1, dirty + 0.15), span=span)
    kinds, rate = {
        "alley": ([("cluster", 5), ("scraps", 4), ("patch", 5), ("fallen", 2.5), ("crack", 1.5), ("painted", 1.3), ("column", 1.0), ("mark", 1.2), ("bloom", 4), ("hand", 2)], 0.42),
        "stairs": ([("cluster", 4), ("scraps", 3), ("patch", 3), ("fallen", 1.6), ("crack", 1.5), ("painted", 0.7), ("column", 0.5), ("mark", 2.2), ("bloom", 5), ("hand", 4)], 0.24),
        "home": ([("news", 1), ("poster", 2.5), ("scraps", 1.2), ("patch", 1.2), ("fallen", 0.7), ("crack", 2), ("bloom", 4), ("hand", 4), ("lucky", 1)], 0.20),
        "dentist": ([("poster", 3), ("hand", 2)], 0.08),
    }.get(use, ([("column", 1.6), ("painted", 0.6), ("scraps", 2), ("news", 1), ("patch", 2.5), ("fallen", 1.5), ("crack", 2), ("bloom", 5), ("hand", 4), ("leaflet", 1.5), ("grease", 1.5)], 0.30))  # 작업장. 벽의 붉은 글씨는 fl_cba328dd
    odds = np.array([k[1] for k in kinds])
    for _ in range(r.poisson(long * rate)):
        kind = kinds[int(r.choice(len(kinds), p=odds / odds.sum()))][0]
        s = float(r.uniform(s0, s1))
        up = lambda a, b: ground(s) + float(r.uniform(a, b))
        scale = float(r.uniform(0.8, 1.6))
        if kind == "cluster":
            cluster(walls, turn, d, r, s, up(1.2, 1.8), int(r.integers(1, 5)))
        elif kind in ("scraps", "leaflet", "poster", "news", "lucky"):
            paper(walls, turn, d, r, pick(r, kind, {"scraps": 8, "leaflet": 14, "poster": 4, "news": 2, "lucky": 4}[kind]), s, up(1.2, 1.8), 1.5, 1.35 if kind == "poster" else 1.0)
        elif kind in ("painted", "column", "mark"):
            paper(walls, turn, d, r, pick(r, kind, 6 if kind != "mark" else 7), s, up(1.3, 1.9), 1.5, float(r.uniform(0.9, 1.5)), 0.95)
        elif kind in ("patch", "fallen", "crack"):  # 물건 뒤로 이어져도 자연스럽다
            cell = "crack_0" if kind == "crack" else pick(r, kind, 4)
            w = 0.432 * scale * (1.9 if kind == "crack" else 1.0)
            walls.put(turn, d, cell, box(s, up(0.25, 2.2), w, w * float(r.uniform(0.7, 1.3)), 0 if kind == "fallen" else float(r.uniform(-20, 20))), 1.0, chance(0.5))
        elif kind in ("bloom", "grease"):
            w = scale * 0.85
            walls.put(turn, d, pick(r, kind, 4 if kind == "bloom" else 2), box(s, up(0.5, 2.6), w, w * float(r.uniform(0.7, 1.2))), float(r.uniform(0.4, 1.0)), chance(0.5))
        else:
            walls.put(turn, d, pick(r, "hand", 4), box(s, up(0.95, 1.25), scale * 0.9, 0.6), float(r.uniform(0.3, 0.8)), chance(0.5))


def corners(walls, lines):
    """바닥 선의 끝이 만나는 모서리. 바깥으로 꺾이면 깨진 자리, 안으로 꺾이면 구석의 때"""
    ends = collections.defaultdict(list)
    for turn, d, a, b in lines:
        if b[0] - a[0] < 0.15:
            continue
        for s, side in ((a, 1), (b, -1)):
            c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            x, z = s[0] * c + d * n, -s[0] * n + d * c
            ends[round(x / 0.03), round(z / 0.03), round(s[1] / 0.4)].append((turn, d, s, side))
    for key, both in ends.items():
        for i in range(len(both)):
            for j in range(i):
                (t1, d1, p1, e1), (t2, d2, p2, e2) = both[i], both[j]
                bend = (t2 - t1 + 180) % 360 - 180
                if not 35 < abs(bend) < 145:
                    continue
                r = dice("corner", key, i, j)
                outer = math.sin(math.radians(bend)) * e1 < 0
                hits = [(float(r.uniform(0.15, 1.5)), int(r.integers(6)), float(r.uniform(0.6, 1.25))) for _ in range(int(r.integers(0, 4)))]
                for turn, d, (s, y, h), e in (both[i], both[j]):
                    if outer:
                        for up, k, scale in hits:
                            w, tall = 0.136 * scale, 0.72 * scale
                            walls.put(turn, d, f"chip_{k}", sorted_box(s, s + e * w, y + up, y + up + tall), 1.0, e < 0, corner=s)
                        if r.random() < 0.45:
                            walls.put(turn, d, pick(r, "hand", 4), box(s + e * 0.1, y + 1.05, 0.5, 1.1), 0.5)
                    else:
                        w = float(r.uniform(0.10, 0.30))
                        crease(walls, turn, d, pick(r, "crease", 2), s, s + e * w, y, y + min(h, 3.0), float(r.uniform(0.4, 0.95)))


def sorted_box(a, b, y0, y1):
    a, b = min(a, b), max(a, b)
    return [(a, y0), (b, y0), (b, y1), (a, y1)]


def crease(walls, turn, d, cell, s, far, y0, y1, strength):
    """세로로 세운 띠. s가 모서리"""
    x, y, w, h = CELLS["trims"][cell]
    v0, v1 = (y + 1.5) / TRIMS[1], (y + h - 1.5) / TRIMS[1]
    long = (y1 - y0) / 3.6
    points = [(s, y0, 0, v1), (far, y0, 0, v0), (far, y1, long, v0), (s, y1, long, v1)]
    if far < s:
        points = points[::-1]
    done = []
    for f in walls.faces(turn, d, min(s, far), max(s, far), y0, y1):
        piece = clip(points, f[0])
        if len(piece) >= 3:
            ms, my = sum(p[0] for p in piece) / len(piece), sum(p[1] for p in piece) / len(piece)
            if not any(inside(q, ms, my) for q in done):
                done.append(piece)
                walls.out.append((1, f[1], f[2] + LIFT["trims"], [(p[0] + f[3], *p[1:]) for p in piece], strength))


def furnish(walls, props):
    """물건이 가린 자리를 먼저 모두 적고, 그다음 자국을 붙인다."""
    for p in props:
        if not glob_has(p["prop"]):
            continue
        low, high, _ = model(p["prop"])
        turn = p["yaw"] % 360
        s, d = frame(turn, p["at"][0], p["at"][2])
        walls.items[walls.key(turn, d)].append((turn, d, s + low[0], s + high[0], p["at"][1] + low[1], p["at"][1] + high[1], p["prop"]))
    for p in props:
        if glob_has(p["prop"]):
            from_prop(walls, p["prop"], p["at"], p["yaw"])


@lru_cache(None)
def glob_has(name):
    return bool(glob.glob(f"{PROPS}{name}.gltf"))


def pack(walls):
    """자국을 메시 조각으로 묶는다: {(그림, 층, 실내, 칸): [점, uv, 진하기·방향, 순서]}"""
    groups = collections.defaultdict(lambda: ([], []))
    for sheet, turn, d, piece, strength in walls.out:
        c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        rows = [(p[0] * c + d * n, p[1], -p[0] * n + d * c, p[2], p[3], strength + 10 * (sheet == 1), math.radians(turn)) for p in piece]  # 띠는 진하기에 10을 더해 구분한다
        lit = sheet == 2
        size = BLOCK[lit]
        spot = [math.floor(sum(r[k] for r in rows) / len(rows) / size) for k in (0, 1, 2)]
        key = (lit, walls.layer, walls.indoor, walls.name, *(spot if lit or not walls.indoor else (0, 0, 0)))  # 실내 얼룩은 방 하나가 메시 하나
        points, order = groups[key]
        first = len(points)
        points += rows
        for k in range(1, len(rows) - 1):
            order += [first, first + k + 1, first + k]  # Godot은 시계 방향이 앞면
    return {k: (np.array(p, "<f4"), np.array(o, "<i4")) for k, (p, o) in groups.items()}


def alley(path):
    data = json.load(open(path))
    values = np.fromfile(path.replace(".json", ".bin"), "<f4").reshape(-1, 12)
    walls, lines = Walls(1, False), []
    for part in data["parts"]:
        if part["material"] != "wall":
            continue
        for q in values[part["start"] : part["start"] + part["count"]].reshape(-1, 6, 12):
            if abs(q[0, 4]) > 0.1:
                continue
            turn = math.degrees(math.atan2(q[0, 3], q[0, 5])) % 360
            points = {}
            for v in q:
                s, d = frame(turn, float(v[0]), float(v[2]))
                points[round(s, 3), round(float(v[1]), 3)] = (d, float(v[8]))
            if len(points) != 4:
                continue
            flat = sorted(points)
            (s0, y0), (_, t0), (s1, y1), (_, t1) = flat
            d = float(np.mean([v[0] for v in points.values()]))
            walls.add(turn, d, [(s0, y0), (s1, y1), (s1, t1), (s0, t0)])
            h0, h1 = points[s0, y0][1], points[s1, y1][1]
            if h0 < 0.35 and h1 < 0.35 and min(points[s0, t0][1], points[s1, t1][1]) > 0.5:
                lines.append((turn, d, (s0, y0 - h0, points[s0, t0][1]), (s1, y1 - h1, points[s1, t1][1])))
    furnish(walls, data["props"])
    for turn, d, a, b in lines:
        edges(walls, turn, d, a, b, "alley")
    corners(walls, lines)
    return pack(walls), len(walls.out)


def rooms(job):
    parts, props, uses = job
    values = np.frombuffer(zlib.decompress(open(DATA + "inside.z", "rb").read()), "<f4").reshape(-1, 4)
    packs, total = [], 0
    for part, items in zip(parts, props):
        home, bit = part["home"], 1 << (2 + part["level"] % 3)
        walls = Walls(bit if home >= 0 else 1 | bit << 3, True, f"{part['id']} {part['level']} {home}")
        tris = values[part["start"] : part["start"] + part["count"]].reshape(-1, 3, 4).astype(float)
        lines = {}
        top = float(tris[:, :, 3].max())
        for t in tris:
            n = np.cross(t[1, :3] - t[0, :3], t[2, :3] - t[0, :3])
            long = np.linalg.norm(n)
            if long < 1e-5 or abs(n[1]) > 0.1 * long or t[:, 3].min() < -5:
                continue
            turn = math.degrees(math.atan2(n[0], n[2])) % 360
            flat = [frame(turn, v[0], v[2]) for v in t]
            d = sum(f[1] for f in flat) / 3
            points = [(f[0], v[1]) for f, v in zip(flat, t)]
            walls.add(turn, d, points)
            foot = sorted((points[k][0], v[1] - v[3], min(top, 2.62)) for k, v in enumerate(t) if v[3] < 0.03)
            if len(foot) == 2 and foot[1][0] - foot[0][0] > 0.05:
                lines[round(turn), round(d, 2), round(foot[0][0], 1), round(foot[0][1], 1)] = (turn, d, *foot)
        walls.merge()
        furnish(walls, items)
        use = "stairs" if home < 0 else uses.get(home, "home")
        for turn, d, a, b in lines.values():
            edges(walls, turn, d, a, b, use)
        corners(walls, lines.values())
        packs.append(pack(walls))
        total += len(walls.out)
    return packs, total


def join(packs):
    whole = collections.defaultdict(list)
    for p in packs:
        for key, value in p.items():
            whole[key].append(value)
    blob, table = bytearray(), []
    for key in sorted(whole):
        points = np.concatenate([v[0] for v in whole[key]])
        first = np.cumsum([0] + [len(v[0]) for v in whole[key]])
        order = np.concatenate([v[1] + f for v, f in zip(whole[key], first)]).astype("<i4")
        table.append([int(key[0]), key[1], int(key[2]), *points[:, :3].min(0).round(2).tolist(), *(np.ptp(points[:, :3], axis=0) + 0.01).round(2).tolist(), len(blob), len(points), len(order)])
        for a in (points[:, :3].round(3), (points[:, 3:5] * 8192).round() / 8192, points[:, 5:7].round(2), order):  # 자리를 깎아 압축이 잘 되게 한다
            blob += a.tobytes()
    return bytes(blob), table


def main():
    interior = json.load(open(DATA + "interior.json"))
    parts = json.load(open(DATA + "inside.json"))
    kinds = {"치과": "dentist", "만두": "work", "국수": "work", "사탕": "work", "이발소": "home", "가게": "work", "집": "home", "마작": "home"}
    uses = {int(r["id"][1:]) - 1: kinds.get(r["use"], "work") for r in json.load(open(DATA + "route.json"))["routes"] if r["kind"] == "home"}
    of = {p["home"]: i for i, p in enumerate(parts) if p["home"] >= 0}
    values = np.frombuffer(zlib.decompress(open(DATA + "inside.z", "rb").read()), "<f4").reshape(-1, 4)
    boxes = np.array([np.r_[values[p["start"] : p["start"] + p["count"], :3].min(0), values[p["start"] : p["start"] + p["count"], :3].max(0)] if p["home"] < 0 else np.full(6, 1e9) for p in parts])
    lists = [[] for _ in parts]
    for p in interior["props"]:
        if "home" in p:
            if int(p["home"]) in of:
                lists[of[int(p["home"])]].append(p)
            continue
        at = np.array(p["at"])
        for i in np.nonzero((at >= boxes[:, :3] - 0.1).all(1) & (at <= boxes[:, 3:] + 0.1).all(1))[0]:  # 계단실은 겹칠 수 있다. 벽이 맞는 곳에만 붙는다
            lists[i].append(p)
    step = 300
    with Pool(4) as pool:
        inner = pool.map_async(rooms, [(parts[i : i + step], lists[i : i + step], uses) for i in range(0, len(parts), step)], 1)
        outer = pool.map(alley, sorted(glob.glob(DATA + "alley*.json")), 1)
        inner = inner.get()
    blob, table = join([p for p, _ in outer] + [p for many, _ in inner for p in many])
    open(DATA + "marks.z", "wb").write(zlib.compress(blob, 9))
    json.dump({"size": len(blob), "parts": table}, open(DATA + "marks.json", "w"), separators=(",", ":"))
    print("골목 자국", sum(n for _, n in outer), "실내 자국", sum(n for _, n in inner), "메시", len(table), "MB", round(len(blob) / 1e6, 1))


if __name__ == "__main__":
    main()
