'use strict';
const D=window.ATLAS, fmt=n=>n==null?'—':n.toLocaleString('ko-KR'), pct=(a,b)=>b?(100*a/b).toFixed(100*a/b<1?3:1)+'%':'—';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const field=i=>i<0?'기타 분야':D.fields[i],selected=id=>$(id).selectedOptions[0].text;
const sec={U:'대학',R:'독립 연구소',H:'의료기관',C:'기업',O:'기타·미분류'};

let x,pg=0,chosen,filtered=[],k=0;
const limit=6;
function table(headers,rows,label){
 return '<table aria-label="'+label+'"><thead><tr>'+headers.map(a=>'<th scope="col">'+a+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr><th scope="row">'+r[0]+'</th>'+r.slice(1).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}

// All editorial statements are computed from the current aggregation.
const share=(m,n)=>(100*m/n).toFixed(3)+'%';
const scope=()=>[selected('year'),selected('index'),selected('role')].join(' · ');
const compareName=()=> $('omit').checked?'양쪽에서 제외':'양쪽에 포함';
function measures(g,exclude=$('omit').checked){
 const [n,m]=exclude?g.overlap:[0,0];
 const entry=type=>{
  const [total,mixed]=g.sectors[type];
  return {n:total-n,m:mixed-m,rate:100*(mixed-m)/(total-n)};
 };
 const u=entry('U'),r=entry('R');
 return {u,r,gap:r.rate-u.rate};
}
const historyRows=()=>D.years.map(({yr})=>({yr,...measures(D.groups[yr*100+k%100])}));
const delta=d=>Math.abs(d)<.0005?'두 유형의 비중 차이는 0.0005%p 미만임.':
 (d>0?'독립 연구소의':'대학의')+' 비중이 <strong>'+Math.abs(d).toFixed(3)+'%p</strong> 높음.';
const rowCols=['연도','대학 분석 대상','대학 후보','대학 비중','독립 연구소 분석 대상','독립 연구소 후보','독립 연구소 비중','연구소 − 대학 (%p)'];
const gapText=d=>Math.abs(d)<.0005?'절댓값 0.0005 미만':(d>0?'+':'')+d.toFixed(3);
function compare(){
 const {u,r,gap}=measures(x);
 const series=historyRows();
 const lead=($('omit').checked?'두 유형에 겹치는 논문을 양쪽에서 제외하면 ':'')+'융복합 후보는 대학 <strong>'+fmt(u.m)+'편</strong>, 독립 연구소 <strong>'+fmt(r.m)+'편</strong>임.';
 $('intro').innerHTML='<li>'+lead+'</li><li>후보 비중은 대학 '+share(u.m,u.n)+', 연구소 <span class="keep">'+share(r.m,r.n)+'임.</span> '+delta(gap)+'</li>';
 $('focusTable').innerHTML=table(['주저자 소속','분석 대상','융복합 후보','후보 비중'],[['대학',u],['독립 연구소',r]].map(([label,v])=>[label,fmt(v.n)+'편',fmt(v.m)+'편',share(v.m,v.n)]),'선택 조건의 대학과 독립 연구소 비교');
 const outside=x.n-x.sectors.R[0]-x.sectors.U[0]+x.overlap[0];
 $('comparison').textContent='대학과 연구소 소속이 겹친 '+fmt(x.overlap[0])+'편을 '+compareName()+'함. 어느 쪽에도 해당하지 않는 '+fmt(outside)+'편은 표에서 제외함. 비중 차이는 반올림 전 값으로 계산함.';
 const adjusted=measures(x,true);
 $('rates').innerHTML='<li>양쪽에서 제외한 뒤의 비중은 대학 '+fmt(adjusted.u.m)+'편 / '+fmt(adjusted.u.n)+'편('+share(adjusted.u.m,adjusted.u.n)+'), 독립 연구소 '+fmt(adjusted.r.m)+'편 / '+fmt(adjusted.r.n)+'편('+share(adjusted.r.m,adjusted.r.n)+')임.<ul><li>'+delta(adjusted.gap)+'</li></ul></li>';
 $('overlap').innerHTML='<li>원집계에서 독립 연구소의 후보 '+fmt(x.sectors.R[1])+'편 중 '+fmt(x.overlap[1])+'편('+pct(x.overlap[1],x.sectors.R[1])+')이 대학 소속에도 해당함.<ul><li>한 사람의 복수 소속과 여러 주저자의 서로 다른 소속이 모두 포함돼 공동연구율을 뜻하지 않음.</li></ul></li>';
 const cells=series.map(({yr,u,r,gap})=>[yr,u.n,u.m,share(u.m,u.n),r.n,r.m,share(r.m,r.n),gapText(gap)]);
 $('trendTable').innerHTML=table(rowCols,cells.map(row=>row.map((v,i)=>i?fmt(v):v)),'그림 1 연도별 기관 유형 비교');
 $('exportTrend').onclick=()=>csv('기관비교_2010_2025_'+k%100, [['색인',selected('index'),'주저자',selected('role'),'두 유형 동시 관측',compareName()],rowCols,...cells]);
 drawTrend();
}

function reading(){
 const date=+$('year').value?selected('year'):'2010–2025년';
 const ed=+$('index').value,role=+$('role').value;
 const edition=['SCIE 또는 SSCI','SCIE','SSCI'][ed],who=['제1저자 또는 교신저자','제1저자','교신저자'][role];
 $('period').textContent=[date,selected('index'),selected('role')].join(' · ');

 $('definition').innerHTML='<li>'+date+' 발행 영문 논문 중 '+who+'의 국내 소속이 확인되고, 해당 연도 '+edition+' 저널 목록과 일치한 <strong>'+fmt(x.n)+'편</strong>을 분석함.<ul><li>상위 세 토픽에서 점수가 각각 0.10 이상이고 세부 판정까지 통과한 쌍이 있는 <strong>'+fmt(x.m)+'편('+share(x.m,x.n)+')</strong>을 융복합 후보로 분류함.</li><li>저널 단위로 대조한 결과임. 연도에 따라 일부 목록만 확보됨. <a href="#annual">관측 범위 확인</a></li></ul></li>';
 compare();
 const {u,r,gap}=measures(x);
 showEvidence();
 $('meaning').textContent=(Math.abs(gap)<.0005?'두 유형의 비중 차이가 0.0005%p 미만임.':(gap>0?'독립 연구소':'대학')+'에서 후보 비중이 더 높음.')+' 반올림 전 비율로 차이를 구함. 사례가 적으면 논문 한 편으로도 차이가 달라질 수 있음.';
 renderMath(x);
 const y0=D.years[0],y1=D.years.at(-1);
 $('timeNote').textContent='두 색인과 두 주저자 조건을 통합하면 2010년 분석 대상 '+fmt(y0.indexed)+'편 중 '+fmt(y0.mixed)+'편('+pct(y0.mixed,y0.indexed)+'), 2025년 '+fmt(y1.indexed)+'편 중 '+fmt(y1.mixed)+'편('+pct(y1.mixed,y1.indexed)+')이 후보임. 관측 범위가 달라 실제 연구 활동의 증가율로 해석하기 어려움.';
}

// The opening figure uses the revised classification. The previous series remains below.
function drawHero(){
 const width=$('heroPlot').clientWidth;
 if(width)$('heroPlot').replaceChildren(Figures.timeline(evidenceYears(),width,$('heroMetric').value).svg);
}
function drawTrend(){
 drawHero();
 const series=historyRows(),mode=$('metric').value;
 const width=$('plot').clientWidth;
 if(!width)return;
 const {svg,x0,x1,mark}=Figures.timeline(series,width,mode);
 $('lines').replaceChildren(svg);
 const slider=$('cursor');
 slider.style.left=(x0-8)+'px';slider.style.width=(x1-x0+16)+'px';
 function show(active=true){
  const i=+slider.value-series[0].yr,d=series[i];
  mark(active?i:null);
  const label=v=>mode==='count'?fmt(v.m)+'편':mode==='share'?share(v.m,v.n):fmt(v.m)+'편 ('+share(v.m,v.n)+')';
  const diff=mode==='count'?(d.u.m===d.r.m?'편수 같음':(d.u.m>d.r.m?'대학이 ':'연구소가 ')+fmt(Math.abs(d.u.m-d.r.m))+'편 많음'):Math.abs(d.gap)<.0005?'차이 0.0005%p 미만':(d.gap>0?'연구소가 ':'대학이 ')+Math.abs(d.gap).toFixed(3)+'%p 높음';
  slider.setAttribute('aria-valuetext',d.yr+'년 대학 '+label(d.u)+', 독립 연구소 '+label(d.r)+', '+diff);
  $('readout').innerHTML='<strong>'+d.yr+'년</strong><span class="u">대학 '+label(d.u)+'</span><span class="r">연구소 '+label(d.r)+'</span><span>'+diff+'</span>';
 }
 slider.oninput=slider.onfocus=()=>show();
 slider.onblur=()=>show(false);
 slider.onpointerleave=()=>{if(document.activeElement!==slider)show(false)};
 slider.onpointermove=e=>{
  if(e.pointerType!=='mouse'||e.buttons)return;
  slider.value=series[Math.max(0,Math.min(15,Math.round(15*(e.clientX-$('lines').getBoundingClientRect().left-x0)/(x1-x0))))].yr;
  show();
 };
 show(document.activeElement===slider);
 const higher=series.filter(d=>d.gap>0).length;
 const qualifier=series.some(d=>d.r.n<100)?'연구소 논문이 100편 미만인 해가 있음. ':'';
 const result=mode==='count'?'16개 연도 중 '+series.filter(d=>d.u.m>d.r.m).length+'개 연도에서 대학의 후보 편수가 더 많음. ':(higher===16?'매년':'16개 연도 중 '+higher+'개 연도에서')+' 독립 연구소의 후보 비중이 더 높음. ';
 $('trendName').textContent='그림 1. 연도별 융복합 후보 '+(mode==='count'?'편수':mode==='share'?'비중':'편수와 비중')+'(2010–2025년).';
 $('trendNote').textContent=result+qualifier+'두 소속이 함께 확인된 논문은 '+compareName()+'함.';
}
$('fig1').onclick=()=>{
 const meta='2010–2025년   ·   국내 소속 '+selected('role')+'   ·   '+selected('index')+'   ·   중복 소속 '+compareName();
 const el=Figures.timeline(historyRows(),870,'both',meta).svg;
 saveFile('그림1_기관별_편수와_비중.svg','image/svg+xml',new XMLSerializer().serializeToString(el));
};
$('fig2').onclick=()=>window.saveTopicFigure();

function detail(){
 const el=$('detail');
 if(!chosen){el.innerHTML='<p class="empty">표시할 토픽이 없음. 검색어나 필터 조정 필요.</p>';return}
 const [t,f,n,a,h,ranks,byType={}]=chosen;
 el.innerHTML='<small>'+field(f)+'</small><h3>'+esc(t)+'</h3><p>논문 '+fmt(n)+'편　·　주저자 ID '+fmt(a)+'개　·　기관 '+fmt(h)+'곳</p><p class="dist">'+Object.keys(sec).filter(z=>byType[z]).map(z=>sec[z]+' '+fmt(byType[z])+'편').join(' · ')+'</p><h4>함께 관측된 다른 토픽</h4><p class="dist">'+(chosen[7].map(([u,num])=>esc(u)+' '+fmt(num)+'편').join('<br>')||'이 방향으로 5편 이상인 상대 토픽이 없음.')+'</p><h4>주저자 소속 상위 기관</h4>'+(ranks.length?ranks.map(([id,s,v,au],i)=>'<div class="rank"><b>'+(i+1)+'</b>'+esc(id)+'<span><strong>'+fmt(v)+'편</strong> · ID '+fmt(au)+'개</span></div><meter aria-label="'+esc(id)+' 논문 수" min="0" max="'+ranks[0][2]+'" value="'+v+'"></meter>').join(''):'<p>이 토픽에서 5편 이상 관측된 단일 기관이 없음.</p>');
}
function directory(){
 const word=$('q').value.toLowerCase().trim(),term=({'양자':'quantum','양자컴퓨팅':'quantum computing','양자 컴퓨팅':'quantum computing','양자계산':'quantum computing','과학계량학':'scientometrics','계량서지학':'bibliometrics','과학학':'scientometrics','scisci':'scientometrics','의료':'medical','유전체':'genom','인공지능':'artificial intelligence','반도체':'semiconductor','에너지':'energy'})[word]||word,f=$('field').value;
 filtered=topicData.filter(([t,i])=>(f==='all'||i===+f)&&[t,field(i),D.en[i]].some(v=>v.toLowerCase().includes(term)));
 let chunk=filtered.slice(pg*limit,(pg+1)*limit);if(!chunk.includes(chosen))chosen=chunk[0];
 $('entries').innerHTML=chunk.map((r,i)=>'<button data-i="'+i+'" aria-pressed="'+(chosen===r)+'"><span>'+esc(r[0])+'</span><strong>'+fmt(r[2])+'</strong></button>').join('')||'<div class="empty">조건에 맞는 토픽이 없음.</div>';
 $('entries').querySelectorAll('button').forEach((b,i)=>b.onclick=()=>{
  chosen=chunk[i];$('entries').querySelectorAll('button').forEach(e=>e.setAttribute('aria-pressed',e===b));detail();
  if(window.innerWidth<=830)$('detail').scrollIntoView({block:'nearest'});
 });
 const pages=Math.ceil(filtered.length/limit);
 $('pager').innerHTML='<span>총 '+fmt(filtered.length)+'개</span><button aria-label="이전 페이지" '+(!pg?'disabled':'')+'>←</button><strong>'+(pages?pg+1:0)+' / '+pages+'</strong><button aria-label="다음 페이지" '+(pg+1>=pages?'disabled':'')+'>→</button>';
 const bs=$('pager').querySelectorAll('button');
 bs.forEach((b,i)=>b.onclick=()=>{pg+=i?1:-1;directory();$('pager').querySelectorAll('button')[i].focus()});
 $('exportTopics').disabled=!filtered.length;detail()
}
const sectHeaders=['소속 유형','분석 대상 논문','융복합 후보','후보 주저자 ID','융복합 비중'];
const annualHeaders=['연도','원부 논문','영문·국내 주저자','SCIE','SSCI','색인 중복','분석 대상 논문','융복합 후보','후보 비중'];
const annualRows=D.years.map(y=>[y.yr,y.records,y.any_kr,y.scie,y.ssci,y.both_indexes,y.indexed,y.mixed,pct(y.mixed,y.indexed)]);
function annual(){
 $('annualTable').innerHTML=table(annualHeaders,[...annualRows].reverse().map(([y,...values])=>[y+([2011,2012,2013,2017,2018,2020].includes(y)?' <span class="partial">부분</span>':'')].concat(values.map(fmt))),'연도별 논문 및 색인 관측 범위');
 $('coverageNote').textContent='2010년 SCIE는 같은 연도의 JCR 과학 분야 자료로 대조함. 2011~2013년 SCIE 및 2017·2018·2020년 SSCI는 일부 저널만 확인됨. 모든 연도에서 저자·저널 정보가 누락될 수 있음.';
}
function update(){
 k=+$('year').value*100+10*+$('index').value+ +$('role').value;x=D.groups[k];
 if(!x)return;
 $('cursor').value=+$('year').value||2025;reading();
 const yr=+$('year').value,ed=+$('index').value;
 const incomplete=!yr||([2011,2012,2013].includes(yr)&&ed!==2)||([2017,2018,2020].includes(yr)&&ed!==1);
 $('scope').textContent='발행연도별 저널 목록과 ISSN이 일치한 관측치임. '+(incomplete?'선택 기간에 부분 목록이 포함됨. ':'')+'개별 논문의 WoS 등재 여부는 별도 확인이 필요함.';
 $('sensitivity').textContent='현재 조건에서 점수 0.10 이상인 1순위 분야를 확인한 논문은 '+fmt(x.el)+'편임. 토픽별 점수 기준을 0.20 이상으로 높이면 융복합 후보는 '+fmt(x.m20)+'편('+pct(x.m20,x.n)+')임.';
 $('supplement').textContent='현재 조건에서 NTIS로 저널 식별자를 보완한 논문은 '+fmt(x.supp)+'편('+pct(x.supp,x.n)+')임.';
 const rows=Object.entries(sec).filter(([s])=>x.sectors[s]);

 $('sector').innerHTML=table(sectHeaders,rows.map(([s,label])=>{const [n,m,a]=x.sectors[s];return [label,fmt(n),fmt(m),fmt(a),pct(m,n)]}),'소속 유형 간 비교');
 window.renderTopicPairs(k);renderCutoffs();
 params();
}
// The downloadable note contains only public aggregates for the selected view.
function saveFile(name,mime,body){
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([body],{type:mime+';charset=utf-8'}));
 a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1800);
}
function saveNote(){
 const mdTable=id=>{
  const [head,...rows]=[...$(id).querySelectorAll('tr')].map(tr=>[...tr.cells].map(c=>c.textContent.trim().replaceAll('|','\\|')));
  return [head,head.map((_,i)=>i?'---:':'---'),...rows].map(r=>'| '+r.join(' | ')+' |').join('\n');
 };
 const list=(id,depth=0)=>[...(typeof id==="string"?$(id):id).children].map(li=>{
  const head=[...li.childNodes].filter(el=>el.nodeName!=='UL').map(el=>el.textContent).join('').trim();
  const sub=li.querySelector(':scope > ul');
  return '  '.repeat(depth)+'- '+head+(sub?'\n'+list(sub,depth+1):'');
 }).join('\n');
 const equation=key=>key==='multiple'&&!measures(x).r.m?'독립 연구소의 후보가 0편이므로 배율은 계산하지 않음.':'$$\n'+document.querySelector('[data-formula="'+key+'"]').dataset.tex+'\n$$\n';
 const link=new URL('https://gahyoun.github.io/korea-interdisciplinary-atlas/');
 link.search=location.search;
 const notes=[
  '# 대학과 연구소의 융복합 연구','',scope(),'',
  '## 0. 융합의 뜻과 측정','',$('defText').textContent,'',mdTable('defSteps'),'',
  '## 초록과 인용 문헌으로 재판정','',list('summary'),'', $('evLead').textContent,'', $('evTrendHelp').textContent,'',mdTable('evTrendTable'),'','전체 범위의 단계별 판정','',mdTable('evCross'),'',
  $('evCoverage').textContent,'',$('evSteps').textContent,'',mdTable('evAnnual'),'',
  $('evOmitNote').textContent,'',mdTable('evOmitTable'),'',$('evDirection').textContent,'',
  '### 재판정 조건별 후보 수','',mdTable('evCompare'),'',
  '## 이전 제목 기준 · 기관별 비교','',list('intro'),'',
  mdTable('focusTable'),'', $('comparison').textContent,'',
  '## 수식과 해석','',
  '논문 i의 상위 세 토픽 중 점수 0.10 이상인 토픽 집합을 Fᵢ로 둠. 분야군 구분, 토픽별 기준 논문 30편, 제목 및 학술지 유사도 상위 5% 제외, AI 제목 검토를 통과한 세부 토픽 쌍의 집합을 E로 둠. 관측이 모호한 쌍은 보류함. 후보는 한 편당 한 번만 셈. [분류표](https://gahyoun.github.io/korea-interdisciplinary-atlas/funding.html#rule)','',
  equation('flag'),'N은 전체 분석 대상 논문 수, M은 융복합 후보 수임.','',equation('pool'),$('sensitivity').textContent,'',
  'P는 해당 소속의 논문 집합, U는 대학, R은 독립 연구소임.','',equation('basis'),
  '대학의 후보 수를 독립 연구소의 후보 수로 나눈 배율임.','',equation('multiple'),
  '각 소속의 비중과 독립 연구소에서 대학을 뺀 차이(%p)임.','',
  equation('university'),equation('institute'),equation('difference'),
  $('meaning').textContent,'',
  '두 소속이 겹치는 논문 집합 C를 각 유형에서 제외한 비중임.','',equation('exclusive'),
  '- '+$('rates').textContent,'- '+$('overlap').textContent,'- '+$('limits').textContent,'',
  '## 세부 토픽 조합과 주저자 소속','',window.topicPairsNote(),'',
  '### 과거 조합의 상대적 희소성 · 1·2순위 고정 집계','',$('priorReading').textContent,'',
  '$$\\nS=\\\\log_2\\\\left(\\\\frac{E+5}{O+5}\\\\right)\\n$$','',
  'O는 관측 편수, E는 순위별 토픽 출현 빈도를 맞춘 기대 편수임. 관측치가 기대치보다 크면 점수가 음수가 됨.','',
  '### 독립분과 비교','',$('disciplineStatus').textContent,'',
  '30개는 기존 조건, 50개는 1천 편 기준을 추가한 결과, 100개는 전 계열 비교도 포함한 결과임. 독립 실험 횟수로 볼 수 없음.','',
  '### 토픽별 주저자 소속 · '+selected('cutMethod'),'',$('cutRule').textContent,'',
  '|인접 범위|후보 논문|주저자 ID|기관 ID|대학 논문|연구소 논문|','|---|---|---|---|---|---|',...cutRows().map(r=>'|'+r.slice(0,6).join('|')+'|'),'',
  '- '+$('topicNote').textContent,'- '+$('case').textContent,'',
  '## 연도별 기관 비교','','2010–2025년 전 기간에 선택한 저널 색인과 저자 조건을 적용함. 대학·연구소 모두에 해당하는 논문은 '+compareName()+'함.','',
  mdTable('trendTable'),'',
  '## 전 기간 고정 비교 · 선택한 필터와 별도','',
  ...['ruleBrief','fundBrief'].flatMap(id=>[
   '### '+$(id).querySelector('h3').textContent,'',$(id).querySelector('p').textContent,'',
   mdTable(id),'',$(id).querySelector('p:last-of-type').textContent,''
  ]),
  '### 대학과 독립 연구소 · 2010–2025년','',$('fixedCompare').querySelector('p').textContent,'',
  mdTable('fixedCompare'),'','집단별 최소 편수를 바꾸면 비교에 남는 토픽과 연도도 달라짐. 기관 유형의 효과로 해석하기 어려움.','',
  '## 자료와 판정 기준','','- '+$('definition').textContent.replace('관측 범위 확인',''),'- '+$('coverageNote').textContent,'- '+$('scope').textContent,'',
  '[같은 분석 조건으로 열기]('+link.toString()+')',''
 ];
 saveFile('융복합연구_노트_'+k+($('omit').checked?'_중복제외':'')+'.md','text/markdown',notes.join('\n'));
}
$('exportNote').onclick=saveNote;

