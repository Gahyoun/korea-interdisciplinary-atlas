from common import *
c = con(); q = c.execute; rng = np.random.default_rng(11)
print('## A. 전체 논문(같은 분야 결합 포함)으로 기대값을 다시 구해도 드문 결합의 증가가 남는가')
def full(cond, s=.1):
    T = np.zeros((K, K))
    for a, b, n in q(f"select f1,f2,count(*) from core where f1 is not null and f2 is not null and s2>={s} and {cond} group by 1,2").fetchall(): T[FID[a], FID[b]] += n
    return T
def ipf(r, cc, M, it=3000):
    M = M.copy()
    for _ in range(it): M *= (r/M.sum(1))[:, None]; M *= (cc/M.sum(0))[None, :]
    return M
PT = [full(f'y between {a} and {b}') for a, b in P]; T = sum(PT); r, k = T.sum(1), T.sum(0); E = np.outer(r, k)/T.sum()
s = -np.log2((sym(T)+5)/(sym(E)+5)); rare = {'후보 안의 기대값으로 정한 드문 결합': S(raw(c)) >= 1, '전체 논문의 기대값으로 정한 드문 결합': s >= 1}
print('전체표 논문 수', [int(t.sum()) for t in PT], '전체표 기준 S≥1 조합', int((s >= 1).sum()), '겹치는 조합', int((rare['후보 안의 기대값으로 정한 드문 결합'] & (s >= 1)).sum()))
rows = []
for nm, m in rare.items():
    for den in ('후보', '전체'):
        f = lambda M: float(100*sym(M)[m].sum()/(sym(M).sum() if den == '후보' else M.sum()))
        a, b = PT[0]/PT[0].sum(), PT[3]/PT[3].sum(); c1 = ipf(b.sum(1), b.sum(0), a+1e-9); c2 = ipf(a.sum(1), a.sum(0), b+1e-9)
        v = [f(a), f(c1), f(c2), f(b)]; mg = ((v[1]-v[0])+(v[3]-v[2]))/2; rows.append([nm, den, *[f(t) for t in PT], v[3]-v[0], mg, v[3]-v[0]-mg])
h = ['드문 결합의 정의', '분모', *map(pn, P), '변화 %p', '분야 크기의 몫 %p', '결합 관계의 몫 %p']; show(h, rows); save('4a_전체논문_기준_드문결합', h, rows)
f = lambda M: 100*sym(M).sum()/M.sum(); v = [f(a), f(c1), f(c2), f(b)]; mg = ((v[1]-v[0])+(v[3]-v[2]))/2; print('후보 비중(두 토픽 0.10 이상 논문 중)', [round(f(t), 2) for t in PT], '크기', round(mg, 2), '관계', round(v[3]-v[0]-mg, 2))
print('유효 조합 수의 크기 몫(재구성, 후보표)'); Q = [raw(c, f'y between {a} and {b}') for a, b in P]
def split(a, b, g):
    m = lambda t: (t.sum(1)/t.sum(), t.sum(0)/t.sum()); st = lambda R, C, M: np.array(ipf2(R, C, M)); v = [g(sym(x)) for x in (a/a.sum(), ipf2(*m(b), a+1e-3), ipf2(*m(a), b+1e-3), b/b.sum())]; k = ((v[1]-v[0])+(v[3]-v[2]))/2; return v[0], v[3], k, v[3]-v[0]-k
def ipf2(r, cc, M, it=3000):
    M = M.copy(); np.fill_diagonal(M, 0)
    for _ in range(it): M *= np.divide(r, M.sum(1), out=np.zeros(K), where=M.sum(1) > 0)[:, None]; M *= np.divide(cc, M.sum(0), out=np.zeros(K), where=M.sum(0) > 0)[None, :]
    return M
R0 = S(raw(c)) >= 1; sh = lambda o: 100*o[R0].sum()/o.sum(); med = F.index('의학'); inm = np.array([(i == med or j == med) for i, j in zip(*iu)])
rows = []
for lab, cond in (('두 저자', '1=1'), ('제1저자만', 'kf'), ('SCIE', 'sc'), ('SSCI', 'ss')):
    A0, B0 = raw(c, f'{cond} and y between 2010 and 2013'), raw(c, f'{cond} and y between 2022 and 2025'); e, d = split(A0, B0, eff), split(A0, B0, sh); rows.append([lab, *e, 100*e[2]/(e[1]-e[0]), *d])
