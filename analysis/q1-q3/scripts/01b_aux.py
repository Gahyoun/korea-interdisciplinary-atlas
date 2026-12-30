import duckdb
c=duckdb.connect('run/atlas.duckdb'); q=c.execute
q("""create or replace table aux as select regexp_extract(id,'[^/]+$') wid,is_xpac xpac,substr(created_date::varchar,1,10) created,primary_location.raw_type rt from read_parquet('oa/aux/*.parquet') qualify row_number() over(partition by id)=1;
create or replace table ko as select regexp_extract(id,'[^/]+$') wid,title,y::int y,lang,type,xpac,substr(created,1,10) created,regexp_extract(src,'[^/]+$') src,auth,aff,affkr,inst,kr from read_parquet('oa/ko/*.parquet',union_by_name=true) where y is not null qualify row_number() over(partition by id)=1""")
P=lambda s:[print(r) for r in q(s).fetchall()]
print('aux',q('select count(*),countif(xpac) from aux').fetchone(),'ko',q('select count(*),countif(xpac) from ko').fetchone())
P("select type,countif(not xpac),countif(xpac) from p join aux using(wid) group by 1 order by 2 desc limit 8")
print('core 중 xpac', q("select count(*),countif(xpac) from core join aux using(wid)").fetchone())
print('국문(lang=ko) 논문·리뷰, 확장분 제외: 연도, 전체, 저자있음, 소속 문자열 있음, 그중 한국 표기, 기관연결, 한국기관')
P("select y,count(*),countif(auth),countif(aff),countif(affkr),countif(inst),countif(kr) from ko where lang='ko' and not xpac and type in ('article','review') group by 1 order by 1")
print('국내 저널(src) 논문·리뷰, 확장분 제외: 연도, 전체, en, ko, 한글제목, 한글제목인데 en, 한국기관, 비영문 중 한국기관, 영문 중 한국기관')
P("""select y,count(*),countif(lang='en'),countif(lang='ko'),countif(regexp_matches(title,'[가-힣]')),countif(lang='en' and regexp_matches(title,'[가-힣]')),countif(kr),countif(kr and lang<>'en'),countif(kr and lang='en'),countif(aff)
 from ko where src in (select src from krsrc) and not xpac and type in ('article','review') group by 1 order by 1""") if q("select count(*) from information_schema.tables where table_name='krsrc'").fetchone()[0] else None
print('확장분만의 국문', q("select count(*),countif(kr) from ko where lang='ko' and xpac").fetchone(), q("select type,count(*) n from ko where lang='ko' and xpac group by 1 order by 2 desc limit 5").fetchall())
