'use strict';
let cutPercent=5, topicData=[];
const cutLevels=[1,2,5,10];
function cutGroup(p){
 const scopes=window.TOPIC_SCOPES;
 const group=scopes[$('cutMethod').value+p];
 return (typeof group==='string'?scopes[group]:group)[k];
}
function cutRows(){
 return cutLevels.map(p=>{
  const {m,auth,inst,types}=cutGroup(p);
  return [p+'%',m,auth,inst,...Object.keys(sec).map(s=>types[s]||0)];
 });
}
function renderCutoffs(){
 const mode=$('cutMethod').value, all=cutRows(), g=cutGroup(cutPercent);
 const extended=['mix','wide'].includes(mode), fixed=['fixed','wide'].includes(mode);
 $('cutContext').textContent=scope();
 $('cutRule').textContent=(fixed?'제목·학술지의 인접 범위만 바꿈. 토픽 간 초록 유사도는 상위 5% 밖으로 고정함.':'제목·학술지·초록에서 두 토픽이 서로 가깝다고 보는 범위를 함께 바꿈.')+
  (extended?' 제목과 학술지 중 한쪽만 가까워도 초록과 인용 근거가 충분하면 확장 후보에 포함함.':' 제목과 학술지에서 모두 인접 범위 밖인 핵심 후보만 남김.');
 $('cutBody').innerHTML=all.map(([p,n,a,i,u,r])=>'<tr class="'+(p===cutPercent+'%'?'current':'')+'"><th scope="row"><button type="button" data-p="'+parseInt(p,10)+'" aria-pressed="'+(p===cutPercent+'%')+'">'+p+'</button></th><td><span class="cutMark" style="--size:'+100*n/Math.max(1,...all.map(row=>row[1]))+'%"></span>'+fmt(n)+'</td><td>'+fmt(a)+'</td><td>'+fmt(i)+'</td><td>'+fmt(u)+'</td><td>'+fmt(r)+'</td></tr>').join('');
 $('topicNote').textContent=cutPercent+'% 기준으로 재판정한 '+fmt(g.m)+'편에서 국내 주저자 ID '+fmt(g.auth)+'개, 기관 ID '+fmt(g.inst)+'개를 확인함.';
 topicData=g.topics;
 const t=topicData[0];
 $('case').textContent=t?'‘'+t[0]+'’이 대표 쌍에서 앞선 논문은 '+fmt(t[2])+'편임. 이 중 대학 소속은 '+fmt(t[6].U||0)+'편, 독립 연구소 소속은 '+fmt(t[6].R||0)+'편임.':'선택 조건에서 5편 이상 관측된 토픽이 없음.';
 $('browse').querySelector('summary').textContent='토픽별 소속 기관 찾아보기 · '+cutPercent+'%';
 const fs=[...new Set(topicData.map(r=>r[1]))].sort((a,b)=>field(a).localeCompare(field(b),'ko'));
 const f=$('field'), previous=f.value;
 f.innerHTML='<option value="all">전체 분야</option>'+fs.map(i=>'<option value="'+i+'">'+esc(field(i))+'</option>').join('');
 if(fs.some(i=>String(i)===previous))f.value=previous;
 pg=0;chosen=null;directory();
}
function cutSetup(){
 $('cutBody').onclick=e=>{
  const row=e.target.closest('tr');
  if(!row)return;
  cutPercent=Number(row.querySelector('button').dataset.p);
  renderCutoffs();params();
  $('cutBody').querySelector('[aria-pressed="true"]').focus({preventScroll:true});
 };
 $('cutMethod').onchange=()=>{renderCutoffs();params()};
 $('cutCsv').onclick=()=>csv('주저자소속_기준별_'+$('cutMethod').value+'_'+k,[
  ['기간','색인','주저자','판정','인접 범위','후보 논문','주저자 ID','기관 ID',...Object.values(sec).map(s=>s+' 논문')],
  ...cutRows().map(r=>[selected('year'),selected('index'),selected('role'),selected('cutMethod'),...r])
 ]);
}
