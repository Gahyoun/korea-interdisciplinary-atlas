"""공개한 분과별 집계값으로 30·50·100개 누적 비교 규칙의 민감도를 계산함.

실행: python3.12 -B 44_sensitivity.py
기본 30개는 40번의 계열별 고정 정원을 그대로 재현함. 31~50은 네 지표별로
기본·SCIE·전기·후기에 해당하는 논문이 각각 1천 편 이상인 분과만 다시 줄 세움.
다섯 번째 규칙은 전기와 후기 각각의 비교에서 모두 상위권일 때만 통과함.
51~100은 같은 지표를 계열 구분 없이 다시 비교함. 51~80의 정원은 원판과 같은
53개 분과 기준임. 1천 편 기준은 원래 진입 기준 500편을 두 배로 높인 민감도
검사임. 1천 편은 해당 조건의 분과별 논문 수로, 각 지표의 유효 관측 수와 다름.
추가 규칙은 기존 집계표의 재평가임. 논문 추가 수집이나 독립 반복 실험이 아님.
"""
import csv
import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
EARLY, LATE, BOTH = '2010–17', '2018–25', '전기·후기 모두'
LIMIT = 1000


def load(name):
    with (HERE / '결과표' / f'{name}.csv').open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def verdict(h, n):
    return '강함' if 3*h >= 2*n else '조건에 따라 다름' if 3*h >= n else '아님'


def phi(x, y):
    """공통 분과의 이진 통과 여부 상관. 비교 단위는 분과, 규칙별 결측은 쌍별 제외함."""
    keys = x.keys() & y.keys()
    n = len(keys)
    a, b = sum(x[k] for k in keys), sum(y[k] for k in keys)
    ab = sum(x[k] and y[k] for k in keys)
    den = a * (n-a) * b * (n-b)
    if n >= 3 and den:
        return (n*ab - a*b) / math.sqrt(den)


def build():
    summary = {r['분과']: r for r in load('분과별_요약')}
    size = Counter(r['계열'] for r in summary.values())
    source = defaultdict(dict)
    for r in load('조건별_순위'):
        key, n = (r['신호'], r['조건']), r['분과']
        assert n not in source[key] and r['계열'] == summary[n]['계열']
        source[key][n] = r
    signals = list(dict.fromkeys(s for s, c in source))
    assert len(source) == 30 and len(signals) == 4 and len(summary) == 53
    assert sum(int(r['논문 수']) for r in summary.values()) == 650100
    rules = [(s, c, False) for s, c in source]
    rules += [(s, c, True) for s in signals for c in ('기본', 'SCIE만', EARLY, LATE, BOTH)]
    results, detail, conditions, scores = {}, [], [], []
    for all_groups in (False, True):
        scope = '전 계열' if all_groups else '계열 안'
        single = {}
        for signal, condition, strict in rules:
            rule_id = len(scores) + 1
            rows = {}
            if condition != BOTH:
                records = source[signal, condition]
                peers = defaultdict(list)
                for k, r in records.items():
                    if not strict or int(r['논문 수']) >= LIMIT:
                        peers[None if all_groups else r['계열']].append(k)
                for group, names in peers.items():
                    names.sort(key=lambda k: -float(records[k]['값']))
                    # 반올림된 값 때문에 동순위가 생기면 재검토해야 함.
                    assert len({float(records[k]['값']) for k in names}) == len(names)
                    fixed = len(summary) if all_groups else size[group]
                    quota = round((len(names) if strict else fixed) / 3)
                    for rank, k in enumerate(names, 1):
                        if not strict and not all_groups:
                            assert rank == int(records[k]['계열 안 순위'])
                            assert len(names) == int(records[k]['비교한 분과 수'])
                        rows[k] = rank, len(names), quota
                single[signal, condition, strict] = rows

            periods = (EARLY, LATE) if condition == BOTH else (condition,)
            scores.append({})
            for k, base in summary.items():
                vals, reasons, hits = [], [], []
                for period in periods:
                    r = source[signal, period].get(k)
                    cmp = single[signal, period, strict].get(k)
                    if not r:
                        reasons.append(f'{period} 지표 미산출')
                    elif cmp is None:
                        reasons.append(f'{period} 1천 편 미만')
                    elif strict and cmp[1] < 3:
                        reasons.append(f'{period} 비교 분과 3개 미만')
                    else:
                        hits.append(cmp[0] <= cmp[2])
                    vals.extend([r['논문 수'], r['값']] if r else ['', ''])
                    vals.extend(cmp if cmp else ['', '', ''])
                if not reasons:
                    scores[-1][k] = all(hits)
                if len(periods) == 1:
                    vals.extend([''] * 5)
                detail.append([rule_id, scope, '해당 조건 1천 편 이상' if strict else '기본 500편 이상',
                               signal, condition, base['계열'], k, *vals,
                               '미산출' if reasons else '통과' if all(hits) else '미통과', ' · '.join(reasons)])
            conditions.append(dict(id=rule_id, signal=signal, condition=condition, scope=scope,
                                   strict=strict, passed=sum(scores[-1].values()), eligible=len(scores[-1])))
            if rule_id not in (30, 50, 100):
                continue
            out = []
            for k, r in summary.items():
                h = sum(row.get(k, False) for row in scores)
                n = sum(k in row for row in scores)
                v = verdict(h, n)
                if rule_id == 30:
                    assert (h, n, v) == (int(r['상위 1/3에 든 조건 수']), int(r['전체 조건 수']), r['판정'])
                if rule_id == 100:
                    assert sum(row.get(k, False) for row in scores[50:80]) == int(r['전체 분과에서 상위 1/3에 든 조건 수'])
                out.append(dict(name=k, group=r['계열'], strong=v == '강함', verdict=v, hits=f'{h}/{n}',
                                n=int(r['논문 수']), near=float(r['다른 분야와 결합(%)']), far=float(r['다른 영역과 결합(%)'])))
            freq = Counter(r['verdict'] for r in out)
            denoms = [sum(k in row for row in scores) for k in summary]
            corrs = [v for x, y in combinations(scores, 2) if (v := phi(x, y)) is not None]
            stats = dict(strong=freq['강함'], conditional=freq['조건에 따라 다름'], weak=freq['아님'],
                         min=min(denoms), max=max(denoms), rho=round(median(corrs), 4), pairs=len(corrs))
            results[str(rule_id)] = dict(rows=out, conditions=conditions.copy(), stats=stats)
            print(rule_id, stats, [r['name'] for r in out if r['strong']])

    assert len(detail) == 100 * len(summary) and len(scores) == 100
    assert all(c['eligible'] for c in conditions)
    with (HERE / 'sensitivity.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['규칙 번호', '비교 범위', '분과 편수 기준', '신호', '조건', '계열', '분과',
                    '논문 수(양쪽 조건은 전기)', '값', '순위', '비교 분과 수', '상위 정원',
                    '후기 논문 수', '후기 값', '후기 순위', '후기 비교 분과 수', '후기 상위 정원', '결과', '미산출 사유'])
        w.writerows(detail)
    data = json.dumps(results, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    (HERE / 'sensitivity.js').write_text('// 44_sensitivity.py로 생성함.\nwindow.disciplineSensitivity=' + data + ';\n', encoding='utf-8')


if __name__ == '__main__':
    build()
