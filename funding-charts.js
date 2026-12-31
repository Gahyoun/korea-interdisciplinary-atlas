// Amounts arrive in won. Both comparison views use the same horizontal scale.
function drawFunding(el, rows, initial='인접') {
  const title = '연차과제당 정부연구비 분포';
  const bases = ['인문사회', '공학', '의학·보건', '자연과학'];
  const unit = 100000000;
  const available = r => r && r.projects >= 10 &&
    [r.q1, r.median, r.q3].every(v => Number.isFinite(v) && v >= 0);
  const max = Math.max(0, ...rows.filter(available).map(r => r.q3 / unit));
  const step = (max || 1) / 4;
  const power = 10 ** Math.floor(Math.log10(step));
  const tick = [1, 2, 2.5, 5, 10].find(v => v * power >= step) * power;
  const divisions = Math.ceil((max || 1) / tick - 1e-10);
  const end = divisions * tick;
  const pos = v => (v / unit / end * 100) + '%';
  const amount = v => v > 0 && v < unit * .005 ? '0.01 미만' : (v / unit).toFixed(2);
  const count = n => Number.isFinite(n) ? n.toLocaleString('ko-KR') + '건' : '–';
  function add(parent, tag, cls, text, attrs = {}) {
    const node = document.createElement(tag);
    if (cls) node.className = 'fund-' + cls;
    if (text != null) node.textContent = text;
    for (const [key, val] of Object.entries(attrs)) node.setAttribute(key, val);
    parent.appendChild(node);
    return node;
  }
  const figure = document.createElement('figure');
  figure.className = 'fund-chart';
  figure.setAttribute('aria-label', title);
  el.replaceChildren(figure);

  const head = add(figure, 'div', 'head');
  add(head, 'h3', '', title);
  const controls = add(head, 'div', 'toggle', null, { role:'group', 'aria-label':'융복합과 비교할 논문 유형' });
  add(controls, 'span', '', '비교 집단');
  const buttons = ['인접', '단일'].map(kind => {
    const b = add(controls, 'button', '', kind, { type:'button' });
    b.addEventListener('click', () => render(kind));
    return b;
  });
  const axis = add(figure, 'div', 'axis', null, { 'aria-hidden':'true' });
  add(axis, 'span', 'unit', '단위 억 원');
  function svg(parent, tag, cls, attrs = {}) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    node.setAttribute('class', 'fund-' + cls);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    parent.appendChild(node);
    return node;
  }
  function track(parent, axis = false) {
    const chart = svg(parent, 'svg', 'track', { 'aria-hidden':'true', focusable:'false' });
    for (let k = 0; k <= divisions; k++) {
      const x = (100 * k / divisions) + '%';
      if (axis) {
        svg(chart, 'text', 'tick', { x, y:'1.1em' }).textContent = +((k * tick).toPrecision(6));
      } else {
        svg(chart, 'line', 'grid', { x1:x, x2:x, y1:0, y2:'100%' });
      }
    }
    return chart;
  }
  track(axis, true);
  for (const heading of ['중앙값', '25–75백분위', '연차과제']) add(axis, 'span', 'heading', heading);
  const status = add(figure, 'span', 'sr', null, { role:'status' });
  const body = add(figure, 'div', 'body');
  add(figure, 'figcaption', 'caption', '원은 융복합, 네모는 비교 집단의 중앙값임. 가로선과 괄호 안 숫자는 연구비가 낮은 순으로 25%에서 75% 사이에 놓인 연차과제의 금액 범위임. 연차과제가 10건 미만인 집단은 분포를 표시하지 않음.');
  function render(comparison) {
    buttons.forEach(b => b.setAttribute('aria-pressed', String(b.textContent === comparison)));
    body.replaceChildren();
    for (const base of bases) {
      const group = add(body, 'div', 'group', null, { role:'group', 'aria-label':base });
      add(group, 'strong', 'base', base);
      for (const kind of ['융복합', comparison]) {
        const r = rows.find(row => row.base === base && row.kind === kind);
        const line = add(group, 'div', 'line');
        if (kind === '융복합') line.classList.add('fund-main');
        add(line, 'span', 'kind', kind);
        const plot = track(line);
        if (available(r)) {
          svg(plot, 'line', 'interval', { x1:pos(r.q1), x2:pos(r.q3), y1:'50%', y2:'50%' });
          if (kind === '융복합') {
            svg(plot, 'circle', 'marker', { cx:pos(r.median), cy:'50%', r:5.5 });
          } else {
            svg(plot, 'rect', 'marker', { x:pos(r.median), y:'50%', width:8, height:8, transform:'translate(-4 -4)' });
          }
          add(line, 'strong', 'value', amount(r.median));
          add(line, 'span', 'range', '(' + amount(r.q1) + '–' + amount(r.q3) + ')');
          line.setAttribute('aria-label', kind + ' 연차과제 ' + count(r.projects) + ', 연구비 중앙값 ' +
            r.median.toLocaleString('ko-KR') + '원, 제1사분위수 ' + r.q1.toLocaleString('ko-KR') +
            '원, 제3사분위수 ' + r.q3.toLocaleString('ko-KR') + '원');
          line.setAttribute('role', 'img');
        } else {
          add(line, 'span', 'empty', r && r.projects < 10 ? '10건 미만' : '자료 없음');
        }
        add(line, 'span', 'count', count(r?.projects));
      }
    }
    status.textContent = '융복합과 ' + comparison + ' 집단을 비교한 결과를 표시함.';
  }
  render(initial);
}
