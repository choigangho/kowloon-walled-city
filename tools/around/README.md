# 성채 주변 동네

동네마다 스크립트를 하나씩 둔다. 같은 파일을 여러 스레드가 고치지 않는다.

- 스크립트: `tools/around/<이름>.py`, 읽은 자리는 `data/around/<이름>.json`
- 결과: `tools/yamen/shapes.py`의 `save("around_<이름>")`이 만드는 `game/data/around_<이름>.json`, `.bin`, `_collide.bin`. `game/yamen/yamen.gd`가 이름이 `around_`로 시작하는 것을 모두 읽는다.
- 모양 함수: `shapes.py`의 `quad`, `tri`, `block`, `tube`, `tree`, `lawn`, `litter`, `place`를 불러 쓴다. 먼저 `setup({"원점": [0, 0], "동쪽_방향": [1, 0]})`을 부른다. 재질 이름은 `yamen.gd`의 `KINDS`와 `_material`에 있다.
- 경계: 東頭村道, 1층 가게와 간판, 美東樓, 쉼터와 사당은 `tools/street/build.py`가 만든다. 그 부분을 바꿔야 하면 성채 바깥 스레드에 알린다.
- 땅 높이: `tools/around/land.py`의 `g(x, y)`를 함께 쓴다. 성채 둘레(`data/street.json`의 `땅_둘레`) 안은 예전 값 그대로이고, 밖은 `data/ground_points_around.csv`의 표고점을 이어 구한다. 동네마다 측량도의 표고점을 이 표에 더한다. x -360~660, y -320~560까지 쓸 수 있다. 가파른 산과 비탈은 동네에서 따로 만들고 경계에서만 `g`에 맞춘다.
- 땅의 범위: 자기가 땅까지 만드는 다각형을 `data/around/<이름>.json`의 `땅`(다각형의 목록)에 적으면 `street/build.py`가 그 안의 바닥, 턱, 가로등, 나무, 울타리를 비운다. 경계에 놓인 턱은 동네 쪽에서 그린다.
- 길과 아파트 모양: `tools/street/parts.py`에 상자(`slab`), 쇠막대(`pole`), 바닥 띠(`ribbon`), 턱(`kerb`), 가로등(`lamp_post`), 울타리(`fence`), 난간 복도(`gallery`), 계단탑(`tower`)이 있다. `sys.path`에 `tools/street`를 넣고 불러 쓴다.
- 나무: `save(..., many={"tree_a": [[*world((x, y, g(x, y))), 방향], ...]})`처럼 자리만 적는다(`tree_a`, `tree_b`, `tree_c`, 2m 산울타리 `hedge`). `shapes.tree`는 한 그루가 2MB쯤 되어 여러 그루에는 쓰지 않는다. 줄기는 `solid`에 작은 상자를 넣어 막는다.
- 걷는 길: `route.json`에 `kind`가 `street`인 길은 `street/build.py`가 매번 지우고 다시 만든다. 주변 동네의 길은 `kind`를 `around`로 한다.
- 굽는 차례: `tools/bake.sh`에서 `street/build` 뒤. `land.py`는 굽지 않는다.
- 구운 파일은 커밋하지 않는다.
- 색: 꼭짓점 색은 0~1만 저장된다. 1보다 큰 값은 잘리므로 밝은 흙은 `clay`, 칠한 벽은 `painted`, 공사장 가림막은 `hoarding` 재질을 쓴다.
- 2층 이상 외벽: `game/data/around_<이름>_facade.bin`에 칸의 자리를 적으면 `game/facade/facade.gd`가 성채 외벽과 같은 창, 철창, 발코니로 그린다. 형식은 `facade.gd`의 `ITEM`과 같고, 쓰는 보기는 `south.py`의 `cell`에 있다.
- 먼 배경: `far.py`는 다른 동네의 `땅`을 읽어 그 바깥만 채운다. 동네의 `땅`을 바꾸면 `far.py`도 다시 굽는다. 결과 파일은 `around_`로 시작하지 않고(`far.json`, `far.bin`, `far_land.png`) `game/around/backdrop.gd`가 읽는다.
- 길가 물건: 동네 스크립트에 넣지 않고 `tools/dress/build.py`가 차까지 다 놓은 뒤에 한꺼번에 놓는다. 정한 자리와 성격은 `data/around/dress.json`. 걷는 길 0.5m, 가게 문과 계단 입구(`south.py`가 `doors`로 알려 줌), 차, 다른 물건을 피한다. 결과 `around_dress`는 다른 스크립트가 읽지 않는다.
