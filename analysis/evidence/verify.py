"""Cross-check aggregate exports against one another. No original records required."""
import csv, json
from pathlib import Path

root = Path(__file__).parent


def js(path, prefix):
    t = path.read_text().strip()
    assert t.startswith(prefix) and t.endswith(";")
    return json.loads(t[len(prefix) : -1])


def data(file):
    with (root / file).open(encoding="utf-8-sig") as f:
        return list(csv.reader(f))[1:]


S = js(root / "summary.js", "window.CORPUS=")
D = js(root.parent.parent / "distinct.js", "window.ATLAS=")
assert set(S["groups"]) == set(D["groups"]) and len(S["groups"]) == 153
g = S["groups"]["0"]
N = g["0"] + g["1"]
assert g["n"] == 26710 and g["0"] == S["stages"][0][0] and g["prev0"] <= S["hist"][0]
assert sum(n for _, n, _ in S["frequency"]) == S["distinct"]
assert sum(n for _, _, n in S["frequency"]) == N
assert len(S["stages"]) == 3 and [sum(v) for v in S["stages"]] == [3944, 19340, 3426]
assert len(S["hist"]) == 16 and sum(S["hist"][:8]) == 830 and sum(S["hist"][8:]) == 3114
assert S["hist"][0] + S["hist"][8] >= g["0"]
assert S["exchange"]["n"] == g["n"] - g["5"] - g["6"]
assert S["exchange"]["observed"] <= S["exchange"]["eligible"] <= S["exchange"]["n"]
assert S["metrics"]["duplex"] == sum(g[str(i)] for i in range(4))
assert sum(S["metrics"]["sources"].values()) == S["metrics"]["abstracts"]
assert S["metrics"]["links"] == 1051557 and S["metrics"]["mapped"] == 1047267
assert (
    S["metrics"]["ids"] == 780343
    and S["metrics"]["coded"] <= S["metrics"]["known"] <= 780343
)
for code, r in S["groups"].items():
    assert r["n"] == sum(r.get(str(i), 0) for i in range(7)) and D["groups"][code][
        "m"
    ] == r.get("old", 0)
    for b in ["0", "1"]:
        u, h = r.get("u" + b, 0), r.get("r" + b, 0)
        assert r.get("both" + b, 0) <= min(u, h) and max(u, h) <= r.get(b, 0)
    if int(code) < 100:
        for k in g:
            assert r.get(k, 0) == sum(
                S["groups"][str(y * 100 + int(code))].get(k, 0)
                for y in range(2010, 2026)
            )
for i, r in enumerate(data("screen.csv")):
    assert sum(map(int, r[2:])) == int(r[1])
    assert list(map(int, r[2:])) == (
        S["stages"][i] if i < 3 else [g[str(q)] for q in range(7)]
    )
assert len(data("by-year.csv")) == 16
for y, ab, rf, total, *v in data("by-year.csv"):
    assert sum(map(int, v)) == int(total) == S["groups"][y + "00"]["n"]
    assert max(int(ab), int(rf)) <= int(total)
    assert S["coverage"][y] == [int(ab), int(rf)]
    assert list(map(int, v)) == [S["groups"][y + "00"].get(str(i), 0) for i in range(7)]
for k, i in [("abstracts", 1), ("refOK", 2)]:
    assert sum(int(row[i]) for row in data("by-year.csv")) == S["metrics"][k]
assert {k: int(n) for k, n in data("sensitivity.csv")} == S["variations"]
assert S["variations"]["기본 기준"] == N
assert [(a, b, c, d, int(n)) for a, b, c, d, n in data("pairs.csv")] == list(
    map(tuple, S["pairs"])
)
assert all(
    a < b and n >= 5 and {a, b} != {"T10063", "T10920"} for a, b, c, d, n in S["pairs"]
)
assert len(S["pairs"]) == len(set((a, b) for a, b, c, d, n in S["pairs"]))
other = N - sum(r[-1] for r in S["pairs"])
assert S["distinct"] - len(S["pairs"]) <= other <= 4 * (S["distinct"] - len(S["pairs"]))
print("검산 통과", g["n"], N, "153개 집계, 16개 연도, 3개 검토 범위, 전체 공개 조합")

A = js(root / "affiliations.js", "window.TOPIC_SCOPES=")
for mode in ("mix", "core", "fixed", "wide"):
    for p in (1, 2, 5, 10):
        block = A[mode + str(p)]
        if isinstance(block, str):
            block = A[block]
        assert block.keys() == S["groups"].keys()
        if mode == "mix":
            name = "기본 기준" if p == 5 else f"인접 범위 상위 {p}%"
            assert block["0"]["m"] == S["variations"][name]
        for k, v in block.items():
            b = S["groups"][k]
            assert 0 <= v["m"] <= b["n"]
            if p == 5:
                cols = ("0", "1") if mode in ("mix", "wide") else ("0",)
                assert v["m"] == sum(b.get(c, 0) for c in cols)
                for sector in ("U", "R"):
                    assert v["types"].get(sector, 0) == sum(b.get(sector.lower() + c, 0) for c in cols)
            if int(k) < 100:
                assert v["m"] == sum(block[str(y * 100 + int(k))]["m"] for y in range(2010, 2026))
            assert sum(t[2] for t in v["topics"]) <= v["m"]
            for t, f, n, a, i, orgs, types, partners in v["topics"]:
                assert n >= 5 and a <= v["auth"] and i <= v["inst"]
                assert max(types.values()) <= n and len(orgs) <= 8
                assert all(5 <= count <= n for _, _, count, _ in orgs)
                assert all(5 <= count <= n and other != t for other, count in partners)
                assert sum(count for _, count in partners) <= n
print("소속 비교 검산 통과", len(A), "가지 판정 조건")
