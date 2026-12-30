from common import *
c = con(); q = c.execute; rng = np.random.default_rng(7)
print('기관 유형별 (원본 → 재구성)')
q("create temp table z as select c.*,s.u,s.r,s.same from core c join sect s using(i)")
N = {k: q(f"select count(*),countif(mix) from z where {w}").fetchone() for k, w in {'대학': 'u', '연구소': 'r', '둘 다': 'u and r', '대학만': 'u and not r', '연구소만': 'r and not u', '둘 다·한 사람 겸직': 'u and r and same', '둘 다·서로 다른 저자': 'u and r and not same'}.items()}
g = G['0']; o = {'대학': g['sectors']['U'][:2], '연구소': g['sectors']['R'][:2], '둘 다': g['overlap']}; o['대학만'] = [a-b for a, b in zip(o['대학'], o['둘 다'])]; o['연구소만'] = [a-b for a, b in zip(o['연구소'], o['둘 다'])]
h = ['집단', '원본 전체', '원본 후보', '원본 %', '재구성 전체', '재구성 후보', '재구성 %']; rows = [[k, *(o.get(k) or ['', '']), 100*o[k][1]/o[k][0] if k in o else '', *v, 100*v[1]/v[0]] for k, v in N.items()]; show(h, rows); save('3a_기관유형', h, rows)
fl = [f for f in FID] + [None]; nm = lambda f: F[FID[f]] if f else '토픽 없음'
def cells(w, by='f1'):
    return {r[0]: (r[1], r[2]) for r in q(f"select {by},count(*),countif(mix) from z where {w} group by 1 order by 1").fetchall()}
def kit(a, b):  # b(연구소) − a(대학): 구성, 분야 안
    ks = set(a) | set(b); na, nb = sum(v[0] for v in a.values()), sum(v[0] for v in b.values()); C = {}; W = {}
    for k in ks:
        (n1, m1), (n2, m2) = a.get(k, (0, 0)), b.get(k, (0, 0)); p1 = m1/n1 if n1 else m2/n2; p2 = m2/n2 if n2 else p1; w1, w2 = n1/na, n2/nb
        C[k] = 100*(w2-w1)*(p1+p2)/2; W[k] = 100*(p2-p1)*(w1+w2)/2
    return C, W, na, nb
def boot(a, b, B=1000):
    ks = sorted(set(a) | set(b), key=str); out = []
    def vec(d): v = [x for k in ks for x in (d.get(k, (0, 0))[1], d.get(k, (0, 0))[0]-d.get(k, (0, 0))[1])]; return np.array(v)
    va, vb = vec(a), vec(b)
    for _ in range(B):
        x, y = rng.multinomial(va.sum(), va/va.sum()), rng.multinomial(vb.sum(), vb/vb.sum())
        d = lambda t: {k: (int(t[2*i]+t[2*i+1]), int(t[2*i])) for i, k in enumerate(ks) if t[2*i]+t[2*i+1]}
        C, W, _, _ = kit(d(x), d(y)); out.append((sum(C.values()), sum(W.values())))
    return np.percentile(out, [2.5, 97.5], axis=0)
print('\n1.6%p의 분해: 기준 가중치를 셋 다 보인다'); rows = []
def three(a, b):  # 가중치 기준: 평균 / 연구소 구성 / 대학 구성
    na, nb = sum(v[0] for v in a.values()), sum(v[0] for v in b.values()); r = lambda d, k, e: d[k][1]/d[k][0] if d.get(k, (0, 0))[0] else e[k][1]/e[k][0]; ks = set(a) | set(b); w1 = {k: a.get(k, (0, 0))[0]/na for k in ks}; w2 = {k: b.get(k, (0, 0))[0]/nb for k in ks}
    I = 100*sum(w2[k]*(r(b, k, a)-r(a, k, b)) for k in ks); U = 100*sum(w1[k]*(r(b, k, a)-r(a, k, b)) for k in ks); return (I+U)/2, I, U
for lab, wa, wb in (('원집계(겹친 논문을 양쪽에 포함)', 'u', 'r'), ('겹친 논문 제외', 'u and not r', 'r and not u')):
    for bn, by in (('분야 26개', 'f1'), ('분야×연도', "coalesce(f1,'x')||y"), ('소분야 252개', 'sf1'), ('토픽 약 4,500개', 't1')):
        a, b = cells(wa, by), cells(wb, by); C, W, na, nb = kit(a, b); d = sum(C.values())+sum(W.values()); m = three(a, b)
        lo, hi = boot(a, b) if by == 'f1' and 'not' in wa else (['']*2, ['']*2); rows.append([lab, bn, d, d-m[0], m[0], d-m[1], m[1], d-m[2], m[2], lo[0], hi[0], lo[1], hi[1]])
