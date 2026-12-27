(()=>{
const el=id=>document.getElementById(id),root=document.documentElement;
function theme(t){root.dataset.theme=t;el('theme').textContent=t==='light'?'☾':'☀'}
theme(root.dataset.theme|| (matchMedia('(prefers-color-scheme:light)').matches?'light':'dark'));
el('theme').onclick=()=>{theme(root.dataset.theme==='light'?'dark':'light');try{localStorage.setItem('pulse-theme',root.dataset.theme)}catch{}};
document.addEventListener('keydown',e=>{if(e.key==='Escape') document.querySelector('.menu').open=false});
document.addEventListener('click',e=>{if(!e.target.closest('.menu'))document.querySelector('.menu').open=false});
document.querySelectorAll('.shelf img').forEach(i=>{i.onerror=()=>i.hidden=true;if(i.complete&&!i.naturalWidth)i.hidden=true});
document.querySelectorAll('nav a').forEach(a=>{if(a.pathname===location.pathname)a.setAttribute('aria-current','page')});
if(!el('network'))return;
document.querySelectorAll('.report img').forEach(i=>{i.onerror=()=>i.hidden=true;if(i.complete&&!i.naturalWidth)i.hidden=true});
let marks={},key='pp.saved.1';
try{let j=JSON.parse(localStorage.getItem(key));if(j&&typeof j==='object'&&!Array.isArray(j))marks=j}catch{}
function draw(){
 el('saved').replaceChildren();
 for(const [path,t] of Object.entries(marks)){
  if(!/^\/articles\/[A-Za-z0-9_-]+$/.test(path))continue;
  let a=document.createElement('a');a.textContent=t;a.href=path;
  let b=document.createElement('button');b.textContent='Remove';b.onclick=()=>{delete marks[path];persist()};el('saved').append(a,b)
 }
 if(!el('saved').children.length)el('saved').textContent='Use the stars to save articles here.';
 document.querySelectorAll('[data-save]').forEach(b=>{b.hidden=false;b.setAttribute('aria-pressed',String(!!marks[b.dataset.save]));b.textContent=marks[b.dataset.save]?'★':'☆'})
}
function persist(){draw();try{localStorage.setItem(key,JSON.stringify(marks))}catch{el('saved').prepend('Saved for this tab only.')}}
for(let b of document.querySelectorAll('[data-save]'))b.onclick=()=>{let path=b.dataset.save;if(marks[path])delete marks[path];else marks[path]=b.closest('.report').querySelector('h2 a,h3 a').textContent;persist()};draw();
const show=(id,t)=>el(id).textContent=t;
async function refresh(k){
 let price=k==='price',ids=price?['btc']:['fee','pool'],stamp=price?'priced':'checked';
 try{
 let r=await fetch('/api/v2/terminal/'+k,{signal:AbortSignal.timeout(7000)});if(!r.ok)throw Error();
 let d=await r.json(),time=Date.parse(d.ts),age=Date.now()-time;if(!(age>=-60000&&age<600000))throw Error();
 if(price){
 if(!(Number.isFinite(d.price)&&d.price>0))throw Error();let p='$'+Math.round(d.price).toLocaleString('en-US');show('btc','BTC '+p);show('value',p);show('change',Number.isFinite(d.change_24h_pct)?d.change_24h_pct+'% over 24 hours':'')
 }else{
 if(!(Number.isFinite(d.count)&&d.count>=0&&Number.isFinite(d.fee_high)&&d.fee_high>0))throw Error();
 let n=d.count.toLocaleString('en-US');show('waiting',n);show('pool','Pending '+n);show('fee','Fee '+d.fee_high+' sat/vB');show('fees','High priority · '+d.fee_high+' sat/vB')
 }
 show(stamp,'As of '+new Date(time).toLocaleTimeString('en-US',{timeZone:'America/New_York'})+' ET');ids.forEach(x=>el(x).classList.add('ready'))
 }catch{
 ids.forEach(x=>el(x).classList.remove('ready'));show(stamp,'Current data unavailable');if(price){show('btc','BTC —');show('value','—');show('change','')}else{show('fee','Fee —');show('pool','Pending —');show('waiting','—');show('fees','')}
 }}
function tick(){if(!document.hidden){refresh('price');refresh('mempool')}}tick();setInterval(tick,180000);document.addEventListener('visibilitychange',tick)
})();
