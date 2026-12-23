"""성채 남쪽과 서쪽: 賈炳達道와 그 남쪽 상가 거리, 聯合道, 공사 터, 공원, 임시 시장, 운동장.

street/build.py 다음에 실행한다. 입력: data/around/south.json(자리), data/around/south_buildings.csv(집의 윤곽과 높이).
결과: game/data/around_south.*, around_south_facade.bin(2층 이상 외벽의 칸), route.json의 W01부터
좌표는 (x, y, 해발). 무엇이 확인이고 추정인지는 두 자료의 "근거"와 docs/crosscheck.md에 있다.
"""
import csv
import json
import math
import sys

import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import nearest_points, unary_union

sys.path[:0] = ["tools/yamen", "tools/around", "tools/street"]
from land import g  # noqa: E402
from parts import KERB, UP, arc, fence, hoop, kerb, lamp_post, lid, pole, ribbon, sides, slab, stripes  # noqa: E402
from shapes import WHITE, lawn, litter, quad, rng, save, setup, solid, tri, world  # noqa: E402

conf = json.load(open("data/around/south.json"))
SIGNS = json.load(open("tools/street/signs_south.json"))
setup({"원점": [0, 0], "동쪽_방향": [1, 0]})
poly = lambda p: Polygon(p).buffer(0)
many, items, walks = {}, [], []
yaw = lambda n: round(math.degrees(math.atan2(n[0], -n[1])), 1)  # 소품의 앞(+Z)이 n을 보게


def put(prop, x, y, z, n=(0, -1)):
    many.setdefault(prop, []).append([*(round(q, 3) for q in world((x, y, z))), yaw(n)])


def wall(kind, a, c, z0, z1, n, color=WHITE, hard=False, z2=None, z3=None):
    """a에서 c까지의 벽. z2, z3은 c 쪽의 아래와 위"""
    w, z2, z3 = math.dist(a, c), z0 if z2 is None else z2, z1 if z3 is None else z3
    quad(kind, [(*a, z0), (*c, z2), (*c, z3), (*a, z1)], [(0, z0), (w, z2), (w, z3), (0, z1)], color, hard, (*n, 0))


def pieces(shape):
    return [q for q in getattr(shape, "geoms", [shape]) if q.geom_type == "Polygon" and q.area > 0.05]


# --- 땅의 나눔 -------------------------------------------------------------------
land = unary_union([poly(p) for p in conf["땅"]])
city_side = poly(conf["성채쪽"])
blocks = {}
for name, p in conf["구획"].items():
    q = poly(p).intersection(land)
    blocks[name] = q.buffer(-2.4).buffer(2.4, quad_segs=5) if name not in ("WH", "WI", "WJ", "WK") else q
walked = unary_union(list(blocks.values()))
tri_bed, island = poly(conf["삼각_화단"]), poly(conf["쉼터_남"])
road = land.difference(unary_union([city_side, walked, tri_bed, island]))
park = conf["운동장_공원"]
field, court, court2 = (poly(park[k]) for k in ("축구장", "농구장", "서쪽_농구장"))
beds = [poly(p) for p in park["화단"]]
works = poly(conf["공사터"])
works_rim = works.boundary
garden, yard, school = poly(conf["공원"]["둘레"]), poly(conf["화물차_터"]), poly(conf["학교터"]["둘레"])
MOUNDS = conf["흙더미"]


def bare(x, y):
    """파헤친 공사 터: 흙더미와 도랑"""
    ease = min(1.0, works_rim.distance(Point(x, y)) / 2.0)  # 보도와 만나는 둘레에서는 높이를 맞춘다
    h = g(x, y) + 0.09 * ease * math.sin(x * 0.7 + 1.3 * math.sin(y * 0.4)) * math.sin(y * 0.55)
    for mx, my, w, d, high in MOUNDS:
        h += high * math.exp(-2.2 * ((x - mx) / w) ** 2 - 2.2 * ((y - my) / d) ** 2)
    return h


def ground(shape, kind, step, color=WHITE, low=0.0, height=g):
    lawn(shape, (lambda x, y: height(x, y) - low) if low else height, kind, step, color)


ROADS = (0.62, 0.64, 0.68)
ground(road, "asphalt", 6.0, ROADS, KERB)
for name, q in blocks.items():
    if name == "WK":
        continue
    ground(q, "footway", 8.0, WHITE)
ground(tri_bed, "grass", 6.0)
ground(island, "grass", 8.0)
rest = city_side
SOIL = (4.3, 2.6, 1.25)  # 주황색 맨흙(fl_96a7a83c)
hot = unary_union([Point(m[0], m[1]).buffer(1).envelope.buffer(max(m[2], m[3]) * 1.1) for m in MOUNDS]).intersection(works)
ground(works.intersection(rest).intersection(hot), "soil", 1.5, SOIL, 0, bare)
ground(works.intersection(rest).difference(hot), "soil", 4.0, SOIL, 0, bare)
rim = [list(q.segmentize(1.0).coords) for q in getattr(works_rim.intersection(rest), "geoms", [works_rim.intersection(rest)]) if q.geom_type == "LineString"]
for a, b in (q for line in rim for q in zip(line, line[1:])):  # 바닥 그물의 성김이 달라 생기는 이음매 틈을 세운 띠로 막는다
    for e in (-1, 1):
        quad("soil", [(*a, g(*a) - 0.6), (*b, g(*b) - 0.6), (*b, g(*b) + 0.01), (*a, g(*a) + 0.01)], [(0, 0), (1, 0), (1, 0.6), (0, 0.6)], [c * 0.6 for c in SOIL], normal=((b[1] - a[1]) * e, (a[0] - b[0]) * e, 0))
rest = rest.difference(works)
for shape, kind, step, color in (
    (court, "asphalt", 6.0, (1.15, 1.2, 1.1)), (court2, "asphalt", 6.0, (1.15, 1.2, 1.1)), (field, "asphalt", 6.0, (1.5, 1.45, 1.35)),
    (unary_union(beds), "grass", 6.0, WHITE), (yard, "asphalt", 5.0, (1.3, 1.2, 1.05)), (school, "footway", 8.0, (0.9, 0.9, 0.88))):
    ground(shape.intersection(rest), kind, step, color)
    rest = rest.difference(shape)
lawns = [shapely.affinity.rotate(shapely.affinity.scale(Point(x, y).buffer(1, quad_segs=10), a, b), r) for x, y, a, b, r in conf["공원"]["잔디"]]
hedges = [poly(p) for p in conf["공원"]["울타리"]]
play = [shapely.affinity.scale(Point(x, y).buffer(1, quad_segs=6), a, b) for x, y, a, b in conf["공원"]["놀이터"]]
for shape, kind, step, color in ((unary_union(play), "soil", 4.0, (0.5, 0.45, 0.45)), (unary_union(hedges), "grass", 5.0, (0.8, 0.8, 0.8)), (unary_union(lawns), "grass", 5.0, WHITE)):
    ground(shape.intersection(rest).intersection(garden), kind, step, color)
    rest = rest.difference(shape.intersection(garden))
sheds = [box(x0, y0, x1, y1) for x0, y0, x1, y1, _ in conf["시장"]["지붕"]]
hall = unary_union(sheds).buffer(2.5, join_style="mitre").buffer(-1.0, join_style="mitre").intersection(rest)
ground(hall, "footway", 8.0, (0.8, 0.8, 0.78))
ground(rest.difference(hall), "footway", 8.0, (1.0, 0.98, 0.92))

for name, q in blocks.items():  # 턱
    if name in ("WK", "WH", "WJ"):
        continue
    ring = LineString(shapely.geometry.polygon.orient(q, 1).exterior.simplify(0.05).coords)
    kerb(ring, -1)
for q in (tri_bed, island):
    kerb(LineString(shapely.geometry.polygon.orient(q, 1).exterior.coords), -1)
kerb(LineString(conf["북쪽_턱"]), 1)
kerb(LineString(conf["성채쪽_턱"][0]), -1)
kerb(LineString(conf["성채쪽_턱"][1]), -1)

WORN = (0.50, 0.50, 0.47)
lanes = conf["차로"]
for name in ("聯合道", "衙前圍道", "賈炳達道"):  # 가운데 흰 점선. 聯合道는 두 줄 실선(1982년 정사사진)
    a, b = (LineString(lanes[f"{name}_{k}"]) for k in (("북쪽으로", "남쪽으로") if name == "聯合道" else ("동쪽으로", "서쪽으로")))
    mid = LineString([((p.x + q.x) / 2, (p.y + q.y) / 2) for t in np.linspace(0, 1, 40) for p in [a.interpolate(t, normalized=True)] for q in [b.interpolate(b.project(p))]])
    if name == "聯合道":
        for o in (-0.12, 0.12):
            ribbon(mid, o - 0.05, o + 0.05, -KERB + 0.014, "paint", WORN, step=4.0)
    else:
        ribbon(mid, -0.05, 0.05, -KERB + 0.014, "paint", WORN, (3.0, 5.0), 3.0)
for k in range(9):  # 聯合道의 건널목(1982년 정사사진)
    ribbon(LineString([(-187 + 1.15 * k, 10), (-187 + 1.15 * k, 16)]), -0.3, 0.3, -KERB + 0.014, "paint", WORN, step=3.0)

