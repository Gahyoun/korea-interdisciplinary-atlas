"""Check two separate topic assignments in the fixed OpenAlex snapshot."""
import argparse
import csv
from pathlib import Path
import duckdb
from aggregate import OUT, classify, pairs, prepare

ap = argparse.ArgumentParser()
ap.add_argument("input", type=Path)
ap.add_argument("source", type=Path, help="DuckDB file with the OpenAlex topics table")
args = ap.parse_args()
db = prepare(args.input)
pairs(db)
classify(db)
db.fetchall()
db.read_csv(str(args.input / "base_works.csv")).create_view("works")
db.execute(
    "attach '" + str(args.source).replace("'", "''") + "' as catalog_db (read_only)"
)
rows = db.execute(
    """
    with slots as (
        select wid, unnest([t1,t2,t3]) topic, unnest([s1,s2,s3]) score from works
    ), topics as (
        select wid, topic, field, topic_name from slots join catalog_db.topics using(topic)
        where score>=0.10
    ), found as (
        select distinct a.wid from topics a join topics b using(wid)
        where a.topic<>b.topic and a.field='Physics and Astronomy'
          and lower(b.topic_name) like '%semiconductor%'
    ), check_fields as (
        select wid, bool_or(area<>'이공') other_area
        from found join topics using(wid) join fields using(field) group by wid
    )
    select other_area,basic,count(*) from check_fields join classified using(wid)
    group by all order by 1,2
"""
).fetchall()
assert sum(r[2] for r in rows) == 573
assert all(other == (kind in ("융복합", "세부 제외")) for other, kind, _ in rows)
with (OUT / "case.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["이공 외 분야 추가 관측", "분류", "논문 수"])
    for other, kind, n in rows:
        w.writerow(["있음" if other else "없음", kind, n])
print(rows)
db.close()
