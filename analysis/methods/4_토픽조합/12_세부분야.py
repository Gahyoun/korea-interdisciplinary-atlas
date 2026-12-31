from base import *
import requests,io,pyarrow.parquet as pq,re,collections,time
B='https://openalex.s3.amazonaws.com/'
if not os.path.exists(H+'/sub.json'):
    x=requests.get(B+'?list-type=2&prefix=data/parquet/subfields/',timeout=60).text; ks=[k for k in re.findall('<Key>([^<]+)',x) if k.endswith('.parquet')]; o={}
    for k in ks:
        for r in pq.read_table(io.BytesIO(requests.get(B+k.replace('=','%3D'),timeout=120).content),columns=['id','display_name','field']).to_pylist(): o[r['id'].rsplit('/',1)[1]]=(r['display_name'],r['field']['id'].rsplit('/',1)[1])
    json.dump(o,open(H+'/sub.json','w'))
SB=json.load(open(H+'/sub.json')); print('세부분야',len(SB))
d=duckdb.connect(DB); d.execute(f"attach '{R}/run/atlas.duckdb' as a (read_only)")
def fitn(T,it=5000):
    r,c=T.sum(1),T.sum(0); a=r.copy(); b=c/c.sum()
    for _ in range(it):
        a=np.divide(r,b.sum()-b,out=np.zeros_like(r),where=r>0); nb=np.divide(c,a.sum()-a,out=np.zeros_like(c),where=c>0)
        if np.abs(nb-b).max()<1e-14: break
        b=nb
    M=np.outer(a,b); np.fill_diagonal(M,0); return M
ids=sorted(SB); ix={s:i for i,s in enumerate(ids)}; K=len(ids)
def mat(s2):
    T=np.zeros((K,K))
    for a,b,n in d.execute(f"select sf1,sf2,count(*) from a.core where sf1<>sf2 and s2>={s2} group by 1,2").fetchall(): T[ix[a],ix[b]]+=n
    return T
T=mat(.1); M=fitn(T); print('후보',int(T.sum()),'행합 오차',np.abs(M.sum(1)-T.sum(1)).max().round(6)); u=np.triu_indices(K,1); O=(T+T.T)[u]; E=(M+M.T)[u]; Sx=-np.log2((O+5)/(E+5))
T2=mat(.2); M2=fitn(T2); Sy=-np.log2(((T2+T2.T)[u]+5)/((M2+M2.T)[u]+5))
fo=np.array([FID[SB[i][1]] for i in ids]); same=fo[u[0]]==fo[u[1]]
print('쌍',len(O),'관측',int((O>0).sum()),'기대>=5',int((E>=5).sum()),'S>=1',int((Sx>=1).sum()),int(O[Sx>=1].sum()),'편  S<=-1',int((Sx<=-1).sum()),int(O[Sx<=-1].sum()),'편')
print('기대<5 쌍의 편수',int(O[E<5].sum()),' 같은 분야 안 S>=1 쌍',int(((Sx>=1)&same).sum()),int(O[(Sx>=1)&same].sum()),'편')
d.execute("create or replace table sp(sf1 varchar,sf2 varchar,zs double,zs2 double,po int,pe double)")
rows=[(ids[i],ids[j],float(s),float(z),int(o),float(e)) for i,j,s,z,o,e in zip(*u,Sx,Sy,O,E)]
import pyarrow as pa
c=list(zip(*(rows+[(b,a,*r) for a,b,*r in rows]))); t=pa.table({n:list(v) for n,v in zip(('sf1','sf2','zs','zs2','po','pe'),c)}); d.execute("create or replace table sp as select * from t")
d.execute("""create or replace table sc as with q as(select *,least(t1,t2) ta,greatest(t1,t2) tb from a.core where sf1<>sf2 and s2>=.1)
 select q.*,count(*) over(partition by ta,tb) n,sp.zs,sp.zs2,sp.pe,sp.po,cite.* exclude(wid) from q join sp using(sf1,sf2) left join cite using(wid)""")
assert d.execute('select count(*) from sc where zs>=1').fetchone()[0]==int(O[Sx>=1].sum()) and d.execute('select count(*) from sc where zs<=-1').fetchone()[0]==int(O[Sx<=-1].sum()); print('sc',d.execute("select count(*),count(c) from sc").fetchone())
# 공학 안팎: 26개 기준에서 공학이 낀 결합이 세부분야로는 어떻게 갈리는가
eng=[k for k,v in FID.items() if F[v]=='공학'][0]
print('공학 1·2순위 관여 후보 비율',d.execute(f"select avg((f1='{eng}' or f2='{eng}')::int) from cand").fetchone())
print('공학 세부분야 편수(1순위)',[(SB[a][0],n) for a,n in d.execute(f"select sf1,count(*) from a.core where f1='{eng}' group by 1 order by 2 desc").fetchall()])
print('분야 S 구간 × 세부분야 S 구간 (서로 다른 분야 후보, 편)'); g=lambda x:f"case when {x}<=-1 then '흔함' when {x}>=1 then '드묾' else '중간' end"
for r in d.execute(f"select {g('x.sf')} a,{g('y.zs')} b,count(*) from cand x join sc y using(wid) group by 1,2 order by 1,2").fetchall(): print(r)
print('고임팩트 사례 (n<=3,y<=2023,s2>=.2)'); 
print(' 26개',d.execute("select count(*),count(*) filter(p1),count(*) filter(p10) from cand where y<=2023 and p1 is not null and sf>=1 and n<=3 and s2>=.2").fetchone())
print(' 세부',d.execute("select count(*),count(*) filter(p1),count(*) filter(p10),count(*) filter(p1 and f1=f2) from sc where y<=2023 and p1 is not null and zs>=1 and n<=3 and s2>=.2").fetchone())
print(' 겹침(상위1%)',d.execute("select count(*) from cand x join sc y using(wid) where x.y<=2023 and x.p1 and x.sf>=1 and x.n<=3 and x.s2>=.2 and y.zs>=1 and y.n<=3").fetchone())
