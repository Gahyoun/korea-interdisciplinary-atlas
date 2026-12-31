"""Build disclosure-limited tables from local inputs. No individual keys are exported."""
import argparse
import math
import csv
import json
from pathlib import Path
import duckdb

OUT = Path(__file__).resolve().parent
BASES = ["인문사회", "공학", "의학·보건", "자연과학"]
KINDS = ["융복합", "인접", "단일"]
# Explicit conservative bridge exclusions, in addition to the three broad families.
# Psychology ↔ neuro/medical fields, decision science ↔ math/computing/engineering,
# agriculture ↔ environment/earth science, molecular ↔ chemistry, drugs ↔ chemistry.
NEAR = (
    {(23, x) for x in (14, 18, 19, 20)}
    | {(7, x) for x in (6, 12, 17)}
    | {(0, 13), (0, 9), (2, 5), (5, 21)}
)
NEAR |= {(b, a) for a, b in NEAR}


def eligible(i, j, groups):
    return groups[i] != groups[j] and (i, j) not in NEAR


def prepare(root):
    db = duckdb.connect()
    q = db.execute
    q(
        "set threads=3; set memory_limit='2500MB'; set preserve_insertion_order=false; set max_temp_directory_size='0B'"
    )
    db.read_parquet(str(root / "bybase.parquet")).create_view("papers")
    db.read_csv(str(root / "base_records.csv"), all_varchar=True).create_view(
        "registered"
    )
    db.read_csv(str(root / "base_budgets.csv"), all_varchar=True).create_view("budgets")
    db.read_csv(str(OUT / "fields.csv")).create_view("fields")
    db.read_csv(str(root / "base_works.csv")).create_view("topic_slots")
    db.read_csv(str(root / "topic_rules.csv")).create_view("topic_rules")
    # All source decisions stay local, including pairs below the release minimum.
    # Unordered topic pairs must have a single, explicit decision.
    assert q(
        """select count(*)=count(distinct (ta,tb)) and count(*)>0
                and countif(ta is null or tb is null or ta>=tb or keep is null or keep not in (0,1))=0
          from topic_rules"""
    ).fetchone()[0]
    assert q(
        "select keep from topic_rules where ta='T10063' and tb='T10920'"
    ).fetchone() == (0,)
    groups = dict(q("select id,area from fields").fetchall())
    assert (
        len(groups) == 26
        and not eligible(22, 16, groups)
        and not eligible(22, 12, groups)
    )
    assert eligible(22, 18, groups) and not eligible(23, 19, groups)
    q("create table distant(i int,j int)")
    db.executemany(
        "insert into distant values (?,?)",
        [(i, j) for i in groups for j in groups if eligible(i, j, groups)],
    )
    assert q("select count(*),count(distinct wid) from papers").fetchone() == (
        875085,
        875085,
    )
    q(
        """create table source as
      select p.wid,p.yr,p.base,p.method,a.base topical,
          a.id i,b.id j,c.id k, p.s1,p.s2,p.s3,
          x.i is not null oldfar12,y.i is not null oldfar13,z.i is not null oldfar23,
          x.i is not null and coalesce(r12.keep=1,false) far12,
          y.i is not null and coalesce(r13.keep=1,false) far13,
          z.i is not null and coalesce(r23.keep=1,false) far23,
          (p.s1>=.10 and p.s2>=.10 and x.i is not null and r12.keep is null)
          or (p.s1>=.10 and p.s3>=.10 and y.i is not null and r13.keep is null)
          or (p.s2>=.10 and p.s3>=.10 and z.i is not null and r23.keep is null) uncovered
      from papers p join topic_slots w using(wid,yr)
      left join fields a on a.field=p.f1
      left join fields b on b.field=p.f2 left join fields c on c.field=p.f3
      left join distant x on a.id=x.i and b.id=x.j
      left join distant y on a.id=y.i and c.id=y.j
      left join distant z on b.id=z.i and c.id=z.j
      left join topic_rules r12 on least(w.t1,w.t2)=r12.ta and greatest(w.t1,w.t2)=r12.tb
      left join topic_rules r13 on least(w.t1,w.t3)=r13.ta and greatest(w.t1,w.t3)=r13.tb
      left join topic_rules r23 on least(w.t2,w.t3)=r23.ta and greatest(w.t2,w.t3)=r23.tb;
      create table valid as select distinct project_number, year::int y,gov_funds::bigint amount
       from budgets where year::int between 2014 and 2023 and gov_funds::bigint>0
       and gov_funds::bigint<=total_funds::bigint;
      create table links as select distinct w.wid, w.yr, r.project_number, r.funded_year::int y, v.amount
       from registered r join source w on w.wid=r.wid and w.yr=r.pub_year::int
       left join valid v on v.project_number=r.project_number and v.y=r.funded_year::int
       where w.yr-r.funded_year::int between 0 and 2 and w.yr between 2016 and 2023;
    """
    )
    assert q(
        "select count(*)=count(distinct (project_number,y)) from valid"
    ).fetchone()[0]
    assert q(
        "select count(*),count(distinct wid),countif(i<>j and s2>=0.1),countif(uncovered) from source"
    ).fetchone() == (875085, 875085, 109135, 0)
    assert (
        q(
            "select count(*) from source where base not in ('인문사회','공학','의학·보건','자연과학')"
        ).fetchone()[0]
        == 0
    )
    return db