# --- 집 -----------------------------------------------------------------------
COLORS = "wcykpgtrbun"
MESH = {}
for i, m in enumerate(json.load(open("game/data/facade.json"))["meshes"]):
    MESH.setdefault(m["kind"], []).append(i)
STYLE = {  # tools/facade/build.py의 성격에 낡은 唐樓와 새 아파트를 더했다. 비율은 추정
    "흰 창": ("w", {"Ww": 46, "Ew": 22, "Wc": 8, "Cg": 10, "Pw": 6, "Ct": 4}),
    "크림 창": ("c", {"Wc": 34, "Ec": 26, "Wy": 8, "Cb": 12, "Cg": 10, "Pc": 10}),
    "초록 철창": ("k", {"Cg": 50, "Ct": 16, "Cb": 12, "Pg": 7, "Ek": 7, "Ck": 8}),
    "갈색 철창": ("k", {"Cb": 38, "Cr": 13, "Cg": 20, "Ck": 14, "Pc": 8, "Ec": 7}),
    "회색 방": ("k", {"Ek": 32, "Wk": 24, "Ec": 12, "Cg": 14, "Cb": 10, "Pk": 8}),
    "베란다": ("c", {"Pc": 34, "Pw": 16, "Py": 10, "Ac": 6, "Ec": 18, "Cg": 16}),
    "분홍 창": ("p", {"Wp": 30, "Ep": 22, "Wc": 12, "Cg": 20, "Pp": 16}),
}
TONE = {"w": (0.86, 0.86, 0.82), "c": (0.80, 0.75, 0.62), "y": (0.78, 0.68, 0.42), "k": (0.55, 0.55, 0.52), "p": (0.74, 0.58, 0.52)}
JUTS = set("CPEATM")
FLOOR0 = 3.9  # 1층 천장 높이(추정)


def cell(kind, color, tone, a, d, s0, s1, z0, h):
    """외벽 칸 하나. facade.gd의 ITEM 순서"""
    m, k = (s0 + s1) / 2, MESH[kind][int(rng.integers(len(MESH[kind])))]
    tint, paint = tone, color
    if kind in "WESBVAM":
        tint, paint = color, "gtkbn"[int(rng.choice(5, p=[0.34, 0.22, 0.2, 0.12, 0.12]))]
    items.append((k, *world((a[0] + d[0] * m, a[1] + d[1] * m, z0)), d[0], -d[1], (s1 - s0) / 3.2, h / 2.6, COLORS.index(tint), COLORS.index(paint), float(rng.random())))


class House:
    def __init__(self, shape, high, block, why, shop=True, style=None, floors=None):
        self.shape = shapely.geometry.polygon.orient(shape, 1)
        self.rooms = []
        self.high, self.block, self.why, self.shop, self.style, self.floors = high, block, why, shop, style, floors


houses, units, lost = [], [], 0
special = {k: poly(p) for k, p in conf["특별"].items()}
wide = {k: q.buffer(0.5) for k, q in blocks.items()}
for r in csv.DictReader(open("data/around/south_buildings.csv", encoding="utf-8-sig")):
    q = poly([tuple(map(float, p.split(","))) for p in r["윤곽"].split()])
    q = max(pieces(q), key=lambda k: k.area).simplify(0.22)
    c = q.representative_point()
    where = next((k for k, b in wide.items() if b.contains(c)), None)
    if where in (None, "H", "A") or q.area < 9 or q.area > 1500 or q.buffer(-0.8).is_empty or poly(conf["학교_마당"]).contains(c):
        lost += 1
        continue
    units.append([q.intersection(blocks[where].buffer(-0.4)), float(r["땅에서_지붕_m"] or 0), where, r["근거"], r["번호"]])
kerbs = {k: q.exterior for k, q in blocks.items()}
reach = lambda q, k: min((LineString([a, c]).interpolate(0.5, normalized=True).distance(kerbs[k]) for a, c, n in sides(q) if math.dist(a, c) > 1.8), default=99)
spots = np.array([u[0].centroid.coords[0] for u in units])
known = np.array([u[1] for u in units])
lowly = 0
for i, (q, h, where, why, key) in enumerate(units):
    d = np.hypot(*(spots - spots[i]).T)
    near = [j for j in np.argsort(d)[1:30] if known[j] and d[j] < 38 and units[j][2] == where]
    typical = float(np.median([known[j] for j in near[:7]])) if near else 15.0
    if not h or len(near) >= 4 and abs(h - typical) > 13 or h < 5 and q.area > 60:  # 잰 값이 없거나 이웃과 너무 다르면 이웃의 가운데값(추정)
        h = typical + float(rng.choice([-3, 0, 0, 0, 3]))
    q = max(pieces(q), key=lambda k: k.area)
    q = shapely.geometry.polygon.orient(q, 1)
    name = next((k for k, s in special.items() if s.contains(q.representative_point())), None)
    if name:
        houses.append(House(q, {"학교": 17, "서원": 20, "우체국": 14.5, "변소": 4.2}[name], where, why, False, "흰 창"))
    elif reach(q, where) > 5.0 and q.area < 75:  # 길에 닿지 않는 작은 칸은 뒷마당의 낮은 부엌(추정)
        houses.append(House(q, 3.0 + float(rng.uniform(0, 0.7)), where, why, False))
        lowly += 1
    else:
        houses.append(House(q, max(h, 7.0), where, why))
for *p, floors in conf["서쪽_집"]:
    q = poly(p)
    where = next((k for k, b in wide.items() if b.contains(q.representative_point())), "WH")
    houses.append(House(q, 3.4 + (floors - 1) * 3.1, where, "1982년 정사사진", False, str(rng.choice(["베란다", "크림 창", "흰 창"]))))
for *p, floors in conf["학교터"]["집"]:
    houses.append(House(poly(p), 3.6 + (floors - 1) * 3.2, None, "1982년 정사사진", False, "크림 창"))
for *p, floors in conf["약국터"]["집"]:
    houses.append(House(poly(p), 4.0 + (floors - 1) * 3.6, "A", "1987년 측량도", False, "흰 창"))
taken = shapely.STRtree([h.shape for h in houses])
counts = {"집": len(houses) - lowly, "뒷마당 낮은 칸": lowly, "버린 칸": lost, "가게": 0, "닫은 가게": 0, "내민 간판": 0, "시장 자리": 0}


def blocked(x, y, me):
    return any(houses[k] is not me for k in taken.query(Point(x, y), "within"))


