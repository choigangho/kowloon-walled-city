#!/usr/bin/env bash
# 네 몫으로 나눠 동시에 걷는다. 하나라도 막히면 실패로 끝난다.
cd "$(dirname "$0")/../.."; out=$(mktemp -d)
for i in 0 1 2 3; do timeout 280 godot --headless --fixed-fps 60 --path game --script res://tests/walk.gd -- $i 4 >"$out/$i" 2>&1 & done; wait
grep -hE '막힘|닿음|몫|SCRIPT ERROR' "$out"/* | uniq; ! grep -q 'SCRIPT ERROR' "$out"/* && [ "$(grep -h '^몫' "$out"/* | grep -c '실패 0,')" = 4 ]
