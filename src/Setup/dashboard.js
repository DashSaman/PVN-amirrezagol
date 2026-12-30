'use strict';
const $ = id => document.getElementById(id);
const demo = document.body.hasAttribute('data-demo');
const icons = {
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  network:'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M12 8v4M6 16v-4h12v4',
  server:'M4 3h16a1 1 0 0 1 1 1v6H3V4a1 1 0 0 1 1-1zM3 14h18v6a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1zM7 6.5h.3M7 17.5h.3',
  link:'M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7L12 5M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7L12 19',
  shield:'M12 2 3.5 5v6c0 5 4 9 8.5 11 4.5-2 8.5-6 8.5-11V5z M8 12l3 3 5-6',
  plus:'M12 5v14M5 12h14',close:'M6 6l12 12M6 18 18 6',check:'m4 12 5 5L20 6',
  menu:'M3 5h18M3 12h18M3 19h18',arrow:'M20 12H4m7-7-7 7 7 7',
  chart:'M2 12h5l3-8 4 16 3-8h5',down:'m6 9 6 6 6-6',
  refresh:'M20 6v5h-5M4 18v-5h5M20 11a8 8 0 0 0-14-5M4 13a8 8 0 0 0 14 5',
  help:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M9 9a3 3 0 1 1 5 2c-1 1-2 1-2 3M12 17h.1',
  sun:'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.5 1.5M18.5 18.5 20 20M4 20l1.5-1.5M18.5 5.5 20 4',
  moon:'M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10Z',
  lock:'M6 10V7a6 6 0 0 1 12 0v3M5 10h14v11H5zM12 14v3',
  sliders:'M3 7h3m4 0h11M3 17h11m4 0h3M10 7a2 2 0 1 1-4 0 2 2 0 0 1 4 0M18 17a2 2 0 1 1-4 0 2 2 0 0 1 4 0',
  wand:'m3 21 3-3L17 7l-3-3L3 15v6M4 3v4M2 5h4m12 9v6m-3-3h6',
  globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
  copy:'M9 9h12v12H9zM5 15H3V3h12v2',layers:'m2 7 10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
  clock:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 6v6l4 2',
  play:'M6 4v16l14-8z',eye:'M2 12q10-16 20 0-10 16-20 0M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  trend:'M3 17 10 10l4 4 7-8m-6 0h6v6', info:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v5M12 7h.1',
  list:'M8 5h13M8 12h13M8 19h13M3 5h.1M3 12h.1M3 19h.1',
  trash:'M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7m4-7v7',
  bolt:'M13 2 4 14h7l-1 8 10-13h-8z',chevron:'m14 6-6 6 6 6',
  transfer:'M8 4v16l-5-5m13 5V4l5 5',switch:'M3 6h4l10 12h4m-3 3 3-3-3-3M3 18h4l3-4m4-5 3-3h4m-3-3 3 3-3 3'
};
function icon(key) {
  return `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[key] || icons.info}"/></svg>`;
}
function decorate(parent=document) {
  parent.querySelectorAll('i[data-icon]').forEach(i=>i.innerHTML=icon(i.dataset.icon));
}
const esc = value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fa = n => Number(n).toLocaleString('fa-IR',{maximumFractionDigits:1});
const policies={'best-path':'بهترین مسیر','active-standby':'اصلی و پشتیبان','active-active':'تقسیم وزنی'};
const pages={home:'داشبورد',links:'تونل‌ها',nodes:'سرورها',cluster:'کلاستر خروجی',ingress:'کلاستر ایران'};
const colors=['blue','orange','purple','pink','aqua'];
const samples=[
  ['فرانکفورت','DE','203.0.113.11',72,2.1,14.2,28,44],
  ['هلسینکی','FI','203.0.113.12',89,3.8,6.7,36,51],
  ['استانبول','TR','203.0.113.13',48,1.3,9.3,19,39],
  ['نورنبِرگ','DE','203.0.113.14',81,2.4,0,15,32],
  ['آمستردام','NL','203.0.113.15',94,3.5,4.6,31,43]
].map(([name,cc,host,rtt,jitter,rate,cpu,ram],i)=>({name,cc,host,rtt,jitter,rate,cpu,ram,color:colors[i],up:true}));
const iran={name:'تهران',cc:'IR',host:'192.0.2.10',cpu:34,ram:46};
let page='home', listing=false, filter='all', plans=[], session='', testResult=null;
let splitShare=50, strategy='active-standby', failed=false, clockText='',toastTimer;
function notify(msg) {
  clearTimeout(toastTimer);
  $('toast').textContent=msg;
  $('toast').hidden=false;
  toastTimer=setTimeout(()=>$('toast').hidden=true,3600);
}
function flag(code) {
  const name=['IR','DE','FI','TR','NL','US','FR','GB','CA'].includes(code)?code:'XX';
  return `<span class="flag ${name}" aria-hidden="true">${name==='XX'?icon('globe'):''}</span>`;
}
function modal(title,body) {
  $('detailTitle').textContent=title;
  $('detailBody').innerHTML=body;
  if(!$('detail').open) $('detail').showModal();
}
function direct(key,body={}) {
  if(demo) throw new Error('عملیات شبکه در پیش‌نمایش غیرفعال است.');
  return fetch('/action',{method:'POST',headers:{'Content-Type':'application/json','X-Session':session},
    body:JSON.stringify({op:key,...body}),cache:'no-store'}).then(async response=>{
      const data=await response.json();
      if(response.status===401){lockScreen('نشست شما تمام شد. دوباره وارد شوید.');location.reload()}
      if(!response.ok) throw new Error(data.error||'درخواست انجام نشد. دوباره بررسی کنید.');
      return data;
    });
}
function updateRates(){
  const share=failed?0:strategy==='active-active'?splitShare:100;
  samples[0].rate=Number((14.2*share/100).toFixed(1));
  samples[3].rate=Number((14.2-samples[0].rate).toFixed(1));
}
function clusterMembers() {
  const de=samples.filter(n=>n.cc==='DE');
  if(failed) return [de[1]];
  if(strategy==='active-active') return de;
  if(strategy==='best-path') return [de.reduce((a,b)=>a.rtt<=b.rtt?a:b)];
  return [de[0]];
}
function state(n) {
  if(!n.up) return 'قطع';
  if(n.cc==='DE'&&!clusterMembers().includes(n)) return 'پشتیبان';
  return 'فعال';
}
function health(label) {
  const cl=label==='قطع'?'red':label==='پشتیبان'?'gold':label==='فعال'?'green':'muted';
  return `<span class="health ${cl}"><span class="dot"></span>${esc(label)}</span>`;
}
function metric(label,value,suffix,key,tint) {
  return `<article class="metric ${tint}"><div><p>${label}</p><strong dir="ltr">${value} <small>${suffix}</small></strong></div><i>${icon(key)}</i></article>`;
}
function series(color,seed) {
  const pts=Array.from({length:39},(_,i)=>[i*5,Math.round(30+7*Math.cos(i*.47+seed)+4*Math.sin(i*.87)+Math.sin(i*3+seed)*3+(i%11===6?-12:0))]);
  const d=pts.map(([x,y],i)=>(i?'L':'M')+x+' '+y).join(' ');
  return `<svg class="spark" viewBox="0 0 190 55" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="fade${seed}" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".35"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs><path d="${d} V55 H0Z" fill="url(#fade${seed})"/><path d="${d}" fill="none" stroke="${color}" stroke-width="2.2" stroke-linejoin="round"/></svg>`;
}
function mapView(rows) {
  const count=rows.length;
  const wires=rows.map((n,i)=>{
    const y=100*(i+.5)/count;
    const dest=count===1?50:34+32*i/(count-1);
    const d=`M0 ${y} C37 ${y} 61 ${dest} 100 ${dest}`;
    return `<g class="${n.color} ${!n.up?'broken':state(n)==='پشتیبان'?'idle':''}"><path class="cable" d="${d}"/><path class="pulse" d="${d}"/></g>`;
  }).join('');
  return `<div class="topology">
    <div class="foreign">${rows.map(n=>`<button class="peer ${n.color} ${!n.up?'broken':''}" data-node="${samples.indexOf(n)}">
      ${flag(n.cc)}<span class="peerName"><b>${n.name}</b><bdi>${n.host}</bdi></span>
      <span class="quality"><bdi>${n.up?n.rtt+' ms':'Timeout'}</bdi><small>${state(n)==='فعال'?'<bdi>↓ '+n.rate+' MB/s</bdi>':state(n)}</small></span><i class="led"></i></button>`).join('')}</div>
    <svg class="wires" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${wires}</svg>
    <button class="hub" data-node="-1"><span class="hubName">${flag('IR')}<span><b>سرور ایران</b><small>تهران</small></span></span><bdi>${iran.host}</bdi>
      ${series('#36d8ab',3)}<span class="hubStats"><span>دریافت<bdi>↓ ${(samples.reduce((a,n)=>a+n.rate,0)).toFixed(1)} MB/s</bdi></span><span>ارسال<bdi>↑ 8.2 MB/s</bdi></span></span></button>
  </div>`;
}
function table(rows,resources=false) {
  return `<div class="tableWrap"><table><thead><tr><th>سرور</th><th>وضعیت</th>${resources?'<th>پردازنده</th><th>حافظه</th>':'<th>تأخیر</th><th>جیتر</th><th>دریافت</th>'}<th>جزئیات</th></tr></thead><tbody>${rows.map(n=>`<tr><td><span class="nodeName">${flag(n.cc)}${n.name}</span></td><td>${health(n===iran?'فعال':state(n))}</td>${resources?`<td>${fa(n.cpu)}٪</td><td>${fa(n.ram)}٪</td>`:`<td dir="ltr">${n.up?n.rtt+' ms':'—'}</td><td dir="ltr">${n.up?n.jitter+' ms':'—'}</td><td dir="ltr">${n.rate} MB/s</td>`}<td><button class="plain" data-node="${samples.indexOf(n)}">مشاهده ${icon('chevron')}</button></td></tr>`).join('')}</tbody></table></div>`;
}
function clusterPanel() {
  const members=clusterMembers();
  const options=Object.entries(policies).map(([id,name])=>`<option value="${id}" ${strategy===id?'selected':''}>${name}</option>`).join('');
  return `<section class="block poolCard"><div class="blockHead"><h2>${icon('network')}کلاستر آلمان</h2><span class="pill">${failed?'۱ از ۲ سالم':'۲ از ۲ سالم'}</span>${page==='cluster'?'<span class="pill push">نمونهٔ تعاملی</span>':`<button class="plain push" data-page="cluster">مدیریت کلاستر ${icon('chevron')}</button>`}</div>
    <div class="poolLine"><div class="pools">${[samples[0],samples[3]].map(n=>`<button data-node="${samples.indexOf(n)}" class="clusterNode">${flag('DE')}${n.name}${health(state(n))}</button>`).join('')}</div>
    <span>${policies[strategy]}</span><bdi>127.0.0.1:19200</bdi></div>
    ${page==='cluster'?`<div class="lab"><h3>آزمایش در نمونه</h3><label>روش انتخاب مسیر<select id="simMode">${options}</select></label>
    ${strategy==='active-active'?`<label>وزن فرانکفورت و نورنبرگ<select id="share">${[20,30,40,50,60,70,80].map(n=>`<option value="${n}" ${splitShare===n?'selected':''}>${fa(n)} به ${fa(100-n)}</option>`).join('')}</select></label>`:''}
    <button class="secondary" id="simulate">${failed?'بازگرداندن مسیر اصلی':'شبیه‌سازی قطع فرانکفورت'}</button>
    <p role="status">اتصال‌های جدید از ${members.map(n=>n.name).join(' و ')} عبور می‌کنند. ${failed?'مسیر فرانکفورت از دسترس خارج است.':'هر دو مسیر سالم‌اند.'}</p>
    ${strategy==='active-active'&&!failed?'<p>وزن‌ها سهم تقریبی اتصال‌های جدید را تعیین می‌کنند. سرعت واقعی به حجم هر اتصال هم بستگی دارد.</p>':''}
    <p>این تغییر فقط در پیش‌نمایش است. تعویض مسیر برای اتصال‌های جدید انجام می‌شود و ممکن است نشست قبلی در خرابی فیزیکی قطع شود.</p></div>`:''}</section>`;
}
function previewDashboard() {
  const up=samples.filter(n=>n.up);
  const average=Math.round(up.reduce((a,n)=>a+n.rtt,0)/up.length);
  const speed=samples.reduce((a,n)=>a+n.rate,0).toFixed(1);
  const stats=`<div class="stats">${metric('سرورهای آنلاین',fa(up.length+1),'از ۶','server','mint')}${metric('مسیرهای سالم',fa(up.length),'از ۵','link','blue')}${metric('میانگین تأخیر',average,'ms','chart','purple')}${metric('نرخ دریافت',speed,'MB/s','transfer','orange')}</div>`;
  if(page==='cluster')return clusterPanel()+`<section class="block"><h2>مسیرهای خروجی آلمان</h2>${table([samples[0],samples[3]])}<button class="primary" data-create="pool">${icon('plus')}ساخت کلاستر</button></section>`;
  if(page==='nodes')return `<section class="block"><div class="blockHead"><h2>وضعیت منابع سرورها</h2><span class="pill">نمونه</span></div>${table([iran,...samples],true)}</section>`;
  if(page==='links')return `<section class="block"><h2>مسیرهای خروجی از تهران</h2>${table(samples)}</section>`;
  const rows=samples.filter(n=>filter==='all'||(filter==='up'?n.up:n.cc===filter));
  return stats+`<section class="block network">
    <div class="blockHead"><h2>نقشهٔ تونل‌ها</h2>
      <div class="filters"><select id="scope" aria-label="فیلتر مسیرها">${[['all','همهٔ مسیرها'],['up','مسیرهای سالم'],['DE','آلمان'],['FI','فنلاند'],['TR','ترکیه'],['NL','هلند']].map(([k,v])=>`<option ${filter===k?'selected':''} value="${k}">${v}</option>`).join('')}</select>
      <div class="seg"><button data-view="map" aria-label="نمای نقشه" aria-pressed="${!listing}">${icon('network')}</button><button data-view="list" aria-label="نمای فهرست" aria-pressed="${listing}">${icon('list')}</button></div></div>
    </div>
    ${listing?table(rows):mapView(rows)}
    <div class="legend"><span><i class="dot"></i>فعال</span><span><i class="dot gold"></i>پشتیبان</span><span><i class="dot red"></i>قطع</span><small>داده‌های نمونه</small></div>
  </section>`+clusterPanel();
}
const observations=new Map();
let displayedPlan='';
function recordObservation(id,report){
  const prev=observations.get(id);
  const elapsed=report.checked-prev?.checked;
  const speed=k=>elapsed>0&&elapsed<=60&&Number.isSafeInteger(report[k])&&Number.isSafeInteger(prev[k])&&report[k]>=prev[k]?
    (report[k]-prev[k])/elapsed/1e6:null;
  const incoming=speed('down'), outgoing=speed('up');
  const history=incoming===null?[]:[...(prev.history||[]).slice(-29),incoming];
  const sample={...report,time:new Date().toLocaleTimeString('fa-IR'),incoming,outgoing,history};
  observations.set(id,sample);
  displayedPlan=id;
  return sample;
}
function rateText(rate){
  return Number.isFinite(rate)?(rate<1?(rate*1000).toFixed(1)+' kB/s':rate.toFixed(2)+' MB/s'):'—';
}
function liveStats(obs){
  if(!obs||!Number.isFinite(obs.connections))return '';
  const trend=obs.history||[], high=Math.max(0.001,...trend);
  const points=trend.map((v,i)=>`${190*i/Math.max(1,trend.length-1)},${50-v/high*44}`).join(' ');
  return `<div class="flow">
    <div><small>اتصال باز</small><strong>${fa(obs.connections)}</strong></div>
    <div><small>تغییر مسیر</small><strong>${Number.isFinite(obs.switches)?fa(obs.switches):'—'}</strong></div>
    <div><small>دریافت</small><bdi>${rateText(obs.incoming)}</bdi></div>
    <div><small>ارسال</small><bdi>${rateText(obs.outgoing)}</bdi></div>
    ${trend.length>1?`<svg role="img" aria-label="نرخ دریافت در ${fa(trend.length)} نمونهٔ اخیر" viewBox="0 0 190 55" class="spark" preserveAspectRatio="none"><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="2.4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></svg>`:''}
  </div>`;
}
function savedMap(list){
  const plan=list.find(p=>p.id===displayedPlan)||list[0];
  const sites=plan.topology.sites,ids=Object.keys(sites).filter(s=>s!=='edge');
  const obs=observations.get(plan.id);
  const known=obs&&obs.paths?.length===ids.length;
  const unit=v=>Number.isFinite(v)?Number(v).toFixed(1)+' ms':'—';
  const country=plan.topology.country==='XX'?(obs?.country||'XX'):plan.topology.country;
  const states={healthy:'سالم',down:'قطع',probing:'در حال بررسی',degraded:'ناپایدار',unknown:'نامشخص'};
  const rows=ids.map((k,i)=>{
    const data=known?obs.paths[i]:null, selected=data&&data.id===obs.selected;
    const label=data?(states[data.state]||'نامشخص'):'بدون نمونه';
    const color=data?(data.state==='healthy'?colors[i]:'pink'):'unread';
    return {i,data,label,selected,color,host:sites[k].host};
  });
  const wires=rows.map(({i,color,data})=>{
    const from=100*(i+.5)/ids.length, to=ids.length===1?50:34+32*i/(ids.length-1);
    const d=`M0 ${from} C37 ${from} 61 ${to} 100 ${to}`;
    return `<g class="${color} ${data?.state==='healthy'?'':'idle'}"><path class="cable" d="${d}"/></g>`;
  }).join('');
  return `<section class="block network">
    <div class="blockHead"><h2>نقشهٔ تونل</h2><span class="pill">${known?'آخرین نمونه · '+esc(obs.time):'طرح ذخیره‌شده'}</span>
      ${list.length>1?`<select class="planSwitch" id="planSwitch" aria-label="انتخاب طرح">${list.map(p=>`<option dir="ltr" value="${esc(p.id)}" ${p===plan?'selected':''}>${esc(p.topology.sites.edge.host)} · ${Number(p.port)}</option>`).join('')}</select>`:''}</div>
    <div class="topology measured">
      <div class="foreign">${rows.map(({i,data,label,selected,color,host})=>`<button class="peer ${color}" data-resume="${esc(plan.id)}" aria-label="بررسی طرح، خروجی ${fa(i+1)}، ${esc(host)}">
        ${flag(country)}<span class="peerName"><b>خروجی ${fa(i+1)}${selected?' · منتخب':''}</b><bdi>${esc(host)}</bdi></span>
        <span class="quality"><bdi>${data?unit(data.rtt):esc(label)}</bdi><small>${data?esc(label)+' · <bdi>'+unit(data.jitter)+'</bdi>':ids.length>1&&plan.topology.mode==='active-active'?'وزن '+fa(plan.topology.weights[i]):'بررسی و ادامه'}</small></span><i class="led"></i></button>`).join('')}</div>
      <svg class="wires" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${wires}</svg>
      <button class="hub" data-resume="${esc(plan.id)}"><span class="hubName">${flag('IR')}<span><b>سرور ایران</b><small>${ids.length>1?esc(policies[plan.topology.mode]):'تونل ساده'}</small></span></span>
        <bdi>${esc(sites.edge.host)}</bdi><span class="localEndpoint">SOCKS5<bdi>127.0.0.1:${Number(plan.port)}</bdi></span></button>
    </div>
    ${liveStats(obs)}
    <div class="mapFoot"><small>${known?'اعداد هر مسیر به‌ترتیب تأخیر و جیتر در زمان نمونه‌گیری هستند.':'نقشه از روی طرح ساخته شده است. وضعیت را با اتصال به سرورها بررسی کنید.'}</small><button class="plain" data-resume="${esc(plan.id)}">بررسی و ادامه ${icon('chevron')}</button></div>
  </section>`;
}
function nodeInventory(list,unique){
  return `<section class="block"><h2>سرورهای ثبت‌شده</h2><p>برای خواندن وضعیت هر مسیر، طرح آن را انتخاب کنید.</p>${Array.from(unique,host=>{
    const related=list.filter(p=>Object.values(p.topology.sites).some(site=>site.host===host));
    return `<div class="plan">${icon('server')}<bdi>${esc(host)}</bdi><div class="destinations">${related.map(p=>`<button class="secondary" data-resume="${esc(p.id)}">${p.topology.sites.edge.host===host?'ایران':'خروجی'} · ${Number(p.port)} ${icon('chevron')}</button>`).join('')}</div></div>`;
  }).join('')}</section>`;
}
function localDashboard(){
  if(!session) return '<div class="block empty"><h2>مدیریت تونل‌ها</h2><p>برای مشاهدهٔ طرح‌های این حساب، کد محلی را وارد کنید.</p><button class="primary" id="enter">ورود به پنل</button></div>';
  const list=plans.filter(plan=>page!=='cluster'||Object.keys(plan.topology.sites).length>2);
  if(!list.length&&selectedRows().length)return '';
  if(!list.length) return pvFirstRun(page);
  const unique=new Set(list.flatMap(p=>Object.values(p.topology.sites).map(v=>v.host)));
  if(page==='nodes')return nodeInventory(list,unique);
  return `<div class="stats">${metric('طرح ذخیره‌شده',fa(list.length),'','layers','mint')}${metric('سرور مجزا',fa(unique.size),'','server','blue')}${metric('کلاستر',fa(list.filter(p=>Object.keys(p.topology.sites).length>2).length),'','network','purple')}${metric('آزمون این نشست',testResult?testResult.rtt:'—',testResult?'ms':'','chart','orange')}</div>
    ${page==='home'||page==='cluster'?savedMap(list):''}
    <section class="block"><h2>${page==='links'?'طرح‌های ذخیره‌شده':page==='cluster'?'کلاسترهای ذخیره‌شده':'طرح‌های این پنل'}</h2><p>هر طرح قبل از شروع نصب ذخیره می‌شود. برای دیدن وضعیت فعلی، هویت سرورها را دوباره بررسی کنید.</p>
    ${list.map(plan=>{
      const sites=plan.topology.sites;
      const measured=testResult?.id===plan.id;
      return `<div class="plan"><div><bdi>${esc(sites.edge.host)}</bdi><small>سرور ایران · <bdi>127.0.0.1:${Number(plan.port)}</bdi></small></div>${icon('link')}<div>${Object.values(sites).slice(1).map(n=>'<bdi>'+esc(n.host)+'</bdi>').join('')}<small>${esc(policies[plan.topology.mode])} · ${measured?'آخرین آزمون موفق · <bdi>'+Number(testResult.rtt)+' ms</bdi>':'نیازمند بررسی'}</small></div><button class="secondary" data-resume="${esc(plan.id)}">بررسی و ادامه</button></div>`;
    }).join('')}</section>`;
}
function render() {
  $('pageTitle').textContent=pages[page];
  document.querySelectorAll('#menu button').forEach(el=>el.setAttribute('aria-current',el.dataset.page===page?'page':'false'));
  $('dashboard').innerHTML=page==='ingress'&&(demo||session)?ingressPage():demo?previewDashboard():((session?legacyPanel():'')+localDashboard());
  $('modeLabel').textContent=demo?'نسخهٔ نمایشی':session?'پنل لینوکس':'ورود';
  $('new').lastChild.textContent=page==='cluster'?'کلاستر جدید':'تونل جدید';
  $('refresh').disabled=!demo&&!session;
}
function toggleNav(on) {
  $('nav').classList.toggle('open',on);
  $('hamburger').setAttribute('aria-expanded',String(on));
  $('shade').hidden=!on;
}
function showNode(index){
  const n=index===-1?iran:samples[index];
  if(!n) return;
  modal(n.name,`<div class="fields"><p>وضعیت نمونه</p><bdi>${n.host}</bdi><p>پردازنده</p><bdi>${n.cpu}%</bdi><p>حافظه</p><bdi>${n.ram}%</bdi>${n!==iran?`<p>وضعیت مسیر</p>${health(state(n))}<p>زمان رفت‌وبرگشت</p><bdi>${n.up?n.rtt+' ms':'Timeout'}</bdi><p>جیتر</p><bdi>${n.up?n.jitter+' ms':'—'}</bdi><p>نوع ارتباط</p><bdi>mTLS</bdi>`:''}</div>`);
}
async function refresh(){
  if(!demo){
    try {legacyItems=(await direct('legacy')).items;readFailed=false}
    catch(err){legacyItems=[];readFailed=true;if(!session)throw err}
    plans=(await direct('plans')).plans;
    if(typeof refreshHubs==='function')await refreshHubs();
  }
  render();
}
$('dashboard').addEventListener('change',e=>{
  if(e.target.id==='planSwitch'){displayedPlan=e.target.value;render();$('planSwitch')?.focus();return}
  if(e.target.id==='scope') filter=e.target.value;
  else if(e.target.id==='simMode') strategy=e.target.value;
  else if(e.target.id==='share') splitShare=Number(e.target.value);
  else return;
  updateRates();render();$(e.target.id)?.focus({preventScroll:true});
});
document.addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  if(btn.dataset.page){
    page=btn.dataset.page; toggleNav(false); render(); window.scrollTo(0,0);
    if(page==='ingress'&&!demo&&session)readHubStatus();
  } else if(btn.dataset.view){listing=btn.dataset.view==='list';render()}
  else if(btn.dataset.node!==undefined)showNode(Number(btn.dataset.node));
  else if(btn.id==='simulate'){
    failed=!failed;samples[0].up=!failed;
    updateRates();render();$('simulate').focus({preventScroll:true});
  } else if(btn.dataset.create||btn.id==='new'||btn.id==='openWizard'||btn.id==='enter'){
    toggleNav(false);startWizard(btn.dataset.create||(page==='cluster'?'pool':'single'));
  } else if(btn.dataset.resume){
    startWizard('resume',plans.find(p=>p.id===btn.dataset.resume).topology);
  }
});
$('guide').onclick=$('wizardGuide').onclick=()=>{toggleNav(false);$('help').showModal()};
$('closeHelp').onclick=$('dismiss').onclick=()=>$('help').close();
$('closeDetail').onclick=()=>$('detail').close();
$('hamburger').onclick=()=>toggleNav(true);
$('shade').onclick=()=>toggleNav(false);
$('sun').onclick=()=>{
  const light=document.body.classList.toggle('light');
  $('sun').innerHTML=icon(light?'moon':'sun');
};
$('refresh').onclick=async()=>{
  $('refresh').disabled=true;
  try {
    await refresh();
    notify(demo?'نمای نمونه بازخوانی شد.':'وضعیت تونل‌های قبلی و فهرست طرح‌ها بازخوانی شد.');
  } catch(e){notify(e.message)} finally{$('refresh').disabled=false}
};
document.addEventListener('keydown',e=>{if(e.key==='Escape')toggleNav(false)});
decorate();
render();
