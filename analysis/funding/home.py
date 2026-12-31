"""Rebuild the home page from the same narrow classification. Aggregate output only."""
import argparse
import csv
import json
from pathlib import Path
from aggregate import OUT, prepare, pairs, classify

parser = argparse.ArgumentParser()
parser.add_argument("input", type=Path)
root = parser.parse_args().input
c = prepare(root)
q = c.execute
pairs(c)
classify(c)
c.fetchall()
c.read_parquet(str(root / "cohort.parquet")).create_view("cohort")
c.read_parquet(str(root / "lead.parquet")).create_view("lead")
c.read_csv(str(root / "all-insts.csv")).create_view("institutions")
# Use the first qualifying pair by topic rank (12, 13, 23). For (2,3) use rank 2 for lookups.
q(
    """create table m as select row_number() over(order by p.wid)::int i, p.wid,p.yr,p.kf,p.kc,p.sc,p.ss,p.ntis,
 z.basic='융복합' mix,z.strict='융복합' mix20,z.basic<>'미정' as eligible,
 case when z.far12 and z.s2>=.1 or z.far13 and z.s3>=.1 then z.i else z.j end as first_id,
 case when z.far12 and z.s2>=.1 then z.j else z.k end as second_id,
 case when first_id=z.i then p.f1 else p.f2 end as f1, case when first_id=z.i then p.name1 else p.name2 end as t from cohort p join classified z on p.wid=z.wid and p.yr=z.yr;
create table a as
select i, s.aid, s.fr, s.cr, ii, coalesce(ins.sector,'O') sec, ins.name org
from (select distinct wid,aid,fr,cr,unnest(string_split(ids,'|')) ii from lead) s
join m using(wid) left join institutions ins on ins.id=s.ii;
create table keys as
select i, (y*100+e*10+r)::int k,r
from m,unnest([0,yr]) y0(y),unnest([0,1,2]) e0(e),unnest([0,1,2]) r0(r)
where (e=0 or e=1 and sc or e=2 and ss) and (r=0 or r=1 and kf or r=2 and kc);
create table l as select k,i,aid,ii,org,sec,mix from a join keys using(i) join (select i,mix from m) using(i) where r=0 or r=1 and fr or r=2 and cr;"""
)
q(
    "drop table valid; drop table links; drop table classified; drop table source; drop table labels; drop table a; set threads=2; set memory_limit='3400MB'"
)
print(q("select count(*),count(distinct k) from keys").fetchone(), flush=True)
meta = q("select name,field from fields order by id").fetchall()
fields, en = map(list, zip(*meta))
assert len(fields) == len(en) == 26
fi = {f: i for i, f in enumerate(en)}
g = {}
for k, n, m, eligible, fr, cr, both, dual, m20, ntis in q(
    """select k,count(*),sum(mix),sum(eligible),sum(kf),sum(kc),sum(kf and kc),sum(sc and ss),sum(mix20),sum(ntis) from keys join m using(i) group by 1 order by 1"""
).fetchall():
    g[k] = {
        "n": n,
        "m": m,
        "el": eligible,
        "fr": fr,
        "cr": cr,
        "both": both,
        "dual": dual,
        "m20": m20,
        "supp": ntis,
        "pairs": [],
        "sectors": {},
        "topics": [],
    }
for k, a, b, n in q(
    "select k,first_id,second_id,count(*) n from keys join m using(i) where mix group by 1,2,3 order by k,n desc,first_id,second_id"
).fetchall():
    g[k]["pairs"].append([a, b, n])
for k, a, h in q(
    "select k,count(distinct aid),count(distinct ii) from l where mix group by k"
).fetchall():
    g[k].update(auth=a, inst=h)
for k, sec, n, m, a in q(
    "select k,sec,count(distinct i),count(distinct i) filter(where mix),count(distinct aid) filter(where mix) from l group by k,sec order by k,sec"
).fetchall():
    g[k]["sectors"][sec] = [n, m, a]
for k, n, m in q(
    """with g0 as (select k,i,mix,bool_or(sec='U') u,bool_or(sec='R') r from l group by k,i,mix) select k,countif(u and r),countif(u and r and mix) from g0 group by k"""
).fetchall():
    g[k]["overlap"] = [n, m]
# topic and institute names are referenced by local integer indices for compactness
dct = {}
orgs = {}


def tok(d, x):
    if x not in d:
        d[x] = len(d)
    return d[x]


td = {}
q(
    """create table details as select k,i,t,f1,aid,ii,org,sec from l join (select i,t,f1 from m) using(i) where mix and t is not null;"""
)
for k, t, f, n, a, h in q(
    """select k,t,f1,count(distinct i) n,count(distinct aid),count(distinct ii) from details group by k,t,f1 having n>=5 order by k,n desc,t,f1"""
).fetchall():
    row = [tok(dct, t), fi[f], n, a, h, [], {}]
    td[k, t, f] = row
    g[k]["topics"].append(row)
for k, t, f, sec, n in q(
    "select k,t,f1,sec,count(distinct i) from details group by k,t,f1,sec order by k,t,f1,sec"
).fetchall():
    if (k, t, f) in td:
        td[k, t, f][6][sec] = n
for k, t, f, org, sec, n, a in q(
    """with ins as (select k,t,f1,org,sec,count(distinct i) n,count(distinct aid) a from details where org is not null group by k,t,f1,org,sec having n>=5)
select * from ins qualify row_number()over(partition by k,t,f1 order by n desc,org)<=8 order by k,t,f1,n desc,org"""
).fetchall():
    td[k, t, f][5].append([tok(orgs, org), sec, n, a])
for k, x in g.items():
    x.setdefault("auth", 0)
    x.setdefault("inst", 0)
    assert (
        x["m"] == sum(p[2] for p in x["pairs"])
        and x["n"] == x["fr"] + x["cr"] - x["both"]
    )
    assert x["m20"] <= x["m"] <= x["el"] <= x["n"]
    if k % 100 < 10:
        assert x["n"] == sum(g.get(k + e, {}).get("n", 0) for e in [10, 20]) - x["dual"]
annual = []
for row in csv.DictReader((root / "audit.csv").open(encoding="utf-8-sig")):
    row = {k: int(v) for k, v in row.items()}
    y = row["yr"]
    if y < 2010:
        continue
    assert row["any_kr"] == row["first_kr"] + row["corr_kr"] - row["both_kr"]
    assert row["indexed"] == g[y * 100]["n"]

    row["mixed"] = g[y * 100]["m"]
    annual.append(row)
assert len(annual) == 16 and sum(r["indexed"] for r in annual) == g[0]["n"]
data = dict(
    years=annual, groups=g, fields=fields, en=en, topics=list(dct), orgs=list(orgs)
)


def jsave(f, data):
    s = json.dumps(
        data, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    ).replace("<", r"\u003c")
    Path(f).write_text("window.ATLAS=" + s + ";\n")


assert g[0]["n"] == 875085 and g[0]["m"] == 830 and len(g) == 153
assert all(row["sectors"]["R"][0] and row["sectors"]["U"][0] for row in g.values())
allowed = set(q("select i,j from distant").fetchall())
assert all((a, b) in allowed for row in g.values() for a, b, n in row["pairs"])
jsave(OUT.parent.parent / "distinct.js", data)
print({k: v for k, v in g[0].items() if k not in ["pairs", "topics"]})
c.close()
