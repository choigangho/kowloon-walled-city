"""소품을 쌓는 작은 도형 모음과 glTF 저장. 단위 m, y가 위, 벽에 붙는 물건은 벽이 z=0이고 +z가 골목 쪽이다."""
import json
from pathlib import Path

import numpy as np

V = lambda *a: np.array(a, float)
TEXTURED = {name: name for name in ("paint_cream", "paint_green", "paint_blue", "paint_red", "enamel", "iron", "rust", "zinc", "pvc", "wood", "wicker", "gate", "plaster",
                                     "mosaic", "tile_white", "tile_yellow", "tile_blue", "carton", "sack", "veneer", "formica", "steel", "quilt", "ticking", "roofdeck",
                                     "brick", "bamboo", "upholstery", "leather", "paint_grey", "wood_paint", "paint_black", "tartan", "oilcloth", "terrazzo", "rosewood", "perf")}


def linear(rgb):
    c = np.array(rgb, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


class Mesh:
    def __init__(self, seed=0, fine=False):
        self.fine = fine  # 둥근 것을 가까이서 봐도 각지지 않게 나눈다. 방 안 소품에 쓴다
        self.parts, self.rng = {}, np.random.default_rng(seed)
        self.matrix, self.tint = np.eye(4), np.ones(3)

    # --- 배치 -----------------------------------------------------------
    def at(self, move=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
        """with m.at(위치, 회전(도, xyz)): 안에서 그린 것을 옮긴다."""
        rx, ry, rz = np.radians(rot)
        cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
        r = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        t = np.eye(4)
        t[:3, :3], t[:3, 3] = r * scale, move
        return _Frame(self, t)

    def color(self, *rgb):
        """무늬 없는 재질(plain, cloth)의 색. 인자가 없으면 흰색으로 되돌린다."""
        self.tint = linear(rgb) if rgb else np.ones(3)

    def add(self, mat, pos, nrm, uv, tri, shade=None):
        pos, nrm, uv, tri = (np.asarray(a, float) for a in (pos, nrm, uv, tri))
        tri = tri.astype(int)
        # 면이 법선 쪽을 보도록 순서를 맞춘다.
        face = np.cross(pos[tri[:, 1]] - pos[tri[:, 0]], pos[tri[:, 2]] - pos[tri[:, 0]])
        flip = (face * nrm[tri].mean(1)).sum(1) < 0
        tri[flip] = tri[flip][:, ::-1]
        tri = tri[np.linalg.norm(face, axis=1) > 1e-12]
        m = self.matrix
        pos = pos @ m[:3, :3].T + m[:3, 3]
        nrm = nrm @ m[:3, :3].T
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        col = np.ones((len(pos), 3)) * self.tint * self.rng.uniform(0.86, 1.0)
        if shade is not None:
            col *= np.asarray(shade)[:, None]
        p = self.parts.setdefault(mat, [[], [], [], [], [], 0])
        for store, value in zip(p, (pos, nrm, uv, col, tri + p[5])):
            store.append(value)
        p[5] += len(pos)

    def sides(self, radius, asked):
        """둥근 면을 몇으로 나눌지. 진짜 원과의 틈이 0.4mm를 넘지 않을 만큼만 늘리고, 네모나 실처럼 적게 청한 것은 그대로 둔다."""
        if not self.fine or asked < 6 or radius <= 0.0005:
            return asked
        return max(asked, min(asked * 2, 72, int(np.ceil(np.pi / np.arccos(max(0.0, 1 - 0.0004 / radius))))))

    def _shift(self):
        return self.rng.random(2)

    # --- 도형 -----------------------------------------------------------
    def box(self, mat, size, center, bevel=0.003, uv=None):
        """모서리를 살짝 깎은 상자. uv=(u0,v0,u1,v1)이면 +z 면에 그 그림을 붙인다."""
        half, center = np.array(size, float) / 2, np.array(center, float)
        r = min(bevel, half.min() * 0.45)
        signs = [V(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
        corner = lambda s, k: center + s * np.where(np.arange(3) == k, half, half - r)
        off = self._shift()

        def tex(p, k):
            u, v = [(2, 1), (0, 2), (0, 1)][k]
            return [p[u] + off[0], -p[v] + off[1]]
        pos, nrm, uvs, tri = [], [], [], []

        def poly(verts, normals, k):
            b = len(pos)
            pos.extend(verts); nrm.extend(normals); uvs.extend(tex(p, k) for p in verts)
            tri.extend([b, b + i, b + i + 1] for i in range(1, len(verts) - 1))
        for k in range(3):
            i, j = [a for a in range(3) if a != k]
            for sign in (-1, 1):
                quad = []
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    s = np.zeros(3); s[k], s[i], s[j] = sign, a, b
                    quad.append(corner(s, k))
                n = np.zeros(3); n[k] = sign
                if uv and k == 2 and sign == 1:
                    u0, v0, u1, v1 = uv
                    self.add("signs", quad, [n] * 4, [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], [[0, 1, 2], [0, 2, 3]])
                else:
                    poly(quad, [n] * 4, k)
        if r > 0:
            turns = np.linspace(0, np.pi / 2, 2 + (int(r >= 0.005) + int(r >= 0.012) + int(r >= 0.025) if self.fine else 0))  # 모서리를 둥글린 단
            for k in range(3):
                i, j = [a for a in range(3) if a != k]
                for a in (-1, 1):
                    for b in (-1, 1):
                        lo, hi = np.zeros(3), np.zeros(3)
                        lo[k], lo[i], lo[j], hi[k], hi[i], hi[j] = -1, a, b, 1, a, b
                        na, nb = np.zeros(3), np.zeros(3); na[i], nb[j] = a, b
                        for t0, t1 in zip(turns, turns[1:]):
                            n0, n1 = (na * np.cos(t) + nb * np.sin(t) for t in (t0, t1))
                            at = lambda e, n: center + e * (half - r) + n * r
                            poly([at(lo, n0), at(hi, n0), at(hi, n1), at(lo, n1)], [n0, n0, n1, n1], i)
            m = len(turns) - 1
            for s in signs:
                ball = lambda a, b: unit(V(a, b, m - a - b)) * s
                for a in range(m):
                    for b in range(m - a):
                        for three in ([(a, b), (a + 1, b), (a, b + 1)], [(a + 1, b), (a + 1, b + 1), (a, b + 1)])[: 2 if a + b < m - 1 else 1]:
                            n3 = [ball(*c) for c in three]
                            poly([center + s * (half - r) + n * r for n in n3], n3, 0)
        self.add(mat, pos, nrm, uvs, tri)

    def tube(self, mat, path, radius, sides=8, caps=True):
        sides = self.sides(float(np.max(radius)), sides)
        path = [np.array(p, float) for p in path]
        path = [p for i, p in enumerate(path) if i == 0 or np.linalg.norm(p - path[i - 1]) > 1e-6]
        n = len(path)
        tangents = [unit(path[min(i + 1, n - 1)] - path[max(i - 1, 0)]) for i in range(n)]
        side = unit(np.cross(tangents[0], V(0, 1, 0) if abs(tangents[0][1]) < 0.9 else V(1, 0, 0)))
        radii = np.broadcast_to(radius, n)
        pos, nrm, uvs, tri, length, off = [], [], [], [], 0.0, self._shift()
        around = max(1.0 / 16, round(2 * np.pi * float(np.max(radii)) * 8) / 8)
        for i in range(n):
            side = unit(side - tangents[i] * side.dot(tangents[i]))
            up = np.cross(tangents[i], side)
            length += np.linalg.norm(path[i] - path[i - 1]) if i else 0
            for k in range(sides + 1):
                a = 2 * np.pi * k / sides
                d = side * np.cos(a) + up * np.sin(a)
                pos.append(path[i] + d * radii[i]); nrm.append(d)
                uvs.append([k / sides * around + off[0], length + off[1]])
        w = sides + 1
        for i in range(n - 1):
            for k in range(sides):
                a = i * w + k
                tri += [[a, a + 1, a + w], [a + 1, a + w + 1, a + w]]
        if caps:
            for i, sign in ((0, -1), (n - 1, 1)):
                b = len(pos)
                pos += pos[i * w:i * w + sides]; nrm += [tangents[i] * sign] * sides
                uvs += [[p[0] + off[0], p[2] + off[1]] for p in pos[b:]]
                tri += [[b, b + k, b + k + 1] for k in range(1, sides - 1)]
        self.add(mat, pos, nrm, uvs, tri)

    def bar(self, mat, a, b, w=0.012):
        """네모 철봉."""
        self.tube(mat, [a, b], w * 0.7071, 4)

    def rod(self, mat, a, b, r=0.006, sides=6):
        self.tube(mat, [a, b], r, sides)

    def lathe(self, mat, profile, sides=20, center=(0, 0, 0), double=False):
        """(반지름, 높이) 목록을 y축으로 돌린다. 꺾인 모서리는 각지게 남기고, fine이면 35도보다 완만히 휜 곳은 위아래 음영을 잇는다."""
        profile = np.array(profile, float)
        profile = profile[np.r_[True, np.linalg.norm(np.diff(profile, axis=0), axis=1) >= 1e-6]]
        slope = [unit(V(b[1] - a[1], a[0] - b[0])) for a, b in zip(profile[:-1], profile[1:])]  # 토막마다 바깥을 보는 방향
        meet = lambda i, j: unit(slope[i] + slope[j]) if self.fine and 0 <= j < len(slope) and slope[i] @ slope[j] > 0.82 else slope[i]
        sides = self.sides(profile[:, 0].max(), sides)
        off, along = self._shift(), 0.0
        around = max(1, round(2 * np.pi * profile[:, 0].max() * 2)) / 2
        for i, ((r0, y0), (r1, y1)) in enumerate(zip(profile[:-1], profile[1:])):
            step = np.hypot(r1 - r0, y1 - y0)
            a = np.linspace(0, 2 * np.pi, sides + 1)
            c, s = np.cos(a), np.sin(a)
            pos = np.vstack([np.c_[c * r0, np.full_like(a, y0), s * r0], np.c_[c * r1, np.full_like(a, y1), s * r1]]) + center
            nrm = np.vstack([np.c_[c * nr, np.full_like(a, ny), s * nr] for nr, ny in (meet(i, i - 1), meet(i, i + 1))])
            u = a / (2 * np.pi) * around + off[0]
            uvs = np.vstack([np.c_[u, np.full_like(a, -along)], np.c_[u, np.full_like(a, -along - step)]])
            along += step
            k = np.arange(sides)
            tri = np.vstack([np.c_[k, k + 1, k + sides + 1], np.c_[k + 1, k + sides + 2, k + sides + 1]])
            self.add(mat, pos, nrm, uvs, tri)
            if double:
                self.add(mat, pos, -nrm, uvs, tri)

    def grid(self, mat, points, uv_scale=(1, 1), double=True, thick=0.0, shade=None):
        """points[i][j] 격자로 휜 판을 만든다."""
        p = np.asarray(points, float)
        h, w = p.shape[:2]
        n = np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0))
        n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-9)
        du = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p.mean(0), axis=0), axis=1))]
        dv = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p.mean(1), axis=0), axis=1))]
        off = self._shift()
        uv = np.dstack(np.meshgrid(du * uv_scale[0] + off[0], dv * uv_scale[1] + off[1]))
        i = (np.arange(h - 1)[:, None] * w + np.arange(w - 1)).ravel()
        tri = np.vstack([np.c_[i, i + 1, i + w], np.c_[i + 1, i + w + 1, i + w]])
        flat = lambda a: a.reshape(-1, a.shape[-1])
        s = None if shade is None else np.asarray(shade).ravel()
        self.add(mat, flat(p + n * thick / 2), flat(n), flat(uv), tri, s)
        if double:
            self.add(mat, flat(p - n * thick / 2), flat(-n), flat(uv), tri, s)

    # --- 저장 -----------------------------------------------------------
    def bounds(self):
        p = np.vstack([np.vstack(part[0]) for part in self.parts.values()])
        return p.min(0), p.max(0)

    def press(self, y=0.002):
        """바닥 아래로 내려간 꼭짓점을 바닥 높이로 올린다."""
        for part in self.parts.values():
            part[0] = [np.column_stack([p[:, 0], np.maximum(p[:, 1], y), p[:, 2]]) for p in part[0]]

    def triangles(self):
        return sum(sum(len(t) for t in part[4]) for part in self.parts.values())

    def save(self, folder, name):
        blob, views, accessors, prims, images = bytearray(), [], [], [], []
        materials = [material(key, images) for key in self.parts]

        def accessor(a, kind, component, target, minmax=False):
            while len(blob) % 4:
                blob.append(0)
            views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": a.nbytes, "target": target})
            blob.extend(a.tobytes())
            item = {"bufferView": len(views) - 1, "componentType": component, "count": len(a), "type": kind}
            if component == 5121:
                item["normalized"] = True
            if minmax:
                item.update(min=a.min(0).tolist(), max=a.max(0).tolist())
            accessors.append(item)
            return len(accessors) - 1
        for i, part in enumerate(self.parts.values()):
            pos, nrm, uv, col, tri = (np.vstack(part[k]) for k in range(5))
            rgba = np.c_[np.clip(col * 255, 0, 255), np.full(len(col), 255)].round().astype(np.uint8)
            attributes = {"POSITION": accessor(pos.astype("<f4"), "VEC3", 5126, 34962, True), "NORMAL": accessor(nrm.astype("<f4"), "VEC3", 5126, 34962),
                          "TEXCOORD_0": accessor(uv.astype("<f4"), "VEC2", 5126, 34962), "COLOR_0": accessor(rgba, "VEC4", 5121, 34962)}
            prims.append({"attributes": attributes, "indices": accessor(tri.ravel().astype("<u4"), "SCALAR", 5125, 34963), "material": i})
        data = {"asset": {"version": "2.0", "generator": "kowloon tools/props"}, "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"name": name, "mesh": 0}],
                "meshes": [{"name": name, "primitives": prims}], "materials": materials, "accessors": accessors, "bufferViews": views,
                "buffers": [{"uri": f"{name}.bin", "byteLength": len(blob)}]}
        used = sorted({e for m in materials for e in m.get("extensions", {})})
        if used:
            data["extensionsUsed"] = used
        if images:
            data.update(images=[{"uri": f"tex/{n}"} for n in images], textures=[{"source": i, "sampler": 0} for i in range(len(images))],
                        samplers=[{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}])
        Path(folder, f"{name}.bin").write_bytes(blob)
        Path(folder, f"{name}.gltf").write_text(json.dumps(data, separators=(",", ":")))


