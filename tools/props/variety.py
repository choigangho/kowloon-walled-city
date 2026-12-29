"""창, 철창, 문, 벽과 골목 물건의 종류를 늘린 셋째 묶음.

python3 tools/props/variety.py [이름 ...]  →  game/props/*.gltf 와 data/props_variety.csv
모델은 more_windows.py, more_walls.py, more_lane.py, more_pipes.py, more_doors.py, more_panes.py에 있다. "바꿀 것" 칸의 소품과 같은 자리에 놓을 수 있다.
색만 바꾼 것은 없다. 치수는 모두 추정이다. 근거는 props_facade.csv와 같다.
"""
import csv
import sys
import zlib

import facade
from mesh import Mesh
from props import OUT, ROOT

facade.PROPS.clear()
import more_windows  # noqa: E402,F401
import more_walls  # noqa: E402,F401
import more_lane  # noqa: E402,F401
import more_pipes  # noqa: E402,F401
import more_doors  # noqa: E402,F401
import more_panes  # noqa: E402,F401


def main():
    only, rows = sys.argv[1:], []
    for name, p in facade.PROPS.items():
        if only and name not in only:
            continue
        m = Mesh(zlib.crc32(name.encode()), fine=True)
        p["fn"](m)
        if p["mount"] == "바닥":  # 원점이 정확히 바닥 가운데에 오게 옮겨 다시 만든다
            lo, hi = m.bounds()
            m = Mesh(zlib.crc32(name.encode()), fine=True)
            with m.at((-(lo[0] + hi[0]) / 2, 0, -(lo[2] + hi[2]) / 2)):
                p["fn"](m)
            m.press()
        lo, hi = m.bounds()
        m.save(OUT, name)
        rows.append([name, p["swap"], p["mount"], p["y"], *(f"{v:.2f}" for v in hi - lo), "예" if p["solid"] else "아니오", m.triangles(), p["basis"], p["note"]])
        assert p["mount"] == "바닥" or name.startswith("home_open") or lo[2] > -0.03, f"{name}: 벽 속으로 들어감 {lo[2]:.3f}"
        print(name, *(f"{v:.2f}" for v in (*lo, *hi)), m.triangles())
    if only:
        return  # 목록은 전부 만들 때만 새로 쓴다
    with open(ROOT / "data/props_variety.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["이름", "바꿀 것", "붙는 곳", "놓는 높이_m", "폭_m", "높이_m", "깊이_m", "부딪힘", "삼각형", "근거", "설명"])
        w.writerows(rows)
    print(len(rows), "종, 삼각형", sum(r[8] for r in rows))


if __name__ == "__main__":
    main()
