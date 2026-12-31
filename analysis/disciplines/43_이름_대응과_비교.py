# 처음에 쓴 이름 대응(OpenAlex 세부분야)과 실제 학과를 비교함. 40번을 네 번(그대로, 이름, 엄격, 큰대학) 실행한 뒤 돌림
import collections, csv, os
from pathlib import Path
import duckdb

H = Path(__file__).resolve().parent; RAW = os.environ['KR_RAW']
read = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig', newline='')))
sub = {r['OpenAlex 세부분야 코드']: r for r in read(H/'입력/학과_세부분야_대응표.csv')}; units = read(H/'입력/분과_목록.csv'); known = {r['분과'] for r in units}
d = duckdb.connect(); d.execute(f"attach '{RAW}/run/atlas.duckdb' as a (read_only)")
n = collections.Counter(); byname = collections.Counter()
for s, u, k in d.execute(f"select sf1, u, count(*) from a.core join '{RAW}/oa/dept.parquet' on id=replace(wid,'W','')::bigint where t1 is not null group by 1, 2").fetchall():
    m = sub[s]['분과'] if s in sub else None; byname[m] += k
    if u is not None: n['학과', u] += k; n['세부', m] += k; n['둘', u] += k*(u == m)
verdict = {k: {r['분과']: r['판정'] for r in read(p/'분과별_요약.csv')} for k, p in (('학과', H/'결과표'), ('이름', H/'결과표/이름_기준'), ('엄격', Path(RAW)/'run/strict'), ('큰대학', Path(RAW)/'run/nobig'))}
pc = lambda a, b: round(100*a/b, 1) if b and a >= 5 else ''  # 5편 미만은 비워 둠
out = [[r['계열'], r['분과'], n['학과', r['분과']], byname[r['분과']], pc(n['둘', r['분과']], n['학과', r['분과']]), pc(n['둘', r['분과']], n['세부', r['분과']]), *(verdict[k].get(r['분과'], '500편 미만') for k in ('학과', '이름', '엄격', '큰대학'))] for r in units]
with open(H/'결과표/이름_대응과_비교.csv', 'w', encoding='utf-8-sig', newline='') as f:
    csv.writer(f).writerows([['계열', '분과', '학과로 정한 논문 수', '이름으로 정한 논문 수', '학과 논문 중 이름이 맞는 세부분야에 든 비중(%)', '이름이 맞는 세부분야 논문 중 그 학과의 비중(%)', '판정: 학과', '판정: 이름', '판정: 같은 대학의 학과명만', '판정: 가장 큰 대학 제외'], *out])
both = sum(n['둘', u] for u in known); have = sum(n['학과', u] for u in known)
print('학과와 이름 대응이 같은 논문', both, have, pc(both, have)); [print(k, sorted(u for u, v in verdict[x].items() if v == '강함')) for k, x in (('학과', '학과'), ('이름', '이름'), ('엄격', '엄격'), ('큰대학', '큰대학'))]
