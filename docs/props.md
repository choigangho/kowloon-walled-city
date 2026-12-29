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
- 면 수: `Mesh(번호, fine=True)`로 만들면 둥근 관과 통, 5mm 넘게 깎은 모서리를 굵기에 맞춰 잘게 나눕니다. 진짜 원과의 틈이 0.4mm보다 작아지면 더 늘리지 않습니다. 골목과 겉면 소품은 이 방법으로 삼각형이 약 16% 늘었습니다. 멀리 있는 것은 Godot이 들여올 때 만든 간단한 모양으로 그립니다.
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

### 옥상 소품 둘째 묶음

철거 전 항공사진과 글을 보고 새로 만든 15종입니다. 목록과 근거는 [data/props_roof.csv](../data/props_roof.csv), 모델은 `tools/props/roof.py`가 만듭니다. 사진으로 확인한 것은 `poles_laundry`, `poles_pile`, `roof_weeds`, `planter_long`이고 치수는 모두 추정입니다.

- `antenna_parapet`, `antenna_blown`은 원점이 난간 안쪽 면이고 옥상 안쪽이 +z입니다.
- `plank_bridge`는 길이 1m라 틈에 맞춰 z로 늘여 씁니다. 부딪히는 바닥은 `tools/roof/build.py`가 따로 넣습니다.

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

## 집, 가게, 공장 소품 둘째 묶음

같은 가구와 기계가 여러 방에 되풀이되지 않도록 77종을 새로 만들었습니다. 집 안 34종, 가게 20종, 작은 공장 23종이고 색만 바꾼 것은 없습니다. 목록과 치수, 물건마다 근거는 [data/props_rooms.csv](../data/props_rooms.csv), 모델은 `tools/props/rooms.py`가 `homes.py`, `shops.py`, `works.py`, `photos.py`를 불러 만듭니다. 한 개만 다시 만들 때는 이름을 붙입니다(`python3 tools/props/rooms.py bed_iron`).

![견본 방 둘째 묶음](props_sets.jpg)

견본 방은 소품을 확인하려고 지어낸 배치입니다. 실제 방에는 `tools/interior/build.py`가 쓰임새별로 놓습니다.

![둘째 묶음 목록](props_rooms_b.jpg)

- 근거는 사진 12종, 도면 53종, 추정 12종입니다. 도면은 단면도에 그 물건이 있었다는 것만 확인했고 **모양은 추정**이라는 뜻입니다.
- 추정 12종: `closet_steel`, `cupboard_mesh`, `washer_tub`, `fan_stand`, `heater_gas`, `barber_chair_old`, `hair_dryer`, `roast_window`, `drinks_cooler`, `sausage_stuffer`, `dough_mixer`, `grinder_plastic`.
- 치수는 모두 추정입니다. 그림, 달력, 차림표, 포장의 글은 지어냈고 사진을 무늬로 쓰지 않았습니다.
- 묶음 소품은 자리를 넓게 씁니다. `table_round`, `eatery_table`은 의자까지 1.6m 사방, `roast_oven`, `press_wheel`, `paper_winder`는 1.5m 안팎이 필요합니다.

| 쓰는 곳 | 기존 소품 | 섞어 쓸 수 있는 새 소품 |
| --- | --- | --- |
| 침대 | `bed_bunk` | `bed_iron`, `bed_loft`, `bed_board`, `crib` |
| 옷장, 서랍장 | `wardrobe`, `tv_drawers` | `wardrobe_arch`, `closet_steel`, `chest_tall`, `cabinet_glass`, `tv_legs` |
| 부엌 | `kitchen_counter` | `kitchen_slab`, `kitchen_stand`, `cupboard_mesh`, `fridge_home` |
| 식탁 | `table_meal` | `table_round`, `table_tea`, `eatery_table` |
| 이발소, 치과 | `barber_chair`, `dentist_chair`, `dentist_unit` | `barber_chair_old`, `barber_station`, `hair_dryer`, `dentist_chair_drill`, `dentist_unit_round`, `medicine_cabinet` |
| 가게 | `counter_glass`, `shop_shelves`, `medicine_drawers` | `counter_wood`, `drinks_cooler`, `herb_jars` |
| 만두, 사탕 작업장 | `bench_dumpling`, `bench_candy`, `sack_stack` | `bench_wrap`, `bench_candy_long`, `sacks_plastic`, `shelf_ply` |
| 기계 | `press_plastic`, `noodle_machine` | `press_wheel`, `spinning_frame`, `paper_winder`, `dough_mixer`, `grinder_plastic` |