GOODS = {  # 업종: (안쪽 벽, 왼쪽 벽, 길 쪽, 벽에 거는 것). 자리가 모자라면 앞의 것부터 놓는다
    "茶餐廳": (["noodle_counter", "drinks_cooler", "cabinet_glass"], [], ["eatery_table", "eatery_table"], ["pictures_wall", "clock_calendar"]),
    "酒家": (["cabinet_glass", "altar_floor", "cupboard_mesh"], [], ["table_round", "eatery_table"], ["picture_landscape", "clock_calendar"]),
    "燒臘": (["noodle_counter", "roast_oven", "altar_floor"], ["sausage_rack"], ["roast_window", "roast_window"], ["clock_calendar"]),
    "粥麵": (["noodle_counter", "steamer_stack", "altar_floor"], [], ["roast_window", "eatery_table"], ["pictures_wall", "utensil_rail"]),
    "潮州菜館": (["noodle_counter", "cold_store", "altar_floor"], ["sausage_rack"], ["roast_window", "eatery_table"], ["picture_landscape"]),
    "海鮮": (["cold_store", "bench_fish", "tank_hose"], ["bench_fish"], ["crates_basins", "tub_blue", "crates_basins"], ["utensil_rail"]),
    "士多": (["shop_shelves", "shop_shelves", "herb_jars"], ["shop_shelves"], ["candy_tins", "drinks_cooler", "carton_stack"], ["store_hang", "clock_calendar"]),
    "辦館": (["shop_shelves", "shop_shelves", "cold_store"], ["shop_shelves"], ["counter_glass", "sack_stack"], ["store_hang"]),
    "米舖": (["sack_stack", "sack_stack", "shop_shelves"], ["sack_stack"], ["sack_stack", "counter_wood"], ["clock_calendar"]),
    "泰國雜貨": (["shop_shelves", "herb_jars", "shop_shelves"], ["shop_shelves"], ["crates_basins", "basket_pile", "candy_tins"], ["store_hang"]),
    "參茸": (["medicine_drawers", "herb_jars", "altar_floor"], ["herb_jars"], ["counter_glass", "counter_glass"], ["picture_landscape"]),
    "藥房": (["medicine_drawers", "shop_shelves", "herb_jars"], ["shop_shelves"], ["counter_glass", "counter_glass"], ["medicine_cabinet"]),
    "涼茶": (["herb_jars", "cupboard_mesh", "altar_floor"], [], ["counter_wood", "steamer_stack"], ["pictures_wall"]),
    "五金": (["shop_shelves", "bench_metal", "timber_lean"], ["shop_shelves"], ["counter_wood", "barrel_red"], ["utensil_rail"]),
    "洋服": (["wardrobe_arch", "sewing_treadle", "closet_steel"], ["cabinet_glass"], ["sewing_treadle", "counter_glass"], ["clothes_rail"]),
    "鞋公司": (["shop_shelves", "shoe_rack", "shoe_rack", "cabinet_glass"], ["shoe_rack", "shoe_rack"], ["shoe_rack", "shoe_rack", "shoe_rack"], ["pictures_wall"]),
    "時裝": (["wardrobe", "cabinet_glass", "wardrobe_arch"], ["cabinet_glass"], ["counter_glass", "cartons_folded"], ["clothes_rail", "clothes_rail"]),
    "理髮": (["barber_station", "barber_station", "basin_mirror"], ["bench_metal"], ["barber_chair", "hair_dryer", "barber_chair_old"], ["pictures_wall"]),
    "洗衣": (["washer_tub", "washer_tub", "closet_steel"], ["washer_tub"], ["counter_wood", "wash_tub"], ["clothes_rail", "clothes_rail"]),
    "影相": (["cabinet_glass", "altar_floor", "chest_tall"], ["cabinet_glass"], ["counter_glass", "armchair_wood"], ["pictures_wall", "picture_landscape"]),
    "鐘錶": (["cabinet_glass", "cabinet_glass", "altar_floor"], ["cabinet_glass"], ["counter_glass", "counter_glass"], ["clock_calendar", "clock_calendar"]),
    "電器": (["fridge_home", "tv_legs", "washer_tub", "fridge_home"], ["tv_legs", "fan_stand"], ["tv_drawers", "fan_stand", "carton_stack"], ["clock_calendar"]),
    "傢俬": (["wardrobe_arch", "chest_tall", "closet_steel", "wardrobe"], ["chest_tall"], ["sofa_print", "chair_rattan", "table_tea"], ["picture_landscape"]),
    "地產": (["office_desk", "closet_steel", "altar_floor"], ["cabinet_glass"], ["office_desk", "chair_folding"], ["pictures_wall", "clock_calendar"]),
    "大押": (["cabinet_glass", "closet_steel", "altar_floor"], ["chest_tall"], ["counter_wood", "counter_wood"], ["clock_calendar"]),
    "文具": (["shop_shelves", "shop_shelves", "paper_stack"], ["shop_shelves"], ["counter_glass", "candy_tins"], ["store_hang"]),
    "餅家": (["shop_shelves", "tray_rack", "tray_rack"], ["tray_rack"], ["counter_glass", "counter_glass"], ["clock_calendar"]),
    "金行": (["cabinet_glass", "cabinet_glass", "altar_floor"], ["cabinet_glass"], ["counter_glass", "counter_glass"], ["picture_landscape", "clock_calendar"]),
}
OUTSIDE = {"士多", "辦館", "米舖", "泰國雜貨", "海鮮", "五金", "文具", "傢俬", "電器"}  # 보도까지 물건을 내놓는 업종(추정)
HANG = {r["이름"]: float(r["놓는 높이_m"]) for f in ("indoor", "rooms", "south") for r in csv.DictReader(open(f"data/props_{f}.csv", encoding="utf-8-sig")) if r["붙는 곳"] == "벽"}
# 가게 안의 마감. 재질 이름은 game/surface/surfaces.gd와 같고, 근거와 추정은 docs/surfaces.md에 있다.
# (벽 위, 벽 아래, 아래쪽 띠의 높이 m, 바닥). 벽 아래가 None이면 한 재질로 끝까지 올린다
EATERY = [("paint", "tile_flower", 1.8, "floor_mosaic"), ("paint", "tile_pink", 1.5, "floor_mosaic"), ("paint", "tile_white", 1.6, "floor_dots"), ("tile_white", None, 0, "floor_mosaic")]
KITCHEN = [("tile_white", None, 0, "floor_small"), ("paint", "tile_white", 2.0, "floor_small"), ("paint", "tile_pink", 1.5, "floor_small")]
GROCERY = [("paint", "paint", 1.2, "floor_dots"), ("limewash", None, 0, "floor_worn"), ("cream", None, 0, "floor_small"), ("paint", None, 0, "floor_mosaic"), ("drip", "paint", 1.2, "floor_worn")]
WORKSHOP = [("limewash", None, 0, "floor_worn"), ("drip", None, 0, "floor_worn"), ("cream", "paint", 1.2, "floor_worn"), ("boards", None, 0, "floor_small")]
PARLOUR = [("paint", "boards", 1.1, "floor_mosaic"), ("marble", None, 0, "floor_dots"), ("paint", None, 0, "floor_mosaic"), ("boards", None, 0, "floor_dots"), ("paint", "marble", 1.3, "floor_mosaic")]
BATH = [("paint", "tile_pink", 1.4, "floor_dots"), ("paint", "tile_white", 1.4, "floor_mosaic"), ("paint", "tile_flower", 1.35, "floor_dots")]
WALLS = {
    **dict.fromkeys(("茶餐廳", "酒家", "潮州菜館", "涼茶", "餅家"), EATERY), **dict.fromkeys(("燒臘", "粥麵", "海鮮"), KITCHEN),
    **dict.fromkeys(("士多", "辦館", "米舖", "泰國雜貨", "文具", "電器", "鞋公司"), GROCERY), **dict.fromkeys(("五金", "洗衣", "傢俬"), WORKSHOP),
    **dict.fromkeys(("參茸", "藥房", "影相", "鐘錶", "大押", "金行", "地產", "時裝", "洋服"), PARLOUR), "理髮": BATH,
}
UPPER = [(0.86, 0.85, 0.78), (0.80, 0.77, 0.62), (0.66, 0.76, 0.68), (0.66, 0.75, 0.79), (0.84, 0.72, 0.66)]  # 흰색, 크림, 옅은 녹색, 옅은 파랑, 옅은 분홍
LOWER = [(0.24, 0.42, 0.34), (0.24, 0.42, 0.34), (0.26, 0.38, 0.50), (0.46, 0.30, 0.22), (0.50, 0.52, 0.46)]  # 녹색(둘), 파랑, 갈색, 회녹색
CHIPS = [(0.16, 0.36, 0.27), (0.16, 0.36, 0.27), (0.62, 0.64, 0.58), (0.68, 0.36, 0.36), (0.24, 0.38, 0.52)]  # 잔타일(紙皮石): 짙은 녹색(둘), 흰색, 분홍, 파랑
finish = np.random.default_rng(1987)  # 물건의 자리가 바뀌지 않게 따로 뽑는다
DOOR = 0.95  # 가게마다 오른쪽에 비워 두는 드나드는 폭
outdoors, stairs = [], []  # 보도에 내놓을 물건, 위층 계단 입구의 앞자리
rooms = []  # 연 가게마다 (문 앞에서 안까지 걸을 점들, 비울 자리, 놓은 물건의 자리)
BOUND = {}


def bound(prop):
    """모델의 크기: 옆으로 반 폭, 뒤, 앞, 높이"""
    if prop not in BOUND:
        data = json.load(open(f"game/props/{prop}.gltf"))
        a = [data["accessors"][q["attributes"]["POSITION"]] for m in data["meshes"] for q in m["primitives"]]
        lo, hi = np.min([q["min"] for q in a], 0), np.max([q["max"] for q in a], 0)
        BOUND[prop] = max(-lo[0], hi[0]), lo[2], hi[2], hi[1]
    return BOUND[prop]


def footprint(prop, p, f):
    """p에 놓고 앞이 f를 볼 때 바닥에서 차지하는 자리"""
    w, back, front, _ = bound(prop)
    r = (-f[1], f[0])
    return Polygon([(p[0] + r[0] * s + f[0] * o, p[1] + r[1] * s + f[1] * o) for s, o in ((-w, back), (w, back), (w, front), (-w, front))])


def barrier(shape, z, h):
    """몸이 부딪히는 네 벽"""
    c = list(shape.exterior.coords)
    for a, b in zip(c, c[1:]):
        for v in ((*a[:2], z), (*b[:2], z), (*b[:2], z + h), (*a[:2], z), (*b[:2], z + h), (*a[:2], z + h)):
            solid.extend(world(v))


def lining(trade, at, s0, s1, deep, z, head):
    """연 가게의 벽, 바닥, 천장. 면마다 재질이 하나이고 UV는 바닥에서 잰 m, 가게마다 32m씩 어긋난다."""
    pick = lambda table: table[int(finish.integers(len(table)))]
    high, low, band, ground = pick(WALLS[trade])
    away = 32.0 * int(finish.integers(1, 60))
    paint = {"paint": pick(UPPER), "tile_pink": pick(CHIPS)}
    base = {"paint": pick(LOWER), "tile_pink": paint["tile_pink"]}
    ring = [at(s, o, 0)[:2] for s, o in ((s0, 0), (s0, -deep), (s1, -deep), (s1, 0))]
    long, top = away, head - z
    for a, b, n in zip(ring, ring[1:], (at(1, 0, 0), at(0, 1, 0), at(-1, 0, 0))):
        n = (n[0] - at(0, 0, 0)[0], n[1] - at(0, 0, 0)[1], 0)
        w = math.dist(a, b)
        for kind, lo, hi, colors in ((low, 0, band, base), (high, band, top, paint)):
            if hi > lo:
                quad("shop_" + kind, [(*a, z + lo), (*b, z + lo), (*b, z + hi), (*a, z + hi)], [(long, lo), (long + w, lo), (long + w, hi), (long, hi)], colors.get(kind, WHITE), True, n)
        long += w
    uv = [(away, 0), (away, deep), (away + s1 - s0, deep), (away + s1 - s0, 0)]
    quad("shop_" + ground, [(*p, z + 0.02) for p in ring], uv, WHITE, True, (0, 0, 1))
    quad("shop_" + ("slab" if finish.random() < 0.3 else "paint"), [(*p, head) for p in ring], uv, UPPER[0], normal=(0, 0, -1))


