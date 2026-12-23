# 차

1980년대 홍콩 거리의 차 12종을 성채 둘레 길과 동쪽, 남쪽, 서쪽, 북쪽 동네에 약 750대 세웠다. 지금은 모두 서 있고, 나중에 차로를 따라 움직일 수 있게 나눠 두었다.

![차 12종](vehicles.jpg)

![東頭村道](vehicles_street.jpg)

## 차를 더 놓으려면

`data/street.json`이나 `data/around/<동네>.json`에 아래 항목을 적고 `python3 tools/vehicles/build.py`를 실행한다. 좌표는 다른 자료와 같다(x 동쪽, y 북쪽, m).

| 항목 | 형식 |
| --- | --- |
| `차_자리` | `[[x, y, 방향, 종류], ...]`. x, y는 차 가운데. 방향은 도, 동쪽이 0이고 반시계 방향 |
| `차로` | `{이름: [[x, y], ...]}`. 진행 방향 순서로 적는다 |
| `달리는_차` | `[[차로 이름, 차로 처음부터의 거리, 종류], ...]` |

- 종류: `taxi`, `taxi_small`, `sedan`, `hatch`, `van`, `van_police`, `lorry_canvas`, `lorry_open`, `lorry_box`, `lorry_paper`, `minibus`, `bus`. `car`(승용차를 번갈아), `lorry`(짐차를 번갈아), `covered`(천막 짐차)로 적어도 된다.
- 홍콩은 좌측통행이다. 차는 왼쪽 턱에 붙여 세운다.
- 높이와 기울기는 길바닥의 충돌 면에서 찾는다. 다른 차와 겹치거나, 벽이나 가로등에 닿거나, 보행 검사가 걷는 바깥 길(`route.json`의 `street`, `around`)을 막으면 앞뒤로 2.5m까지 옮겨 본다. 그래도 안 되면 놓지 않고 알린다. 길바닥을 먼저 구워야 한다.
- 색은 종류마다 차례로 바뀐다.

## 만드는 법

- `tools/vehicles/models.py [이름 ...]`: 차체를 계산해서 `game/vehicles/*.gltf`로 만든다. 크기와 근거는 `data/vehicles.csv`에 있다.
- `tools/vehicles/art.py`: 번호판과 글씨 그림. 상호, 광고, 번호는 모두 지어냈다.
- 낱개로 찍기: `xvfb-run godot --path game --script res://vehicles/shots.gd -- 폴더 taxi,bus 35,215`
- 거리 시점: `game/tests/views.json`의 `car_row`, `car_truck`, `car_taxi`, `car_bus`, `car_above`, `car_lot`, `car_lot_above`, `car_estate`, `car_south`, `car_south_lane`, `car_west`, `car_north`, `car_north_hill`

## 나중에 움직이려면

- 차마다 `AnimatableBody3D`이고 바퀴 네 개가 따로 나뉘어 있다. `Vehicles.roll(차, 굴린 각도, 꺾은 각도)`가 바퀴를 돌린다. 굴린 각도는 간 거리를 meta `radius`로 나눈 값이다.
- `game/data/vehicles.json`의 `lanes`에 차로가 2m 간격의 점으로 들어 있고, 길 위의 차에는 meta `lane`과 `along`(처음부터의 거리)이 있다.

## 근거

- **확인**: 북쪽 턱에 천막 짐차와 승합차가 줄지어 서고, 택시와 빨간 상자 짐차, 소형버스가 지나는 모습(GW22835, GW22836, fl_bc1fcfc1). 빨간 이층버스(WM017). 택시의 빨간 몸과 은색 지붕, 앞이 희고 뒤가 노란 번호판, 소형버스의 빨간 띠와 초록 띠(글).
- **추정**: 차 하나하나의 자리와 종류, 주변 동네 찻길의 차 간격(약 20~100m)과 이층버스가 다니는 길(賈炳達道, 聯合道, 衙前圍道, 東正道, 樂善道, 북쪽의 큰길), 차로의 위치, 사진에 한쪽만 나온 차의 반대쪽 모습, 짐, 사진에 없는 색, 이층버스의 너비와 높이. `lorry_open`은 사진에서 뚜렷이 확인하지 못했다.
