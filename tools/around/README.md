# 성채 주변 동네

동네마다 스크립트를 하나씩 둔다. 같은 파일을 여러 스레드가 고치지 않는다.

- 스크립트: `tools/around/<이름>.py`, 읽은 자리는 `data/around/<이름>.json`
- 결과: `tools/yamen/shapes.py`의 `save("around_<이름>")`이 만드는 `game/data/around_<이름>.json`, `.bin`, `_collide.bin`. `game/yamen/yamen.gd`가 이름이 `around_`로 시작하는 것을 모두 읽는다.
- 모양 함수: `shapes.py`의 `quad`, `tri`, `block`, `tube`, `tree`, `lawn`, `litter`, `place`를 불러 쓴다. 먼저 `setup({"원점": [0, 0], "동쪽_방향": [1, 0]})`을 부른다. 재질 이름은 `yamen.gd`의 `KINDS`와 `_material`에 있다.
- 경계: 東頭村道, 1층 가게와 간판, 美東樓, 쉼터와 사당은 `tools/street/build.py`가 만든다. 그 부분을 바꿔야 하면 성채 바깥 스레드에 알린다.
- 땅과 높이: 높이는 `tools/around/ground.py`에서 함께 쓴다. 자기가 땅까지 만드는 범위는 `data/around/<이름>.json`의 `땅`에 적고, `street/build.py`가 그 안을 비운다. 이 틀은 동쪽 동네 스레드가 만든다.
- 걷는 길: `route.json`에 `kind`가 `street`인 길은 `street/build.py`가 매번 지우고 다시 만든다. 주변 동네의 길은 `kind`를 `around`로 한다.
- 굽는 차례: `tools/bake.sh`에서 `street/build` 뒤.
- 구운 파일은 커밋하지 않는다.
