"""집, 가게, 공장 소품 셋째 묶음과 실내 등을 만든다.

python3 tools/props/more.py [이름 ...]  →  game/props/*.gltf 와 data/props_more.csv
모양은 homes_more.py, goods_more.py, shops_more.py, works_more.py, lights_more.py, hall_more.py에 있다. 기준점은 indoor.py와 같다.
근거: 기록(그런 일터나 물건이 성채에 있었다는 글만 확인), 추정(같은 때 홍콩에서 흔했던 물건으로 지어냄).
"""
import csv
import importlib
import importlib.util
import sys
import zlib
from multiprocessing import Pool

from mesh import Mesh
from parts import PROPS
from props import OUT, ROOT

for part in ("homes_more", "goods_more", "shops_more", "works_more", "lights_more", "hall_more"):
    if importlib.util.find_spec(part):
        importlib.import_module(part)
NAMES = [name for name, p in PROPS.items() if p["fn"].__module__.endswith("_more")]  # 부품을 빌려 온 앞 묶음은 뺀다

TAKEN = {r["이름"] for f in (ROOT / "data").glob("props*.csv") if f.name != "props_more.csv" for r in csv.DictReader(open(f, encoding="utf-8-sig")) if "이름" in r}
assert not TAKEN & set(NAMES), TAKEN & set(NAMES)


def make(name):
    p = PROPS[name]
    m = Mesh(zlib.crc32(name.encode()), fine=True)
    p["fn"](m)
    if p["press"]:
        m.press()
    lo, hi = m.bounds()
    wrong = [f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"] if p["mount"] in ("벽", "벽 앞") and lo[2] < -0.03 else []
    wrong += [f"{name}: 바닥에서 {lo[1]:.3f}"] if p["mount"] in ("바닥", "벽 앞") and abs(lo[1]) > 0.03 else []
    if not sys.argv[1:] or name in sys.argv[1:]:
        m.save(OUT, name)
    return [name, p["place"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]], wrong


def main():
    with Pool() as pool:
        done = pool.map(make, NAMES, chunksize=1)
    rows, wrong = [row for row, _ in done], sum((w for _, w in done), [])
    assert not wrong, wrong
    with open(ROOT / "data/props_more.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "쓰는 곳", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows), "가장 많은 것", sorted(((r[8], r[0]) for r in rows), reverse=True)[:8])


if __name__ == "__main__":
    main()
