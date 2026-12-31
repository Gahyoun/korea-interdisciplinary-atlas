# 학과가 따로 있는 분과마다 다른 분야와 결합한 정도를 네 신호로 재고, 조건을 바꿔 계열 안 순위를 냄
# 분과는 주저자의 학과(39번)로 정함. '이름'을 붙여 실행하면 이름이 비슷한 OpenAlex 세부분야로 정한 처음 방식을 따로 계산하고, '엄격'을 붙이면 같은 대학의 학과명과 맞은 논문만 쓰며, '큰대학'을 붙이면 분과마다 논문이 가장 많은 국내 기관의 논문을 뺌
import collections, csv, json, os, sys
from pathlib import Path
import duckdb, numpy as np
from scipy.stats import hypergeom

H = Path(__file__).resolve().parent; RAW = os.environ['KR_RAW']; BYNAME, STRICT, BIG = ('이름' in sys.argv, '엄격' in sys.argv, '큰대학' in sys.argv); OUT = Path(RAW)/'run'/('strict' if STRICT else 'nobig') if STRICT or BIG else H/'결과표'/('이름_기준' if BYNAME else ''); OUT.mkdir(exist_ok=True); MIN, DRAW = 500, 60  # 분과별 최소 편수, 폭을 잴 때 맞추는 결합 수
read = lambda f: list(csv.DictReader(open(H/'입력'/f, encoding='utf-8-sig', newline='')))
def save(name, head, rows):
    with open(OUT/f'{name}.csv', 'w', encoding='utf-8-sig', newline='') as f: csv.writer(f).writerows([head, *rows])

UNIT = {r['분과']: r for r in read('분과_목록.csv')}
SUB = {r['OpenAlex 세부분야 코드']: r['분과'] for r in read('학과_세부분야_대응표.csv')}
AREA = {f: a for a, s in {'생명': '11 13 24 28 30', '사회': '12 14 18 20 32 33', '자연·공학': '15 16 17 19 21 22 23 25 26 31', '보건의료': '27 29 34 35 36'}.items() for f in s.split()}
FIELD = dict(zip(range(11, 37), '농업·생물 예술·인문 생화학·분자생물 경영 화학공학 화학 컴퓨터과학 의사결정과학 지구과학 경제·금융 에너지 공학 환경과학 면역·미생물 재료과학 수학 의학 신경과학 간호·영양 약리·약학 물리·천문 심리학 사회과학 수의학 치의학 보건전문직'.split()))

d = duckdb.connect(); d.execute(f"attach '{RAW}/run/atlas.duckdb' as a (read_only)")
for t, m in (('sm', SUB if BYNAME else {'-': '-'}), ('dm', AREA), ('hm', {k: r['학과 계열의 영역'] for k, r in UNIT.items()})):
    d.execute(f'create table {t}(k varchar, v varchar)'); d.executemany(f'insert into {t} values(?,?)', list(m.items()))
d.execute("create table g as " + ("select replace(wid,'W','')::bigint id, v from a.core join sm on k=sf1" if BYNAME else f"select id, u v from '{RAW}/oa/dept.parquet' where u in (select k from hm){" and h='같은 대학의 학과명'" if STRICT else ''}"))
if BIG:
    d.execute(f"create table og as select distinct g.id, v, o.id org from g join read_parquet('{RAW}/oa/aff/*.parquet', union_by_name=true) f on f.id=g.id and (f.fr or f.cr), unnest(f.inst) q(o) where o.country_code='KR'")
    d.execute("create table bigorg as select v, arg_max(org, (n, org)) org, max(n) n from (select v, org, count(*) n from og group by all) group by 1")
    d.execute("delete from g where id in (select og.id from og join bigorg using(v, org))"); print(d.execute("select v, org, n from bigorg order by v").fetchall())
d.execute('''create table w as select c.t1, c.y, c.src, c.sc, c.f1, a.v g1, x.v d1, h.v home, c.s2::float s2, c.f2, b.v g2, y.v d2, w.tp[3].s::float s3, w.tp[3].f f3, e.v g3, z.v d3
 from a.core c join (select i, tp from a.w) w using(i) left join g a on a.id=replace(c.wid,'W','')::bigint left join sm b on b.k=c.sf2 left join sm e on e.k=w.tp[3].sf
 left join dm x on x.k=c.f1 left join dm y on y.k=c.f2 left join dm z on z.k=w.tp[3].f left join hm h on h.k=a.v where c.t1 is not null''')
