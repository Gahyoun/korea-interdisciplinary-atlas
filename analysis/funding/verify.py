"""Check the published tables without access to the underlying records."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(encoding="utf-8-sig") as fh:
        return list(csv.reader(fh))[1:]


def load(path, name):
    text = path.read_text(encoding="utf-8").strip()
    prefix = "window." + name + "="
    assert text.startswith(prefix) and text.endswith(";")
    return json.loads(text[len(prefix) : -1])


data = load(HERE / "summary.js", "fundingSummary")
home = load(HERE.parent.parent / "distinct.js", "ATLAS")
pairs = {frozenset((a, b)): reason for a, b, g, h, reason, *_ in data["catalog"]}
assert len(pairs) == 325
assert list(pairs.values()).count("비인접") == 209
assert list(pairs.values()).count("인접 예외") == 11
for name, expected in [("재료과학", "같은 분야군"), ("공학", "같은 분야군"), ("의학", "비인접")]:
    assert pairs[frozenset(("물리·천문학", name))] == expected
assert (
    sum(
        int(n)
        for more, kind, n in read("case.csv")
        if more == "없음" and kind in ("인접", "단일")
    )
    == 565
)
assert sum(int(n) for more, kind, n in read("case.csv")) == 573
assert (
    sum(
        int(n)
        for more, kind, n in read("case.csv")
        if more == "있음" and kind in ("세부 제외", "융복합")
    )
    == 8
)
detail = load(HERE / "topic_pairs.js", "topicPairs")
assert set(detail["groups"]) == set(home["groups"])
screening = {r[0]: list(map(int, r[1:])) for r in read("screening.csv")}
all_pairs = detail["groups"]["0"]
evidence = read("similarity.csv")
assert evidence[0][1:3] == ["T10063", "T10920"]
assert list(map(int, evidence[0][9:12])) == [1, 2, 188]
assert all(min(map(int, row[9:11])) > 117 for row in evidence[1:])
assert [(row[1], row[2], int(row[11])) for row in evidence[1:]] == [
    (a, b, n) for a, b, n, *_ in all_pairs["rows"]
]
assert screening["분야군 판정"][1] == sum(r[2] + r[9] for r in data["allYears"])
assert screening["토픽명과 제목 검토 후"][1:] == [
    all_pairs["n"],
    all_pairs["k"],
    len(all_pairs["rows"]),
]
for code, group in detail["groups"].items():
    assert group["n"] == home["groups"][code]["m"]
    assert all(
        a < b and (a, b) != ("T10063", "T10920") and n >= 5
        for a, b, n, *_ in group["rows"]
    )
    assert group["other"] + sum(row[2] for row in group["rows"]) == group["n"]
for stem in ("catalog", "baseYears", "allYears"):
    assert read(stem + ".csv") == [
        ["" if v is None else str(v) for v in row] for row in data[stem]
    ]
assert len(home["groups"]) == 153
for g in home["groups"].values():
    assert sum(n for a, b, n in g["pairs"]) == g["m"]
    for a, b, n in g["pairs"]:
        assert pairs[frozenset((home["fields"][a], home["fields"][b]))] == "비인접"
    assert g["n"] >= g["el"] >= g["m"] >= g["m20"]
for y, n, d, near, one, na, rare, old, both, omitted in data["allYears"]:
    group = home["groups"][str(y * 100)]
    assert group["m"] == d and n == group["n"] == d + near + one + na + omitted
    assert both <= min(old, d) and rare <= d
assert sum(r[2] for r in data["allYears"]) == home["groups"]["0"]["m"]
assert sum(r[2] + r[9] for r in data["allYears"]) == 26710
assert [sum(r[i] for r in data["allYears"]) for i in (3, 4, 5)] == [89832, 758370, 173]
assert sum(r[1] for r in data["allYears"]) == home["groups"]["0"]["n"] == 875085
assert (
    sum(r[7] for r in data["allYears"]) == sum(r[5] for r in data["catalog"]) == 109135
)
assert sum(r[8] for r in data["allYears"]) <= 25339
assert sum(r[2] - r[8] for r in data["allYears"]) <= 1371
main = [r for r in data["basic"] if r["kind"] == "융복합"]
prior = [r for r in data["field_only"] if r["kind"] == "융복합"]
assert [sum(r[key] for r in prior) for key in ("n", "reg", "verified")] == [
    10607,
    5260,
    3467,
]
assert sum(r["n"] for r in data["field_only"]) == 356997
assert sum(r["n"] for r in data["basic"]) == 356997 - 10607 + data["counts"][4]
assert sum(r["n"] for r in main) == data["counts"][4]
assert data["counts"][3] == sum(r[2] for r in data["allYears"] if 2016 <= r[0] <= 2023)
assert [sum(r[i] for r in data["series"]) for i in (1, 2, 3)] == [
    sum(r[key] for r in main) for key in ("n", "reg", "verified")
]
assert sum(r["projects"] for r in main) >= data["amounts"][0] >= data["amounts"][1]
assert [r for r in data["basic"] if r["kind"] != "융복합"] == [
    r for r in data["field_only"] if r["kind"] != "융복합"
]
for a, b in zip(main, prior):
    assert a["base"] == b["base"] and all(
        a[k] <= b[k] for k in ("n", "reg", "verified", "projects")
    )
for r in data["basic"]:
    assert (
        sum(
            n for _, b, k, n, _ in data["baseYears"] if (b, k) == (r["base"], r["kind"])
        )
        == r["projects"]
    )
assert all(m is None if n < 10 else m > 0 for y, b, k, n, m in data["baseYears"])
rows = read("summary.csv")
assert len(rows) == 9 * 12
for key, base, kind, *values in rows:
    (r,) = [r for r in data[key] if (r["base"], r["kind"]) == (base, kind)]
    assert [
        r[x] for x in ("n", "reg", "verified", "projects", "q1", "median", "q3")
    ] == [int(v) if v else None for v in values]
    assert r["n"] >= r["reg"] >= r["verified"] >= 0
    assert (
        r["q1"] <= r["median"] <= r["q3"]
        if r["projects"] >= 10
        else r["median"] is None
    )
contrasts = read("contrast.csv")
assert len(contrasts) == 32
assert len({tuple(row[:3]) for row in contrasts}) == len(contrasts)
for rule in ("old_rule", "field_rule", "new_rule", "strict_rule"):
    values = [row for row in contrasts if row[0] == rule]
    assert len(values) == 8
    for i in (3, 4):
        assert int(values[0][i]) - int(values[1][i]) == 56018
    for row in values:
        assert abs(float(row[6]) - float(row[5]) - float(row[7])) < 0.00002
    for key in ("field × year", "topic × year"):
        keep = [row for row in values if row[1] == key]
        assert [int(row[2]) for row in keep] == [1, 5, 10]
        for i in (3, 4):
            assert (
                int(values[1][i])
                >= int(keep[0][i])
                >= int(keep[1][i])
                >= int(keep[2][i])
            )
assert [
    float(row[7]) for row in contrasts if row[:2] == ["field_rule", "topic × year"]
] == [0.07185, -0.14478, -0.29439]
print("검산 통과 · 325개 분야 쌍, 153개 분석 조건, 연구비 표 108행, 비교 조건 32행")
