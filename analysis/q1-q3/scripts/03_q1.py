from common import *
import collections
c = con(); q = c.execute; yr = {r['yr']: r for r in A['years']}
src = {x['id'].rsplit('/', 1)[1]: x for x in json.load(open(RAW+'/oa/meta/src.json'))}
print('## 1. 연도별 포착률')
st = {}
for r in csv.DictReader(open(REPO+'/coverage.csv', encoding='utf-8-sig')):
    st.setdefault((int(r['연도']), r['색인']), []).append(f"{r['근거 유형']}:{r['해당 판본의 고유 ISSN 수']}")
J = {(y, e): n for y, e, n in q("select y,edition,count(distinct issn) from journals group by 1,2").fetchall()}
R = q("""select y,count(*),avg((lang='en')::int)*100,avg((lang='ko')::int)*100,avg((lang is null)::int)*100,avg((lang not in ('en','ko'))::int)*100,
 100.0*countif(lang='en' and hascorr)/countif(lang='en'), 100.0*countif(lang='en' and kf and hascorr)/countif(lang='en' and kf),
 100.0*countif(lang='en' and (kf or kc) and not kf)/countif(lang='en' and (kf or kc)), 100.0*countif(lang='en' and (kf or kc) and (sc or ss))/countif(lang='en' and (kf or kc)),
 100.0*countif(lang='en' and nt<2)/countif(lang='en') from base group by y order by y""").fetchall()
h = ['연도', '재구성 논문·리뷰', '영문 %', '국문 %', '언어 미상 %', '그 밖 %', '교신 표시가 있는 영문 논문 %', '제1저자 국내 논문 중 교신 표시 %', '교신 표시로만 들어온 논문 %', 'SCIE+SSCI 목록 대조율 %', '토픽 2개 미만 %', '원본 영문 %', '원본 교신저자 국내/주저자 국내 %', '원본 SCIE+SSCI 대조율 %', 'SCIE 목록 ISSN', 'SSCI 목록 ISSN', 'SCIE 목록 근거', 'SSCI 목록 근거']
rows = [list(r) + [100*yr[r[0]]['eng']/yr[r[0]]['records'], 100*yr[r[0]]['corr_kr']/yr[r[0]]['any_kr'], 100*yr[r[0]]['indexed']/yr[r[0]]['any_kr'], J.get((r[0], 'SCIE'), 0), J.get((r[0], 'SSCI'), 0), ' '.join(st.get((r[0], 'SCIE'), ['없음'])), ' '.join(st.get((r[0], 'SSCI'), ['없음']))] for r in R]
show(h, rows); save('1a_연도별_포착률', h, rows)
print('\n## 2. 영문 비율이 뛴 이유')
A2 = {r[0]: r[1:] for r in q("""select y,count(*),countif(substr(wid,2)::bigint<4200000000),countif(aff),countif(kr) from ko where lang='ko' and not xpac and type in ('article','review') group by y""").fetchall()}
A3 = {r[0]: r[1:] for r in q("""select y,count(*),countif(regexp_matches(title,'[가-힣]')),countif(kr) from ko where not xpac and type in ('article','review') and src in (select src from krsrc) group by y""").fetchall()}
A4 = {r[0]: r[1:] for r in q("select y,countif(lang='en'),countif(lang='en' and substr(wid,2)::bigint<4200000000) from base group by y").fetchall()}
h = ['연도', '원본 영문 %', '원본 비영문 편수', 'OpenAlex 국문 논문 전체(기관 무관)', '그중 번호 42억 미만', '그중 소속 문자열 있음', '그중 한국 기관 연결', '국내 저널 논문 전체', '그중 한글 제목', '그중 한국 기관 연결', '한국 기관 영문 논문', '그중 번호 42억 미만']
rows = [[y, 100*yr[y]['eng']/yr[y]['records'], yr[y]['records']-yr[y]['eng'], *A2[y], *A3[y], *A4[y]] for y in range(2010, 2026)]; show(h, rows); save('1b_영문비율_원인', h, rows)
print('원본 비영문과 OpenAlex 국문 전체의 연도별 상관', np.corrcoef([r[2] for r in rows], [r[3] for r in rows])[0, 1])
print('목록 형식의 영향: 그해 목록과 다른 해 목록으로 대조했을 때 영문·주저자 논문의 대조율')
q("create temp table e as select b.i,b.y,unnest(w.iss) issn from base b join w using(i) where b.lang='en' and (b.kf or b.kc) and b.st='journal'"); den1 = dict(q("select y,count(*) from base where lang='en' and (kf or kc) group by y").fetchall())
L = {y0: dict(q(f"select e.y,count(distinct e.i) from e join (select distinct issn from journals where y={y0}) j using(issn) group by 1").fetchall()) for y0 in (2010, 2014, 2019, 2020, 2025)}; own = dict(q("select e.y,count(distinct e.i) from e join journals j on j.y=e.y and j.issn=e.issn group by 1").fetchall())
h = ['연도', '그해 목록 %', *[f'{y0}년 목록 %' for y0 in L]]; rows = [[y, 100*own[y]/den1[y], *[100*L[y0].get(y, 0)/den1[y] for y0 in L]] for y in range(2010, 2026)]; show(h, rows); save('1c_목록을_고정한_대조율', h, rows)
print('\n## 3. 편수를 맞춘 재표집과 전수, 측정 환경을 고정한 결과')
Sall = S(pub(range(2010, 2026))); rare, common = Sall >= 1, Sall <= -1; rng = np.random.default_rng(20261230)
q("""create temp table pan as with s as (select distinct src,unnest(iss) issn from w where st='journal')
 select src from s join journals using(issn) where y between 2010 and 2025 group by src having count(distinct y)=16"""); panel = 'src in (select src from pan)'
