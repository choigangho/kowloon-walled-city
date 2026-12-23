"""차체를 이루는 곡면과 glTF 저장. 단위 m. x가 앞, y가 위, z가 오른쪽이고 앞뒤 바퀴 가운데의 길바닥이 원점이다.

차체는 둥근 네모꼴 테를 높이마다 조금씩 바꿔 쌓은 면(Ring)이다. 면 위의 자리는 (u, v)로 적는다.
u는 앞 가운데에서 옆을 지나 뒤 가운데까지 잰 거리, v는 높이다. 창, 문틈, 등은 모두 (u, v) 도형으로 오려 붙인다.
"""
import json
import sys
from pathlib import Path

import numpy as np
import shapely
from shapely import affinity
from scipy.interpolate import PchipInterpolator
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/props"))
from mesh import Mesh, V, linear, unit  # noqa: E402

BOTH = (1, -1)
BLACK, DARK = (0.10, 0.10, 0.105), (0.055, 0.055, 0.06)
# 이름: (색 배수, 금속, 거칠기, 불투명). 화면에서는 game/vehicles/vehicles.gd 가 이름을 보고 바꾼다
PLAIN = {"tint": (0, 0.3, 1), "band": (0, 0.3, 1), "matt": (0, 0.8, 1), "plate": (0, 0.5, 1), "rubber": (0, 0.85, 1), "chrome": (0.8, 0.2, 1),
         "lens": (0, 0.1, 1), "glass": (0, 0.05, 0.45), "seat": (0, 0.9, 1)}
TEXTURES = ("tarp", "carton", "wood", "wood_paint", "sack", "zinc", "iron")


