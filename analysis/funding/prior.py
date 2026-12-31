"""세부 토픽 쌍의 상대적 희소성을 전 기간과 직전 3년 기준으로 계산함.

입력은 topic_pairs.py와 동일함. 순위 1·2에서 서로 다른 분야가 관측된
논문을 사용함. 본문의 대표 쌍 중 1·2순위에서도 5편 이상 관측한 쌍만 출력함.
values의 원소는 [관측 편수, 기대 편수, 상대적 희소성]임.
0번은 2010–2025년 전체임. 시점 t의 직전 3년은 t−2012번이며 t년은 제외함.
"""
import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path

import duckdb

HERE = Path(__file__).resolve().parent
YEARS = range(2010, 2026)
IDS = range(26)
LABELS = {
    "T10009": "치매·인지장애",
    "T10014": "식물 스트레스 반응·내성",
    "T10071": "골 건강·골다공증",
    "T10079": "나노입자 합성·응용",
    "T10116": "정자·고환 기능",
    "T10190": "대기질과 건강",
    "T10193": "관상동맥 중재·진단",
    "T10283": "난청·청각 재활",
    "T10294": "세포사멸 기전",
    "T10303": "광합성 기전",
    "T10338": "센서·에너지 수확 소재",
    "T10369": "미세·나노 전자기계 시스템",
    "T10433": "발암물질·유전독성 평가",
    "T10662": "초음파와 음파 전파",
    "T11048": "박테리오파지·미생물 상호작용",
    "T11231": "미생물 연료전지·환경 정화",
    "T11366": "탄성·재료 모델링",
    "T11419": "소재의 초분자 자기조립",
    "T11670": "욕창 예방·관리",
    "T12316": "기름 유출 탐지·저감",
}


def load(root, source):
    raw = (HERE.parents[1] / "data.js").read_text(encoding="utf-8").strip()
    atlas = json.loads(raw.removeprefix("window.ATLAS=").removesuffix(";"))
    en = {name: i for i, name in enumerate(atlas["en"])}
    ko = {name: i for i, name in enumerate(atlas["fields"])}
    with (HERE / "catalog.csv").open(encoding="utf-8-sig") as f:
        distant = {
            frozenset((ko[r["분야1"]], ko[r["분야2"]]))
            for r in csv.DictReader(f)
            if r["판정"] == "비인접"
        }
    assert len(distant) == 209
    annual = {y: Counter() for y in YEARS}
    with duckdb.connect(str(source), read_only=True) as db:
        db.execute(
            "set threads=1; set memory_limit='650MB'; set max_temp_directory_size='0B'"
        )
        fields = {
            t: en[a]
            for t, a in db.execute("select topic, field from topics").fetchall()
            if a in en
        }
        rows = db.execute(
            """
            select yr, t1, t2, count(*) from read_csv_auto(?)
            where s1 >= .10 and s2 >= .10 group by all
            """,
            [str(root / "base_works.csv")],
        ).fetchall()
        for y, x, z, n in rows:
            if x in fields and z in fields and fields[x] != fields[z]:
                annual[y][x, z] += n
    total = sum(annual.values(), Counter())
    assert sum(total.values()) == 109135
    for y, counts in [(0, total), *annual.items()]:
        cells = Counter()
        for (x, z), n in counts.items():
            cells[fields[x], fields[z]] += n
        assert cells == {
            (a, b): n for a, b, n in atlas["groups"][str(y * 100)]["pairs"]
        }
    # Estimate the null on the previous broad frame, then restrict display
    # to accepted, publicly reportable pairs supported on ranks 1 & 2.
    ranked = json.loads(
        (HERE / "topic_pairs.js").read_text().strip().split("=", 1)[1][:-1]
    )
    pairs = [
        (x, z)
        for x, z, n, _ in ranked["groups"]["0"]["rows"]
        if total[x, z] + total[z, x] >= 5
    ]
    assert len(pairs) == 8 and all(t in LABELS for p in pairs for t in p)
    return fields, pairs, annual, total


def fitted(observed):
    """대각선 0을 유지하고 순위별 분야 주변합을 맞춤."""
    rows = list(map(sum, observed))
    cols = list(map(sum, zip(*observed)))
    expected = [[float(a != b) for b in IDS] for a in IDS]
    for _ in range(500):
        for a in IDS:
            factor = rows[a] / sum(expected[a]) if rows[a] else 0
            expected[a] = [value * factor for value in expected[a]]
        for b in IDS:
            factor = cols[b] / sum(row[b] for row in expected) if cols[b] else 0
            for row in expected:
                row[b] *= factor
        if max(abs(sum(expected[a]) - rows[a]) for a in IDS) < 1e-8:
            break
    else:
        raise ValueError("기대 편수의 반복비례적합이 수렴하지 않음")
    for b in IDS:
        assert expected[b][b] == 0
        assert abs(sum(row[b] for row in expected) - cols[b]) < 1e-8
    return expected


def series(counts, fields, pairs):
    table = [[0] * len(IDS) for _ in IDS]
    first, second = Counter(), Counter()
    for (x, z), n in counts.items():
        first[x] += n
        second[z] += n
        table[fields[x]][fields[z]] += n
    expected = fitted(table)
    rows, cols = list(map(sum, table)), list(map(sum, zip(*table)))
    r = {x: n / rows[fields[x]] for x, n in first.items()}
    c = {z: n / cols[fields[z]] for z, n in second.items()}

    # 각 분야 블록에서 두 점유율의 곱으로 배분함. 같은 분야 블록은 전부 0임.
    # 모든 토픽의 행·열 주변합을 블록별 합으로 검증함. 빈 순위의 점유율은 0임.
    rm, cm = Counter(), Counter()
    for x in r:
        rm[fields[x]] += r[x]
    for z in c:
        cm[fields[z]] += c[z]
    for x, n in first.items():
        margin = r[x] * sum(expected[fields[x]][b] * cm[b] for b in IDS)
        assert abs(margin - n) < 1e-7
    for z, n in second.items():
        margin = c[z] * sum(expected[a][fields[z]] * rm[a] for a in IDS)
        assert abs(margin - n) < 1e-7

    def directed(x, z):
        return expected[fields[x]][fields[z]] * r.get(x, 0) * c.get(z, 0)

    result = {}
    for x, z in pairs:
        n = counts[x, z] + counts[z, x]
        e = directed(x, z) + directed(z, x)
        result[x, z] = [n, round(e, 7), round(math.log2((e + 5) / (n + 5)), 6)]
    return result


def build(root, source):
    fields, pairs, annual, total = load(root, source)
    windows = [series(total, fields, pairs)]
    for t in range(2013, 2026):
        pooled = sum((annual[y] for y in range(t - 3, t)), Counter())
        windows.append(series(pooled, fields, pairs))
    return {
        x
        + ","
        + z: {"names": [LABELS[x], LABELS[z]], "values": [w[x, z] for w in windows]}
        for x, z in pairs
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    data = build(args.input, args.source)
    payload = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    (HERE / "prior.js").write_text(
        "window.pairPrior=" + payload + ";\n", encoding="utf-8"
    )
    print("연도별 1·2순위 원표 및 14개 기간 토픽별 주변합 검산 완료")
