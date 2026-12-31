# 40번의 편수와 두 결합 비중을 SQL 집계 없이 논문을 한 편씩 세어 확인함
import collections, csv, os
from pathlib import Path
import duckdb

H = Path(__file__).resolve().parent; read = lambda f: list(csv.DictReader(open(H/f, encoding='utf-8-sig', newline='')))
unit = {r['OpenAlex 세부분야 코드']: r['분과'] for r in read('입력/학과_세부분야_대응표.csv')}
area = {f: a for a, s in enumerate(('11 13 24 28 30', '12 14 18 20 32 33', '15 16 17 19 21 22 23 25 26 31', '27 29 34 35 36')) for f in s.split()}
n, a, b = (collections.Counter() for _ in range(3))
d = duckdb.connect(os.environ['KR_RAW']+'/run/atlas.duckdb', read_only=True)
cur = d.execute('select f1, sf1, f2, sf2, c.s2::float, tp[3].f, tp[3].sf, tp[3].s::float from core c join (select i, tp from w) using(i) where t1 is not null')
while rows := cur.fetchmany(100000):
    for f1, s1, *rest in rows:
        g = unit.get(s1); pairs = [f for f, s, v in (rest[:3], rest[3:]) if v is not None and v >= .1 and f != f1 and (g is None or unit.get(s) != g)]
        for k in {g, '전체'} - {None}: n[k] += 1; a[k] += bool(pairs); b[k] += any(area[f] != area[f1] for f in pairs)
bad = [r['분과'] for r in read('결과표/분과별_요약.csv') if (n[r['분과']], round(100*a[r['분과']]/n[r['분과']], 1), round(100*b[r['분과']]/n[r['분과']], 1)) != (int(r['논문 수']), float(r['다른 분야와 결합(%)']), float(r['다른 영역과 결합(%)']))]
print('전체', n['전체'], round(100*a['전체']/n['전체'], 1), round(100*b['전체']/n['전체'], 1)); print('다른 분과', bad or '없음')
raise SystemExit(bool(bad))