def pairs(db):
    # Expected counts under independence with a structural zero diagonal.
    # Preserve the original order-specific marginals of the wide two-topic table.
    fields = db.execute("select id,name,area from fields order by id").fetchall()
    ids = range(len(fields))
    obs = [[0 for j in ids] for i in ids]
    for i, j, n in db.execute(
        "select i,j,count(*) from source where s2>=.10 and i<>j group by all"
    ).fetchall():
        obs[i][j] = n
    r = list(map(sum, obs))
    c = list(map(sum, zip(*obs)))
    exp = [[float(i != j) for j in ids] for i in ids]
    for _ in range(500):
        for i in ids:
            scale = r[i] / sum(exp[i]) if r[i] else 0
            exp[i] = [v * scale for v in exp[i]]
        for j in ids:
            scale = c[j] / sum(row[j] for row in exp) if c[j] else 0
            for row in exp:
                row[j] *= scale
        if max(abs(sum(exp[i]) - r[i]) for i in ids) < 1e-8:
            break
    assert max(abs(sum(exp[i]) - r[i]) for i in ids) < 1e-8
    result = []
    rare = []
    for i, a, g in fields:
        for j, b, h in fields[i + 1 :]:
            n = obs[i][j] + obs[j][i]
            e = exp[i][j] + exp[j][i]
            score = math.log2((e + 5) / (n + 5))
            why = "같은 분야군" if g == h else "인접 예외" if (i, j) in NEAR else "비인접"
            result.append([a, b, g, h, why, n, round(e, 4), round(score, 5)])
            if why == "비인접" and score >= 1:
                rare.extend([(i, j), (j, i)])
    assert len(result) == 325 and sum(row[5] for row in result if row[7] >= 1) == 12446
    db.execute("create temp table rare_pairs(i int, j int)")
    db.executemany("insert into rare_pairs values (?,?)", rare)
    return result


