'use strict';
(() => {
 const data=window.fundingSummary;
 const fmt=v=>v.toLocaleString('ko-KR');
 const pct=(v,n)=>n ? (100*v/n).toFixed(1)+'%' : '—';
 const scopes={
  basic:'점수 0.10 이상인 상위 세 토픽 중 분야와 세부 토픽 검토를 모두 통과한 쌍이 있는 논문을 선정함. 소속 계열이 확인된 논문을 발행연도와 직전 두 해의 과제에 연결함.',
  rare:'세부 검토를 통과한 쌍의 분야별 희소성 점수가 1 이상인 논문만 융복합 쪽에 남김. 인접·단일 비교군은 기본 조건과 같음.',
  strict:'상위 세 토픽의 점수 하한을 각각 0.20으로 높여 논문을 다시 분류함.',
  field_only:'세부 검토를 적용하기 전의 비교임. 분야 코드가 서로 다른 분야군에 속하면 같은 약물 전달 문제를 다룬 두 토픽도 1차 기준을 통과할 수 있음.',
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
   const value=[r.median,other.median].includes(null)?'10건 미만':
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
 // These descriptions and the annual comparison always use the default cohort.
 const picked=(key,g,kind='융복합')=>data[key].find(r=>r.base===g && r.kind===kind);
 const sum=(key,attr)=>groups.reduce((n,g)=>n+picked(key,g)[attr],0);
 const money=x=>x==null?'—':(x/100000000).toFixed(2)+'억 원';
 const ordered=groups.map(g=>picked('basic',g)).filter(r=>r.n).sort((a,b)=>b.verified/b.n-a.verified/a.n);
 const now=sum('basic','n'), before=sum('field_only','n');
 $('mainResult').textContent='주저자 소속 계열을 확인한 1차 후보 '+fmt(before)+'편 중 '+fmt(now)+'편('+pct(now,before)+')이 세부 토픽 검토를 통과함. 이 중 '+fmt(sum('basic','verified'))+'편에서 등록 과제의 정부연구비를 확인함.';
 table('reviewDiff',['소속 계열','검토 전 논문','검토 후 논문','남은 비율','검토 전 중앙값','검토 후 중앙값'],groups.map(g=>{
  const left=picked('field_only',g),right=picked('basic',g);
  return [g,fmt(left.n)+'편',fmt(right.n)+'편',pct(right.n,left.n),money(left.median),money(right.median)];
 }));
 const registered=sum('basic','reg'),verified=sum('basic','verified');
 $('observed').textContent='세부 검토 후 '+fmt(now)+'편 중 '+fmt(registered)+'편의 성과등록을 확인함. 이 중 '+fmt(verified)+'편은 금액까지 확인했고 '+fmt(registered-verified)+'편은 유효 금액이 연결되지 않음.';
 const rate=r=>r.base+' '+pct(r.verified,r.n)+'('+fmt(r.verified)+'/'+fmt(r.n)+'편)';
 $('coverageNote').textContent='금액 확인율은 '+ordered.map(rate).join(', ')+'임.';
 $('grantNote').textContent='기본 조건의 융복합 연차과제는 중복 제거 후 '+fmt(data.amounts[0])+'건임. '+(data.amounts[1]?'이 중 '+fmt(data.amounts[1])+'건이 두 계열 이상에 걸쳐 있어 계열별 건수를 합산하면 중복됨.':'현재 표본에서는 융복합 후보와 연결된 연차과제가 소속 계열 간에 중복되지 않음.');
 const eng=picked('basic','공학'),unique=picked('exclusive','공학');
 const note=r=>fmt(r.projects)+'건'+(r.median==null?'(10건 미만)':'(중앙값 '+money(r.median)+')');
 $('exclusiveNote').textContent='공학의 융복합 연차과제 '+note(eng)+' 중 다른 계열이나 다른 결합 유형에도 연결된 과제를 모두 제외하면 '+note(unique)+'만 남음.';
 const totalAt=i=>data.allYears.reduce((n,r)=>n+r[i],0);
 const mixed=totalAt(2),omitted=totalAt(9);
 $('classNote').textContent='전 기간 1차 후보 '+fmt(mixed+omitted)+'편 중 '+fmt(omitted)+'편을 세부 검토에서 제외함. 최종 후보는 '+fmt(mixed)+'편(전체 '+fmt(totalAt(1))+'편의 '+(100*mixed/totalAt(1)).toFixed(3)+'%)임. 검토 전후 모두 인접 '+fmt(totalAt(3))+'편, 단일 '+fmt(totalAt(4))+'편, 미정 '+fmt(totalAt(5))+'편임.';
 $('rankNote').textContent='1·2순위 분야가 달랐던 논문 '+fmt(totalAt(7))+'편 중 '+fmt(totalAt(8))+'편이 최종 기준을 충족함. 그 외에 3순위 토픽까지 대조해 '+fmt(mixed-totalAt(8))+'편을 포함함. 최종 후보 중 드문 분야 쌍까지 충족한 논문은 '+fmt(totalAt(6))+'편임.';
 const [cohort,known,unknown,candidates]=data.counts;
 $('baseNote').textContent='2016–2023년 '+fmt(cohort)+'편 중 소속 계열을 추정한 논문은 '+fmt(known)+'편이며, 그중 토픽이 미정인 논문은 '+fmt(unknown)+'편임. 세부 검토를 통과한 전체 '+fmt(candidates)+'편 중 '+fmt(candidates-now)+'편은 소속 계열이 없어 비교에서 빠짐.';
 const years=[...new Set(data.baseYears.map(r=>r[0]))];
 const annual=new Map(groups.map(g=>[g,[0,0]]));
 table('annualDiff',['과제연도',...groups],years.map(y=>[y,...groups.map(g=>{
  const val=k=>data.baseYears.find(r=>r[0]===y&&r[1]===g&&r[2]===k)?.[4];
  const a=val('융복합'),b=val('인접');
  if(a==null||b==null)return '—';
  const stats=annual.get(g);stats[0]+=Number(a>b);stats[1]++;
  return (a>b?'+':a<b?'−':'')+fmt(Math.round(Math.abs(a-b)/10000));
 })]));
 $('annualNote').textContent='비교 가능한 해 중 융복합 쪽 중앙값이 더 높았던 해는 '+[...annual].map(([g,[higher,n]])=>g+' '+(n?n+'개 연도 중 '+higher+'개':'비교 불가')).join(', ')+'임.';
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
  const desc=!row?'같은 분야임. 단일 분야로 처리함.':why==='비인접'?'1차 분야 기준을 통과함. 최종 포함 여부는 세부 토픽을 확인해야 함.':why==='인접 예외'?'두 분야군을 잇는 인접 예외라서 이 쌍은 제외함.':'같은 분야군이므로 이 쌍은 제외함.';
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
