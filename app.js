'use strict';
const D=window.ATLAS, $=id=>document.getElementById(id), fmt=n=>n==null?'—':n.toLocaleString('ko-KR'), pct=(a,b)=>b?(100*a/b).toFixed(1)+'%':'—';
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const field=i=>i<0?'기타 분야':D.fields[i],selected=id=>$(id).selectedOptions[0].text;
const sec={U:'대학',R:'독립 연구소',H:'의료기관',C:'기업',O:'기타·미분류'};

let x,listMode=false,pg=0,chosen,filtered=[],k=0;
const limit=6;
function table(headers,rows,label){
 return '<table aria-label="'+label+'"><thead><tr>'+headers.map(a=>'<th scope="col">'+a+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr><th scope="row">'+r[0]+'</th>'+r.slice(1).map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
const pairHeads=['1순위 분야','2순위 분야','논문 수','후보 내 비중'];
function flow(){
 $('showFlow').setAttribute('aria-pressed',!listMode);$('showList').setAttribute('aria-pressed',listMode);
 const plot=$('plot'),hint=$('hint');plot.scrollTop=0;plot.scrollLeft=0;
 if(!x.m){plot.innerHTML='<p class="empty">해당 조건에서 확인된 융복합 후보가 없음.</p>';hint.textContent='';return}
 const [a,b,n]=x.pairs[0];
 const normal='융복합 후보 기준　서로 다른 분야의 토픽 두 개가 상위에 있고 2순위 점수가 0.10 이상인 경우';
 hint.innerHTML=normal;
 if(listMode){plot.innerHTML=table(pairHeads,x.pairs.map(([a,b,n])=>[field(a),field(b),fmt(n),pct(n,x.m)]),'분야별 결합 전체');return}
 const colors=['#1446a0','#228bd3','#0b859c','#4862b7','#45b8e4','#21677f','#638cce','#49acae','#97abc3'];
 function side(idx){
  const amounts=new Map();
  for(const r of x.pairs)amounts.set(r[idx],(amounts.get(r[idx])||0)+r[2]);
  const sorted=[...amounts].sort((a,b)=>b[1]-a[1]);
  const keep=sorted.slice(0,8);
  if(sorted.length>8)keep.push([-1,sorted.slice(8).reduce((s,d)=>s+d[1],0)]);
  const scale=(350-0)/x.m, gap=13;let y=57;
  return keep.map(([id,v],j)=>{const h=v*scale,z={id,v,h,y,c:colors[j],at:y};y+=h+gap;return z});
 }
 const L=side(0),R=side(1),group=(nodes,id)=>nodes.findIndex(d=>d.id===id)===-1?nodes.length-1:nodes.findIndex(d=>d.id===id);
 const grid=L.map(()=>R.map(()=>0));
 for(const [a,b,n] of x.pairs)grid[group(L,a)][group(R,b)]+=n;
 const canvas=document.createElement('canvas');
 canvas.setAttribute('role','img');canvas.setAttribute('aria-label','1순위와 2순위의 분야 연결. 양쪽에서 각각 상위 8개 분야를 표시함. 전체 수치는 표 보기에서 확인 가능.');canvas.tabIndex=0;plot.replaceChildren(canvas);
 const w=plot.clientWidth,mobile=w<720,tiny=w<440,h=mobile?478:501;
 const dpr=Math.max(1,window.devicePixelRatio||1);canvas.width=w*dpr;canvas.height=h*dpr;canvas.style.height=h+'px';canvas.style.width='100%';
 const ctx=canvas.getContext('2d'),margin=tiny?Math.min(93,w*.278):mobile?128:Math.min(218,w*.25),X=margin,Y=w-margin,links=[];
 const power=mobile?292:350;
 const block=tiny?5:9;
 for(const data of [L,R]){let y=mobile?26:28;for(const z of data){z.y=y;z.h=z.v*power/x.m;z.at=y;y+=z.h+(mobile?19:14)}}
 for(let i=0;i<L.length;i++)for(let j=0;j<R.length;j++){
  const v=grid[i][j];if(!v)continue;
  const l=L[i],r=R[j],a=l.at,b=r.at,h=v*power/x.m;
  const band=new Path2D(),p=X+(Y-X)*.45,q=Y-(Y-X)*.45;
  band.moveTo(X,a);band.bezierCurveTo(p,a,q,b,Y,b);band.lineTo(Y,b+h);band.bezierCurveTo(q,b+h,p,a+h,X,a+h);band.closePath();
  const msg=field(l.id)+' × '+field(r.id)+'　'+fmt(v)+'편 · '+pct(v,x.m);
  links.push({i,j,msg,band,color:l.c,v});l.at+=h;r.at+=h;
 }
 let pinned=-1;
 function mark(idx){
  const item=links[idx];
  ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
  for(const [i,z] of links.entries()){
   ctx.fillStyle=z.color;ctx.globalAlpha=item?(i===idx?.9:.06):document.body.classList.contains('high')?.66:.35;ctx.fill(z.band)
  }
  for(const [j,data] of [L,R].entries()){
   const left=j===0,dx=left?X-block:Y,tx=left?dx-(tiny?6:12):dx+block+(tiny?6:12);
   ctx.textAlign=left?'right':'left';ctx.textBaseline='middle';let last=-20;
   for(const [i,z] of data.entries()){
    const cy=Math.max(last+(mobile?32:27),z.y+z.h/2);last=cy;
    ctx.globalAlpha=!item||item[left?'i':'j']===i?1:.43;
    ctx.fillStyle=z.c;ctx.fillRect(dx,z.y,block,Math.max(z.h,1));
    let label=field(z.id);
    if(tiny)label=label.replace('생화학·분자생물학','생화학 등').replace('약리·독성학','약리학 등').replace('면역·미생물학','면역학 등');
    ctx.fillStyle='#0a1a4a';ctx.font='700 '+(tiny?12:mobile?13:15)+'px "Nanum Gothic",sans-serif';
    if(mobile){ctx.fillText(label,tx,cy-7,margin-block-7);ctx.font='12px Arial';ctx.fillStyle='#4e6078';ctx.fillText(fmt(z.v),tx,cy+9)}
    else{ctx.fillText(label+'   '+fmt(z.v),tx,cy,margin-block-13)}
   }
  }
  ctx.globalAlpha=1;ctx.setTransform(1,0,0,1,0,0);
  hint.innerHTML=item?'<strong>'+item.msg+'</strong>　'+(pinned===idx?'선택 해제 가능':'선택하면 고정'):normal;
 }
 function hit(e){
  const rect=canvas.getBoundingClientRect(),px=e.clientX-rect.left,py=e.clientY-rect.top;
  return links.findLastIndex(z=>ctx.isPointInPath(z.band,px,py));
 }
 canvas.onpointermove=e=>{if(e.pointerType!=='mouse')return;const id=hit(e);canvas.style.cursor=id>=0?'pointer':'default';mark(id<0?pinned:id)};
 canvas.onpointerleave=()=>mark(pinned);
 canvas.onclick=e=>{const i=hit(e);pinned=i===pinned?-1:i;mark(pinned)};
 canvas.onkeydown=e=>{if(['ArrowLeft','ArrowRight','Escape'].includes(e.key)){e.preventDefault();pinned=e.key==='Escape'?-1:(pinned+(e.key==='ArrowLeft'?-1:1)+links.length)%links.length;mark(pinned)}};
 mark(-1);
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
const sectHeaders=['소속 유형','대조 논문','융복합 후보','후보 주저자 ID','융복합 비중','비율'];
const annualHeaders=['연도','원부 논문','영문·국내 주저자','SCIE','SSCI','색인 중복','대조 논문','융복합 후보','후보 비중'];
const annualRows=D.years.map(y=>[y.yr,y.records,y.any_kr,y.scie,y.ssci,y.both_indexes,y.indexed,y.mixed,pct(y.mixed,y.indexed)]);
function annual(){
 $('annualTable').innerHTML=table(annualHeaders,[...annualRows].reverse().map(([y,...values])=>[y+([2011,2012,2013,2017,2018,2020].includes(y)?' <span class="partial">부분</span>':'')].concat(values.map(fmt))),'연도별 논문 및 색인 관측 범위');
 $('coverageNote').textContent='2010년 SCIE는 같은 연도의 JCR 과학 분야 자료로 대조함. 2011~2013년 SCIE 및 2017·2018·2020년 SSCI는 일부 저널만 확인됨. 모든 연도에서 저자·저널 정보가 누락될 수 있음.';
}
function update(){
 k=+$('year').value*100+10*+$('index').value+ +$('role').value;x=D.groups[k];
 if(!x)return;
 const date=+$('year').value?selected('year'):'2010~2025년';
 const edition=['SCIE 또는 SSCI','SCIE','SSCI'][+$('index').value];
 const roleText=['제1저자 또는 교신저자','제1저자','교신저자'][+$('role').value];
 const [u,r]=[x.sectors.U||[0,0],x.sectors.R||[0,0]];
 const main=x.pairs[0], reverse=main&&x.pairs.find(p=>p[0]===main[1]&&p[1]===main[0]);
 $('intro').innerHTML=date+' '+roleText+'가 한국 기관에 소속된 영문 논문 중 '+fmt(x.n)+'편이 발행연도의 '+edition+' 학술지 목록과 일치함. 이 중 <strong>'+fmt(x.m)+'편('+pct(x.m,x.n)+')</strong>을 융복합 후보로 분류함.';
 $('opening').textContent=main?'1순위가 '+field(main[0])+', 2순위가 '+field(main[1])+'인 논문이 '+fmt(main[2])+'편으로 가장 많음. '+(reverse?'두 분야의 순서가 바뀐 '+fmt(reverse[2])+'편을 더하면 '+fmt(main[2]+reverse[2])+'편임.':''):'';
 $('comparison').textContent='대학 소속 주저자가 참여한 융복합 후보는 '+fmt(u[1])+'편, 독립 연구소는 '+fmt(r[1])+'편임. 각 유형의 대조 논문을 분모로 할 때 융복합 후보의 비중은 대학 '+pct(u[1],u[0])+', 연구소 '+pct(r[1],r[0])+'임.';
 const t=x.topics[0];
 $('topicNote').textContent='융복합 후보에서 확인한 국내 주저자의 고유 저자 ID는 '+fmt(x.auth)+'개, 소속 기관 ID는 '+fmt(x.inst)+'개임. '+(t?'1순위 토픽 가운데 가장 많이 관측된 주제는 '+D.topics[t[0]]+'('+fmt(t[2])+'편)임. '+(t[5].length?'주요 소속은 '+t[5].slice(0,3).map(v=>D.orgs[v[0]]+' '+fmt(v[2])+'편').join(', ')+' 순임.':''):'');
 const y0=D.years[0],y1=D.years.at(-1);
 $('timeNote').textContent='전체 기준으로 융복합 후보는 2010년 대조 논문 '+fmt(y0.indexed)+'편 중 '+fmt(y0.mixed)+'편('+pct(y0.mixed,y0.indexed)+'), 2025년 '+fmt(y1.indexed)+'편 중 '+fmt(y1.mixed)+'편('+pct(y1.mixed,y1.indexed)+')임. 연도별 저널과 교신저자 정보의 확보 범위가 달라 이 차이를 실제 증가율로 해석하기 어려움.';
 const yr=+$('year').value,ed=+$('index').value;
 const incomplete=!yr||([2011,2012,2013].includes(yr)&&ed!==2)||([2017,2018,2020].includes(yr)&&ed!==1);
 $('scope').textContent='발행연도별 저널 목록과 ISSN이 일치한 관측치임. '+(incomplete?'선택 기간에 부분 목록이 포함됨. ':'')+'개별 논문의 WoS 등재 여부는 별도 확인이 필요함.';
 $('sensitivity').textContent='현재 조건에서 두 분야를 모두 확인한 논문은 '+fmt(x.el)+'편임. 점수 기준을 0.20 이상으로 높이면 융복합 후보는 '+fmt(x.m20)+'편('+pct(x.m20,x.n)+')임.';
 $('supplement').textContent='현재 조건에서 NTIS로 저널 식별자를 보완한 논문은 '+fmt(x.supp)+'편('+pct(x.supp,x.n)+')임.';
 const rows=Object.entries(sec).filter(([s])=>x.sectors[s]);
 const max=Math.max(...rows.map(([s])=>x.sectors[s][1]/x.sectors[s][0]),.01);
 $('sector').innerHTML=table(sectHeaders,rows.map(([s,label])=>{const [n,m,a]=x.sectors[s];return [label,fmt(n),fmt(m),fmt(a),'<meter aria-label="'+label+' 비중" max="'+max+'" value="'+m/n+'"></meter>',pct(m,n)]}),'소속 유형 간 비교');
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
 csv('분야결합_'+k,[head,[selected('year'),selected('index'),selected('role'),x.n,x.m,pct(x.m,x.n),x.auth,x.inst,x.el,x.m20,x.dual,x.supp],[],sectHeaders.filter((_,i)=>i!==4),...Object.entries(x.sectors).map(([s,[n,m,a]])=>[sec[s],n,m,a,pct(m,n)]),[],pairHeads,...x.pairs.map(([a,b,n])=>[field(a),field(b),n,pct(n,x.m)])]);
};
$('exportTopics').onclick=()=>csv('토픽별기관_'+k,[['기간','색인','주저자','토픽','분야','논문','주저자 ID','기관 수','대학 논문','연구소 논문','의료기관 논문','기업 논문','기타 논문','기관명','유형','기관 논문','기관 주저자 ID'],...filtered.flatMap(([t,f,n,a,h,ls,types={}])=>(ls.length?ls:[[]]).map(([id,s,m,v])=>[selected('year'),selected('index'),selected('role'),D.topics[t],field(f),n,a,h,...Object.keys(sec).map(s=>types[s]||0),D.orgs[id],sec[s],m,v]))]);
$('exportAnnual').onclick=()=>csv('연도별_관측범위_2010_2025',[[...annualHeaders,'영문 논문','국내 제1저자','국내 교신저자','두 조건 동시','저널 ISSN 확인','목록 주의'],...annualRows.map((r,i)=>{const y=D.years[i];return [...r,y.eng,y.first_kr,y.corr_kr,y.both_kr,y.venue,[2011,2012,2013].includes(r[0])?'SCIE 부분':[2017,2018,2020].includes(r[0])?'SSCI 부분':r[0]===2010?'SCIE JCR 대조':'']})]);
$('year').innerHTML='<option value="0">전체 (2010–2025)</option>'+[...D.years].reverse().map(y=>'<option value="'+y.yr+'">'+y.yr+'년</option>').join('');
const init=Number(new URLSearchParams(location.search).get('view'));
if(Number.isInteger(init)&&D.groups[init]){$('year').value=Math.floor(init/100);$('index').value=Math.floor(init%100/10);$('role').value=init%10}
$('filters').onchange=update;$('filters').onreset=()=>setTimeout(update);$('filters').onsubmit=e=>e.preventDefault();
$('q').oninput=$('field').onchange=()=>{pg=0;directory()};
$('showList').onclick=()=>{listMode=true;flow()};$('showFlow').onclick=()=>{listMode=false;flow()};
$('contrastBtn').onclick=()=>{$('contrastBtn').setAttribute('aria-pressed',document.body.classList.toggle('high'));flow()};
$('sizeBtn').onclick=()=>{const big=document.documentElement.classList.toggle('big');$('sizeBtn').setAttribute('aria-pressed',big);$('sizeBtn').textContent=big?'기본 크기':'글자 확대';flow()};
annual();update();
let sw=$('plot').clientWidth;
new ResizeObserver(()=>{const w=$('plot').clientWidth;if(w!==sw&&!listMode){sw=w;flow()}}).observe($('plot'));
