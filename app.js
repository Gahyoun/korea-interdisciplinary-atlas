'use strict';
const D=window.ATLAS, $=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('ko-KR'), pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const field=i=>i<0?'기타 분야':D.fields[i],selected=id=>$(id).selectedOptions[0].text;
const sec={U:'대학',R:'독립 연구소',H:'의료기관',C:'기업',O:'기타·미분류'};

let x,pg=0,chosen,filtered=[],k=0;
const limit=6;
function table(headers,rows,label){
 return '<table aria-label="'+label+'"><thead><tr>'+headers.map(a=>'<th scope="col">'+a+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr><th scope="row">'+r[0]+'</th>'+r.slice(1).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
const pairHeads=['1순위 분야','2순위 분야','논문 수','후보 내 비중'];
// All editorial statements are computed from the current aggregation.
const share=(m,n)=>(100*m/n).toFixed(2)+'%';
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
const delta=d=>Math.abs(d)<.01?'두 유형의 비중 차이는 0.01%p 미만임.':
 (d>0?'독립 연구소의':'대학의')+' 비중이 <strong>'+Math.abs(d).toFixed(2)+'%p</strong> 높음.';
const rowCols=['연도','대학 분석 대상','대학 후보','대학 비중','독립 연구소 분석 대상','독립 연구소 후보','독립 연구소 비중','연구소 − 대학 (%p)'];
const gapText=d=>Math.abs(d)<.01?'절댓값 0.01 미만':(d>0?'+':'')+d.toFixed(2);
function compare(){
 const {u,r,gap}=measures(x);
 const series=historyRows();
 const lead=($('omit').checked?'두 유형에 겹치는 논문을 양쪽에서 제외하면 ':'')+'융복합 후보는 대학 <strong>'+fmt(u.m)+'편</strong>, 독립 연구소 <strong>'+fmt(r.m)+'편</strong>임. 대학이 연구소의 '+(u.m/r.m).toFixed(1)+'배임.';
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

 $('definition').innerHTML='<li>'+date+' 발행 영문 논문 중 '+who+'의 국내 소속이 확인되고, 해당 연도 '+edition+' 저널 목록과 일치한 <strong>'+fmt(x.n)+'편</strong>을 분석함.<ul><li>OpenAlex의 상위 두 토픽이 서로 다른 분야에 속하고 2순위 점수가 0.10 이상인 <strong>'+fmt(x.m)+'편('+pct(x.m,x.n)+')</strong>을 융복합 후보로 분류함.</li><li>저널 단위로 대조한 결과임. 연도에 따라 일부 목록만 확보됨. <a href="#annual">관측 범위 확인</a></li></ul></li>';
 compare();
 const {u,r,gap}=measures(x);
 $('summary').innerHTML='<li>전체 '+fmt(x.n)+'편 중 융복합 후보는 <b>'+fmt(x.m)+'편('+pct(x.m,x.n)+')</b>임.<ul><li>후보 편수는 대학이 독립 연구소의 <b>'+(u.m/r.m).toFixed(1)+'배</b>임.</li><li>'+(Math.abs(gap)<.01?'두 유형의 후보 비중 차이는 0.01%p 미만임.':'후보 비중은 '+(gap>0?'독립 연구소':'대학')+'에서 <b>'+Math.abs(gap).toFixed(2)+'%p</b> 높음.')+'</li></ul></li>';
 $('meaning').textContent=(Math.abs(gap)<.01?'두 유형의 비중 차이가 0.01%p 미만임.':(gap>0?'양수이므로 독립 연구소':'음수이므로 대학')+'에서 후보 비중이 더 높음.')+' 반올림 전 비율로 차이를 구하므로 표시된 두 비율을 뺀 값과 끝자리가 다를 수 있음.';
 const pair=topPairs()[0];
 renderMath(x,pair);
 $('pairMeaning').textContent='‘'+pair.left+' × '+pair.right+'’의 경우 두 분야가 각각 1순위인 논문이 '+fmt(pair.ab)+'편과 '+fmt(pair.ba)+'편임. 이 비중은 융복합 후보 안에서의 구성비이므로 각 분야 전체 논문의 융복합 비율과 구별함.';
 const t=x.topics[0],top=t?D.topics[t[0]]:'';
 $('topicNote').textContent='융복합 후보 '+fmt(x.m)+'편에서 국내 소속 주저자 ID '+fmt(x.auth)+'개, 기관 ID '+fmt(x.inst)+'개를 확인함.';
 $('case').textContent=t?'‘'+top+'’을 1순위 토픽으로 분류한 후보는 '+fmt(t[2])+'편임. 이 중 대학 소속은 '+fmt(t[6].U||0)+'편, 독립 연구소 소속은 '+fmt(t[6].R||0)+'편임. 두 소속이 함께 확인되면 양쪽에 집계함.':'선택 조건에서 5편 이상 관측된 토픽이 없음.';
 const y0=D.years[0],y1=D.years.at(-1);
 $('timeNote').textContent='두 색인과 두 주저자 조건을 통합하면 2010년 분석 대상 '+fmt(y0.indexed)+'편 중 '+fmt(y0.mixed)+'편('+pct(y0.mixed,y0.indexed)+'), 2025년 '+fmt(y1.indexed)+'편 중 '+fmt(y1.mixed)+'편('+pct(y1.mixed,y1.indexed)+')이 후보임. 관측 범위가 달라 실제 연구 활동의 증가율로 해석하기 어려움.';
}

// Field combinations are ranked after merging both topic orders.
function topPairs(){
 const combined=new Map();
 for(const [a,b,n] of x.pairs){
  const key=[a,b].sort((s,t)=>s-t).join('-');
  if(!combined.has(key))combined.set(key,{left:field(a),right:field(b),ab:n,ba:0,total:n});
  else {const c=combined.get(key);c.ba+=n;c.total+=n}
 }
 return [...combined.values()].sort((a,b)=>b.total-a.total);
}
function flow(){
 const pairs=topPairs(), r=pairs[0];
 const header=['분야 A × 분야 B','A가 1순위','B가 1순위','합계','후보 내 비중'];
 const rows=pairs.map(t=>[esc(t.left)+' × '+esc(t.right),fmt(t.ab),fmt(t.ba),fmt(t.total),pct(t.total,x.m)]);
 $('allPairs').innerHTML=table(header,rows,'전체 분야 조합과 토픽 순위별 편수');
 $('pairNote').textContent=r?'토픽의 순서가 바뀌어도 분야가 같으면 한 조합으로 묶음. 예를 들어 ‘'+r.left+' × '+r.right+'’ 조합은 전체 후보 '+fmt(x.m)+'편 중 '+fmt(r.total)+'편('+pct(r.total,x.m)+')임.':'관측된 조합이 없음.';
 const split=$('pairMetric').value==='rank';
 const width=$('ranked').clientWidth;
 $('ranked').replaceChildren(Figures.combinations(pairs.slice(0,5),x.m,width,split));
 $('pairCaption').textContent=(split?'진한 색은 왼쪽 분야(A), 연한 색은 오른쪽 분야(B)가 1순위 토픽인 논문 수임.':'막대 길이는 후보 논문 수에 비례함.')+' 비중은 선택한 전체 후보 중 각 조합이 차지하는 비율임.';
}
// The opening figure repeats one panel of figure 1 at a glance.
function drawHero(){
 const width=$('heroPlot').clientWidth;
 if(width)$('heroPlot').replaceChildren(Figures.timeline(historyRows(),width,$('heroMetric').value).svg);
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
  const diff=mode==='count'?'대학이 '+fmt(d.u.m-d.r.m)+'편 많음':Math.abs(d.gap)<.01?'차이 0.01%p 미만':(d.gap>0?'연구소가 ':'대학이 ')+Math.abs(d.gap).toFixed(2)+'%p 높음';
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
 const result=mode==='count'?'매년 대학에서 후보 편수가 더 많음. ':(higher===16?'매년':'16개 연도 중 '+higher+'개 연도에서')+' 독립 연구소의 후보 비중이 더 높음. ';
 $('trendName').textContent='그림 1. 연도별 융복합 후보 '+(mode==='count'?'편수':mode==='share'?'비중':'편수와 비중')+'(2010–2025년).';
 $('trendNote').textContent=result+qualifier+'두 소속이 함께 확인된 논문은 '+compareName()+'함.';
}
$('fig1').onclick=()=>{
 const meta='2010–2025년   ·   국내 소속 '+selected('role')+'   ·   '+selected('index')+'   ·   중복 소속 '+compareName();
 const el=Figures.timeline(historyRows(),870,'both',meta).svg;
 saveFile('그림1_기관별_편수와_비중.svg','image/svg+xml',new XMLSerializer().serializeToString(el));
};
$('fig2').onclick=()=>{
 const el=Figures.combinations(topPairs().slice(0,5),x.m,870,true,scope());
 saveFile('그림2_분야조합.svg','image/svg+xml',new XMLSerializer().serializeToString(el));
};

function detail(){
 const el=$('detail');
 if(!chosen){el.innerHTML='<p class="empty">표시할 토픽이 없음. 검색어나 필터 조정 필요.</p>';return}
 const [t,f,n,a,h,ranks,byType={}]=chosen;
 el.innerHTML='<small>'+field(f)+'</small><h3>'+esc(D.topics[t])+'</h3><p>논문 '+fmt(n)+'편　·　주저자 ID '+fmt(a)+'개　·　기관 '+fmt(h)+'곳</p><p class="dist">'+Object.keys(sec).filter(z=>byType[z]).map(z=>sec[z]+' '+fmt(byType[z])+'편').join(' · ')+'</p><h4>주저자 소속 상위 기관</h4>'+(ranks.length?ranks.map(([id,s,v,au],i)=>'<div class="rank"><b>'+(i+1)+'</b>'+esc(D.orgs[id])+'<span><strong>'+fmt(v)+'편</strong> · ID '+fmt(au)+'개</span></div><meter aria-label="'+esc(D.orgs[id])+' 논문 수" min="0" max="'+ranks[0][2]+'" value="'+v+'"></meter>').join(''):'<p>이 토픽에서 5편 이상 관측된 단일 기관이 없음.</p>');
}
function directory(){
 const word=$('q').value.toLowerCase().trim(),term=({'양자':'quantum','양자컴퓨팅':'quantum computing','양자 컴퓨팅':'quantum computing','양자계산':'quantum computing','과학계량학':'scientometrics','계량서지학':'bibliometrics','과학학':'scientometrics','scisci':'scientometrics','의료':'medical','유전체':'genom','인공지능':'artificial intelligence','반도체':'semiconductor','에너지':'energy'})[word]||word,f=$('field').value;
 filtered=x.topics.filter(([t,i])=>(f==='all'||i===+f)&&[D.topics[t],field(i),D.en[i]].some(v=>v.toLowerCase().includes(term)));
 let chunk=filtered.slice(pg*limit,(pg+1)*limit);if(!chunk.includes(chosen))chosen=chunk[0];
 $('entries').innerHTML=chunk.map((r,i)=>'<button data-i="'+i+'" aria-pressed="'+(chosen===r)+'"><span>'+esc(D.topics[r[0]])+'</span><strong>'+fmt(r[2])+'</strong></button>').join('')||'<div class="empty">조건에 맞는 토픽이 없음.</div>';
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
 $('sensitivity').textContent='현재 조건에서 상위 두 토픽이 모두 확인된 논문은 '+fmt(x.el)+'편임. 2순위 점수 기준을 0.20 이상으로 높이면 융복합 후보는 '+fmt(x.m20)+'편('+pct(x.m20,x.n)+')임.';
 $('supplement').textContent='현재 조건에서 NTIS로 저널 식별자를 보완한 논문은 '+fmt(x.supp)+'편('+pct(x.supp,x.n)+')임.';
 const rows=Object.entries(sec).filter(([s])=>x.sectors[s]);

 $('sector').innerHTML=table(sectHeaders,rows.map(([s,label])=>{const [n,m,a]=x.sectors[s];return [label,fmt(n),fmt(m),fmt(a),pct(m,n)]}),'소속 유형 간 비교');
 const fs=[...new Set(x.topics.map(r=>r[1]))].sort((a,b)=>field(a).localeCompare(field(b),'ko'));
 $('field').innerHTML='<option value="all">전체 분야</option>'+fs.map(i=>'<option value="'+i+'">'+field(i)+'</option>').join('');
 $('q').value='';pg=0;chosen=null;flow();directory();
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
 const list=id=>[...$(id).children].map(li=>'- '+li.textContent).join('\n');
 const equation=key=>'$$\n'+document.querySelector('[data-formula="'+key+'"]').dataset.tex+'\n$$\n';
 const link=new URL('https://gahyoun.github.io/korea-interdisciplinary-atlas/');
 link.search=location.search;
 const notes=[
  '# 대학과 연구소의 융복합 연구','',scope(),'',
  '## 기관별 비교','',list('intro'),'',
  mdTable('focusTable'),'', $('comparison').textContent,'',
  '## 수식과 해석','',
  '논문 i의 상위 두 토픽이 속한 분야를 순서대로 Fᵢ₁, Fᵢ₂로 두고 2순위 토픽 점수를 sᵢ₂로 둠. 판정 정보가 빠지면 Dᵢ를 0으로 처리함.','',
  equation('flag'),'N은 전체 분석 대상 논문 수, M은 융복합 후보 수임.','',equation('pool'),$('sensitivity').textContent,'',
  'P는 해당 소속의 논문 집합, U는 대학, R은 독립 연구소임.','',equation('basis'),
  '대학의 후보 수를 독립 연구소의 후보 수로 나눈 배율임.','',equation('multiple'),
  '각 소속의 비중과 독립 연구소에서 대학을 뺀 차이(%p)임.','',
  equation('university'),equation('institute'),equation('difference'),
  $('meaning').textContent,'',
  '두 소속이 겹치는 논문 집합 C를 각 유형에서 제외한 비중임.','',equation('exclusive'),
  '- '+$('rates').textContent,'- '+$('overlap').textContent,'- '+$('limits').textContent,'',
  '## 분야 결합과 주저자 소속','','- '+$('pairNote').textContent,
  '',equation('pairs'),$('pairMeaning').textContent,'',
  '- '+$('topicNote').textContent,'- '+$('case').textContent,'',
  '## 연도별 기관 비교','','2010–2025년 전 기간에 선택한 저널 색인과 저자 조건을 적용함. 대학·연구소 모두에 해당하는 논문은 '+compareName()+'함.','',
  mdTable('trendTable'),'',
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
 const head=['발행 연도','색인','저자','분석 대상 논문','융복합 후보','비중','후보 주저자 ID','후보 소속 기관','두 토픽 관측','0.20 기준 후보','두 색인 일치','NTIS 보완'];
 csv('분야결합_'+k,[head,[selected('year'),selected('index'),selected('role'),x.n,x.m,pct(x.m,x.n),x.auth,x.inst,x.el,x.m20,x.dual,x.supp],[],sectHeaders,...Object.entries(x.sectors).map(([s,[n,m,a]])=>[sec[s],n,m,a,pct(m,n)]),[],pairHeads,...x.pairs.map(([a,b,n])=>[field(a),field(b),n,pct(n,x.m)])]);
};
$('exportTopics').onclick=()=>csv('토픽별기관_'+k,[['기간','색인','주저자','토픽','분야','논문','주저자 ID','기관 수','대학 논문','연구소 논문','의료기관 논문','기업 논문','기타 논문','기관명','유형','기관 논문','기관 주저자 ID'],...filtered.flatMap(([t,f,n,a,h,ls,types={}])=>(ls.length?ls:[[]]).map(([id,s,m,v])=>[selected('year'),selected('index'),selected('role'),D.topics[t],field(f),n,a,h,...Object.keys(sec).map(s=>types[s]||0),D.orgs[id],sec[s],m,v]))]);
$('exportAnnual').onclick=()=>csv('연도별_관측범위_2010_2025',[[...annualHeaders,'영문 논문','국내 제1저자','국내 교신저자','두 조건 동시','저널 ISSN 확인','목록 주의'],...annualRows.map((r,i)=>{const y=D.years[i];return [...r,y.eng,y.first_kr,y.corr_kr,y.both_kr,y.venue,[2011,2012,2013].includes(r[0])?'SCIE 부분':[2017,2018,2020].includes(r[0])?'SSCI 부분':r[0]===2010?'SCIE JCR 대조':'']})]);
$('year').innerHTML='<option value="0">전체 (2010–2025)</option>'+[...D.years].reverse().map(y=>'<option value="'+y.yr+'">'+y.yr+'년</option>').join('');

$('filters').onchange=update;$('filters').onsubmit=e=>e.preventDefault();
$('q').oninput=$('field').onchange=()=>{pg=0;directory()};
$('contrastBtn').onclick=()=>{$('contrastBtn').setAttribute('aria-pressed',document.body.classList.toggle('high'));drawTrend()};
$('sizeBtn').onclick=()=>{const big=document.documentElement.classList.toggle('big');$('sizeBtn').setAttribute('aria-pressed',big);$('sizeBtn').textContent=big?'기본 크기':'글자 확대';drawTrend()};
// Reading outline. Navigation survives both local file viewing and Pages subpaths.
const links=[...$('toc').querySelectorAll('a')];
const small=matchMedia('(max-width:1020px)');
function menu(open,restore=false){
 document.body.classList.toggle('rail-open',open);
 $('menu').setAttribute('aria-expanded',open);
 $('rail').inert=!open;
 $('shade').hidden=!(small.matches&&open);
 for(const el of document.querySelectorAll('#main,#top,.foot'))el.inert=small.matches&&open;
 if(restore)$('menu').focus({preventScroll:true});
 if(open&&small.matches)$('closeMenu').focus({preventScroll:true});
}
const drawer=()=>document.body.classList.contains('rail-open');
$('menu').onclick=()=>menu(!drawer());
$('closeMenu').onclick=$('shade').onclick=()=>menu(false,true);
small.onchange=()=>menu(!small.matches);
menu(!small.matches);
document.body.classList.add('ready');
function syncToc(){
 const pinned=window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-3;
 let active=links.findLast(a=>document.querySelector(a.hash).getBoundingClientRect().top<=100)||links[0];
 if(pinned)active=links.find(a=>a.hash===location.hash&&document.querySelector(a.hash).getBoundingClientRect().top>=56)||links.at(-1);
 links.forEach(a=>{if(a===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
 $('where').textContent=active.querySelector('span').textContent;
}
function visit(hash){
 const target=document.getElementById(hash.slice(1));
 if(!target||!['overview','orgs','flows','topics','annual','method','appendix','controls','downloads','main','top','browse','candidateRule','overlapOptions','pairDetails','annualDetails'].includes(target.id))return;
 if(target.tagName==='DETAILS')target.open=true;
 if(small.matches&&drawer())menu(false);
 if(hash==='#top'){window.scrollTo(0,0);syncToc();return}
 target.setAttribute('tabindex','-1');
 target.focus({preventScroll:true});
 target.scrollIntoView({block:'start'});
 syncToc();
}
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
 if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 e.preventDefault();
 if(location.hash!==a.hash)history.pushState(null,'',a.hash);
 visit(a.hash);
}));
window.addEventListener('hashchange',()=>visit(location.hash));
window.addEventListener('scroll',syncToc,{passive:true});
function filterLinks(){
 const term=$('find').value.trim().replaceAll(' ','');
 links.forEach(a=>a.hidden=!a.textContent.replaceAll(' ','').includes(term));
 $('toc').querySelectorAll('div').forEach(g=>g.hidden=!g.querySelector('a:not([hidden])'));
 $('noHits').hidden=links.some(a=>!a.hidden);
}
$('find').oninput=filterLinks;
document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]'))return;
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){
  e.preventDefault();menu(true);$('find').focus();$('find').select()
 }
 if(e.key==='Escape'){
  if(e.target===$('find')&&$('find').value){e.preventDefault();$('find').value='';filterLinks()}
  else if(drawer()&&small.matches)menu(false,true);
 }
 if(e.target===$('find')&&e.key==='Enter'){
  const match=links.find(a=>!a.hidden);
  if(match){$('find').value='';filterLinks();match.click()}
 }
});
function params(){
 const url=new URL(location.href);
 for(const [name,val] of [['view',k],['omit',$('omit').checked?'1':''],['metric',$('metric').value==='both'?'':$('metric').value],['pairs',$('pairMetric').value==='total'?'total':'']]){
  if(val)url.searchParams.set(name,val);else url.searchParams.delete(name)
 }
 history.replaceState(null,'',url);
}
function restoreFilters(){
 const saved=new URLSearchParams(location.search),code=Number(saved.get('view'));
 const init=Number.isInteger(code)&&D.groups[code]?code:0;
 $('year').value=Math.floor(init/100);$('index').value=Math.floor(init%100/10);$('role').value=init%10;
 $('omit').checked=saved.get('omit')==='1';
 $('metric').value=['count','share'].includes(saved.get('metric'))?saved.get('metric'):'both';
 $('pairMetric').value=saved.get('pairs')==='total'?'total':'rank';
 update();
}
window.addEventListener('popstate',restoreFilters);
$('omit').onchange=()=>{reading();params()};
$('metric').onchange=()=>{drawTrend();params()};
$('heroMetric').onchange=drawHero;
$('pairMetric').onchange=()=>{flow();params()};
$('apply').onclick=()=>document.querySelector('a[href="#orgs"]').click();
$('filters').onreset=()=>{
 $('omit').checked=false;$('metric').value='both';$('pairMetric').value='rank';
 setTimeout(update);
};
annual();restoreFilters();
new ResizeObserver(()=>{drawTrend();syncToc()}).observe($('plot'));
new ResizeObserver(flow).observe($('ranked'));
new ResizeObserver(drawHero).observe($('heroPlot'));
if(location.hash)visit(location.hash);
syncToc();