d.execute('create table big as select g1 g, arg_max(t1, n) t from (select g1, t1, count(*) n from w where g1 is not null group by 1, 2) group by 1')

def breadth(v):
    """결합에서 DRAW건을 뽑았을 때 기대되는 엔트로피 H의 2^H. 난수 없이 초기하분포로 구함."""
    x = np.arange(1, DRAW+1); return float(2**-sum((hypergeom.pmf(x, v.sum(), n, DRAW)*x/DRAW*np.log2(x/DRAW)).sum() for n in v if n))

def calc(where='true', thr=.1, general=True, own=False):
    """분과별 편수와 네 신호. general=False면 종합지를 빼고, own=True면 학과 계열의 영역도 자기 영역으로 봄."""
    d.execute(f'''create or replace temp view v as select *, coalesce(s2>={thr} and f2<>f1 and (g1 is null or g2 is distinct from g1), false) a2, coalesce(s3>={thr} and f3<>f1 and (g1 is null or g3 is distinct from g1), false) a3 from w where {where}''')
    base = 'true' if 'big' in where else where  # 학술지 구성은 토픽을 빼기 전 기준
    d.execute(f'create or replace temp table jd as select src, d1, count(*) n from w where src is not null and {base} group by 1, 2')
    d.execute('create or replace temp table jj as select src, sum(n) n from jd group by 1')
    d.execute(f'create or replace temp table jh as select src, sum(n*n)/(sum(n)*sum(n)) hh from (select src, f1, count(*) n from w where src is not null and {base} group by 1, 2) group by 1')
    far = lambda i: f'(a{i} and d{i}<>v.d1' + (f' and d{i}<>home)' if own else ')')
    mine = ' - case when home<>v.d1 then coalesce(q.n, 0) else 0 end' if own else ''
    R = {r[0]: list(r[1:]) for r in d.execute(f'''select g1, count(*), avg(100*(a2 or a3)::int), avg(100*({far(2)} or {far(3)})::int),
      avg((jj.n - p.n{mine})::double/(jj.n-1)) filter(jj.n>=30 {'' if general else 'and 1/hh<5'})*100
      from v left join jd p on p.src=v.src and p.d1=v.d1 left join jd q on q.src=v.src and q.d1=home left join jj on jj.src=v.src left join jh on jh.src=v.src where g1 is not null group by 1''').fetchall()}
    P = collections.defaultdict(lambda: np.zeros(26, int))
    for g, f, n in d.execute('select g1, f, count(*) from (select g1, f2 f from v where a2 union all select g1, f3 from v where a3) where g1 is not null group by 1, 2').fetchall(): P[g][int(f)-11] += n
    for k in R: R[k].append(breadth(P[k]) if P[k].sum() >= DRAW else None)
    return R, P

BASE, PAIR = calc(); KEEP = [k for k in UNIT if BASE.get(k, [0])[0] >= MIN]
C = {'기본': BASE, '점수 0.20': calc(thr=.2)[0], '점수 0.30': calc(thr=.3)[0], '종합지 제외': calc(general=False)[0], 'SCIE만': calc('sc')[0],
     '2010–17': calc('y<=2017')[0], '2018–25': calc('y>=2018')[0], '학과 계열도 자기 영역': calc(own=True)[0], '가장 큰 토픽 제외': calc('t1 not in (select t from big where g=g1)')[0]}
expect = lambda c: dict(d.execute(f'select g1, avg(1-p) from w join (select {c}, count(*)::double/(select count(*) from w) p from w group by 1) using({c}) where g1 is not null group by 1').fetchall())
ef, ea = expect('f1'), expect('d1')  # 무작위로 만났을 때 다른 분야, 다른 영역일 확률
C['크기 보정'] = {k: [r[0], r[1]/ef[k], r[2]/ea[k], r[3]/ea[k], None] for k, r in BASE.items()}
common = ['점수 0.20', '점수 0.30']; span = ['SCIE만', '2010–17', '2018–25']
SIGNAL = {'다른 분야와 결합': (1, ['기본', '가장 큰 토픽 제외', *common, *span, '크기 보정']), '다른 영역과 결합': (2, ['기본', '가장 큰 토픽 제외', '학과 계열도 자기 영역', *common, *span, '크기 보정']),
          '다른 영역 지면': (3, ['기본', '가장 큰 토픽 제외', '학과 계열도 자기 영역', '종합지 제외', *span, '크기 보정']), '상대 분야의 폭': (4, ['기본', '점수 0.20', *span])}

