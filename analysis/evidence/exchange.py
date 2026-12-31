"""Exact leave-one-out comparisons within publication year, primary subfield and list-size bands."""
from collections import defaultdict, Counter
from pathlib import Path
from score import load
from assess import flags
import sys, json, os, duckdb


def prepare(d):
    W = load(d / "corpus.json")
    T = load(d / "topics.json")
    ref = load(d / "localrefs.json")
    for f in sorted((d / "refs").glob("*.json")):
        ref.update(load(f))
    if (d / "refs-extra.json").exists():
        ref.update(load(d / "refs-extra.json"))
    first = dict(
        duckdb.execute(
            "select wid,t1 from read_csv_auto(?) where wid in (select unnest(?))",
            [str(d.parent / "base_works.csv"), list(W)],
        ).fetchall()
    )
    data = {}
    for i, r in W.items():
        C = Counter()
        for j in r["refs"]:
            t, s, _ = ref.get(j, ["", "", ""])
            if t in T and T[t][1]:
                s = T[t][1]
            if s:
                C[s] += 1
        m = sum(C.values())
        data[i] = [
            T[first[i]][1],
            m,
            sorted(k for k, n in C.items() if n >= 2 and n >= m * 0.05),
        ]
    (d / "support.json").write_text(json.dumps(data))


def compare(d, rows, T):
    support = load(d / "support.json")
    groups = defaultdict(list)
    for r in rows:
        if r["idx"] >= 5:
            continue
        topic, m, v = support[r["wid"]]
        assert m == r["mapped"]
        sub = [
            (T[p["topics"][0]][1], T[p["topics"][1]][1])
            for p in r["pairs"]
            if p["dist"] and flags(r, p)[2]
        ]
        assert any(a in v and b in v for a, b in sub) == r["duplex"]
        groups[r["year"], topic, sum(m >= x for x in [20, 30, 50, 80])].append(
            (sub, set(v))
        )
    n, eligible, observed, perms = 0, 0, 0, 0
    expect = 0.0
    for g in groups.values():
        n += len(g)
        if len(g) < 2:
            continue
        eligible += len(g)
        perms += len(g) * (len(g) - 1)
        for i, (sub, v) in enumerate(g):
            if not sub:
                continue
            observed += any(a in v and b in v for a, b in sub)
            expect += sum(
                any(a in s and b in s for a, b in sub)
                for j, (_, s) in enumerate(g)
                if i != j
            ) / (len(g) - 1)
    return dict(
        n=n,
        eligible=eligible,
        observed=observed,
        combos=perms,
        expected=round(expect, 2),
    )


if __name__ == "__main__":
    os.umask(0o077)
    d = Path(sys.argv[1])
    prepare(d)
    print("Reference list compositions prepared")