function csv(name,rows){
 const body=rows.map(r=>r.map(v=>'"'+String(v??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n');
 saveFile(name+'.csv','text/csv','\uFEFF'+body);
}
$('export').onclick=()=>{
 const head=['발행 연도','색인','저자','분석 대상 논문','융복합 후보','비중','후보 주저자 ID','후보 소속 기관','1순위 0.10 이상','0.20 기준 후보','두 색인 일치','NTIS 보완'];
 csv('분야결합_'+k,[head,[selected('year'),selected('index'),selected('role'),x.n,x.m,share(x.m,x.n),x.auth,x.inst,x.el,x.m20,x.dual,x.supp],[],sectHeaders,...Object.entries(x.sectors).map(([s,[n,m,a]])=>[sec[s],n,m,a,pct(m,n)]),[],['세부 토픽 A','세부 토픽 B','편수','비중'],...window.topicPairs.groups[k].rows.map(([a,b,n])=>[window.topicPairLabel(a),window.topicPairLabel(b),n,pct(n,x.m)]),['5편 미만 조합 합계','',window.topicPairs.groups[k].other,pct(window.topicPairs.groups[k].other,x.m)]]);
};
$('exportTopics').onclick=()=>csv('토픽별기관_'+k+'_'+$('cutMethod').value+cutPercent,[['판정','인접 범위','기간','색인','주저자','토픽','분야','논문','주저자 ID','기관 수','대학 논문','연구소 논문','의료기관 논문','기업 논문','기타 논문','기관명','유형','기관 논문','기관 주저자 ID'],...filtered.flatMap(([t,f,n,a,h,ls,types={}])=>(ls.length?ls:[[]]).map(([id,s,m,v])=>[selected('cutMethod'),cutPercent+'%',selected('year'),selected('index'),selected('role'),t,field(f),n,a,h,...Object.keys(sec).map(s=>types[s]||0),id,sec[s],m,v]))]);
$('exportAnnual').onclick=()=>csv('연도별_관측범위_2010_2025',[[...annualHeaders,'영문 논문','국내 제1저자','국내 교신저자','두 조건 동시','저널 ISSN 확인','목록 주의'],...annualRows.map((r,i)=>{const y=D.years[i];return [...r,y.eng,y.first_kr,y.corr_kr,y.both_kr,y.venue,[2011,2012,2013].includes(r[0])?'SCIE 부분':[2017,2018,2020].includes(r[0])?'SSCI 부분':r[0]===2010?'SCIE JCR 대조':'']})]);
$('year').innerHTML='<option value="0">전체 (2010–2025)</option>'+[...D.years].reverse().map(y=>'<option value="'+y.yr+'">'+y.yr+'년</option>').join('');

$('filters').onchange=update;$('filters').onsubmit=e=>e.preventDefault();
$('q').oninput=$('field').onchange=()=>{pg=0;directory()};
window.addEventListener('restyle',drawTrend);
function params(){
 const url=new URL(location.href);
 for(const [name,val] of [['view',k],['omit',$('omit').checked?'1':''],['metric',$('metric').value==='both'?'':$('metric').value],['review',$('evMode').value==='core'?'core':''],['cut',cutPercent===5?'':cutPercent],['cutmethod',$('cutMethod').value==='mix'?'':$('cutMethod').value],['pairs','']]){
  if(val)url.searchParams.set(name,val);else url.searchParams.delete(name)
 }
 history.replaceState(null,'',url);
}
function restoreFilters(){
 const saved=new URLSearchParams(location.search),code=Number(saved.get('view'));
 cutPercent=cutLevels.includes(+saved.get('cut'))?+saved.get('cut'):5;
 $('cutMethod').value=['core','fixed','wide'].includes(saved.get('cutmethod'))?saved.get('cutmethod'):'mix';
 const init=Number.isInteger(code)&&D.groups[code]?code:0;
 $('year').value=Math.floor(init/100);$('index').value=Math.floor(init%100/10);$('role').value=init%10;
 $('evMode').value=saved.get('review')==='core'?'core':'all';
 $('omit').checked=saved.get('omit')==='1';
 $('metric').value=['count','share'].includes(saved.get('metric'))?saved.get('metric'):'both';
 update();
}
window.addEventListener('popstate',restoreFilters);
$('omit').onchange=()=>{reading();params()};
$('metric').onchange=()=>{drawTrend();params()};
$('heroMetric').onchange=drawHero;
$('apply').onclick=()=>document.querySelector('a[href="#orgs"]').click();
$('filters').onreset=()=>{
 cutPercent=5;$('cutMethod').value='mix';$('field').value='all';$('q').value='';
 $('omit').checked=false;$('metric').value='both';$('evMode').value='all';
 setTimeout(update);
};
cutSetup();initEvidence();annual();restoreFilters();
new ResizeObserver(()=>{drawTrend();syncToc()}).observe($('plot'));
new ResizeObserver(drawHero).observe($('heroPlot'));
if(location.hash)visit(location.hash);
syncToc();
