#!/usr/bin/env bash
# analysis/q1-q3의 추출과 01_build.py를 마친 작업 폴더(KR_RAW)에서 정규화와 비교를 다시 계산함.
set -euo pipefail
M="$(cd "$(dirname "$0")" && pwd)"; : "${KR_RAW:?작업 폴더를 지정할 것}"
export KR_RAW KR_TOPIC="${KR_TOPIC:-$KR_RAW/topic.duckdb}" KR_DATA="${KR_DATA:-$KR_RAW/data}" PYTHONDONTWRITEBYTECODE=1; mkdir -p "$KR_DATA"
for f in 10_토픽쌍 11_피인용_결합 12_세부분야 13_세부분야_비교; do python3 "$M/4_토픽조합/$f.py"; done
for f in 19_선정과_결합수 20_정보량 21_앞선_S와_비교; do python3 "$M/5_집합크기_정규화/$f.py"; done
python3 "$M/6_저자수_기준/30_저자수_기준.py" main; python3 "$M/6_저자수_기준/30_저자수_기준.py" rob
