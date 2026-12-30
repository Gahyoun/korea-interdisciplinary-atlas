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
function flow(){
 const combined=new Map();
 for(const [f,t,n] of x.pairs){
  const key=[f,t].sort((a,b)=>a-b).join('-');
  if(!combined.has(key))combined.set(key,{f,t,ab:n,ba:0,total:n});
  else {const c=combined.get(key);c.ba=n;c.total+=n}
 }
 const pairs=[...combined.values()].sort((a,b)=>b.total-a.total);
 const rows=pairs.map(r=>[field(r.f)+' · '+field(r.t),fmt(r.ab),fmt(r.ba),fmt(r.total),pct(r.total,x.m)]);
 const header=['분야 A · 분야 B','A가 1순위','B가 1순위','합계','후보 내 비중'];
 const r=pairs[0];
 $('pairNote').textContent=r?'두 토픽의 순위가 뒤바뀌어도 분야가 같으면 한 조합으로 묶음. 가장 흔한 조합은 ‘'+field(r.f)+' · '+field(r.t)+'’임. 전체 융복합 후보 중 '+fmt(r.total)+'편('+pct(r.total,x.m)+')이 이 조합에 해당함.':'해당 조건에서 분류된 분야 쌍이 없음.';
 $('ranked').innerHTML=table(header,rows.slice(0,5),'논문 수가 많은 상위 다섯 분야 쌍');
 $('allPairs').innerHTML=table(header,rows,'모든 분야 쌍');
}
function reading(){
 const date=+$('year').value?selected('year'):'2010~2025년';
 const ed=+$('index').value,role=+$('role').value;
 const edition=['SCIE 또는 SSCI','SCIE','SSCI'][ed],who=['제1저자 또는 교신저자','제1저자','교신저자'][role];
 const [u,r]=[x.sectors.U||[0,0],x.sectors.R||[0,0]];
 const diff=u[0]&&r[0]?r[1]/r[0]-u[1]/u[0]:0;
 const shared=x.overlap[1];
 $('intro').innerHTML='대학과 연구소는 발표하는 논문의 전체 규모가 다름. 따라서 <strong>융복합 논문이 어디에서 더 많이 나오는지</strong>와 <strong>각 기관의 논문 중 융복합 연구가 얼마나 큰 비중을 차지하는지</strong>를 구분해 살펴봄.';
 $('definition').textContent=date+'에 발표된 영문 논문 가운데 '+who+'가 한국 기관 소속이고 발행연도의 '+edition+' 목록에 저널이 있는 '+fmt(x.n)+'편을 분석함. OpenAlex가 각 논문에 부여한 상위 두 토픽의 분야가 다르고 2순위 점수가 0.10 이상인 '+fmt(x.m)+'편('+pct(x.m,x.n)+')을 융복합 후보로 분류함.';
 $('comparison').innerHTML='대학 소속 주저자가 참여한 융복합 후보는 <strong>'+fmt(u[1])+'편</strong>, 독립 연구소는 <strong>'+fmt(r[1])+'편</strong>임. '+(u[1]>r[1]&&r[1]?'대학에서 관측된 편수가 연구소의 '+(u[1]/r[1]).toFixed(1)+'배임.':'');
 $('rates').innerHTML='각 유형의 전체 논문을 분모로 두면 대학은 '+fmt(u[0])+'편 중 <strong>'+pct(u[1],u[0])+'</strong>, 연구소는 '+fmt(r[0])+'편 중 <strong>'+pct(r[1],r[0])+'</strong>임. '+(Math.abs(diff)>.0005?(diff>0?'연구소':'대학')+'에서 융복합 후보의 비중이 '+Math.abs(diff*100).toFixed(1)+'%p 높음.':'두 유형의 비중 차이는 0.1%p 미만임.');
 $('overlap').textContent='대학과 연구소 소속이 함께 확인된 융복합 후보 '+fmt(shared)+'편은 양쪽에 한 번씩 포함됨. '+(r[1]?'연구소의 융복합 후보 중 '+pct(shared,r[1])+'가 여기에 해당함. ':'')+'한 사람이 두 소속을 기재한 경우와 두 기관의 연구자가 각각 주저자로 참여한 경우를 모두 포함하므로 기관 간 공동연구율과 구별해야 함.';
 $('limits').textContent='기관별 전공 구성과 연구팀 규모에 따라 서로 다른 분야가 함께 나타날 가능성도 달라짐. 위 비중은 두 집단에서 관측된 차이이며 기관 유형 자체의 효과로 해석할 수 없음.';
 const t=x.topics[0],top=t?D.topics[t[0]]:'';
 $('topicNote').textContent='융복합 후보 '+fmt(x.m)+'편에서 한국 소속 주저자 ID '+fmt(x.auth)+'개와 기관 ID '+fmt(x.inst)+'개를 확인함. 기관별로 같은 논문에 주저자가 여러 명이면 논문은 한 번만 세고, 저자는 식별자별로 따로 셈.';
 $('case').textContent=t?'예를 들어 1순위 토픽이 ‘'+top+'’인 융복합 후보는 '+fmt(t[2])+'편임. '+(t[6].U?'이 가운데 대학 소속 주저자가 참여한 논문은 '+fmt(t[6].U)+'편, 독립 연구소 소속 주저자가 참여한 논문은 '+fmt(t[6].R||0)+'편임. ':'')+'해당 토픽의 전체 논문 수와 구별할 필요가 있음.':'현재 조건에서는 5편 이상인 토픽이 없음.';
 const y0=D.years[0],y1=D.years.at(-1);
 $('timeNote').textContent='두 색인과 두 주저자 조건을 통합한 전체 자료에서 융복합 후보는 2010년 '+fmt(y0.indexed)+'편 중 '+fmt(y0.mixed)+'편('+pct(y0.mixed,y0.indexed)+'), 2025년 '+fmt(y1.indexed)+'편 중 '+fmt(y1.mixed)+'편('+pct(y1.mixed,y1.indexed)+')임. 연도별 저널 목록과 교신 정보의 확보 범위가 달라 이 차이를 실제 증가율로 해석하기 어려움.';
}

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
  if(window.innerWidth<801)$('detail').scrollIntoView({block:'nearest'});
 });
 const pages=Math.ceil(filtered.length/limit);
 $('pager').innerHTML='<span>총 '+fmt(filtered.length)+'개</span><button aria-label="이전 페이지" '+(!pg?'disabled':'')+'>←</button><strong>'+(pages?pg+1:0)+' / '+pages+'</strong><button aria-label="다음 페이지" '+(pg+1>=pages?'disabled':'')+'>→</button>';
 const bs=$('pager').querySelectorAll('button');
 bs.forEach((b,i)=>b.onclick=()=>{pg+=i?1:-1;directory();$('pager').querySelectorAll('button')[i].focus()});
 $('exportTopics').disabled=!filtered.length;detail()
}
const sectHeaders=['소속 유형','대조 논문','융복합 후보','후보 주저자 ID','융복합 비중'];
const annualHeaders=['연도','원부 논문','영문·국내 주저자','SCIE','SSCI','색인 중복','대조 논문','융복합 후보','후보 비중'];
const annualRows=D.years.map(y=>[y.yr,y.records,y.any_kr,y.scie,y.ssci,y.both_indexes,y.indexed,y.mixed,pct(y.mixed,y.indexed)]);
function annual(){
 $('annualTable').innerHTML=table(annualHeaders,[...annualRows].reverse().map(([y,...values])=>[y+([2011,2012,2013,2017,2018,2020].includes(y)?' <span class="partial">부분</span>':'')].concat(values.map(fmt))),'연도별 논문 및 색인 관측 범위');
 $('coverageNote').textContent='2010년 SCIE는 같은 연도의 JCR 과학 분야 자료로 대조함. 2011~2013년 SCIE 및 2017·2018·2020년 SSCI는 일부 저널만 확인됨. 모든 연도에서 저자·저널 정보가 누락될 수 있음.';
}
function update(){
 k=+$('year').value*100+10*+$('index').value+ +$('role').value;x=D.groups[k];
 if(!x)return;
 reading();
 const yr=+$('year').value,ed=+$('index').value;
 const incomplete=!yr||([2011,2012,2013].includes(yr)&&ed!==2)||([2017,2018,2020].includes(yr)&&ed!==1);
 $('scope').textContent='발행연도별 저널 목록과 ISSN이 일치한 관측치임. '+(incomplete?'선택 기간에 부분 목록이 포함됨. ':'')+'개별 논문의 WoS 등재 여부는 별도 확인이 필요함.';
 $('sensitivity').textContent='현재 조건에서 두 분야를 모두 확인한 논문은 '+fmt(x.el)+'편임. 점수 기준을 0.20 이상으로 높이면 융복합 후보는 '+fmt(x.m20)+'편('+pct(x.m20,x.n)+')임.';
 $('supplement').textContent='현재 조건에서 NTIS로 저널 식별자를 보완한 논문은 '+fmt(x.supp)+'편('+pct(x.supp,x.n)+')임.';
 const rows=Object.entries(sec).filter(([s])=>x.sectors[s]);

 $('sector').innerHTML=table(sectHeaders,rows.map(([s,label])=>{const [n,m,a]=x.sectors[s];return [label,fmt(n),fmt(m),fmt(a),pct(m,n)]}),'소속 유형 간 비교');
 const fs=[...new Set(x.topics.map(r=>r[1]))].sort((a,b)=>field(a).localeCompare(field(b),'ko'));
 $('field').innerHTML='<option value="all">전체 분야</option>'+fs.map(i=>'<option value="'+i+'">'+field(i)+'</option>').join('');
 $('q').value='';pg=0;chosen=null;flow();directory();
 const url=new URL(location.href);url.searchParams.set('view',k);history.replaceState(null,'',url);
}
function csv(name,rows){
 const body=rows.map(r=>r.map(v=>'"'+String(v??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"').join(',')).join('\r\n');
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\uFEFF'+body],{type:'text/csv;charset=utf-8;'}));a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1500);
}
$('export').onclick=()=>{
 const head=['발행 연도','색인','저자','대조 논문','융복합 후보','비중','후보 주저자 ID','후보 소속 기관','두 토픽 관측','0.20 기준 후보','두 색인 일치','NTIS 보완'];
 csv('분야결합_'+k,[head,[selected('year'),selected('index'),selected('role'),x.n,x.m,pct(x.m,x.n),x.auth,x.inst,x.el,x.m20,x.dual,x.supp],[],sectHeaders,...Object.entries(x.sectors).map(([s,[n,m,a]])=>[sec[s],n,m,a,pct(m,n)]),[],pairHeads,...x.pairs.map(([a,b,n])=>[field(a),field(b),n,pct(n,x.m)])]);
};
$('exportTopics').onclick=()=>csv('토픽별기관_'+k,[['기간','색인','주저자','토픽','분야','논문','주저자 ID','기관 수','대학 논문','연구소 논문','의료기관 논문','기업 논문','기타 논문','기관명','유형','기관 논문','기관 주저자 ID'],...filtered.flatMap(([t,f,n,a,h,ls,types={}])=>(ls.length?ls:[[]]).map(([id,s,m,v])=>[selected('year'),selected('index'),selected('role'),D.topics[t],field(f),n,a,h,...Object.keys(sec).map(s=>types[s]||0),D.orgs[id],sec[s],m,v]))]);
$('exportAnnual').onclick=()=>csv('연도별_관측범위_2010_2025',[[...annualHeaders,'영문 논문','국내 제1저자','국내 교신저자','두 조건 동시','저널 ISSN 확인','목록 주의'],...annualRows.map((r,i)=>{const y=D.years[i];return [...r,y.eng,y.first_kr,y.corr_kr,y.both_kr,y.venue,[2011,2012,2013].includes(r[0])?'SCIE 부분':[2017,2018,2020].includes(r[0])?'SSCI 부분':r[0]===2010?'SCIE JCR 대조':'']})]);
$('year').innerHTML='<option value="0">전체 (2010–2025)</option>'+[...D.years].reverse().map(y=>'<option value="'+y.yr+'">'+y.yr+'년</option>').join('');
const init=Number(new URLSearchParams(location.search).get('view'));
if(Number.isInteger(init)&&D.groups[init]){$('year').value=Math.floor(init/100);$('index').value=Math.floor(init%100/10);$('role').value=init%10}
$('filters').onchange=update;$('filters').onreset=()=>setTimeout(update);$('filters').onsubmit=e=>e.preventDefault();
$('q').oninput=$('field').onchange=()=>{pg=0;directory()};
$('contrastBtn').onclick=()=>{$('contrastBtn').setAttribute('aria-pressed',document.body.classList.toggle('high'));flow()};
$('sizeBtn').onclick=()=>{const big=document.documentElement.classList.toggle('big');$('sizeBtn').setAttribute('aria-pressed',big);$('sizeBtn').textContent=big?'기본 크기':'글자 확대';flow()};
annual();update();