def classify(db):
    # Every distinct pair, including ranks 2 and 3. A weak third label cannot add a field.
    db.execute(
        """create macro kind(i,j,k,s1,s2,s3,far12,far13,far23,t) as (
      case when i is null or s1 is null or s1<t then '미정'
       when (s2>=t and far12) or (s3>=t and (far13 or (s2>=t and far23))) then '융복합'
       when (s2>=t and i<>j) or (s3>=t and i<>k) then '인접' else '단일' end);
    """
    )
    # Keep the original field-only decision as its own sensitivity comparison.
    # A pair rejected by the topic screen can be ambiguous rather than adjacent.
    # Such papers must not inflate the adjacent reference group.
    db.execute(
        """create table labels as
           select *,
             kind(i,j,k,s1,s2,s3,oldfar12,oldfar13,oldfar23,.10) field_only,
             kind(i,j,k,s1,s2,s3,oldfar12,oldfar13,oldfar23,.20) field_strict,
             kind(i,j,k,s1,s2,s3,far12,far13,far23,.10) refined,
             kind(i,j,k,s1,s2,s3,far12,far13,far23,.20) refined_strict
           from source;
           create table classified as select l.*,
           case when field_only='융복합' and refined<>'융복합' then '세부 제외'
                else refined end as basic,
           case when field_strict='융복합' and refined_strict<>'융복합' then '세부 제외'
                else refined_strict end as strict,
           ((s1>=.10 and s2>=.10 and far12 and x.i is not null)
             or (s1>=.10 and s3>=.10 and far13 and y.i is not null)
             or (s2>=.10 and s3>=.10 and far23 and z.i is not null)) as rare
           from labels l left join rare_pairs x on l.i=x.i and l.j=x.j
           left join rare_pairs y on l.i=y.i and l.k=y.j left join rare_pairs z on l.j=z.i and l.k=z.j"""
    )
    assert (
        db.execute(
            """select countif(field_only='융복합'),
           countif(field_only='융복합' and i<>j and s2>=.10),
           countif(strict='융복합' and basic<>'융복합'),
           countif(basic='융복합' and field_only<>'융복합')
           from classified"""
        ).fetchone()
        == (26710, 25339, 0, 0)
    )
    assert (
        db.execute(
            "select count(*) from classified where rare and basic<>'융복합'"
        ).fetchone()[0]
        == 0
    )
    assert (
        db.execute(
            """select count(*) from classified where i=22 and j in (12,16) and
      (s3<0.10 or k in (12,16,22)) and basic='융복합'"""
        ).fetchone()[0]
        == 0
    )


def groups(db, scenario):
    attr = "topical" if scenario == "topic" else "base"
    cutoff = {"strict": "strict", "field_only": "field_only"}.get(scenario, "basic")
    start = 2019 if scenario == "late" else 2016
    restrict = (
        "and method in ('동일연도 공시 연결','동일연도 같은 대학 학과명')" if scenario == "school" else ""
    )
    if scenario == "rare":
        restrict = "and (basic<>'융복합' or rare)"
    years = "and l.y=w.yr" if scenario == "year" else ""
    db.execute(
        f"""create or replace temp table selected as
        select wid,yr,{attr} as base,{cutoff} as kind from classified
        where yr between {start} and 2023 and {attr} is not null {restrict} and {cutoff} in ('융복합','인접','단일');
        create or replace temp table hit as
        select w.*,l.project_number,l.y,l.amount from selected w left join links l on l.wid=w.wid {years};
        create or replace temp table grant_rows as select distinct base,kind,project_number,y,amount
          from hit where amount is not null;
        """
    )
    # Sensitivity removes shared projects on BOTH sides; original estimates keep both.
    if scenario == "exclusive":
        db.execute(
            """delete from grant_rows where (project_number,y) in (
             select project_number,y from grant_rows group by 1,2 having count(*)>1)"""
        )
    res = db.execute(
        """with doc as (select base,kind,count(distinct wid) n,
        count(distinct wid) filter(where project_number is not null) reg,
        count(distinct wid) filter(where amount is not null) verified from hit group by all),
        amt as (select base,kind,count(*) projects,
           quantile_cont(amount,[.25,.5,.75]) qs from grant_rows group by all)
        select base,kind,n,reg,verified,coalesce(projects,0),qs from doc left join amt using(base,kind)
        """
    ).fetchall()
    rows = []
    for base, kind, n, reg, ve, nt, qs in res:
        assert 0 <= ve <= reg <= n
        a, b, c = [round(x) for x in qs] if nt >= 10 else [None] * 3
        rows.append(
            dict(
                base=base,
                kind=kind,
                n=n,
                reg=reg,
                verified=ve,
                projects=nt,
                q1=a,
                median=b,
                q3=c,
            )
        )
    for base in BASES:
        for kind in KINDS:
            if not any(r["base"] == base and r["kind"] == kind for r in rows):
                rows.append(
                    dict(
                        base=base,
                        kind=kind,
                        n=0,
                        reg=0,
                        verified=0,
                        projects=0,
                        q1=None,
                        median=None,
                        q3=None,
                    )
                )
    assert len(rows) == 12
    return sorted(rows, key=lambda r: (BASES.index(r["base"]), KINDS.index(r["kind"])))


