'use strict';
// 방법론 페이지의 그림. 값은 표와 같은 집계표에서 온 것으로, 페이지 안의 plotData에 들어 있음.
const plots=JSON.parse($('plotData').textContent);
const ink='#18233b',soft='#59657b',rule='#e5e8ef',axis='#b4bdce',blue='#4361ee',pale='#b9c6fb',slate='#7d89a0';
const signed=(v,d=2)=>(v>0?'+':v<0?'−':'')+Math.abs(v).toFixed(d);
function tip(el,text){const t=document.createElementNS('http://www.w3.org/2000/svg','title');t.textContent=text;el.append(t)}
const roomy=w=>w>=560;

function drawNorm(w){
 const wide=roomy(w),half=wide?(w-48)/2:w,bar=20,gap=2,block=wide?84:88,head=62,ph=head+block*plots.norm.length;
 const p=Figures.paper(w,wide?ph:ph*2+16,'정규화 전과 후의 정보량','정규화 전에는 세 분야 결합의 정보량이 두 배가 넘지만, 정규화하면 두 분야 결합과 비슷함.');
 [['raw','A.  정규화 전 (비트)'],['norm','B.  정규화 후 (비트)']].forEach(([key,label],j)=>{
  const x=wide?j*(half+48):0,y=wide?0:j*(ph+16),max=2.5,scale=(half-62)/max;
  p.text(x,y+17,label,15,ink,'start',700);
  if(!j){
   p.add('rect',{x,y:y+31,width:11,height:11,rx:2,fill:pale});p.text(x+17,y+41,'두 분야 결합',12.5);
   p.add('rect',{x:x+104,y:y+31,width:11,height:11,rx:2,fill:blue});p.text(x+121,y+41,'세 분야 결합',12.5);
  }
  plots.norm.forEach((d,i)=>{
   const top=y+head+i*block;
   p.text(x,top+13,d.name,13,ink);
   d[key].forEach((v,k)=>{
    const by=top+21+k*(bar+gap),r=p.add('rect',{x,y:by,width:v*scale,height:bar,rx:3,fill:k?blue:pale});
    tip(r,d.name+', '+(k?'세':'두')+' 분야 결합: '+v.toFixed(3)+'비트');
    p.text(x+v*scale+8,by+14.5,v.toFixed(2),13,ink,'start',700);
   });
  });
 });
 return p.root;
}
function drawTeam(w){
 const wide=roomy(w),h=wide?330:300,x0=wide?52:42,x1=w-(wide?150:12),top=wide?22:52,bottom=h-46,data=plots.team;
 const lo=-.4,hi=.3,X=i=>x0+(i+.5)*(x1-x0)/data.length,Y=v=>bottom-(bottom-top)*(v-lo)/(hi-lo);
 const p=Figures.paper(w,h,'저자 수별 기준값과 전체 평균의 차이','분야와 연도를 맞추기 전에는 저자 수에 따라 차이가 크고, 맞추면 0에 가까워짐.');
 for(let v=lo;v<=hi+.001;v+=.1){
  const zero=Math.abs(v)<.001;
  p.line(x0,Y(v),x1,Y(v),zero?axis:rule,zero?1.4:.9);
  p.text(x0-8,Y(v)+4,zero?'0':signed(v,1),12,soft,'end');
 }
 const band=[...data.map((d,i)=>[X(i),Y(d.hi)]),...data.map((d,i)=>[X(i),Y(d.lo)]).reverse()];
 p.add('polygon',{points:band.map(a=>a.join(',')).join(' '),fill:'#e7ecfe'});
 data.forEach((d,i)=>{const s=wide?d.bin:d.bin.replace(' 이상','+');p.text(X(i),bottom+20,s,wide?12:10.5,soft,'middle')});
 p.text((x0+x1)/2,h-6,'저자 수(명)',12.5,soft,'middle');
 for(const [key,color] of [['raw',slate],['adj',blue]]){
  p.add('polyline',{points:data.map((d,i)=>[X(i),Y(d[key])].join(',')).join(' '),fill:'none',stroke:color,'stroke-width':2.1,'stroke-linejoin':'round'});
  data.forEach((d,i)=>{
   const c=key==='adj'?p.add('circle',{cx:X(i),cy:Y(d.adj),r:4.2,fill:color,stroke:'#fff','stroke-width':1.4})
    :p.add('rect',{x:X(i)-3.6,y:Y(d.raw)-3.6,width:7.2,height:7.2,fill:color,stroke:'#fff','stroke-width':1.2,transform:'rotate(45 '+X(i)+' '+Y(d.raw)+')'});
   tip(c,'저자 '+d.bin+(d.bin.includes('이상')?'':'명')+': 맞추기 전 '+signed(d.raw)+', 맞춘 뒤 '+signed(d.adj)+'비트 (우연 폭 '+signed(d.lo)+'~'+signed(d.hi)+')');
  });
 }
 const names=[['맞추기 전',slate],['분야·연도를 맞춘 뒤',blue],['우연 폭(95%)','#cfd9fc']];
 names.forEach(([t,c],i)=>{
  const x=wide?x1+14:[0,82,214][i],y=wide?top+14+i*24:14;
  p.add('rect',{x,y:y-9,width:11,height:i===2?11:4,transform:i===2?'':'translate(0 4)',rx:1.5,fill:c});p.text(x+17,y+1,t,wide?12.5:11.5,ink);
 });
 if(!wide)p.text(0,38,'단위: 비트',11.5);else p.text(x1+14,top+90,'단위: 비트',12);
 return p.root;
}
function drawCite(w){
 const wide=roomy(w),rowH=17,head=30,ph=head+9*rowH+12,left=wide?150:0,x0=left+(wide?8:4),x1=w-(wide?14:8),foot=44;
 const extra=wide?0:22,all=plots.cite.flatMap(g=>g.runs),lo=-3,hi=Math.ceil(Math.max(...all.map(r=>r.hi)));
 const h=plots.cite.length*(ph+extra)+foot,X=v=>x0+(x1-x0)*(v-lo)/(hi-lo),end=h-foot;
 const p=Figures.paper(w,h,'드문 결합과 흔한 결합의 피인용 상위 10% 비율 차이','26개 분야에서는 아홉 번 모두 0보다 높고, 252개 세부분야에서는 모두 95% 구간에 0이 포함됨.');
 for(let v=lo;v<=hi;v++){
  if(!wide&&v%2)continue;
  p.line(X(v),6,X(v),end,v?rule:'#7d89a0',v?.9:1.3);p.text(X(v),end+18,v?signed(v,0):'0',12,soft,'middle');
 }
 p.text((x0+x1)/2,h-5,'상위 10% 비율의 차이(%p)',12.5,soft,'middle');
 plots.cite.forEach((g,j)=>{
  const y=j*(ph+extra);
  if(j)p.line(0,y,w,y,rule);
  const n=g.runs.filter(r=>r.lo>0).length;
  if(!wide)p.add('rect',{x:0,y:y+5,width:w,height:24,fill:'#fff'});
  p.text(0,y+22,g.name,wide?14:13,ink,'start',700);
  p.text(wide?0:w-2,wide?y+43:y+22,n===9?'아홉 번 모두 0보다 높음':n?n+'번만 0보다 높음':'모두 0을 포함함',12,soft,wide?'start':'end');
  g.runs.forEach((r,i)=>{
   const cy=y+extra+head+i*rowH-4,main=r.thr===.1&&r.add===5,sure=r.lo>0;
   const line=p.line(X(r.lo),cy,X(r.hi),cy,sure?blue:slate,main?2.6:1.6),dot=p.add('circle',{cx:X(r.d),cy,r:main?5.2:3.9,fill:main?(sure?blue:slate):'#fff',stroke:sure?blue:slate,'stroke-width':1.8});
   for(const el of [line,dot])tip(el,g.name+', 점수 '+r.thr.toFixed(2)+' 이상, 보정값 '+r.add+': '+signed(r.d,1)+'%p (95% '+signed(r.lo,1)+'~'+signed(r.hi,1)+')');
  });
 });
 return p.root;
}
const jobs=[['normPlot',drawNorm],['teamPlot',drawTeam],['citePlot',drawCite]];
function draw(){for(const [id,fn] of jobs)$(id).replaceChildren(fn(Math.max(276,Math.round($(id).clientWidth))))}
draw();
new ResizeObserver(()=>{draw();syncToc()}).observe($('page'));
window.addEventListener('restyle',draw);
if(location.hash)visit(location.hash);
syncToc();
