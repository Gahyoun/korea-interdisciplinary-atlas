"""Generate section 04 from local paper-level evidence. Emit aggregates only."""
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import duckdb
from assess import flags

HERE = Path(__file__).resolve().parent
CUTS = {p: int(2341 * p / 100) for p in (1, 2, 5, 10)}


def candidates(row, pct, method):
    """Original pair order is 12, 13, 23. Prioritize core pairs in a tie."""
    k = CUTS[pct]
    h = k if method in ("mix", "core") else CUTS[5]
    for pair in row["pairs"]:
        if not pair["dist"] or not row["title"] or not all(flags(row, pair)):
            continue
        a, b, c = pair["dist"]
        if min(pair["anchors"]) < 1 or c <= h or min(a, b) <= CUTS[1] or max(a, b) <= k:
            continue
        ext = min(a, b) <= k
        if not ext or method in ("mix", "wide"):
            yield int(ext), pair["topics"]


def unit():
    return dict(p=set(), a=set(), i=set(), s=defaultdict(set))


def observe(d, w, aid, ii, sec):
    d["p"].add(w)
    if aid:
        d["a"].add(aid)
    if ii:
        d["i"].add(ii)
    d["s"][sec].add(w)


def totals(d):
    return [len(d[x]) for x in ("p", "a", "i")]


def generate(root):
    def load(file):
        return json.loads((root / "expanded" / file).read_bytes())
    articles = load("view.json")
    assert len(articles) == 26710 and sum(len(r["pairs"]) for r in articles) == 34086
    topic = load("topics.json")
    with (HERE.parent / "funding/fields.csv").open(encoding="utf-8-sig") as f:
        fields = {r["field"]: int(r["id"]) for r in csv.DictReader(f)}
    with (root / "all-insts.csv").open() as f:
        inst = {r["id"]: (r["name"], r["sector"]) for r in csv.DictReader(f)}
    projects = {}
    counts = {}
    for mode in ("mix", "core", "fixed", "wide"):
        for p in CUTS:
            pool = {}
            for r in articles:
                pairs = list(candidates(r, p, mode))
                if pairs:
                    pool[r["wid"]] = min(pairs, key=lambda x: x[0])[1]
            projects[mode + str(p)] = pool
            counts[mode + str(p)] = len(pool)
    assert [counts["mix" + str(k)] for k in CUTS] == [4161, 3490, 2225, 1249]
    assert all(W.keys() <= projects["mix1"].keys() for W in projects.values())
    con = duckdb.connect()
    con.execute("set threads=2")
    con.execute("create temp table focus as select unnest(?) wid", [list(projects["mix1"])])
    info = {r[0]: r[1:] for r in con.execute(
        """select wid,yr,sc,ss,t1,t2,t3 from focus join read_csv_auto(?) using(wid)
        join (select wid,sc,ss from read_parquet(?)) using(wid)""",
        [str(root / "base_works.csv"), str(root / "cohort.parquet")]).fetchall()}
    leads = defaultdict(list)
    for w, a, fr, cr, ids in con.execute(
            """select wid,aid,fr,cr,ids from focus join read_parquet(?) using(wid)
            where fr or cr order by wid,idx""", [str(root / "lead.parquet")]).fetchall():
        for ii in ids.split("|"):
            name, sec = inst.get(ii, ("", "O"))
            leads[w].append((a, fr, cr, ii, name, sec))
    con.close()
    assert leads.keys() == info.keys() == projects["mix1"].keys()
    keys = [y * 100 + idx * 10 + role for y in (0, *range(2010, 2026)) for idx in range(3) for role in range(3)]
    output = {}
    previous = {}
    for name, pool in projects.items():
        rep = {w: min(pair, key=info[w][3:].index) for w, pair in pool.items()}
        partners = {w: next(t for t in pair if t != rep[w]) for w, pair in pool.items()}
        signature = tuple(sorted((w, tuple(pair)) for w, pair in pool.items()))
        if signature in previous:
            output[name] = previous[signature]
            continue
        previous[signature] = name
        groups = defaultdict(unit)
        topics = defaultdict(unit)
        other = defaultdict(lambda: defaultdict(set))
        orgs = defaultdict(lambda: defaultdict(unit))
        for w, t in rep.items():
            yr, sc, ss, *_ = info[w]
            for a, fr, cr, ii, org, sec in leads[w]:
                for y in (0, yr):
                    for idx in ([0] + ([1] if sc else []) + ([2] if ss else [])):
                        for role in ([0] + ([1] if fr else []) + ([2] if cr else [])):
                            k = y * 100 + 10 * idx + role
                            observe(groups[k], w, a, ii, sec)
                            other[k, t][partners[w]].add(w)
                            observe(topics[k, t], w, a, ii, sec)
                            if org:
                                observe(orgs[k, t][org, sec], w, a, ii, sec)
        block = {k: dict(zip(["m", "auth", "inst"], totals(groups[k])), topics=[],
                         types={s: len(v) for s, v in sorted(groups[k]["s"].items())}) for k in keys}
        verify = Counter()
        for (k, t), d in topics.items():
            verify[k] += len(d["p"])
            if len(d["p"]) < 5:
                continue
            org = sorted([[o, s, len(rec["p"]), len(rec["a"])] for (o, s), rec in orgs[k, t].items()
                          if len(rec["p"]) >= 5], key=lambda v: (-v[2], v[0], v[1]))[:8]
            row = [topic[t][0], fields[topic[t][2]], *totals(d), org, {s: len(v) for s, v in sorted(d["s"].items())}]
            row.append(sorted([[topic[u][0], len(works)] for u, works in other[k, t].items()
                               if len(works) >= 5], key=lambda z: (-z[1], z[0])))
            block[k]["topics"].append(row)
        for k, v in block.items():
            assert verify[k] == v["m"]
            v["topics"].sort(key=lambda z: (-z[2], z[0], z[1]))
            if k < 100:
                assert sum(block[y * 100 + k]["m"] for y in range(2010, 2026)) == v["m"]
        assert len(pool) == block[0]["m"]
        output[name] = block
        print(name, totals(groups[0]), len(block[0]["topics"]), block[0]["topics"][0][:5])
    out = json.dumps(output, ensure_ascii=False, separators=(",", ":"))
    (HERE / "affiliations.js").write_text("window.TOPIC_SCOPES=" + out + ";\n", encoding="utf-8")


if __name__ == "__main__":
    generate(Path(sys.argv[1]))
