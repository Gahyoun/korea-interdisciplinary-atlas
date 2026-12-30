from common import *
c = con(); q = c.execute
q("create temp table z as select c.*,s.u,s.r,s.h,s.same from core c join sect s using(i)")
print('의학을 빼면'); rows = []
for lab, w in (('전체', '1=1'), ('1순위가 의학', "f1='27'"), ('1순위가 의학이 아님', "f1<>'27'"), ('의학·병원 소속 저자 없음', "f1='27' and not h"), ('의학·병원 소속 저자 있음', "f1='27' and h")):
    a = q(f"select count(*),countif(mix) from z where u and not r and {w}").fetchone(); b = q(f"select count(*),countif(mix) from z where r and not u and {w}").fetchone()
    pa, pb = 100*a[1]/a[0], 100*b[1]/b[0]; rows.append([lab, *a, pa, *b, pb, pb-pa])
h = ['범위', '대학만 전체', '대학만 후보', '대학만 %', '연구소만 전체', '연구소만 후보', '연구소만 %', '차이 %p']; show(h, rows); save('3g_의학_제외', h, rows)
print('비의학 분야의 분해'); fl = [f for f in FID if f != '27']
def cells(w): return {r[0]: (r[1], r[2]) for r in q(f"select f1,count(*),countif(mix) from z where {w} and f1<>'27' group by 1").fetchall()}
a, b = cells('u and not r'), cells('r and not u'); na, nb = sum(v[0] for v in a.values()), sum(v[0] for v in b.values()); C = W = 0
for f in a: w1, w2, p1, p2 = a[f][0]/na, b[f][0]/nb, a[f][1]/a[f][0], b[f][1]/b[f][0]; C += 100*(w2-w1)*(p1+p2)/2; W += 100*(p2-p1)*(w1+w2)/2
print('구성', round(C, 2), '칸 안', round(W, 2)); up = sum(100*b[f][1]/b[f][0] > 100*a[f][1]/a[f][0] for f in a); print('연구소 후보율이 더 높은 분야', up, '/', len(a))
print('흔한·드문 결합의 비중 (후보 중)'); cls = S(pub(range(2010, 2026))); m = {(iu[0][k], iu[1][k]): v for k, v in enumerate(cls)}; rows = []
for lab, w in (('대학만', 'u and not r'), ('겸직', 'u and r and same'), ('공동연구', 'u and r and not same'), ('연구소만', 'r and not u')):
    n = r1 = c1 = 0; N = q(f'select count(*) from z where {w}').fetchone()[0]
    for x, y, k in q(f"select f1,f2,count(*) from z where mix and {w} group by 1,2").fetchall():
        v = m[tuple(sorted((FID[x], FID[y])))]; n += k; r1 += k*(v >= 1); c1 += k*(v <= -1)
    rows.append([lab, N, n, r1, 100*r1/n, 100*c1/n, 100*r1/N])
h = ['집단', '전체', '후보', '드문 결합 논문', '드문 결합 %(후보 중)', '흔한 결합 %(후보 중)', '드문 결합 %(전체 중)']; show(h, rows); save('3h_기관유형별_드문결합', h, rows)
print('한 사람이 함께 적은 대학–연구소 짝')
L = q("""with a as (select distinct seat.i,seat.idx,unnest(k) id from seat join z using(i) where (fr or cr) and u and r and same), x as (select i,idx,id,sec,name from a join inst using(id))
select u.name,r.name,count(distinct u.i) n from x u join x r on u.i=r.i and u.idx=r.idx and u.sec='U' and r.sec='R' group by 1,2 order by n desc limit 15""").fetchall(); show(['대학', '연구소', '논문'], L); save('3i_겸직_기관짝', ['대학', '연구소', '논문'], L)
R = q("""with a as (select distinct seat.i,seat.idx,unnest(k) id from seat join z using(i) where (fr or cr) and u and r and same), x as (select i,idx,id,sec,name from a join inst using(id))
select r.name,count(distinct r.i) n from x r where sec='R' group by 1 order by n desc limit 12""").fetchall(); show(['연구소', '논문'], R)
