'use strict';
// Publication graphics are generated from the same rows as the accessible tables.
const Figures = (() => {
 const ns='http://www.w3.org/2000/svg';
 const ink='#18233b',muted='#59657b',rule='#e5e8ef',uni='#4361ee',lab='#f15bb5',link='#2948c2',pale='#b9c6fb';
 const number=n=>n.toLocaleString('ko-KR');
 const rate=r=>r.toFixed(3)+'%';
 function paper(w,h,title,description){
  const root=document.createElementNS(ns,'svg');
  root.setAttribute('viewBox',[0,0,w,h].join(' '));
  root.setAttribute('width',w);root.setAttribute('height',h);
  root.setAttribute('role','img');root.setAttribute('aria-label',title);
  root.setAttribute('font-family','Nanum Gothic, Apple SD Gothic Neo, Malgun Gothic, sans-serif');
  function add(tag,attrs={},content){
   const e=document.createElementNS(ns,tag);
   for(const [key,val] of Object.entries(attrs))e.setAttribute(key,val);
   if(content!=null)e.textContent=content;
   root.append(e);
   return e;
  }
  add('title',{},title);add('desc',{},description);add('rect',{width:w,height:h,fill:'#fff'});
  const text=(x,y,t,size=13,fill=muted,align='start',bold=400)=>add('text',{x,y,fill,'text-anchor':align,'font-weight':bold,'font-size':size},t);
  const line=(x1,y1,x2,y2,stroke=rule,width=1)=>add('line',{x1,y1,x2,y2,stroke,'stroke-width':width});
  return {root,add,text,line};
 }
 function heading(p,w,n,title,caption){
  p.text(24,34,'그림 '+n,15,link,'start',700);
  p.text(91,35,title,22,ink,'start',700);
  p.text(24,64,caption,14);
  p.line(24,83,w-24,83);
 }
 function tickStep(extent){
  const q=extent/4.9;
  return [.001,.002,.005,.01,.02,.025,.05,.1,.2,.25,.5,1,2,2.5,3,4,5,10,15,20,25,50,100,200,250,500,1000,2000,2500,5000,10000].find(n=>n>=q);
 }
 function timeline(series,width,mode='both',printInfo=null){
  const w=Math.max(276,Math.round(width)),narrow=w<510;
  const pad=printInfo?24:1,fs=narrow?11.7:13.5;
  const panels=mode==='both'?['count','share']:[mode];
  const offset=printInfo?104:4,ph=printInfo?257:narrow?209:235;
  const h=offset+ph*panels.length+(printInfo?100:0);
  const title='대학과 독립 연구소의 연도별 융복합 후보 '+(mode==='both'?'편수와 비중':mode==='count'?'편수':'비중');
  const p=paper(w,h,title,'국내 소속 주저자 논문을 발행연도별로 집계함. 원자료는 아래 표에서 확인 가능함.');
  const {text,add,line}=p;
  if(printInfo)heading(p,w,1,title,printInfo);
  const x0=pad+(narrow?44:56),x1=w-pad-(narrow?17:111),step=(x1-x0)/(series.length-1);
  const X=i=>x0+i*step;
  const nodes=[];
  panels.forEach((kind,j)=>{
   const count=kind==='count';
   const value=d=>count?d.m:d.rate,label=d=>count?number(d.m)+'편':rate(d.rate);
   const y=offset+j*ph,top=y+42,bottom=y+ph-42;
   const data=series.flatMap(d=>[value(d.u),value(d.r)]);
   const floor=count?0:Math.min(...data);
   const inc=Math.max(count?1:.001,tickStep(Math.max(...data)-floor));
   const low=Math.max(0,Math.floor((floor-.08*inc)/inc)*inc);
   const high=Math.ceil((Math.max(...data)+.05*inc)/inc)*inc;
   const Y=v=>bottom-(bottom-top)*(v-low)/(high-low);
   const part=panels.length>1?(j?'B.  ':'A.  '):'';
   text(pad,y+17,part+(count?'후보 논문 수 (편)':'후보 비중 (%)'),narrow?14:16,ink,'start',700);
   if(narrow){
    add('circle',{cx:w-pad-93,cy:y+12,r:3.4,fill:uni});text(w-pad-86,y+16,'대학',11.5,ink,'start',700);
    add('rect',{x:w-pad-50,y:y+9,width:6,height:6,fill:lab,transform:'rotate(45 '+(w-pad-47)+' '+(y+12)+')'});text(w-pad-40,y+16,'연구소',11.5,ink,'start',700);
   }
   for(let v=low;v<=high+1e-10;v+=inc){
    line(x0,Y(v),x1,Y(v),v===low?'#b4bdce':rule,.85);
    text(x0-8,Y(v)+4,number(v),fs,muted,'end');
   }
   (narrow?[0,5,10,15]:[0,3,6,9,12,15]).forEach(i=>text(X(i),bottom+22,series[i].yr,fs,muted,'middle'));
   const last={u:Y(value(series.at(-1).u)),r:Y(value(series.at(-1).r))};
   const a=last.u<last.r?'u':'r',b=a==='u'?'r':'u';
   last[a]=Math.max(top,Math.min(last[a],(last[a]+last[b]-23)/2,bottom-23));
   last[b]=Math.min(bottom,Math.max(last[b],last[a]+23));
   const guide=line(x0,top,x0,bottom,'#7d89a0');
   guide.setAttribute('stroke-dasharray','3 3');
   const points=[];
   for(const key of ['u','r']){
    const color=key==='u'?uni:lab;
    const pairs=series.map((d,i)=>[X(i),Y(value(d[key]))]);
    add('polyline',{points:pairs.map(pair=>pair.join(',')).join(' '),fill:'none',stroke:color,'stroke-width':narrow?1.85:2.15,'stroke-linejoin':'round',class:'path'});
    for(const [cx,cy] of pairs){
     if(key==='u')add('circle',{cx,cy,r:2.95,fill:color});
     else add('rect',{x:cx-2.75,y:cy-2.75,width:5.5,height:5.5,fill:color,transform:'rotate(45 '+cx+' '+cy+')'});
    }
    if(!narrow){
     line(x1+4,pairs.at(-1)[1],x1+14,last[key],color);
     text(x1+19,last[key]+4,(key==='u'?'대학 ':'연구소 ')+label(series.at(-1)[key]),13.5,ink,'start',700);
    }
    const dot=add('circle',{r:5,stroke:'#fff','stroke-width':1.8,fill:color});
    points.push({dot,pairs});
   }
   nodes.push({guide,points});
  });
  if(printInfo){
   const y=h-92;
   line(pad,y,w-pad,y);
   text(pad,y+27,'주. 후보 비중의 분모는 각 기관 유형의 해당 연도 분석 대상 논문 수임. 패널 B의 세로축은 관측 범위에 맞춤.',13);
   text(pad,y+49,'자료. OpenAlex 논문과 발행연도별 저널 목록을 대조함. 일부 연도의 목록과 교신저자 정보가 불완전함.',13);
   text(pad,y+72,'융복합 연구지도   ·   gahyoun.github.io/korea-interdisciplinary-atlas/',12,muted);
  }
  function mark(index){
   for(const {guide,points} of nodes){
    guide.setAttribute('visibility',index==null?'hidden':'visible');
    guide.setAttribute('x1',X(index??0));guide.setAttribute('x2',X(index??0));
    for(const {dot,pairs} of points){
     dot.setAttribute('visibility',index==null?'hidden':'visible');
     const [cx,cy]=pairs[index??0];dot.setAttribute('cx',cx);dot.setAttribute('cy',cy);
    }
   }
  }
  mark(null);
  return {svg:p.root,x0,x1,mark};
 }
 function combinations(rows,total,width,split=true,printInfo=null){
  const w=Math.max(276,Math.round(width)),narrow=w<650;
  const pad=printInfo?24:1,start=printInfo?108:8;
  const rowH=narrow?(split?82:58):52;
  const base=start+(narrow?4:34),bottom=base+rowH*rows.length;
  const h=bottom+(printInfo?128:4);
  const title='융복합 후보에서 가장 자주 함께 나타난 다섯 분야 조합';
  const p=paper(w,h,title,'막대 길이는 후보 논문 수에 비례함. 각 행에 총 편수와 전체 후보 내 비중을 표기함.');
  const {text,line,add}=p;
  if(printInfo)heading(p,w,2,title,printInfo);
  const labels=rows.map(t=>[t.left,t.right].join(' × '));
  const longest=Math.max(...labels.map(t=>t.length));
  const x0=narrow?pad:pad+Math.min(width*.42,Math.max(215,14.6*longest));
  const x1=w-pad-(narrow?0:145);
  const nameSize=narrow?Math.min(14.5,(w-12)/longest):Math.min(15.5,(x0-pad-5)/longest);
  if(!narrow){
   text(pad,start+14,'분야 A × 분야 B',14);
   text(x0,start+14,split?'쌍 내 상위 분야':'후보 편수',14);
   text(w-pad-85,start+14,'편수',14,muted,'end');
   text(w-pad,start+14,'비중',14,muted,'end');
   line(pad,start+26,w-pad,start+26);
  }
  rows.forEach((t,i)=>{
   const y=base+i*rowH,L=(x1-x0)*t.total/rows[0].total;
   const ratio=split?t.ab/t.total:1;
   const barY=y+(narrow?29:split?10:18);
   text(pad,y+(narrow?17:26),labels[i],nameSize,ink,'start',400);
   if(split)add('rect',{x:x0,y:barY,width:L,height:12,fill:pale});
   add('rect',{x:x0,y:barY,width:L*ratio,height:12,fill:uni});
   const proportion=(100*t.total/total).toFixed(1)+'%';
   if(narrow){
    text(w-pad,y+57,number(t.total)+'편  ·  '+proportion,13,ink,'end',400);
   }else{
    text(w-pad-85,y+26,number(t.total),15,ink,'end',700);
    text(w-pad,y+26,proportion,15,muted,'end');
   }
   if(split){
    text(x0,barY+29,'A  '+number(t.ab),12.5,link,'start',700);
    text(x0+64,barY+29,'B  '+number(t.ba),12.5,muted,'start',400);
   }
  });
  if(printInfo){
   line(pad,bottom+6,w-pad,bottom+6);
   text(pad,bottom+34,'주. 분야 순서가 바뀐 논문은 한 조합으로 합침. 후보 '+number(total)+'편 중 각 조합의 비중을 표시함.',13);
   text(pad,bottom+57,'진한 색은 왼쪽 분야(A), 연한 색은 오른쪽 분야(B)의 순위가 더 높은 논문 수임. 논문마다 비인접 쌍 한 개를 셈.',13);
   text(pad,bottom+80,'자료. OpenAlex 논문과 발행연도별 저널 목록을 대조함. 저널 목록의 연도별 확보 범위에 차이가 있음.',13);
   text(pad,bottom+103,'융복합 연구지도   ·   gahyoun.github.io/korea-interdisciplinary-atlas/',12);
  }
  return p.root;
 }
 return {timeline,combinations,paper};
})();
