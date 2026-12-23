"""집, 가게, 공장 소품 둘째 묶음을 만든다.

python3 tools/props/rooms.py [이름 ...]  →  game/props/*.gltf 와 data/props_rooms.csv
모양은 homes.py, shops.py, works.py, photos.py에 있다. 기준점은 indoor.py와 같다.
근거: 사진(모양 확인), 도면(『大図解 九龍城』 단면도에 있던 물건. 모양은 새로 만듦), 추정.
"""
import csv
import importlib
import sys
import zlib

from mesh import Mesh
from parts import PROPS
from props import OUT, ROOT

for part in ("homes", "shops", "works", "photos"):
    importlib.import_module(part)


def main():
    only, rows = sys.argv[1:], []
    for name, p in PROPS.items():
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        p["fn"](m)
        if p["press"]:
            m.press()
        lo, hi = m.bounds()
        if not only or name in only:
            m.save(OUT, name)
        rows.append([name, p["place"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert p["mount"] not in ("벽", "벽 앞") or lo[2] > -0.03, f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
        assert p["mount"] not in ("바닥", "벽 앞") or -0.03 < lo[1] < 0.03, f"{name}: 바닥에서 {lo[1]:.3f}"
    with open(ROOT / "data/props_rooms.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["이름", "쓰는 곳", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows), "가장 많은 것", sorted(((r[8], r[0]) for r in rows), reverse=True)[:5])


if __name__ == "__main__":
    main()
