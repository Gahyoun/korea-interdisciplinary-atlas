(() => {
  'use strict';

  // Editorial short labels. Topic IDs and OpenAlex names stay unchanged in the source list.
  const labels = {
    "T10009": "치매·인지장애",
    "T10014": "식물 스트레스 반응·내성",
    "T10071": "골 건강·골다공증",
    "T10079": "나노입자 합성·응용",
    "T10116": "정자·고환 기능",
    "T10190": "대기질과 건강",
    "T10193": "관상동맥 중재·진단",
    "T10283": "난청·청각 재활",
    "T10294": "세포사멸 기전",
    "T10303": "광합성 기전",
    "T10338": "센서·에너지 수확 소재",
    "T10369": "미세·나노 전자기계 시스템",
    "T10433": "발암물질·유전독성 평가",
    "T10662": "초음파와 음파 전파",
    "T11048": "박테리오파지·미생물 상호작용",
    "T11231": "미생물 연료전지·환경 정화",
    "T11366": "탄성·재료 모델링",
    "T11419": "소재의 초분자 자기조립",
    "T11670": "욕창 예방·관리",
    "T12316": "기름 유출 탐지·저감"
};
  const count = n => n.toLocaleString('ko-KR');
  const pct = (n,total) => !total ? '—' : (100 * n / total).toFixed(1) + '%';
  const esc = text => String(text).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const english = id => window.topicPairs.names[id];
  const title = id => labels[id] || english(id);
  const pairName = ([a,b]) => title(a) + ' × ' + title(b);
  const rule = 'OpenAlex 상위 세 토픽 중 점수가 각각 0.10 이상인 쌍을 1·2순위, 1·3순위, 2·3순위 순으로 검토함. 분야군·서지 유사도·제목 검토를 통과한 첫 쌍만 집계함.';
  const order = '토픽의 좌우는 ID 순서임. 주제의 중요도나 연구자 간 협업을 뜻하지 않음.';
  const cutoff = '선택 조건에서 5편 미만인 조합은 이름과 ID를 공개하지 않고 합계에만 포함함.';
  const ranks = '‘A 상위’는 두 토픽 중 A가 OpenAlex 목록에서 B보다 앞선 논문 수임. 둘 중 한 방향이라도 5편 미만이면 양쪽 모두 —로 표시함.';
  const split = (m,ab) => ab == null ? ['—','—'] : [ab,m-ab];
  const filters = k => [
    Math.floor(k / 100) ? Math.floor(k / 100) + '년' : '2010–2025년',
    ['SCIE + SSCI','SCIE','SSCI'][Math.floor(k % 100 / 10)],
    ['제1저자 또는 교신저자','제1저자','교신저자'][k % 10]
  ];
  let state;
  window.topicPairLabel = title;

  function view(k, group) {
    const {n, rows, other} = group;
    const top = rows;
    const shown = top.reduce((s,row) => s + row[2], 0);
    const total = `융복합 후보 ${count(n)}편에서 서로 다른 세부 토픽 조합 ${count(group.k)}개를 확인함.`;
    const summary = top.length
      ? `5편 이상인 ${top.length}개 조합은 ${count(shown)}편(${pct(shown,n)}), 나머지 ${count(group.k-top.length)}개 조합은 ${count(n-shown)}편(${pct(n-shown,n)})임.`
      : '현재 조건에서 5편 이상 관측된 조합이 없음.';
    const rest = !n ? '선택 조건의 후보가 없어 비중을 계산하지 않음.' : `5편 미만인 ${count(group.k-rows.length)}개 조합의 합계는 ${count(other)}편(${pct(other,n)})임.`;
    return {k, n, rows, other, top, total, summary, rest, scope:filters(k).join(' · ')};
  }

  function download(data) {
    const {k,n,rows,other} = data;
    const header = ['발행 연도','색인','국내 소속 주저자','토픽 A ID','토픽 A 원문','A 한글 약칭','토픽 B ID','토픽 B 원문','B 한글 약칭','논문 수','후보 내 비중(%)','후보 전체 편수','토픽 A 상위(편)','토픽 B 상위(편)'];
    const row = (a,b,m,ab) => [...filters(k),a,english(a),labels[a],b,english(b),labels[b],m,(100*m/n).toFixed(4),n,...split(m,ab)];
    window.csv('세부토픽조합_'+k, [header,...rows.map(r=>row(...r)),
      [...filters(k),'','5편 미만 조합 합계','','','','',other,n?(100*other/n).toFixed(4):'',n,'—','—']]);
  }

  // The plot and exports always describe the full filter. Search only narrows the reference list.
  function reference(root, data) {
    const details = root.querySelector('details');
    const input = details.querySelector('input');
    const result = details.querySelector('tbody');
    const status = details.querySelector('[role=status]');
    const fold = s => s.toLowerCase().replace(/\s+/g,'');
    const index = data.rows.map(([a,b])=>fold([a,title(a),english(a),b,title(b),english(b)].join(' ')));
    const term = id => `<span lang="en">${esc(english(id))}</span> <small>${id}${labels[id]?' · '+esc(labels[id]):''}</small>`;
    function filter() {
      const words = input.value.trim().split(/[\s×]+/).map(fold);
      const matches = data.rows.filter((_,i)=>words.every(w=>index[i].includes(w)));
      status.textContent = `전체 ${count(data.rows.length)}개 중 ${count(matches.length)}개 조합 · ${count(matches.reduce((s,r)=>s+r[2],0))}편`;
      result.innerHTML = matches.map(([a,b,m,ab]) => {
        const [left,right] = split(m,ab);
        return `<tr><th scope="row">${term(a)}</th><td>${term(b)}</td><td>${count(m)}</td><td>${pct(m,data.n)}</td><td>${count(left)}</td><td>${count(right)}</td></tr>`;
      }).join('') || '<tr><td colspan="6">조건에 맞는 조합이 없음.</td></tr>';
      details.querySelector('.tp-scroll').scrollTop=0;
    }
    input.oninput = filter;
    details.ontoggle = () => { if (details.open && !result.children.length) filter(); };
  }

  window.renderTopicPairs = k => {
    const root = document.getElementById('topicView');
    if (!root) return;
    const group = window.topicPairs?.groups[k];
    if (!group) {
      state = null;
      root.textContent = '세부 토픽 집계를 불러오지 못함.';
      return;
    }
    if (state?.k === k && root.querySelector('figure')) return;
    const data = state = view(k,group);
    const {top,n,rows,total,summary,rest} = data;
    const bars = top.map((pair,i) => {
      const m = pair[2];
      return `<li><span class="tp-name">${esc(pairName(pair))}</span>
        <span class="tp-bar" aria-hidden="true"><span style="width:${100*m/top[0][2]}%"></span></span>
        <b>${count(m)}편</b><span class="tp-pct">${pct(m,n)}</span></li>`;
    }).join('');
    root.innerHTML = `<div class="row">
      <div class="name"><h3>세부 토픽 조합</h3><p>논문당 한 쌍</p></div>
      <ul class="items"><li>${total}<ul><li>${summary}</li></ul></li></ul>
      <button type="button" class="jump text-link" aria-label="조건에 맞는 전체 세부 토픽 조합 CSV 저장">CSV 저장 ↓</button>
    </div>
    <figure>
      ${bars?`<ol aria-label="세부 토픽 조합별 논문 수와 비중">${bars}</ol>`:''}
      <figcaption><b>그림 2. ${bars?'한 논문에 함께 나타난 세부 토픽 조합.':'세부 토픽 조합 · 5편 이상 관측된 쌍 없음.'}</b>
      ${bars?`막대 길이는 편수에 비례함. 비중은 후보 ${count(n)}편 기준임. `:''}${rest}</figcaption>
    </figure>
    <ul class="items tp-method"><li>${rule}<ul><li>${order}</li><li>${cutoff}</li></ul></li></ul>
    ${rows.length?`<details>
      <summary>세부 조합 ${count(rows.length)}개 전체 보기 · 토픽 순위별 편수와 OpenAlex ID</summary>
      <p class="fine">${ranks}</p>
      <p class="fine">한글은 일부 토픽의 약칭임. 동률은 토픽 ID 순으로 정렬함. 검색은 아래 표에만 적용함.</p>
      <label>토픽 검색 <input type="search" placeholder="한글 약칭, 영문명 또는 ID"></label>
      <p role="status" class="fine"></p>
      <div class="tp-scroll" tabindex="0" role="region" aria-label="세부 조합 목록">
      <table aria-label="5편 이상인 세부 조합, 논문 수 내림차순"><thead><tr><th scope="col">토픽 A</th><th scope="col">토픽 B</th><th scope="col">편수</th><th scope="col">비중</th><th scope="col">A 상위</th><th scope="col">B 상위</th></tr></thead><tbody></tbody></table>
      </div>
    </details>`:''}`;
    root.querySelector('button').onclick = () => download(data);
    if (rows.length) reference(root,data);
  };

  window.topicPairsNote = () => {
    if (!state) return '';
    const {top,n,scope,total,summary,rest} = state;
    const md = ['### 그림 2. 한 논문에 함께 나타난 세부 토픽 조합','',scope,'','- '+total,'- '+summary,''];
    if (top.length) {
      md.push('| 토픽 A | 토픽 B | 논문 수 | 후보 내 비중 | A 상위(편) | B 상위(편) |','|---|---|---:|---:|---:|---:|');
      for (const [a,b,m,ab] of top) md.push(`| ${title(a)} (${a}) | ${title(b)} (${b}) | ${count(m)}편 | ${pct(m,n)} | ${split(m,ab).map(count).join(' | ')} |`);
      md.push('','- '+ranks);
    }
    return md.concat(['- '+rest,'- '+rule,'- '+order,'- '+cutoff,'']).join('\n');
  };

  window.saveTopicFigure = () => {
    if (!state) return;
    const {top,k,n,scope,summary,rest} = state;
    const base = 124, step = 53, footer = base + step*top.length;
    const h = footer + 162;
    const text = (x,y,s,size=16,anchor='start',weight=400,color='#18233b') =>
      `<text x="${x}" y="${y}" text-anchor="${anchor}" font-size="${size}" font-weight="${weight}" fill="${color}">${esc(s)}</text>`;
    const parts = [
      `<svg xmlns="http://www.w3.org/2000/svg" width="1160" height="${h}" viewBox="0 0 1160 ${h}" font-family="Nanum Gothic, Apple SD Gothic Neo, Malgun Gothic, sans-serif" xml:lang="ko">`,
      '<title>그림 2. 한 논문에 함께 나타난 세부 토픽 조합</title>',
      `<desc>${esc(rule)} ${esc(summary)}</desc>`,
      '<rect width="100%" height="100%" fill="white"/>',
      text(34,46,'그림 2. 한 논문에 함께 나타난 세부 토픽 조합',25,'start',700),
      text(34,82,scope+' · 후보 '+count(n)+'편'),
      '<path d="M34 98H1126" stroke="#d3daea"/>'
    ];
    top.forEach((pair,i)=>{
      const y = base + i*step, m = pair[2];
      parts.push(text(34,y+5,pairName(pair),17),
        `<rect x="578" y="${y-7}" width="${362*m/top[0][2]}" height="14" fill="#3454dd"/>`,
        text(1044,y+5,count(m)+'편',17,'end',700), text(1126,y+5,pct(m,n),17,'end'));
    });
    [summary,rest,rule,order].forEach((s,i)=>parts.push(text(34,footer+18+i*33,s,15,'start',400,'#455369')));
    parts.push('</svg>');
    window.saveFile('그림2_세부토픽조합_'+k+'.svg','image/svg+xml',parts.join('\n'));
  };
})();
