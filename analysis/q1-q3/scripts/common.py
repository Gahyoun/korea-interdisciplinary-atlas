import json, os, csv, duckdb, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.abspath(HERE + '/../../..')
RAW = os.environ.get('KR_RAW', '.')  # 원자료 작업 폴더. orig/, oa/, run/이 이 안에 있다.
OUT = HERE + '/../tables'; PRIVATE = RAW + '/run/private'; os.makedirs(OUT, exist_ok=True); os.makedirs(PRIVATE, exist_ok=True)
A = json.loads(open(REPO + '/data.js', encoding='utf-8').read().split('=', 1)[1].strip().rstrip(';'))
G, F, EN, K = A['groups'], A['fields'], A['en'], 26
P = [(2010, 2013), (2014, 2017), (2018, 2021), (2022, 2025)]; pn = lambda p: f'{p[0]}–{p[1]}'
FID = {f['id'].rsplit('/', 1)[1]: EN.index(f['display_name']) for f in json.load(open(RAW + '/oa/meta/fields.json'))}
iu = np.triu_indices(K, 1); sym = lambda M: (M + M.T)[iu]
def con(): c = duckdb.connect(RAW + '/run/atlas.duckdb', read_only=True); c.execute("set threads=4; set memory_limit='8GB'"); return c
def pub(ys, suf=0):
    T = np.zeros((K, K))
    for y in ys:
        for a, b, n in G[str(y*100+suf)]['pairs']: T[a, b] += n
    return T
def raw(c, cond='1=1', s=.1):
    T = np.zeros((K, K))
    for a, b, n in c.execute(f"select f1,f2,count(*) from core where f1<>f2 and s2>={s} and {cond} group by 1,2").fetchall(): T[FID[a], FID[b]] += n
    return T
def fit(r, c, it=3000):  # 1·2순위 분야 총수를 고정하고 같은 분야 칸은 비운 기대값 (준독립)
    M = np.ones((K, K)); np.fill_diagonal(M, 0)
    for _ in range(it):
        s = M.sum(1); M *= np.divide(r, s, out=np.zeros(K), where=s > 0)[:, None]
        s = M.sum(0); M *= np.divide(c, s, out=np.zeros(K), where=s > 0)[None, :]
    return M
def S(T): o, e = sym(T), sym(fit(T.sum(1), T.sum(0))); return -np.log2((o+5)/(e+5))
def eff(o): p = o[o > 0]/o.sum(); return float(np.exp(-(p*np.log(p)).sum()))
def save(name, head, rows):
    # 논문 제목이나 링크가 들어 있는 표는 저장소 밖에 둔다.
    with open(f"{PRIVATE if name.startswith('비공개') else OUT}/{name}.csv", 'w', newline='', encoding='utf-8-sig') as f: w = csv.writer(f); w.writerow(head); w.writerows(rows)
def show(head, rows):
    print(' | '.join(map(str, head)))
    for r in rows: print(' | '.join(f'{x:.2f}' if isinstance(x, float) else str(x) for x in r))
def pairname(k): return f'{F[iu[0][k]]}–{F[iu[1][k]]}'