h = ['집계', '구성을 맞춘 단위', '차이 %p', '구성(평균)', '칸 안(평균)', '구성(연구소 기준)', '칸 안(연구소 기준)', '구성(대학 기준)', '칸 안(대학 기준)', '구성 2.5%', '97.5%', '칸 안 2.5%', '97.5%']; show(h, rows); save('3b_분해', h, rows)
for s, w in (('SCIE', 'sc'), ('SSCI', 'ss'), ('제1저자만 국내', 'kf')) :
    C, W, *_ = kit(cells(f'u and not r and {w}'), cells(f'r and not u and {w}')); print(s, '차이', round(sum(C.values())+sum(W.values()), 2), '구성', round(sum(C.values()), 2), '칸 안', round(sum(W.values()), 2))
rows = []
for p in P:
    for s2 in (.1, .2):
        q(f"create or replace temp view zz as select * exclude(mix), (s2>={s2} and f1<>f2) mix from z where y between {p[0]} and {p[1]}")
        cc = lambda w: {r[0]: (r[1], r[2]) for r in q(f"select f1,count(*),coalesce(sum(mix::int),0)::int from zz where {w} group by 1 order by 1").fetchall()}
        C, W, na, nb = kit(cc('u and not r'), cc('r and not u')); rows.append([pn(p), s2, na, nb, sum(C.values())+sum(W.values()), sum(C.values()), sum(W.values())])
h = ['시기', '2순위 점수', '대학만', '연구소만', '차이 %p', '구성 %p', '칸 안 %p']; show(h, rows); save('3c_시기별_분해', h, rows)
print('\n기관 유형 × 1순위 분야 전체 논문 수'); a, b = cells('u and not r'), cells('r and not u'); d = cells('u and r'); U, Rr = cells('u'), cells('r'); C, W, na, nb = kit(a, b)
rows = [[nm(f), *U.get(f, (0, 0)), *Rr.get(f, (0, 0)), *a.get(f, (0, 0)), *b.get(f, (0, 0)), *d.get(f, (0, 0)), 100*a.get(f, (0, 0))[0]/na, 100*b.get(f, (0, 0))[0]/nb, 100*a[f][1]/a[f][0] if f in a else 0., 100*b[f][1]/b[f][0] if f in b else 0., C.get(f, 0.), W.get(f, 0.)] for f in fl if f in a or f in b]
rows.sort(key=lambda r: -r[1]); h = ['1순위 분야', '대학 전체', '대학 후보', '연구소 전체', '연구소 후보', '대학만 전체', '대학만 후보', '연구소만 전체', '연구소만 후보', '둘 다 전체', '둘 다 후보', '대학만 비중 %', '연구소만 비중 %', '대학만 후보율 %', '연구소만 후보율 %', '구성 기여 %p', '칸 안 기여 %p']
save('3d_기관유형×분야', h, rows); show([h[0], '대학만%', '연구소만%', 'p대학', 'p연구소', '구성', '칸안'], [[r[0], *r[11:]] for r in rows])
print('\n겹친 논문: 겸직과 공동연구'); rows = []
grp = {'대학만': 'u and not r', '한 사람 겸직': 'u and r and same', '서로 다른 저자': 'u and r and not same', '연구소만': 'r and not u'}
allc = cells('u or r', "coalesce(f1,'x')||y"); tot = sum(v[0] for v in allc.values())
def std(d): ks = [k for k in allc if d.get(k, (0, 0))[0] >= 5]; w = sum(allc[k][0] for k in ks); return 100*sum(allc[k][0]*d[k][1]/d[k][0] for k in ks)/w, 100*w/tot
DD = {k: cells(w, "coalesce(f1,'x')||y") for k, w in grp.items()}
for k, w in grp.items():
    n, m = q(f'select count(*),countif(mix) from z where {w}').fetchone(); s0, cv = std(DD[k]); B = []
    ks = list(DD[k]); arr = np.array([DD[k][x] for x in ks])
    for _ in range(500): mm = rng.binomial(arr[:, 0], arr[:, 1]/arr[:, 0]); B.append(std({x: (int(arr[i, 0]), int(mm[i])) for i, x in enumerate(ks)})[0])
    se = 196*np.sqrt(m/n*(1-m/n)/n); rows.append([k, n, m, 100*m/n, 100*m/n-se, 100*m/n+se, s0, *np.percentile(B, [2.5, 97.5]), cv, q(f'select avg(team) from z where {w}').fetchone()[0]])
h = ['집단', '전체', '후보', '후보 %', '2.5%', '97.5%', '분야·연도를 맞춘 후보 %', '2.5%', '97.5%', '맞춘 범위 %', '평균 저자 수']; show(h, rows); save('3e_겸직과_공동연구', h, rows)
R = q("select y,countif(r),countif(u and r),countif(u and r and same),countif(u and r and not same) from z group by y order by y").fetchall(); yy = {y: G[str(y*100)] for y in range(2010, 2026)}
h = ['연도', '연구소 논문', '대학 겹침 %', '겸직형 %', '공동연구형 %', '원본 겹침 %']; rows = [[y, r, 100*b/r, 100*s/r, 100*d/r, 100*yy[y]['overlap'][0]/yy[y]['sectors']['R'][0]] for y, r, b, s, d in R]; show(h, rows); save('3f_겹침의_추이', h, rows)