class _Frame:
    def __init__(self, mesh, matrix):
        self.mesh, self.new = mesh, mesh.matrix @ matrix

    def __enter__(self):
        self.old, self.mesh.matrix = self.mesh.matrix, self.new

    def __exit__(self, *_):
        self.mesh.matrix = self.old


def material(key, images):
    def tex(name):
        if name not in images:
            images.append(name)
        return {"index": images.index(name)}
    out = {"name": key}
    if key in ("signs", "signs_alley", "goods", "art", "art_more", "roadside"):
        out["pbrMetallicRoughness"] = {"baseColorTexture": tex(key + ".jpg"), "metallicFactor": 0, "roughnessFactor": 0.45}
    elif key in TEXTURED:
        out["pbrMetallicRoughness"] = {"baseColorTexture": tex(key + (".png" if key == "gate" else ".jpg")), "metallicRoughnessTexture": tex(key + "_orm.jpg")}
        out["normalTexture"] = tex(key + "_n.jpg")
        if key == "gate":
            out.update(alphaMode="MASK", alphaCutoff=0.5, doubleSided=True)
    else:
        rough, extra = {"plain": (0.5, {}), "cloth": (0.95, {}), "leaf": (0.7, {}), "foliage": (0.75, {"doubleSided": True}), "glass": (0.22, {}), "rubber": (0.45, {}), "chrome": (0.22, {}), "clear": (0.08, {}),
                        "tube": (0.4, {"emissiveFactor": [0.85, 0.97, 1.0], "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 5.0}}}),
                        "bulb": (0.4, {"emissiveFactor": [1.0, 0.72, 0.38], "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 4.0}}}),
                        "tube_warm": (0.4, {"emissiveFactor": [1.0, 0.86, 0.66], "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 5.0}}}),
                        # 불이 비치는 갓. 모양이 뭉개지지 않게 전구보다 훨씬 어둡다
                        "glow": (0.35, {"emissiveFactor": [0.46, 0.41, 0.33]}), "glow_warm": (0.8, {"emissiveFactor": [0.40, 0.21, 0.08]}), "glow_red": (0.4, {"emissiveFactor": [0.36, 0.03, 0.015]}),
                        "ember": (0.9, {"emissiveFactor": [1.0, 0.26, 0.04], "extensions": {"KHR_materials_emissive_strength": {"emissiveStrength": 1.6}}})}[key]
        out["pbrMetallicRoughness"] = {"metallicFactor": 0.5 if key == "chrome" else 0, "roughnessFactor": rough}
        if key == "clear":  # 비치는 유리와 비닐
            out["pbrMetallicRoughness"]["baseColorFactor"] = [1, 1, 1, 0.22]
            out.update(alphaMode="BLEND")
        out.update(extra)
    return out


def fillet(points, r, n=4):
    """꺾인 선의 모서리를 둥글린다."""
    points = [np.array(p, float) for p in points]
    out = [points[0]]
    for a, b, c in zip(points, points[1:], points[2:]):
        k = min(r, np.linalg.norm(a - b) * 0.49, np.linalg.norm(c - b) * 0.49)
        p, q = b + unit(a - b) * k, b + unit(c - b) * k
        turn = np.arccos(np.clip(unit(b - a).dot(unit(c - b)), -1, 1))
        steps = max(n, int(np.ceil(turn / 0.16))) if k > 0.04 else n  # 크게 굽은 관은 한 단에 9도쯤씩 꺾는다
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in np.linspace(0, 1, steps + 1)]
    return out + [points[-1]]


def sag(a, b, drop, n=8):
    a, b = np.array(a, float), np.array(b, float)
    return [a + (b - a) * t - V(0, drop * 4 * t * (1 - t), 0) for t in np.linspace(0, 1, n + 1)]