class Car(Mesh):
    """몸통과 바퀴처럼 따로 움직일 부분을 나눠 담는다."""

    def __init__(self, seed=0):
        super().__init__(seed)
        self.nodes = {"body": ((0, 0, 0), self.parts)}

    def node(self, name, at):
        """with car.node("wheel_fl", 자리): 안에서 그린 것은 그 자리를 축으로 도는 부분이 된다."""
        return _Node(self, name, at)

    def add(self, mat, pos, nrm, uv, tri, shade=None):
        """Mesh.add와 같지만 조각마다 밝기를 흩뜨리지 않는다. 이어진 차체가 얼룩져 보이지 않게."""
        pos, nrm, uv = (np.asarray(a, float) for a in (pos, nrm, uv))
        tri = np.asarray(tri, int).reshape(-1, 3)
        face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        flip = (face * nrm[tri].mean(1)).sum(1) < 0
        tri = np.where(flip[:, None], tri[:, ::-1], tri)[np.linalg.norm(face, axis=1) > 1e-10]
        if not len(tri):
            return
        m = self.matrix
        pos = pos @ m[:3, :3].T + m[:3, 3]
        nrm = nrm @ m[:3, :3].T
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        col = np.ones((len(pos), 3)) * self.tint
        if shade is not None:
            col *= np.asarray(shade)[:, None]
        p = self.parts.setdefault(mat, [[], [], [], [], [], 0])
        for store, value in zip(p, (pos, nrm, uv, col, tri + p[5])):
            store.append(value)
        p[5] += len(pos)

    def quad(self, mat, pts, normal=None, uv=((0, 1), (1, 1), (1, 0), (0, 0)), both=False):
        p = np.array(pts, float)
        n = unit(np.cross(p[1] - p[0], p[2] - p[0])) if normal is None else unit(np.array(normal, float))
        self.add(mat, p, [n] * 4, uv, [[0, 1, 2], [0, 2, 3]])
        if both:
            self.add(mat, p, [-n] * 4, uv, [[0, 1, 2], [0, 2, 3]])

    def cell(self, rect, pts, normal=None):
        """art.jpg의 한 칸을 네 점에 붙인다. 점은 왼쪽 아래부터 시계 반대 방향."""
        u0, v0, u1, v1 = rect
        self.color()
        self.quad("art", pts, normal, ((u0, v1), (u1, v1), (u1, v0), (u0, v0)))

    def total(self):
        return sum(len(t) for _, parts in self.nodes.values() for p in parts.values() for t in p[4])

    def size(self):
        q = [np.vstack(p[0]) + at for at, parts in self.nodes.values() for p in parts.values()]
        q = np.vstack(q)
        return q.min(0), q.max(0)

    def save(self, folder, name):
        blob, views, accessors, meshes, nodes, names, images = bytearray(), [], [], [], [], [], []

        def accessor(a, kind, component, target, limits=False):
            while len(blob) % 4:
                blob.append(0)
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
            blob.extend(a.tobytes())
            item = {"bufferView": len(views) - 1, "componentType": component, "count": len(a), "type": kind}
            if component == 5121:
                item["normalized"] = True
            if limits:
                item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            accessors.append(item)
            return len(accessors) - 1
        godot = lambda a: np.c_[a[:, 2], a[:, 1], -a[:, 0]]  # Godot은 -z가 앞이다
        for key, (at, parts) in self.nodes.items():
            prims = []
            for mat, part in parts.items():
                pos, nrm, uv, col, tri = (np.vstack(part[k]) for k in range(5))
                rgba = np.c_[np.clip(col * 255, 0, 255), np.full(len(col), 255)].round().astype(np.uint8)
                if mat not in names:
                    names.append(mat)
                prims.append({"attributes": {"POSITION": accessor(godot(pos).astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": accessor(godot(nrm).astype("<f4"), "VEC3", 5126, 34962),
                                             "TEXCOORD_0": accessor(uv.astype("<f4"), "VEC2", 5126, 34962), "COLOR_0": accessor(rgba, "VEC4", 5121, 34962)},
                              "indices": accessor(tri.ravel().astype("<u2"), "SCALAR", 5123, 34963) if len(pos) < 65536 else accessor(tri.ravel().astype("<u4"), "SCALAR", 5125, 34963), "material": names.index(mat)})
            meshes.append({"name": key, "primitives": prims})
            nodes.append({"name": key, "mesh": len(meshes) - 1, "translation": [float(q) for q in godot(np.array([at], float))[0]]})

        def material(key):
            if key in PLAIN:
                metal, rough, alpha = PLAIN[key]
                out = {"name": key, "pbrMetallicRoughness": {"metallicFactor": metal, "roughnessFactor": rough, "baseColorFactor": [1, 1, 1, alpha]}}
                return out | ({"alphaMode": "BLEND"} if alpha < 1 else {})
            uri = "art.jpg" if key == "art" else f"../props/tex/{key}.jpg"
            images.append(uri)
            return {"name": key, "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.45 if key == "art" else 0.85, "baseColorTexture": {"index": len(images) - 1}}}
        materials = [material(k) for k in names]
        data = {"asset": {"version": "2.0", "generator": "kowloon tools/vehicles"}, "scene": 0, "scenes": [{"nodes": list(range(len(nodes)))}], "nodes": nodes, "meshes": meshes,
                "materials": materials, "accessors": accessors, "bufferViews": views, "buffers": [{"uri": f"{name}.bin", "byteLength": len(blob)}]}
        if images:
            data.update(images=[{"uri": i} for i in images], textures=[{"source": i, "sampler": 0} for i in range(len(images))],
                        samplers=[{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}])
        Path(folder, f"{name}.bin").write_bytes(blob)
        Path(folder, f"{name}.gltf").write_text(json.dumps(data, separators=(",", ":")))


class _Node:
    def __init__(self, car, name, at):
        self.car = car
        car.nodes[name] = (at, {})
        self.new = car.nodes[name][1]

    def __enter__(self):
        self.old, self.car.parts = self.car.parts, self.new

    def __exit__(self, *_):
        self.car.parts = self.old


def smooth(points):
    """(자리, 값) 목록을 매끈하게 잇는 함수"""
    q = np.array(points, float)
    f = PchipInterpolator(q[:, 0], q[:, 1:], axis=0)
    return lambda t: f(np.clip(t, q[0, 0], q[-1, 0]))


class Ring:
    """x0~x1, 반너비 half, 모서리 반지름 r인 테를 v0에서 v1까지 쌓은 면.

    keys: (v, 반너비 배수, 앞 끝을 미는 거리, 뒤 끝을 미는 거리). power가 크면 끝부분만 기운다. 미는 거리 * power가 길이의 절반보다 작아야 모서리가 접히지 않는다.
    bow: 앞면과 뒷면 가운데가 불룩한 정도. lift(x): 윗변(v1)을 올리는 높이.
    """

    def __init__(self, x0, x1, half, r, keys, bow=(0.05, 0.03), power=3, lift=None):
        self.x0, self.x1, self.half, self.r, self.bow, self.power = x0, x1, half, r, bow, power
        self.v0, self.v1 = keys[0][0], keys[-1][0]
        self.keys, self.lift = smooth(keys), lift or (lambda x: 0 * x)
        self.a = half - r
        self.b = self.a + r * np.pi / 2
        self.c = self.b + (x1 - x0 - 2 * r)
        self.d = self.c + r * np.pi / 2
        self.end = self.d + self.a

    def side(self, x):
        """옆면에서 기준 자리 x의 u"""
        return self.b + (self.x1 - self.r) - x

    def back(self, z):
        return self.end - z

    def plan(self, u):
        u, r = np.asarray(u, float), self.r
        f, g = np.clip((u - self.a) / r, 0, np.pi / 2), np.clip((u - self.c) / r, 0, np.pi / 2)
        x = np.where(u < self.b, self.x1 - r + r * np.cos(f), np.where(u < self.c, self.x1 - r - (u - self.b), self.x0 + r - r * np.sin(g)))
        z = np.where(u < self.a, u, np.where(u < self.b, self.a + r * np.sin(f), np.where(u < self.c, self.half, np.where(u < self.d, self.a + r * np.cos(g), self.end - u))))
        return x, z

    def raw(self, u, v):
        x, z = self.plan(u)
        k = self.keys(v)
        mid, long = (self.x0 + self.x1) / 2, (self.x1 - self.x0) / 2
        t = (x - mid) / long
        s = z / self.half
        out = x + np.where(t > 0, k[..., 1], k[..., 2]) * np.abs(t) ** self.power
        out = out - np.where(t > 0, self.bow[0], -self.bow[1]) * s ** 2 * np.abs(t) ** 4
        y = v + self.lift(out) * np.clip((v - self.v0) / (self.v1 - self.v0), 0, 1)
        return np.stack([out, y, z * k[..., 0]], -1)

    def at(self, u, v, off=0.0):
        u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
        e = 1e-3
        n = np.cross(self.raw(u, v + e) - self.raw(u, v - e), self.raw(np.minimum(u + e, self.end), v) - self.raw(np.maximum(u - e, 0), v))
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        return self.raw(u, v) + n * np.asarray(off, float)[..., None], n

    def lines(self, u0, u1, step=0.16):
        q = [0, self.a, *np.linspace(self.a, self.b, 6)[1:], *np.linspace(self.c, self.d, 6), self.end]
        for a, b in ((0, self.a), (self.b, self.c), (self.d, self.end)):
            q += list(np.linspace(a, b, max(2, int((b - a) / step) + 1)))
        q = np.unique(np.round([p for p in q if u0 < p < u1], 6))
        return np.r_[u0, q[(q - u0 > 1e-4) & (u1 - q > 1e-4)], u1]

    def panel(self, m, mat, shape, off=0.0, sides=BOTH, inside=False, color=None, uv=None, step=0.12):
        """(u, v) 도형을 면 위에 입힌다."""
        if color is not None:
            m.color(*color)
        shape = shape.intersection(box(0, self.v0 - 1, self.end, self.v1 + 1))
        if shape.is_empty:
            return
        u0, v0, u1, v1 = shape.bounds
        us, vs = self.lines(u0, u1), np.linspace(v0, v1, max(2, int(np.ceil((v1 - v0) / step)) + 1))
        cells = shapely.box(*(q.ravel() for q in np.meshgrid(us[:-1], vs[:-1], indexing="ij")), *(q.ravel() for q in np.meshgrid(us[1:], vs[1:], indexing="ij")))
        shapely.prepare(shape)
        whole = shapely.contains_properly(shape, cells) | shapely.covers(shape, cells)
        tris = []
        for c in shapely.get_coordinates(cells[whole]).reshape(-1, 5, 2):
            tris += [c[[0, 1, 2]], c[[0, 2, 3]]]
        rest = shapely.intersection(cells[~whole], shape)
        for piece in shapely.get_parts(shapely.get_parts(shapely.constrained_delaunay_triangles(rest[~shapely.is_empty(rest)]))):
            tris.append(shapely.get_coordinates(piece)[:3])
        if not tris:
            return
        q = np.array(tris).reshape(-1, 2)
        q, index = np.unique(q.round(6), axis=0, return_inverse=True)
        p, n = self.at(q[:, 0], q[:, 1], off)
        tex = q * (1, -1) if uv is None else uv(q)
        for s in sides:
            f = np.array([1, 1, s])
            m.add(mat, p * f, n * f * (-1 if inside else 1), tex, index.reshape(-1, 3))

    def lip(self, m, mat, shape, o0, o1, sides=BOTH, color=None):
        """도형 둘레를 안팎으로 세운 벽. 창틀의 두께나 튀어나온 것의 옆면"""
        if color is not None:
            m.color(*color)
        for part in getattr(shape, "geoms", [shape]):
            if part.geom_type != "Polygon":
                continue
            for line in (part.exterior, *part.interiors):
                q = np.array(line.segmentize(0.12).coords)
                a, b = q[:-1], q[1:]
                keep = ~((a[:, 0] < 1e-6) & (b[:, 0] < 1e-6) | (a[:, 0] > self.end - 1e-6) & (b[:, 0] > self.end - 1e-6))
                a, b = a[keep], b[keep]
                if not len(a):
                    continue
                rows = [self.at(p[:, 0], p[:, 1], o)[0] for o in (o0, o1) for p in (a, b)]
                p = np.stack([rows[0], rows[1], rows[3], rows[2]], 1)
                n = np.cross(p[:, 1] - p[:, 0], p[:, 3] - p[:, 0])
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                i = np.arange(len(a))[:, None] * 4
                tri = np.vstack([i + [0, 1, 2], i + [0, 2, 3]])
                uv = np.tile([[0, 0], [0.1, 0], [0.1, 0.05], [0, 0.05]], (len(a), 1))
                for s in sides:
                    f = np.array([1, 1, s])
                    for e in (1, -1):
                        m.add(mat, (p * f).reshape(-1, 3), np.repeat(n * f * e, 4, 0), uv, tri)

    def raised(self, m, mat, shape, off, sides=BOTH, color=None, base=0.0):
        self.panel(m, mat, shape, off, sides, color=color)
        self.lip(m, mat, shape, base, off, sides)

    def decal(self, m, rect, a, b, v0, v1, off=0.004, n=8):
        """앞면에 붙이는 글자판. a는 바라볼 때 왼쪽 끝의 z, b는 오른쪽 끝"""
        k, h = np.linspace(0, 1, n + 1), np.linspace(0, 1, 5)
        z = a + (b - a) * k
        p = np.array([self.at(np.abs(z), np.full(len(z), v0 + (v1 - v0) * t), off)[0] * np.c_[z * 0 + 1, z * 0 + 1, np.where(z >= 0, 1, -1)] for t in h])
        w = len(k)
        i = (np.arange(len(h) - 1)[:, None] * w + np.arange(w - 1)).ravel()
        uv = np.array([[(rect[0] + (rect[2] - rect[0]) * s, rect[3] + (rect[1] - rect[3]) * t) for s in k] for t in h]).reshape(-1, 2)
        m.color()
        m.add("art", p.reshape(-1, 3), np.tile([1.0, 0, 0], (len(uv), 1)), uv, np.vstack([np.c_[i, i + 1, i + w], np.c_[i + 1, i + w + 1, i + w]]))

    def seam(self, m, points, w=0.007, sides=BOTH, color=(0.03, 0.03, 0.032)):
        """문틈처럼 어두운 줄"""
        self.panel(m, "matt", LineString(points).buffer(w / 2, cap_style="flat", join_style="mitre"), 0.0012, sides, color=color)

    def window(self, m, shape, sides=BOTH, frame=(0.05, 0.05, 0.055), rim=0.016, deep=0.025, glass=True, mat="rubber", tone=(0.10, 0.13, 0.13)):
        """뚫린 창에 두께, 고무 테, 유리를 넣는다."""
        self.lip(m, "matt", shape, 0.0, -deep, sides, (0.05, 0.05, 0.05))
        full = unary_union([shape, affinity.scale(shape, -1, 1, origin=(0, 0)), affinity.scale(shape, -1, 1, origin=(self.end, 0))])  # 가운데에서 잘린 창은 반대쪽까지 이어 본다
        ring = full.buffer(rim).difference(full.buffer(-0.006)).intersection(box(0, -9, self.end, 9))
        self.panel(m, mat, ring, 0.003, sides, color=frame)
        if glass:
            self.panel(m, "glass", shape, -deep * 0.6, sides, color=tone)

    def cap(self, m, mat, r, crown, span=None, color=None, inside=False, rows=4):
        """테 위를 둥글려 덮는다. span=(x0, x1)이면 그 사이의 윗면만. 높이를 돌려주는 함수를 돌려준다."""
        if color is not None:
            m.color(*color)
        us = self.lines(0, self.end, 0.12)
        edge, n = self.raw(us, np.full(len(us), self.v1)), self.at(us, np.full(len(us), self.v1))[1]
        n = n * (1, 0, 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        rings = [edge - n * r * (1 - np.cos(t)) + V(0, 1, 0) * r * np.sin(t) for t in np.linspace(0, np.pi / 2, 6)]
        rim = rings[-1]
        x_low, x_high = rim[:, 0].min(), rim[:, 0].max()
        fade = lambda x: 1 - (1 - np.clip(np.minimum(x - x_low, x_high - x) / 0.45, 0, 1)) ** 2  # 앞뒤 끝에서는 불룩함이 사라진다
        wide = rim[:, 2].max()
        for t in np.linspace(0, 1, rows + 1)[1:]:
            q = rim * (1, 1, 1 - t)
            q[:, 1] += crown * (1 - (1 - t) ** 2) * fade(q[:, 0])
            rings.append(q)
        p = np.array(rings)
        n = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
        flat = np.linalg.norm(n, axis=2) < 1e-9
        n[flat] = (0, 1, 0)
        n /= np.linalg.norm(n, axis=2, keepdims=True)
        n[n[..., 1] < 0] *= -1
        h, w = p.shape[:2]
        n[5:, (us < self.a - 1e-6) | (us > self.d + 1e-6)] = (0, 1, 0)
        i = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)).ravel()
        tri = np.vstack([np.c_[i, i + 1, i + w], np.c_[i + 1, i + w + 1, i + w]])
        flat = p.reshape(-1, 3)
        if span:
            x = flat[tri][:, :, 0].mean(1)
            tri = tri[(x > span[0]) & (x < span[1])]
        for s in BOTH:
            f = np.array([1, 1, s])
            m.add(mat, (flat - (V(0, 0.02, 0) if inside else 0)) * f, n.reshape(-1, 3) * f * (-1 if inside else 1), flat[:, [0, 2]], tri)
        top = lambda x, z=0.0: self.v1 + r + float(self.lift(np.array(x))) + crown * (1 - (z / wide) ** 2) * float(fade(np.array(x)))
        return top


def rrect(u0, v0, u1, v1, r=0.04):
    """모서리가 둥근 네모"""
    u0, u1 = min(u0, u1), max(u0, u1)
    r = min(r, (u1 - u0) * 0.49, (v1 - v0) * 0.49)
    return box(u0 + r, v0 + r, u1 - r, v1 - r).buffer(r, quad_segs=5)


def rounded(points, r=0.04):
    """꺾인 다각형의 모서리를 둥글린다."""
    return Polygon(points).buffer(-r, join_style="mitre").buffer(r, quad_segs=5)
