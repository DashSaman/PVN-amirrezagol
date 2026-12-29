'use strict';
const routingChoices={
  single:['تک‌خروجی','یک سرور خارج، بدون پشتیبان','link'],
  'best-path':['بهترین مسیر','انتخاب خودکار بر اساس کیفیت','chart'],
  'active-standby':['اصلی و پشتیبان','خروجی دوم هنگام خرابی اولی','switch'],
  'active-active':['تقسیم وزنی','توزیع اتصال‌های جدید بر اساس وزن','network']
};
const regions={DE:'آلمان',TR:'ترکیه',FI:'فنلاند',US:'آمریکا',AUTO:'خودکار'};
const labelCountry=key=>regions[key]||key;
const qualityValue=(x,loss=false)=>Number.isFinite(x)?(loss?(x*100).toLocaleString('fa-IR',{maximumFractionDigits:2})+'٪':fa(x)+' ms'):'—';
const pointLabel=x=>labelCountry(x.country)+' · '+fa(x.number);
const sourceNames={'pvnt.service':'پایه','pvnt@fleet.service':'چندکشوری','pvnt-debest.service':'بهترین مسیر آلمان','pvnt-demulti.service':'چندمسیرهٔ آلمان'};
let pathFilter='',pathSearch='',readFailed=false;
function observedRows(){
  return legacyItems.filter(x=>x.state==='observed'&&x.version).flatMap(x=>x.routes.map(r=>({...r,source:x.name,version:x.version,observed:x.observed}))).sort((a,b)=>a.port-b.port);
}
function choiceTitle(key){return routingChoices[key]?.[0]||'روش نامشخص'}
function modeChooser(){
  return `<div class="pvIntro"><div><strong>روش اتصال</strong><small>ورودی محلی SOCKS5 · انتقال TCP با احراز هویت دوطرفه</small></div><bdi class="pill">PVNT / mTLS</bdi></div>
  <div class="pvChoices" role="group" aria-label="نحوهٔ انتخاب خروجی">${Object.entries(routingChoices).map(([id,[label,note,image]])=>
    `<button type="button" aria-pressed="false" data-method="${id}">${icon(image)}<b>${label}</b><small>${note}</small></button>`).join('')}</div>
  <p class="pvHelp" id="pvGuide" aria-live="polite"></p>
  <details class="pvLearn"><summary>تفاوت موتور، مسیر و کلاستر ایران</summary>
  <p>موتور نصب‌شده PVNT است. همهٔ انتخاب‌های بالا از mTLS استفاده می‌کنند. برای چند خروجی، ۲ تا ۴ دروازه در یک کشور انتخاب کنید. وزن، سهم اتصال‌های جدید است و سرعت یک دانلود را تضمین نمی‌کند.</p>
  <p>برای پشتیبانی از قطعی سرور ورودی، از بخش «کلاستر ایران» استفاده کنید. کنترل‌کننده باید خارج از ورودی‌ها باشد. در خرابی فیزیکی، اتصال باز ممکن است قطع شود.</p></details>`;
}
function syncChoices(){
  const key=count===1?'single':modeOf();
  document.querySelectorAll('[data-method]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.method===key)));
  $('pvGuide').textContent=count===1?'یک ورودی ایران و یک خروجی خارج لازم است.':'یک ورودی ایران و '+fa(count)+' خروجی هم‌کشور · '+hints[key];
}
function chooseMode(key){
  if(!Object.hasOwn(routingChoices,key)||pending)return;
  const keep=Object.values(getSites());
  count=key==='single'?1:Math.max(2,count);
  if(count>1)$('strategy').value=key;
  drawNodes(keep);
  if(demo)fillSample();
}
function networkItems(rows){
  const nodes=new Map();
  for(const r of rows)for(const p of r.details){
    if(!nodes.has(p.number))nodes.set(p.number,{...p,ports:[],good:0});
    const v=nodes.get(p.number);v.ports.push(r.port);v.good+=Number(p.fresh===true);
  }
  return [...nodes.values()].sort((a,b)=>a.number-b.number);
}
function sourcesView(rows,archived){
  const nodes=networkItems(rows);
  return `<div class="pvNodes">${nodes.map(p=>`<article><strong>${flag(p.country)} ${esc(pointLabel(p))}</strong><small>${archived?fa(p.ports.length)+' ورودی در نمونهٔ ثبت‌شده':fa(p.good)+' از '+fa(p.ports.length)+' مسیر سالم'}</small><div>${p.ports.map(port=>`<button class="pvChip" data-inspect="${port}">${port}</button>`).join('')}</div></article>`).join('')}</div><p class="pvHelp">شماره‌ها شناسهٔ مسیر خروجی‌اند. چند مسیر می‌توانند روی یک سرور فیزیکی باشند.</p>`;
}
function signal(r){
  if(r.fresh)return r.healthy<r.paths?'بخشی سالم':'سالم';
  if(r.details.some(p=>p.selected&&!p.recent))return 'نمونه قدیمی';
  return 'نیاز به بررسی';
}
function routeDiagram(rows){
  const grouped=new Map();
  for(const row of rows){
    if(!grouped.has(row.country))grouped.set(row.country,[]);
    grouped.get(row.country).push(row);
  }
  const groups=[...grouped].sort(([a],[b])=>a==='AUTO'?1:b==='AUTO'?-1:a.localeCompare(b));
  const height=groups.length*54;
  const details=groups.map(([cc,list],i)=>{
    const healthy=list.filter(r=>r.fresh).length;
    const rtts=list.filter(r=>r.fresh&&Number.isFinite(r.rtt)).map(r=>r.rtt);
    const latency=rtts.length?qualityValue(Math.min(...rtts)):'—';
    const color='pvTone'+(i%5);
    const y=i*54+27;
    const path=`M 0 ${y} C 105 ${y}, 115 ${height/2}, 220 ${height/2}`;
    return {
      curve:`<g class="${color} ${healthy?'':'down'}"><path d="${path}" class="pvCable"/><path d="${path}" class="pvDashes"/></g>`,
      endpoint:`<button class="pvEnd ${color}" data-region="${esc(cc)}" type="button" aria-label="فیلتر ورودی‌های ${esc(labelCountry(cc))}"><span>${flag(cc)}${esc(labelCountry(cc))}</span><small>${fa(healthy)} از ${fa(list.length)} سالم</small><bdi>${latency}</bdi></button>`
    };
  });
  return `<div class="pvFlow"><div class="pvOrigin"><strong>${flag('IR')} ورودی ایران</strong><span>${fa(rows.length)} ورودی · ${fa(rows.filter(r=>r.fresh).length)} منتخب سالم</span><small>PVNT / mTLS</small></div>
    <svg aria-hidden="true" viewBox="0 0 220 ${height}" preserveAspectRatio="none">${details.map(d=>d.curve).join('')}</svg>
    <div class="pvEnds">${details.map(d=>d.endpoint).join('')}</div></div>
    <p class="pvCaption">کمترین RTT مسیرهای منتخب سالم در هر گروه · برای فیلتر فهرست، یک گروه را انتخاب کنید.</p>`;
}
function routeDetail(r){
  const past=r.archived;
  return `<div class="pvDetail"><div class="pvIntro"><div><strong>${esc(sourceNames[r.source]||r.source)}</strong><small>${esc(choiceTitle(r.mode))} · ${r.socks5?'SOCKS5':'عبور مستقیم TCP'} · mTLS</small></div><bdi>${esc(r.version)}</bdi></div>
  <p>${past?'گزارش ذخیره‌شده':'زمان نمونه'} · ${esc(new Date(r.observed).toLocaleString('fa-IR',{timeZone:'Asia/Tehran'}))} به وقت تهران</p>
  <div class="pvPair"><bdi>127.0.0.1:${r.port}</bdi><button class="secondary" data-copy-entry="${r.port}">کپی ورودی</button></div>
  <p>${fa(r.connections)} اتصال باز در زمان نمونه · ${fa(r.opened)} اتصال از آغاز سرویس</p>
  ${past?`<p>${fa(r.healthy)} از ${fa(r.paths)} مسیر در وضعیت سالم گزارش شده‌اند. آمار کیفیت برای مسیر انتخاب‌شده ثبت شده است.</p>`:''}
  ${(past?[{...r,summary:true}]:r.details).map(p=>`<article><div class="pvPair"><strong>${p.summary?'خروجی منتخب':flag(p.country)+' '+esc(pointLabel(p))}</strong><span>${p.selected?'منتخب · ':''}${p.fresh?'سالم':p.recent?'نیاز به بررسی':'تأیید نشده'}</span></div>
    <div class="pvMetrics">${[['زمان رفت‌وبرگشت',qualityValue(p.rtt)],['جیتر',qualityValue(p.jitter)],['خطای پروب',qualityValue(p.loss,true)]].map(([label,v])=>`<span>${label}<bdi>${v}</bdi></span>`).join('')}</div></article>`).join('')}
  <p>این آمار از پروب تونل به دست آمده است. سلامت مقصد اینترنتی جداگانه بررسی می‌شود. هیچ مسیر یا نشستی از این صفحه تغییر نمی‌کند.</p></div>`;
}
function rowsHTML(rows){
  const q=asNumber(pathSearch).toLowerCase();
  const list=rows.filter(r=>(!pathFilter||pathFilter==='warn'&&(!r.fresh||r.healthy<r.paths)||pathFilter===r.country)&&
    [r.port,labelCountry(r.country),r.country,choiceTitle(r.mode),r.source,sourceNames[r.source]].join(' ').toLowerCase().includes(q));
  if(!list.length)return '<p class="pvHelp">موردی با این فیلتر پیدا نشد. <button class="plain" id="pvClear">پاک کردن فیلتر</button></p>';
  return `<div class="pvTable"><div class="pvHead"><span>خروجی و پورت</span><span>انتخاب مسیر</span><span>مسیر سالم</span><span>رفت‌وبرگشت</span><span>جیتر</span><span>اتصال باز</span><span>وضعیت</span></div>
    ${list.map(r=>`<button class="pvRow" data-inspect="${r.port}" aria-label="جزئیات ${esc(labelCountry(r.country))} پورت ${r.port}">
      <span class="pvRegion">${flag(r.country)}<span>${esc(labelCountry(r.country))}<bdi>:${r.port}</bdi></span></span>
      <span class="pvPolicy">${esc(choiceTitle(r.mode))}<small>${r.socks5?'SOCKS5':'TCP'} · mTLS</small></span>
      <span class="pvMeter" data-label="مسیر سالم">${fa(r.healthy)} از ${fa(r.paths)}<span>${Array.from({length:r.paths},(_,i)=>`<i class="${i<r.healthy?'pvUp':''}"></i>`).join('')}</span></span>
      <bdi data-label="RTT">${qualityValue(r.rtt)}</bdi><bdi data-label="جیتر">${qualityValue(r.jitter)}</bdi><span data-label="اتصال باز">${fa(r.connections)}</span>
      <span class="pvSignal ${r.fresh&&r.healthy===r.paths?'good':''}">${esc(signal(r))}</span></button>`).join('')}</div>`;
}
function selectedRows(){
  return observedRows().filter(r=>page!=='cluster'||r.paths>1);
}
function legacyPanel(){
  if(!session||!['home','links','cluster','nodes'].includes(page))return '';
  const rows=selectedRows(),archived=rows.some(r=>r.archived);
  const old=legacyItems.filter(x=>!x.version&&x.state!=='unverified');
  const absent=legacyItems.filter(x=>x.version&&x.state!=='observed');
  const warning=readFailed?'ارتباط با منبع وضعیت برقرار نشد.':absent.length?'وضعیت این سرویس‌ها تأیید نشد — '+absent.map(x=>esc(sourceNames[x.name]||x.name)).join('، '):'';
  const notice=warning?`<p role="status" class="pvWarning">${warning}</p>`:'';
  const fallback=old.length?pilotPanel(old):'';
  if(!rows.length)return notice+fallback+(!fallback&&!warning?'<p class="pvHelp" id="legacy">ورودی تأییدشده‌ای در این بخش ثبت نشده است.</p>':'');
  if(pathFilter!=='warn'&&!rows.some(r=>r.country===pathFilter))pathFilter='';
  const total=key=>rows.reduce((n,r)=>n+r[key],0);
  const latest=Math.min(...rows.map(r=>r.observed));
  const when=new Date(latest).toLocaleString('fa-IR',{timeZone:'Asia/Tehran',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
  const metrics=[['ورودی',fa(rows.length),'link'],['مسیر سالم',fa(total('healthy'))+' از '+fa(total('paths')),'chart'],['اتصال باز',fa(total('connections')),'network'],['خروجی مجزا',fa(networkItems(rows).length),'globe']];
  return `${notice}<section id="legacy" class="block pvInventory"><div class="blockHead"><h2>${page==='nodes'?'نقاط خروجی':page==='cluster'?'ورودی‌های چندمسیره':'تونل‌های سرور ایران'}</h2><span class="pill">${archived?'گزارش ذخیره‌شده':'فقط مشاهده'} · ${esc([...new Set(rows.map(r=>r.version))].join(' / '))}</span></div>
  <div class="pvLine"><span>${archived?'آخرین نمونهٔ ثبت‌شده':'زمان نمونه'} · ${esc(when)} تهران</span><span>${fa(new Set(rows.map(r=>r.source)).size)} سرویس</span></div>
  <div class="pvTotals">${metrics.map(([a,b,c])=>`<div>${icon(c)}<span>${a}</span><b>${b}</b></div>`).join('')}</div>
  ${page==='home'?routeDiagram(rows):''}
  ${page==='nodes'?sourcesView(rows,archived):`<div class="pvFilters"><input id="pvFind" type="search" aria-label="جست‌وجوی تونل" placeholder="کشور، پورت یا روش مسیر…" value="${esc(pathSearch)}">
  <select id="pvFilter" aria-label="فیلتر تونل‌ها">${['','warn',...new Set(rows.map(r=>r.country))].map(k=>`<option value="${esc(k)}" ${pathFilter===k?'selected':''}>${k==='warn'?'نیاز به بررسی':k?esc(labelCountry(k)):'همهٔ مسیرها'}</option>`).join('')}</select></div>
  <div id="pvRows">${rowsHTML(rows)}</div>`}
  <p class="pvHelp">برای دیدن مسیر منتخب، جیتر و خطای پروب، هر ورودی را باز کنید. ${archived?'این داده‌ها زنده نیستند.':'سلامت مسیر مربوط به زمان نمونه است. برای دریافت نمونهٔ جدید «بازخوانی» را بزنید.'}</p></section>${fallback}`;
}
function applyPathFilters(){
  pathSearch=$('pvFind').value;
  pathFilter=$('pvFilter').value;
  $('pvRows').innerHTML=rowsHTML(selectedRows());
}
document.addEventListener('input',e=>{if(e.target.id==='pvFind')applyPathFilters()});
document.addEventListener('change',e=>{if(e.target.id==='pvFilter')applyPathFilters()});
document.addEventListener('click',async e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  if(btn.dataset.method){chooseMode(btn.dataset.method);return}
  if(!session)return;
  if(btn.dataset.region&&$('pvFilter')){
    $('pvFind').value='';
    $('pvFilter').value=pathFilter===btn.dataset.region?'':btn.dataset.region;
    applyPathFilters();$('pvFilter').focus({preventScroll:true});
    $('pvFilter').scrollIntoView({block:'nearest'});
  }
  if(btn.id==='pvClear'){$('pvFind').value='';$('pvFilter').value='';applyPathFilters();$('pvFind').focus()}
  if(btn.dataset.inspect){
    const row=observedRows().find(r=>r.port===Number(btn.dataset.inspect));
    if(row)modal('ورودی '+row.port+' · '+labelCountry(row.country),routeDetail(row));
  }
  if(btn.dataset.copyEntry&&observedRows().some(r=>r.port===Number(btn.dataset.copyEntry))){
    try{await navigator.clipboard.writeText('127.0.0.1:'+btn.dataset.copyEntry);btn.textContent='کپی شد'}
    catch{btn.textContent='نشانی را دستی کپی کنید'}
  }
});
$('typeChoice').insertAdjacentHTML('beforebegin',modeChooser());
$('typeChoice').hidden=true;