sets = {'공개 집계 전수': {y: pub([y]) for y in range(2010, 2026)}, '재구성 전수': {y: raw(c, f'y={y}') for y in range(2010, 2026)},
        '재구성·제1저자만': {y: raw(c, f'y={y} and kf') for y in range(2010, 2026)}, '재구성·16년 내내 수록된 저널만': {y: raw(c, f'y={y} and {panel}') for y in range(2010, 2026)}}
sets['재구성·저널 고정·제1저자'] = {y: raw(c, f'y={y} and kf and {panel}') for y in range(2010, 2026)}
den = {'공개 집계 전수': {y: G[str(y*100)]['n'] for y in range(2010, 2026)}}
for n, w in (('재구성 전수', '1=1'), ('재구성·제1저자만', 'kf'), ('재구성·16년 내내 수록된 저널만', panel), ('재구성·저널 고정·제1저자', f'kf and {panel}')): den[n] = dict(q(f'select y,count(*) from core where {w} group by y').fetchall())
h = ['조건', '연도', '전체 논문', '후보', '후보 %', '유효 조합 수', '드문 결합 %(후보 중)', '흔한 결합 %(후보 중)', '맞춘 편수', '유효 조합 수(재표집)', '2.5%', '97.5%', '드문 결합 %(재표집)', '2.5%', '97.5%']; rows = []
for n, Z in sets.items():
    m = min(int(t.sum()) for t in Z.values())
    for y, t in Z.items():
        o = sym(t); B = []
        for _ in range(500):
            x = rng.multivariate_hypergeometric(o.astype(int), m); B.append((eff(x), 100*x[rare].sum()/m))
        B = np.array(B); lo, hi = np.percentile(B, [2.5, 97.5], axis=0); mu = B.mean(0)
        rows.append([n, y, den[n][y], int(o.sum()), 100*o.sum()/den[n][y], eff(o), 100*o[rare].sum()/o.sum(), 100*o[common].sum()/o.sum(), m, mu[0], lo[0], hi[0], mu[1], lo[1], hi[1]])
save('1d_편수맞춤_추세', h, rows); show(h, [r for r in rows if r[1] in (2010, 2014, 2018, 2020, 2021, 2022, 2025)])
