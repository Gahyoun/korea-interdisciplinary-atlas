(() => {
  'use strict';

  // Editorial short labels. Topic IDs and OpenAlex names stay unchanged in the source list.
  const labels = {
    T10009:'치매·인지장애', T10015:'유전체학·계통발생학', T10027:'당뇨·심혈관 위험·지단백질',
    T10028:'토픽 모델링', T10036:'신경망 응용', T10052:'의료영상 분할',
    T10059:'골조직공학 재료', T10063:'나노입자 약물 전달', T10071:'뼈 건강·골다공증',
    T10079:'나노입자 합성·응용', T10102:'과학계량학·계량서지학', T10105:'골관절염 치료·기전',
    T10131:'금·은 나노입자 합성·응용', T10157:'운동 수행·훈련', T10158:'암 면역치료·바이오마커',
    T10162:'온라인·혼합 학습', T10163:'금속 착물 합성·물성', T10176:'중간엽 줄기세포',
    T10180:'분석화학 기법 개발', T10197:'막 분리 기술', T10202:'폐암 진단·치료',
    T10207:'바이오센싱·생물분석', T10212:'전기화학 센서·바이오센서', T10235:'건강 격차·건강 결과',
    T10272:'정신건강 치료·접근성', T10274:'헤테로고리 화합물 합성·활성', T10280:'어깨 손상·치료',
    T10324:'미생물 환경 정화·생물계면활성제', T10329:'갑상선암 진단·치료', T10336:'암세포·전이',
    T10343:'하이드로젤 합성·물성·응용', T10352:'신체 활동·건강', T10370:'교통·도로 안전',
    T10372:'심장 영상·진단', T10379:'세포역학·상호작용', T10411:'식품 단백질',
    T10412:'미세유체·모세관 전기영동', T10432:'DNA·핵산 화학', T10442:'무릎 손상·재건술',
    T10444:'상황 인지형 행동 인식', T10447:'환경독성학·생태독성학', T10455:'족부·족관절 수술',
    T10505:'다능성 줄기세포', T10509:'종교·영성·심리학', T10510:'뇌졸중 재활·회복',
    T10522:'의료영상 기법·응용', T10526:'HIV·에이즈 치료제 개발', T10552:'대장암 검진·발견',
    T10564:'하수 처리·질소 제거', T10578:'초분자화학·착물', T10593:'세균 생물막·정족수 감지',
    T10616:'스마트 농업·인공지능', T10640:'분광학·화학계량 분석', T10645:'심정지·소생술',
    T10648:'가상현실 응용·영향', T10662:'초음파·음파 전파', T10686:'내분비계 교란물질의 영향·위험',
    T10721:'계면활성제·콜로이드', T10722:'일·가정 양립', T10725:'RNA 간섭·유전자 전달',
    T10727:'초음파 영상·탄성영상', T10729:'의생명용 전기방사 나노섬유', T10745:'심박변이도·자율신경 조절',
    T10756:'에스트로겐·관련 호르몬의 영향', T10764:'데이터 프라이버시 보호 기술', T10771:'상처 치유·치료',
    T10773:'질환과 세포외 소포', T10782:'암 진단·치료용 나노플랫폼', T10784:'근육 활성·근전도',
    T10809:'산업 보건·안전 연구', T10828:'생체인식·보안', T10844:'방사선량·영상',
    T10857:'전자현미경 기법·응용', T10859:'고분자 표면 상호작용', T10862:'인공지능 암 검출',
    T10903:'포르피린·프탈로시아닌 화학', T10916:'수술 시뮬레이션·훈련', T10925:'척수 손상',
    T10957:'광역학 치료', T10977:'광학 영상·분광법', T11004:'갑각류 생물학·생태학',
    T11018:'하지 생체역학·병리', T11021:'심전도 모니터링·분석', T11023:'의지·재활로봇',
    T11045:'프라이버시·보안·데이터 보호', T11084:'직장 내 건강·웰빙', T11122:'온라인 학습·분석',
    T11190:'의생명 3D 프린팅', T11196:'비침습 생체신호 모니터링', T11197:'디지털 게임·미디어',
    T11219:'골대사·골질환', T11238:'의료 시뮬레이션 교육', T11240:'발광·형광 소재',
    T11324:'의생명·화학 분광법', T11340:'해면동물·천연물', T11361:'디지털 방사선·유방 영상',
    T11385:'천연물 생리활성·합성', T11393:'바이오센서·검출 분석', T11423:'농약 잔류·안전성',
    T11460:'의약품 분석법', T11467:'외상·응급의료', T11505:'생식생물학·수생생물 영향',
    T11547:'세스퀴테르펜·국화과 식물', T11613:'식물화학·생리활성', T11636:'의료·교육 인공지능',
    T11685:'제브라피시 의생명 연구', T11686:'덴드리머·초분지 고분자', T11709:'중의학 분석',
    T11748:'유기인 화합물 합성', T11754:'SARS-CoV-2 검출·검사', T11791:'미생물 군집 생태·생리',
    T11824:'손상 역학·예방', T11902:'지능형 튜터링·적응형 학습', T11980:'인구 이동·위치 기반 분석',
    T11984:'해부학·의료기술', T12006:'인간공학·근골격계 질환', T12023:'콜린에스터레이스·신경퇴행성 질환',
    T12039:'전자·X선 분광법', T12055:'붕소 화합물', T12149:'나노클러스터 합성·응용',
    T12167:'세균 동정·감수성 검사', T12180:'극지 연구·생태학', T12215:'식물 성분 연구·생리활성',
    T12264:'조직공학·재생의학', T12360:'식물 유래 리그난 합성·활성', T12386:'X선·CT 영상',
    T12422:'의료영상 라디오믹스·기계학습', T12677:'스포츠 동역학·생체역학', T12811:'노화·건강·장애',
    T12867:'바이오센싱 기술·응용', T12878:'의약품 품질·위조', T12906:'수술용 봉합사·접착제',
    T13026:'천연화합물 활용 치료', T13315:'사업장 안전보건', T13340:'완화의료·암 환자 돌봄',
    T13488:'생활체육·신체 활동', T13695:'고령화·노인 돌봄·사회문제', T13751:'보건의료·교육 연구',
    T13910:'전산·텍스트 분석', T13923:'원자핵·방사능 연구', T14414:'교육 인공지능',
    T14510:'의료영상·분석', T14521:'약용식물 연구',
    T10006:'직무 만족·조직 행동', T10051:'천식·호흡기 질환', T10055:'관광 연구',
    T10084:'근골격계 통증·재활', T10114:'균형·보행·낙상 예방', T10118:'SARS-CoV-2·코로나19',
    T10190:'대기질·건강 영향', T10211:'계산 기반 신약 탐색', T10256:'약물 용해도·전달 시스템',
    T10298:'도시 교통·접근성', T10359:'치과 임플란트 시술·결과', T10391:'보건의료 정책·관리',
    T10404:'효소 촉매·고정화', T10410:'코로나19 역학', T10427:'시지각·시각 처리',
    T10467:'심리측정법·검사', T10507:'바이오디젤 생산·응용', T10642:'대기압 플라스마 응용',
    T10880:'기업의 환경 지속가능성', T10898:'친환경 행동·태도', T10914:'촉각·감각 상호작용',
    T10920:'첨단 약물 전달 시스템', T11396:'보건의료 인공지능', T11455:'미생물 불활성화',
    T11531:'보건의료 체계·개혁', T11605:'시각적 주의·현저성 탐지', T11687:'원격 조작·햅틱 시스템',
    T11948:'재료과학 기계학습', T12402:'여행자 건강', T13032:'코로나19 예방·영향',
    T13117:'보건교육·타당도 검증', T13702:'보건의료 기계학습'
  };

  const count = n => n.toLocaleString('ko-KR');
  const pct = (n,total) => (100 * n / total).toFixed(1) + '%';
  const esc = text => String(text).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
  const english = id => window.topicPairs.names[id];
  const title = id => labels[id] || english(id);
  const pairName = ([a,b]) => title(a) + ' × ' + title(b);
  const rule = 'OpenAlex 상위 세 토픽 중 점수가 각각 0.10 이상인 쌍을 1·2순위, 1·3순위, 2·3순위 순으로 검토함. 비인접 기준을 처음 충족한 한 쌍만 논문당 한 번 집계함.';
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
    const top = rows.slice(0,8);
    const shown = top.reduce((s,row) => s + row[2], 0);
    const total = `융복합 후보 ${count(n)}편에서 서로 다른 세부 토픽 조합 ${count(group.k)}개를 확인함.`;
    const summary = top.length
      ? `상위 ${top.length}개 조합은 ${count(shown)}편(${pct(shown,n)}), 나머지 ${count(group.k-top.length)}개 조합은 ${count(n-shown)}편(${pct(n-shown,n)})임.`
      : '현재 조건에서 5편 이상 관측된 조합이 없음.';
    const rest = `5편 미만인 ${count(group.k-rows.length)}개 조합의 합계는 ${count(other)}편(${pct(other,n)})임.`;
    return {k, n, rows, other, top, total, summary, rest, scope:filters(k).join(' · ')};
  }

  function download(data) {
    const {k,n,rows,other} = data;
    const header = ['발행 연도','색인','국내 소속 주저자','토픽 A ID','토픽 A 원문','A 한글 약칭','토픽 B ID','토픽 B 원문','B 한글 약칭','논문 수','후보 내 비중(%)','후보 전체 편수','토픽 A 상위(편)','토픽 B 상위(편)'];
    const row = (a,b,m,ab) => [...filters(k),a,english(a),labels[a],b,english(b),labels[b],m,(100*m/n).toFixed(4),n,...split(m,ab)];
    window.csv('세부토픽조합_'+k, [header,...rows.map(r=>row(...r)),
      [...filters(k),'','5편 미만 조합 합계','','','','',other,(100*other/n).toFixed(4),n,'—','—']]);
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
