# 논문에 적힌 소속을 학교별 국문·영문 학과명에 맞춰 주저자의 학과 소계열을 정하고 분과로 묶음
# 학과명과 소계열: https://github.com/Gahyoun/korea-university-department-evolution 의 alluvial-en (KR_DEPT로 위치 지정)
# 소속 문자열: analysis/q1-q3/scripts/openalex/extract6.py. 논문별 결과는 작업 폴더에만 두고 공개하지 않음
import collections, csv, glob, json, os, re, unicodedata
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path
import duckdb, pyarrow as pa

H = Path(__file__).resolve().parent; RAW = os.environ['KR_RAW']; DEPT = os.environ['KR_DEPT']
nf = lambda s: unicodedata.normalize('NFKC', s)
clean = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^0-9a-z가-힣]+', ' ', nf(s).lower().replace('&', ' and ').replace('’', '').replace("'", ''))).strip()
bare = lambda s: re.sub(r'\(.*?\)', '', s).strip()  # 학교명에서 캠퍼스를 뺌
unit = {s: r['분과'] for r in csv.DictReader(open(H/'입력/분과_목록.csv', encoding='utf-8-sig')) for s in r['학과 소계열'].split(' / ')}
PRE = {'의예과': '의학', '치의예과': '치의학', '수의예과': '수의학', '한의예과': '한의학'}; UNCLASSED = {'', 'N.C.E.', 'N.C.E'}
VAGUE = set('korea korean japan japanese china chinese vietnam vietnamese global general advanced convergence science engineering future creative health interdisciplinary international graduate research technology'.split())  # 이것만으로는 학과를 알 수 없는 말
HEAD = r'(?:the |interdisciplinary |graduate |undergraduate |joint |major |global |integrated )*(?:departments?|dept|depts|school|schools|division|div|faculty|college|colleges|program|programs|programme|major|track|graduate school|graduate program|graduated school)(?: major| program| course)?(?: of| in| for)? (?:the )?'

def name(s):
    """학과명에서 department of, 학과처럼 조직을 뜻하는 말을 뺌"""
    t = re.sub('^'+HEAD, '', re.sub('^'+HEAD, '', clean(s))); t = re.sub(r' (?:major|program|department|dept|division|track|course|school|college)$', '', t)
    t = re.sub(r'(?:학과|학부|전공|과)$', '', t) if re.search('[가-힣]', t) else t
    return t if len(t) > 2 and t not in VAGUE else ''

rows = [r for f in sorted(glob.glob(f'{DEPT}/alluvial-en/*.json')) if not f.endswith('_index.json') for r in json.load(open(f, encoding='utf-8'))['labels']]
everywhere, here, school = collections.defaultdict(lambda: collections.defaultdict(set)), collections.defaultdict(collections.Counter), {}
for r in rows:  # r: 국문 학과명, 영문 학과명, …, [4] 국문 학교명, [5] 영문 학교명, [7] 소계열
    sub = PRE.get(r[7], r[7]); sub = unit.get(sub, sub)
    for x in filter(None, r[:2]):
        if name(x) and sub not in UNCLASSED: here[bare(r[4]), name(x)][sub] += 1; everywhere[name(x)][sub].add(r[4])
    for x in filter(None, r[4:6]):
        if len(clean(bare(x))) > 3: school[clean(bare(x))] = bare(r[4])
for s, *a in (('한국과학기술원', 'kaist', 'korea advanced institute of science and technology'), ('포항공과대학교', 'postech', 'pohang university of science and technology'), ('울산과학기술원', 'unist', 'ulsan national institute of science and technology'), ('광주과학기술원', 'gwangju institute of science and technology'), ('대구경북과학기술원', 'daegu gyeongbuk institute of science and technology')):
    for x in a: school.setdefault(x, s)
def vote(c, need):
    """소계열 하나가 need 이상을 차지할 때만 그 소계열"""
    k = max(c, key=lambda s: (c[s], s)); return k if c[k] >= need*sum(c.values()) else None
SAME = {k: v for k, c in here.items() if (v := vote(c, .6))}  # 같은 대학에서 그 학과명이 속한 소계열
ALL = {k: v for k, c in everywhere.items() if (v := vote({s: len(x) for s, x in c.items()}, .8))}  # 모든 대학에서 뜻이 같은 학과명
COLLEGE = ((r'dentistry|dental|치과|치의', '치의학'), (r'veterinary|수의', '수의학'), (r'(?:korean|oriental) medicine|한의', '한의학'), (r'pharmacy|pharmaceutical sciences|약학', '약학'), (r'(?:college|school|faculty) of nursing|간호대', '간호학'),
           (r'college of medicine|school of medicine|medical school|faculty of medicine|hospital|medical cent|medical college|의과대학|병원|의학전문', '의학'))
