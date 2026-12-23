#!/usr/bin/env bash
# 여러 몫으로 나눠 CPU 수만큼 동시에 걷는다. 하나라도 막히거나, 충돌체가 한도를 넘어 빠지면 실패로 끝난다.
# 특정 종류나 건물만 걸으려면 적는다: walk.sh home (stair, hall, home, link, alley, roof, yamen, temple), PARTS=1 walk.sh B404
cd "$(dirname "$0")/../.."; out=$(mktemp -d); parts=${PARTS:-16}
seq 0 $((parts - 1)) | xargs -P "$(nproc)" -I{} sh -c "timeout 900 godot --headless --fixed-fps 60 --path game --script res://tests/walk.gd -- {} $parts $* >$out/{} 2>&1"
grep -hE '막힘|닿음|몫|SCRIPT ERROR|Maximum number of' "$out"/* | uniq; ! grep -qE 'SCRIPT ERROR|Maximum number of' "$out"/* && [ "$(grep -h '^몫' "$out"/* | grep -c '실패 0,')" = "$parts" ]
