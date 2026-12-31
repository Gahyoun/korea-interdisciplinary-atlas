# 토픽 대신 참고문헌의 분야로 분과의 섞임을 다시 재고, 40번의 '강함'이 남는지 봄. openalex/extract5.py의 결과가 필요함
import csv, os
from pathlib import Path
import duckdb, numpy as np
from scipy.stats import hypergeom, spearmanr

H = Path(__file__).resolve().parent; RAW = os.environ['KR_RAW']; DRAW = 20  # 참고문헌을 20건으로 맞춤
read = lambda f: list(csv.DictReader(open(H/f, encoding='utf-8-sig', newline='')))
unit = {r['OpenAlex 세부분야 코드']: r['분과'] for r in read('입력/학과_세부분야_대응표.csv')}
base = {r['분과']: r for r in read('결과표/분과별_요약.csv')}
d = duckdb.connect(); d.execute(f"attach '{RAW}/run/atlas.duckdb' as a (read_only)")
d.execute('create table u(sf varchar, g varchar)'); d.executemany('insert into u values(?,?)', [(s, g) for s, g in unit.items() if g in base])
d.execute("create table p as select replace(wid,'W','')::bigint id, g, row_number() over(order by wid)-1 i from a.core join u on sf=sf1 where t1 is not null")
q = d.execute(f'''select i, m.sf//100-11 f, count(*) n from read_parquet('{RAW}/oa/cit/map/*.parquet') m
 join (select distinct i, ref from read_parquet('{RAW}/oa/cit/out/*.parquet') e join p using(id) where ref<>id) e on e.ref=m.id group by 1, 2''').fetchnumpy()
g = np.array([r[0] for r in d.execute('select g from p order by i').fetchall()]); M = np.zeros((len(g), 26), int); M[q['i'], q['f']] = q['n']
M, g = M[M.sum(1) >= DRAW], g[M.sum(1) >= DRAW]; N = M.sum(1)

def entropy(N, n):
    """N건 가운데 n건인 분야가 DRAW건을 뽑았을 때 엔트로피에 더하는 기댓값"""
    x = np.arange(1, DRAW+1); return -(hypergeom.pmf(x, N[:, None], n[:, None], DRAW)*x/DRAW*np.log2(x/DRAW)).sum(1)

r, f = np.nonzero(M); key, inv = np.unique(N[r]*10**6+M[r, f], return_inverse=True); within = np.bincount(r, entropy(key//10**6, key % 10**6)[inv], len(g))
out = []
for k in base:
    a = g == k; pool = np.round((M[a]/N[a, None]).mean(0)*1e6).astype(int); pool = pool[pool > 0]  # 논문마다 같은 무게
    out.append([base[k]['계열'], k, base[k]['판정'], int(a.sum()), entropy(np.full(len(pool), pool.sum()), pool).sum(), within[a].mean()])
size = {c: sum(x[0] == c for x in out) for c in dict.fromkeys(x[0] for x in out)}; final = []
for x in out:
    rank = 1+sum(y[0] == x[0] and y[4] > x[4] for y in out); final.append([*x[:4], round(x[4], 3), round(x[5], 3), round(x[4]-x[5], 3), rank, '예' if rank <= round(size[x[0]]/3) else '아니오'])
with open(H/'결과표/참고문헌으로_다시.csv', 'w', encoding='utf-8-sig', newline='') as h:
    csv.writer(h).writerows([['계열', '분과', '토픽 기준 판정', '참고문헌 20건 이상 논문 수', '분과 전체의 섞임(비트)', '논문 한 편 안(비트)', '논문 사이(비트)', '전체 섞임의 계열 안 순위', '계열 안 상위 1/3'], *final])
s = [x for x in final if x[2] == '강함']; print('강함', len(s), '남음', sum(x[-1] == '예' for x in s), '빠짐', [x[1] for x in s if x[-1] != '예'], '순위상관', round(spearmanr([x[4] for x in final], [float(base[x[1]]['다른 분야와 결합(%)']) for x in final])[0], 2))