def furnish(trade, at, d, n, left, right, deep, z, head):
    """가게 안을 채운다. 오른쪽 DOOR 폭은 안쪽 벽 앞까지 비운다. s는 벽을 따라, o는 길 쪽"""
    back, side, ahead, hung = GOODS[trade]
    zone = Polygon([at(s, o, 0)[:2] for s, o in ((right - DOOR, -deep + 0.95), (right, -deep + 0.95), (right, 0.9), (right - DOOR, 0.9))])
    room = Polygon([at(s, o, 0)[:2] for s, o in ((left, -deep), (right, -deep), (right, 0.02), (left, 0.02))]).buffer(0.01)
    placed = []

    def set_down(prop, p, f):
        q = footprint(prop, p, f)
        if not room.contains(q) or q.intersects(zone) or any(q.intersection(o).area > 0.002 for o in placed):
            return False
        placed.append(q)
        put(prop, *p, z + 0.03, f)
        barrier(q, z, min(bound(prop)[3], 1.6))
        return True

    def row(names, start, stop, spot, f):
        s = start
        for prop in names:
            w = bound(prop)[0]
            if s + 2 * w <= stop and set_down(prop, spot(prop, s + w), f):
                s += 2 * w + 0.05

    turn = int(rng.integers(len(back)))
    row(back[:1] + back[1:][turn:] + back[1:][:turn], left + 0.03, right, lambda p, s: at(s, -deep + 0.03 - bound(p)[1], 0)[:2], n)
    row(ahead, left + 0.05, right - DOOR, lambda p, s: at(s, -0.03 - bound(p)[2], 0)[:2], n)
    row(side, 0.05, deep, lambda p, s: at(left + 0.03 - bound(p)[1], -s, 0)[:2], d)
    if trade in ("茶餐廳", "酒家", "粥麵", "地產"):
        put("fan_ceiling", *at((left + right) / 2, -deep / 2, 0)[:2], head - 0.01, n)
    s = 0.15
    for prop in hung:  # 오른쪽 벽
        w = bound(prop)[0]
        if s + 2 * w < deep:
            put(prop, *at(right - 0.01, -s - w, 0)[:2], z + HANG[prop], (-d[0], -d[1]))
            s += 2 * w + 0.1
    rooms.append(([at(right - DOOR / 2, o, z + 0.02) for o in (0.5, -deep + 1.25)], zone, placed))


CANVAS = [(0.09, 0.17, 0.11), (0.45, 0.10, 0.06), (0.10, 0.16, 0.30), (0.42, 0.40, 0.34), (0.50, 0.24, 0.07), (0.16, 0.30, 0.22)]
SHUTTER = [(0.62, 0.64, 0.62), (0.40, 0.50, 0.47), (0.55, 0.50, 0.40), (0.34, 0.42, 0.52), (0.70, 0.68, 0.60)]


def board(key, i, centre, right, w, h, n):
    u0, v0, u1, v1 = SIGNS[key][i % len(SIGNS[key])]
    c, r, u = np.array(centre, float), np.array([*right[:2], 0], float) * w / 2, UP * h / 2
    quad("sign_south", [tuple(c - r + u), tuple(c + r + u), tuple(c + r - u), tuple(c - r - u)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], normal=(*n[:2], 0))


def shopfront(me, a, d, n, long, z, low, tone):
    """1층 한 면을 가게 칸으로 나눈다. 연 가게는 안으로 2.3m 들어간다."""
    at = lambda s, o, h: (a[0] + d[0] * s + n[0] * o, a[1] + d[1] * s + n[1] * o, h)
    face = lambda kind, s0, s1, o, z0, z1, color, hard=True: wall(kind, at(s0, o, 0)[:2], at(s1, o, 0)[:2], z0, z1, n, color, hard)
    top = z + FLOOR0
    start = 0.0
    if long > 5.5:  # 위층으로 오르는 어두운 계단 입구
        face("render", 0, 0.25, 0, low, top, tone)
        face("iron", 0.25, 1.35, -0.25, z - 0.1, z + 2.3, (0.02, 0.02, 0.02))
        face("render", 0.25, 1.35, 0, z + 2.3, top, tone)
        board("v", int(rng.integers(72)), at(0.12, 0.02, z + 1.6), d, 0.2, 0.8, n)
        stairs.append(Polygon([at(s, o, 0)[:2] for s, o in ((0.25, 0), (1.35, 0), (1.35, 0.9), (0.25, 0.9))]))
        start = 1.35
    count = max(1, round((long - start) / 4.3))
    for k in range(count):
        s0, s1 = start + (long - start) * k / count, start + (long - start) * (k + 1) / count
        w, trade = s1 - s0, int(rng.integers(48))
        e = min(0.22, w * 0.1)
        for p, q in ((s0, s0 + e), (s1 - e, s1)):
            face("tilewall" if trade % 3 == 0 else "render", p, q, 0, low, top, tone)
        head = z + 2.75
        face("render", s0 + e, s1 - e, 0, head, top, tone, False)
        deep = 2.3
        room = Polygon([at(s, o, 0)[:2] for s, o in ((s0 + e, -0.05), (s1 - e, -0.05), (s1 - e, -deep), (s0 + e, -deep))])
        if w > 2.4 and rng.random() < 0.72 and me.shape.buffer(0.02).contains(room) and not any(room.intersection(q).area > 0.01 for q in me.rooms):
            me.rooms.append(room)  # 모퉁이 집의 두 앞면에서 낸 방이 겹치지 않게 한다
            lining(SIGNS["업종"][trade], at, s0 + e, s1 - e, deep, z, head)
            face("granite", s0 + e, s1 - e, 0.004, low, z + 0.02, (0.75, 0.75, 0.72), False)
            rise = z + 0.02 - min(g(*at(s, 0.5, 0)[:2]) for s in (s1 - e, s1 - e - DOOR))
            if rise > 0.04:  # 비탈에서 보도보다 높은 바닥: 디딤돌과 몸이 오르는 작은 비탈
                p, q = at(s1 - e - DOOR, 0, z + 0.02), at(s1 - e, 0, z + 0.02)
                c, f = (at(s, 0.75, g(*at(s, 0.75, 0)[:2]) - 0.02) for s in (s1 - e, s1 - e - DOOR))
                for v in (p, q, c, p, c, f):
                    solid.extend(world(v))
                if rise > 0.12:
                    slab("granite", at(s1 - e - DOOR, 0.0, z + 0.02 - rise - 0.2), (*(np.array(d) * DOOR), 0), (*(np.array(n) * 0.32), 0), UP * (rise * 0.5 + 0.2), (0.75, 0.75, 0.72))
            furnish(SIGNS["업종"][trade], at, d, n, s0 + e, s1 - e, deep, z, head)
            put("lamp_tube", *at((s0 + s1) / 2, -deep + 0.03, z + 2.45), n)
            counts["가게"] += 1
        else:
            tint = SHUTTER[int(rng.integers(5))]
            p, q = at(s0 + e, -0.12, 0)[:2], at(s1 - e, -0.12, 0)[:2]
            quad("rust_sheet", [(*p, z - 0.1), (*q, z - 0.1), (*q, head), (*p, head)], [(0, 0), (0, w), (2.8, w), (2.8, 0)], tint, True, (*n, 0))
            counts["닫은 가게"] += 1
        h = min(0.95, (w - 0.1) / 2.66)
        if rng.random() < 0.94:
            board("h", trade, at((s0 + s1) / 2, 0.05, z + 2.82 + h / 2), d, h * 2.66, h, n)
        s = s0 + e
        for _ in range(int(rng.integers(1, 4)) if SIGNS["업종"][trade] in OUTSIDE else int(rng.random() < 0.25)):  # 가게 앞에 내놓은 물건. 문 앞은 비운다
            ware = ["carton_stack", "crates_basins", "bin_steel", "sack_stack", "plant_pot", "basket_pile", "tub_blue", "barrel_red"][int(rng.integers(8))]
            w = bound(ware)[0]
            if s + 2 * w > s1 - e - DOOR - 0.05:
                break
            p = at(s + w, 0.06 - bound(ware)[1], 0)[:2]
            outdoors.append((ware, (*p, z), n, footprint(ware, p, n)))
            s += 2 * w + 0.06


def projecting(a, d, n, long, z, out):
    """길 위로 내민 간판과 쇠틀. 공항이 가까워 네온은 드물었다고 보고 칠한 판만 둔다."""
    for _ in range(int(rng.choice([0, 1, 1, 2], p=[0.3, 0.35, 0.2, 0.15]))):
        s = float(rng.uniform(0.6, max(0.7, long - 0.6)))
        flat = rng.random() < 0.35
        w, h = (2.4, 0.9) if flat else (0.75, 3.0)
        k = float(rng.uniform(0.8, 1.25))
        w, h, low = w * k, h * k, z + FLOOR0 + float(rng.uniform(0.3, 2.5))
        p = np.array([a[0] + d[0] * s + n[0] * (out + 0.25), a[1] + d[1] * s + n[1] * (out + 0.25), low])
        slab("iron", p - np.array([*d, 0]) * 0.05, np.array([*n, 0]) * w, np.array([*d, 0]) * 0.1, UP * h, (0.16, 0.15, 0.14))
        i, m = int(rng.integers(72)), np.array([*n, 0])
        for e in (-1, 1):
            board("h" if flat else "v", i, p + m * w / 2 + UP * h / 2 + np.array([*d, 0]) * 0.056 * e, n if e < 0 else (-n[0], -n[1]), w - 0.04, h - 0.04, (d[0] * e, d[1] * e))
        pole((*(p - m * 0.3)[:2], low + h * 0.85), (*(p + m * w)[:2], low + h * 0.85), 0.05)
        counts["내민 간판"] += 1


