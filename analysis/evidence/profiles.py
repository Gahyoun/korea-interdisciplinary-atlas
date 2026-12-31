"""Construct independent word profiles from single-topic articles only."""
import argparse, json, os, collections, re, math
from pathlib import Path
import duckdb
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.preprocessing import normalize
from scipy.sparse import save_npz
from functools import lru_cache
from nltk.stem.snowball import SnowballStemmer

stem = lru_cache(maxsize=200000)(SnowballStemmer("english").stem)
tokens = re.compile("[a-z]{3,}")


def terms(s):
    return {
        stem(k)
        for k in tokens.findall(s.lower())
        if k not in ENGLISH_STOP_WORDS and len(k) < 32
    }


def train(dir, source, root):
    q = duckdb.connect(str(source), read_only=True).execute
    q("set memory_limit='1200MB';set threads=3")
    q(
        """create temp table ref as select t1,wid
 from read_csv_auto(?) b join works using(wid) join read_parquet(?) c using(wid)
 where b.s1>=.10 and coalesce(b.s2,0)<.10 and title is not null and regexp_matches(lower(title),'[a-z]{3,}') and nums<>''""",
        [str(root / "base_works.csv"), str(root / "cohort.parquet")],
    )
    ids = [
        t
        for t, in q(
            "select t1 from ref group by t1 having count(*)>=30 order by t1"
        ).fetchall()
    ]
    assert len(ids) == 2342
    m = {t: collections.Counter() for t in ids}
    count = collections.Counter()
    docs = q(
        """select t1,abstract_text from ref join abstracts using(wid) where n_words>=50 and abstract_text is not null"""
    )
    while rows := docs.fetchmany(4000):
        for t, a in rows:
            if t not in m or len(a.split()) < 50:
                continue
            m[t].update(terms(a))
            count[t] += 1
    print("train", sum(count.values()), len(count), min(count.values()), flush=True)
    # Each paper has at most one vote for each stem. Remove very common and idiosyncratic terms.
    num = collections.Counter()
    df = collections.Counter()
    for t in ids:
        num.update(m[t])
        df.update(m[t].keys())
    vocab = {
        s: i
        for i, s in enumerate(
            sorted(s for s, n in num.items() if n >= 5 and df[s] <= 0.2 * len(ids))
        )
    }
    idf = np.array([1 + math.log((1 + len(ids)) / (1 + df[s])) for s in vocab])
    col = []
    wt = []
    ptr = [0]
    for t in ids:
        for s, n in sorted(m[t].items()):
            if s in vocab:
                col.append(vocab[s])
                wt.append(float(n))
        ptr.append(len(col))
    x = normalize(
        csr_matrix((wt, col, ptr), shape=(len(ids), len(vocab))).multiply(idf)
    )
    save_npz(dir / "profiles.npz", x)
    json.dump(
        {"ids": ids, "n": count, "vocab": vocab, "idf": idf.tolist()},
        open(dir / "training.json", "w"),
    )
    print("vocab", len(vocab), x.shape, x.nnz)


if __name__ == "__main__":
    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("source", type=Path)
    a = p.parse_args()
    train(a.root / "evidence", a.source, a.root)
