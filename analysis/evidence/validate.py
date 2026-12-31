"""Independent of the old decisions. Extra tests of proximity and citation specificity."""
from score import load
from profiles import terms
from assess import flags
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse import load_npz
import sys, json, os


def check(d):
    W = load(d / "corpus.json")
    S = load(d / "scored.json")
    T = load(d / "topics.json")
    L = load(d / "localrefs.json")
    refs = dict(L)
    for f in sorted((d / "refs").glob("*.json")):
        refs.update(load(f))
    if (d / "refs-extra.json").exists():
        refs.update(load(d / "refs-extra.json"))
    A = load(d / "training.json")
    ix = {t: i for i, t in enumerate(A["ids"])}
    v = A["vocab"]
    idf = A["idf"]
    M = load_npz(d / "profiles.npz").tocsr()
    G = (M @ M.T).toarray()

    def distance(a, b):
        i, j = ix[a], ix[b]
        return min(int((G[z] >= G[i, j] - 1e-10).sum()) - 1 for z in (i, j))

    def wordweights(t):
        row = M[ix[t]]
        return {k: w * idf[k] for k, w in zip(row.indices, row.data)}

    models = {t: wordweights(t) for t in ix}
    for r in S:
        H = Counter()
        for i in W[r["wid"]]["refs"]:
            topic, sub, _ = refs.get(i, ["", "", ""])
            if topic in T and T[topic][1]:
                sub = T[topic][1]
            if sub:
                H[sub] += 1
        assert sum(H.values()) == r["mapped"]
        for p in r["pairs"]:
            a, b = p["topics"]
            p["neighbour"] = distance(a, b)
            anchors = [0, 0]
            for j, t in enumerate([a, b]):
                for i in W[r["wid"]]["refs"]:
                    top = refs.get(i)
                    if top is None or top[0] != t:
                        continue
                    keys = [v[k] for k in sorted(terms(top[2] or "")) if k in v]
                    A_score, B_score = [
                        sum(models[z].get(k, 0) for k in keys) for z in [a, b]
                    ]
                    own, other = (A_score, B_score) if j == 0 else (B_score, A_score)
                    if own > 0 and own >= 2 * other:
                        anchors[j] += 1
            p["anchors"] = anchors
    for m in (0, 117, 234):
        for n in [0, 1, 2]:
            sub = [
                r
                for r in S
                if any(
                    all(flags(r, p)) and p["neighbour"] > m and min(p["anchors"]) >= n
                    for p in r["pairs"]
                )
            ]
            print(
                "abstract distance,anchors,n,previous",
                m,
                n,
                len(sub),
                sum(r["old"] for r in sub),
            )
    (d / "validation.json").write_text(json.dumps(dict(scored=S)))


if __name__ == "__main__":
    os.umask(0o077)
    check(Path(sys.argv[1]))
