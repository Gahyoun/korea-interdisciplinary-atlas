"""Screen old nonadjacent candidates with independent reference title & venue profiles."""
import argparse, csv, itertools, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import duckdb
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfTransformer

OUT = Path(__file__).resolve().parent


def profiles(root, source):
    q = duckdb.connect(str(source), read_only=True).execute
    q("set threads=2; set memory_limit='1GB'")
    meta = {
        t: (name, sub, f)
        for t, name, sub, f in q(
            "select topic,topic_name,subfield,field from topics"
        ).fetchall()
    }
    groups = defaultdict(Counter)
    venues = defaultdict(Counter)
    counts = Counter()
    docs = q(
        """select t1,title,nums from read_csv_auto(?) b join works using(wid) join read_parquet(?) c using(wid)
              where b.s1>=0.10 and coalesce(b.s2,0)<0.10 and title is not null and nums<>''""",
        [str(root / "base_works.csv"), str(root / "cohort.parquet")],
    )
    tokens = re.compile("[a-z]{3,}")
    while rows := docs.fetchmany(5000):
        for topic, title, venue in rows:
            terms = set(tokens.findall(title.lower()))
            if not terms:
                continue
            groups[topic].update(terms)
            venues[topic][venue] += 1
            counts[topic] += 1
    ordered = sorted(k for k, v in counts.items() if v >= 30)

    def similarity(items):
        freq = Counter(i for k in ordered for i in items[k])
        index = {
            v: i
            for i, v in enumerate(
                sorted(v for v, n in freq.items() if 2 <= n <= 0.1 * len(ordered))
            )
        }
        cols = []
        weights = []
        pointers = [0]
        for k in ordered:
            for j, w in sorted(items[k].items()):
                if j in index:
                    cols.append(index[j])
                    weights.append(float(w))
            pointers.append(len(cols))
        m = csr_matrix((weights, cols, pointers), shape=(len(ordered), len(index)))
        tfidf = TfidfTransformer().fit_transform(m)
        return (tfidf @ tfidf.T).toarray()

    a = similarity(groups)
    b = similarity(venues)
    mask = np.array([meta[k][1] for k in ordered])
    same = np.triu(mask[:, None] == mask[None, :], 1)
    print(
        "ref",
        sum(counts.values()),
        len(ordered),
        "empty",
        (np.diag(a) == 0).sum(),
        (np.diag(b) == 0).sum(),
    )
    for arr in [a, b]:
        print(
            "same_subfield",
            same.sum(),
            np.quantile(arr[same], [0.1, 0.25, 0.5, 0.75, 0.9]),
            "p95",
            np.quantile(np.quantile(arr, 0.95, axis=1), [0.1, 0.5, 0.9]),
        )
    return counts, ordered, a, b, meta


def edges(root, meta, where):
    with (where / "catalog.csv").open(encoding="utf-8-sig") as f:
        far = {
            frozenset((r["분야1"], r["분야2"]))
            for r in csv.DictReader(f)
            if r["판정"] == "비인접"
        }
    with (where / "fields.csv").open(encoding="utf-8-sig") as f:
        label = {r["field"]: r["name"] for r in csv.DictReader(f)}
    papers = defaultdict(list)
    for w, t1, t2, t3, s3 in duckdb.execute(
        """select wid,t1,t2,t3,s3 from read_csv_auto(?) where s1>=.1 and s2>=.1 order by wid""",
        [str(root / "base_works.csv")],
    ).fetchall():
        ts = [t1, t2] + ([t3] if s3 and s3 >= 0.1 else [])
        for x, y in itertools.combinations(ts, 2):
            if (
                all(t in meta and meta[t][2] in label for t in (x, y))
                and frozenset(label[meta[t][2]] for t in (x, y)) in far
            ):
                papers[w].append(tuple(sorted((x, y))))
    assert len(papers) == 26710
    return papers


