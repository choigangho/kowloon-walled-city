# 작업 규칙

- 참고 사진, 측량도 원본, 책·논문 그림은 커밋하지 않는다. 드라이브에만 둔다.
- 값에는 확인인지 추정인지 적고, 출처는 SOURCES.md에 더한다.
- 공식 측량도도 확정으로 보지 않는다. 구간을 만들 때 다른 연도 도면, 항공사진, 현장 사진과 비교해 차이를 `docs/crosscheck.md`에 적고, 고친 값은 `data/corrections.csv`에 넣는다.
- 비밀값과 개인 정보는 커밋하지 않는다. 파일은 하나하나 지정해 더한다.
- 보고는 짧고 쉬운 한국어로 한다.
- 커밋 작성자는 `choigangho <267498736+choigangho@users.noreply.github.com>`로 하고, 메시지 끝에 `Co-Authored-By: Claude <noreply@anthropic.com>`을 넣는다. 개인 이메일은 쓰지 않는다. 새로 받은 폴더에서는 `git config author.name`과 `git config author.email`을 먼저 정한다.
