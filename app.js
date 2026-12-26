const $=s=>document.querySelector(s);
let items=[],votes={},queue=[],hist=[],busy=false;
const esc=s=>String(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const capt=i=>esc(i.title)+(i.creator?' — '+esc(i.creator):'')+(i.date?' ('+esc(i.date)+')':'')+
  ' · <a href="'+esc(i.url)+'" target="_blank" rel="noopener">'+esc(i.source)+'</a> · '+esc(i.license);
const KEY='stilla-moodswipe-votes';
let shared=null;
function post(){try{localStorage.setItem(KEY,JSON.stringify(votes))}catch(e){alert('Kaydedilemedi: tarayıcı depolaması kapalı.')}}
function loadVotes(){try{return JSON.parse(localStorage.getItem(KEY))||{}}catch(e){return {}}}
function encode(){const b=new Uint8Array(Math.ceil(items.length/8));items.forEach((i,k)=>{if(isSaved(i))b[k>>3]|=1<<(k&7)});
  return btoa(String.fromCharCode(...b)).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'')}
function decode(h){try{const r=atob(h.replace(/-/g,'+').replace(/_/g,'/'));return items.filter((i,k)=>r.charCodeAt(k>>3)>>(k&7)&1)}catch(e){return null}}
const isSaved=i=>votes[i.id]&&votes[i.id].v===1;
function counts(){
  const s=items.filter(isSaved).length;
  $('#sc').textContent=s;$('#sc2').textContent=s+' görsel';
  $('#cnt').textContent=(items.length-queue.length)+' / '+items.length;
}
function mk(i){
  const c=document.createElement('div');c.className='card';
  c.innerHTML='<img src="'+i.img+'" draggable="false" alt=""><div class="tag y">KAYDET</div><div class="tag n">GEÇ</div>';
  c._i=i;return c;
}
function render(){
  const d=$('#deck');d.querySelectorAll('.card').forEach(c=>c.remove());
  queue.slice(0,3).reverse().forEach(i=>d.appendChild(mk(i)));
  const top=queue[0];
  $('#done').style.display=top?'none':'flex';
  $('#cap').innerHTML=top?capt(top):'';
  counts();
  const cs=d.querySelectorAll('.card');if(cs.length)drag(cs[cs.length-1]);
  queue.slice(3,6).forEach(i=>{new Image().src=i.img});
}
function fly(c,dir){
  if(busy)return;busy=true;const i=c._i;
  c.style.transition='transform .28s ease-out,opacity .28s';
  c.style.transform='translate('+dir*innerWidth*1.2+'px,-40px) rotate('+dir*24+'deg)';
  c.style.opacity=0;
  const v=dir>0?1:0;votes[i.id]={v,t:Date.now()};post(i.id,v);
  hist.push(i);queue.shift();
  setTimeout(()=>{busy=false;render()},240);
}
function drag(c){
  let sx=0,sy=0,dx=0,dy=0,on=false;
  const y=c.querySelector('.y'),n=c.querySelector('.n');
  c.onpointerdown=e=>{if(busy)return;on=true;sx=e.clientX;sy=e.clientY;dx=dy=0;c.setPointerCapture(e.pointerId);c.style.transition='none'};
  c.onpointermove=e=>{
    if(!on)return;dx=e.clientX-sx;dy=e.clientY-sy;
    c.style.transform='translate('+dx+'px,'+dy*.4+'px) rotate('+dx/22+'deg)';
    y.style.opacity=Math.max(0,Math.min(1,dx/90));n.style.opacity=Math.max(0,Math.min(1,-dx/90));
  };
  c.onpointerup=c.onpointercancel=()=>{
    if(!on)return;on=false;
    const th=Math.min(120,innerWidth*.22);
    if(Math.abs(dx)>th)fly(c,dx>0?1:-1);
    else{c.style.transition='transform .22s';c.style.transform='';y.style.opacity=n.style.opacity=0}
  };
}
const act=d=>{const cs=document.querySelectorAll('#deck .card');if(cs.length)fly(cs[cs.length-1],d)};
function undo(){
  if(busy||!hist.length)return;
  const i=hist.pop();delete votes[i.id];post(i.id,null);queue.unshift(i);render();
}
$('#by').onclick=()=>act(1);$('#bn').onclick=()=>act(-1);$('#bu').onclick=undo;
addEventListener('keydown',e=>{
  if($('#view').style.display==='flex'){if(e.key==='Escape')$('#view').style.display='none';return}
  if($('#saved').style.display==='block'){if(e.key==='Escape')$('#close').click();return}
  if(e.key==='ArrowRight')act(1);else if(e.key==='ArrowLeft')act(-1);else if(e.key==='z'||e.key==='Backspace')undo();
});
function openSaved(){
  const s=shared||items.filter(isSaved).sort((a,b)=>(votes[b.id].t||0)-(votes[a.id].t||0));
  $('#grid').innerHTML=s.map(i=>'<figure data-id="'+i.id+'"><img loading="lazy" src="'+i.thumb+'" alt="">'+(shared?'':'<button title="Kaldır">✕</button>')+'</figure>').join('');
  $('#empty').style.display=s.length?'none':'block';
  counts();
  if(shared)$('#sc2').textContent='Paylaşılan seçim · '+s.length+' görsel';
  $('#share').style.display=shared||!s.length?'none':'';
  $('#saved').style.display='block';
}
function start(){queue=items.filter(i=>!votes[i.id]);hist=[];render()}
$('#open').onclick=openSaved;
$('#close').onclick=()=>{if(shared){shared=null;history.replaceState(null,'',location.pathname)}$('#saved').style.display='none';start()};
$('#share').onclick=async()=>{
  const u=location.origin+location.pathname+'#s='+encode();
  try{await navigator.clipboard.writeText(u);$('#share').textContent='Link kopyalandı'}catch(e){prompt('Linki kopyala',u)}
  setTimeout(()=>{$('#share').textContent='Paylaş'},1800);
};
$('#grid').onclick=e=>{
  const f=e.target.closest('figure');if(!f)return;
  const i=items.find(x=>x.id===f.dataset.id);
  if(e.target.tagName==='BUTTON'){delete votes[i.id];post();f.remove();counts();return}
  $('#view img').src=i.img;$('#view div').innerHTML=capt(i);$('#view').style.display='flex';
};
$('#view').onclick=e=>{if(e.target.tagName!=='A')$('#view').style.display='none'};
(async()=>{
  items=await fetch('items.json').then(r=>r.json());votes=loadVotes();
  const m=location.hash.match(/^#s=(.+)/);
  if(m)shared=decode(m[1]);
  start();if(shared)openSaved();
})();