def run(root, source):
    import os

    os.umask(0o077)
    cnt, ids, a, b, meta = profiles(root, source)
    P = edges(root, meta, OUT)
    ix = {t: i for i, t in enumerate(ids)}
    pairs = {k for v in P.values() for k in v}

    def rank(m, i, j):
        # Worst rank among ties, ignoring the topic itself. A pair is a
        # neighbour when either topic is close to the other in at least one view.
        return min(int((m[z] >= m[i, j] - 1e-10).sum()) - 1 for z in (i, j))

    d = {
        k: (rank(a, ix[t], ix[u]), rank(b, ix[t], ix[u]))
        for k in pairs
        for t, u in [k]
        if t in ix and u in ix
    }
    limit = int(0.05 * (len(ids) - 1))
    pool = {k for k, r in d.items() if min(r) > limit}

    def stats(s):
        v = [next((k for k in choices if k in s), None) for choices in P.values()]
        c = Counter(k for k in v if k)
        return (len(s), sum(c.values()), len(c), sum(n >= 5 for n in c.values()))

    assert len(ids) == 2342 and sum(cnt.values()) == 660185
    assert len(pool) == 3128 and stats(pool)[1] == 3944
    if not (root / "adjudications.csv").exists():
        raise ValueError(
            "Supply the reviewed topic-pair decisions (ta,tb,keep) for the eligible pairs."
        )
    with (root / "adjudications.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    choices = {(r["ta"], r["tb"]): int(r["keep"]) for r in rows}
    assert (
        len(choices) == len(rows)
        and choices.keys() == pool
        and set(choices.values()) == {0, 1}
    )
    final = {p for p in pool if choices[p]}
    # Private inputs and individual edges never go into the site.
    with (root / "topic_rules.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["ta", "tb", "keep"])
        for k in sorted(pairs):
            writer.writerow([*k, int(k in final)])
    with (root / "retained_edges.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["wid", "ta", "tb"])
        writer.writerows([wid, *k] for wid, ks in P.items() for k in ks if k in final)
    with (OUT / "screening.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["단계", "전체_토픽쌍", "논문", "대표쌍", "5편이상_대표쌍"])
        for name, s in [
            ("분야군 판정", pairs),
            ("두 토픽 모두 기준 논문 30편 이상", set(d)),
            ("제목만 상위 5% 제외", {k for k, r in d.items() if r[0] > limit}),
            ("저널만 상위 5% 제외", {k for k, r in d.items() if r[1] > limit}),
            *[
                (
                    f"두 기준에서 각각 상위 {p}% 제외",
                    {k for k, r in d.items() if min(r) > int(p * (len(ids) - 1) / 100)},
                )
                for p in (1, 2, 5, 10)
            ],
            ("토픽명과 제목 검토 후", final),
            (
                "검토 후 두 토픽 모두 기준 논문 50편 이상",
                {k for k in final if min(cnt[t] for t in k) >= 50},
            ),
            (
                "검토 후 두 토픽 모두 기준 논문 100편 이상",
                {k for k in final if min(cnt[t] for t in k) >= 100},
            ),
            (
                "검토 후 두 기준에서 각각 상위 10% 제외",
                {k for k in final if min(d[k]) > int(0.10 * (len(ids) - 1))},
            ),
        ]:
            writer.writerow([name, *stats(s)])
    drug = ("T10063", "T10920")
    representatives = Counter(
        next(k for k in ks if k in final) for ks in P.values() if final.intersection(ks)
    )
    assert sum(representatives.values()) == 830
    with (OUT / "similarity.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "판정",
                "토픽A",
                "토픽B",
                "이름A",
                "이름B",
                "기준논문A",
                "기준논문B",
                "제목코사인",
                "저널코사인",
                "제목_두방향중_가까운순위",
                "저널_두방향중_가까운순위",
                "대표논문수_해당기준",
            ]
        )
        for t, u in [drug] + sorted(
            (k for k, n in representatives.items() if n >= 5),
            key=lambda k: (-representatives[k], k),
        ):
            i, j = ix[t], ix[u]
            prev = (t, u) == drug
            n = sum(v[0] == drug for v in P.values()) if prev else representatives[t, u]
            writer.writerow(
                [
                    "이전 기준 사례 · 제외" if prev else "채택",
                    t,
                    u,
                    meta[t][0],
                    meta[u][0],
                    cnt[t],
                    cnt[u],
                    round(a[i, j], 6),
                    round(b[i, j], 6),
                    *d[t, u],
                    n,
                ]
            )
    assert drug not in final and d[drug] == (1, 2)
    print("stages", stats(pairs), stats(pool), stats(final))
    print(
        "drug pair: first, any, alternative",
        sum(v[0] == drug for v in P.values()),
        sum(drug in v for v in P.values()),
        sum(drug in v and any(k in final for k in v) for v in P.values()),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("input", type=Path)
    p.add_argument("source", type=Path)
    args = p.parse_args()
    run(args.input, args.source)
