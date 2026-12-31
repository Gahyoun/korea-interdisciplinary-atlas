"""Compare estimates in one fixed cohort. Export only pooled margins."""
import argparse
import csv
from pathlib import Path
from aggregate import OUT, prepare, pairs, classify

ap = argparse.ArgumentParser()
ap.add_argument("input", type=Path)
root = ap.parse_args().input
db = prepare(root)
pairs(db)
classify(db)
db.fetchall()
db.read_parquet(str(root / "cohort.parquet")).create_view("cohort")
db.read_parquet(str(root / "lead.parquet")).create_view("lead")
db.read_csv(str(root / "all-insts.csv")).create_view("institutions")
q = db.execute
q(
    """create table study as
with slots as (select wid,unnest(string_split(ids,'|')) place from lead),
flags as (select wid,bool_or(sector='U') u,bool_or(sector='R') r from slots join institutions on place=id group by wid)
select w.yr,w.i as field,c.topic,u,r,coalesce(w.i<>w.j and w.s2>=.1,false) old_rule,
 w.field_only='융복합' field_rule,w.basic='융복합' new_rule,w.strict='융복합' strict_rule
from classified w join cohort c using(wid,yr) join flags using(wid)"""
)
assert q(
    "select count(*), countif(u),countif(r),countif(u and r),countif(old_rule),countif(field_rule) from study"
).fetchone() == (875085, 796804, 96235, 56018, 109135, 26710)
rows = []
for col in ("old_rule", "field_rule", "new_rule", "strict_rule"):
    for both in (True, False):
        where = "" if both else "where not (u and r)"
        n, m, a, b = q(
            f"select countif(u),countif(r),countif(u and {col}),countif(r and {col}) from study {where}"
        ).fetchone()
        rows.append(
            [
                col,
                "두 소속 포함" if both else "두 소속 제외",
                0,
                n,
                m,
                a * 100 / n,
                b * 100 / m,
                100 * (b / m - a / n),
            ]
        )
    for key in ("field", "topic"):
        for threshold in (1, 5, 10):
            # Both groups receive the observed weights of papers from institutes within common strata.
            n, m, a, b, k = q(
                f"""with cells as (
              select yr,{key},countif(u) nu,countif(r) nr,
                avg({col}::int) filter(where u) pu,avg({col}::int) filter(where r) pr
              from study where u<>r and {key} is not null group by 1,2
              having nu>={threshold} and nr>={threshold})
             select sum(nu),sum(nr),sum(nr*pu)/sum(nr),sum(nr*pr)/sum(nr),count(*) from cells"""
            ).fetchone()
            rows.append(
                [col, key + " × year", threshold, n, m, 100 * a, 100 * b, 100 * (b - a)]
            )
with (OUT / "contrast.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(
        [
            "기준",
            "비교",
            "칸별_최소편수",
            "대학_관측편수",
            "독립연구소_관측편수",
            "대학_비율",
            "독립연구소_비율",
            "차이_퍼센트포인트",
        ]
    )
    for row in rows:
        w.writerow([*row[:5], *[round(v, 5) for v in row[5:]]])
db.close()
