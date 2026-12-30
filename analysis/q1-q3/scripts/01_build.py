"""원자료(OpenAlex 2026-10-14 공개본, 한국 기관 연결 논문 전수)에 연구지도의 원래 규칙(analysis.py, publish_data.py)을 다시 적용한다.
저널 목록과 기관 분류는 원본 파일(journals.csv, extra-journals.csv, scie2010.csv, all-insts.csv)을 그대로 쓴다."""
import duckdb, sys
c = duckdb.connect('run/atlas.duckdb'); q = c.execute
q("set lambda_syntax='ENABLE_SINGLE_ARROW'; set threads=4; set memory_limit='10GB'; set preserve_insertion_order=false; set temp_directory='run/tmp'")
q("""create or replace macro short(x) as regexp_extract(x,'[^/]+$');
create or replace table inst as select id, any_value(sector) sec, any_value(name) as name from read_csv('orig/all-insts.csv') group by id;
create or replace table journals as select distinct * from (
 select year::int y, issn, edition from read_csv('orig/journals.csv',types={'issn':'varchar'})
 union all select year::int, issn, edition from read_csv('orig/extra-journals.csv',types={'issn':'varchar'})
 union all select year::int, issn, edition from read_csv('orig/scie2010.csv',types={'issn':'varchar'}))""")
q("""create or replace table w as
select row_number() over()::int i, short(id) wid, doi, title, publication_year::int y, language lang, type, coalesce(is_retracted,false) ret,
 short(primary_location.source.id) src, primary_location.source.type st,
 list_distinct(list_transform(list_filter(list_append(coalesce(primary_location.source.issn,[]),primary_location.source.issn_l),x->x is not null),x->regexp_replace(upper(x),'[^0-9X]','','g'))) iss,
 list_reverse_sort(list_transform(coalesce(topics,[]),x->{'s':x.score::double,'t':short(x.id),'f':short(x.field.id),'sf':short(x.subfield.id)})) tp,
 list_transform(authorships,x->{'p':x.author_position,'c':coalesce(x.is_corresponding,false),
   'k':list_filter(list_transform(coalesce(x.institutions,[]),u->case when u.country_code='KR' then short(u.id) end),u->u is not null)}) au
from read_parquet('oa/kr/*.parquet') qualify row_number() over(partition by id)=1""")
print('전체 한국 연결 문헌', q('select count(*),count(distinct wid) from w').fetchone())
q("""create or replace table j as select wid i, bool_or(edition='SCIE') sc, bool_or(edition='SSCI') ss from
 (select i wid,y,unnest(iss) issn from w where st='journal') b join journals using(y,issn) group by 1""")
q("""create or replace table seat as select i, a.p='first' fr, a.c cr, a.k k, idx from
 (select i, unnest(au) a, generate_subscripts(au,1) idx from w) where len(a.k)>0""")
q("""create or replace table p as
select w.i,w.wid,w.y,w.lang,w.type,w.ret,w.src,w.st,len(w.au) team, len(list_filter(w.au,x->x.c))>0 hascorr,
 coalesce(s.kf,false) kf, coalesce(s.kc,false) kc, coalesce(j.sc,false) sc, coalesce(j.ss,false) ss,
 tp[1].f f1, tp[2].f f2, tp[1].t t1, tp[2].t t2, tp[1].sf sf1, tp[2].sf sf2, tp[1].s s1, tp[2].s s2, len(tp) nt,
 coalesce(tp[2].s>=0.1 and tp[1].f<>tp[2].f,false) mix
from w left join (select i,bool_or(fr) kf,bool_or(cr) kc from seat group by i) s using(i) left join j using(i)""")
# 주저자(제1 또는 교신) 자리의 기관 유형: 한 사람이 대학(U)과 연구소(R)를 함께 적었는가
q("""create or replace table sect as
with x as (select i,idx,unnest(k) id from seat where fr or cr),
 a as (select i,idx,list_distinct(list(coalesce(sec,'O'))) z from x left join inst using(id) group by i,idx)
select i, bool_or(list_contains(z,'U')) u, bool_or(list_contains(z,'R')) r, bool_or(list_contains(z,'H')) h, bool_or(list_contains(z,'C')) c, bool_or(list_contains(z,'O')) o,
 bool_or(list_contains(z,'U') and list_contains(z,'R')) same from a group by i""")
q("""create or replace view base as select * from p where type in ('article','review') and not ret and y between 2010 and 2025;
create or replace view core as select * from base where lang='en' and (kf or kc) and (sc or ss)""")
print('논문·리뷰', q("select count(*),countif(lang='en'),countif(lang='en' and (kf or kc)) from base").fetchone())
print('SCIE+SSCI 주저자', q("select count(*),countif(mix),countif(mix and s2>=.2),countif(sc),countif(ss) from core").fetchone())
