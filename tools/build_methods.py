#!/usr/bin/env python3
"""방법론 페이지(methods.html)를 만듦. 표와 본문의 수치는 analysis/methods/7_결과표에서 읽음.

사용법: pip install latex2mathml && python3 tools/build_methods.py
"""
import csv
import json
import re
from pathlib import Path

from latex2mathml.converter import convert

from note_parts import dec, details, items, num, row, table, verdict

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / 'analysis/methods/7_결과표'
C26, C41, C252 = '26개 분야', '공학만 나눔 41개', '세부분야 252개'
NAME = {C26: '26개 분야', C41: '공학 세분 41개', C252: '252개 세부분야'}


def read(name):
    with open(TABLES / f'{name}.csv', encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def tex(source):
    return f'<div data-formula="">{convert(source, display="block")}</div>'


def csv_link(name, label):
    return f'<a href="analysis/methods/7_결과표/{name}.csv" download>{label}</a>'


# ---- 값 ----
flow = [(r['단계'], int(r['남은 문헌'])) for r in read('표1_분석대상_선정')]
sets = {r['분류']: r for r in read('표2_결합한_분야_수')}
info = {(r['분류'], r['결합 분야 수 k'], r['토픽 점수 하한']): r for r in read('표3_정보량')}
# 1·2순위 기준, 비인접 기준, 집합 기준은 같은 표에서 합산하지 않음.
def external(path):
    with (ROOT / 'analysis' / path).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


years = external('funding/allYears.csv')
original, rebuilt = external('q1-q3/tables/0_차이의_원인.csv')[:2]
def total(key):
    return sum(int(r[key]) for r in years)


with open(ROOT / 'analysis/evidence/screen.csv', encoding='utf-8-sig') as f:
    screened = next(int(r['전체']) for r in csv.DictReader(f) if r['이전 범위'] == '전체')
n_topics = sum(int(sets[C26][k]) for k in ('한 분야로 합쳐짐', '둘', '셋'))
assert all(sum(int(r[k]) for k in ('한 분야로 합쳐짐', '둘', '셋')) == n_topics for r in sets.values())
assert total('전체') == int(original['전체']) and total('기존후보') == int(original['후보(0.10)'])
assert int(rebuilt['전체']) == flow[-1][1]
first_diff, corr_diff = [int(rebuilt[k]) - int(original[k]) for k in ('제1저자 국내', '교신 표시로만 들어온 논문')]
assert first_diff + corr_diff == flow[-1][1] - total('전체')
team = read('표4_저자수별_기준')
base = {(r['분류'], r['k'], r['저자 수']): r for r in team}
citation_rows = read('표5_피인용_비교')
cite = {(r['분류'], r['k'], r['피인용 기준']): r for r in citation_rows if r['비교'] == '저자 수 안 상위 5%'}
alternatives = [r for r in citation_rows if r['분류'] == C26 and r['k'] == '2' and r['피인용 기준'] == '상위 10%']
absolute = next(r for r in alternatives if r['비교'] == 'S≥1과 S≤−1')
runs_all = read('부표3_기준을_바꾼_결과')
runs = {c: [r for r in runs_all if r['분류'] == c and r['비교'] == '저자 수 안 상위 5%' and r['피인용 기준'] == '상위 10%'] for c in NAME}
solo = [float(r['차이 %p']) for r in runs_all if r['비교'].startswith('1인')]
assert flow[-1][1] == 895493 and len(solo) == 27 and max(solo) < 0 and all(len(v) == 9 for v in runs.values())
above = {c: sum(float(r['95% 하한']) > 0 for r in v) for c, v in runs.items()}
span = {c: (min(float(r['차이 %p']) for r in v), max(float(r['차이 %p']) for r in v)) for c, v in runs.items()}
assert above == {C26: 9, C41: 3, C252: 0} and all(float(r['95% 상한']) > 0 for r in runs[C252])
norm = lambda c, k, thr='0.1': info[c, k, thr]['보정한 T/(k-1)']
raw = lambda c, k: info[c, k, '0.1']['정보량 T(비트)']
only3 = 100 * float(info[C26, '3', '0.1']['보정한 셋 고유']) / float(info[C26, '3', '0.1']['보정한 T'])
b1, b8, b26 = (base[C252, '2', t] for t in ('1', '8–10', '26 이상'))
gap = float(b8['기준 s']) - float(b1['기준 s'])
gap2 = float(b8['분야·연도 평균과의 차이']) - float(b1['분야·연도 평균과의 차이'])
def ci(r, d=1):
    return f"{dec(r['차이 %p'], d, True)}%p(95% {dec(r['95% 하한'], d, True)}~{dec(r['95% 상한'], d, True)})"
def cell(r, d=1):
    return f"{dec(r['차이 %p'], d, True)} ({dec(r['95% 하한'], d, True)}, {dec(r['95% 상한'], d, True)})"
c26, c252, t10, t1 = cite[C26, '2', '상위 10%'], cite[C252, '2', '상위 10%'], cite[C26, '3', '상위 10%'], cite[C26, '3', '상위 1%']

# ---- 본문 ----
stages = [
    ('source', '자료', 'OpenAlex 공개본에서 국내 기관 소속 저자가 있는 문헌을 추출함', num(flow[1][1]), '건'),
    ('population', '분석 대상', '영문 · 국내 주저자 · SCIE 또는 SSCI', num(flow[-1][1]), '편'),
    ('fields', '결합한 분야', '점수 0.10 이상인 토픽이 둘 이상', num(n_topics), '편'),
    ('surprisal', '드문 정도', '관측 편수를 기대 편수와 비교해 비트로 나타냄', '', ''),
    ('normalize', '결합 분야 수의 정규화', '분야 수에 따라 정보량이 얼마나 달라지는지 비교함', '', ''),
    ('scale', '저자 수별 기준', '저자 수가 비슷한 논문의 평균에서 벌어진 폭을 잼', '', ''),
    ('citation', '피인용 비교', '분류·점수·보정값을 조합한 27가지 조건에서 비교함', '', ''),
    ('reproduce', '한계와 재현', '코드, 집계표, 기준을 바꾼 기록', '', ''),
]
pipeline = '<ol class="pipeline">' + ''.join(
    f'<li><a href="#{i}"><b>{t}</b><span>{d}</span>{f"<strong>{n}<small>{u}</small></strong>" if n else ""}</a></li>' for i, t, d, n, u in stages) + '</ol>'
props = [('자료', 'OpenAlex 2026년 10월 14일 공개본'), ('기간', '2010–2025년 발행'), ('분석 대상', f'논문 {num(flow[-1][1])}편'),
         ('주저자', '국내 기관에 소속된 제1저자 또는 교신저자'), ('연구 규모', '논문 한 편의 저자 수'), ('갱신', '2026년 12월 31일')]


def chapter(n, body):
    id_, title = stages[n - 1][:2]
    return f'<section id="{id_}" class="chapter"><p class="tag">{n:02d} · 방법론</p><h2>{title}</h2>{body}</section>'


top = flow[1][1]
flow_rows = [(a, num(b), '' if i == 0 else num(flow[i - 1][1] - b),
              '' if i == 0 else f'<span class="bar" style="--w:{100 * b / top:.1f}%"></span>') for i, (a, b) in enumerate(flow)]

chapters = [chapter(1, row('서지 자료', 'OpenAlex 공개본', items(f'''
- 공개본 파일별 기록 수의 합은 {num(flow[0][1])}건임. 대상 추출 단계에서 표본을 뽑지 않음.
- 2010–2025년에 발행되고 국내 기관에 소속된 저자가 한 명 이상인 문헌 {num(flow[1][1])}건을 추출함.
  - 발행 연도, 언어, 문헌 유형, 철회 여부, 출처를 사용함.
  - 저자의 순서, 교신저자 표시, 저자별 소속 기관을 사용함.
  - 토픽과 토픽 점수, 피인용 지표를 사용함.
''')) + row('학술지 목록', 'SCIE · SSCI', items('''
- 논문의 발행 연도와 같은 해의 학술지 목록에 ISSN이 있는지 확인함. 개별 논문의 Web of Science 수록 여부는 별도 확인이 필요함.
  - 2010–2025년 목록의 고유 ISSN은 24,768개임. 인쇄판과 전자판 ISSN이 함께 들어 있음.
- 2011–2013년 SCIE와 2017·2018·2020년 SSCI는 일부 학술지만 담긴 목록임.
'''), jump='<a href="coverage.csv" class="jump" download>목록 출처 ↓</a>') + row('두 자료의 차이', '주저자 조건별 순증감', items(f'''
- 기존 보관본 {num(total('전체'))}편과 재구성 자료 {num(flow[-1][1])}편의 차이는 {num(first_diff + corr_diff)}편임.
  - 국내 제1저자 조건을 충족한 논문은 {num(first_diff)}편 더 많고, 국내 교신저자 조건만 충족한 논문은 {num(-corr_diff)}편 더 적음.
  - 두 수는 집단별 순증감임. 새로 들어오거나 빠진 개별 논문, 교신 표시 변경의 기여분은 이 비교로 분리할 수 없음.
'''), 'caution', '<a href="analysis/q1-q3/tables/0_차이의_원인.csv" class="jump" download>주저자별 대조 ↓</a>')
    + table('자료와 판정 단위별 분모', ['자료', '분모', '판정 기준', '해당 논문'], [
        ('<a href="index.html#overview">본문 · 기관 비교</a>', num(total('전체')), '상위 세 토픽에 비인접 쌍이 있음', num(screened)),
        ('보관본 · 이전 집계', num(total('전체')), '1·2순위 분야가 다름', num(total('기존후보'))),
        ('재구성 · 이전 기준 적용', num(flow[-1][1]), '1·2순위 분야가 다름', num(rebuilt['후보(0.10)'])),
        ('재구성 · 이 페이지', num(flow[-1][1]), '26개 분야 중 둘 이상 관측', num(n_topics-int(sets[C26]['한 분야로 합쳐짐']))),
    ]) + '<p class="fine">모두 토픽 점수 하한 0.10을 적용함. 아래 희소성 분석은 인접 분야도 포함함. 본문의 비인접 후보만 골라 측정한 피인용 차이로 해석할 수 없음.</p>'),

chapter(2, '<p class="lead">아래 순서로 조건을 하나씩 적용하고, 단계마다 제외한 편수를 남김.</p>'
    + table('분석 대상을 고른 단계별 편수', ['단계', '남은 문헌', '제외한 문헌', '추출한 문헌 대비'], flow_rows, True)
    + row('주저자', '제1저자 또는 교신저자', items('''
- 해당 저자 본인의 소속에 국내 기관이 있을 때만 인정함. 공저자의 소속은 적용하지 않음.
  - 국내 제1저자 835,318편, 국내 교신저자 695,333편, 두 조건을 모두 충족한 논문 635,158편임.
- 교신저자 표시가 있는 논문은 712,538편(79.6%)임. 표시가 없으면 제1저자만으로 판정함.
''')) + row('색인과 유형', '중복 제거', items('''
- SCIE 목록 대조 862,284편, SSCI 목록 대조 63,798편임. 두 목록과 일치한 30,589편은 한 번만 셈.
- 논문(article) 888,501편, 리뷰(review) 6,992편임.
'''))),

chapter(3, row('세는 방법', '토픽에서 분야의 집합으로', items('''
- OpenAlex는 문헌마다 토픽을 최대 세 개 부여하고 0–1 사이의 점수를 매김.
- 점수가 0.10 이상인 토픽만 사용함.
  - 둘 이상인 논문은 220,081편(24.6%), 셋인 논문은 45,672편(5.1%)임.
- 같은 분야에 속한 토픽은 하나로 합침. 남은 분야의 집합을 <i>A</i>, 그 수를 <i>k</i>로 둠.
  - <i>k</i> = 1은 관측된 토픽이 같은 분야로 묶인 경우임. <i>k</i>가 2와 3인 논문만 희소성 비교에 사용함.
''')) + row('분류 세 가지', '분야를 나누는 폭', items('''
- <b>252개 세부분야</b>는 두 분야 결합의 기본 분류임.
- <b>26개 분야</b>는 두 분야와 세 분야의 결합을 비교할 때 사용함.
- <b>공학 세분 41개</b>는 26개 분야 중 공학만 16개 세부분야로 나눈 분류임.
  - 공학이 지나치게 넓게 묶여 생기는 영향을 확인하는 데 사용함.
''')) + table('분류별 결합 논문 수', ['분류', '한 분야', '두 분야 결합', '세 분야 결합', '기대 5편 이상(둘)', '기대 5편 이상(셋)'],
    [(NAME[c], num(sets[c]['한 분야로 합쳐짐']), num(sets[c]['둘']), num(sets[c]['셋']), sets[c]['둘 중 기대 5편 이상 조합에 든 비율 %'] + '%', sets[c]['셋 중 같은 비율 %'] + '%') for c in (C252, C41, C26)])
    + '<p class="fine">점수 0.10 이상인 토픽을 둘 이상 가진 220,081편만 분류함. 마지막 두 열의 분모는 각각 두 분야 결합과 세 분야 결합의 논문 수임. 기대 편수 5편 이상은 드문 결합 판정의 첫 조건임.</p>'),

chapter(4, row('기대 편수', '무작위로 만났다면', items('''
- 각 분야가 결합 논문에 등장한 횟수는 그대로 두고, 분야끼리는 무작위로 만난다고 가정함.
''') + tex(r'E_A=\prod_{i\in A} w_i,\quad \sum_{A\ni i}E_A=n_i') + items('''
- <i>n<sub>i</sub></i>는 분야 <i>i</i>가 등장한 논문 수임. <i>w<sub>i</sub></i>는 둘째 식을 충족하도록 반복 계산으로 구함.
  - 결합한 분야 수 <i>k</i>마다 따로 계산함.
  - 같은 분야가 두 번 들어간 조합은 처음부터 제외함.
''')) + row('surprisal', '단위 비트', items('''
- 관측 편수 <i>O<sub>A</sub></i>가 기대 편수보다 적을수록 값이 커짐.
''') + tex(r's(A)=-\frac{1}{k-1}\log_2\frac{O_A+5}{E_A+5}') + items('''
- 0이면 기대한 만큼, 양수면 기대보다 드물게, 음수면 기대보다 자주 나타난 조합임.
  - 26개 분야의 공학–의학은 기대 7,628편, 관측 3,027편으로 +1.33비트임.
  - 공학–재료과학은 기대 4,192편, 관측 12,136편으로 −1.53비트임.
- 5를 더하는 것은 편수가 적은 조합의 값이 지나치게 커지는 일을 막기 위함임.
- 조합의 드문 정도이며, 연구의 질이나 독창성을 직접 나타내지 않음.
''')) + row('판정할 수 있는 조합', '두 조건 모두 충족', items('''
- 기대 편수가 5편 미만이면 관측이 없더라도 드물다고 판정하지 않음.
- 관측 편수가 우연히 나올 수 있는 범위보다 적을 때만 드문 조합으로 봄.
  - 기대 편수를 평균으로 하는 포아송 분포의 하위 2.5% 분위수보다 관측 편수가 작아야 함. 여러 조합을 동시에 검사할 때의 오류율을 보정하지 않은 탐색 기준임.
- 아래 피인용 비교에서는 여기에 저자 수 구간 내 순위 조건을 추가함. <a href="funding.html#rule">연구비 노트</a>에서는 1·2순위의 방향별 합계를 고정해 구한 희소성 점수 1 이상을 별도 조건으로 사용함.
'''))),

chapter(5, row('정규화가 필요한 까닭', '둘과 셋은 눈금이 다름', items('''
- 결합하는 분야가 늘면 가능한 조합과 정보량이 함께 늘어남.
  - 가능한 조합은 26개 분야에서 둘일 때 325개, 셋일 때 2,600개임.
- 조합에 비해 논문이 적으면 무작위로 만나도 정보량이 0보다 크게 나옴.
''')) + row('계산', '우연한 몫을 빼고 나눔', tex(r'T_k=\sum_A \frac{O_A}{N_k}\log_2\frac{O_A}{E_A},\quad \hat T_k=\frac{T_k-b_k}{k-1}') + items('''
- <i>T<sub>k</sub></i>는 관측한 조합 분포와 분야별 총수를 맞춘 기대 분포 사이의 KL 발산임. <i>N<sub>k</sub></i>는 고유 분야가 <i>k</i>개인 논문 수임.
- <i>b<sub>k</sub></i>는 우연한 몫임. 기대 모형에서 같은 편수를 반복해 뽑아 추정함.
  - 26개와 41개 분류의 세 분야 결합은 쌍별 동시 출현 횟수를 맞춘 모형에서 반복 추출해 우연한 몫을 추정함. 원래 정보량을 구하는 기대 모형은 분야별 총수만 맞춤.
  - 모의 추출 횟수는 조건별 12회, 252개 세부분야의 세 분야 결합은 4회임. 보정값의 작은 차이는 반복 횟수에 민감할 수 있음.
- <i>k</i> − 1로 나눈 값은 분야 수가 다른 집단을 비교하기 위한 평균임. 같은 논문에 한 분야를 더했을 때의 증가분을 측정하지 않음.
''')) + '<figure><div id="normPlot"></div><figcaption><b>그림 1. 정규화 전과 후의 정보량.</b> 252개 세부분야의 세 분야 결합은 정보량의 대부분이 우연한 몫이어서 그림에서 제외함.</figcaption></figure>'
    + details('normTable', '그림 1의 원표',
        table('결합한 분야 수에 따른 정보량', ['분류', '<i>k</i>', '논문', '정보량', '우연한 몫', '보정한 정보량', '정규화한 값'],
              [(NAME[c], k, num(info[c, k, '0.1']['논문']), dec(raw(c, k), 3), dec(info[c, k, '0.1']['뺀 우연 몫'], 3), dec(info[c, k, '0.1']['보정한 T'], 3),
                dec(norm(c, k), 3) if (c, k) != (C252, '3') else '해석하지 않음') for c in (C26, C41, C252) for k in '23'])
        + '<p class="fine">단위는 비트임. 토픽 점수 0.10 이상을 기준으로 함.</p>')
    + verdict(f'''
- 26개 분야의 정보량은 두 분야 결합({num(info[C26, '2', '0.1']['논문'])}편)이 {dec(raw(C26, '2'))}비트, 세 분야 결합({num(info[C26, '3', '0.1']['논문'])}편)이 {dec(raw(C26, '3'))}비트임.
- 정규화하면 {dec(norm(C26, '2'), 3)}비트와 {dec(norm(C26, '3'), 3)}비트임.
''', '''
- 세 분야를 결합할 때 특정 분야끼리 만나는 경향이 두 배 강해짐.
''', f'''
- 점수 하한 0.10에서 26개 분야의 정규화 값은 두 집단이 비슷함.
- 세 분야 결합에서 쌍별 출현 횟수를 맞춘 뒤 남은 정보량은 보정한 전체 정보량의 약 {only3:.0f}%임. 모형이 설명하지 못한 몫으로 해석함.
''', f'''
- 토픽 점수 하한을 0.20으로 올리면 {dec(norm(C26, '2', '0.2'))}비트와 {dec(norm(C26, '3', '0.2'))}비트로 벌어짐. 세 분야 결합이 {num(info[C26, '3', '0.2']['논문'])}편뿐이어서, 더 많은 논문에서도 차이가 유지되면 결론이 바뀜.
''')),

chapter(6, row('연구 규모', '논문 한 편의 저자 수', items('''
- 저자 수의 중앙값은 5명, 사분위 범위는 3–7명임. 논문의 저자 수를 연구팀의 규모로 근사하며 참여 기간과 기여량은 관측하지 않음.
- 1, 2, 3, 4, 5, 6–7, 8–10, 11–15, 16–25, 26명 이상의 열 구간으로 나눔.
  - 세 분야 결합은 논문이 적어 16명 이상을 한 구간으로 합침.
''')) + row('기준과 격차', '같은 규모에서 벌어진 폭', items('''
- <i>k</i>와 저자 수 구간 <i>g</i>가 같은 논문의 평균 surprisal을 기준값 <i>μ<sub>k,g</sub></i>로 정함.
''') + tex(r'\Delta_p=s(A_p)-\mu_{k,g(p)}') + items('''
- <i>Δ<sub>p</sub></i>가 0보다 크면 같은 규모의 논문보다 드문 결합임.
  - <i>k</i>가 같은 논문끼리만 비교함. 5를 더하는 보정이 세 분야 결합에 더 크게 작용하기 때문임.
''')) + row('드문 결합', '두 조건 모두 충족', items('''
- 같은 <i>k</i>와 저자 수 구간에서 해당 논문보다 점수가 높거나 같은 논문의 비율이 5% 이하임. 동점이 많으면 실제로 남는 비율은 5%보다 작아짐.
- 조합이 <a href="#surprisal">드문 정도</a>에서 정한 판정 조건을 충족함.
''')) + row('구성 맞춤과 우연 폭', '분야 · 발행 연도', items('''
- 저자 수에 따라 분야와 발행 연도의 구성이 다름. 1순위 토픽의 분야와 발행 연도가 같은 논문의 평균과 비교한 차이를 함께 구함.
- 우연 폭은 분야와 연도 안에서 저자 수를 200번 섞어 구한 95% 범위임.
''')) + '<figure><div id="teamPlot"></div><figcaption><b>그림 2. 저자 수별 기준값과 전체 평균의 차이.</b> 252개 세부분야의 두 분야 결합을 기준으로 함. 회색은 전체 평균과의 차이, 파란색은 같은 1순위 분야·연도 평균을 뺀 값의 구간별 평균임. 양수는 평균 희소성 점수가 높음을 뜻함.</figcaption></figure>'
    + details('teamTable', '그림 2의 원표', table('저자 수별 기준값', ['저자 수', '전체 논문', '두 분야 결합', '비율(%)', '기준값', '분야·연도를 맞춘 차이', '우연 폭(95%)'],
        [(r['저자 수'], num(r['전체 논문']), num(r['k개 결합 논문']), dec(r['비율 %'], 1), dec(r['기준 s']), dec(r['분야·연도 평균과의 차이'], 2, True) if r['우연 폭 하한'] else '—',
          f"{dec(r['우연 폭 하한'])}~{dec(r['우연 폭 상한'], 2, True)}" if r['우연 폭 하한'] else '—') for r in team if r['분류'] == C252 and r['k'] == '2'])
        + '<p class="fine">기준값과 차이의 단위는 비트임.</p>')
    + verdict(f'''
- 252개 세부분야에서 두 분야 결합의 기준값은 저자 1명일 때 {dec(b1['기준 s'])}비트({num(b1['k개 결합 논문'])}편), 8–10명일 때 {dec(b8['기준 s'])}비트({num(b8['k개 결합 논문'])}편)임.
''', '''
- 여럿이 쓴 논문일수록 더 낯선 분야를 결합함.
''', f'''
- 분야와 연도를 맞추면 8–10명 집단과 1명 집단의 차이가 {gap:.2f}비트에서 {gap2:.2f}비트로 줄어듦. 차이의 대부분은 분야와 연도의 구성으로 설명됨.
- 두 집단의 보정 후 평균은 각각 해당 구간의 무작위 95% 범위를 벗어남. 나머지 구간까지 보면 저자 수와 함께 계속 증가하지는 않음.
  - 저자 26명 이상은 맞춘 뒤에도 {dec(b26['분야·연도 평균과의 차이'])}비트로 낮음({num(b26['k개 결합 논문'])}편).
  - 세 분야 결합에서는 일정한 방향이 나타나지 않음.
- 분류, 점수 하한, 보정값을 바꾼 27번 모두 저자 1명의 기준값이 6–10명보다 {abs(max(solo)):.2f}~{abs(min(solo)):.2f}비트 낮음.
''', f'''
- 1순위 분야보다 좁은 세부분야까지 맞췄을 때 {gap2:.2f}비트의 차이가 사라지면 결론이 바뀜.
''')),

chapter(7, row('비교 집단', '드문 결합과 흔한 결합', items('''
- 피인용 상위 10% 여부를 관측한 2010–2023년 일반 논문(article)만 사용함.
  - 2024년 이후 논문은 피인용 기간이 짧음. 리뷰는 인용 양상이 달라 제외함.
- 같은 결합 분야 수와 저자 수 구간에서 드문 결합을 희소성 순위가 하위 절반인 비교군과 대조함. 동점 처리로 비교군이 절반을 넘을 수 있음.
- 조합별 기대 편수와 저자 수별 순위는 2010–2025년 논문과 리뷰 전체에서 정함. 이 비교는 발표 시점의 정보만으로 피인용을 예측하는 분석에 사용할 수 없음.
''')) + row('피인용 지표', '상위 10% · 상위 1%', items('''
- OpenAlex가 전 세계 문헌을 세부분야, 발행 연도, 문헌 유형별로 나누어 계산한 백분위를 사용함.
''')) + row('구성 맞춤', '분야 · 연도 · 저자 수', items('''
- 1순위 분야, 발행 연도, 저자 수 구간이 같은 논문끼리 비교함.
  - 양쪽 논문이 모두 있는 칸만 남김. 칸마다 피인용 상위 논문 비율의 차이를 구하고, 비교 가능한 드문 결합 논문 중 각 칸의 비중으로 가중 평균함.
  - 아래 표의 ‘비교 가능’은 드문 결합 논문 중 실제로 비교에 쓰인 논문의 비율임. 칸을 맞춰도 학술지나 저자의 경력은 다를 수 있음.
- 95% 구간은 논문별 관측값이 독립이라는 가정 아래 정규 근사로 구함. 한 칸의 고인용 비율이 0 또는 1이면 해당 집단의 추정 분산이 0이 되므로 작은 집단에서는 구간이 지나치게 좁아질 수 있음.
''')) + '<figure><div id="citePlot"></div><figcaption><b>그림 3. 피인용 상위 10% 비율의 차이(드문 결합 − 흔한 결합).</b> 두 분야 결합을 분류마다 아홉 번 다시 계산함. 가로선은 95% 구간, 채운 점은 본문의 기준(점수 0.10, 보정값 5)임.</figcaption></figure>'
    + details('citeTable', '본문 기준의 비교표', table('드문 결합과 흔한 결합의 피인용', ['분류', '<i>k</i>', '드문 결합', '비교 가능', '드문 결합의 상위 10%', '흔한 결합의 상위 10%', '상위 10% 차이', '상위 1% 차이'],
        [(NAME[c], k, num(cite[c, k, '상위 10%']['대상 논문']) + '편', f'''{100 * float(cite[c, k, '상위 10%']['비교 가능 비율']):.1f}%''', dec(cite[c, k, '상위 10%']['맞춘 대상 %'], 1) + '%', dec(cite[c, k, '상위 10%']['맞춘 비교 %'], 1) + '%',
          cell(cite[c, k, '상위 10%']), cell(cite[c, k, '상위 1%'], 2)) for c, k in ((C26, '2'), (C41, '2'), (C252, '2'), (C26, '3'), (C41, '3'))])
        + '<p class="fine">252개 세부분야의 세 분야 결합은 판정 가능한 논문이 1.5%여서 제외함. 차이의 단위는 %p, 괄호 안은 95% 구간임.</p>')
    + details('definitionTable', '드문 결합의 기준을 바꾸면 차이가 유지되는가?',
        table('26개 분야에서 두 분야 결합의 피인용 상위 10% 비율 차이', ['희소성 기준', '드문 결합', '비교 가능', '차이 %p (95% 구간)'],
              [(r['비교'], num(r['대상 논문'])+'편', f'''{100 * float(r['비교 가능 비율']):.1f}%''', cell(r, 2)) for r in alternatives])
        + items('''
- 26개 분야 중 두 분야를 결합한 논문을 비교함. 상위 5%와 10%는 같은 저자 수 구간의 하위 절반과 비교함.
- 절대 점수 1 이상인 조합과 −1 이하인 조합을 비교하면 양쪽 집단의 정의가 모두 달라짐. 이 조건에는 포아송 기준을 적용하지 않음.
- 두 집단의 피인용 차이가 기준에 민감함. 구간이 0을 포함한다는 사실만으로 효과가 없다고 판단할 수 없음.
'''))
    + details('runTable', '기준을 바꾼 27번의 원표', table('기준을 바꾼 27번의 피인용 차이', ['분류', '점수 하한', '보정값', '드문 결합', '상위 10% 차이'],
        [(NAME[c], f"{float(r['토픽 점수 하한']):.2f}", r['보정값'], num(r['대상 논문']) + '편', cell(r)) for c in (C26, C41, C252) for r in runs[c]]) + '<p class="fine">차이의 단위는 %p, 괄호 안은 95% 구간임.</p>')
    + verdict(f'''
- 피인용 상위 10% 비율은 26개 분야 기준으로 드문 결합 {dec(c26['맞춘 대상 %'], 1)}%, 흔한 결합 {dec(c26['맞춘 비교 %'], 1)}%임. 차이는 {ci(c26)}, 드문 결합은 {num(c26['대상 논문'])}편임.
- 252개 세부분야 기준으로는 {dec(c252['맞춘 대상 %'], 1)}%와 {dec(c252['맞춘 비교 %'], 1)}%임. 차이는 {ci(c252)}, 드문 결합은 {num(c252['대상 논문'])}편임.
- 26개 분야의 세 분야 결합({num(t10['대상 논문'])}편)은 상위 10%에서 {dec(t10['차이 %p'], 1, True)}%p, 상위 1%에서 {dec(t1['차이 %p'], 2)}%p로 방향이 엇갈림.
  - 상위 1%에 든 논문은 구성 맞춤 전 {t1['그중 고인용']}편뿐임. 비교 가능한 논문은 드문 결합의 {100*float(t1['비교 가능 비율']):.1f}%임. 소수 사례의 변화에 민감함.
''', '''
- 드문 결합이 더 많이 인용됨.
''', f'''
- 두 분야 결합에서 저자 수 구간별 상위 5%를 기준으로 삼을 때, 26개 분야에서만 9개 조건 모두 피인용 상위 10% 비율이 더 높게 나타남.
  - 26개 분야에서도 절대 점수 기준으로 두 집단을 다시 정하면 차이는 {ci(absolute, 2)}임. 희소성 정의를 바꾸면 같은 결론을 내리기 어려움.
  - 26개 분야는 아홉 번 모두 95% 구간이 0보다 높음({dec(span[C26][0], 1, True)}~{dec(span[C26][1], 1, True)}%p).
  - 공학 세분 41개는 아홉 번 중 {above[C41]}번만 95% 구간 전체가 0보다 높음.
  - 252개 세부분야는 아홉 번 모두 95% 구간에 0이 포함됨.
- 분류별로 두 분야 결합에 해당하는 논문도 달라짐. 동일한 논문에 분류표만 바꿔 적용한 차이로 해석하기 어려움.
''', '''
- 세 분류에서 모두 두 분야로 판정된 논문만 남겨도 차이가 유지되는지 확인할 필요가 있음.
- 학술지와 저자 경력을 추가로 맞춘 뒤 차이가 줄어들면, 비교 집단의 구성이 결과에 어느 정도 기여했는지 다시 검토함.
''')),

chapter(8, row('한계', '해석에 앞서', items('''
- 토픽은 OpenAlex가 자동으로 부여한 값임. 잘못 부여된 토픽이 드문 결합으로 나타날 수 있음.
- 토픽이 최대 세 개이므로 네 분야 이상의 결합은 관측하지 못함.
- 학술지 목록이 완전하지 않은 해가 있어 연도별 총편수를 직접 비교하지 않음.
- 피인용 비교에서 학술지와 저자의 경력은 맞추지 않음. 결과는 연관이며 인과관계를 뜻하지 않음.
- 95% 구간은 논문이 서로 독립이라고 가정함. 같은 연구팀의 논문이 함께 들어 있어 실제 불확실성은 더 클 수 있음.
- 27가지 조건은 같은 자료에 적용한 민감도 검토임. 독립적인 반복 검증으로 셀 수 없으며, 95% 구간은 다중 비교를 보정하지 않은 개별 구간임.
'''), 'caution') + row('재현 범위', '기존 실행 기록', items('''
- 기존 기록에 따르면 같은 추출 자료로 두 번 계산한 집계표 여덟 개와 논문별 값이 일치함. 공개 저장소에는 집계표만 있어 개별 논문 수준의 검산에는 원자료가 별도로 필요함.
- Python 3.13.18, DuckDB 2.0.1, NumPy 2.5.3, SciPy 1.18.1, PyArrow 27.0.0을 사용함.
  - 난수의 초깃값과 논문의 순서를 고정함.
''')) + row('코드와 집계표', '개별 논문은 공개하지 않음', '<div class="sources">'
    '<a href="https://github.com/Gahyoun/korea-interdisciplinary-atlas/tree/main/analysis/q1-q3/scripts">추출과 분석 대상 코드</a>'
    '<a href="https://github.com/Gahyoun/korea-interdisciplinary-atlas/tree/main/analysis/methods">정규화와 비교 코드</a>'
    + csv_link('표1_분석대상_선정', '분석 대상 (.csv)') + csv_link('표2_결합한_분야_수', '결합한 분야 수 (.csv)') + csv_link('표3_정보량', '정보량 (.csv)')
    + csv_link('표4_저자수별_기준', '저자 수별 기준 (.csv)') + csv_link('표5_피인용_비교', '피인용 비교 (.csv)') + csv_link('부표3_기준을_바꾼_결과', '기준을 바꾼 결과 (.csv)') + '</div>')
    + details('changes', '계산 과정에서 바꾼 기준', items('''
- 공학을 한 분야로 묶던 분류에 252개 세부분야와 공학 세분 41개를 추가함.
  - 공학이 너무 넓어 서로 다른 연구가 한 분야로 합쳐졌기 때문임.
- 상위 두 토픽만 보던 방식을 점수 0.10 이상인 토픽을 모두 보는 방식으로 바꿈.
  - 두 분야 결합에서 두 방식의 surprisal은 상관계수 0.998(26개 분야)과 0.993(252개 세부분야)임.
- 드문 결합에 우연을 넘어야 한다는 조건을 추가함.
  - 상위 5%에 들어도 관측 7편, 기대 7.2편처럼 우연과 구별되지 않는 조합이 있었음.
- 252개 세부분야의 세 분야 결합은 해석하지 않기로 함.
  - 두 분야씩의 횟수를 고정한 모형이 수렴하지 않고, 판정 가능한 논문이 1.5%뿐임.
- 우연 폭을 구할 때 논문의 순서를 고정함.
  - 자료를 읽는 순서에 따라 소수 둘째 자리가 달라졌기 때문임.
''')) + details('references', '참고문헌', '''<ul class="items refs">
<li>Goodman, L. A. (1968). The analysis of cross-classified data: Independence, quasi-independence, and interactions in contingency tables with or without missing entries. <cite>Journal of the American Statistical Association</cite>, 63(324), 1091–1131.</li>
<li>Priem, J., Piwowar, H., &amp; Orr, R. (2022). OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts. <cite>arXiv</cite>, <a href="https://arxiv.org/abs/2205.01833">2205.01833</a>.</li>
<li>Watanabe, S. (1960). Information theoretical analysis of multivariate correlation. <cite>IBM Journal of Research and Development</cite>, 4(1), 66–82.</li></ul>''')),
]

plots = {
    'norm': [{'name': NAME[c], 'raw': [float(raw(c, k)) for k in '23'], 'norm': [float(norm(c, k)) for k in '23']} for c in (C26, C41)],
    'team': [{'bin': r['저자 수'], 'raw': round(float(r['기준 s']) - float(base[C252, '2', '전체']['기준 s']), 3), 'adj': float(r['분야·연도 평균과의 차이']),
              'lo': float(r['우연 폭 하한']), 'hi': float(r['우연 폭 상한'])} for r in team if r['분류'] == C252 and r['k'] == '2' and r['우연 폭 하한']],
    'cite': [{'name': NAME[c], 'runs': [{'thr': float(r['토픽 점수 하한']), 'add': int(r['보정값']), 'd': float(r['차이 %p']), 'lo': float(r['95% 하한']), 'hi': float(r['95% 상한'])} for r in runs[c]]} for c in (C26, C41, C252)],
}
assert len(plots['team']) == 10

index = (ROOT / 'index.html').read_text(encoding='utf-8')
wordmark = re.search(r'<a href="#top" class="wordmark">.*?</a>', index, re.S).group(0).replace('#top', 'index.html')
csp = re.search(r'<meta http-equiv="Content-Security-Policy"[^>]*>', index).group(0)
lock = re.search(r'<svg class="icon"[^>]*><path d="M5 11H19.*?</svg>', index).group(0)
note_links = re.findall(r'<a href="(#(?:overview|orgs|flows|topics|disciplines|annual|method|appendix))"><small>(\d\d)</small><span>(.*?)</span></a>', index)
assert len(note_links) == 8

page = f'''<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#f7f8fb">
  {csp}
  <title>방법론 · 분야 결합의 희소성과 피인용 | 융복합 연구지도</title>
  <meta name="description" content="국내 융복합 논문의 선정, 분야 결합의 드문 정도, 결합 분야 수의 정규화, 저자 수별 기준, 피인용 비교를 단계별로 정리한 방법론.">
  <link rel="stylesheet" href="style.css?v=notes2">
  <script src="figures.js?v=distance1" defer></script>
  <script src="nav.js?v=note2" defer></script>
  <script src="methods.js?v=note2" defer></script>
  <script src="lock.js?v=direction1" defer></script>
</head>
<body>
<!-- tools/build_methods.py로 만든 파일. 직접 고치지 않음. -->
<a class="skip" href="#main">본문 바로가기</a>
<aside id="rail" aria-label="연구 노트 탐색">
 <div class="rail-top">
  {wordmark}
  <button id="closeMenu" aria-label="목차 닫기">✕</button>
 </div>
 <label class="search"><input type="search" id="find" placeholder="노트 검색　⌘ K" aria-label="노트 검색" aria-keyshortcuts="Meta+k Control+k"></label>
 <nav id="toc" aria-label="방법론 목차">
  <div><b class="cat">홈 페이지</b>
   <a href="index.html"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3H19V21H5Z M9 3V21 M12 8H16"/></svg><span>홈 · 연구 개요</span></a>
  </div>
  <div><b class="cat">방법론</b>
   <a href="#top" aria-current="location"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 3H15 M10 3V9L4.5 19A1.5 1.5 0 0 0 6 21H18A1.5 1.5 0 0 0 19.500 19L14 9V3 M7 15H17"/></svg><span>방법론 · 전체 과정</span></a>
{chr(10).join(f'   <a href="#{s[0]}"><small>{i:02d}</small><span>{s[1]}</span></a>' for i, s in enumerate(stages, 1))}
  </div>
  <div><b class="cat">연구 노트 본문</b>
{chr(10).join(f'   <a href="index.html{h}"><small>{n}</small><span>{t}</span></a>' for h, n, t in note_links)}
  </div>
  <div><b class="cat">Ⅴ. 연구비</b>
   <a href="funding.html"><small>10</small><span>융복합성과 연구비</span></a>
  </div>
  <p id="noHits" hidden>검색 결과 없음</p>
 </nav>
 <div class="private"><b class="cat">비공개</b>
  <button data-unlock aria-haspopup="dialog">{lock}<span>비공개 노트</span></button>
 </div>
</aside>
<button id="shade" aria-label="목차 닫기" tabindex="-1" hidden></button>
<header id="top">
 <button id="menu" aria-label="목차 열기 또는 접기" aria-controls="rail" aria-expanded="false"><svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5H21 M3 12H21 M3 19H21"/></svg></button>
 <a href="index.html" class="home">융복합 연구지도</a><span class="slash" aria-hidden="true">/</span><span id="where">방법론 · 전체 과정</span>
 <a href="index.html" class="ref">연구 노트</a>
 <button id="unlock" data-unlock aria-haspopup="dialog">{lock}비공개 노트</button>
</header>
<main id="main" tabindex="-1">
 <section class="cover">
  <div>
   <p class="tag">융복합 연구지도 · 방법론</p>
   <h1>분야 결합의 희소성과<br><em>피인용</em></h1>
   <p class="standfirst">드물게 만나는 분야를 결합한 논문은 피인용 상위 10%에 더 자주 드는가?</p>
   <ul class="items"><li>두 분야 결합에서 저자 수 구간별로 드문 조합과 흔한 조합의 피인용 상위 10% 비율을 비교함. 차이는 26개 분야로 나누면 {ci(c26, 2)}, 252개 세부분야로 나누면 {ci(c252, 2)}임.</li>
    <li>이 페이지는 별도 재구성한 자료로 결합의 희소성을 분석함. 인접 분야도 포함하므로 <a href="funding.html#rule">비인접 분야 판정</a>과 구별함.</li></ul>
   <p class="go"><a href="#citation" class="jump">피인용 차이와 기준별 비교 ↓</a></p>
   <dl class="props">{''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in props)}</dl>
  </div>
  {pipeline}
 </section>
 <article id="page">
{chr(10).join(chapters)}
 </article>
</main>
<footer class="foot">
 <a href="https://github.com/Gahyoun/korea-interdisciplinary-atlas">GitHub</a>
 <button id="sizeBtn" aria-pressed="false">글자 확대</button>
 <button id="contrastBtn" aria-pressed="false">고대비</button>
 <a href="#top">처음으로 ↑</a>
</footer>
<script type="application/json" id="plotData">{json.dumps(plots, ensure_ascii=False)}</script>
</body>
</html>
'''
(ROOT / 'methods.html').write_text(page, encoding='utf-8')
print('methods.html', len(page.encode()), 'bytes')
