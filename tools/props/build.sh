#!/usr/bin/env bash
# 소품 모델을 다시 만들고 Godot에 들인다. 재질 그림까지 다시 그리려면 --textures 를 붙인다.
set -euo pipefail
cd "$(dirname "$0")/../.."
[ "${1:-}" = --textures ] && python3 tools/props/textures.py
python3 tools/props/props.py
godot --headless --path game --import >/dev/null 2>&1
# 입체에 쓰는 그림이라 밉맵과 VRAM 압축을 켠다. 처음 들어온 그림에만 필요하다.
if grep -lq 'mipmaps/generate=false' game/props/tex/*.import; then
  sed -i 's/^mipmaps\/generate=false/mipmaps\/generate=true/; s/^compress\/mode=0/compress\/mode=2/; s/^detect_3d\/compress_to=1/detect_3d\/compress_to=0/' game/props/tex/*.import
  sed -i 's/^compress\/normal_map=0/compress\/normal_map=1/' game/props/tex/*_n.jpg.import
  godot --headless --path game --import >/dev/null 2>&1
fi
