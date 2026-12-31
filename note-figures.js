// 비공개 노트의 그림을 그림. 자료는 암호문에서 풀린 것을 받아 쓰고, 이 파일에는 들어 있지 않음.
window.NOTE_FIGURES = (() => {
'use strict';
function pairs(el, data) {
  const {fields,pairs:rows0}=data, ns='http://www.w3.org/2000/svg', n=fields.length;
  function add(parent,tag,text,attrs={}) {
    const obj=tag==='svg'||parent.namespaceURI===ns ? document.createElementNS(ns,tag) : document.createElement(tag);
    for(const [key,value] of Object.entries(attrs)) obj.setAttribute(key,value);
    if(text!=null) obj.textContent=text;
    parent.appendChild(obj);
    return obj;
  }
  const root=add(el,'div',null,{class:'pipair'});
  add(root,'style',`
    .pipair{position:relative;width:100%;min-width:0;max-width:100%;font:14px/1.55 -apple-system,BlinkMacSystemFont,"Apple SD Gothic Neo",sans-serif;font-variant-numeric:tabular-nums;color:#19283c;background:#fff;word-break:keep-all;overflow-wrap:anywhere;box-sizing:border-box}
    .pipair *{box-sizing:border-box}
    .pipair .pipair-controls{display:grid;grid-template-columns:minmax(0,1fr) 16px minmax(0,1fr);gap:8px;align-items:center;text-align:center;margin:12px 0}
    .pipair select{font:inherit;font-weight:600;padding:7px 8px;width:100%;min-width:0;height:39px;border:1px solid #bbcbd9;border-radius:8px;color:#18344e;background:white;text-overflow:ellipsis}
    .pipair .pipair-detail{display:flex;align-items:center;flex-wrap:wrap;gap:8px 22px;border-block:1px solid #dae3eb;padding:12px 0;margin:0 0 15px}
    .pipair .pipair-values{flex:1 1 205px;min-width:0}
    .pipair .pipair-values strong{font-size:16px;color:#144573;display:block;margin:1px 0 5px}
    .pipair .pipair-line{flex:2 1 395px;min-width:0}
    .pipair .pipair-small{font-size:13px;color:#53657a;margin:4px 0}
    .pipair .pipair-legend{display:flex;align-items:center;gap:4px 13px;flex-wrap:wrap;margin:8px 0}
    .pipair .pipair-legend span{display:inline-flex;gap:4px;align-items:center;font-size:12px;white-space:nowrap}
    .pipair svg{display:block;max-width:none;height:auto;overflow:visible;font-family:inherit}
    .pipair svg text{font-family:inherit;stroke:none;pointer-events:none}
    .pipair .pipair-scroll{overflow-x:auto;max-width:100%;padding:2px 0 7px;overscroll-behavior-x:contain}
    .pipair .pipair-scroll svg{cursor:pointer}
    .pipair .pipair-scroll:focus-visible,.pipair select:focus-visible{outline:2px solid #1766b4;outline-offset:2px}
    .pipair .pipair-info{font-size:13px;line-height:1.5;color:#154a78;min-height:1.5em}
    @media(max-width:540px){.pipair select{font-size:16px;height:43px}.pipair .pipair-controls{gap:4px}}
  `);
  const num=(v,d=0)=>Number.isFinite(v)?v.toLocaleString('ko-KR',{minimumFractionDigits:d,maximumFractionDigits:d}):'–';
  const key=(i,j)=>Math.min(i,j)*n+Math.max(i,j);
  const lookup=new Map(rows0.map(p=>[key(p[0],p[1]),p]));
  const controls=add(root,'div',null,{class:'pipair-controls'});
  function fieldPicker(label) {
    const select=add(controls,'select',null,{'aria-label':label});
    fields.forEach((field,i)=>add(select,'option',field,{value:i}));
    return select;
  }
  const left=fieldPicker('첫 번째 분야');
  add(controls,'span','×',{'aria-hidden':'true'});
  const right=fieldPicker('두 번째 분야');
  const panel=add(root,'div',null,{class:'pipair-detail','aria-live':'polite'});
  const small=(parent,text)=>add(parent,'div',text,{class:'pipair-small'});
  const svg=(parent,w,h,attrs={})=>add(parent,'svg',null,{width:'100%',viewBox:'0 0 '+w+' '+h,...attrs});
  const ink='#20384e',muted='#54667d',blue='#145ca2';
  const label=(g,x,y,t,size=12,fill=ink,anchor='middle')=>add(g,'text',t,{x,y,fill,'font-size':size,'text-anchor':anchor});
  const dot=(g,cx,cy,r,fill)=>add(g,'circle',null,{cx,cy,r,fill});
  const rule=(g,x1,y1,x2,y2,stroke,attrs={})=>add(g,'line',null,{x1,y1,x2,y2,stroke,...attrs});
  function trend(parent,p) {
    const series=p[5],counts=p[6],periods=['2010–13','2014–17','2018–21','2022–25'];
    const finite=series.filter(Number.isFinite);
    const lo=Math.min(base,...finite),hi=Math.max(base,...finite);
    const x=k=>47+90*k,y=v=>26+54*(hi-v)/(hi-lo||1);
    const graph=svg(parent,364,136,{role:'img','aria-label':periods.map((t,k)=>t+'년 S '+num(series[k],2)+', '+num(counts[k])+'편').join('. ')});
    graph.style.maxWidth='510px';
    rule(graph,4,y(base),360,y(base),'#93a7b6',{'stroke-dasharray':'4 3'});
    series.forEach((v,k)=>{
      if(k&&Number.isFinite(v)&&Number.isFinite(series[k-1])) rule(graph,x(k-1),y(series[k-1]),x(k),y(v),blue,{'stroke-width':2});
    });
    series.forEach((v,k)=>{
      const h=Number.isFinite(v)?y(v):55;
      if(Number.isFinite(v)) dot(graph,x(k),h,4,color(v)).setAttribute('stroke','#fff');
      const score=label(graph,x(k),h-10,'S '+num(v,2),13,ink);
      score.setAttribute('stroke','#fff');score.style.stroke='white';score.style.strokeWidth='4px';score.style.paintOrder='stroke';
      label(graph,x(k),105,periods[k],12,muted);
      label(graph,x(k),125,num(counts[k])+'편',13,ink);
    });
  }
  const unit=22,top=25;
  const pad=32+Math.ceil(Math.max(...fields.map(f=>Array.from(f).reduce((a,c)=>a+(c.charCodeAt(0)>255?12.5:8),0))));
  const w=pad+unit*n+3,h=top+unit*n+3;
  const peak=Math.max(1,...rows0.map(p=>p[2]));
  const radius=v=>1.25+8.7*Math.sqrt(v/peak);
  const base=0, palette=['#1668ae','#8798a9','#c46229'];
  const color=s=>palette[s<=-1?0:s>=1?2:1];
  small(root,'S = log₂[(기대 편수 + 5) / (실제 편수 + 5)]. 실제 편수가 기대보다 많으면 음수, 적으면 양수임. 위 그래프의 점선은 S = 0이며 세로축 범위는 선택한 조합에 따라 달라짐.');
  const legend=add(root,'div',null,{class:'pipair-legend'});
  ['흔한 결합 (S ≤ −1)','중간 (−1 < S < 1)','뜻밖의 결합 (S ≥ 1)','0편'].forEach((text,k)=>{
    const item=add(legend,'span'),g=svg(item,14,14,{'aria-hidden':'true',width:14});
    if(k===3) label(g,7,11,'×',13,muted);
    else dot(g,7,7,5,palette[k]);
    add(item,'span',text);
  });
  small(root,'2010–2025년 합산. 점이 클수록 편수가 많음. 열 번호는 왼쪽 분야 번호와 같고, 대각선 양쪽은 같은 조합임. 점을 누르거나 위 목록에서 두 분야를 선택하면 시기별 결과가 바뀜.');
  const info=add(root,'div',null,{class:'pipair-info'});
  const scroll=add(root,'div',null,{class:'pipair-scroll',tabindex:'0','aria-label':'분야 조합 행렬. 좁은 화면에서는 좌우로 스크롤할 수 있음.'});
  const matrix=svg(scroll,w,h,{role:'img','aria-label':'분야 쌍별 논문 편수와 결합 점수. 위 두 목록에서도 모든 조합을 조회할 수 있음.'});
  matrix.style.minWidth=w+'px';
  const x=j=>pad+(j+.5)*unit,y=i=>top+(i+.5)*unit;
  const row=add(matrix,'rect',null,{x:0,width:w,height:unit,fill:'#eaf4ff'});
  const col=add(matrix,'rect',null,{y:0,width:unit,height:h,fill:'#eaf4ff'});
  const rows=[],cols=[];
  fields.forEach((name,i)=>{
    label(matrix,12,y(i)+4,i+1,11,muted);
    rows.push(label(matrix,pad-8,y(i)+4,name,12,ink,'end'));
    cols.push(label(matrix,x(i),16,i+1,11,muted));
    rule(matrix,pad,y(i)-11,w-3,y(i)-11,'#eaf0f4');
    rule(matrix,x(i)-11,top,x(i)-11,h-3,'#eaf0f4');
    add(matrix,'rect',null,{x:x(i)-10.5,y:y(i)-10.5,width:21,height:21,fill:'#f1f4f7'});
    fields.forEach((_,j)=>{
      if(i===j) return;
      const p=lookup.get(key(i,j));
      if(p[2]) dot(matrix,x(j),y(i),radius(p[2]),color(p[4]));
      else label(matrix,x(j),y(i)+4,'×',12,muted);
    });
  });
  const boxes=[0,1].map(()=>add(matrix,'rect',null,{width:unit,height:unit,rx:4,stroke:'#102f4a','stroke-width':1.8,fill:'none'}));
  const summary=(i,j,p)=>fields[i]+' × '+fields[j]+' · '+num(p[2])+'편 · 기대 '+num(p[3],1)+'편 · S '+num(p[4],2);
  let activeI,activeJ;
  function highlight(i,j){
    row.setAttribute('y',y(i)-11);col.setAttribute('x',x(j)-11);
    rows.forEach((t,k)=>t.setAttribute('font-weight',k===i?700:400));
    cols.forEach((t,k)=>t.setAttribute('font-weight',k===j?700:400));
    info.textContent=summary(i,j,lookup.get(key(i,j)));
  }
  function select(i,j){
    if(i===j||!lookup.has(key(i,j)))return;
    activeI=i;activeJ=j;
    left.value=i;right.value=j;
    const p=lookup.get(key(i,j));
    boxes.forEach((b,k)=>{
      b.setAttribute('x',x(k?i:j)-11);b.setAttribute('y',y(k?j:i)-11);
    });
    panel.replaceChildren();
    const values=add(panel,'div',null,{class:'pipair-values'});
    small(values,'2010–2025년 합산');
    add(values,'strong',fields[i]+' × '+fields[j]);
    add(values,'div','실제 '+num(p[2])+'편 · 기대 '+num(p[3],1)+'편');
    add(values,'div','S '+num(p[4],2)+' · '+(p[4]<=-1?'흔한 결합':p[4]>=1?'뜻밖의 결합':'중간'));
    trend(add(panel,'div',null,{class:'pipair-line'}),p);
    highlight(i,j);
  }
  left.addEventListener('change',()=>select(+left.value,+left.value===activeJ?activeI:activeJ));
  right.addEventListener('change',()=>select(+right.value===activeI?activeJ:activeI,+right.value));
  function locate(event){
    const box=matrix.getBoundingClientRect();
    const j=Math.floor(((event.clientX-box.left)*w/box.width-pad)/unit);
    const i=Math.floor(((event.clientY-box.top)*h/box.height-top)/unit);
    if(i<0||i>=n||j<0||j>=n||i===j) return highlight(activeI,activeJ);
    if(event.type==='click') select(i,j);
    else highlight(i,j);
  }
  matrix.addEventListener('click',locate);
  matrix.addEventListener('pointermove',e=>{if(e.pointerType==='mouse') locate(e);});
  matrix.addEventListener('pointerleave',()=>highlight(activeI,activeJ));
  const a=fields.indexOf('컴퓨터과학'),b=fields.indexOf('신경과학');
  if(a>=0&&b>=0) select(a,b);
  else select(rows0[0][0],rows0[0][1]);
}

function node(parent, tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  parent.append(el);
  return el;
}

// rows: [토픽, 소속 단위, 집단, PI 수, PI·연도, 연차과제, 1사분위, 중앙값, 3사분위]
function funds(parent, rows) {
  const top = Math.max(1, Math.ceil(Math.max(...rows.map(row => row[8])) / 4)) * 4;
  for (const unit of new Set(rows.map(row => row[1]))) {
    const own = rows.filter(row => row[1] === unit);
    node(parent, 'h5', own[0][0] + ' · ' + unit + '별 연평균 정부연구비');
    const board = node(parent, 'div', undefined, 'nf-funds');
    for (const [, , name, people, , , low, mid, high] of own) {
      const line = node(board, 'div', undefined, 'nf-row');
      node(line, 'span', name + ' · ' + people + '명');
      const track = node(line, 'span', undefined, 'nf-track');
      const bar = node(track, 'i'), dot = node(track, 'b');
      bar.style.left = 100 * low / top + '%';
      bar.style.width = 100 * (high - low) / top + '%';
      dot.style.left = 100 * mid / top + '%';
      node(line, 'span', mid.toFixed(2));
    }
    const axis = node(board, 'div', undefined, 'nf-row nf-axis');
    node(axis, 'span', '');
    const ticks = node(axis, 'span', undefined, 'nf-ticks');
    for (let i = 0; i < 5; i++) node(ticks, 'span', String(i * top / 4));
    node(axis, 'span', '억 원');
  }
  node(parent, 'p', '점은 중앙값, 띠는 가운데 50% 범위임. 인원이 5명 이상인 집단만 표시함.', 'nr-fine');
}

function judge(parent, key) {
  const box = node(parent, 'div', undefined, 'nf-links');
  for (const [name, tail, hint] of [['판정자 1', 'p=1', '첫 번째 판정자에게만 보냄'], ['판정자 2', 'p=2', '두 번째 판정자에게만 보냄'], ['판정 합치기', 'm=' + key.m, '담당자만 씀. 보내지 않음']]) {
    const line = node(box, 'div');
    const label = node(line, 'span');
    node(label, 'strong', name);
    node(label, 'small', hint);
    const url = new URL('judge.html#k=' + key.k + '&' + tail, location.href).href;
    const link = node(line, 'a', '열기');
    link.href = url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.setAttribute('aria-label', name + ' 화면 열기');
    const copy = node(line, 'button', '주소 복사');
    copy.type = 'button';
    copy.setAttribute('aria-label', name + ' 주소 복사');
    copy.addEventListener('click', async () => {
      try { await navigator.clipboard.writeText(url); copy.textContent = '복사함'; }
      catch { copy.textContent = '열어서 복사'; }
      setTimeout(() => { copy.textContent = '주소 복사'; }, 2000);
    });
  }
}

return { '분야 쌍': (el, data) => pairs(el, data.pairs), '연구비 분포': (el, data) => funds(el, data.funds), '판정 링크': (el, data) => judge(el, data.judge) };
})();
