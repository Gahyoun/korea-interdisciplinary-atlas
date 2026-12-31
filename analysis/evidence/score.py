"""Compute evidence for all eligible (paper, topic pair) rows. Write only private outputs."""
from profiles import terms
from pathlib import Path
import re, json, collections, os, sys, math
import numpy as np
from scipy.sparse import load_npz, csr_matrix
from sklearn.preprocessing import normalize


def load(p):
    return json.loads(p.read_text())


def run(d):
    W = load(d / "corpus.json")
    T = load(d / "topics.json")
    extra = load(d / "supp.json")
    L = load(d / "localrefs.json")
    refs = dict(L)
    for f in sorted((d / "refs").glob("*.json")):
        refs.update(load(f))
    if (d / "refs-extra.json").exists():
        refs.update(load(d / "refs-extra.json"))
    tot = {i for r in W.values() for i in r["refs"]}
    assert set(refs) <= tot
    print(
        "ref IDs",
        len(refs),
        len(tot),
        "classified",
        sum(bool(z[1]) for z in refs.values()),
    )
    for w, r in W.items():
        if w in extra and len(r["abstract"].split()) < 50:
            r.update(abstract=extra[w]["text"], source=extra[w]["source"])
    print(
        "sources",
        collections.Counter(
            r["source"] if len(r["abstract"].split()) >= 50 else "-" for r in W.values()
        ),
    )
    A = load(d / "training.json")
    ids = A["ids"]
    ix = {t: i for i, t in enumerate(ids)}
    v = A["vocab"]
    idf = A["idf"]
    labels = list(v)
    M = load_npz(d / "profiles.npz").tocsr()
    assert len(ids) == M.shape[0] and set(v.values()) == set(range(M.shape[1]))
    pats = []
    col = []
    wt = []
    ptr = [0]
    for w, r in W.items():
        title = terms(r["title"])
        ab = terms(r["abstract"])
        pats.append(ab)
        for token in sorted(s for s in title | ab if s in v):
            k = v[token]
            col.append(k)
            wt.append(idf[k] * ((token in ab) + 2 * (token in title)))
        ptr.append(len(col))
    X = normalize(csr_matrix((wt, col, ptr), shape=(len(W), M.shape[1])))
    scores = (X @ M.T).toarray()
    out = []
    for i, (w, r) in enumerate(W.items()):
        H = collections.Counter()
        K = collections.Counter()
        for j in r["refs"]:
            t, s, _ = refs.get(j, ["", "", ""])
            if t in T and T[t][1]:
                s = T[t][1]
            if s:
                H[s] += 1
                K[t] += 1
        row = {
            "wid": w,
            "year": r["year"],
            "old": r["old"],
            "words": len(r["abstract"].split()),
            "source": r["source"],
            "listed": len(r["refs"]),
            "mapped": sum(H.values()),
            "pairs": [],
        }
        for a, b in r["pairs"]:
            assert T[a][1] != T[b][1]
            rec = {
                "topics": [a, b],
                "rank": [],
                "terms": [],
                "examples": [],
                "cites": [],
                "exact": [],
            }
            indices = [v[s] for s in sorted(pats[i]) if s in v]
            vec = M[[ix[a], ix[b]]][:, indices].toarray()
            for j, z in enumerate((a, b)):
                rec["rank"].append(int((scores[i] >= scores[i, ix[z]] - 1e-12).sum()))
                support = [
                    (vec[j, p] * idf[k], labels[k])
                    for p, k in enumerate(indices)
                    if vec[j, p] > 0 and vec[j, p] >= 2 * vec[1 - j, p]
                ]
                rec["terms"].append(len(support))
                rec["examples"].append(
                    [s for val, s in sorted(support, reverse=True)[:5]]
                )
                rec["cites"].append(H[T[z][1]])
                rec["exact"].append(K[z])
            row["pairs"].append(rec)
        out.append(row)
    assert len(out) == 3944 and sum(len(r["pairs"]) for r in out) == 4307
    (d / "scored.json").write_text(json.dumps(out))
    print(
        "links",
        sum(z["listed"] for z in out),
        sum(z["mapped"] for z in out),
        "ref coverage",
        sum(z["mapped"] >= 10 and z["mapped"] * 2 >= z["listed"] for z in out),
    )


if __name__ == "__main__":
    os.umask(0o077)
    run(Path(sys.argv[1]))
