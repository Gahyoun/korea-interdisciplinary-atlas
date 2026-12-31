'use strict';
// 연구 노트와 방법론 페이지가 함께 쓰는 목차, 검색, 글자 크기 설정.
const $=id=>document.getElementById(id);
$('contrastBtn').onclick=()=>{$('contrastBtn').setAttribute('aria-pressed',document.body.classList.toggle('high'));dispatchEvent(new Event('restyle'))};
$('sizeBtn').onclick=()=>{const big=document.documentElement.classList.toggle('big');$('sizeBtn').setAttribute('aria-pressed',big);$('sizeBtn').textContent=big?'기본 크기':'글자 확대';dispatchEvent(new Event('restyle'))};
// Reading outline. Navigation survives both local file viewing and Pages subpaths.
const allLinks=[...$('toc').querySelectorAll('a')], links=allLinks.filter(a=>a.getAttribute('href').startsWith('#'));
const small=matchMedia('(max-width:1020px)');
function menu(open,restore=false){
 document.body.classList.toggle('rail-open',open);
 $('menu').setAttribute('aria-expanded',open);
 $('rail').inert=!open;
 $('shade').hidden=!(small.matches&&open);
 for(const el of document.querySelectorAll('#main,#top,.foot'))el.inert=small.matches&&open;
 if(restore)$('menu').focus({preventScroll:true});
 if(open&&small.matches)$('closeMenu').focus({preventScroll:true});
}
const drawer=()=>document.body.classList.contains('rail-open');
$('menu').onclick=()=>menu(!drawer());
$('closeMenu').onclick=$('shade').onclick=()=>menu(false,true);
small.onchange=()=>menu(!small.matches);
menu(!small.matches);
document.body.classList.add('ready');
function syncToc(){
 const pinned=window.scrollY+window.innerHeight>=document.documentElement.scrollHeight-3;
 let active=links.findLast(a=>document.querySelector(a.hash).getBoundingClientRect().top<=100)||links[0];
 if(pinned)active=links.find(a=>a.hash===location.hash&&document.querySelector(a.hash).getBoundingClientRect().top>=56)||links.at(-1);
 links.forEach(a=>{if(a===active)a.setAttribute('aria-current','location');else a.removeAttribute('aria-current')});
 $('where').textContent=active.querySelector('span').textContent;
}
function visit(hash){
 const target=document.getElementById(hash.slice(1));
 if(!target||!target.matches('main,header,section,details'))return;
 if(target.tagName==='DETAILS')target.open=true;
 if(small.matches&&drawer())menu(false);
 if(hash==='#top'){window.scrollTo(0,0);syncToc();return}
 target.setAttribute('tabindex','-1');
 target.focus({preventScroll:true});
 target.scrollIntoView({block:'start'});
 syncToc();
}
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',e=>{
 if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
 e.preventDefault();
 if(location.hash!==a.hash)history.pushState(null,'',a.hash);
 visit(a.hash);
}));
window.addEventListener('hashchange',()=>visit(location.hash));
window.addEventListener('scroll',syncToc,{passive:true});
function filterLinks(){
 const term=$('find').value.trim().replaceAll(' ','');
 allLinks.forEach(a=>a.hidden=!a.textContent.replaceAll(' ','').includes(term));
 $('toc').querySelectorAll('div').forEach(g=>g.hidden=!g.querySelector('a:not([hidden])'));
 $('noHits').hidden=allLinks.some(a=>!a.hidden);
}
$('find').oninput=filterLinks;
document.addEventListener('keydown',e=>{
 if(document.querySelector('dialog[open]'))return;
 if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==='k'){
  e.preventDefault();menu(true);$('find').focus();$('find').select()
 }
 if(e.key==='Escape'){
  if(e.target===$('find')&&$('find').value){e.preventDefault();$('find').value='';filterLinks()}
  else if(drawer()&&small.matches)menu(false,true);
 }
 if(e.target===$('find')&&e.key==='Enter'){
  const match=allLinks.find(a=>!a.hidden);
  if(match){$('find').value='';filterLinks();match.click()}
 }
});