def report(db):
    result = {}
    for k in [
        "rare",
        "topic",
        "strict",
        "field_only",
        "late",
        "year",
        "school",
        "exclusive",
        "basic",
    ]:
        result[k] = groups(db, k)
    result["counts"] = list(
        db.execute(
            """select count(*),count(base),countif(base is not null and basic='미정'),
       countif(basic='융복합'),countif(base is not null and basic='융복합'),
       countif(base is not null and basic='융복합' and (s2<.1 or not far12)),
       countif(base is not null and base=topical),countif(base is not null and topical is not null)
       from classified where yr between 2016 and 2023"""
        ).fetchone()
    )
    result["amounts"] = list(
        db.execute(
            """select count(*),coalesce(countif(k>1),0),median(amount)::bigint from
       (select project_number,y,amount,count(*) k from grant_rows where kind='융복합' group by all)"""
        ).fetchone()
    )
    result["series"] = [
        list(row)
        for row in db.execute(
            """select yr,count(distinct wid),count(distinct wid)
        filter(where project_number is not null),count(distinct wid) filter(where amount is not null)
        from hit where kind='융복합' group by yr order by yr"""
        ).fetchall()
    ]
    result["missing"] = [
        list(row)
        for row in db.execute(
            """select coalesce(base,'미확인'),count(*),
        countif(basic='융복합'),countif(basic='미정'),countif(method='의약계 단과대학·병원')
        from classified where yr between 2016 and 2023 group by 1 order by 1"""
        ).fetchall()
    ]
    result["allYears"] = [
        list(row)
        for row in db.execute(
            """select yr,count(*),countif(basic='융복합'),
        countif(basic='인접'),countif(basic='단일'),countif(basic='미정'),
        countif(rare),countif(s2>=.10 and i<>j),countif(s2>=.10 and i<>j and basic='융복합'),countif(basic='세부 제외')
        from classified group by yr order by yr"""
        ).fetchall()
    ]
    assert all(row[1] == sum(row[2:6]) + row[9] for row in result["allYears"])
    result["baseYears"] = [
        list(row)
        for row in db.execute(
            """select y,base,kind,count(*),
        case when count(*)>=10 then round(quantile_cont(amount,0.5))::bigint end
        from grant_rows group by y,base,kind order by y,base,kind"""
        ).fetchall()
    ]
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input", type=Path)
    args = ap.parse_args()
    db = prepare(args.input)
    catalog = pairs(db)
    classify(db)
    result = report(db)
    db.close()
    result["catalog"] = catalog
    for name, cols in [
        ("catalog", ["분야1", "분야2", "분야군1", "분야군2", "판정", "상위2_관측", "상위2_기대", "S"]),
        (
            "allYears",
            [
                "발행연도",
                "전체",
                "융복합",
                "인접",
                "단일",
                "미정",
                "융복합_중_드문결합",
                "기존후보",
                "기존후보_중_융복합",
                "세부검토_제외",
            ],
        ),
        ("baseYears", ["과제연도", "기반", "결합", "고유 연차", "중앙값_원"]),
    ]:
        with (OUT / (name + ".csv")).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(cols)
            w.writerows(result[name])
    (OUT / "summary.js").write_text(
        "window.fundingSummary="
        + json.dumps(result, ensure_ascii=False, separators=(",", ":"))
        + ";\n",
        encoding="utf-8",
    )
    with (OUT / "summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "조건",
                "기반",
                "결합",
                "논문",
                "성과등록",
                "금액확인 논문",
                "고유 연차",
                "1사분위_원",
                "중앙값_원",
                "3사분위_원",
            ]
        )
        for name, rows in result.items():
            if rows and isinstance(rows[0], dict):
                for row in rows:
                    writer.writerow([name, *row.values()])
    print("검산 완료", result["counts"], result["amounts"])
