# 작업 규칙

- 참고 사진, 측량도 원본, 책·논문 그림은 커밋하지 않는다. 드라이브에만 둔다.
- 값에는 확인인지 추정인지 적고, 출처는 SOURCES.md에 더한다.
- 공식 측량도도 확정으로 보지 않는다. 구간을 만들 때 다른 연도 도면, 항공사진, 현장 사진과 비교해 차이를 `docs/crosscheck.md`에 적고, 고친 값은 `data/corrections.csv`에 넣는다.
- 비밀값과 개인 정보는 커밋하지 않는다. 파일은 하나하나 지정해 더한다.
- 보고는 짧고 쉬운 한국어로 한다.
- 커밋 작성자는 `choigangho <267498736+choigangho@users.noreply.github.com>`로 하고, 메시지 끝에 `Co-Authored-By: Claude <noreply@anthropic.com>`을 넣는다. 개인 이메일은 쓰지 않는다. 새로 받은 폴더에서는 `git config author.name`과 `git config author.email`을 먼저 정한다.

## 깃: 여러 스레드가 함께 작업할 때

- **원본만 올린다.** 자기 가지에는 `data/`, `tools/`, 스크립트, 문서, 새 소품(`game/props/`)만 커밋한다. 아래 구운 파일은 확인용으로 각자 구워 쓰되 커밋하지 않는다. 여러 가지가 함께 올리면 합칠 수 없고 저장소가 빠르게 커진다.
  - `game/data/` 전체, `game/alley/`의 그림(`.jpg`, `.png`), `data/city_heights.csv`, `data/graybox_floors.csv`, `data/facade_walls.csv`
- **구운 파일은 깃 관리 스레드가 올린다.** PR이 합쳐진 뒤 main에서 `tools/bake.sh`로 한꺼번에 굽고 보행 검사(`tools/graybox/walk.sh`)를 통과하고, 화면을 켜서 한 장 이상 찍어(`xvfb-run -a godot --path game --script res://tests/shots.gd -- 저장할폴더 zs01`) 오류 없이 끝까지 열리는지 본 뒤 커밋한다. 걷기 검사는 화면 없이 돌아 그리기 한도 오류를 잡지 못한다. 그래서 main의 원본이 구운 파일보다 잠시 앞설 수 있다. 최신 모습은 직접 구워서 본다.
- **이미 구운 파일을 커밋한 가지**는 합치기 전에 그 파일만 main 것으로 되돌린다: `git checkout origin/main -- game/data data/city_heights.csv data/graybox_floors.csv 'game/alley/*.jpg' 'game/alley/*.png'`. 구운 파일의 충돌은 손으로 풀지 않는다.
- **합치기**: 최신 `origin/main`을 자기 가지에 합치고, 바꾼 구간의 검사를 한 뒤 PR을 합친다. 글 파일(README, SOURCES, crosscheck)이 충돌하면 양쪽 내용을 모두 살린다.
- **이메일 확인**: 올리기 전에 `git log origin/main..HEAD --format='%an %ae %cn %ce'`로 작성자와 커미터가 모두 noreply 주소인지 본다. 커미터는 `git config user.name`과 `git config user.email`로 정한다.
- main 이력 다시 쓰기와 강제 푸시는 하지 않는다.
