"""Use all non-adjacent field candidates. Intermediate files remain in the local inputs directory."""
import os, sys, json, collections, math, csv
from pathlib import Path
from profiles import terms
from score import load
from scipy.sparse import load_npz, csr_matrix
from sklearn.preprocessing import normalize
import numpy as np


def ranks(M, i, j):
    return min(int((M[z] >= M[i, j] - 1e-10).sum()) - 1 for z in (i, j))


def distances(root):
    # Same title and venue comparison universe as the first screen
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "funding"))
    from adjacency import profiles

    return profiles(root, sys.argv[2])[1:4]


def make_distances(d, ids, titles, venues):
    x = load_npz(d.parent / "evidence" / "profiles.npz")
    G = (x @ x.T).toarray()
    A = load(d.parent / "evidence" / "training.json")
    assert A["ids"] == ids
    ix = {t: i for i, t in enumerate(ids)}
    W = load(d / "works.json")
    pairs = {tuple(p) for r in W.values() for p in r["pairs"]}
    assert len(pairs) == 11428
    ans = {}
    for a, b in sorted(pairs):
        if a not in ix or b not in ix:
            continue
        ans[a + "|" + b] = [ranks(m, ix[a], ix[b]) for m in (titles, venues, G)]
    assert len(ans) == 8300
    assert sum(min(row[:2]) > 117 for row in ans.values()) == 3128
    (d / "distance.json").write_text(json.dumps(ans))
    print("pair ranks", len(ans))


def citations(d, preview=False):
    p = d.parent / "evidence"
    W = load(d / "corpus.json")
    T = load(d / "topics.json")
    refs = load(d / "localrefs.json")
    for f in sorted((d / "refs").glob("*.json")):
        refs.update(load(f))
    if (d / "refs-extra.json").exists():
        refs.update(load(d / "refs-extra.json"))
    tot = {i for r in W.values() for i in r["refs"]}
    assert set(refs) <= tot
    if not preview:
        assert len(refs) > 0.98 * len(tot)
    sizes = dict(
        ids=len(tot),
        known=len(refs),
        coded=sum(bool(e[1] or (e[0] in T and T[e[0]][1])) for e in refs.values()),
    )
    print("references", sizes, flush=True)
    A = load(p / "training.json")
    ix = {t: i for i, t in enumerate(A["ids"])}
    v = A["vocab"]
    idf = A["idf"]
    M = load_npz(p / "profiles.npz").tocsr()

    def wordweights(t):
        row = M[ix[t]]
        return {k: w * idf[k] for k, w in zip(row.indices, row.data)}

    models = {t: wordweights(t) for t in ix}
    out = {}
    for wid, r in W.items():
        H = collections.Counter()
        K = collections.defaultdict(list)
        for j in r["refs"]:
            t, s, title = refs.get(j, ["", "", ""])
            if t in T and T[t][1]:
                s = T[t][1]
            if s:
                H[s] += 1
                K[t].append(title)
        row = {"listed": len(r["refs"]), "mapped": sum(H.values()), "pairs": []}
        for a, b in r["pairs"]:
            assert T[a][1] != T[b][1]
            rec = {
                "topics": [a, b],
                "cites": [H[T[z][1]] for z in (a, b)],
                "exact": [len(K[z]) for z in (a, b)],
                "anchors": [0, 0],
            }
            if a in ix and b in ix:
                for j, t in enumerate((a, b)):
                    for title in K[t]:
                        keys = [v[k] for k in sorted(terms(title or "")) if k in v]
                        own, other = [
                            sum(models[z].get(k, 0) for k in keys)
                            for z in [t, (b, a)[j]]
                        ]
                        if own > 0 and own >= 2 * other:
                            rec["anchors"][j] += 1
            row["pairs"].append(rec)
        out[wid] = row
    print(
        "links",
        sum(r["listed"] for r in out.values()),
        sum(r["mapped"] for r in out.values()),
        flush=True,
    )
    (d / "links.json").write_text(json.dumps(dict(sizes=sizes, data=out)))


def text_profiles(d):
    p = d.parent / "evidence"
    W = load(d / "corpus.json")
    A = load(p / "training.json")
    extra = load(d / "supp.json")
    M = load_npz(p / "profiles.npz").tocsr()
    ix = {t: i for i, t in enumerate(A["ids"])}
    v = A["vocab"]
    idf = A["idf"]
    previous = load(d / "text.json") if (d / "text.json").exists() else {}
    out = {}
    queue = []
    import hashlib

    model = hashlib.sha256((p / "training.json").read_bytes())
    model.update((p / "profiles.npz").read_bytes())
    signature = model.hexdigest()

    for w, r in W.items():
        if w in extra and len(r["abstract"].split()) < 50:
            r.update(abstract=extra[w]["text"], source=extra[w]["source"])
        digest = hashlib.sha256(
            json.dumps([signature, r["title"], r["abstract"], r["source"], r["pairs"]]).encode()
        ).hexdigest()
        if previous.get(w, {}).get("digest") == digest:
            out[w] = previous[w]
            continue
        out[w] = dict(
            digest=digest,
            words=len(r["abstract"].split()),
            source=r["source"],
            pairs=[],
        )
        queue.append(w)
    print("updated text", len(queue), flush=True)
    for off in range(0, len(queue), 1024):
        ws = queue[off : off + 1024]
        pats = []
        col = []
        wt = []
        ptr = [0]
        for w in ws:
            r = W[w]
            title = terms(r["title"])
            ab = terms(r["abstract"])
            pats.append(ab)
            for token in sorted(s for s in title | ab if s in v):
                k = v[token]
                col.append(k)
                wt.append(idf[k] * ((token in ab) + 2 * (token in title)))
            ptr.append(len(col))
        X = normalize(csr_matrix((wt, col, ptr), shape=(len(ws), M.shape[1])))
        scores = (X @ M.T).toarray()
        for i, w in enumerate(ws):
            indices = [v[s] for s in sorted(pats[i]) if s in v]
            for a, b in W[w]["pairs"]:
                rec = {"topics": [a, b], "rank": [None, None], "terms": [None, None]}
                if a in ix and b in ix:
                    vec = M[[ix[a], ix[b]]][:, indices].toarray()
                    for j, z in enumerate((a, b)):
                        rec["rank"][j] = int(
                            (scores[i] >= scores[i, ix[z]] - 1e-12).sum()
                        )
                        rec["terms"][j] = int(
                            ((vec[j] > 0) & (vec[j] >= 2 * vec[1 - j])).sum()
                        )
                out[w]["pairs"].append(rec)
    (d / "text.json").write_text(json.dumps(out))
    print("usable", sum(r["words"] >= 50 for r in out.values()))


if __name__ == "__main__":
    os.umask(0o077)
    d = Path(sys.argv[1])
    if sys.argv[2] == "cites":
        citations(d)
    elif sys.argv[2] == "text":
        text_profiles(d)
    else:
        make_distances(d, *distances(d.parent))
