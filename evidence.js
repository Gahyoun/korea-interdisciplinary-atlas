'use strict';
function evCombined(){return $('evMode').value==='all'}
function evCount(g,base=''){
 return (g[base+'0']||0)+(evCombined()?(g[base+'1']||0):0);
}
function reviewed(key,exclusive=$('omit').checked){
 const g=CORPUS.groups[key],pop=D.groups[key];
 function metric(pos){
  const n=pop.sectors[pos][0]-(exclusive?pop.overlap[0]:0);
  const m=evCount(g,pos.toLowerCase())-(exclusive?evCount(g,'both'):0);
  return {n,m,rate:100*m/n}
 }
 const u=metric('U'),r=metric('R');
 return {u,r,gap:r.rate-u.rate};
}
function evidenceYears(){
 return D.years.map(({yr})=>({yr,...reviewed(yr*100+k%100)}));
}
function showEvidence(){
 const g=CORPUS.groups[k],n=evCount(g),{u,r}=reviewed(k);
 const caption=evCombined()?'핵심 '+fmt(g[0]||0)+'편과 확장 '+fmt(g[1]||0)+'편':'핵심 후보만 포함';
 $('summary').innerHTML='<li>전체 '+fmt(x.n)+'편 중 분야군이 다른 '+fmt(g.n)+'편을 재검토함.</li>'+
 '<li>초록과 인용 문헌을 대조한 결과, <b>'+fmt(n)+'편('+share(n,x.n)+')</b>이 후보임.<ul><li>'+caption+' · 이전 제목 기준은 '+fmt(x.m)+'편임.</li></ul></li>'+
 '<li>대학 '+fmt(u.m)+'편('+share(u.m,u.n)+'), 독립 연구소 '+fmt(r.m)+'편('+share(r.m,r.n)+')임.</li>';
 const pool=reviewed(k,false),single=reviewed(k,true),shared=evCount(g,'both');
 $('evOmit').checked=$('omit').checked;
 $('evOmitNote').textContent=scope()+' · '+selected('evMode')+' 중 대학과 독립 연구소가 함께 확인된 후보는 '+fmt(shared)+'편임. 독립 연구소 후보 '+fmt(pool.r.m)+'편'+(pool.r.m?'의 '+pct(shared,pool.r.m):'')+'에 해당함. 한 주저자의 복수 소속과 주저자 간 소속 차이가 함께 포함됨.';
 $('evOmitTable').innerHTML=table(['두 소속 동시 관측','대학 후보 / 전체','대학 비중','연구소 후보 / 전체','연구소 비중','연구소 − 대학 (%p)'],[pool,single].map(({u,r,gap},i)=>[i?'양쪽에서 제외':'양쪽에 포함',fmt(u.m)+' / '+fmt(u.n),share(u.m,u.n),fmt(r.m)+' / '+fmt(r.n),share(r.m,r.n),gapText(gap)]),'재판정 후 공동 소속 처리에 따른 비교');
 $('evDirection').textContent=(pool.gap*single.gap<0?'겹치는 논문을 제외하면 두 집단의 비중 차이가 반대 방향으로 바뀜. ':'')+'소속 중복을 처리하는 방식에 따라 비교 대상이 달라짐. 분야 구성과 자료 확보율 차이도 남아 있어 기관 유형의 영향으로 해석하기 어려움.';
 const cells=evidenceYears().map(({yr,u,r,gap})=>[yr,u.n,u.m,share(u.m,u.n),r.n,r.m,share(r.m,r.n),gapText(gap)]);
 $('evTrendHelp').textContent=['2010–2025년',selected('index'),selected('role'),selected('evMode'),'두 소속 동시 관측 시 '+compareName()].join(' · ');
 $('evTrendTable').innerHTML=table(rowCols,cells.map(row=>row.map((v,i)=>i?fmt(v):v)),'재판정 후 기관 유형별 연도 비교');
 $('evExport').onclick=()=>csv('재판정_기관비교_2010_2025',[[$('evTrendHelp').textContent],rowCols,...cells]);
}
function initEvidence(){
 const {metrics:m,groups,stages,layer,names,hist,variations,pairs,distinct}=CORPUS;
 const g=groups[0];
 const sum=v=>v.reduce((a,b)=>a+b,0);
 $('evLead').innerHTML='전체 26,710편 중 <b>'+fmt(g[0]+g[1])+'편</b>이 새 기준을 충족함. 앞서 검토한 3,944편에서 핵심 후보 '+fmt(g[0])+'편을 확인하고, 제목과 학술지 중 한 지표만 가까운 조합에서 '+fmt(g[1])+'편을 더 찾음.';
 $('evCoverage').textContent='50단어 이상 초록 '+fmt(m.abstracts)+'편을 확보함. 참고문헌 목록이 있는 '+fmt(m.withrefs)+'편의 인용 연결 '+fmt(m.links)+'건 중 '+fmt(m.mapped)+'건('+pct(m.mapped,m.links)+')을 세부 분야에 연결함. 제목·초록과 참고문헌의 최소 자료 조건을 모두 채운 논문은 '+fmt(m.both)+'편임.';
 $('evSources').textContent='초록 출처별 편수는 '+Object.entries(m.sources).map(([s,n])=>s+' '+fmt(n)+'편').join(', ')+'임. DOI가 일치한 보완 자료를 사용함. 여러 논문에서 반복 인용한 문헌을 한 번씩만 세면 고유 참고문헌은 '+fmt(m.ids)+'편임.';
 const z=CORPUS.exchange;
 $('evSteps').textContent='논문 자료와 두 토픽의 비교 기준을 모두 확보한 '+fmt(z.n)+'편 중 '+fmt(m.duplex)+'편에서 제목·초록과 인용이 같은 조합을 지지함. 이 중 '+fmt(g[2])+'편은 두 주제가 가깝고 '+fmt(g[3])+'편은 인용한 논문의 제목에서 양쪽 주제가 뚜렷하지 않아 보류함.';
 $('evSwapNote').textContent='자료 조건을 채운 '+fmt(z.n)+'편 중 대조할 수 있는 '+fmt(z.eligible)+'편에서 실제 참고문헌이 텍스트와 함께 두 분야를 지지한 경우는 '+fmt(z.observed)+'편('+pct(z.observed,z.eligible)+')임. 다른 논문의 참고문헌으로 바꾸는 '+fmt(z.combos)+'가지 조합을 모두 계산한 기대치는 '+fmt(Math.round(z.expected))+'편('+pct(z.expected,z.eligible)+')임.';
 $('evLead').insertAdjacentText('beforeend',' 확장 후보 중 '+fmt(stages[0][1])+'편은 기존 3,944편 안의 다른 토픽 쌍에서, '+fmt(stages[1][1])+'편은 새로 검토한 논문에서 확인함.');
 $('evOmit').onchange=()=>{$('omit').checked=$('evOmit').checked;$('omit').dispatchEvent(new Event('change'))};
 const yearly=Object.entries(CORPUS.coverage).map(([yr,[ab,rf]])=>{
  const row=groups[yr*100], ok=row.n-row[5]-row[6];
  return [yr,fmt(row.n),fmt(ab),pct(ab,row.n),fmt(rf),fmt(ok),fmt(row[0]),fmt(row[1]),pct(row[0]+row[1],ok)];
 });
 $('evAnnual').innerHTML=table(['연도','검토 대상','초록 확보','확보율','참고문헌 충족','판정 가능','핵심','확장','판정 가능 중 후보 비중'],yearly,'연도별 재검토 범위와 후보 수');
 const matrix=[...stages,names.map((_,i)=>g[i]||0)];
 $('evCross').innerHTML=table(['검토 범위','전체',...names],matrix.map((v,i)=>[layer[i]||'합계',fmt(sum(v)),...v.map(fmt)]),'기존 범위에 따른 판정 변화');
 function bars(){
  const rel=$('evUnit').value==='percent';
  const units=['핵심','확장','인접·근거 부족','자료·프로필 부족'];
  $('evBars').innerHTML=stages.map((v,i)=>{
   const n=sum(v),values=[v[0],v[1],v[2]+v[3]+v[4],v[5]+v[6]];
   const legend=values.map((val,j)=>val?'<span><i class="ev'+j+'"></i>'+units[j]+' '+(rel?pct(val,n):fmt(val)+'편')+'</span>':'').join('');
   return '<div class="evBar"><div><strong>'+['기존 제목 검토 대상','제목·학술지에서 빠진 논문','기준 문헌이 적은 논문'][i]+'</strong>　'+fmt(n)+'편</div><div class="evRail" aria-hidden="true">'+values.map((x,j)=>'<i class="ev'+j+'" style="width:'+100*x/(rel?n:19340)+'%"></i>').join('')+'</div><div class="evKey">'+legend+'</div></div>';
  }).join('');
 }
 $('evUnit').onchange=bars;bars();
 $('evRecheck').textContent='제목으로 토픽 쌍 전체에 내렸던 판정을 풀고, 같은 쌍을 초록과 인용 문헌이 함께 뒷받침하는지 논문마다 확인함. '+fmt(hist[0]+hist[8])+'편에서 두 근거가 겹침. '+fmt(sum(hist.slice(5,8))+sum(hist.slice(13,16)))+'편은 자료 부족으로 보류함.';
 $('evBefore').textContent='기존 830편 중 '+fmt(hist[0])+'편, 당시 빠진 3,114편 중 '+fmt(hist[8])+'편에서 두 근거를 확인함. 초록상 인접성까지 거르고 인용한 논문의 제목을 대조하면 각각 '+fmt(g.prev0)+'편과 '+fmt(g[0]-g.prev0)+'편, 합계 '+fmt(g[0])+'편이 남음.';
 const oldRows=[hist.slice(0,8),hist.slice(8)];
 $('evOldTable').innerHTML=table(['제목 판정','합계','양쪽 근거','텍스트만','인용만','서로 다른 쌍','양쪽 미달','자료 부족'],oldRows.map((v,i)=>[i?'미선정':'선정',fmt(sum(v)),...v.slice(0,5).map(fmt),fmt(sum(v.slice(5)))]),'3,944편의 교차 판정');
 $('evCompare').innerHTML=table(['변경한 조건','후보 논문','기본 대비'],Object.entries(variations).map(([key,n])=>[key,fmt(n)+'편',(n>variations['기본 기준']?'+':'')+fmt(n-variations['기본 기준'])+'편']),'판정 기준을 바꾼 결과');
 $('evPairNote').textContent='최종 후보의 대표 조합 '+fmt(distinct)+'개 중 5편 이상인 '+fmt(pairs.length)+'개를 수록함. 여러 쌍을 통과한 경우 핵심 후보를 우선하고 토픽 순위가 앞선 조합을 한 번만 셈. 자동 분류한 이름은 실제 세부 기법과 다를 수 있음.';
 const freq=CORPUS.frequency;
 $('evFrequency').innerHTML=table(['대표 조합당 편수','조합 수','해당 논문 수'],freq.map(([label,cnt,papers])=>[label,fmt(cnt),fmt(papers)]),'대표 조합에 속한 논문 수 분포');
 function lookup(){
  const words=$('evSearch').value.trim().toLowerCase().split(/\s+/);
  const rows=pairs.filter(p=>words.every(w=>p.slice(0,4).join(' ').toLowerCase().includes(w)));
  const link=(id,title)=>'<a href="https://openalex.org/'+id+'" target="_blank" rel="noopener">'+esc(title)+'</a>';
  $('evPairTable').innerHTML=rows.length?table(['세부 토픽 A','세부 토픽 B','논문 수'],rows.map(([a,b,x,y,n])=>[link(a,x),link(b,y),fmt(n)]),'세부 주제 조합별 재판정 논문 수'):'조건과 일치하는 공개 조합이 없음.';
 }
 $('evSearch').oninput=lookup;lookup();
 $('evMode').onchange=()=>{showEvidence();drawHero();params()};
}
