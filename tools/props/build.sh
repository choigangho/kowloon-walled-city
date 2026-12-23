#!/usr/bin/env bash
# 소품 모델을 다시 만들고 Godot에 들인다. 재질 그림까지 다시 그리려면 --textures 를 붙인다.
set -euo pipefail
cd "$(dirname "$0")/../.."
if [ "${1:-}" = --textures ]; then
  python3 tools/props/textures.py
  python3 tools/props/textures_indoor.py
  python3 tools/props/textures_rooms.py
  python3 tools/props/textures_facade.py
  python3 tools/props/textures_more.py
  python3 tools/props/roadside_art.py
fi
python3 tools/props/props.py
python3 tools/props/indoor.py
python3 tools/props/rooms.py
python3 tools/props/more.py
python3 tools/props/facade.py
python3 tools/props/south.py
python3 tools/props/roof.py
python3 tools/props/trees.py
python3 tools/props/north.py
python3 tools/props/doors.py
python3 tools/props/fronts.py
python3 tools/props/variety.py
python3 tools/props/signs_alley.py
python3 tools/props/roadside.py
rm -f game/.godot/imported/*.gltf-*  # .bin만 바뀌면 Godot이 알아채지 못해 예전 모양이 남는다
godot --headless --path game --import >/dev/null 2>&1
# 입체에 쓰는 그림이라 밉맵과 VRAM 압축을 켠다. 처음 들어온 그림에만 필요하다.
if grep -lq 'mipmaps/generate=false' game/props/tex/*.import; then
  sed -i 's/^mipmaps\/generate=false/mipmaps\/generate=true/; s/^compress\/mode=0/compress\/mode=2/; s/^detect_3d\/compress_to=1/detect_3d\/compress_to=0/' game/props/tex/*.import
  sed -i 's/^compress\/normal_map=0/compress\/normal_map=1/' game/props/tex/*_n.jpg.import
  godot --headless --path game --import >/dev/null 2>&1
fi