h = ['조건', '유효 조합 수 2010–13', '2022–25', '크기 몫', '관계 몫', '크기 몫 %', '드문 결합 % 2010–13', '2022–25', '크기 몫 %p', '관계 몫 %p']; show(h, rows); save('4b_크기와_관계의_몫', h, rows)
o0, o3 = sym(Q[0])/Q[0].sum()*100, sym(Q[3])/Q[3].sum()*100; d = np.where(R0, o3-o0, 0); print('드문 결합 증가 중 의학', round(d[inm].sum(), 2), '/', round(d.sum(), 2)); print([(pairname(i), round(d[i], 2)) for i in np.argsort(-d)[:8]])
print('\n## B. 판이 바뀌면 조합의 분류가 얼마나 바뀌나'); a, b = S(pub(range(2010, 2026))), S(raw(c)); oa, ob = sym(pub(range(2010, 2026))), sym(raw(c)); cl = lambda v: np.where(v <= -1, '흔함', np.where(v >= 1, '드묾', '중간')); ca, cb = cl(a), cl(b)
print('재구성 논문 중 분류가 그대로인 비율', round(100*ob[ca == cb].sum()/ob.sum(), 1)); rows = [[pairname(i), int(oa[i]), int(ob[i]), float(a[i]), float(b[i]), ca[i], cb[i]] for i in np.argsort(-ob) if ca[i] != cb[i]]; h = ['조합', '원본 편수', '재구성 편수', '원본 S', '재구성 S', '원본 분류', '재구성 분류']; show(h, rows[:12]); save('2c_판에_따라_바뀐_조합', h, rows)
print('\n## C. 겸직과 공동연구, 의학 제외·토픽 고정'); q("create temp table z as select c.*,s.u,s.r,s.h,s.same from core c join sect s using(i)")
grp = {'대학만': 'u and not r', '한 사람 겸직': 'u and r and same', '서로 다른 저자': 'u and r and not same', '연구소만': 'r and not u'}; rows = []
base = {k: q(f"select t1,count(*),countif(mix) from z where {w} group by 1").fetchall() for k, w in grp.items()}; U = {t: (n, m) for t, n, m in base['대학만']}
for k, w in grp.items():
    n, m = q(f"select count(*),countif(mix) from z where {w}").fetchone(); n2, m2 = q(f"select count(*),countif(mix) from z where {w} and f1<>'27'").fetchone()
    L = [(x, y, *U[t]) for t, x, y in base[k] if t in U and U[t][0] >= 20]; N = sum(x[0] for x in L); obs = 100*sum(x[1] for x in L)/N; ex = 100*sum(x[0]*x[3]/x[2] for x in L)/N; se = 196*np.sqrt(sum(x[0]*(x[1]/x[0])*(1-x[1]/x[0]) for x in L))/N
    rows.append([k, 100*m/n, 100*m2/n2, 100*N/n, obs, ex, obs-ex, obs-ex-se, obs-ex+se])
h = ['집단', '후보 %', '의학 제외 후보 %', '같은 토픽을 맞춘 범위 %', '그 범위의 후보 %', '대학만 논문이 같은 토픽을 다뤘다면 %', '차이 %p', '2.5%', '97.5%']; show(h, rows); save('3j_토픽을_맞춘_비교', h, rows)
print(q("""with a as (select distinct seat.i,seat.idx,unnest(k) id from seat join z using(i) where (fr or cr) and u and r and same), x as (select i,idx,bool_or(name='과학기술연합대학원대학교') ust,bool_or(name='기초과학연구원') ibs from a join inst using(id) group by 1,2), y as (select i,bool_or(ust) ust,bool_or(ibs) ibs from x group by 1) select count(*),countif(ust),countif(ibs),countif(ust or ibs) from y""").fetchone(), '겸직 중 UST, IBS, 둘 중 하나')
print(q("""with a as (select distinct seat.i,seat.idx,z.y,unnest(k) id from seat join z using(i) where (fr or cr) and u and r and same), x as (select i,y,bool_or(name='과학기술연합대학원대학교') ust,bool_or(name='기초과학연구원') ibs from a join inst using(id) group by 1,2) select y,count(*),countif(ust),countif(ibs) from x group by 1 order by 1""").fetchall())
