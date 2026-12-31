from base import *
import glob,time
t=time.time(); d=duckdb.connect(DB); d.execute(f"attach '{R}/run/atlas.duckdb' as a (read_only)")
d.execute(f"""create or replace table cite as select replace(id,'https://openalex.org/','') wid,cited_by_count c,fwci,citation_normalized_percentile.is_in_top_1_percent p1,citation_normalized_percentile.is_in_top_10_percent p10,cited_by_percentile_year.min py from read_parquet('{R}/oa/cite/*.parquet',union_by_name=true)""")
print(d.execute("select count(*),count(distinct wid),count(c),count(fwci),count(p1),avg(p1::int),avg(p10::int) from cite").fetchall())
fs=FS(raw(duckdb.connect(R+'/run/atlas.duckdb',read_only=True)) if False else raw(d.execute('use a') and d)); d.execute('use '+os.path.basename(DB).split('.')[0])
fs2=FS(raw(d.execute('use a') and d,s=.2)); d.execute('use '+os.path.basename(DB).split('.')[0])
inv={v:k for k,v in FID.items()}
d.execute("create or replace table fp(f1 varchar,f2 varchar,sf double,sf2 double)")
for i,j,s,z in zip(*iu,fs,fs2): d.execute("insert into fp values(?,?,?,?),(?,?,?,?)",[inv[i],inv[j],s,z,inv[j],inv[i],s,z])
d.execute("""create or replace table cand as with q as(select *,least(t1,t2) ta,greatest(t1,t2) tb from a.core where f1<>f2 and s2>=.1)
 select q.*,count(*) over(partition by ta,tb) n,fp.sf,fp.sf2,cite.* exclude(wid) from q join fp using(f1,f2) left join cite using(wid)""")
print(d.execute("select count(*),count(c),count(fwci),count(p1) from cand").fetchall(),round(time.time()-t),'s')
print('분야 S>=1',d.execute("select count(*),count(*) filter(sf>=1),count(*) filter(sf>=1 and n<=3),count(*) filter(sf>=1 and n<=3 and y<=2023),count(*) filter(sf>=1 and n<=3 and y<=2023 and p1),count(*) filter(sf>=1 and n<=3 and y<=2023 and p10) from cand").fetchall())
