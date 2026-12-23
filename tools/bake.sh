#!/usr/bin/env bash
# 원본(data/, tools/)에서 구운 파일을 순서대로 모두 다시 만든다. 하나라도 실패하면 멈춘다.
# 필요: numpy scipy shapely scikit-image pillow, Godot 4.8
set -euo pipefail
cd "$(dirname "$0")/.."
step() { local t=$SECONDS; "$@"; echo "== $* $((SECONDS - t))초"; }
alleys() {  # 골목 구역은 서로 기다릴 필요가 없어 두 곳씩 함께 굽는다. 15GB 메모리에서 셋 이상은 모자라 멈춘다
  python3 -c 'import json; print(*json.load(open("data/alley.json")), sep="\0", end="\0")' | xargs -0 -P2 -n1 python3 tools/alley/build.py
}
step python3 tools/graybox/plan.py
step alleys
for s in interior/build roof/build yamen/build yamen/temple yamen/shrine yamen/shrine_west facade/build street/build; do step python3 "tools/$s.py"; done
for s in tools/around/*.py; do  # 주변 동네. land.py는 함께 쓰는 땅 높이라 따로 굽지 않는다
  if [ -e "$s" ] && [ "$s" != tools/around/land.py ]; then step python3 "$s"; fi
done
step python3 tools/vehicles/build.py  # 길바닥을 다 구운 뒤에 차를 놓는다
step python3 tools/dress/build.py  # 차를 피해 길가 물건을 놓는다
step python3 tools/surface/place.py  # 벽의 얼룩과 붙임 종이. 골목과 실내를 다 구운 뒤에
godot --headless --path game --import
