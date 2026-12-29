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
let pathOrder='port',picked=[],draftGateways=[],draftCount=1,adviceIntent='latency';
const goals={
  simple:['یک خروجی دارم','single','پیکربندی ساده با یک دروازه. در صورت قطع آن، خروجی جایگزین ندارید.'],
  latency:['تأخیر کمتر می‌خواهم','best-path','برای اتصال‌های جدید، کیفیت دروازه‌های سالم یک کشور بررسی می‌شود. یک مسیر با RTT پایین لزوماً بیشترین توان دانلود را ندارد.'],
  continuity:['خروجی ثابت با پشتیبان می‌خواهم','active-standby','اولین دروازه اصلی است. اگر از دسترس خارج شود، اتصال‌های جدید به پشتیبان می‌روند. ممکن است نشست باز نیاز به اتصال مجدد داشته باشد.'],
  capacity:['می‌خواهم بار پخش شود','active-active','وزن بیشتر یعنی سهم بیشتر از اتصال‌های جدید. این گزینه چند اتصال را توزیع می‌کند و پهنای باند یک جریان را جمع نمی‌زند.']
};
const archivedOnly=()=>typeof startWizard!=='function';
function modeDiagram(key,n){
  const countShown=key==='single'?1:Math.max(2,n);
  const strokes=Array.from({length:countShown},(_,i)=>{
    const y=40+(i-(countShown-1)/2)*(countShown===2?35:20);
    const muted=i>0&&key==='active-standby';
    const style=key==='active-active'?(i===0?'pvHighShare':'pvLowShare'):key==='best-path'?(i===0?'pvFast':'pvAlternate'):'';
    return `<g class="${muted?'pvStandby':style}"><path d="M170 40 C110 40 95 ${y} 38 ${y}"/><rect x="14" y="${y-6}" width="24" height="12" rx="4"/><circle cx="21" cy="${y}" r="2"/></g>`;
  });
  return `<svg class="pvMini" viewBox="0 0 202 80" aria-hidden="true">${strokes.join('')}<rect x="166" y="26" width="30" height="28" rx="7"/><path d="M174 35h13m-13 9h13"/></svg>`;
}
function decision(){
  const [,key,explanation]=goals[adviceIntent];
  return `<div class="pvRecommendation"><div><small>پیشنهاد بر اساس نیاز شما</small><h3>${choiceTitle(key)}</h3><span>${key==='single'?'یک سرور خارج':'۲ تا ۴ سرور خارج در یک کشور'}</span></div>${modeDiagram(key,2)}</div>
  <p>${explanation}</p><div class="pvEngineNote">${icon('shield')}<span>موتور قابل نصب در این نسخه <bdi>PVNT · mTLS</bdi><small>ورودی محلی SOCKS5، انتقال روی TCP</small></span></div>
  <button type="button" class="primary" id="pvAdopt">${archivedOnly()?'دیدن تنظیمات پیشنهادی':'ادامه با «'+choiceTitle(key)+'»'} ${icon('plus')}</button>`;
}
function showAdvisor(){
  modal('کدام روش برای من مناسب است؟',`<div class="pvAdvisor"><div class="pvGoals">${Object.entries(goals).map(([id,[label]])=>`<button type="button" data-intent="${id}" aria-pressed="${id===adviceIntent}">${label}</button>`).join('')}</div>
    <div id="pvDecision" data-mode="${goals[adviceIntent][1]}" aria-live="polite">${decision()}</div>
    <p class="pvFine">برای قطعی سرور ورودی، کلاستر ایران به دو ورودی مستقل نیاز دارد. این راهنما فقط خروجی را تنظیم می‌کند.</p></div>`);
}
function modeChooser(){
  return `<div class="pvEngineNote">${icon('shield')}<span>موتور تونل <bdi>PVNT · mTLS</bdi><small>ورودی SOCKS5 روی سرور ایران · TCP با احراز هویت دوطرفه</small></span></div>
  <h3 class="pvMethodTitle">اتصال‌های جدید چطور بین خروجی‌ها پخش شوند؟</h3>
  <div class="pvChoices" role="group" aria-label="نحوهٔ انتخاب خروجی">${Object.entries(routingChoices).map(([id,[label,note]])=>
    `<button type="button" aria-pressed="false" data-method="${id}">${modeDiagram(id,2)}<b>${label}</b><small>${note}</small></button>`).join('')}</div>
  <div id="pvLayout" class="pvLayout"><p id="pvGuide" aria-live="polite"></p></div>
  <details class="pvLearn"><summary>تفاوت موتور، مسیر و کلاستر ایران</summary>
  <p>در این نسخه فقط موتور PVNT نصب می‌شود. چهار انتخاب بالا سیاست‌های مسیریابی هستند. در تقسیم وزنی، وزن بالاتر به معنی سهم بیشتر از اتصال‌های جدید است.</p>
  <p>افزونگی ورودی را از «کلاستر ایران» تنظیم کنید. کنترل‌کننده باید خارج از ورودی‌ها باشد. هنگام خرابی فیزیکی ممکن است اتصال باز قطع شود.</p></details>`;
}
function syncChoices(){
  const key=count===1?'single':modeOf();
  document.querySelectorAll('[data-method]').forEach(x=>x.setAttribute('aria-pressed',String(x.dataset.method===key)));
  $('pvLayout').dataset.mode=key;
  $('pvGuide').textContent=count===1?'یک ورودی ایران و یک خروجی خارج لازم است.':'یک ورودی ایران و '+fa(count)+' خروجی هم‌کشور · '+hints[key];
}
function chooseMode(key){
  if(!Object.hasOwn(routingChoices,key)||pending)return;
  const keep=Object.values(getSites());
  if(count>1){
    const wasWeighted=!!$('gateway_weight');
    draftGateways=keep.map((row,i)=>({...row,weight:wasWeighted?row.weight:draftGateways[i]?.weight??1}));
    draftCount=count;
  }else if(keep.length){
    draftGateways[0]=keep[0];
    draftGateways[1]={...keep[1],weight:draftGateways[1]?.weight??1};
  }
  count=key==='single'?1:Math.max(2,draftCount);
  if(count>1)$('strategy').value=key;
  drawNodes(draftGateways);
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
let flowPaused=false;
function showPVLab(){
  const nodes=[true,true,true];
  let selected=0,changes=0;
  function paint(){
    const valid=nodes.filter(Boolean).length;
    const label=i=>i<0?'بدون مسیر':'ایران '+fa(i+1);
    const lines=nodes.map((ok,i)=>{
      const y=30+60*i;
      const path=`M 200 90 C 105 90 112 ${y} 0 ${y}`;
      return `<g class="${!ok?'down':selected===i?'moving':'reserve'}"><path class="pvCable" d="${path}"/><path class="pvDashes" d="${path}"/><path class="pvPulse" d="${path}"/></g>`;
    }).join('');
    modal('تمرین جابه‌جایی ورودی ایران',`<div id="pvPractice">
      <div class="pvLabHead"><span>شبیه‌سازی آفلاین</span><strong>${fa(valid)} از ۳ سالم</strong></div>
      <div class="pvLabMap" data-paused="${flowPaused}"><div class="pvLabStart">${icon('network')}<small>اتصال بعدی</small><strong>${label(selected)}</strong></div>
      <svg viewBox="0 0 200 180" preserveAspectRatio="none" aria-hidden="true">${lines}</svg>
      <div>${nodes.map((ok,i)=>`<button type="button" class="pvLabNode ${!ok?'down':i===selected?'moving':'reserve'}" data-pv-sim="${i}" aria-pressed="${!ok}">
        <span>${label(i)}<small>${!ok?'قطع':i===selected?'منتخب':'پشتیبان'}</small></span><b>${ok?'قطع':'بازیابی'}</b></button>`).join('')}</div></div>
      <p class="pvFine" role="status">${valid?'مقصد اتصال‌های جدید '+label(selected)+' است.':'هیچ مقصد سالمی باقی نمانده است.'} · ${fa(changes)} تغییر مسیر</p>
      <p class="pvFine">این تمرین به سرورها وصل نمی‌شود. در اجرای واقعی، بازگشت به مسیر اصلی به سلامت پیوسته نیاز دارد. نشست روی میزبان خراب ممکن است قطع شود.</p>
      <button type="button" class="secondary" data-pv-lab>شروع دوباره</button></div>`);
    $('pvPractice').onclick=e=>{
      const btn=e.target.closest('button[data-pv-sim]');
      if(!btn)return;
      const i=Number(btn.dataset.pvSim),previous=selected;
      nodes[i]=!nodes[i];selected=nodes.indexOf(true);
      if(previous!==selected)changes++;
      paint();$('pvPractice').querySelector('[data-pv-sim="'+i+'"]').focus({preventScroll:true});
    };
  }
  paint();
}
function routeDiagram(rows){
  const grouped=new Map();
  for(const row of rows){
    if(!grouped.has(row.country))grouped.set(row.country,[]);
    grouped.get(row.country).push(row);
  }
  const groups=[...grouped].sort(([a],[b])=>a==='AUTO'?1:b==='AUTO'?-1:a.localeCompare(b));
  const height=groups.length*54;
  const goodCount=rows.filter(r=>r.fresh).length;
  const fraction=Math.round(100*goodCount/rows.length);
  const details=groups.map(([cc,list],i)=>{
    const healthy=list.filter(r=>r.fresh).length;
    const rtts=list.filter(r=>r.fresh&&Number.isFinite(r.rtt)).map(r=>r.rtt);
    const latency=rtts.length?qualityValue(Math.min(...rtts)):'—';
    const open=list.filter(r=>r.fresh).reduce((n,r)=>n+r.connections,0);
    const state=!healthy?'down':open?'moving':'quiet';
    const color='pvTone'+(i%5);
    const y=i*54+27;
    const path=`M 0 ${y} C 105 ${y}, 115 ${height/2}, 220 ${height/2}`;
    return {
      curve:`<g data-cable="${esc(cc)}" class="${color} ${cc===pathFilter?'pvFocused':''} ${state}" data-streams="${open}"><path d="${path}" class="pvCable"/><path d="${path}" class="pvDashes"/><path d="${path}" class="pvPulse"/></g>`,
      endpoint:`<button class="pvEnd ${color}" data-region="${esc(cc)}" aria-pressed="${cc===pathFilter}" type="button" aria-label="فیلتر ورودی‌های ${esc(labelCountry(cc))} · ${fa(open)} اتصال باز" title="${fa(open)} اتصال باز"><span>${flag(cc)}${esc(labelCountry(cc))}</span><small>${fa(healthy)} از ${fa(list.length)} سالم</small><bdi>${latency}</bdi></button>`
    };
  });
  return `<div class="pvFlow" data-paused="${flowPaused}"><div class="pvOrigin"><strong>${flag('IR')} ورودی ایران</strong><div class="pvGauge"><svg viewBox="0 0 96 96" aria-hidden="true"><circle cx="48" cy="48" r="41"/><circle class="pvFill" cx="48" cy="48" r="41" pathLength="100" stroke-dasharray="${fraction} 100" transform="rotate(-90 48 48)"/></svg><b>${fa(fraction)}٪</b></div><span>${fa(goodCount)} از ${fa(rows.length)} ورودی سالم</span><small>PVNT / mTLS</small></div>
    <svg aria-hidden="true" viewBox="0 0 220 ${height}" preserveAspectRatio="none">${details.map(d=>d.curve).join('')}</svg>
    <div class="pvEnds">${details.map(d=>d.endpoint).join('')}</div></div>
    <div class="pvFlowKey"><span><i></i>اتصال باز</span><span><i></i>آماده و بی‌کار</span><span><i></i>بدون مسیر سالم</span><button type="button" class="plain" data-pv-lab>تمرین جابه‌جایی ایران</button><button type="button" class="plain" id="pvMotion" aria-pressed="${flowPaused}">${flowPaused?'پخش حرکت':'توقف حرکت'}</button></div>
    <p class="pvCaption">کمترین RTT مسیر سالم هر گروه · حرکت بر اساس اتصال‌های باز در زمان نمونه است. برای فیلتر روی کشور بزنید.</p>`;
}
function routeDetail(r){
  const past=r.archived;
  return `<div class="pvDetail"><div class="pvIntro"><div><strong>${esc(sourceNames[r.source]||r.source)}</strong><small>${esc(choiceTitle(r.mode))} · ${r.socks5?'SOCKS5':'عبور مستقیم TCP'} · mTLS</small></div><bdi>${esc(r.version)}</bdi></div>
  <p>${past?'گزارش ذخیره‌شده':'زمان نمونه'} · ${esc(new Date(r.observed).toLocaleString('fa-IR',{timeZone:'Asia/Tehran'}))} به وقت تهران</p>
  <div class="pvPair"><bdi>127.0.0.1:${r.port}</bdi><button class="secondary" data-copy-entry="${r.port}">کپی ورودی</button></div>
  ${typeof bindingLink==='function'?bindingLink(r):''}
  <p>${fa(r.connections)} اتصال باز در زمان نمونه · ${fa(r.opened)} اتصال از آغاز سرویس</p>
  ${past?`<p>${fa(r.healthy)} از ${fa(r.paths)} مسیر در وضعیت سالم گزارش شده‌اند. آمار کیفیت برای مسیر انتخاب‌شده ثبت شده است.</p>`:''}
  ${(past?[{...r,summary:true}]:r.details).map(p=>`<article><div class="pvPair"><strong>${p.summary?'خروجی منتخب':flag(p.country)+' '+esc(pointLabel(p))}</strong><span>${p.selected?'منتخب · ':''}${p.fresh?'سالم':p.recent?'نیاز به بررسی':'تأیید نشده'}</span></div>
    <div class="pvMetrics">${[['زمان رفت‌وبرگشت',qualityValue(p.rtt)],['جیتر',qualityValue(p.jitter)],['خطای پروب',qualityValue(p.loss,true)]].map(([label,v])=>`<span>${label}<bdi>${v}</bdi></span>`).join('')}</div></article>`).join('')}
  <p>این آمار از پروب تونل به دست آمده است. سلامت مقصد اینترنتی جداگانه بررسی می‌شود. هیچ مسیر یا نشستی از این صفحه تغییر نمی‌کند.</p></div>`;
}
function chosenRows(){
  const all=observedRows();
  return picked.map(port=>all.find(r=>r.port===port)).filter(Boolean);
}
function pickSummary(){
  const rows=chosenRows();
  if(!rows.length)return `<span class="pvHint">${icon('sliders')} یک ورودی را انتخاب کنید یا تا ۳ ورودی را مقایسه کنید.</span>`;
  const one=rows[0];
  return `<div class="pvChosen">${rows.map(r=>`<button class="pvTag" type="button" data-unpick="${r.port}" aria-label="حذف ورودی ${r.port} از انتخاب">${flag(r.country)} <bdi>${r.port}</bdi> ×</button>`).join('')}</div>
    <div class="pvPickActions">${rows.length===1&&typeof bindingLink==='function'?bindingLink(one):''}${rows.length===1?`<button type="button" class="secondary" data-copy-entry="${one.port}">${icon('copy')} کپی ورودی</button>`:''}
    <button id="pvCompare" type="button" class="primary" ${rows.length<2?'disabled':''}>مقایسه (${fa(rows.length)})</button>
    <button type="button" class="plain" id="pvReset">پاک کردن</button></div>
    <small>${rows.length===1?'نشانی فقط روی سرور ایران قابل استفاده است. ':''}انتخاب شما مسیر کاربران را تغییر نمی‌دهد.</small>`;
}
function comparePicked(){
  const rows=chosenRows();
  if(rows.length<2)return;
  const sample=new Date(Math.min(...rows.map(r=>r.observed))).toLocaleString('fa-IR',{timeZone:'Asia/Tehran',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
  const best=k=>Math.min(...rows.filter(r=>r.fresh&&Number.isFinite(r[k])).map(r=>r[k]));
  const pairs=[['rtt','رفت‌وبرگشت'],['jitter','جیتر'],['loss','خطای پروب']];
  const columns=rows.map(r=>`<section class="pvCompareCol">
    <strong>${flag(r.country)} ${esc(labelCountry(r.country))}</strong><bdi>:${r.port}</bdi>
    <span class="pvSignal ${r.fresh&&r.healthy===r.paths?'good':''}">${signal(r)}</span>
    ${pairs.map(([key,title])=>`<div><small>${title}</small><bdi class="${r.fresh&&r[key]===best(key)?'pvLowest':''}">${qualityValue(r[key],key==='loss')}</bdi></div>`).join('')}
    <div><small>مسیر سالم</small>${fa(r.healthy)} از ${fa(r.paths)}</div><div><small>اتصال باز</small>${fa(r.connections)}</div>
    <div><small>ورودی</small><bdi>${r.socks5?'SOCKS5':'TCP'}</bdi></div>
    <div><small>روش</small>${esc(choiceTitle(r.mode))}</div>
    <button type="button" class="secondary" data-use="${r.port}" aria-label="انتخاب ورودی ${r.port}">انتخاب</button></section>`);
  modal('مقایسهٔ ورودی‌ها',`<p class="pvFine pvTime">${rows.some(r=>r.archived)?'گزارش ذخیره‌شده':'زمان نمونه'} · ${esc(sample)} تهران</p><div class="pvCompareGrid">${columns.join('')}</div>
    <p class="pvFine">در بین ورودی‌های انتخاب‌شده، کمترین تأخیر، جیتر و خطای پروبِ مسیرهای سالم سبز است. کشور و نوع ورودی را هم بررسی کنید. انتخاب فقط برای کپی نشانی است.</p>`);
}
function rowsHTML(rows){
  const q=asNumber(pathSearch).toLowerCase();
  const list=rows.filter(r=>(!pathFilter||pathFilter==='warn'&&(!r.fresh||r.healthy<r.paths)||pathFilter===r.country)&&
    [r.port,labelCountry(r.country),r.country,choiceTitle(r.mode),r.source,sourceNames[r.source],r.socks5?'SOCKS5':'TCP'].join(' ').toLowerCase().includes(q));
  if(pathOrder!=='port'){
    const rank=r=>r.fresh&&Number.isFinite(r[pathOrder])?r[pathOrder]:Infinity;
    list.sort((a,b)=>rank(a)-rank(b)||a.port-b.port);
  }
  if(!list.length)return '<p class="pvHelp">موردی با این فیلتر پیدا نشد. <button class="plain" id="pvClear">پاک کردن فیلتر</button></p>';
  return `<div class="pvTable"><div class="pvHead"><span>خروجی و پورت</span><span>انتخاب مسیر</span><span>مسیر سالم</span><span>رفت‌وبرگشت</span><span>جیتر</span><span>اتصال باز</span><span>وضعیت</span></div>
  ${list.map(r=>`<div class="pvRoute" data-checked="${picked.includes(r.port)}">
    <button type="button" class="pvPick" data-pick="${r.port}" aria-pressed="${picked.includes(r.port)}" aria-label="انتخاب ورودی ${r.port}" ${picked.length>=3&&!picked.includes(r.port)?'disabled':''}><span></span></button>
    <button type="button" class="pvRow" data-inspect="${r.port}" aria-label="جزئیات ${esc(labelCountry(r.country))} پورت ${r.port}">
      <span class="pvRegion">${flag(r.country)}<span>${esc(labelCountry(r.country))}<bdi>:${r.port}</bdi></span></span>
      <span class="pvPolicy">${esc(choiceTitle(r.mode))}<small>${r.socks5?'SOCKS5':'TCP'} · mTLS</small></span>
      <span class="pvMeter" data-label="مسیر سالم">${fa(r.healthy)} از ${fa(r.paths)}<span>${Array.from({length:r.paths},(_,i)=>`<i class="${i<r.healthy?'pvUp':''}"></i>`).join('')}</span></span>
      <bdi data-label="RTT">${qualityValue(r.rtt)}</bdi><bdi data-label="جیتر">${qualityValue(r.jitter)}</bdi><span data-label="اتصال باز">${fa(r.connections)}</span>
      <span class="pvSignal ${r.fresh&&r.healthy===r.paths?'good':''}">${esc(signal(r))}</span></button></div>`).join('')}</div>`;
}
function updatePicks(){
  if(!$('pvSelection'))return;
  $('pvSelection').innerHTML=pickSummary();
  for(const b of document.querySelectorAll('[data-pick]')){
    const yes=picked.includes(Number(b.dataset.pick));
    b.setAttribute('aria-pressed',String(yes));
    b.disabled=!yes&&picked.length>=3;
    b.closest('.pvRoute').dataset.checked=String(yes);
  }
}
function filterHighlight(){
  for(const b of document.querySelectorAll('[data-region]')){
    const yes=pathFilter===b.dataset.region;
    b.setAttribute('aria-pressed',String(yes));
    document.querySelector('[data-cable="'+b.dataset.region+'"]')?.classList.toggle('pvFocused',yes);
  }
}
function selectedRows(){
  return observedRows().filter(r=>page!=='cluster'||r.paths>1);
}
function legacyPanel(){
  if(!session||!['home','links','cluster','nodes'].includes(page))return '';
  picked=chosenRows().map(r=>r.port);
  const rows=selectedRows(),archived=rows.some(r=>r.archived);
  const old=legacyItems.filter(x=>!x.version&&x.state!=='unverified');
  const absent=legacyItems.filter(x=>x.version&&x.state!=='observed');
  const warning=readFailed?'ارتباط با منبع وضعیت برقرار نشد.':absent.length?'وضعیت این سرویس‌ها تأیید نشد — '+absent.map(x=>esc(sourceNames[x.name]||x.name)).join('، '):'';
  const notice=warning?`<p role="status" class="pvWarning">${warning}</p>`:'';
  const fallback=old.length?pilotPanel(old):'';
  if(!rows.length)return notice+fallback+(!fallback&&!warning?'<p class="pvHelp" id="legacy">ورودی تأییدشده‌ای در این بخش ثبت نشده است.</p>':'')+(page==='home'?'<div class="pvLine"><button type="button" id="pvAdvisor">راهنمای انتخاب تونل</button></div>':'');
  if(pathFilter!=='warn'&&!rows.some(r=>r.country===pathFilter))pathFilter='';
  const total=key=>rows.reduce((n,r)=>n+r[key],0);
  const latest=Math.min(...rows.map(r=>r.observed));
  const when=new Date(latest).toLocaleString('fa-IR',{timeZone:'Asia/Tehran',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'});
  const metrics=[['ورودی',fa(rows.length),'link'],['مسیر سالم',fa(total('healthy'))+' از '+fa(total('paths')),'chart'],['اتصال باز',fa(total('connections')),'network'],['خروجی مجزا',fa(networkItems(rows).length),'globe']];
  return `${notice}<section id="legacy" class="block pvInventory"><div class="blockHead"><h2>${page==='nodes'?'نقاط خروجی':page==='cluster'?'ورودی‌های چندمسیره':'تونل‌های سرور ایران'}</h2><span class="pill">${archived?'گزارش ذخیره‌شده':'فقط مشاهده'} · <bdi dir="ltr">${esc([...new Set(rows.map(r=>r.version))].join(' / '))}</bdi></span></div>
  <div class="pvLine"><span>${archived?'آخرین نمونهٔ ثبت‌شده':'زمان نمونه'} · ${esc(when)} تهران</span><span>${fa(new Set(rows.map(r=>r.source)).size)} سرویس</span><button type="button" id="pvAdvisor">${icon('bolt')} راهنمای انتخاب تونل</button></div>
  <div class="pvTotals">${metrics.map(([a,b,c])=>`<div>${icon(c)}<span>${a}</span><b>${b}</b></div>`).join('')}</div>
  ${page==='home'?routeDiagram(rows):''}
  ${page==='nodes'?sourcesView(rows,archived):`<div class="pvFilters"><input id="pvFind" type="search" aria-label="جست‌وجوی تونل" placeholder="کشور، پورت یا روش مسیر…" value="${esc(pathSearch)}">
  <select id="pvFilter" aria-label="فیلتر تونل‌ها">${['','warn',...new Set(rows.map(r=>r.country))].map(k=>`<option value="${esc(k)}" ${pathFilter===k?'selected':''}>${k==='warn'?'نیاز به بررسی':k?esc(labelCountry(k)):'همهٔ مسیرها'}</option>`).join('')}</select>
  <select id="pvOrder" aria-label="مرتب‌سازی ورودی‌ها">${Object.entries({port:'ترتیب پورت',rtt:'کمترین تأخیر',jitter:'کمترین جیتر',loss:'کمترین خطای پروب'}).map(([v,t])=>`<option value="${v}" ${pathOrder===v?'selected':''}>${t}</option>`).join('')}</select></div>
  <div id="pvSelection" aria-live="polite">${pickSummary()}</div>
  <div id="pvRows">${rowsHTML(rows)}</div>`}
  <p class="pvHelp">برای دیدن مسیر منتخب، جیتر و خطای پروب، هر ورودی را باز کنید. ${archived?'این داده‌ها زنده نیستند.':'سلامت مسیر مربوط به زمان نمونه است. برای دریافت نمونهٔ جدید «بازخوانی» را بزنید.'}</p></section>${fallback}`;
}
function applyPathFilters(){
  pathSearch=$('pvFind').value;
  pathFilter=$('pvFilter').value;
  pathOrder=$('pvOrder').value;
  filterHighlight();
  $('pvRows').innerHTML=rowsHTML(selectedRows());
}
document.addEventListener('input',e=>{if(e.target.id==='pvFind')applyPathFilters()});
document.addEventListener('change',e=>{if(['pvFilter','pvOrder'].includes(e.target.id))applyPathFilters()});
document.addEventListener('click',async e=>{
  const btn=e.target.closest('button');
  if(!btn)return;
  if(btn.dataset.method){chooseMode(btn.dataset.method);return}
  if(!session)return;
  if(btn.hasAttribute('data-pv-lab')){showPVLab();return}
  if(btn.id==='pvMotion'){
    flowPaused=!flowPaused;
    document.querySelectorAll('.pvFlow,.haMap,.pvLabMap,.pvLanes').forEach(x=>x.dataset.paused=String(flowPaused));
    btn.textContent=flowPaused?'پخش حرکت':'توقف حرکت';
    btn.setAttribute('aria-pressed',String(flowPaused));return;
  }
  if(btn.id==='pvAdvisor'){showAdvisor();return}
  if(btn.dataset.intent&&Object.hasOwn(goals,btn.dataset.intent)){
    adviceIntent=btn.dataset.intent;
    document.querySelectorAll('[data-intent]').forEach(x=>x.setAttribute('aria-pressed',String(x===btn)));
    $('pvDecision').dataset.mode=goals[adviceIntent][1];
    $('pvDecision').innerHTML=decision();return;
  }
  if(btn.id==='pvAdopt'){
    const key=goals[adviceIntent][1];
    $('detail').close();
    if(archivedOnly())$('previewMethods').click();
    else startWizard(key==='single'?'single':'pool');
    chooseMode(key);return;
  }
  if(btn.dataset.pick||btn.dataset.unpick||btn.dataset.use){
    const port=Number(btn.dataset.pick||btn.dataset.unpick||btn.dataset.use);
    if(!observedRows().some(r=>r.port===port))return;
    if(btn.dataset.use){picked=[port];$('detail').close()}
    else if(picked.includes(port))picked=picked.filter(n=>n!==port);
    else if(btn.dataset.pick&&picked.length<3)picked.push(port);
    updatePicks();
    if(btn.dataset.use)$('pvSelection').querySelector('[data-copy-entry]')?.focus();
    return;
  }
  if(btn.id==='pvCompare'){comparePicked();return}
  if(btn.id==='pvReset'){picked=[];updatePicks();$('pvFind').focus();return}
  if(btn.dataset.region&&$('pvFilter')){
    $('pvFind').value='';
    $('pvFilter').value=pathFilter===btn.dataset.region?'':btn.dataset.region;
    applyPathFilters();$('pvFilter').focus({preventScroll:true});
    $('pvRows').querySelector('.pvRoute')?.scrollIntoView({block:'nearest'});
  }
  if(btn.id==='pvClear'){$('pvFind').value='';$('pvFilter').value='';applyPathFilters();$('pvFind').focus()}
  if(btn.dataset.inspect){
    const row=observedRows().find(r=>r.port===Number(btn.dataset.inspect));
    if(row)modal('ورودی '+row.port+' · '+labelCountry(row.country),routeDetail(row));
  }
  if(btn.dataset.copyEntry&&observedRows().some(r=>r.port===Number(btn.dataset.copyEntry))){
    try{await navigator.clipboard.writeText('127.0.0.1:'+btn.dataset.copyEntry);btn.textContent='کپی شد'}
    catch{btn.textContent='127.0.0.1:'+btn.dataset.copyEntry}
  }
});
$('typeChoice').insertAdjacentHTML('beforebegin',modeChooser());
$('typeChoice').hidden=true;
$('setup').addEventListener('close',()=>{draftCount=1;draftGateways=[]});
$('signOut').addEventListener('click',()=>{picked=[];pathOrder='port';draftGateways=[];draftCount=1});
$('nodes').addEventListener('click',event=>{
  const button=event.target.closest('button[data-delete]');
  if(button&&count>2&&!pending)draftGateways.splice(Number(button.dataset.delete),1);
},true);
$('strategy').onchange=()=>chooseMode($('strategy').value);