ranks, hit, seen, order = [], collections.Counter(), collections.Counter(), collections.defaultdict(list); wide = hit.copy()
for s, (j, conds) in SIGNAL.items():
    for c in conds:
        L = sorted((k for k in KEEP if C[c].get(k) and C[c][k][j] is not None), key=lambda k: -C[c][k][j])
        for k in L[:round(len(KEEP)/3)]: wide[k] += 1
        for g in dict.fromkeys(r['계열'] for r in UNIT.values()):
            M = [k for k in L if UNIT[k]['계열'] == g]; top = round(sum(UNIT[k]['계열'] == g for k in KEEP)/3)
            for i, k in enumerate(M):
                ranks.append((g, k, s, c, C[c][k][0], round(C[c][k][j], 4), i+1, len(M))); hit[k] += i < top; seen[k] += 1
                if s == '다른 영역과 결합': order[k].append(i+1)
save('조건별_순위', ['계열', '분과', '신호', '조건', '논문 수', '값', '계열 안 순위', '비교한 분과 수'], ranks)
size = collections.Counter(UNIT[k]['계열'] for k in KEEP); G = list(dict.fromkeys(r['계열'] for r in UNIT.values())); out = []
for k in KEEP:
    r, h, n, g = BASE[k], hit[k], seen[k], UNIT[k]['계열']
    out.append((g, k, '강함' if 3*h >= 2*n else '조건에 따라 다름' if 3*h >= n else '아님', h, n, wide[k], UNIT[k]['학과 수 2025'], r[0], *(round(x, 1) for x in r[1:]),
                f'{min(order[k])}–{max(order[k])}/{size[g]}', ' · '.join(FIELD[i+11] for i in np.argsort(-PAIR[k])[:3])))
out.sort(key=lambda x: (G.index(x[0]), -x[3]/x[4], -x[9]))
save('분과별_요약', ['계열', '분과', '판정', '상위 1/3에 든 조건 수', '전체 조건 수', '전체 분과에서 상위 1/3에 든 조건 수', '학과 수 2025', '논문 수', '다른 분야와 결합(%)', '다른 영역과 결합(%)', '다른 영역 지면(%)', '상대 분야의 폭', '영역 결합의 계열 안 순위 범위', '함께 나온 분야 상위 3'], out)
calc(); allp = d.execute('''select count(*), avg((a2 or a3)::int)*100, avg(((a2 and d2<>d1) or (a3 and d3<>d1))::int)*100 from v''').fetchone()
save('전체', ['항목', '값'], [('1순위 토픽이 있는 논문', allp[0]), ('다른 분야와 결합(%)', round(allp[1], 1)), ('다른 영역과 결합(%)', round(allp[2], 1)), ('비교한 분과', len(KEEP)), ('비교한 논문', sum(BASE[k][0] for k in KEEP)), (f'{MIN}편 미만이라 뺀 분과', ' · '.join(f"{k} {BASE.get(k, [0])[0]}편" for k in UNIT if k not in KEEP))])
NAME = json.load(open(f'{RAW}/oa/meta/topics.json'))
tops = d.execute('select g1, t1, n, sum(n) over(partition by g1) total from (select g1, t1, count(*) n from w where g1 is not null group by 1, 2) qualify row_number() over(partition by g1 order by n desc, t1) <= 3 order by g1, n desc, t1').fetchall()
save('분과별_큰_토픽', ['분과', 'OpenAlex 토픽', '논문 수', '분과 안 비중(%)'], [(g, NAME[t], n, round(100*n/s, 1)) for k in KEEP for g, t, n, s in tops if g == k])
print(collections.Counter(x[2] for x in out), len(ranks), allp)