### 집, 가게, 공장 소품 셋째 묶음

방마다 같은 가구가 되풀이되어 보여서 188종을 더 만들었습니다(뒤에 더한 [실내 등](#실내-등) 47종은 따로 셉니다). 집 안 93종, 가게 46종, 작은 공장 49종이고 색만 바꾼 것은 없습니다. 목록과 치수, 근거는 [data/props_more.csv](../data/props_more.csv), 모델은 `tools/props/more.py`가 `homes_more.py`, `goods_more.py`, `shops_more.py`, `works_more.py`를 불러 만듭니다. 한 개만 다시 만들 때는 이름을 붙입니다.

![셋째 묶음 목록](props_more.jpg)

- **근거**: 사진으로 확인한 것은 없습니다. 기록 8종(`work_flowers`, `work_garment`, `vat_fishball`, `table_fishball`, `plungers_pile`, `press_rubber`, `loom_power`, `saw_table`)은 그런 공장이 있었다는 글만 확인한 것이고 나머지는 같은 때 홍콩에서 흔했던 물건으로 지어낸 추정입니다. 치수와 글, 그림, 포장은 모두 지어냈습니다.
- **놓는 법**: `tools/interior/catalog.py`에 서로 바꿔 쓸 수 있는 소품(`KIND`), 살림집 여덟 가지(`LIFE`), 가게와 공장의 차림(`SHOPS`)이 있습니다. 새 소품을 만들면 `KIND`의 알맞은 칸에 이름을 더합니다. 한 건물 안에서는 방마다 차례로 다른 것을 고르고, 한 방에는 되도록 같은 것을 두 번 놓지 않습니다.
- **둥근 면**: 방 안 소품(`indoor.py`, `rooms.py`, `more.py`)은 `Mesh(fine=True)`로 만듭니다. 진짜 원과의 틈이 0.4mm를 넘지 않을 만큼만 면을 늘리고, 큰 모서리는 몇 단으로 둥글립니다. 납작한 판과 가는 실은 그대로 둡니다.
- **창, 문, 하수관, 등**: 방과 계단실도 [종류를 늘린 셋째 묶음](#종류를-늘린-셋째-묶음)과 외벽 소품에서 돌려 씁니다. 방의 창 42종, 집 문 31종, 계단실 하수관 13종, 등 59종입니다. 방 안에서 보는 창이라 바깥으로 크게 튀어나온 철창과 에어컨 창은 뺐습니다. 어느 방에 무엇이 달렸는지는 모두 추정입니다. 하수관은 층마다 다른 것으로 이어지지만, 관이 둘인 것은 맨 위까지 같은 것을 씁니다.
- **집 문, 복도 등, 방의 창 고르기**: `tools/interior/build.py`는 자리와 거기 들어가는 종류만 먼저 적고, 맨 끝의 `scatter`가 `catalog.py`의 목록에서 가까이에 이미 쓴 모양을 피해 고릅니다. 그래서 같은 층 9m 안에는 같은 것이 없습니다. 둘레의 다른 물건이나 문짝에 걸치는 것은 고르지 않습니다. 새 창의 턱이나 선반이 창틀보다 넓으면 빛이 비칠 네모를 `GLOW`에 적습니다. 새 문을 만들면 `DOORS`와 `kit.gd`의 `SOLID`에 이름을 더합니다.

### 실내 등

![실내 등 27종](props_lights.jpg)

![복도 등 20종](props_hall_lamps.jpg)

`tools/props/lights_more.py`가 만드는 27종(천장 18종, 벽 9종)과 `tools/props/hall_more.py`가 만드는 복도 등 20종(천장 10종, 벽 10종)입니다. 복도는 좁아 천장 등은 폭 0.4m를 넘지 않게 했습니다. 목록은 위의 `props_more.csv`에 함께 있습니다. 모두 같은 때 흔했던 물건으로 지어낸 **추정**이고, 어느 방에 무엇이 달렸는지도 추정입니다.

- **빛**: 등마다 색과 세기가 다릅니다. 값은 `game/props/kit.gd`의 `LAMPS`에 있습니다. 방의 형광등은 자리에 따라 네 가지 흰빛 가운데 하나를 냅니다(`game/interior/interior.gd`의 `TUBES`).
- **그림자**: 전구가 여럿인 등도 빛은 하나만 냅니다. 그림자를 드리우는 빛이 가장 느리기 때문입니다.
- **놓는 법**: 집, 가게, 사무실, 공장, 복도마다 고르는 묶음이 다릅니다(`tools/interior/catalog.py`). 1.3m짜리 긴 등은 방에 맞게 돌려 달고, 머리에 걸리거나 벽에 닿으면 다음 것을 고릅니다.

### 공원 전시판의 사진으로 만든 것

九龍寨城公園 전시판에 철거 전 성채 안을 찍은 사진이 실려 있습니다(fl_783c841e, fl_f6e3110a). 여기서 모양을 확인해 6종을 새로 만들고 치과 의자를 고쳤습니다. 모델은 `tools/props/photos.py`에 있습니다. 사진 속 글자와 상표는 옮기지 않았고 치수는 사람과 견주어 어림한 추정입니다.

![사진으로 만든 소품](props_photos.jpg)

| 소품 | 사진에서 확인한 것 | 추정 |
| --- | --- | --- |
| `oven_deck` | 갈색 철판 오븐을 네 칸 쌓음, 칸마다 손잡이와 온도 손잡이 둘, 위의 빵 판, 기대 세운 검은 판 | 옆면과 뒷면, 전기식 |
| `bench_noodle` | 궤짝 같은 두꺼운 나무 작업대, 네모 양철통에 담은 국수 뭉치, 밀가루, 밑의 종이판 | 작업대 뒤쪽 |
| `mill_wet` | 깔때기, 뒤쪽 틀 위의 바퀴, 받침에 올린 넓은 대야, 붉은 호스 | 쌀을 가는 맷돌이라는 것, 맷돌 집의 모양 |
| `pots_burner` | 네 다리 화덕의 큰 솥 둘, 주걱, 여러 갈래 호스, 대나무 쟁반, 붉은 통 | 화구, 호스가 가스관이라는 것 |
| `dentist_unit_round` | 흰 기구대, 둥근 상판, 화면 달린 머리, 물 그릇, 세 다리 걸상 | 사진에서 잘린 등과 아래쪽 |
| `shelf_office` | 각목 기둥과 널빤지 선반, 붉은 신당 둘, 깡통, 형광등 칸, 붉은 아래쪽 | 신당 그림, 라디오 |
| `dentist_chair_drill`(고침) | 둥근 검은 등받이, 머리 받침 둘, 흰 틀과 검은 팔걸이 | 드릴 기둥(단면도의 꺾인 팔) |

- 빵집에는 `oven_brick`보다 `oven_deck`이 사진에 가깝습니다. `oven_brick`은 단면도에 불 때는 화덕이 있어 남겨 둡니다.
- `tools/interior/catalog.py`에 따라 방에 놓습니다. 놓는 곳은 빵집(`oven_deck`), 국수 공장(`bench_noodle`, `pots_burner`), 만두와 찐빵 작업장(`mill_wet`, `pots_burner`), 치과(`dentist_unit_round`), 부동산과 가게(`shelf_office`)입니다.

### 박물관 기록과 견준 크기

사진을 찾지 못한 소품은 박물관이 적어 둔 같은 종류 물건의 크기와 견주었습니다. 성채 물건도 홍콩 물건도 아니므로 크기가 그럴듯한지만 본 것이고, 근거 칸은 그대로 둡니다.

| 소품(폭×높이×깊이 m) | 견준 물건(m) | 결과 |
| --- | --- | --- |
| `hair_dryer` 0.53×1.59×0.77 | 1960년 무렵 미국 미용실용 0.56×1.32×0.56 | 높아서 1.41로 낮춤 |
| `barber_chair_old` 0.64×1.31×1.11 | 1940년 무렵 미국제 0.67×1.07×1.06 | 머리 받침 높이만큼 차이. 그대로 둠 |
| `dentist_chair_drill` 높이 1.97 | 1928년 독일제 기구대 높이 2.0 | 비슷함 |
| `washer_tub` 몸통 0.72×0.84×0.42 | 1962년 영국제 이조식 0.80, 0.48, 0.795(순서 표시 없음) | 비슷함 |
| `sewing_treadle` 0.92×1.08×0.83(걸상 포함) | 1900년 무렵 재봉틀 높이 1.02, 상판 0.965×0.48로 보임 | 비슷함 |
| `school_desk` 높이 0.72(두 명짜리) | 싱가포르 화교 학교 1950년 높이 0.68(한 명짜리) | 비슷함 |
| `cupboard_mesh` 0.79×1.59×0.47 | 싱가포르 1940~70년대 0.96, 0.52, 0.54(순서 표시 없음) | 기록은 낮은 장. 키 큰 장으로 남기되 추정 |

## 남쪽 구역의 가게와 공장 소품

한 곳에만 놓는 소품 9종입니다. 모델은 `tools/props/south.py`가 만들고 목록은 [data/props_south.csv](../data/props_south.csv)에 있습니다. 가게와 공장이 있었다는 것은 글에서 확인했고, **모양과 치수는 모두 추정**입니다.

| 소품 | 놓은 곳 |
| --- | --- |
| `front_barber`, `pole_barber` | 大井街 10번 이발소 |
| `store_hang` | 大井街 12번 식료품점 |
| `standpipe` | 우물 마당의 공동 수도 |
| `bench_rulers`, `timber_lean` | 大井街의 나무 자 공장 |
| `bench_fish`, `tank_hose` | 龍津路 58번 생선살 공장 |
| `candy_tins` | 西城路 12번 사탕 공장 |

## 골목 문, 창, 계량기 묶음

문 8종, 창 3종, 계량기 판 3종입니다. 목록과 근거는 [data/props_doors.csv](../data/props_doors.csv), 모델은 `tools/props/doors.py`가 만듭니다. 사진에서 모양을 확인한 것은 3종(WM031, WM019, GW17592)이고 나머지는 추정입니다. 골목 간판 60종은 `tools/props/signs_alley.py`와 [data/props_signs.csv](../data/props_signs.csv)에 있고 상호는 모두 지어냈습니다.

`tools/alley/build.py`의 `KIN`은 서로 바꿔 놓을 수 있는 무리입니다. 9m 안에 같은 모양이 있으면 무리에서 다른 것을 고릅니다. 새 문이나 창을 만들면 여기에 이름을 더합니다. 놓기 전에는 모델의 실제 크기로 옆 물건과 맞은편 벽에 겹치는지 보고, 들어가는 것 가운데서 고릅니다. 들어가는 것이 없으면 비워 둡니다. 맞은편 벽이 60cm 안인 틈에는 창을 달지 않습니다.

## 종류를 늘린 셋째 묶음

가까운 거리에서 같은 창과 배관이 되풀이되는 것을 줄이려고 224종을 더했습니다. 색이나 흠집만 바꾼 것은 넣지 않았고, 저마다 여는 법이나 짜임이 다릅니다. 목록과 근거는 [data/props_variety.csv](../data/props_variety.csv), `tools/props/variety.py`가 아래 여섯 파일의 모델을 만듭니다.

| 파일 | 종류 |
| --- | --- |
| `more_windows.py` | 창 27종(미닫이, 살 덧문, 유리 벽돌, 무늬 블록, 햇살 창살, 공장 창 등), 철창 13종 |
| `more_walls.py` | 에어컨 9종, 배관 12종과 관 끝 3종, 차양 7종, 빨래 받침 8종, 등 6종, 계량기와 배전함 5종, 우편함 2종, 환풍기와 벽 선반 등 7종 |
| `more_pipes.py` | 에어컨 10종, 굵은 오수관 9종, 가는 관과 전선 6종, 관 끝 7종. 골목에서 가장 자주 겹치던 것이라 더 늘림 |
| `more_lane.py` | 골목 문 9종, 집 문 5종(닫힌 것과 열린 것), 바닥 물건 24종 |
| `more_doors.py` | 집 문 19종(닫힌 것과 열린 것). 나무 봉을 끼운 미는 살문, 두 짝 문, 위아래로 나뉜 문, 둥근 창 문, 접히는 비닐 문, 무명 발, 골함석 문, 볼트 박은 철판 문, 레일 문 등. **모두 추정** |
| `more_panes.py` | 방 안쪽 벽의 창 12종. 선반을 댄 창, 가운데 축으로 도는 창, 둥근 창, 위아래로 미는 창, 세 단 젖힘창, 색유리 창, 테이프를 붙인 창, 널판 덧문 등. **모두 추정** |

사진에서 생김새를 본 것은 17종이고 207종은 추정입니다. **치수는 모두 추정**입니다. "바꿀 것" 칸에 적힌 소품과 같은 자리에 놓을 수 있습니다.

![새 집 문 19종](props_doors.jpg)

![방 안쪽 벽의 창 12종](props_panes.jpg)

굵은 하수관(`pipe_soil_*`)은 관 가운데가 같은 자리라 층마다 다른 것을 이어도 어긋나지 않습니다. 가는 관과 전선은 한 줄을 끝까지 같은 것으로 잇고, 벽으로 들어가는 끝에는 `pipe_tail` 무리를 씁니다.

## 머리 위 전선

모델 파일이 아니라 `game/props/wires.gd`가 그 자리에서 만듭니다. 구조가 다른 10종이고, 구역마다 쓰는 짝은 [data/wires.json](../data/wires.json)에서 정합니다. 맞닿은 골목은 첫 종류가 다르게 골라집니다.

| 종류 | 모양 | 근거 |
| --- | --- | --- |
| 엉킴 | 묶지 않고 던져 걸친 줄. 아래로 빠진 줄과 잘린 끝 | 사진 GW17592 |
| 벽줄 | 몇 가닥을 벽에 나란히 박고, 남은 길이가 늘어짐 | 전시판 골목 사진 fl_8ba95c76 왼쪽 벽 |
| 굵은줄 | 천장 밑을 곧게 지나는 굵은 줄 여러 가닥과 쇠 받침 | fl_8ba95c76 오른쪽 아래 |
| 부챗살 | 벽의 한 점에서 맞은편 여러 곳으로 갈라지는 가는 줄 | fl_8ba95c76 오른쪽 위 |
| 건널목 | 벽에서 벽으로 낮게 건너며 둥글게 감긴 줄. 흰 줄이 섞임 | 사진 WM031 가운데 |
| 감은줄 | 팽팽한 쇠줄에 얹어 가는 줄로 감음. 끝이 삐죽삐죽함 | 사진 fl_a3224d4c(바깥벽) |
| 동여맴, 처짐 | 끈으로 묶은 굵은 한 줄 / 고리마다 깊이 처진 줄 | 추정 |
| 호스 | 쇠 수도관에 묶은 물 호스 다발 | 추정 |
| 꼬임 | 흰 사기 애자에 건, 천으로 싼 두 줄 | 추정 |

**굵기, 가닥 수와 어느 구역에 어떤 종류가 있었는지는 모두 추정**입니다. 사진의 자리와 맞춘 곳은 큰 골목(엉킴) 하나뿐입니다. 종류를 더할 때는 `wires.gd`에 함수를, `wires.json`의 "종류"에 이름과 가닥 수를 더합니다.

## 1층 가게 안쪽

東頭村道 가게의 얕은 안쪽을 채우는 9종입니다. 진료소 뒷벽, 접수 칸막이, 기다리는 의자, 치과 의자와 기구대, 빙실의 칸막이 자리, 물 끓이는 곳, 빵 유리장, 쌀통, 슈퍼마켓 진열대입니다. 목록과 근거는 [data/props_fronts.csv](../data/props_fronts.csv), 모델은 `tools/props/fronts.py`에 있습니다. 뒷벽과 치과 의자는 사진 GW19655에서 모양을 확인했고, 나머지는 추정입니다. 업종마다의 차림은 `tools/street/build.py`의 `TRADE`가 정합니다.

## 주변 동네의 길가 소품

길가에 놓는 35종, 거리 이름판 14종, 임시 시장의 자리 사이에 세우는 옷 진열과 천 4종입니다. 목록과 근거는 [data/props_roadside.csv](../data/props_roadside.csv), 모델은 `tools/props/roadside.py`, 글씨와 표지 그림은 `tools/props/roadside_art.py`가 만듭니다. 아래 근거는 시장 4종을 뺀 것입니다. 16종은 철거 전 사진에서 모양을 보았고(건널목의 노란 공 등, 소화전, 배전함, 좌측통행 표지, 드럼통, 흰 쓰레기 봉투 등), 6종은 있었다는 글만 보았으며, 나머지 13종과 이름판의 모양은 추정입니다. **치수는 모두 추정**이고, 노선 번호와 상호는 지어냈습니다.

놓는 일은 `tools/dress/build.py`가 합니다. 자리를 정한 것(건널목 등, 정류장, 신호등, 우체통, 노점)은 `data/around/dress.json`에 적고, 나머지는 거리 성격(상가, 큰길, 단지, 마을)마다의 비율로 고릅니다. 같은 물건은 26m 안에 되풀이하지 않습니다.

시장의 `stall_clothes`, `stall_clothes_small`(걸린 옷), `stall_curtain`(빨강·하양·파랑 줄무늬 천), `stall_curtain_canvas`(풀빛 천)는 `tools/around/south.py`가 놓습니다. 줄무늬 천의 무늬만 사진 fl_2680fdaa에서 보았고 나머지는 추정입니다.
