# 소품

골목 소품은 아래에, 실내와 옥상 소품은 [여기](#실내와-옥상-소품), 사진대로 새로 만든 창·철창·발코니·문은 [맨 아래](#건물-겉면-소품)에 있습니다.

3단계 대표 골목에서 쓸 소품 41종입니다. 모두 코드로 만든 모델이며 사진을 무늬로 쓰지 않았습니다.

![견본 골목](props_alley.jpg)

견본 골목(`game/props/sample/alley.tscn`)은 소품을 확인하려고 지어낸 배치입니다. 실제 골목이 아닙니다.

![소품 목록](props.jpg)

## 쓰는 법

```gdscript
PropKit.place(self, "ac_window", Vector3(-0.9, 2.4, -5.0), 90.0)
PropKit.cables(self, Vector3(0.2, 3.0, 0), Vector3(0.3, 3.0, -4.0), 34, 0.2, 0.4)
PropKit.hose(self, PackedVector3Array([Vector3(0, 3.2, 0), Vector3(0, 3.1, -2), Vector3(0.1, 3.2, -4)]))
```

- 벽에 붙는 소품은 원점이 벽면이고 +Z가 골목 쪽입니다. 바닥 소품은 원점이 바닥 가운데입니다.
- 놓는 높이, 크기, 삼각형 수는 [data/props.csv](../data/props.csv)에 있습니다.
- 벽 소품은 높이 1.95m 아래에서 0.35m 넘게 튀어나오지 않습니다. 만들 때 자동으로 확인합니다.
- 다시 만들기: `tools/props/build.sh`. 재질까지 다시 그리려면 `--textures`를 붙입니다. NumPy, SciPy, Pillow와 글꼴 `fonts-arphic-ukai`, `fonts-noto-cjk-extra`가 필요합니다.
- 사진 찍기: `xvfb-run godot --path game --script res://props/sample/shots.gd -- 폴더 alley`(낱개는 `sheet`). GPU가 없어도 `mesa-vulkan-drivers`를 깔면 Mobile 렌더러로 찍힙니다.

## 확인한 것과 추정한 것

`data/props.csv`의 근거 칸은 세 가지입니다.

- **사진**: 모양을 철거 전 사진에서 확인했습니다. 치수는 사진을 보고 어림한 값이라 잰 값이 아닙니다.
- **기록**: 물건이 있었다는 글은 있고 모양은 추정입니다(전기 계량기, 물 나르던 깡통).
- **추정**: 근거를 찾지 못했습니다(수도 계량기, 백열전구, 철망 에어컨, 환풍기, 우편함, 토지신 자리, 작은 안내판).

간판의 글씨체, 흰 바탕에 검정·빨강, 층과 호수를 적는 방식은 사진을 따랐습니다. 상호는 지어냈고 실제 의사와 가게 이름은 쓰지 않았습니다.

## 실내와 옥상 소품

계단실·복도, 집 안, 작은 공장, 가게, 옥상에 놓을 53종입니다. 목록과 치수는 [data/props_indoor.csv](../data/props_indoor.csv), 모델은 `tools/props/indoor.py`가 만듭니다. 놓는 법은 골목 소품과 같습니다.

![견본 방](props_rooms.jpg)

견본 방(`game/props/sample/rooms.tscn`)도 소품을 확인하려고 지어낸 배치입니다. 찍을 때는 `shots.gd -- 폴더 rooms`를 씁니다.

![실내와 옥상 소품 목록](props_indoor.jpg)

- "벽 앞" 가구는 바닥에 놓고 뒷면이 벽(z=0)에 닿습니다. "천장" 물건은 원점이 천장입니다. `laundry_across`만 원점이 줄 높이입니다.
- 폭 1.1m 복도에는 깊이 0.3m 이내인 `shoe_rack`, `slippers`, `cartons_folded`, `dustpan_mop`, `umbrella_hooks`, `laundry_across`가 맞습니다. `bicycle`, `rubbish_heap`은 1층 입구나 옥상에 어울립니다.
- 근거는 사진 13종, 도면 33종, 기록 1종, 추정 6종입니다. **도면**은 『大図解 九龍城』 단면도에 그 물건이 있었다는 것만 확인하고 모양은 새로 만들었다는 뜻입니다. 그림을 옮겨 그리지 않았습니다.
- 치수는 모두 추정입니다. 상표와 달력 글자는 지어냈습니다.

## 건물 겉면 소품

창, 철창, 발코니, 에어컨, 배관, 문이 한두 종씩 수천 번 되풀이되어 보여서, 철거 전 사진에 찍힌 서로 다른 물건을 53종 새로 만들었습니다. 색만 바꾼 것은 없습니다. 목록과 치수, 물건마다 본 사진은 [data/props_facade.csv](../data/props_facade.csv), 모델은 `tools/props/facade.py`가 만듭니다.

![견본 벽](props_facade_wall.jpg)

견본 벽(`game/props/sample/facade.tscn`)은 소품을 확인하려고 지어낸 배치입니다. 찍을 때는 `shots.gd -- 폴더 facade`를 씁니다.

![겉면 소품 목록](props_facade.jpg)

아래 소품은 기존 소품과 기준점이 같아 이름만 바꿔 놓을 수 있습니다. 크기가 조금씩 다르니 좁은 자리는 CSV의 폭과 깊이를 먼저 봅니다.

| 기존 소품 | 바꿔 놓을 수 있는 새 소품 |
| --- | --- |
| `window_steel` | `win_cream`, `win_teal_open`, `win_board`, `win_rust`, `win_floral`, `win_lattice`, `win_louvre`, `win_ochre`, `win_ac` |
| 새 자리 | `win_wide_teal`, `win_wide_board`, `vent_blocks`, `antenna_wall`, `box_red` |
| `cage_window` | `cage_heart`, `cage_mesh`, `cage_lattice`, `cage_arch`, `cage_blue`, `cage_white`, `cage_shut`, `rack_plants` |
| `ac_window` | `ac_slots`, `ac_brown`, `ac_cross` |
| `pipe_soil` | `pipe_soil_wires`, `pipe_pair_slim`, `pipe_cross`, `pipe_soil_mended`, `cable_riser` |
| `home_door_*` | `home_door_perf`, `home_door_teal`, `home_door_bars`, `home_door_planks` |
| `home_open_*` | `home_open_perf`, `home_open_teal`, `home_open_bars`, `home_open_planks` |
| `gate_slat` | `gate_white` |
| `gate_scissor` | `gate_folded` |
| `shutter` | `shutter_brown` |
| `door_sheet` | `gate_leaf_dark` |
| `cage_balcony` | `balcony_heart`, `balcony_arch`, `balcony_tarp`, `balcony_room` |
| `railing` | `balcony_slab` |
| `laundry_poles` | `rack_shirts`, `rack_bare` |
| `awning_zinc` | `awning_stripe`, `awning_canvas`, `awning_long` |
| `lamp_tube` | `lamp_tube_short` |

- 배관 다섯 종은 한 층 높이(2.7m)라 위아래로 이어집니다. `pipe_cross`는 폭이 1.04m라 문과 창 옆에는 놓지 않습니다.
- 바깥으로 연 창(`win_teal_open`, `win_ac`, `win_wide_*`)은 0.45~0.53m 튀어나옵니다. 사람이 지나는 골목에서는 머리 위에만 답니다.
- 근거가 추정인 것은 고친 오수관과 집 문 네 가지(여닫은 모습까지 8종)입니다. 집 문은 사진에 찍힌 철문·창살·널을 집 문 크기에 맞춘 것입니다. 나머지 44종은 사진에서 모양을 확인했고, 치수는 모두 추정입니다.
- LOC_pmru06590~06592와 WM020은 폴 루돌프의 슬라이드로, 찍은 해가 1960~1980년으로만 적혀 있고 어느 면인지도 모릅니다. 1987년의 특정 건물 모습이라는 뜻은 아닙니다.
