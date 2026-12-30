from common import *
import random
c = con(); q = c.execute
src = {x['id'].rsplit('/', 1)[1]: x for x in json.load(open(RAW+'/oa/meta/src.json'))}; top = json.load(open(RAW+'/oa/meta/topics.json'))
print('## 기준을 바꾼 결과 전부')
h = ['자료', '2순위 점수', '구분값', '후보', '흔함 논문', '흔함 %', '중간 %', '드묾 논문', '드묾 %', '드묾 %(전체 논문 중)', '기대상 드묾 %', '드묾 % 2010–2013', '2014–2017', '2018–2021', '2022–2025', 'SCIE 드묾 %(전체 중)', 'SSCI 드묾 %(전체 중)', '흔한 조합 수', '드문 조합 수']; rows = []
n0 = {'pub': G['0']['n'], 'raw': q('select count(*) from core').fetchone()[0]}; nS = {('pub', x): G[str(x)]['n'] for x in (10, 20)}
nS |= {('raw', 10): q('select count(*) from core where sc').fetchone()[0], ('raw', 20): q('select count(*) from core where ss').fetchone()[0]}
for nm, kind, sc in (('공개 집계', 'pub', .1), ('재구성', 'raw', .1), ('재구성', 'raw', .2)):
    if kind == 'pub': T = pub(range(2010, 2026)); PT = [pub(range(a, b+1)) for a, b in P]; X = {s: pub([0], s) for s in (10, 20)}
    else: T = raw(c, s=sc); PT = [raw(c, f'y between {a} and {b}', sc) for a, b in P]; X = {10: raw(c, 'sc', sc), 20: raw(c, 'ss', sc)}
    s, o, e = S(T), sym(T), sym(fit(T.sum(1), T.sum(0)))
    for t in (.5, 1, 1.5):
        co, ra = s <= -t, s >= t; sh = lambda M, m: float(100*sym(M)[m].sum()/M.sum())
        rows.append([nm, sc, f'±{t}', int(o.sum()), int(o[co].sum()), sh(T, co), 100-sh(T, co)-sh(T, ra), int(o[ra].sum()), sh(T, ra), float(100*o[ra].sum()/n0[kind]), float(100*e[ra].sum()/e.sum())] + [sh(z, ra) for z in PT] + [float(100*sym(X[z])[ra].sum()/nS[kind, z]) for z in (10, 20)] + [int((co & (o > 0)).sum()), int(ra.sum())])
show(h, rows); save('2a_기준별_결과', h, rows)
s1, s2 = S(raw(c, s=.1)), S(raw(c, s=.2)); print('0.10과 0.20의 S 상관', np.corrcoef(s1, s2)[0, 1], '±1 분류 일치', np.mean(np.digitize(s1, [-1, 1]) == np.digitize(s2, [-1, 1])))
rows = [[pairname(k), int(o0), float(a), float(b)] for k, (o0, a, b) in enumerate(zip(sym(raw(c)), s1, s2))]; rows.sort(key=lambda r: -r[1]); save('2b_조합별_S', ['분야 조합', '편수(0.10)', 'S(0.10)', 'S(0.20)'], rows); show(['조합', 'n', 'S.1', 'S.2'], rows[:12])
print('2순위 점수의 분포(재구성, 흔함/중간/드묾별)')
cls = {(iu[0][k], iu[1][k]): ('흔함' if v <= -1 else '드묾' if v >= 1 else '중간') for k, v in enumerate(S(pub(range(2010, 2026))))}
L = q("select i,f1,f2,s1,s2,y from core where mix").fetchall(); B = {'흔함': [], '중간': [], '드묾': []}
for r in L: a, b = sorted((FID[r[1]], FID[r[2]])); B[cls[a, b]].append(r)
for k, v in B.items(): print(k, len(v), 's2 중앙값', round(float(np.median([x[4] for x in v])), 3), '0.20 이상 %', round(100*np.mean([x[4] >= .2 for x in v]), 1))
print('## 판정용 표본 200편')
rnd = random.Random(20261230); pick = []
for k, n in (('흔함', 67), ('중간', 66), ('드묾', 67)): pick += [(k, len(B[k]), n, x) for x in rnd.sample(sorted(B[k]), n)]
rnd.shuffle(pick); judge, key = [], []
for z, (k, N, n, x) in enumerate(pick, 1):
    wid, doi, title, s, t1, t2, y = q("select w.wid,w.doi,w.title,w.src,p.t1,p.t2,p.y from w join p using(i) where i=?", [x[0]]).fetchone()
    judge.append([z, title, doi or f'https://openalex.org/{wid}', (src.get(s) or {}).get('display_name'), y, top.get(t1), top.get(t2), '', '', '', ''])
    a, b = sorted((FID[x[1]], FID[x[2]])); key.append([z, wid, k, F[FID[x[1]]], F[FID[x[2]]], round(x[3], 3), round(x[4], 3), N, n, round(N/n, 2)])
save('비공개_판정표_200편', ['번호', '제목', '링크', '저널', '연도', '1순위 토픽', '2순위 토픽', '융복합인가 (예/아니오/모름)', '1순위 토픽이 맞나 (예/아니오)', '2순위 토픽이 맞나 (예/아니오)', '메모'], judge)
save('비공개_판정표_대조키', ['번호', 'OpenAlex ID', '층', '1순위 분야', '2순위 분야', '1순위 점수', '2순위 점수', '층 크기', '층 표본', '가중치'], key); print(len(judge), judge[0], key[0])
