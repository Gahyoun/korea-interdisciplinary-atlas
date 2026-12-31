"""Publish all representative topic pairs per filter, each supported by >=5 papers.

Run after aggregate.py and home.py with the same input directory and the matching
OpenAlex DuckDB snapshot. No article-, author-, institution- or grant-level rows
are written. The public files catalog.csv and distinct.js define the comparison.
"""
import argparse
import csv
import itertools
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import duckdb

OUT = Path(__file__).resolve().parent
MIN_N = 5


def read_frame():
    raw = (OUT.parent.parent / "distinct.js").read_text(encoding="utf-8").strip()
    atlas = json.loads(raw.removeprefix("window.ATLAS=").removesuffix(";"))
    assert len(atlas["groups"]) == 153
    fid = {name: i for i, name in enumerate(atlas["fields"])}
    with (OUT / "catalog.csv").open(encoding="utf-8-sig", newline="") as f:
        pairs = {
            frozenset((fid[a], fid[b]))
            for a, b, g, h, rule, *_ in list(csv.reader(f))[1:]
            if rule == "비인접"
        }
    assert len(pairs) == 209
    return atlas, pairs


def collect(root, source, atlas, distant):
    with (root / "topic_rules.csv").open(encoding="utf-8-sig") as f:
        approved = {(r["ta"], r["tb"]) for r in csv.DictReader(f) if r["keep"] == "1"}
    assert len(approved) == 647 and ("T10063", "T10920") not in approved
    field_id = {name: i for i, name in enumerate(atlas["en"])}
    counts = defaultdict(Counter)
    directions = defaultdict(Counter)
    with duckdb.connect(str(source), read_only=True) as db:
        db.execute(
            "set threads=1; set memory_limit='650MB'; set max_temp_directory_size='0B'"
        )
        meta = {
            t: (field_id[name], title)
            for t, name, title in db.execute(
                "select topic, field, topic_name from topics"
            ).fetchall()
            if name in field_id
        }
        # Scores and topic IDs are in the original OpenAlex order. Omit rows
        # with no second qualifying score before reading a batch into Python.
        cur = db.execute(
            """select a.yr, b.sc, b.ss, b.kf, b.kc, a.t1, a.t2, a.t3, a.s3
               from read_csv_auto(?) a
               join read_parquet(?) b using(wid,yr)
               where (b.sc or b.ss) and (b.kf or b.kc)
                 and a.s1 >= .10 and a.s2 >= .10""",
            [str(root / "base_works.csv"), str(root / "cohort.parquet")],
        )
        while batch := cur.fetchmany(2000):
            for year, sc, ss, kf, kc, t1, t2, t3, s3 in batch:
                topics = [t1, t2]
                if s3 is not None and s3 >= 0.10:
                    topics.append(t3)
                # home.py picks 1/2 before 1/3 before 2/3. Never multiply a
                # paper because a third topic makes more than one pair eligible.
                for x, y in itertools.combinations(topics, 2):
                    if x not in meta or y not in meta:
                        continue
                    a, b = meta[x][0], meta[y][0]
                    fields = frozenset((a, b))
                    if fields in distant and tuple(sorted((x, y))) in approved:
                        break
                else:
                    continue
                editions = [i for i, v in enumerate((True, sc, ss)) if v]
                roles = [i for i, v in enumerate((True, kf, kc)) if v]
                for yr, edition, role in itertools.product((0, year), editions, roles):
                    key = str(yr * 100 + edition * 10 + role)
                    directions[key][a, b] += 1
                    # x is ranked ahead of y in the original OpenAlex list.
                    counts[key][x, y] += 1
    return counts, directions, meta


def publish(counts, directions, meta, atlas):
    names, groups = {}, {}
    assert directions.keys() <= atlas["groups"].keys()
    for key, expected in atlas["groups"].items():
        assert directions[key] == {(a, b): n for a, b, n in expected["pairs"]}
        ranked = counts[key]
        c = Counter()
        for pair, n in ranked.items():
            c[tuple(sorted(pair))] += n
        total = sum(c.values())
        assert total == expected["m"]
        rows = []
        for (x, y), n in sorted(c.items(), key=lambda item: (-item[1], item[0])):
            if n < MIN_N:
                break
            for t in (x, y):
                assert re.fullmatch(r"T[0-9]+", t) and meta[t][1]
                names[t] = meta[t][1]
            ab, ba = ranked[x, y], ranked[y, x]
            assert ab + ba == n
            # Publish both directions or neither, since their sum is already public.
            rows.append([x, y, n, ab if min(ab, ba) >= MIN_N else None])
        other = sum(n for n in c.values() if n < MIN_N)
        assert sum(n for _, _, n, _ in rows) + other == total
        groups[key] = {"n": total, "k": len(c), "other": other, "rows": rows}
    data = {"names": dict(sorted(names.items())), "groups": groups}
    serialized = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )
    (OUT / "topic_pairs.js").write_text(
        "window.topicPairs=" + serialized + ";\n", encoding="utf-8"
    )
    print("Validated filter combinations:", len(groups))
    print(
        "Named pairs across all filters:", sum(len(g["rows"]) for g in groups.values())
    )
    print("Named topics:", len(names))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    frame, distant = read_frame()
    publish(*collect(args.input, args.source, frame, distant), frame)
