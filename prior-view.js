'use strict';
(() => {
  const root = document.getElementById('priorView');
  const data = window.pairPrior;
  const initial = 'T10014,T10079';
  if (!root || !data?.[initial]) return;

  const count = value => value > 0 && value < .005 ? value.toFixed(4) : value.toLocaleString('ko-KR',{maximumFractionDigits:2});
  const sign = value => {
    if (Math.abs(value) < .005) return value === 0 ? '0.00' : (value < 0 ? '−' : '+') + Math.abs(value).toFixed(5);
    return (value < 0 ? '−' : '+') + Math.abs(value).toFixed(2);
  };
  const [mO,mE,mS] = data[initial].values[13];
  root.innerHTML = `
    <div class="row">
      <div class="name"><h3>세부 토픽의 상대적 희소성</h3><p>2025년 직전 3년</p></div>
      <ul class="items">
        <li><b>${data[initial].names.join(' × ')}</b> 조합은 2022–2024년에 ${count(mO)}편에서 관측됨. 각 토픽의 출현 빈도로 추정한 기대치는 ${count(mE)}편임.</li>
        <li>서로 다른 연구 주제이지만 이 기간에는 기대보다 자주 함께 등장해 <b>상대적 희소성이 낮음</b> (S = ${sign(mS)}). 희소성은 후보 판정에 사용하지 않음.</li>
      </ul>
    </div>
    <details id="priorDetails">
      <summary>세부 토픽 8쌍의 이전 3년 기록 비교</summary>
      <div class="prior-choices">
        <label>세부 토픽 쌍<select id="priorPair"></select></label>
        <label>관측 시점<select id="priorYear"></select></label>
      </div>
      <p id="priorReading" aria-live="polite" aria-atomic="true"></p>
      <figure>
        <h4 id="priorPlotName"></h4>
        <div class="prior-plot" role="group" aria-labelledby="priorPlotName">
          <div class="prior-axis" aria-hidden="true"><span></span><span>0</span><span></span></div>
          <div class="prior-bars"></div>
        </div>
        <figcaption>가로축은 관측 시점임. 막대를 선택하면 해당 연도를 제외한 직전 3년의 합계를 확인할 수 있음. 0보다 높으면 기대보다 드물고, 낮으면 기대보다 흔한 조합임.</figcaption>
      </figure>
      <ul class="items fine">
        <li>1·2순위 토픽의 점수가 각각 0.10 이상이고 소속 분야가 다른 전국 논문 109,135편을 기준으로 삼음. 새로 채택한 쌍 중 전체 기간 대표 조합으로 5편 이상이며 1·2순위에서도 5편 이상인 8쌍만 비교함. 예시 선정에 전체 기간이 사용돼 과거 시점의 예측으로 해석하기 어려움.</li>
        <li>1·2순위에 동시에 나타난 경우만 집계함. 3순위까지 확인하는 본문 조합표와 편수가 다를 수 있음. 본문 필터는 적용하지 않음.</li>
        <li>각 순위에서 토픽별 출현 편수를 유지하고 같은 분야에 속하는 쌍은 제외한 채 두 토픽이 독립적으로 연결될 때의 기대 편수를 계산함. 두 방향을 합산한 관측 편수 O와 기대 편수 E에 각각 5를 더해 작은 값의 변동을 완화함.</li>
        <li>상대적 희소성 <math xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mi>S</mi><mo>=</mo><msub><mi>log</mi><mn>2</mn></msub><mo>(</mo><mfrac><mrow><mi>E</mi><mo>+</mo><mn>5</mn></mrow><mrow><mi>O</mi><mo>+</mo><mn>5</mn></mrow></mfrac><mo>)</mo></mrow><annotation encoding="application/x-tex">S=\\log_2((E+5)/(O+5))</annotation></semantics></math>는 관측과 기대의 비율을 나타냄. 발생 확률만으로 구하는 표준 정보량 <math xmlns="http://www.w3.org/1998/Math/MathML"><semantics><mrow><mo>−</mo><msub><mi>log</mi><mn>2</mn></msub><mi>p</mi></mrow><annotation encoding="application/x-tex">-\\log_2 p</annotation></semantics></math>와 구별함. 점수만으로 학문 간 거리나 연구의 질을 판단하기 어려움.</li>
      </ul>
    </details>`;

  const find = selector => root.querySelector(selector);
  const select = find('#priorPair'), year = find('#priorYear');
  for (const [key,entry] of Object.entries(data)) {
    select.add(new Option(entry.names.join(' × '),key));
  }
  select.value = initial;
  for (let t=2025; t>=2013; t--) year.add(new Option(t+'년',t));
  year.add(new Option('전 기간 (2010–2025)',0));

  const buttons = Array.from({length:13},(_,i)=>{
    const t = 2013+i;
    const btn = document.createElement('button');
    btn.type='button';
    btn.innerHTML = '<span></span><small aria-hidden="true">'+t+'</small>';
    btn.onclick = () => {year.value = String(t); render();};
    find('.prior-bars').append(btn);
    return btn;
  });
  const limit = Math.max(1, Math.ceil(Math.max(...Object.values(data)
    .flatMap(entry => entry.values.slice(1).map(row => Math.abs(row[2]))))));
  function render() {
    const {names,values:rows} = data[select.value];
    const t = Number(year.value);
    const [n,e,s] = rows[t ? t-2012 : 0];
    const range = t ? t+'년 직전 '+(t-3)+'–'+(t-1)+'년' : '전 기간 2010–2025년';
    const pair = names.join(' × ');
    find('#priorReading').textContent = range+'의 '+pair+' 조합은 관측 '+count(n)+'편, 기대 '+count(e)+'편임. 상대적 희소성 S = '+sign(s)+'.';
    find('#priorPlotName').textContent = pair+' · 직전 3년의 상대적 희소성 S';
    find('.prior-axis span:first-child').textContent = '+'+limit;
    find('.prior-axis span:last-child').textContent = '−'+limit;
    buttons.forEach((btn,i)=>{
      const [o,expected,score] = rows[i+1], y = 2013+i;
      btn.setAttribute('aria-pressed',String(t===y));
      btn.title = y+'년 직전 '+(y-3)+'–'+(y-1)+'년, 관측 '+count(o)+'편, 기대 '+count(expected)+'편, S = '+sign(score);
      btn.setAttribute('aria-label',btn.title);
      const bar = btn.firstElementChild;
      bar.style.height = (50*Math.abs(score)/limit)+'%';
      bar.style.bottom = score>=0 ? '50%' : 'auto';
      bar.style.top = score<0 ? '50%' : 'auto';
    });
  }
  select.onchange = year.onchange = render;
  render();
})();
