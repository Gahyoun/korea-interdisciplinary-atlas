import duckdb, os
RAW = os.environ.get('KR_RAW', '.')
w=duckdb.connect(RAW+'/run/atlas.duckdb'); w.execute("create or replace table ab as select regexp_extract(id,'[^/]+$') wid,bool_or(abs) ab from read_parquet('"+RAW+"/oa/abs/*.parquet') group by 1"); w.close()
from common import *
c=con(); q=c.execute
O=G['0']; rows=[]
def st(lab,cond):
    r=q(f"select count(*),countif(mix),countif(mix and s2>=.2),countif(kf),countif(kc),countif(not kf) from core join ab using(wid) left join aux using(wid) where {cond}").fetchone(); rows.append([lab,*r,r[0]-O['n']])
rows.append(['원본(공개 집계)',O['n'],O['m'],O['m20'],O['fr'],O['cr'],O['n']-O['fr'],0])
st('재구성: 초록 조건 없음','1=1'); st('재구성: 초록 있는 논문만','ab.ab'); st('재구성: 초록 있고 확장 수록분 제외','ab.ab and not coalesce(xpac,false)')
h=['단계','전체','후보(0.10)','후보(0.20)','제1저자 국내','교신저자 국내','교신 표시로만 들어온 논문','원본과의 차이']; show(h,rows); save('0_차이의_원인',h,rows)
yr={r['yr']:r for r in A['years']}
R=q("select y,count(*),countif(ab.ab),countif(ab.ab and mix) from core join ab using(wid) group by y order by y").fetchall(); show(['연도','원본','재구성','초록 있음','비'],[[y,yr[y]['indexed'],n,m,round(m/yr[y]['indexed'],3)] for y,n,m,k in R])
print('한국 연결 논문·리뷰 전체', q("select count(*),countif(ab.ab),countif(ab.ab and lang='en') from base join ab using(wid)").fetchone(), '원본', sum(r['records'] for r in A['years']), sum(r['eng'] for r in A['years']))
print('유형 재분류', q("select type,countif(ab.ab) from p join ab using(wid) where not ret group by 1 order by 2 desc limit 5").fetchall())
# 초록 조건을 넣은 표에서도 핵심 수치가 같은가
T=np.zeros((K,K))
for a,b,n in q("select f1,f2,count(*) from core join ab using(wid) where mix and ab.ab group by 1,2").fetchall(): T[FID[a],FID[b]]+=n
s,o=S(T),sym(T); ix={pairname(k):k for k in range(len(o))}
print('초록 조건 재현값',int(o.sum()),int(o[s<=-1].sum()),int(o[s>=1].sum()),round(float(s[ix['공학–재료과학']]),2),round(float(s[ix['공학–의학']]),2))
z=q("select countif(s.u),countif(s.u and mix),countif(s.r),countif(s.r and mix) from core join sect s using(i) join ab using(wid) where ab.ab").fetchone(); print('대학·연구소',z,round(100*z[1]/z[0],2),round(100*z[3]/z[2],2))
