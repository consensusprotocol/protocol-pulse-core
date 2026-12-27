// Private archive. No network transport, share action, forecast, or sales conversion.
(() => {
'use strict';
const DATA=JSON.parse(document.getElementById('archive-data').textContent);
const el=id=>document.getElementById(id);const c=el('race'),ctx=c.getContext('2d');const books=DATA.books;
const images=books.map(b=>{let im=new Image();im.src='data:image/jpeg;base64,'+b.cover;return im});
const dates=DATA.dates;
const history=new Map();for(const r of DATA.history){const k=r.asin+'|'+r.ts.slice(0,10);const p=history.get(k);if(!p||p.ts<r.ts)history.set(k,r)}
let dark=false,step=dates.length-1,timer=null,mobile=false;
const dateLabel=d=>new Date(d+'T12:00:00Z').toLocaleDateString('en-US',{month:'short',day:'numeric',timeZone:'UTC'});
const value=(i,j)=>{if(books[i].status!=='archived_unqualified')return null;const v=history.get(books[i].asin+'|'+dates[j])?.bsr;return Number.isFinite(v)&&v>0?v:null};
function layout(){mobile=innerWidth<680;c.width=mobile?760:1500;c.height=mobile?1200:900}
function line(x1,y1,x2,y2,col,w=1,dash=[]){ctx.strokeStyle=col;ctx.lineWidth=w;ctx.setLineDash(dash);ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();ctx.setLineDash([])}
function txt(s,x,y,size=20,font='Space',col=ink,align='left'){ctx.fillStyle=col;ctx.font=(font==='Space'?'600 ':'')+size+'px '+font;ctx.textAlign=align;ctx.textBaseline='alphabetic';ctx.fillText(s,x,y)}
function path(p,col,w=1){ctx.beginPath();p.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.strokeStyle=col;ctx.lineWidth=w;ctx.lineJoin='round';ctx.lineCap='round';ctx.stroke()}
function cover(i,x,y,h,angle=0){const im=images[i];if(!im.complete||!im.naturalWidth)return;let w=h*im.naturalWidth/im.naturalHeight;ctx.save();ctx.translate(x,y);ctx.rotate(angle);ctx.shadowColor=dark?'#0009':'#4c3a2c35';ctx.shadowBlur=12;ctx.shadowOffsetX=3;ctx.shadowOffsetY=5;ctx.fillStyle='#fff';ctx.fillRect(-w/2,-h/2,w,h);ctx.drawImage(im,-w/2,-h/2,w,h);ctx.shadowColor='transparent';ctx.strokeStyle=dark?'#d8cbaf33':'#30271b22';ctx.strokeRect(-w/2,-h/2,w,h);ctx.restore()}
function pulse(x,y){path([[x,y],[x+18,y],[x+23,y-6],[x+31,y+7],[x+43,y-22],[x+53,y+23],[x+62,y-8],[x+71,y],[x+88,y]],orange,3)}
let ink,paper,muted,orange,grid;
function draw(){
 dark=document.documentElement.dataset.theme!=='light';
 const colors=dark?['#f19d54','','','#9dc6ff','#9fd5b2','#f1cad3']:['#984c13','','','#295685','#1a6843','#904455'];
 el('range').setAttribute('aria-valuetext',dateLabel(dates[step])+' 2026');
 ink=dark?'#f3efdf':'#182c23';paper=dark?'#102019':'#f5efe1';muted=dark?'#a9b8aa':'#5b5346';orange=dark?'#edab60':'#904108';grid=dark?'#283c31':'#e4dbca';
 const W=c.width,H=c.height;ctx.fillStyle=paper;ctx.fillRect(0,0,W,H);
 for(let x=20;x<W;x+=24)line(x,0,x,H,grid,.65);for(let y=20;y<H;y+=24)line(0,y,W,y,grid,.65);
 const margin=mobile?40:55;const gx=mobile?85:92, xEnd=mobile?540:880, shelf=mobile?635:940, top=mobile?195:220, bottom=mobile?680:735;
 pulse(margin,48);txt('PROTOCOL PULSE',margin+102,55,19,'Space',ink);
 txt('The Reading Race',margin,128,mobile?65:77,'Caveat');line(margin+6,140,margin+(mobile?425:500),136,orange,3);
 const badge='ARCHIVE • UNVERIFIED SOURCE';txt(badge,W-margin,55,mobile?16:19,'Space',orange,'right');
 const d=dateLabel(dates[step]);txt(d+' · 2026',W-margin,89,19,'Space',muted,'right');
 txt('Recorded bestseller rank • not unit sales',margin,166,mobile?20:23,'Fraunces',ink);
 const scaleY=v=>top+(Math.max(2,Math.min(7,Math.log10(v)))-2)/5*(bottom-top);
 const scaleX=j=>gx+(xEnd-gx)*j/(dates.length-1);
 const ticks=[100,1000,10000,100000,1000000,10000000];
 for(let v of ticks){let y=scaleY(v);line(gx,y,xEnd+22,y,muted,.6,[3,7]);txt(v>=1000000?(v/1000000)+'m':v>=1000?(v/1000)+'k':String(v),gx-12,y+6,20,'Caveat',muted,'right')}
 line(gx,top-10,gx,bottom+12,ink,1.6);line(gx,bottom+12,xEnd+25,bottom+12,ink,1.6);
 for(let j=0;j<dates.length;j+=mobile?4:2){const x=scaleX(j);line(x,bottom+12,x,bottom+20,ink,1);txt(dateLabel(dates[j]),x,bottom+43,mobile?16:19,'Caveat',muted,'center')}
 const currentX=scaleX(step);line(currentX,top-15,currentX,bottom+12,orange,1,[4,5]);
 let current=books.map((b,i)=>({i,v:value(i,step)})).filter(x=>x.v!==null);
 for(let i=0;i<books.length;i++){let last=null;for(let j=0;j<=step;j++){let v=value(i,j);if(v===null){last=null;continue}let pt=[scaleX(j),scaleY(v)];if(last)path([last,pt],colors[i],2.2);last=pt}}
 current.sort((a,b)=>a.v-b.v);
 let markerH=mobile?78:88;let lanes=current.map(z=>({...z,y:scaleY(z.v),pos:scaleY(z.v)}));
 const spacing=markerH+9;for(let i=1;i<lanes.length;i++)lanes[i].pos=Math.max(lanes[i].pos,lanes[i-1].pos+spacing);
 if(lanes.length&&lanes.at(-1).pos>bottom) {lanes.at(-1).pos=bottom;for(let i=lanes.length-2;i>=0;i--)lanes[i].pos=Math.min(lanes[i].pos,lanes[i+1].pos-spacing)}
 if(lanes[0]?.pos<top) {const shift=top-lanes[0].pos;lanes.forEach(z=>z.pos+=shift)}
 for(let z of lanes){const mx=Math.min(shelf,currentX+70);line(currentX,z.y,mx-23,z.pos,muted,1,[3,4]);ctx.beginPath();ctx.arc(currentX,z.y,4,0,Math.PI*2);ctx.fillStyle=colors[z.i];ctx.fill();cover(z.i,mx,z.pos,markerH,(z.i%2?.035:-.035));}
 let rx=mobile?margin:1030, ry=mobile?807:215; if(!mobile)line(1008,198,1008,790,muted,1);
 txt('Recorded observations',rx,ry,35,'Caveat',ink);line(rx,ry+8,rx+(mobile?225:240),ry+5,orange,2);
 const list=books.map((b,i)=>({i,v:value(i,step)}));
 const rowH=mobile?48:87;
 list.forEach((z,k)=>{
  const y=ry+32+k*rowH; const b=books[z.i];const imgH=mobile?37:57;
  cover(z.i,rx+23,y+imgH/2-4,imgH,0);
  txt(b.title.length>31?b.title.slice(0,28)+'…':b.title,rx+53,y+18,mobile?20:20,'Fraunces',ink);
  if(!mobile)txt(b.author.length>35?b.author.slice(0,32)+'…':b.author,rx+53,y+43,15,'Space',muted);
  let label=z.v===null?'—':Number(z.v).toLocaleString('en-US');
  txt(label,W-margin,y+20,mobile?19:22,'Space',ink,'right');
  line(rx,y+rowH-8,W-margin,y+rowH-8,grid,1);
 });
 let foot=H-34;line(margin,foot-40,W-margin,foot-40,muted,1);
 let note='Archive preview · rank category and format unverified.';
 if(mobile)note='Archive only · comparability unverified.';
 txt(note,margin,foot-12,mobile?27:31,'Caveat',orange);
 txt('PROTOCOLPULSE.IO  •  HISTORICAL RECORDS',W-margin,foot+13,mobile?15:16,'Space',muted,'right');
 el('when').textContent=dateLabel(dates[step]);
 el('summary').textContent=dateLabel(dates[step])+' • '+books.map((b,i)=>b.title+': '+(value(i,step)?.toLocaleString('en-US')??'unavailable')).join('; ');
}

function stop() {
 clearInterval(timer);timer=null;
 el('play').textContent='Replay';
}
el('range').oninput=e=>{stop();step=Number(e.target.value);draw()};
el('play').onclick=()=>{
 if(timer){stop();return}
 step=0;el('range').value=step;draw();el('play').textContent='Pause';
 timer=setInterval(()=>{
   step++;el('range').value=step;draw();
   if(step>=dates.length-1)stop()
 },650);
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
new MutationObserver(draw).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
window.addEventListener('resize',()=>{layout();draw()});
layout();draw();
Promise.allSettled([...images.map(i=>i.decode()),...['42px Caveat','600 17px Space','20px Fraunces'].map(f=>document.fonts.load(f))]).then(draw);
})();
