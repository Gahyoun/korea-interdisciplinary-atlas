"""Run after extend.py. No sampling; only aggregates are written to the site."""
from pathlib import Path
from collections import Counter, defaultdict
import csv, json, os, sys, duckdb
from assess import classify, flags, tab
from exchange import compare

OUT = Path(__file__).resolve().parent


def load(f):
    return json.loads(f.read_text())


def write_csv(name, rows):
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)


# Numeric order determines the priority when there are multiple eligible pairs.
NAMES = ["핵심 후보", "확장 후보", "인접 보류", "인용 제목 근거 부족", "교차 근거 부족", "자료 부족", "프로필 부족"]
LAYER = ["기존 3,944편", "추가 검토", "기준 문헌 부족"]


def decide(r, p, close=117, near=23, need=1, **opts):
    if not p["dist"]:
        return 6
    if not r["title"] or not all(flags(r, p, **opts)[:2]):
        return 5
    if not all(flags(r, p, **opts)):
        return 4
    u, v, h = p["dist"]
    if min(u, v) <= near or max(u, v) <= close or h <= close:
        return 2
    if min(p["anchors"]) < need:
        return 3
    return int(min(u, v) <= close)


def prep(d):
    W = load(d / "corpus.json")
    T = load(d / "topics.json")
    links = load(d / "links.json")
    text = load(d / "text.json")
    dist = load(d / "distance.json")
    out = []
    original = {
        r["wid"]: r for r in load(d.parent / "evidence" / "validation.json")["scored"]
    }
    for i, w in W.items():
        lc = links["data"][i]
        t = text[i]
        r = dict(
            wid=i,
            year=w["year"],
            doi=w["doi"],
            title=w["title"],
            old=w["old"],
            source=t["source"],
            words=t["words"],
            listed=lc["listed"],
            mapped=lc["mapped"],
            pairs=[],
        )
        assert len(w["pairs"]) == len(lc["pairs"]) == len(t["pairs"])
        for a, b, p in zip(lc["pairs"], t["pairs"], w["pairs"]):
            assert a["topics"] == b["topics"] == p
            item = dict(
                **a, terms=b["terms"], rank=b["rank"], dist=dist.get("|".join(p))
            )
            item["a"], item["b"] = [T[z][0] for z in p]
            item["outcome"] = decide(r, item)
            item["decision"] = NAMES[item["outcome"]]
            r["pairs"].append(item)
        r["idx"] = min(z["outcome"] for z in r["pairs"])
        r["category"] = NAMES[r["idx"]]
        good = [p for p in r["pairs"] if p["dist"] and min(p["dist"][:2]) > 117]
        r["layerId"] = 0 if good else 1 if any(p["dist"] for p in r["pairs"]) else 2
        r["layer"] = LAYER[r["layerId"]]
        if good:
            orig = original[i]
            assert [p["topics"] for p in good] == [p["topics"] for p in orig["pairs"]]
            assert classify(orig) == classify(dict(r, pairs=good))
            assert (r["idx"] == 0) == any(
                all(flags(orig, p)) and p["neighbour"] > 117 and min(p["anchors"]) >= 1
                for p in orig["pairs"]
            )
        r["duplex"] = bool(r["title"]) and any(
            p["dist"] and all(flags(r, p)) for p in r["pairs"]
        )
        out.append(r)
    assert [sum(r["layerId"] == z for r in out) for z in range(3)] == [
        3944,
        19340,
        3426,
    ]
    assert sum(r["idx"] == 0 for r in out) == sum(
        any(
            all(flags(z, p)) and p["neighbour"] > 117 and min(p["anchors"]) >= 1
            for p in z["pairs"]
        )
        for z in original.values()
    )
    assert sum(r["old"] for r in out) == 830
    assert sum(len(r["pairs"]) for r in out) == 34086
    assert not any(
        r["idx"] < 2 and p["topics"] == ["T10063", "T10920"] and p["outcome"] < 2
        for r in out
        for p in r["pairs"]
    )
    (d / "view.json").write_text(json.dumps(out, ensure_ascii=False))
    return out, links["sizes"], list(original.values()), T


def strata(root, rows):
    sels = {r["wid"]: r for r in rows}
    q = duckdb.connect().execute
    q("set threads=2;set memory_limit='1400MB'")
    q("create temp table sel as select unnest(?) wid", [list(sels)])
    inst = {
        r["id"]: r["sector"] for r in csv.DictReader((root / "all-insts.csv").open())
    }
    info = defaultdict(lambda: [set(), set(), set()])
    for w, fr, cr, ids in q(
        "select wid,fr,cr,ids from read_parquet(?) join sel using(wid)",
        [str(root / "lead.parquet")],
    ).fetchall():
        for sec in {inst.get(i, "O") for i in ids.split("|")}:
            for j, ok in enumerate([True, fr, cr]):
                if ok:
                    info[w][j].add(sec)
    groups = defaultdict(Counter)
    for w, y, sc, ss, kf, kc in q(
        "select wid,yr,sc,ss,kf,kc from read_parquet(?) join sel using(wid)",
        [str(root / "cohort.parquet")],
    ).fetchall():
        row = sels[w]
        idx = row["idx"]
        for b, flag in enumerate([True, sc, ss]):
            if not flag:
                continue
            for j, valid in enumerate([True, kf, kc]):
                if not valid:
                    continue
                sectors = info[w][j]
                fields = ["n", str(idx)]
                if row["old"]:
                    fields += ["old"]
                if idx <= 1:
                    for tag, on in [
                        ("u", "U" in sectors),
                        ("r", "R" in sectors),
                        ("both", "U" in sectors and "R" in sectors),
                        ("prev", row["old"]),
                    ]:
                        if on:
                            fields.append(tag + str(idx))
                for yr in [0, y]:
                    groups[yr * 100 + b * 10 + j].update(fields)
    atlas = json.loads(
        (OUT.parent.parent / "distinct.js")
        .read_text()
        .strip()
        .removeprefix("window.ATLAS=")
        .removesuffix(";")
    )
    assert len(groups) == 153 and groups[0]["n"] == 26710
    for k, x in groups.items():
        assert x["old"] == atlas["groups"][str(k)]["m"]
        assert sum(x[str(i)] for i in range(7)) == x["n"]
    return groups


