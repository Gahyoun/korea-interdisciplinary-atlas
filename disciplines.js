'use strict';
// 그림 3과 분과 표는 같은 누적 조건을 사용함. 조건을 바꿔도 원래의 결합 비중은 고정함.
(()=>{
 const chapter=$('disciplines'),views=window.disciplineSensitivity;
 let rows=JSON.parse($('disciplineData').textContent);
 const box=$('disciplinePlot'),pick=$('disciplineGroup');
 const ink='#18233b',soft='#59657b',rule='#e5e8ef',blue='#4361ee',pale='#b9c6fb',slate='#7d89a0',faint='#cdd4e1';
 const groups=[...new Set(rows.map(r=>r.group))],rowH=25,head=58,foot=44,max=30;
 function panel(p,x,y,w,name){
  const list=rows.filter(r=>r.group===name),x0=x+116,x1=x+w-62,X=v=>x0+(x1-x0)*v/max,top=y+head,bottom=top+list.length*rowH;
  p.text(x,y+18,name+' '+list.length+'개',15,ink,'start',700);
  p.text(x+w,y+42,'상위 / 유효',12,soft,'end');
  for(let v=0;v<=max;v+=10){p.line(X(v),top-8,X(v),bottom,v?rule:'#b4bdce',.9);p.text(X(v),bottom+18,v?v+'%':'0',12,soft,'middle')}
  list.forEach((r,i)=>{
   const cy=top+(i+.5)*rowH,on=r.strong;
   p.text(x0-10,cy+4.5,r.name,Math.min(13,104/r.name.length*1.05),on?ink:soft,'end',on?700:400);
   p.line(X(r.far),cy,X(r.near),cy,'#d8deea',2);
   p.add('circle',{cx:X(r.near),cy,r:4.4,fill:on?pale:faint});
   p.add('circle',{cx:X(r.far),cy,r:5.2,fill:on?blue:slate,stroke:'#fff','stroke-width':1.2});
   p.text(x+w,cy+4.5,r.hits,12.5,on?ink:soft,'end',on?700:400);
   const hit=p.add('rect',{x,y:cy-rowH/2,width:w,height:rowH,fill:'transparent'}),tip=document.createElementNS('http://www.w3.org/2000/svg','title');
   tip.textContent=r.name+' '+r.n.toLocaleString('ko-KR')+'편: 다른 영역 '+r.far.toFixed(1)+'%, 다른 분야 '+r.near.toFixed(1)+'%, 조건 '+r.hits+' ('+r.verdict+')';
   hit.append(tip);
  });
 }
 const tall=g=>head+foot+rowH*rows.filter(r=>r.group===g).length;
 function draw(){
  const w=Math.max(276,Math.round(box.clientWidth)),shown=pick.value?[pick.value]:groups,two=w>=720&&shown.length>1,gap=44,pw=two?(w-gap)/2:Math.min(w,720),y=[0,0],place=[];
  for(const g of shown){const c=two&&y[1]<y[0]?1:0;place.push([g,c*(pw+gap),y[c]]);y[c]+=tall(g)+14}
  const p=Figures.paper(w,Math.max(...y)-14,'분과별로 다른 영역, 다른 분야와 결합한 논문의 비중 · '+chapter.dataset.count+'개 조건','분과마다 두 비중과 상위 3분의 1에 든 조건 수를 표시함. 수치는 아래 전체 표와 같음.');
  for(const [g,x,top] of place)panel(p,x,top,pw,g);
  box.replaceChildren(p.root);
 }
 if(box.clientWidth<560)pick.value=groups[0];
 const buttons=chapter.querySelectorAll('button[data-discipline-count]');
 function choose(count){
  const {rows:next,stats}=views[count],byName=new Map(next.map(r=>[r.name,r]));
  rows=next;
  chapter.dataset.count=count;
  for(const button of buttons)button.setAttribute('aria-pressed',String(button.dataset.disciplineCount===count));
  for(const el of chapter.querySelectorAll('[data-discipline-view]'))el.hidden=el.dataset.disciplineView!==count;
  for(const label of chapter.querySelectorAll('[data-discipline-number]'))label.textContent=count;
  $('disciplineStatus').textContent=count+'개 조건 · '+rows.length+'개 중 '+stats.strong+'개';
  $('disciplineCorrelation').textContent='각 분과의 상위권 진입 여부를 공통 분과끼리 비교함. 조건 '+stats.pairs.toLocaleString('ko-KR')+'쌍의 상관계수(φ) 중앙값은 '+stats.rho.toFixed(2)+'임. 같은 논문을 반복 비교한 결과임.';
  for(const tr of $('disciplineRules').querySelectorAll('tbody tr'))tr.hidden=Number(tr.cells[0].textContent)>Number(count);
  for(const tr of $('disciplineTable').querySelectorAll('tbody tr')){
   const r=byName.get(tr.cells[0].textContent);
   tr.cells[1].textContent=r.verdict;
   tr.classList.toggle('discipline-strong',r.strong);
  }
  draw();
 }
 if(views){
  for(const button of buttons)button.addEventListener('click',()=>{
   const count=button.dataset.disciplineCount;
   choose(count);
   const u=new URL(location.href);
   if(count==='30')u.searchParams.delete('conditions');
   else u.searchParams.set('conditions',count);
   history.replaceState(null,'',u);
  });
  function restoreCount(){
   const count=new URL(location.href).searchParams.get('conditions');
   choose(['50','100'].includes(count)?count:'30');
  }
  restoreCount();
  window.addEventListener('popstate',restoreCount);
 }else{
  for(const group of chapter.querySelectorAll('.discipline-switch'))group.hidden=true;
  $('disciplineCorrelation').textContent='추가 조건 자료를 읽을 수 없어 기본 30개만 표시함.';
  draw();
 }
 pick.onchange=draw;
 window.addEventListener('restyle',draw);
 new ResizeObserver(draw).observe(box);
})();
