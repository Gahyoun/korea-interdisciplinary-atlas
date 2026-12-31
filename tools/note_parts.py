"""연구 노트와 방법론 페이지를 만드는 도구가 함께 쓰는 HTML 조각."""


def num(x):
    return f'{int(x):,}'


def dec(x, d=2, sign=False):
    v = round(float(x), d)
    return ('+' if sign and v > 0 else '−' if v < 0 else '') + f'{abs(v):.{d}f}'


def table(label, heads, rows, wide=False):
    th = ''.join(f'<th scope="col">{h}</th>' for h in heads)
    body = ''.join('<tr><th scope="row">' + str(r[0]) + '</th>' + ''.join(f'<td>{c}</td>' for c in r[1:]) + '</tr>' for r in rows)
    return (f'<div class="scroll" tabindex="0" role="region" aria-label="{label}"><table{" class=wide" if wide else ""}>'
            f'<thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div>')


def items(text):
    """들여쓰기 두 칸을 한 단계로 하는 목록을 ul로 바꿈."""
    out, depth = [], -1
    for line in text.strip('\n').split('\n'):
        d = (len(line) - len(line.lstrip())) // 2
        body = line.strip().removeprefix('- ')
        if d > depth:
            assert d == depth + 1, line
            out.append('<ul class="items">' if d == 0 else '<ul>')
        else:
            out.append('</li>' + '</ul></li>' * (depth - d))
        out.append('<li>' + body)
        depth = d
    return ''.join(out) + '</li>' + '</ul></li>' * depth + '</ul>'


def row(title, note, body, cls='', jump=''):
    return (f'<div class="row{" " + cls if cls else ""}"><div class="name"><h3>{title}</h3>{f"<p>{note}</p>" if note else ""}</div>'
            f'<div>{body}</div>{jump}</div>')


def verdict(found, naive, again, flip):
    keys = ('관측 결과', '해석할 때 피할 단정', '대안 설명', '조건을 바꾼 결과')
    return ('<div class="verdict"><h3>결과</h3><dl>' + ''.join(f'<div><dt>{k}</dt><dd>{items(v)}</dd></div>'
            for k, v in zip(keys, (found, naive, again, flip))) + '</dl></div>')


def details(id_, title, body):
    return f'<details id="{id_}"><summary>{title}</summary>{body}</details>'