def publish(d):
    rows, sizes, orig, T = prep(d)
    groups = strata(d.parent, rows)

    def counts(sub):
        return [sum(r["idx"] == k for r in sub) for k in range(7)]

    stages = [counts([r for r in rows if r["layerId"] == l]) for l in range(3)]
    print("by layer", stages, "all", counts(rows))
    print("all groups 0", groups[0])
    metrics = dict(
        sizes,
        links=sum(r["listed"] for r in rows),
        mapped=sum(r["mapped"] for r in rows),
        withrefs=sum(r["listed"] > 0 for r in rows),
        abstracts=sum(r["words"] >= 50 for r in rows),
        refOK=sum(r["mapped"] >= 10 and r["mapped"] * 2 >= r["listed"] for r in rows),
        duplex=sum(r["duplex"] for r in rows),
        both=sum(
            r["words"] >= 50
            and r["mapped"] >= 10
            and r["mapped"] * 2 >= r["listed"]
            and bool(r["title"])
            for r in rows
        ),
        sources=Counter(r["source"] for r in rows if r["words"] >= 50),
    )
    print("quality", metrics)
    cases = {
        "기본 기준": {},
        "인접 범위 상위 1%": {"close": 23},
        "인접 범위 상위 2%": {"close": 46},
        "인접 범위 상위 10%": {"close": 234},
        "어느 한 지표든 상위 5% 제외": {"near": 117},
        "각 토픽에 해당하는 인용 제목 2편 이상": {"need": 2},
        "초록 100단어 이상": {"words": 100},
        "인용 문헌 각 3편·10% 이상": {"refs": 3, "share": 0.10},
        "논문과 토픽의 유사도 상위 1%": {"rank": 23},
        "최소 20편·80% 분류": {"minimum": 20, "coverage": 0.8},
    }
    variations = {
        k: sum(any(decide(r, p, **opt) < 2 for p in r["pairs"]) for r in rows)
        for k, opt in cases.items()
    }
    print(variations)
    hist = tab(orig)
    assert sum(hist[:8]) == 830 and sum(hist[8:]) == 3114
    write_csv(
        "screen.csv",
        [
            ["이전 범위", "전체", *NAMES],
            *[[l, sum(v), *v] for l, v in zip(LAYER, stages)],
            ["전체", len(rows), *counts(rows)],
        ],
    )
    write_csv("sensitivity.csv", [["조건", "후보 논문"], *variations.items()])
    write_csv(
        "by-year.csv",
        [
            ["연도", "초록 50단어 이상", "참고문헌 기준 충족", "전체", *NAMES],
            *[
                [
                    y,
                    sum(r["words"] >= 50 for r in subset),
                    sum(
                        r["mapped"] >= 10 and r["mapped"] * 2 >= r["listed"]
                        for r in subset
                    ),
                    len(subset),
                    *counts(subset),
                ]
                for y in range(2010, 2026)
                for subset in [[r for r in rows if r["year"] == y]]
            ],
        ],
    )
    c = Counter()
    for r in rows:
        if r["idx"] < 2:
            c[
                tuple(next(p["topics"] for p in r["pairs"] if p["outcome"] == r["idx"]))
            ] += 1
    pairs = [
        [a, b, T[a][0], T[b][0], n]
        for (a, b), n in sorted(c.items(), key=lambda x: (-x[1], x[0]))
        if n >= 5
    ]
    print("pairs", len(c), len(pairs), sum(t[-1] for t in pairs))
    print([(v[0], v[1], v[2][:19], v[3][:19], v[4]) for v in pairs[:10]])
    write_csv(
        "pairs.csv", [["토픽 A", "토픽 B", "세부 토픽명 A", "세부 토픽명 B", "대표 쌍 논문 수"], *pairs]
    )
    payload = dict(
        exchange=compare(d, rows, T),
        coverage={
            y: [
                sum(r["words"] >= 50 for r in rows if r["year"] == y),
                sum(
                    r["mapped"] >= 10 and r["mapped"] * 2 >= r["listed"]
                    for r in rows if r["year"] == y
                ),
            ] for y in range(2010, 2026)
        },
        groups=groups,
        metrics=metrics,
        stages=stages,
        hist=hist,
        names=NAMES,
        layer=LAYER,
        variations=variations,
        frequency=[
            [
                label,
                sum(lo <= n <= hi for n in c.values()),
                sum(n for n in c.values() if lo <= n <= hi),
            ]
            for lo, hi, label in [
                (1, 1, "1편"),
                (2, 4, "2–4편"),
                (5, 9, "5–9편"),
                (10, len(rows), "10편 이상"),
            ]
        ],
        distinct=len(c),
        pairs=pairs,
    )
    (OUT / "summary.js").write_text(
        "window.CORPUS="
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )


if __name__ == "__main__":
    os.umask(0o077)
    publish(Path(sys.argv[1]))