CLINIC = {'emergency medicine', 'radiology', 'rehabilitation medicine', 'physical medicine and rehabilitation', 'physical and rehabilitation medicine'}  # 응급구조학과·방사선학과 등과 영문 이름이 겹치는 진료과
either = lambda x: '|'.join(map(re.escape, sorted(x, key=len, reverse=True)))
FIND = re.compile(r'\b('+either(school)+r')\b'); RAWNAME = re.compile(r'\b(?:the )?(?:'+either({bare(x).lower() for r in rows for x in r[4:6] if x and len(x) > 4} | set(school))+r')\b', re.I)
CUT = re.compile(r'[,;|/()\[\]:]|\s[-–—]\s|\band\b(?=\s+(?:the\s+)?(?:dep|school|division|college|graduate|research|institute|center|centre|bk|kaist|brain korea|program))|\s(?=(?:college|graduate school|school|division|faculty) of)|(?<=[a-z])\s(?=department of)|\n|\s{2,}', re.I)
lead = lambda x: re.sub(r'^[\W\d_]+(?:[a-z](?=[A-Z]))?', '', x)  # 앞에 붙은 각주 번호

def assign(a):
    """소속 한 줄 → (분과, 근거)"""
    a = re.sub(r'(?:Electronic address|E-?mail).*$', '', nf(a)); t = clean(a); at = [school[x] for x in dict.fromkeys(FIND.findall(t))]
    if not at and not re.search(r'korea|seoul|busan|daejeon|daegu|gwangju|incheon|[가-힣]', t): return None, '해외 소속'
    part = [lead(x) for x in CUT.split(RAWNAME.sub(' , ', lead(a))) if x and x.strip()]; part.sort(key=lambda x: not re.search(r'(?i)dep|major|학과|전공', x)); part = [k for k in map(name, part) if k and k not in school]
    if any(k in CLINIC for k in part) and not re.search(r'(?:korean|oriental) medicine|veterinary', t): return '의학', '의약계 단과대학·병원'
    for k in part:
        for s in at:
            if (s, k) in SAME: return SAME[s, k], '같은 대학의 학과명'
    campus = at or re.search(r'univ|college|대학', t)  # 연구원과 기업은 학과로 보지 않음
    for r, s in COLLEGE:
        if re.search(r, t) and (campus or re.search('hospital|medical cent|병원', t)): return s, '의약계 단과대학·병원'
    for k in part if campus else []:
        if k in ALL: return ALL[k], '모든 대학의 학과명'
    for k in part if campus else []:  # '학과 and 연구소'처럼 이어 쓴 경우
        w = k.split(' and ')
        for j in range(len(w)-1, 0, -1):
            if re.search(r'institute|center|centre|research|bk21|laborator|program|asri', ' '.join(w[j:])):
                q = ' and '.join(w[:j])
                for s in at:
                    if (s, q) in SAME: return SAME[s, q], '같은 대학의 학과명'
                if q in ALL: return ALL[q], '모든 대학의 학과명'
    return None, '학과를 알 수 없음'

if __name__ == '__main__':
    d = duckdb.connect(); d.execute(f'''create table a as select id, fr, cr, aff from read_parquet('{RAW}/oa/aff/*.parquet', union_by_name=true) where list_contains(list_transform(inst, lambda z: z.country_code), 'KR')''')
    text = [r[0] for r in d.execute('select distinct unnest(aff) from a').fetchall() if r[0]]
    with Pool() as p: got = p.map(assign, text, chunksize=5000)
    d.register('t', pa.table({'a': text, 'u': [r[0] for r in got], 'h': [r[1] for r in got]}))
    # 국내 기관에 속한 제1저자, 없으면 국내 교신저자. 소속이 여럿이면 적힌 순서에서 학과가 확인된 첫 소속
    d.execute('''create table o as with r as (select id, fr, cr, u, h, i, max(fr::int) over(partition by id) f from (select id, fr, cr, unnest(aff) a, generate_subscripts(aff, 1) i from a) join t using(a))
      select id, arg_min(u, row(i, u, h)) filter(u is not null) u, coalesce(arg_min(h, row(i, u, h)) filter(u is not null), arg_min(h, row(i, h))) h from r where (f=1 and fr) or (f=0 and cr) group by 1''')
    d.execute(f"copy o to '{RAW}/oa/dept.parquet' (format parquet)")
    n = d.execute(f"select count(*) from read_parquet('{RAW}/oa/aff/*.parquet', union_by_name=true) group by id").fetchall(); how = d.execute('select h, count(*) from o group by 1 order by 2 desc').fetchall(); k = sum(x for _, x in how)
    with open(H/'결과표/학과_확인.csv', 'w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f).writerows([['근거', '논문 수', '비중(%)'], *((h, x, round(100*x/len(n), 1)) for h, x in how), ['주저자의 소속 표기 없음', len(n)-k, round(100*(len(n)-k)/len(n), 1)], ['전체', len(n), 100.0]])
    print(how, len(n))