def build(me):
    q = me.shape
    edges = [(a, c, n, math.dist(a, c)) for a, c, n in sides(q) if math.dist(a, c) > 0.05]
    ring = [p for a, c, *_ in edges for p in (a,)]
    z, low = max(g(*p) for p in ring), min(g(*p) for p in ring) - 0.4
    front = []
    if me.block and me.shop:
        for a, c, n, w in edges:
            m = Point((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
            far = m.distance(kerbs[me.block])
            if w > 1.8 and far < 5.0 and not blocks[me.block].contains(Point(m.x + n[0] * (far + 0.8), m.y + n[1] * (far + 0.8))) and not blocked(m.x + n[0], m.y + n[1], me):
                front.append((a, c, n, w, far))
        if front:
            z = max(g(*p) for a, c, *_ in front for p in (a, c)) + 0.02
    single = me.high < 6
    top = z + me.high
    style = me.style or list(STYLE)[int(rng.choice(7, p=[0.2, 0.17, 0.17, 0.14, 0.1, 0.12, 0.1]))]
    letter, mix = STYLE[style]
    letter = "wcykp"[int(rng.integers(5))] if style in ("초록 철창", "갈색 철창", "베란다") else letter
    tone = TONE[letter]
    codes, odds = list(mix), np.array(list(mix.values()), float)
    odds /= odds.sum()
    main = str(rng.choice(codes, p=odds))
    pick = lambda: main if rng.random() < 0.68 else str(rng.choice(codes, p=odds))
    # 길 쪽 위층은 보도 위로 나온다(측량도의 점선). 튀어나온 칸이 붙는 만큼 덜 내민다
    over, upper = {}, q
    if front:
        far = min(f[4] for f in front)
        jut = main[0] in JUTS
        o = max(0.0, min(1.45, far - 0.55 - (0.92 if jut else 0.0)))
        o = o if rng.random() < 0.85 else 0.0
        strips = [Polygon([a, c, (c[0] + n[0] * o, c[1] + n[1] * o), (a[0] + n[0] * o, a[1] + n[1] * o)]) for a, c, n, w, _ in front] if o > 0.2 else []
        for (a, c, n, *_), (a2, c2, n2, *_) in zip(front, front[1:] + front[:1]):  # 모퉁이
            if strips and len(front) > 1 and math.dist(c, a2) < 0.05:
                strips.append(Polygon([c, (c[0] + n[0] * o, c[1] + n[1] * o), (c[0] + (n[0] + n2[0]) * o, c[1] + (n[1] + n2[1]) * o), (c[0] + n2[0] * o, c[1] + n2[1] * o)]).convex_hull)
        if strips:
            upper = max(pieces(unary_union([q, *strips]).buffer(0.02, join_style="mitre").buffer(-0.02, join_style="mitre")), key=lambda k: k.area).simplify(0.05)
            for part in pieces(upper.difference(q)):
                lid(part, z + FLOOR0, "render", tuple(0.8 * t for t in tone))
                for t in shapely.constrained_delaunay_triangles(part).geoms:
                    pts = [(*p[:2], z + FLOOR0) for p in t.exterior.coords[:3]]
                    tri("render", pts, [p[:2] for p in pts], tuple(0.55 * t2 for t2 in tone), normal=(0, 0, -1))
    fronts = [(a, c) for a, c, *_ in front]
    for a, c, n, w in edges:  # 1층
        d = ((c[0] - a[0]) / w, (c[1] - a[1]) / w)
        if (a, c) in fronts:
            shopfront(me, a, d, n, w, z, low, tone)
        else:
            wall("rust_sheet" if single and me.high < 3.4 else "render", a, c, low, top if single else z + FLOOR0, n, tuple(0.8 * t for t in tone), True)
            m = ((a[0] + c[0]) / 2 + n[0] * 0.8, (a[1] + c[1]) / 2 + n[1] * 0.8)
            if w > 2.4 and not single and not me.shop and not blocked(*m, me):
                bays = max(1, round(w / 3.2))
                for k in range(bays):
                    cell("W", letter, letter, a, d, w * k / bays, w * (k + 1) / bays, z + 0.6, 2.9)
            elif w > 2 and me.shop and not blocked(*m, me) and rng.random() < 0.6:  # 뒷골목 문
                p = (a[0] + d[0] * w * 0.5, a[1] + d[1] * w * 0.5)
                put(["door_sheet", "home_door_iron", "home_door_bars"][int(rng.integers(3))], p[0] + n[0] * 0.02, p[1] + n[1] * 0.02, z, n)
    lid(upper, top, "footway", (0.62, 0.61, 0.58))
    if single:
        return
    floors = max(1, round((top - z - FLOOR0) / 2.95))
    step = (top - z - FLOOR0) / floors
    for a, c, n in sides(upper):
        w = math.dist(a, c)
        if w < 0.05:
            continue
        d = ((c[0] - a[0]) / w, (c[1] - a[1]) / w)
        m = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        wall("render", a, c, z + FLOOR0, top + 0.95, n, tone)
        slab("render", (*a, top), (*(np.array(d) * w), 0), (-n[0] * 0.14, -n[1] * 0.14, 0), UP * 0.95, tuple(0.92 * t for t in tone))
        facing = any(abs(d[0] * f[2][1] - d[1] * f[2][0]) > 0.97 and n[0] * f[2][0] + n[1] * f[2][1] > 0.97 and LineString(f[:2]).distance(Point(m)) < 1.8 for f in front)
        if facing or w > 2.2 and not blocked(m[0] + n[0] * 0.7, m[1] + n[1] * 0.7, me) and not blocked(m[0] + n[0] * 1.9, m[1] + n[1] * 1.9, me):
            if not facing and me.shop:  # 뒤쪽: 창과 환기 구멍만
                bays = max(1, round(w / 3.4))
                for i in range(floors):
                    for k in range(bays):
                        cell("WSSVBS"[int(rng.integers(6))], letter, letter, a, d, w * k / bays, w * (k + 1) / bays, z + FLOOR0 + step * i, step)
                continue
            if w < 1.6:
                continue
            bays = max(1, round(w / 3.2))
            flush = not me.shop
            for k in range(bays):
                for i in range(floors):
                    code = pick()
                    if flush and code[0] in "C" or not facing and code[0] in JUTS:
                        code = "W" + letter
                    cell(code[0], code[1], letter, a, d, w * k / bays, w * (k + 1) / bays, z + FLOOR0 + step * i, step)
            if facing:
                projecting(a, d, n, w, z, 0.92 if jut else 0.0)
    # 옥상의 판잣집, 물탱크, 안테나, 빨래
    flat = upper.buffer(-0.9)
    if flat.is_empty or flat.area < 14:
        return
    b = flat.bounds
    for _ in range(int(min(5, 1 + upper.area / 45))):
        x, y = float(rng.uniform(b[0], b[2])), float(rng.uniform(b[1], b[3]))
        if not flat.contains(Point(x, y)):
            continue
        n = [(0, 1), (0, -1), (1, 0), (-1, 0)][int(rng.integers(4))]
        roll = rng.random()
        if roll < 0.34 and me.high < 24:
            w, deep, h = float(rng.uniform(2.4, 5)), float(rng.uniform(2.2, 4)), float(rng.uniform(2.1, 2.6))
            hut = box(x - w / 2, y - deep / 2, x + w / 2, y + deep / 2).intersection(flat)
            for hut in pieces(hut)[:1]:
                tin = float(rng.uniform(0.45, 0.95))
                for a, c, m in sides(hut):
                    wall("rust_sheet" if tin > 0.6 else "render", a, c, top, top + h, m, (tin, tin, tin * 0.95))
                lid(hut.buffer(0.2, join_style="mitre"), top + h + 0.02, "rust_sheet", (tin * 0.9, tin * 0.85, tin * 0.8))
        else:
            put(["antenna", "antenna_cluster", "tank_steel", "tank_round", "roof_junk", "roof_garden", "laundry_poles", "antenna"][int(rng.integers(8))], x, y, top + 0.01, n)


for me in houses:
    build(me)
clear = shapely.STRtree([zone for _, zone, _ in rooms] + stairs)
outdoors = [o for o in outdoors if not len(clear.query(o[3], "intersects"))]  # 모퉁이 옆 가게의 문까지 비운다
for ware, spot, n, _ in outdoors:
    put(ware, *spot, n)

# 호텔: 붉은 갈색 벽에 어두운 창 띠(fl_96a7a83c의 오른쪽 위). 창의 나눔은 추정
*p, floors = conf["호텔"]
hotel = shapely.geometry.polygon.orient(poly(p), 1)
base = min(g(*q) for q in hotel.exterior.coords) - 0.3
CLAY, DARK = (0.34, 0.16, 0.10), (0.035, 0.03, 0.03)
top = base + 5.6 + (floors - 2) * 3.0
for a, c, n in sides(hotel):
    w = math.dist(a, c)
    d = np.array([(c[0] - a[0]) / w, (c[1] - a[1]) / w])
    wall("render", a, c, base, top + 1.2, n, CLAY, True)
    off = np.array(n) * 0.04
    wall("glass", a + d * 0.8 + off, c - d * 0.8 + off, base + 0.8, base + 4.4, n, DARK)
    for k in range(floors - 2):
        z = base + 5.9 + k * 3.0
        wall("glass", a + d * 0.6 + off, c - d * 0.6 + off, z, z + 1.7, n, DARK)
    bays = max(1, round(w / 3.8))
    for k in range(bays + 1):
        s = min(max(w * k / bays - 0.25, 0), w - 0.5)
        slab("render", (*(a + d * s), base + 5.4), (*(d * 0.5), 0), (*(np.array(n) * 0.22), 0), UP * (top - base - 5.0), CLAY)
lid(hotel, top + 0.02, "footway", (0.6, 0.58, 0.55))
plant = hotel.buffer(-7)
for part in pieces(plant)[:1]:
    for a, c, n in sides(part):
        wall("render", a, c, top, top + 4.5, n, CLAY)
    lid(part, top + 4.5, "footway", (0.6, 0.58, 0.55))

# --- 임시 시장: 길게 늘어선 함석지붕(fl_96a7a83c) --------------------------------------------
TIN = {"g": (0.30, 0.50, 0.42), "z": (0.66, 0.67, 0.66), "r": (0.62, 0.20, 0.13), "t": (0.24, 0.42, 0.42), "o": (0.72, 0.40, 0.16)}
eave = conf["시장"]["처마"]
SELL = ["crates_basins", "basket_pile", "sack_stack", "carton_stack", "barrel_red", "tub_blue", "counter_wood", "bench_fish", "crates_basins"]
MARKET = [  # 나물과 과일, 생선, 고기, 마른 식품, 옷과 신, 살림
    ["crates_basins", "basket_pile", "crates_basins", "sack_stack", "counter_wood"], ["bench_fish", "tub_blue", "crates_basins", "cold_store", "bench_fish"], ["bench_dumpling", "sausage_rack", "roast_window", "counter_wood"],
    ["herb_jars", "sack_stack", "candy_tins", "shop_shelves", "sacks_plastic"], ["shoe_rack", "wardrobe", "cartons_folded", "sewing_treadle", "carton_stack"], ["shop_shelves", "tub_blue", "barrel_red", "carton_stack", "basket_pile", "plant_pot"],
]
for x0, y0, x1, y1, color in conf["시장"]["지붕"]:
    m, tint = (x0 + x1) / 2, TIN[color]
    n = max(2, round((y1 - y0) / 7))
    ys = np.linspace(y0, y1, n + 1)
    for a, b in zip(ys, ys[1:]):
        for s, x in ((-1, x0 - 0.12), (1, x1 + 0.12)):
            pts = [(x, a, g(x, a) + eave), (m, a, g(m, a) + eave + 0.75), (m, b, g(m, b) + eave + 0.75), (x, b, g(x, b) + eave)]
            quad("rust_sheet", pts, [(a, 0), (a, 2), (b, 2), (b, 0)], tint, normal=(s * 0.4, 0, 1))
            quad("rust_sheet", [(p[0], p[1], p[2] - 0.03) for p in pts], [(a, 0), (a, 2), (b, 2), (b, 0)], tuple(0.4 * t for t in tint), normal=(-s * 0.4, 0, -1))
    for y in ys:
        for x in (x0 + 0.1, x1 - 0.1):
            pole((x, y, g(x, y) - 0.1), (x, y, g(x, y) + eave), 0.08, (0.35, 0.36, 0.34))
    stock = MARKET[int(rng.integers(len(MARKET)))]  # 한 지붕 아래에는 비슷한 것을 판다(추정)
    for y in np.arange(y0 + 1.1, y1 - 0.9, 2.05):
        for x, f in ((x0 + 0.25, (1, 0)), (x1 - 0.25, (-1, 0))):
            if rng.random() < 0.08 or any(abs(y - way) < 1.7 for way in (42.7, 66.3)):  # 지붕 줄 사이의 가로 통로는 비운다
                continue
            ware = stock[int(rng.integers(len(stock)))]
            p = (x - f[0] * bound(ware)[1], y)
            put(ware, *p, g(*p), f)
            barrier(footprint(ware, p, f), g(*p), min(bound(ware)[3], 1.4))
            counts["시장 자리"] += 1
            if rng.random() < 0.2:  # 사이에 세운 칸막이 천
                k, i = y + 1.0, int(rng.integers(6))  # 옷 파는 줄에는 옷을, 다른 줄에는 천을 건다
                kinds = ("stall_clothes", "stall_clothes_small") if "sewing_treadle" in stock else ("stall_curtain", "stall_curtain_canvas")
                put(kinds[i % 2], x + f[0] * 0.47, k, g(x + f[0] * 0.47, k), (0, 1 if i < 3 else -1))
        if int((y - y0) / 2.05) % 2 == 0:
            put("lamp_bulb", m, y, g(m, y) + eave + 0.72, (0, 1))

# --- 노점: 길가에 줄지은 천막(1982년 정사사진) ----------------------------------------------
stalls = 0
for row in conf["노점"]:
    line = LineString(row["줄"])
    for t in np.arange(1.0, line.length - 1, 2.35):
        if rng.random() < 0.18 or int(t) % 38 < 4:
            continue
        p = np.array(line.interpolate(t).coords[0])
        z = g(*p) - KERB
        half, deep, h, tint = 1.0, 0.95, 2.05 + float(rng.uniform(0, 0.3)), CANVAS[int(rng.integers(6))]
        f = row["쪽"]
        corner = lambda s, o, k: (p[0] + o * f, p[1] + s, z + k)
        for e, k in ((1, 1.0), (-1, 0.5)):
            quad("canvas", [corner(-half, -deep, h + 0.25), corner(half, -deep, h + 0.25), corner(half, deep, h - 0.1), corner(-half, deep, h - 0.1)], [(0, 0), (1, 0), (1, 1), (0, 1)], tuple(c * k for c in tint), normal=(0, 0, e))
        drop = tuple(c * 0.8 for c in tint)  # 천막 끝에 늘어진 자락
        for p0, p1, k, m in (((-half, -deep), (half, -deep), h + 0.25, (-f, 0)), ((-half, deep), (half, deep), h - 0.1, (f, 0))):
            quad("canvas", [corner(*p0, k), corner(*p1, k), corner(*p1, k - 0.32), corner(*p0, k - 0.32)], [(0, 0), (1, 0), (1, 1), (0, 1)], drop, normal=(*m, 0))
        for e in (-half, half):
            quad("canvas", [corner(e, -deep, h + 0.25), corner(e, deep, h - 0.1), corner(e, deep, h - 0.42), corner(e, -deep, h - 0.07)], [(0, 0), (1, 0), (1, 1), (0, 1)], drop, normal=(0, e, 0))
        for s in (-half + 0.05, half - 0.05):
            for o in (-deep + 0.05, deep - 0.05):
                quad("wood", [corner(s, o, 0), corner(s, o + 0.05, 0), corner(s, o + 0.05, h), corner(s, o, h)], [(0, 0), (0.05, 0), (0.05, 2), (0, 2)], (0.2, 0.15, 0.1), normal=(0, 1, 0))
        put(SELL[int(rng.integers(len(SELL)))], *corner(-0.35, 0, 0), (f, 0))
        put(["crates_basins", "basket_pile", "carton_stack"][int(rng.integers(3))], *corner(0.5, 0.1, 0), (f, 0))
        lo, hi = corner(-half + 0.1, -0.5, 0), corner(half - 0.1, 0.5, 1.0)
        for s0, s1 in (((lo[0], lo[1]), (lo[0], hi[1])), ((hi[0], lo[1]), (hi[0], hi[1])), ((lo[0], lo[1]), (hi[0], lo[1])), ((lo[0], hi[1]), (hi[0], hi[1]))):
            for v in ((*s0, z), (*s1, z), (*s1, z + 1), (*s0, z), (*s1, z + 1), (*s0, z + 1)):
                solid.extend(world(v))
        stalls += 1

# --- 공사 터 --------------------------------------------------------------------
fence(conf["가림막"], 2.3, mesh=False)
for (x0, y0), (x1, y1) in conf["도랑"]:  # 파 놓은 도랑 옆에 놓인 콘크리트 관
    d = np.array([x1 - x0, y1 - y0]) / math.dist((x0, y0), (x1, y1))
    n = np.array([-d[1], d[0]])
    for t in np.arange(0, math.dist((x0, y0), (x1, y1)) - 2.4, 2.6):
        p = np.array([x0, y0]) + d * t
        for q0, q1 in zip(np.linspace(0, math.tau, 9), np.linspace(0, math.tau, 9)[1:]):
            c = lambda q, s: (*(p + d * s + n * 0.35 * math.cos(q)), bare(*p) + 0.33 + 0.35 * math.sin(q))
            m = (q0 + q1) / 2
            quad("render", [c(q0, 0), c(q0, 2.4), c(q1, 2.4), c(q1, 0)], [(0, 0), (2.4, 0), (2.4, 0.3), (0, 0.3)], (0.75, 0.73, 0.68), True, (n[0] * math.cos(m), n[1] * math.cos(m), math.sin(m)))
for x, y, w, deep, turn, h in conf["공사_집"]:
    hut = shapely.affinity.rotate(box(x - w / 2, y - deep / 2, x + w / 2, y + deep / 2), turn, origin=(x, y))
    z = g(x, y)
    tint = [(0.7, 0.7, 0.66), (0.45, 0.55, 0.5), (0.72, 0.66, 0.5)][int(rng.integers(3))]
    for a, c, n in sides(hut):
        wall("rust_sheet", a, c, min(g(*a), g(*c)) - 0.4, z + h, n, tint, True)
        if math.dist(a, c) > 3 and n[1] < 0.5:
            m = ((a[0] + c[0]) / 2 + n[0] * 0.03, (a[1] + c[1]) / 2 + n[1] * 0.03)
            put("door_sheet", *m, z, n)
    lid(hut.buffer(0.25, join_style="mitre"), z + h, "rust_sheet", (0.55, 0.53, 0.5))
for x, y, w, d, h in MOUNDS[1:5]:  # 부순 콘크리트
    for _ in range(26):
        px, py = x + float(rng.normal(0, w * 0.5)), y + float(rng.normal(0, d * 0.5))
        s = float(rng.uniform(0.15, 0.6))
        a, e = float(rng.uniform(0, 3)), float(rng.uniform(-0.4, 0.4))
        slab("render", (px, py, bare(px, py) - 0.1), (s * math.cos(a), s * math.sin(a), s * e), (-s * 0.7 * math.sin(a), s * 0.7 * math.cos(a), 0), UP * s * 0.6, (0.7, 0.68, 0.62))
fence([(-26, 87), (-37, 100), (-39, 120), (-34, 136), (-24, 142)], 2.0)
fence([(-58, 43), (-58, -2.4), (-21, -6.8)], 2.2, gaps=[(-40, -4.6), (-38, -4.8)], mesh=False)
fence([(-22, 50), (-8, 42), (0, 34), (-3, 6), (-3, -8)], 2.2, mesh=False)

# --- 공원과 운동장 ----------------------------------------------------------------
def planted(shape, gap, height=1.0):
    """산울타리로 덮는다"""
    for part in pieces(shape):
        b = part.bounds
        for i, y in enumerate(np.arange(b[1] + 0.5, b[3], gap)):
            for x in np.arange(b[0] + (i % 2) * 0.9, b[2], 1.9):
                if part.buffer(-0.3).contains(Point(x, y)):
                    put("hedge", x + float(rng.uniform(-0.2, 0.2)), y + float(rng.uniform(-0.15, 0.15)), g(x, y) - float(rng.uniform(0.05, 0.3)), (0.1 * float(rng.normal()), -1))


for h in hedges:
    planted(h, 1.0)
for b in beds:  # 화단은 둘레에만
    planted(b.difference(b.buffer(-1.3)), 1.3)
for b in lawns:
    ribbon(LineString(b.exterior.coords), -0.08, 0.08, 0.1, "granite", (0.8, 0.8, 0.76), step=2.0)
for x, y, a, b in conf["공원"]["놀이터"]:  # 미끄럼틀과 그네. 모양은 추정
    z = g(x, y)
    for s in (-1.6, 1.6):
        for o in (-0.7, 0.7):
            pole((x + s, y + o, z), (x + s, y, z + 2.3), 0.07, (0.55, 0.12, 0.08))
    pole((x - 1.6, y, z + 2.3), (x + 1.6, y, z + 2.3), 0.07, (0.55, 0.12, 0.08))
    for s in (-0.7, 0.7):
        for o in (-0.2, 0.2):
            pole((x + s + o, y, z + 0.5), (x + s + o, y, z + 2.3), 0.015)
        slab("wood", (x + s - 0.25, y - 0.12, z + 0.46), (0.5, 0, 0), (0, 0.24, 0), UP * 0.04, (0.2, 0.12, 0.07))


def bench(x, y, d):
    z, d = g(x, y), np.array(d, float)
    s = np.array([-d[1], d[0]])
    for e in (-0.6, 0.6):
        slab("render", (*(np.array([x, y]) + d * (e - 0.08) - s * 0.18), z - 0.1), (*(d * 0.16), 0), (*(s * 0.36), 0), UP * 0.48, (0.82, 0.8, 0.74), True)
    slab("render", (*(np.array([x, y]) - d * 0.85 - s * 0.21), z + 0.38), (*(d * 1.7), 0), (*(s * 0.42), 0), UP * 0.08, (0.82, 0.8, 0.74), True)


for b in lawns:
    for t in np.linspace(0, 1, 5)[:-1]:
        p = b.buffer(0.7).exterior.interpolate(t, normalized=True)
        q = b.buffer(0.7).exterior.interpolate(t + 0.005, normalized=True)
        d = np.array([q.x - p.x, q.y - p.y])
        if garden.buffer(-1).contains(p) and not any(h.buffer(0.5).contains(p) for h in hedges + play):
            bench(p.x, p.y, d / np.linalg.norm(d))
c = [np.array(p) for p in park["농구장"]]
r, u = (c[1] - c[0]) / math.dist(c[1], c[0]), (c[3] - c[0]) / math.dist(c[3], c[0])
W, H = 15.0, 26.0
for k in range(4):  # 농구장 네 면(면의 수는 추정)
    o = c[0] + r * (2.0 + 17.8 * k) + u * 1.8
    stripes(o, r, u, [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0), (0, H / 2, W, H / 2), *arc(W / 2, H / 2, 1.8, 0, math.tau), *[s for y0, e in ((0, 1), (H, -1)) for s in [(W / 2 - 1.8, y0, W / 2 - 1.8, y0 + 5.8 * e), (W / 2 + 1.8, y0, W / 2 + 1.8, y0 + 5.8 * e), (W / 2 - 1.8, y0 + 5.8 * e, W / 2 + 1.8, y0 + 5.8 * e)]]])
    hoop(o + r * W / 2, u)
    hoop(o + r * W / 2 + u * H, -u)
fence([*map(tuple, c), tuple(c[0])], 3.0, [tuple(c[3] + r * 6), tuple(c[3] + r * 40), tuple(c[0] + r * 30), tuple(c[0] + r * 8)])
w0, w1, w2, w3 = map(np.array, park["서쪽_농구장"])
hoop((w1 + w2) / 2 - (w1 - w0) / np.linalg.norm(w1 - w0) * 1.5, (w0 - w1) / np.linalg.norm(w1 - w0))
hoop((w0 + w3) / 2 + (w1 - w0) / np.linalg.norm(w1 - w0) * 1.5, (w1 - w0) / np.linalg.norm(w1 - w0))
fence([tuple(w0), tuple(w1), tuple(w2), tuple(w3), tuple(w0)], 3.0, [tuple(w0 * 0.2 + w1 * 0.8), tuple(w2 * 0.6 + w3 * 0.4)])
f0, f1, f2, f3 = map(np.array, (park["축구장"][3], park["축구장"][2], park["축구장"][1], park["축구장"][0]))  # 남서, 남동, 북동, 북서
r2, u2 = (f1 - f0) / np.linalg.norm(f1 - f0), (f3 - f0) / np.linalg.norm(f3 - f0)
FW, FH = np.linalg.norm(f1 - f0) - 3, np.linalg.norm(f3 - f0) - 3
stripes(f0 + (r2 + u2) * 1.5, r2, u2, [(0, 0, FW, 0), (FW, 0, FW, FH), (FW, FH, 0, FH), (0, FH, 0, 0), (0, FH / 2, FW, FH / 2), *arc(FW / 2, FH / 2, 7, 0, math.tau), *[s for y0, e in ((0, 1), (FH, -1)) for s in ((FW / 2 - 11, y0, FW / 2 - 11, y0 + 11 * e), (FW / 2 - 11, y0 + 11 * e, FW / 2 + 11, y0 + 11 * e), (FW / 2 + 11, y0 + 11 * e, FW / 2 + 11, y0))]])
for v in (0, FH):
    o = f0 + (r2 + u2) * 1.5 + r2 * FW / 2 + u2 * v
    z = g(*o)
    for s in (-3.66, 3.66):
        pole((*(o + r2 * s), z), (*(o + r2 * s), z + 2.44), 0.12, (0.75,) * 3)
    pole((*(o - r2 * 3.7), z + 2.44), (*(o + r2 * 3.7), z + 2.44), 0.12, (0.75,) * 3)
fence([tuple(f0), tuple(f1)], 3.0)
fence([tuple(f3), tuple(f2)], 3.0)
gates = [(263, -11.5), (331, 91), (215.7, 62)]
for line in park["울타리"]:
    fence(line, 2.2, gates + [(228, -8)])
ditch = LineString(park["물길"])
for o in (-0.7, 0.7):
    ribbon(ditch, o - 0.12, o + 0.12, 0.03, "render", (0.75, 0.74, 0.7), step=4.0)
ribbon(ditch, -0.58, 0.58, 0.012, "iron", (0.05, 0.055, 0.05), step=4.0)
hut = shapely.geometry.polygon.orient(poly(park["변소"]), 1)
z = max(g(*p) for p in hut.exterior.coords)
for a, c2, n in sides(hut):
    wall("tilewall", a, c2, z - 1.2, z + 3.1, n, (0.85, 0.86, 0.82), True)
    wall("render", a, c2, z + 3.1, z + 4.0, n, (0.8, 0.8, 0.76))
    w = math.dist(a, c2)
    d = (np.array(c2) - a) / w
    if w > 5:
        for s in np.arange(1.5, w - 1.2, 2.6):
            p = np.array(a) + d * s + np.array(n) * 0.02
            wall("iron", p, p + d * 1.2, z + 2.2, z + 2.75, n, (0.05, 0.055, 0.05))
lid(hut, z + 4.0, "footway", (0.65, 0.64, 0.6))

# 약국과 산원의 울타리, 빈 공사 터의 가림막, 학교 마당, 삼각 화단
fence([*conf["약국터"]["둘레"], conf["약국터"]["둘레"][0]], 2.0, [(22.5, -23), (43, -71), (4, -70)])
fence([*conf["빈터"], conf["빈터"][0]], 2.4, mesh=False)
fence(conf["학교_마당"][:2] + conf["학교_마당"][3:] + conf["학교_마당"][:1], 2.6)
fence(conf["삼각_화단"][:4], 1.1)
for line in ([(-171, 60), (-168.8, 119.5), (-129, 120.5), (-129.5, 5)],):
    fence(line, 2.2, [(-169.6, 100)])
soil = poly(conf["빈터"]).buffer(-0.3)
lawn(soil, lambda x, y: g(x, y) + 0.03, "soil", 6.0, (2.3, 1.8, 1.3))
t = conf["트랙"]  # 학교 운동장의 달리기 트랙(1982년 정사사진)
cx, cy = t["가운데"]
stem = LineString([(cx, cy - t["곧은_길이"] / 2), (cx, cy + t["곧은_길이"] / 2)])
outer, inner = stem.buffer(t["반지름"], quad_segs=12), stem.buffer(t["반지름"] - 7.3, quad_segs=12)
wk = blocks["WK"]
ground(wk.difference(outer), "footway", 10.0, (0.95, 0.95, 0.92))
ground(outer.difference(inner).intersection(wk), "asphalt", 8.0, (1.0, 0.72, 0.62))
ground(inner, "soil", 8.0, (2.0, 1.7, 1.35))
for k in range(t["레인"] + 1):
    ribbon(LineString(stem.buffer(t["반지름"] - 1.22 * k, quad_segs=10).exterior.coords), -0.03, 0.03, 0.02, "paint", (0.6, 0.6, 0.56), step=4.0)
fence([(-186, 211), (-184.4, 176), (-184, 140), (-184.6, 130), (-190, 122), (-262, 121.6)], 2.6, [(-250, 121.7)])
for name in ("WG", "WI", "WH", "WJ"):  # 마당 담
    line = blocks[name].buffer(-2.6).exterior
    for a, b in zip(line.coords, line.coords[1:]):
        if abs(a[1] - b[1]) < 5 or max(a[0], b[0]) < -297:
            continue
        L = LineString([a, b])
        for s in np.arange(0, L.length - 3, 6.0):
            p, q = L.interpolate(s), L.interpolate(min(s + 6.0 - (1.6 if int(s / 6) % 3 == 0 else 0), L.length))
            m = Point((p.x + q.x) / 2, (p.y + q.y) / 2)
            if any(houses[h].shape.distance(m) < 0.8 for h in taken.query(m.buffer(2))):
                continue
            d = np.array([q.x - p.x, q.y - p.y])
            n = np.array([-d[1], d[0]]) / np.linalg.norm(d)
            slab("render", (p.x, p.y, min(g(p.x, p.y), g(q.x, q.y)) - 0.3), (*d, 0), (*(n * 0.18), 0), UP * 2.1, (0.72, 0.70, 0.63), True)

# --- 나무, 가로등, 소화전 -------------------------------------------------------------
crowns = 0
for x, y, high, spread in conf["나무"]:
    p = Point(x, y)
    if not land.contains(p) or any(houses[k].shape.distance(p) < 0.6 for k in taken.query(p.buffer(1.5))):
        continue
    kind = "tree_a" if high >= 7.5 and spread > 3 else "tree_b" if high >= 7 else "tree_c"
    z = bare(x, y) if works.contains(p) else g(x, y) - (KERB if road.contains(p) else 0)
    put(kind, x, y, z - 0.05, (math.cos(x * 3.1), math.sin(x * 3.1)))
    s = 0.16
    for a, b in (((-s, -s), (s, -s)), ((s, -s), (s, s)), ((s, s), (-s, s)), ((-s, s), (-s, -s))):
        for v in ((a, 0), (b, 0), (b, 2.2), (a, 0), (b, 2.2), (a, 2.2)):
            solid.extend(world((x + v[0][0], y + v[0][1], z + v[1])))
    crowns += 1
edges = unary_union([*kerbs.values(), LineString(conf["북쪽_턱"]), LineString(conf["성채쪽_턱"][0]), tri_bed.exterior])
lamps = []
for x, y in conf["가로등"]:
    p = Point(x, y)
    k = nearest_points(edges, p)[0]
    if not land.contains(p) or k.distance(p) > 6:
        continue
    pave = next((q for q in [*blocks.values(), city_side, tri_bed] if q.distance(k) < 0.02), None)
    v = np.array([p.x - k.x, p.y - k.y])
    if not pave.contains(p) or p.distance(k) > 1.0 or p.distance(k) < 0.3:  # 턱에서 0.5m 안쪽
        t0 = edges.geoms if hasattr(edges, "geoms") else [edges]
        q = Point(k.x, k.y).buffer(0.55).intersection(pave.buffer(-0.45))
        if q.is_empty:
            continue
        p = q.representative_point()
    if any(p.distance(o) < 5 for o in lamps):
        continue
    lamps.append(p)
    lamp_post(p.x, p.y, LineString([(k.x - 0.01, k.y), (k.x, k.y)]))
for x, y in conf["소화전"]:
    z = g(x, y)
    k = nearest_points(edges, Point(x, y))[0]
    w = math.dist((x, y), (k.x, k.y)) or 1
    put("hydrant", x, y, z, ((k.x - x) / w, (k.y - y) / w) if w > 0.05 else (0, -1))  # 큰 꼭지가 찻길을 본다
    barrier(box(x - 0.13, y - 0.13, x + 0.13, y + 0.13), z - 0.1, 1.0)

for name, q in blocks.items():  # 길가의 쓰레기
    if name.startswith("W") and name not in ("WA", "WB", "WC") or q.is_empty:
        continue
    ring = q.exterior
    litter(lambda: (lambda p: (p.x, p.y, g(p.x, p.y) + 0.014))(q.buffer(-float(rng.uniform(0.2, 2.2))).exterior.interpolate(float(rng.uniform(0, ring.length - 20)))), int(ring.length * 0.35), 0.05, 0.7)

# --- 걷는 길 --------------------------------------------------------------------
def level(x, y):
    if road.contains(Point(x, y)):
        return g(x, y) - KERB
    return bare(x, y) if works.contains(Point(x, y)) else g(x, y)


def walk(points):
    line = LineString(points)
    walks.append([[round(x, 3), round(y, 3), round(level(x, y), 3)] for x, y in line.segmentize(1.0).coords])


for name in conf["걷기"]["구획"]:  # 보도를 한 바퀴
    ring = blocks[name].buffer(-conf["걷기"]["턱에서"]).exterior.simplify(0.05)
    walk(ring.coords)
for line in conf["걷기"]["길"]:
    walk(line)
for (a, b), zone, placed in rooms[::conf["걷기"]["가게_간격"]]:  # 가게 문으로 들어갔다 나온다
    walks.append([[round(v, 3) for v in (*a[:2], level(*a[:2]))], [round(v, 3) for v in b]])
things = shapely.STRtree([o[3] for o in outdoors] + [q for _, _, placed in rooms for q in placed] + [p.buffer(0.12) for p in lamps])
shut = sum(any(things.geometries[k].intersection(zone).area > 0.001 for k in things.query(zone)) for zone in clear.geometries)
print("앞이 막힌 가게 문과 계단 입구", shut, "/", len(clear.geometries), "보도에 내놓은 물건", len(outdoors), "가게마다 놓은 물건", round(np.mean([len(p) for *_, p in rooms]), 1))
route = json.load(open("game/data/route.json"))
route["routes"] = [r for r in route["routes"] if r["kind"] != "around" or not r["id"].startswith("W")] + [{"id": f"W{i + 1:02d}", "kind": "around", "pts": p} for i, p in enumerate(walks)]
json.dump(route, open("game/data/route.json", "w"), ensure_ascii=False)
np.array(items, "<f4").tofile("game/data/around_south_facade.bin")
doors = [[[round(v, 2) for v in p[:2]] for p in q.exterior.coords[:-1]] for q in clear.geometries]  # 길가 물건(tools/dress)이 가게 문과 계단 입구를 막지 않게 알린다
made = save("around_south", many=many, doors=doors)
print(counts, "호텔 1 노점", stalls, "나무", crowns, "가로등", len(lamps))
print("삼각형", sum(made.values()), made, "외벽 칸", len(items), "소품", sum(map(len, many.values())), "충돌", len(solid) // 9, "걷는 길 m", round(sum(LineString(w).length for w in walks)))
