'use strict';
(() => {
 const data=window.fundingSummary;
 const fmt=v=>v.toLocaleString('ko-KR');
 const pct=(v,n)=>(100*v/n).toFixed(1)+'%';
 const scopes={
  basic:'상위 세 토픽 중 점수 0.10 이상인 분야를 대조함. 소속 계열이 확인된 논문을 발행연도 및 직전 두 해의 과제와 연결함.',
  rare:'비인접 쌍 중 희소성 점수가 1 이상인 쌍이 하나라도 있는 논문만 융복합 쪽에 남김. 인접·단일 비교군은 기본 조건과 같음.',
  strict:'상위 세 토픽의 점수 하한을 각각 0.20으로 높여 논문을 다시 분류함.',
  loose:'상위 세 토픽 중 양수인 토픽을 모두 사용함. 매우 약한 주제까지 포함한 결과임.',
  school:'논문 발행연도에 해당 대학의 학과 공시와 연결되거나 같은 대학의 학과명이 일치한 경우만 사용함.',
  topic:'이 조건은 논문의 1순위 분야로 계열을 정함. 소속 학과를 알 수 없는 논문도 포함하므로 대상 논문이 달라짐.',
  late:'2019–2023년 발행 논문과 각 논문의 발행연도 및 직전 두 해의 과제만 사용함.',
  year:'논문을 발행한 해에 수행한 과제의 등록성과만 사용함.',
  exclusive:'두 계열 또는 두 결합 유형 이상에 걸친 연차과제를 모든 집단의 금액 분포에서 제외함. 논문 연결 편수는 제외 전 기준임.'
 };
 function table(id,cols,rows){
  const t=document.createElement('table');
  const tr=t.createTHead().insertRow();
  for(const text of cols){
   const h=document.createElement('th');h.textContent=text;h.scope='col';tr.append(h);
  }
  const body=t.createTBody();
  for(const values of rows){
   const r=body.insertRow();
   values.forEach((v,i)=>{
    const cell=document.createElement(i?'td':'th');
    cell.textContent=v;if(!i)cell.scope='row';r.append(cell);
   });
  }
  $(id).replaceChildren(t);
 }
 const compare=()=>$('plot').querySelector('[aria-pressed=true]')?.textContent || '인접';
 function diff(){
  const k=compare(),rows=data[$('scenario').value];
  const lines=rows.filter(r=>r.kind==='융복합').map(r=>{
   const other=rows.find(x=>x.base===r.base && x.kind===k);
   const delta=r.median-other.median;
   const value=[r.median,other.median].includes(null)?'비공개':
    (delta<0?'−':delta>0?'+':'')+fmt(Math.round(Math.abs(delta)/10000))+'만 원';
   return r.base+' '+value;
  });
  $('contrast').textContent='융복합과 '+k+' 분야의 중앙값 차이　'+lines.join('  ·  ');
 }
 function update(){
  const key=$('scenario').value,rows=data[key],mixed=rows.filter(r=>r.kind==='융복합');
  $('scopeNote').textContent=scopes[key];
  drawFunding($('plot'),rows,compare());
  diff();
  const total=col=>mixed.reduce((n,r)=>n+r[col],0);
  $('sample').textContent=$('scenario').selectedOptions[0].textContent+' 조건에서 융복합 논문 '+fmt(total('n'))+'편 중 '+fmt(total('verified'))+'편('+pct(total('verified'),total('n'))+')의 과제 금액을 확인함.'+(key==='exclusive'?' 논문 수는 중복 연차과제를 제외하기 전 기준임.':'');
  const headers=[key==='topic'?'1순위 계열':'소속 계열','논문 수','성과등록','금액 확인','확인율','연차과제'];
  const cells=r=>[fmt(r.n)+'편',fmt(r.reg)+'편',fmt(r.verified)+'편',pct(r.verified,r.n),fmt(r.projects)+'건'];
  table('counts',headers,mixed.map(r=>[r.base,...cells(r)]));
  table('allCounts',[headers[0],'유형',...headers.slice(1)],rows.map(r=>[r.base,r.kind,...cells(r)]));
 }
 $('scenario').onchange=update;
 $('plot').addEventListener('click',e=>{if(e.target.closest('button'))diff()});
 update();
 const groups=data.basic.filter(r=>r.kind==='융복합').map(r=>r.base);
 const years=[...new Set(data.baseYears.map(r=>r[0]))];
 table('annualDiff',['과제연도',...groups],years.map(y=>[y,...groups.map(g=>{
  const val=k=>data.baseYears.find(r=>r[0]===y&&r[1]===g&&r[2]===k)?.[4];
  const a=val('융복합'),b=val('인접');
  return a==null||b==null?'—':(a>b?'+':a<b?'−':'')+fmt(Math.round(Math.abs(a-b)/10000));
 })]));
 const fields=new Map();
 const item=(id,text)=>{
  const li=document.createElement('li');li.textContent=text;$(id).append(li);
 };
 for(const [a,b,g,h,why] of data.catalog){
  fields.set(a,g);fields.set(b,h);
  if(why==='인접 예외')item('bridges',a+' × '+b);
 }
 for(const area of new Set(fields.values())){
  item('families',area+'　'+[...fields].filter(([_,g])=>g===area).map(([a])=>a).join(', '));
 }
 function check(){
  const a=$('fieldA').value,b=$('fieldB').value;
  const row=data.catalog.find(([x,y])=>(a===x&&b===y)||(a===y&&b===x));
  const why=row?.[4];
  const desc=!row?'같은 분야임. 단일 분야로 처리함.':why==='비인접'?'비인접 쌍으로 융복합 후보에 포함함.':why==='인접 예외'?'두 분야군을 잇는 인접 예외라서 이 쌍은 제외함.':'같은 분야군이므로 이 쌍은 제외함.';
  $('decision').textContent=a+'('+fields.get(a)+') × '+b+'('+fields.get(b)+')　'+desc;
  $('frequency').textContent=row?'2010–2025년 1·2순위 기준으로 관측 '+fmt(row[5])+'편, 기대 '+fmt(Math.round(row[6]))+'편, 희소성 점수 '+row[7].toFixed(2)+'임.':'한 분야에 속한 여러 토픽은 한 번만 셈.';
 }
 for(const name of ['fieldA','fieldB']){
  const select=$(name);
  for(const field of [...fields.keys()].sort((a,b)=>a.localeCompare(b,'ko')))select.add(new Option(field,field));
  select.value=name==='fieldA'?'물리·천문학':'재료과학';
  select.onchange=check;
 }
 check();
 if(location.hash)visit(location.hash);
 syncToc();
})();
