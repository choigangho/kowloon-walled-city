#!/usr/bin/env bash
# 원본(data/, tools/)에서 구운 파일을 순서대로 모두 다시 만든다. 하나라도 실패하면 멈춘다.
# 필요: numpy scipy shapely scikit-image pillow, Godot 4.8
set -euo pipefail
cd "$(dirname "$0")/.."
for s in graybox/plan facade/build alley/build interior/build roof/build yamen/build yamen/temple yamen/shrine yamen/shrine_west street/build; do
  t=$SECONDS; python3 "tools/$s.py"; echo "== $s $((SECONDS - t))초"
done
godot --headless --path game --import
