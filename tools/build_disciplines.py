#!/usr/bin/env python3
"""연구 노트(index.html)의 '독립분과별 분야 결합' 항목을 만듦. 수치는 모두 analysis/disciplines/결과표에서 읽음.

사용법: python3 tools/build_disciplines.py
"""
import collections
import csv
import json
import re
from pathlib import Path

from note_parts import dec, details, items, num, row, table, verdict

ROOT = Path(__file__).resolve().parent.parent
BASE = 'analysis/disciplines'


def read(name):
    with open(ROOT / BASE / f'{name}.csv', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


# ---- 값 ----
rows = read('결과표/분과별_요약')
of = {r['분과']: r for r in rows}
ranks = read('결과표/조건별_순위')
total = {r['항목']: r['값'] for r in read('결과표/전체')}
groups = {g: [r for r in rows if r['계열'] == g] for g in dict.fromkeys(r['계열'] for r in rows)}
strong = [r['분과'] for r in rows if r['판정'] == '강함']
hits = lambda r: f"{r['상위 1/3에 든 조건 수']}/{r['전체 조건 수']}"
near, far = '다른 분야와 결합(%)', '다른 영역과 결합(%)'
at = {(r['분과'], r['조건']): r for r in ranks if r['신호'] == '다른 영역과 결합'}
OWN = '학과 계열도 자기 영역'


def without(signal):
    hit, seen = collections.Counter(), collections.Counter()
    for r in ranks:
        if r['신호'] != signal:
            seen[r['분과']] += 1
            hit[r['분과']] += int(r['계열 안 순위']) <= round(len(groups[r['계열']]) / 3)
    return {k for k in of if 3 * hit[k] >= 2 * seen[k]}


signals = list(dict.fromkeys(r['신호'] for r in ranks))
conds = {s: list(dict.fromkeys(r['조건'] for r in ranks if r['신호'] == s)) for s in signals}
always = set(strong).intersection(*(without(s) for s in signals))
edge = [k for k in strong if k not in always]
n_cond = sum(len(c) for c in conds.values())
join = ', '.join
bme = of['의공학']
refs = {r['분과']: r for r in read('결과표/참고문헌으로_다시')}
stay = [k for k in strong if refs[k]['계열 안 상위 1/3'] == '예']
leave = [k for k in strong if k not in stay]
how = {r['근거']: r for r in read('결과표/학과_확인')}
known = 100 - sum(float(how[k]['비중(%)']) for k in ('학과를 알 수 없음', '해외 소속', '주저자의 소속 표기 없음'))
named = {r['분과']: r for r in read('결과표/이름_대응과_비교')}
by_name = {k for k, r in named.items() if r['판정: 이름'] == '강함'}
CHECK = {'exact': '판정: 같은 대학의 학과명만', 'nobig': '판정: 가장 큰 대학 제외'}
passed = {c: {k for k, r in named.items() if r[v] == '강함'} for c, v in CHECK.items()}
few = {c: [k for k in strong if named[k][v] == '500편 미만'] for c, v in CHECK.items()}
core = [k for k in strong if k in stay and all(k in s for s in passed.values())]
moved = lambda c: f"{join(k for k in strong if k not in passed[c] and k not in few[c])}은 빠지고 {join(k for k in named if k in passed[c] and k not in strong)}가 들어옴. {join(few[c])}은 500편 미만이 됨."
same = sum(int(r['학과로 정한 논문 수']) * float(r['학과 논문 중 이름이 맞는 세부분야에 든 비중(%)'] or 0) for r in named.values()) / sum(int(r['학과로 정한 논문 수']) for r in named.values())
# 본문의 문장이 기대는 사실. 자료가 바뀌면 여기서 멈춤.
assert set(strong) == without(None) and n_cond == 30
assert bme['영역 결합의 계열 안 순위 범위'].startswith('1–1/') and bme['전체 분과에서 상위 1/3에 든 조건 수'] == bme['전체 조건 수'] == '30'
assert of['화학공학']['판정'] == '아님' and '의공학' in core
own = lambda k: f"{k} {dec(at[k, '기본']['값'], 1)}% → {dec(at[k, OWN]['값'], 1)}%"
dropped = [x.rsplit(' ', 1)[0] for x in total['500편 미만이라 뺀 분과'].split(' · ')]

cohort=int(how['전체']['논문 수'])
evidence=sum(int(how[k]['논문 수']) for k in ('같은 대학의 학과명','모든 대학의 학과명','의약계 단과대학·병원'))
bydept=evidence-int(how['의약계 단과대학·병원']['논문 수'])
complete=sum(int(r['전체 조건 수'])==n_cond for r in rows)
conservative=sum(int(r['상위 1/3에 든 조건 수'])*3>=2*n_cond for r in rows)
ref_n=sum(int(r['참고문헌 20건 이상 논문 수']) for r in refs.values())
assert (cohort,evidence,bydept,complete,conservative,ref_n)==(895493,670449,514161,46,11,501717)
assert len(core)==8 and len(always)==10 and len(stay)==9
# ---- 본문 ----
found = '\n'.join(f"- <b>{g}</b> {len(r)}개 중 {sum(x['판정'] == '강함' for x in r)}개\n  - "
                  + join(f'<span class="keep">{x["분과"]} {hits(x)}</span>' for x in r if x['판정'] == '강함') for g, r in groups.items())
body = [
    f'<p class="lead">인접 분야를 포함한 별도 분석임. {len(rows)}개 분과 중 기본 판정에서 {len(strong)}개가 상위권에 들었고, 참고문헌·학과명·최다 기관 제외 검사를 모두 통과한 분과는 {len(core)}개임.</p>',
    row('여러 조건에서 상위권인 분과', f'{len(rows)}개 중 {len(strong)}개', items(found + f'''
- 숫자는 {n_cond}개 조건 중 같은 계열에서 상위 1/3에 든 횟수임.
  - 논문이 적은 분과는 일부 조건을 계산하지 못해 분모가 작음.'''), jump='<a href="#disciplineTable" class="jump">전체 표 ↓</a>'),
    '<figure id="disciplineFig"><div class="plothead"><b>분과별 결합 비중</b><select id="disciplineGroup" aria-label="그림 3에 표시할 계열"><option value="">전체 계열</option>'
    + ''.join(f'<option>{g}</option>' for g in groups) + '</select></div><div id="disciplinePlot"></div>'
    '<figcaption><b>그림 3. 분과별 결합 비중.</b> 진한 점은 다른 영역, 옅은 점은 다른 분야와 결합한 논문의 비중임. 파란색은 강한 분과임. '
    f'오른쪽 숫자는 계열 안 상위 1/3에 든 조건 수임.</figcaption></figure>',
    row('비교 대상', '학과가 따로 있는 분과', items(f'''
- 4년제 대학에 학과 소계열이 있는 분과를 독립분과로 봄.
  - 논문에 적힌 주저자의 소속을 <a href="https://github.com/Gahyoun/korea-university-department-evolution">학교별 국문·영문 학과명</a>과 맞춰 분과를 정함.
  - 재구성한 {num(cohort)}편 중 같은 대학 학과명으로 439,862편(49.1%), 전국 학과명까지 포함해 {num(bydept)}편(57.4%)을 연결함.
  - 의약계 단과대학·병원 표기로 추정한 156,288편을 더하면 {num(evidence)}편(74.9%)임. 이 수치에는 학과명 미확인 논문도 포함됨.
  - 64개 분과에 배정한 652,006편 중 {num(total['비교한 논문'])}편을 비교함. 500편 미만인 {len(dropped)}개({join(dropped)})는 제외함.
- 방법론과 같이 공개본에서 다시 구성한 자료를 사용함. 본문의 분석 조건을 바꿔도 이 항목은 바뀌지 않음.''')),
    row('분야 결합의 네 지표', '토픽과 학술지 기준', items('''
- <b>다른 분야와 결합.</b> 점수 0.10 이상인 2·3순위 토픽이 26개 분야 중 다른 분야인 논문의 비중임.
- <b>다른 영역과 결합.</b> 1순위와 다른 영역에 속한 2·3순위 토픽이 점수 0.10 이상으로 관측된 논문 비중임. 자연·공학, 생명, 보건의료, 사회의 네 영역을 씀. 본문 비인접 판정의 세 분야군과 구별함.
- <b>다른 영역 지면.</b> 같은 학술지에 실린 다른 논문 중 영역이 다른 논문의 비중임.
- <b>상대 분야의 폭.</b> 결합 수를 60건으로 맞췄을 때, 상대 분야가 몇 개에 고르게 퍼진 것과 같은지를 나타냄.''')),
    row('판정', f'조건 {n_cond}개', items(f'''
- 같은 계열의 분과끼리 비교함. 30개 조건은 네 지표에서 계산 설정을 바꾼 값임. 자료가 겹치므로 독립적인 검증 30회로 해석하기 어려움.
- 계산 가능한 조건의 2/3 이상에서 계열 안 상위 1/3에 들면 ‘강함’, 1/3 이상 2/3 미만이면 ‘조건에 따라 다름’으로 표시함.
  - 모든 조건을 계산한 분과는 {complete}개임. 계산 불가를 모두 실패로 간주하면 인공지능공학(19/25)이 빠져 {conservative}개가 남음.'''), jump='<a href="#disciplineRules" class="jump">조건 목록 ↓</a>'),
    verdict(f'''
- 의공학과 논문 {num(bme['논문 수'])}편 중 537편({bme[far]}%)에서 1순위 토픽과 다른 영역이 관측됨.
  - 점수 하한을 0.10에서 0.20, 0.30으로 올리면 비중은 14.2%에서 7.3%, 3.5%로 낮아짐. 공학 내 순위는 세 조건 모두 1위임.
  - 학과가 속한 영역도 제외하면 376편(10.0%)임.
  - 기계공학은 {of['기계공학'][far]}%, 전기·전자공학은 {of['전기·전자공학'][far]}%, 전체 논문은 {total[far]}%임.
  - 계열을 나누지 않고 {len(rows)}개를 한꺼번에 비교해도 {n_cond}개 조건 모두에서 상위 1/3에 듦.
- 참고문헌, 같은 대학의 학과명, 분과별 최다 소속 기관 제외의 세 검사를 모두 통과한 분과는 {len(core)}개임.
  - {join(core)}
- 네 지표 중 어느 하나를 빼도 {len(always)}개는 강함으로 남음.
  - {join(edge)}은 기준선에 걸쳐 있음.
- 참고문헌 분야를 확인한 문헌이 20건 이상인 {num(ref_n)}편에서 분과별로 참고문헌을 모아 다양성을 계산함. {len(strong)}개 중 {len(stay)}개가 계열 안 상위 1/3에 남음.
  - {join(leave)}은 빠짐.''', f'''
- {len(strong)}개 분과가 가장 융합적인 학문임.''', f'''
- 분과를 무엇으로 정하는지에 따라 목록이 바뀜.
  - 64개 분과에 배정한 논문 중 1순위 세부분야의 이름을 이용한 분류도 같은 분과를 가리킨 비율은 {same:.0f}%임. 학과를 확인한 OpenAlex 의공학 논문 중 의공학과가 쓴 것은 {float(named['의공학']['이름이 맞는 세부분야 논문 중 그 학과의 비중(%)']):.0f}%임.
  - 두 방법에서 모두 강한 분과는 {len(by_name & set(strong))}개임. {join(k for k in named if k in by_name and k not in strong)}은 이름으로 정했을 때만 강했음.
- 결합이 잦아도 상대가 이웃 분야이면 강함에 들지 않음.
  - 화학공학은 {of['화학공학'][near]}%가 다른 분야와 결합하지만, 다른 영역과는 {of['화학공학'][far]}%임.''', f'''
- 같은 대학의 학과명과 정확히 맞은 논문만 쓰는 경우.
  - {moved('exact')}
- 분과마다 국내 주저자 논문이 가장 많이 연결된 기관을 빼는 경우.
  - {moved('nobig')}
- 학과가 속한 계열의 영역도 자기 영역으로 보는 경우. 다른 영역과 결합한 비중이 줄어듦.
  - {join(own(k) for k in ('도시·교통공학', '식품영양학', '산업공학'))}
- 소계열이 정해지지 않은 융합학과를 분과로 나눠 넣는 경우. 지금은 빠져 있음.'''),
    row('해석 범위', '', items(f'''
- 주저자의 학과를 기준으로 함. 공저자의 학과는 보지 않음.
  - 의대의 기초교실과 병원은 대부분 의학으로 묶임.
- 같은 이름의 학과도 대학마다 소계열이 다를 수 있음. 대학별 공시를 따름.
- 인문사회도 해당 연도 SCIE·SSCI 저널 목록과 ISSN을 대조한 영문 논문·리뷰만 포함함. 국내 발행 영문지를 포함하며 국문지와 단행본은 빠짐.
- 결합 비중은 연구의 질이나 실제 협업을 나타내지 않음.'''), cls='caution'),
]
MEANING = {'기본': '점수 0.10 이상, 전체 기간, 두 색인', '점수 0.20': '토픽 점수 하한을 0.20으로 올림', '점수 0.30': '토픽 점수 하한을 0.30으로 올림', '종합지 제외': '여러 분야를 고르게 싣는 학술지를 뺌',
           'SCIE만': 'SCIE 학술지만 셈', '2010–17': '앞 기간만 셈', '2018–25': '뒤 기간만 셈', OWN: '학과가 속한 계열의 영역과 결합한 것은 세지 않음',
           '가장 큰 토픽 제외': '분과에서 논문이 가장 많은 토픽을 뺌', '크기 보정': '무작위로 만났을 때 기대되는 비중으로 나눔'}
assert set(MEANING) == {c for v in conds.values() for c in v}
body.append(details('disciplineRules', f'{n_cond}개 조건의 내용', table('신호별로 적용한 조건', ['조건', *signals, '내용'],
            [(c, *('○' if c in conds[s] else '—' for s in signals), m) for c, m in MEANING.items()])
            + f'<p class="fine">○를 모두 더하면 {n_cond}개임. 계열별 상위 1/3은 ' + ', '.join(f'{g} {round(len(r) / 3)}위' for g, r in groups.items()) + '까지임.</p>'))
body.append(details('disciplineTable', f'{len(rows)}개 분과 전체 표', ''.join(
    f'<h3>{g}</h3>' + table(f'{g} 분과별 결합 비중', ['분과', '판정', '조건 수', '학과 수', '논문 수', '다른 분야 %', '다른 영역 %', '다른 영역 지면 %', '상대 폭', '함께 나온 분야'],
    [(r['분과'], r['판정'], hits(r), r['학과 수 2025'], num(r['논문 수']), r[near], r[far], r['다른 영역 지면(%)'], r['상대 분야의 폭'], r['함께 나온 분야 상위 3']) for r in L]) for g, L in groups.items())
    + '<p class="fine">학과 수는 2025년 4년제 대학의 학과 소계열 기준임(대학알리미 공시). 함께 나온 분야는 2·3순위 토픽에서 많은 순임.</p>'
    '<div class="sources">' + ''.join(f'<a href="{BASE}/{f}.csv" download>{t}</a>' for f, t in (('결과표/분과별_요약', '전체 표 CSV'), ('결과표/조건별_순위', '조건별 순위 CSV'), ('결과표/참고문헌으로_다시', '참고문헌으로 다시 잰 표 CSV'), ('결과표/이름_대응과_비교', '이름 대응과 비교 CSV')))
    + f'<a href="https://github.com/Gahyoun/korea-interdisciplinary-atlas/tree/main/{BASE}">계산 코드</a></div>'))
data = [{'name': r['분과'], 'group': r['계열'], 'strong': r['판정'] == '강함', 'verdict': r['판정'], 'hits': hits(r), 'n': int(r['논문 수']), 'near': float(r[near]), 'far': float(r[far])} for r in rows]
section = ('  <section id="disciplines" class="chapter"><p class="tag">05 · 비교</p><h2>독립분과별 분야 결합</h2>\n' + '\n'.join(body)
           + f'\n<script type="application/json" id="disciplineData">{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}</script></section>\n')
page = (ROOT / 'index.html').read_text(encoding='utf-8')
page, n = re.subn(r'(<!-- disciplines: .*? -->\n).*?(  <!-- /disciplines -->)', lambda m: m[1] + section + m[2], page, flags=re.S)
assert n == 1
(ROOT / 'index.html').write_text(page, encoding='utf-8')
print('강한 분과', len(strong), '신호를 빼도 남는 분과', len(always), '기준선', edge)
