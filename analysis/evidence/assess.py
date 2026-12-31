"""Classify papers, requiring the same pair for both channels."""
import json, sys

CATS = ["양쪽 근거", "텍스트만", "인용만", "서로 다른 쌍", "양쪽 미달", "초록 부족", "참고문헌 부족", "두 자료 부족"]
MODES = {
    "main": {},
    "narrow": {"rank": 23},
    "wide": {"rank": 234},
    "two": {"share": 0},
    "one": {"share": 0, "refs": 1},
    "specific": {"exact": True},
    "strict": {"rank": 70, "refs": 3, "share": 0.10},
    "dense": {"minimum": 20, "coverage": 0.8},
    "long": {"words": 100},
}


def flags(
    r, p, rank=117, refs=2, share=0.05, minimum=10, coverage=0.5, exact=False, words=50
):
    have = r["words"] >= words
    cite = r["mapped"] >= minimum and r["mapped"] >= coverage * r["listed"]
    txt = have and max(p["rank"]) <= rank and min(p["terms"]) >= 2
    ref = (
        cite
        and min(p["cites"]) >= max(refs, share * r["mapped"])
        and (not exact or min(p["exact"]) > 0)
    )
    return have, cite, txt, ref


def classify(r, **opts):
    test = [flags(r, p, **opts) for p in r["pairs"]]
    a, b = test[0][:2]
    both = any(u and v for _, _, u, v in test)
    t = any(u for _, _, u, v in test)
    c = any(v for _, _, u, v in test)
    if not (a and b):
        return 5 if b else 6 if a else 7
    return 0 if both else 3 if t and c else 1 if t else 2 if c else 4


def tab(rows, **opts):
    results = [classify(r, **opts) for r in rows]
    return [
        sum(r["old"] == o and x == i for r, x in zip(rows, results))
        for o in [True, False]
        for i in range(8)
    ]


if __name__ == "__main__":
    rows = json.load(open(sys.argv[1]))
    for label, opts in MODES.items():
        q = tab(rows, **opts)
        print(label, q[0] + q[8], q[:8], q[8:])
