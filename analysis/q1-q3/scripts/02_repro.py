from common import *
c = con(); T0 = pub(range(2010, 2026)); T1 = raw(c)
def key(T):
    s, o = S(T), sym(T); ix = {pairname(k): k for k in range(len(o))}
    return [int(o.sum()), int(o[s <= -1].sum()), int(o[s >= 1].sum()), round(float(s[ix['공학–재료과학']]), 2), round(float(s[ix['공학–의학']]), 2)]
n1 = c.execute('select count(*) from core').fetchone()[0]
want = [875085, 109135, 69039, 12446, -1.49, 1.35]; h = ['항목', '지시서', '공개 집계(data.js)', '원자료 재구성(2026-10-14판)', '재구성/지시서']
a, b = [G['0']['n']]+key(T0), [n1]+key(T1)
rows = [[n, w, x, y, round(y/w, 3) if i < 4 else ''] for i, (n, w, x, y) in enumerate(zip(['전체 논문', '후보 논문', 'S ≤ −1 논문', 'S ≥ 1 논문', '공학–재료과학 S', '공학–의학 S'], want, a, b))]
show(h, rows); save('0_재현', h, rows)
s0, s1 = S(T0), S(T1); ok = sym(T0) > 0
print('조합 325개 S의 상관', np.corrcoef(s0, s1)[0, 1], '분류 일치', np.mean(np.digitize(s0, [-1, 1]) == np.digitize(s1, [-1, 1])))
yr = {r['yr']: r for r in A['years']}
R = c.execute("""select y,count(*),countif(lang='en'),countif(lang='en' and kf),countif(lang='en' and kc),countif(lang='en' and (kf or kc)),
 countif(lang='en' and (kf or kc) and sc),countif(lang='en' and (kf or kc) and ss),countif(lang='en' and (kf or kc) and (sc or ss)),countif(lang='en' and (kf or kc) and (sc or ss) and mix) from base group by y order by y""").fetchall()
k = ['records', 'eng', 'first_kr', 'corr_kr', 'any_kr', 'scie', 'ssci', 'indexed', 'mixed']
h = ['연도'] + [x for n in ['한국 연결 논문·리뷰', '영문', '영문·제1저자 국내', '영문·교신저자 국내', '영문·주저자 국내', 'SCIE', 'SSCI', 'SCIE+SSCI', '융복합 후보'] for x in (n+' 원본', n+' 재구성')]
rows = [[r[0]] + [v for i, x in enumerate(k) for v in (yr[r[0]][x], r[i+1])] for r in R]
save('0_재현_연도별', h, rows)
show(['연도']+k, [[r[0]] + [round(r[i+1]/yr[r[0]][x], 3) for i, x in enumerate(k)] for r in R]+[['합'] + [round(sum(r[i+1] for r in R)/sum(yr[r[0]][x] for r in R), 3) for i, x in enumerate(k)]])
