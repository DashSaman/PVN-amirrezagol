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
  if(!rows.length&&!notice&&!fallback&&!plans.length&&page==='home')return '';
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

'use strict';
// A binding owns only the new loopback socket. Existing listeners and their configuration stay untouched.
const flowAvailable=()=>hubState?.inputApi===1;
const flowTargets=()=>Object.entries(hubState?.targets||{});
function bindingLink(row){
  const key='port-'+row.port;
  if(!flowAvailable()||!hubState.targets?.[key]?.fresh)return '';
  return `<button type="button" class="secondary pvLink" data-bind-target="${key}">${icon('link')}استفاده در ورودی جدید</button>`;
}
function targetName(t){
  return t?.mode==='forward'?(t.label||'پورت رله')+' · '+t.port:!t?'خارج از دسترس':(t.mode==='iran-auto'?'کلاستر ایران':labelCountry(t.country)+' · '+(t.mode==='plan'?'طرح تأییدشده':choiceTitle(t.mode)))+' · '+t.port;
}
const pvModes={
  priority:['اولویت و پشتیبان','تا وقتی مسیر اصلی سالم است، اتصال تازه از آن می‌گذرد.'],
  latency:['کمترین تأخیر','وقتی مسیر دیگری به‌اندازهٔ کافی سریع‌تر و پایدار باشد، انتخاب می‌شود.'],
  least:['کمترین اتصال','مسیر سالمی که در این ورودی اتصال باز کمتری دارد انتخاب می‌شود.'],
  sticky:['مسیر ثابت مشتری','با نام یکسان و مجموعهٔ تونل‌های یکسان، یک مسیر ثابت انتخاب می‌شود. در خرابی به پشتیبان می‌رویم و پس از پایداری برمی‌گردیم.'],
  spread:['توزیع نوبتی','هر اتصال تازه به نوبت از یکی از مسیرهای سالم می‌گذرد.']
};
const pvNum=x=>Number(x).toLocaleString('fa-IR',{maximumFractionDigits:2});
const pvVolume=x=>x>=1048576?pvNum(x/1048576)+' MiB':x>=1024?pvNum(x/1024)+' KiB':pvNum(x)+' B';
const pvAt=ts=>new Date(ts*1000).toLocaleTimeString('fa-IR',{hour:'2-digit',minute:'2-digit',second:'2-digit'});
const pvReason={resume:'انتقال نشست باز',outage:'اختلال مسیر',available:'بازگشت ارتباط',preferred:'بازگشت به اولویت بالاتر',faster:'تأخیر کمتر'};
const pvBlock={paused:'توقف پذیرش تازه',volume:'پایان حجم',concurrency:'تکمیل ظرفیت',expired:'پایان اعتبار'};
function pvRouteTitle(k){
  return k?targetName(hubState.targets[k])+(k.startsWith('plan-')?' · '+k.slice(5):''):'بدون مسیر';
}
function pvRouteOptions(row){
  if(!hubState.laneApi)return '';
  const o=row?.options||{}, numeric=(k,title,min,max,base)=>`<label>${title}<input type="number" dir="ltr" inputmode="numeric" name="${k}" required min="${min}" max="${max}" value="${o[k]??base}"></label>`;
  const hour=(k,title)=>`<label>${title}<select name="${k}">${Array.from({length:25},(_,i)=>`<option value="${i-1}" ${i-1===(o[k]??-1)?'selected':''}>${i?fa(i-1)+' UTC':'خاموش'}</option>`).join('')}</select></label>`;
  const expiry=o.expires?new Date(o.expires*1000-new Date(o.expires*1000).getTimezoneOffset()*60000).toISOString().slice(0,16):'';
  return `<div class="pvLanePolicy"><label>روش انتخاب مسیر<select id="pvStrategy" name="strategy">${Object.entries(pvModes).map(([v,[title]])=>`<option value="${v}" ${v===o.strategy?'selected':''}>${title}</option>`).join('')}</select></label>
    <p class="pvFine" id="pvHint" aria-live="polite"></p>
    <details id="pvRecovery"><summary>بازگشت خودکار و ساعت سکوت</summary><div class="pvFields">
    ${numeric('hold','پایداری لازم (ثانیه)',5,3600,30)}${numeric('margin','حداقل بهبود تأخیر (٪)',5,80,20)}
    ${numeric('budget','سقف تغییر در ۲۴ ساعت',1,144,24)}${hour('quietFrom','شروع سکوت') }${hour('quietTo','پایان سکوت')}</div>
    <p class="pvFine">زمان سکوت و سقف تغییر فقط برای بهینه‌سازی و بازگشت هستند. در خرابی مسیر، پشتیبان بلافاصله بررسی می‌شود.</p></details>
    <details id="pvLimits"><summary>مشتری، حجم و سرعت</summary><div class="pvFields">
    <label>نام مشتری<input maxlength="40" name="customer" value="${esc(o.customer||'')}" autocomplete="off"></label>
    <label>پایان اعتبار به وقت محلی<input type="datetime-local" dir="ltr" name="expiry" value="${expiry}" max="2099-12-31T23:59"></label>
    ${numeric('maxOpen','تعداد اتصال هم‌زمان',0,20,0)}${numeric('limitMiB','حجم ورودی (MiB)',0,10485760,0)}
    ${numeric('rateKiB','سرعت هر جهت هر اتصال (KiB/s)',0,1048576,0)}</div>
    <p class="pvFine">صفر یعنی بدون محدودیت اضافه. پایان حجم و اعتبار مانع اتصال بعدی می‌شود. شمارنده‌ها در حافظه‌اند و برای صدور صورتحساب مناسب نیستند.</p></details>
    <label class="check"><input type="checkbox" name="fast" ${o.fast===false?'':'checked'}>انتقال مستقیم در هستهٔ لینوکس در صورت پشتیبانی</label>
    <p class="pvFine">برای دو سوکت TCP محلی و بدون سقف سرعت، پنل از splice استفاده می‌کند. مسیر SSH از انتقال عادی استفاده می‌کند.</p></div>`;
}
function pvInputOptions(form){
  const out=Object.fromEntries(new FormData(form));
  out.protected=!!$('pvProtect')?.checked;
  out.mirror=out.protected&&!!$('pvMirror')?.checked;
  out.fast=!out.protected&&form.elements.fast.checked;
  out.expires=out.expiry?Math.floor(new Date(out.expiry).getTime()/1000):0;
  delete out.expiry;
  for(const key of ['maxOpen','limitMiB','rateKiB','hold','margin','budget','quietFrom','quietTo'])out[key]=Number(out[key]);
  return out;
}
function pvLaneReport(row){
  const o=row.options;
  const desc=row.blocked?pvBlock[row.blocked]:row.selected?'مسیر '+fa(row.targets.indexOf(row.selected)+1)+' منتخب':row.targets.some(k=>row.lanes[k].up)?'توزیع فعال':'بدون مسیر';
  const event=row.events[0];
  return `<article class="pvLanes" data-paused="${flowPaused}">
    <div class="pvLaneTitle"><bdi>127.0.0.1:${row.port}</bdi>${o.customer?`<strong>${esc(o.customer)}</strong>`:''}
    <span>${pvModes[o.strategy][0]}</span><span class="${row.blocked?'uncertain':'ok'}">${desc}</span>
    <button class="secondary" type="button" data-bind-edit="${row.port}">انتخاب تونل</button>
    <button class="plain" type="button" data-pv-intake="${row.port}" data-revision="${esc(row.revision)}">${row.blocked==='paused'?'ادامهٔ پذیرش':'توقف پذیرش تازه'}</button></div>
    ${row.protected?`<div class="pvStreamState"><strong>${o.mirror?'دو مسیر هم‌زمان':'پشتیبان گرم'} · TCP / mTLS</strong><span>${fa(row.readyStreams)} از ${fa(row.open)} با پشتیبان آماده</span>
      <span>${fa(row.migrations)} انتقال نشست</span><span>${fa(row.interrupted)} وقفهٔ ناموفق</span>
      ${row.recoveryMs==null?'':`<span>تأیید پس از تغییر · <bdi>${pvNum(row.recoveryMs)} ms</bdi></span>`}</div>`:''}
    ${row.targets.map((k,i)=>{
      const r=row.lanes[k],n=row.streams[k]||0;
      const state=!r.observed?'در انتظار سنجش':!r.up?'خارج از دسترس':r.bad?'در حال بررسی':row.selected===k?'منتخب':'سالم';
      return `<div class="pvLane ${r.up?n?'live':'ready':'lost'}">
        <b>${fa(i+1)}</b><svg viewBox="0 0 96 10" preserveAspectRatio="none" aria-hidden="true"><path d="M1 5H95"/></svg>
        <bdi>${esc(pvRouteTitle(k))}</bdi><span>${state}</span>
        <bdi title="زمان بررسی سلامت مسیر">${r.ms==null?'—':pvNum(r.ms)+' ms'}</bdi><span>${fa(n)} اتصال</span></div>`;
    }).join('')}
    <div class="pvLaneFoot"><span>ترافیک <bdi>${pvVolume(row.bytes)}</bdi>${o.limitMiB?' از '+pvNum(o.limitMiB)+' MiB':''}</span>
    ${row.protected && row.uploaded!=null && row.downloaded!=null?'<span>ارسال <bdi>'+pvVolume(row.uploaded)+'</bdi></span><span>دریافت <bdi>'+pvVolume(row.downloaded)+'</bdi></span>':''}
    <span>${row.protected?'قطعهٔ تکراری حذف‌شده '+fa(row.duplicates||0):'سهم هسته <bdi>'+pvVolume(row.kernelBytes)+'</bdi>'}</span><span>${fa(row.changes)} تغییر مسیر ورودی</span>
    ${o.expires?`<span>اعتبار تا ${new Date(o.expires*1000).toLocaleString('fa-IR')}</span>`:''}
    <button class="plain" type="button" data-pv-history="${row.port}">${event?pvReason[event.reason]+' · '+pvAt(event.at)+' · ':''}سنجش و تاریخچه</button></div>
    </article>`;
}
function pvEngineWizard(){
  const titles={mesh:'دو ورودی ایران و دو رله',tls:'اتصال معکوس با TLS',reverse:'اتصال معکوس با امکان تجمیع',ssh:'کانال کنترل روی SSH',fixed:'مقصد ثابت با VLESS'};
  const transports={tls:['tcp','websocket'],reverse:['tcp','tcpmux','ws','wsmux'],ssh:['tcp'],fixed:['tcp']};
  const field=(id,label,value,type='text')=>`<label>${label}<input required type="${type}" dir="ltr" id="pvE_${id}" value="${value}" ${type==='number'?'min="1024" max="65535"':''}></label>`;
  modal('راه‌اندازی مسیر مستقل',`<div class="pvEditor pvEngines">
    <label>نوع مسیر<select id="pvEngine">${Object.entries(titles).map(([v,t])=>`<option value="${v}">${t}</option>`).join('')}</select></label>
    <p class="pvFine" id="pvEngineHint"></p><form class="pvEngineFields" id="pvEngineFields"></form>
    <span id="pvEngineError" role="alert"></span>
    <section class="pvEnginePreview"><strong>فرمان ساخت در لینوکس</strong><pre dir="ltr" id="pvEngineCommand"></pre>
    <button class="secondary" type="button" id="pvEngineCopy">کپی فرمان</button></section>
    <p id="pvEngineNext" class="pvFine"></p><p class="pvFine">این فرم فرمان را می‌سازد و چیزی روی سرور اجرا نمی‌کند. نشانی‌ها نمونه‌اند. از پورت‌های آزاد و فایل‌های مخصوص همین مسیر استفاده کنید.</p>
    </div>`);
  const fields=$('pvEngineFields'),choice=$('pvEngine'),copy=$('pvEngineCopy'),out=$('pvEngineCommand');
  const validIP=ip=>{
    const a=ip.split('.');
    if(a.length!==4||!a.every(t=>/^(0|[1-9]\d{0,2})$/.test(t)&&Number(t)<256))return false;
    return a[0]==='10'||a[0]==='127'||(a[0]==='172'&&+a[1]>=16&&+a[1]<=31)||(a[0]==='192'&&a[1]==='168');
  };
  function renderCommand(){
    const get=id=>$('pvE_'+id)?.value.trim()||'';
    const ports=Array.from(fields.querySelectorAll('input[type="number"]')).map(el=>el.value);
    const ips=Array.from(fields.querySelectorAll('input[type="text"]')).map(el=>el.value.trim());
    const mesh=choice.value==='mesh',ssh=choice.value==='ssh';
    let error='';
    if(!ips.every(validIP)||new Set(ips).size!==ips.length)error='نشانی خصوصی IPv4 هر میزبان باید معتبر و متفاوت باشد.';
    if(!ports.every(p=>/^[1-9]\d{3,4}$/.test(p)&&+p>=1024&&+p<=65535)||new Set(ports).size!==ports.length)
      error='پورت‌های متفاوت از ۱۰۲۴ تا ۶۵۵۳۵ وارد کنید.';
    const name=ssh?'tls':choice.value;
    $('pvEngineError').textContent=error;
    out.parentElement.hidden=!!error;
    copy.textContent='کپی فرمان';
    out.textContent=error?'':mesh?
      `pvnetwork protect mesh ./mesh --controller ${get('controller')} --origin ${get('origin')} --country ${get('country')} --port ${get('port')} --service ${get('app')} --edge-port ${get('edge')} --relay-port ${get('relay')} --lane ${get('e1')},${get('r1')} --lane ${get('e2')},${get('r2')}`:
      `pvnetwork engine create ${name} ./lane-${get('entry')} --entry ${get('entry')} --control ${get('control')} --service ${get('port')} --transport ${get('transport')} --listen ${get('host')||'127.0.0.1'}${ssh?' --via '+get('via'):''}`;
  }
  function change(){
    const mode=choice.value,mesh=mode==='mesh';
    const port=(k,t,v)=>field(k,t,v,'number');
    const info={mesh:'در قطع یکی از دو رله یا ورودی ایران، دو سر اتصال روی کنترل‌کننده و میزبان سرویس زنده می‌مانند.',
      tls:'روی شبکهٔ خصوصی یا GRE آماده، آدرس سمت کنترل را وارد کنید. ورودی TCP فقط محلی است.',
      reverse:'اتصال معکوس روی شبکهٔ خصوصی یا GRE آماده. برای هر مسیر یک پوشهٔ جدا بسازید.',
      fixed:'یک جفت مستقل برای مقصد ثابت روی شبکهٔ خصوصی. ارتباط سرویس باید خودش رمزگذاری شود.',
      ssh:'روی میزبان سرویس ابتدا کانال کنترل را با pvnetwork engine ssh و کلید میزبان تأییدشده آماده کنید.'};
    $('pvEngineHint').textContent=info[mode];
    fields.innerHTML=mesh?`<label>کشور خروجی<select id="pvE_country" dir="ltr">${['DE','FI','US','TR','NL','FR','GB','SE','CA','AE'].map(x=>`<option>${x}</option>`).join('')}</select></label>${port('app','پورت برنامهٔ مقصد',26118)}
      ${field('controller','کنترل‌کننده','10.201.0.1')}${field('origin','میزبان سرویس','10.201.0.6')}
      ${field('e1','ورودی ایران ۱','10.201.0.2')}${field('r1','رلهٔ مسیر ۱','10.201.0.4')}
      ${field('e2','ورودی ایران ۲','10.201.0.3')}${field('r2','رلهٔ مسیر ۲','10.201.0.5')}
      ${port('port','پورت انتهای امن',26117)}${port('edge','پورت ورودی‌ها',26119)}${port('relay','پورت رله‌ها',26120)}`:
      `<label>روش انتقال<select id="pvE_transport" dir="ltr">${transports[mode].map(v=>`<option>${v}</option>`).join('')}</select></label>
      ${mode==='ssh'?port('via','پورت محلی SSH',26550):field('host',mode==='fixed'?'نشانی سمت سرویس':'نشانی سمت کنترل','127.0.0.1')}
      ${port('entry','ورودی محلی موتور',26201)}${port('control','پورت ارتباط',26301)}${port('port','پورت انتهای امن',26117)}`;
    $('pvEngineNext').textContent=mesh?'هر میزبان فقط فایل خودش را نیاز دارد. دو ورودی و دو رله را با protect hop، مقصد را با protect service و کنترل‌کننده را با protect enroll آماده کنید.':
      'این حالت به نرم‌افزار جانبی نیاز دارد. برای دیدن هش فایل‌های سازگار، pvnetwork engine pins و برای اجرای هر سمت، engine run را به کار ببرید. دو پورت محلی موتور را با protect pair و دو گزینهٔ ‎--forward به یک انتهای امن متصل کنید.';
    renderCommand();
  }
  fields.onsubmit=e=>e.preventDefault();
  fields.oninput=renderCommand;
  choice.onchange=change;
  copy.onclick=async()=>{
    if(!out.textContent)return;
    try{await navigator.clipboard.writeText(out.textContent);copy.textContent='کپی شد'}
    catch{const range=document.createRange();range.selectNodeContents(out);const s=window.getSelection();s.removeAllRanges();s.addRange(range);copy.textContent='متن انتخاب شد'}
  };
  change();
}
function pvSources(){
  if(!hubState.laneApi||page!=='links')return '';
  return `<div class="pvSources"><button type="button" class="secondary" data-pv-plans>${icon('plus')}افزودن تونل به فهرست</button><button type="button" class="secondary" data-pv-engines>موتورها و رله‌ها</button>${flowTargets().filter(([,t])=>t.mode==='plan').map(([key,t])=>`<span><bdi>${esc(pvRouteTitle(key))}</bdi> · ${t.fresh?'نشست باز':'قطع'} <button class="plain" type="button" data-pv-detach="${esc(key)}">جداسازی</button></span>`).join('')}</div>`;
}
$('pvConsent').onchange=()=>{$('pvAttach').disabled=!$('pvConsent').checked};
$('pvAttach').onclick=()=>run('در حال بررسی تونل و کشور خروجی…',async()=>{
  if(!reviewData||demo||!$('pvConsent').checked)return;
  hubState=await direct('ha-attach',{confirmed:true,confirmation:reviewData.confirmation});
  reviewData=null;ticket='';$('setup').close();page='links';render();
});
function pvWatch(items){
  const flags=[];
  for(const row of items){
    const paths=Object.values(row.lanes||{});
    let warning='';
    if(row.blocked)warning=pvBlock[row.blocked];
    else if(paths.length&&!paths.some(p=>p.up))warning='همهٔ مسیرها قطع‌اند';
    else if(row.protected&&row.open>row.readyStreams)warning='بعضی نشست‌ها پشتیبان آماده ندارند';
    else if(paths.some(p=>!p.up))warning='برخی مسیرها از دسترس خارج‌اند';
    else if(row.options?.expires&&row.options.expires-Date.now()/1000<259200)warning='کمتر از سه روز تا انقضا';
    else if(row.options?.limitMiB&&row.bytes>=.9*row.options.limitMiB*1048576)warning='مصرف بالای ۹۰ درصد';
    if(warning)flags.push(`<span>ورودی ${fa(row.port)} · ${warning}</span>`);
  }
  return flags.length?`<div class="pvAlerts" role="status"><strong>نیاز به بررسی</strong>${flags.join('')}</div>`:'';
}
function pvClientRows(){
  const rows=hubState.inputs.filter(x=>x.options?.customer).sort((a,b)=>(a.options.expires||Infinity)-(b.options.expires||Infinity));
  modal('مشتریان و اعتبار ورودی‌ها',`<div class="pvEditor"><p class="pvFine">هر ردیف یک ورودی است. تمدید، مصرف را صفر نمی‌کند. فایل اتصال فقط روی میزبان پنل قابل استفاده است.</p>
    ${rows.map(row=>{
      const o=row.options;
      return `<div class="pvEvent pvCustomer"><strong>${esc(o.customer)}</strong> · <bdi>127.0.0.1:${row.port}</bdi>
        <p>${o.expires?new Date(o.expires*1000).toLocaleString('fa-IR'):'بدون انقضا'} · ${row.blocked?pvBlock[row.blocked]:'مجاز'}</p>
        <span>مصرف <bdi>${pvVolume(row.bytes)}</bdi> ${o.limitMiB?' از '+pvNum(o.limitMiB)+' MiB':''} · ${fa(row.open)} اتصال</span>
        ${o.limitMiB?`<progress max="100" value="${Math.min(100,row.bytes/1048576/o.limitMiB*100)}" aria-label="درصد مصرف"></progress>`:''}
        <div class="pvEditorActions">${o.expires?`<label>روز تمدید<input type="number" id="pvDays${row.port}" dir="ltr" min="1" max="365" value="30"></label><button class="secondary" data-pv-renew="${row.port}" data-revision="${esc(row.revision)}">تمدید</button>`:''}
        <button class="plain" data-pv-config="${row.port}">فایل اتصال محلی</button></div></div>`;
    }).join('')||'<p>هنگام ویرایش ورودی، در بخش «مشتری، حجم و سرعت» نام مشتری را ثبت کنید.</p>'}
    </div>`);
}
function bindingList(){
  if(!session||!flowAvailable())return '';
  const items=hubState.inputs||[];
  const enabled=flowTargets().some(([,x])=>x.fresh);
  return `<section class="block pvBindings"><div class="blockHead"><h2>${icon('link')} ورودی‌های مستقل</h2>
    <button class="primary push" type="button" data-bind-new ${enabled?'':'disabled'}>${icon('plus')}افزودن ورودی</button></div>
    ${items.length?`<div class="pvCustomersBar"><button type="button" class="secondary" data-pv-clients>مشتریان و تمدید</button><small>${fa(items.reduce((sum,row)=>sum+row.open,0))} اتصال باز</small></div>`:''}
    ${pvWatch(items)}
    ${pvSources()}
    ${items.map(row=>row.options?pvLaneReport(row):`<div class="pvBinding"><div><small>پورت ورودی · SOCKS5</small><bdi>127.0.0.1:${row.port}</bdi></div>
      <div class="pvBindingPath">${row.targets.map((k,i)=>`<span class="${hubState.targets[k]?.fresh?'ok':'uncertain'}">${i?'پشتیبان '+fa(i):'اصلی'} · <bdi>${esc(targetName(hubState.targets[k]))}</bdi>${row.streams[k]?' · '+fa(row.streams[k])+' اتصال':''}</span>`).join('')}</div>
      <span>${fa(row.open)} اتصال</span><button type="button" class="secondary" data-bind-edit="${row.port}">انتخاب تونل</button></div>`).join('')}
    <p class="pvFine">${!enabled?'تونل SOCKS5 تأییدشده با کشور مشخص یا کلاستر محلی سالم لازم است.':'برای هر پورت، تونل اصلی و پشتیبان‌های هم‌کشور را انتخاب کنید. تنظیم فقط روی اتصال‌های جدید به همین پورت اثر دارد.'}
    ورودی‌ها روی میزبان پنل فعال‌اند و پس از پایان فرایند پنل باید دوباره ساخته شوند.</p></section>`;
}
function bindingEditor(row,first){
  const targets=flowTargets(),busy=new Set((hubState.inputs||[]).map(x=>x.port));
  let port=23000;
  while(busy.has(port)&&port<23999)port++;
  let keys=row?[...row.targets]:[first||targets.find(([,t])=>t.fresh)?.[0]||''];
  const version=row?row.revision:'new';
  const protectDefault=!!row?.protected||(!row&&hubState.targets[keys[0]]?.mode==='forward');
  const meshMode=targets.some(([,t])=>t.mesh);
  const permitted=t=>$('pvProtect')?.checked?t.country===hubState.protectCountry&&(!meshMode||t.mesh):t.mode!=='forward';
  const choices=(i,keep)=>{
    const cc=row?.country||hubState.targets[keys[0]]?.country;
    const available=targets.filter(([key,t])=>permitted(t)&&t.fresh&&(!i&&!row||t.country===cc)&&(!keep||key===keys[i]||!keys.includes(key)));
    return `<option value="">${i?'انتخاب پشتیبان':'انتخاب مسیر اصلی'}</option>`+available.map(([key,t])=>`<option value="${esc(key)}" ${key===keys[i]?'selected':''}>${esc(pvRouteTitle(key))}</option>`).join('');
  };
  modal(row?'انتخاب تونل ورودی '+row.port:'افزودن ورودی مستقل',`<form id="pvInputForm" class="pvEditor">
    <label>پورت محلی جدید · ۲۳۰۰۰ تا ۲۳۹۹۹<input dir="ltr" id="pvListen" inputmode="numeric" required value="${row?.port||port}" ${row?'readonly':''}></label>
    <section class="pvProtectBox"><label class="check"><input type="checkbox" id="pvProtect" ${protectDefault?'checked':''} ${row||!hubState.protectCountry?'disabled':''}>حفظ نشست باز هنگام قطع تونل</label>
      <p class="pvFine" id="pvProtectNote"></p>
      ${flowTargets().some(([,t])=>t.mesh)?'<p class="pvFine">دو جفت ایران و رله را انتخاب کنید. اتصال روی کنترل‌کننده و میزبان سرویس نگه داشته می‌شود. از دست رفتن این دو سر می‌تواند نشست را قطع کند.</p>':''}
      <label id="pvMirrorBox" class="check" hidden><input type="checkbox" id="pvMirror" ${row?.options?.mirror?'checked':''}>ارسال هم‌زمان از دو مسیر برای کاهش مکث</label>
      <p id="pvMirrorHint" class="pvFine" hidden>هر دو مسیر دادهٔ کامل را می‌فرستند. دو سر اتصال دادهٔ تکراری را حذف می‌کنند. مصرف شبکه می‌تواند دو برابر شود. فقط برای اتصال‌های جدید.</p>
      ${hubState.protectCountry?'':`<details><summary>آماده‌سازی رلهٔ مشترک</summary><p class="pvFine">روی میزبان مدیریت، برای دو ورودی ایران و دو رله از <bdi>pvnetwork protect mesh --help</bdi> استفاده کنید. هر دو مسیر باید به همان سرویس دارای هویت معتبر برسند. این قابلیت روی اتصال‌های قبلی اعمال نمی‌شود.</p></details>`}
    </section>
    <div id="pvTargets"></div>
    <button id="pvMore" type="button" class="plain">${icon('plus')}افزودن پشتیبان</button>
    ${pvRouteOptions(row)}
    <p class="pvFine">این پورت فقط روی میزبان پنل است. پورت‌ها و قواعد مسیریابی قبلی حفظ می‌شوند.</p>
    <label class="check"><input id="pvAgree" type="checkbox" required>انتخاب تونل برای اتصال‌های جدید این ورودی را تأیید می‌کنم.</label>
    <p id="pvInputError" role="alert" hidden></p>
    <div class="pvEditorActions"><button type="submit" class="primary">${row?'اعمال انتخاب':'ساخت ورودی'}</button>
    ${row?`<button type="button" class="plain" id="pvRemoveInput" ${row.open?'disabled':''}>حذف همین ورودی</button>`:''}</div></form>`);
  const form=$('pvInputForm'),alert=$('pvInputError');
  function protectNote(){
    const active=$('pvProtect').checked;
    $('pvProtectNote').textContent=active?
      'ورودی TCP برای یک سرویس ثابت در سمت مقصد '+labelCountry(hubState.protectCountry||row.country)+' است. دو مسیر هم‌کشور لازم است. میزبان نگهدارندهٔ نشست باید در دسترس بماند.':
      (hubState.protectError?'پروفایل رله نامعتبر است. ':!hubState.protectCountry?'هنوز رله‌ای ثبت نشده است. ':'')+'حالت عادی SOCKS5 فقط مسیر اتصال‌های جدید را عوض می‌کند.';
    $('pvMirrorBox').hidden=$('pvMirrorHint').hidden=!active;
    if(form.elements.fast){
      form.elements.fast.disabled=active;
      form.elements.fast.closest('label').hidden=active;
      form.elements.fast.closest('label').nextElementSibling.hidden=active;
    }
  }
  $('pvProtect').onchange=()=>{
    protectNote();
    keys=keys.filter(k=>hubState.targets[k]&&permitted(hubState.targets[k]));
    if(!keys.length)keys=[targets.find(([,t])=>t.fresh&&permitted(t))?.[0]||''];
    draw();
  };
  protectNote();
  function draw(){
    $('pvTargets').innerHTML=keys.map((key,i)=>`<div class="pvTarget"><label>${i?'پشتیبان '+fa(i):'تونل اصلی'}<select data-route-index="${i}" required>${choices(i,true)}</select></label>
      ${i?`<button type="button" class="square" title="انتخاب به عنوان اصلی" aria-label="اصلی کردن پشتیبان ${fa(i)}" data-swap="${i}" ${key?'':'disabled'}>↑</button><button type="button" class="square" aria-label="حذف پشتیبان ${fa(i)}" data-drop="${i}">×</button>`:''}</div>`).join('');
    $('pvMore').hidden=keys.length>=(hubState.laneApi?8:4)||!keys[0]||keys.some(k=>!k)||!targets.some(([k,t])=>permitted(t)&&t.fresh&&!keys.includes(k)&&t.country===hubState.targets[keys[0]]?.country);
    $('pvAgree').checked=false;
  }
  draw();
  if($('pvStrategy')){
    const update=()=>{
      const mode=$('pvStrategy').value;
      $('pvHint').textContent=pvModes[mode][1];
      form.elements.customer.required=mode==='sticky';
      if(mode==='sticky'&&!form.elements.customer.value)$('pvLimits').open=true;
      $('pvRecovery').hidden=['least','spread'].includes(mode);
      form.elements.margin.closest('label').hidden=mode!=='latency';
    };
    $('pvStrategy').onchange=update;
    update();
    form.oninput=e=>{if(e.target.id!=='pvAgree')$('pvAgree').checked=false};
    form.addEventListener('invalid',e=>{const box=e.target.closest('details');if(box)box.open=true},true);
  }
  form.onchange=e=>{
    if(!e.target.hasAttribute('data-route-index'))return;
    const i=Number(e.target.dataset.routeIndex);
    keys[i]=e.target.value;
    if(!i)keys=keys.filter((k,j)=>!j||hubState.targets[k]?.country===hubState.targets[keys[0]]?.country);
    draw();
  };
  form.onclick=e=>{
    const button=e.target.closest('button');
    if(!button)return;
    if(button.id==='pvMore'){keys.push('');draw()}
    if(button.dataset.swap){const idx=Number(button.dataset.swap);[keys[0],keys[idx]]=[keys[idx],keys[0]];draw()}
    if(button.dataset.drop){keys.splice(Number(button.dataset.drop),1);draw()}
    if(button.id==='pvRemoveInput'&&confirm('فقط این پورت مستقل و بدون اتصال حذف شود؟'))submit(true);
  };
  let saving=false;
  async function submit(remove){
    if(saving||hubBusy||!session)return;
    const value=asNumber($('pvListen').value);
    const n=Number(value);
    if(!/^23[0-9]{3}$/.test(value)){alert.hidden=false;alert.textContent='پورت بین ۲۳۰۰۰ و ۲۳۹۹۹ لازم است.';return}
    const data={port:n,targets:keys.slice(),revision:version,confirmed:true};
    if(!remove&&hubState.laneApi){
      data.options=pvInputOptions(form);
      if(data.options.protected&&(keys.length<2||keys.some(k=>hubState.targets[k]?.country!==hubState.protectCountry))){
        alert.textContent='دو مسیر یا بیشتر از کشور رله انتخاب کنید.';alert.hidden=false;return;
      }
    }
    saving=true;hubBusy=true;form.setAttribute('inert','');
    try{
      const answer=await direct(remove?'ha-unbind':'ha-bind',data);
      if(!answer?.inputApi)throw new Error('نسخهٔ کنترل‌کننده را بررسی کنید.');
      hubState=answer;
      if(form.isConnected)$('detail').close();
      render();
      notify(remove?'ورودی مستقل حذف شد.':'ورودی محلی 127.0.0.1:'+n+' آماده است.');
    }catch(error){alert.hidden=false;alert.textContent=error.message}
    finally{saving=false;hubBusy=false;form.removeAttribute('inert')}
  }
  form.onsubmit=e=>{e.preventDefault();submit(false)};
}
const pvLocalDashboard=localDashboard;
localDashboard=function(){
  return (page==='links'||page==='home'&&hubState?.inputs?.length?bindingList():'')+pvLocalDashboard();
};
const pvIngressPage=ingressPage;
ingressPage=function(){
  const original=pvIngressPage();
  if(hubState.running)return original+(hubState.mode==='local'?bindingList():'');
  const waiting=hubState.waiting||[];
  const local=hubKind==='local';
  const board=`<section class="block pvCluster"><div class="blockHead"><h2>${icon('network')} سرورهای ایران</h2>
    <span class="push pill">${local?fa(waiting.length)+' از ۴ ثبت شده':'پایش HTTPS و تغییر DNS'}</span></div>
    <div class="pvClusterSteps"><span class="done">۱ · انتخاب روش</span><span class="${waiting.length>=2?'done':''}">۲ · ثبت سرورها</span><span>۳ · آزمون و شروع</span></div>
    ${local?`<div class="pvSpine"><div class="pvHub">${icon('switch')}<strong>کنترل‌کنندهٔ مستقل</strong><small>SOCKS5 · TCP</small></div>
      <div class="pvWaiting">${Array.from({length:Math.min(4,Math.max(2,waiting.length+1))},(_,i)=>{
        const m=waiting[i];
        return m?`<div class="pvPeer">${flag('IR')}<span>${i?'پشتیبان '+fa(i):'اصلی'}<bdi>${esc(m.host)} · ${esc(m.country)}</bdi></span>
          ${i&&flowAvailable()?`<button class="plain" data-promote="${i}">اولویت اول</button>`:''}<button type="button" class="plain" data-unjoin="${i}" aria-label="آزاد کردن عضو ${fa(i+1)}">×</button></div>`:
          `<button class="pvPeer emptySlot" type="button" data-pv-join>${icon('plus')}افزودن سرور ${i?'پشتیبان':'اصلی'}</button>`;
      }).join('')}</div></div>
      <p class="pvFine">هر عضو باید روی دستگاه جدا و با خروجی هم‌کشور باشد. کنترل‌کننده روی میزبان سوم می‌ماند. قطع خودِ سرور می‌تواند نشست‌های روی آن را ببندد.</p>`:
    `<p class="pvFine">این روش به ورودی‌های دارای HTTPS معتبر و یک رکورد اختصاصی نیاز دارد. کاربران بعد از تازه‌شدن کش DNS مقصد جدید را می‌بینند.</p>`}
    <button class="plain" type="button" data-pv-lab>${icon('play')} تمرین جابه‌جایی با سه سرور فرضی</button></section>`;
  return board+original.replace(/<div class="haChoices">[\s\S]*?<\/div>(?=\s*(?:<div class="plan"|<button data-create|<p class="haNote"))/,'');
};
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b||!session||hubBusy)return;
  if(b.hasAttribute('data-bind-new')||b.dataset.bindTarget)bindingEditor(null,b.dataset.bindTarget);
  if(b.dataset.bindEdit){
    const row=hubState.inputs.find(x=>x.port===Number(b.dataset.bindEdit));
    if(row)bindingEditor(row);
  }
  if(b.dataset.promote){
    const before=hubState.waiting.map(x=>x.host),hosts=before.slice();
    hosts.unshift(...hosts.splice(Number(b.dataset.promote),1));
    hubAction('ha-reorder',{before,hosts,confirmed:true});
  }
  if(b.hasAttribute('data-pv-clients'))pvClientRows();
  if(b.dataset.pvIntake){
    const port=Number(b.dataset.pvIntake),row=hubState.inputs.find(x=>x.port===port);
    if(!row||row.revision!==b.dataset.revision)return;
    const paused=row.blocked!=='paused';
    if(confirm((paused?'پذیرش اتصال تازه را متوقف می‌کنید؟':'پذیرش اتصال تازه را فعال می‌کنید؟')+' نشست‌های باز حفظ می‌شوند.'))
      hubAction('ha-intake',{port,paused,revision:row.revision,confirmed:true});
  }
  if(b.dataset.pvRenew){
    const port=Number(b.dataset.pvRenew),field=$('pvDays'+port);
    if(!field.reportValidity()||!field.value)return;
    const days=field.valueAsNumber;
    if(confirm('اعتبار ورودی '+fa(port)+' به مدت '+fa(days)+' روز تمدید شود؟')){
      $('detail').close();
      hubAction('ha-renew',{port,days,revision:b.dataset.revision,confirmed:true});
    }
  }
  if(b.dataset.pvConfig){
    const row=hubState.inputs.find(x=>x.port===Number(b.dataset.pvConfig));
    if(!row)return;
    const item={format:'pvnetwork-local-v1',host:'127.0.0.1',port:row.port,protocol:row.protected?'tcp':'socks5',scope:'panel-host',expires:row.options.expires||null};
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(item,null,2)],{type:'application/json'}));
    link.download='pvnetwork-local-'+row.port+'.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
  }
  if(b.hasAttribute('data-pv-engines'))return pvEngineWizard();
  if(b.hasAttribute('data-pv-plans')){
    modal('انتخاب طرح تونل',`<div class="pvEditor"><p>یک طرح فعال را باز کنید. پس از تأیید هویت، گزینهٔ «افزودن به مسیرهای قابل انتخاب» را بزنید.</p>
    ${plans.map(p=>`<button class="secondary" data-pv-resume="${esc(p.id)}"><bdi>${esc(p.topology.sites.edge.host)} · ${esc(p.id)}</bdi> بررسی طرح</button>`).join('')}
    <button class="primary" data-pv-create>${icon('plus')} ساخت تونل جدید</button></div>`);
  }
  if(b.dataset.pvDetach&&confirm('نشست مدیریت این مسیرِ بدون وابستگی بسته شود؟ سرویس تونل روشن می‌ماند.'))hubAction('ha-detach',{confirmed:true,key:b.dataset.pvDetach});
  if(b.dataset.pvHistory){
    const row=hubState.inputs.find(x=>x.port===Number(b.dataset.pvHistory));
    if(row)modal('سنجش و تاریخچه · '+row.port,`<div class="pvEditor">
      <p class="pvFine">آخرین ۶۰ بررسی هر تونل. تأخیر، زمان پاسخ بررسی سلامت است. جیتر از اختلاف نمونه‌های پیاپی موفق محاسبه می‌شود.</p>
      ${row.targets.map(key=>{
        const r=row.lanes[key];
        return `<div class="pvEvent"><strong>${esc(pvRouteTitle(key))}</strong>
          <p>میانگین هموار ${r.average==null?'—':pvNum(r.average)+' ms'} · جیتر ${r.jitter==null?'—':pvNum(r.jitter)+' ms'}</p>
          <small>${r.samples?fa(r.failed)+' ناموفق از '+fa(r.samples)+' بررسی · '+pvAt(r.observed):'در انتظار اولین نمونه'}</small></div>`;
      }).join('')}
      <button type="button" class="secondary" data-pv-download="${row.port}">ذخیرهٔ گزارش بدون نام مشتری</button>
      <strong>آخرین تغییرها</strong>${row.events.length?'':'هنوز تغییری ثبت نشده است.'}
      ${row.events.map(e=>`<div class="pvEvent"><strong>${pvReason[e.reason]}</strong> · ${new Date(e.at*1000).toLocaleString('fa-IR')}<p><bdi>${esc(pvRouteTitle(e.before))}</bdi> ← <bdi>${esc(pvRouteTitle(e.after))}</bdi></p></div>`).join('')}</div>`);
  }
  if(b.dataset.pvDownload){
    const row=hubState.inputs.find(x=>x.port===Number(b.dataset.pvDownload));
    if(!row)return;
    const index=k=>row.targets.includes(k)?row.targets.indexOf(k)+1:null;
    const report={at:new Date().toISOString(),protected:!!row.protected,migrations:row.migrations,ready:row.readyStreams,interrupted:row.interrupted,recoveryMs:row.recoveryMs,strategy:row.options.strategy,country:row.country,bytes:row.bytes,uploaded:row.uploaded,downloaded:row.downloaded,kernelBytes:row.kernelBytes,open:row.open,changes:row.changes,
      paths:row.targets.map(k=>({index:index(k),...row.lanes[k]})),
      events:row.events.map(e=>({at:e.at,reason:e.reason,from:index(e.before),to:index(e.after)}))};
    const link=document.createElement('a');
    link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
    link.download='pvnetwork-health.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),3000);
  }
  if(b.hasAttribute('data-pv-join')){
    const available=plans.filter(p=>!(hubState.waiting||[]).some(row=>row.host===p.topology.sites.edge.host));
    modal('افزودن سرور ایران',`<div class="pvEditor"><p>یک طرح نصب‌شده را بررسی کنید یا طرح تازه بسازید. پس از تأیید هویت، «افزودن به کلاستر ایران» را بزنید.</p>
      ${available.map(p=>`<button class="secondary" data-pv-resume="${esc(p.id)}"><bdi>${esc(p.topology.sites.edge.host)}</bdi> · بررسی طرح</button>`).join('')}
      <button class="primary" data-pv-create>${icon('plus')} ساخت تونل روی سرور دیگر</button></div>`);
  }
  if(b.hasAttribute('data-pv-create')||b.dataset.pvResume){
    $('detail').close();
    if(b.dataset.pvResume)startWizard('resume',plans.find(p=>p.id===b.dataset.pvResume).topology);
    else startWizard('single');
  }
});

'use strict';
let legacyItems=[];
function pvFirstRun(where){
  const pool=where==='cluster';
  return `<section class="block pvWelcome" aria-labelledby="pvWelcomeTitle">
    <div class="pvIntro"><div>
      <span class="pvEyebrow">${icon('network')} راه‌اندازی از همین پنل</span>
      <h2 id="pvWelcomeTitle">${pool?'اولین کلاستر را بسازید':'اتصال بین سرورها'}</h2>
      <p>${pool?'دو تا چهار خروجی از یک کشور انتخاب کنید.':'یک سرور ایران و یک خروجی کافی است. برای مسیر پشتیبان، خروجی دیگری از همان کشور اضافه کنید.'}</p>
      <div class="pvStart"><button type="button" class="primary" data-create="${pool?'pool':'single'}">${icon('plus')}${pool?'ساخت کلاستر':'ساخت تونل'}</button>${pool?'':'<button type="button" class="secondary" data-create="pool">ساخت کلاستر خروجی</button>'}</div>
      ${where==='home'?'<button type="button" class="plain" id="pvAdvisor">راهنمای انتخاب تونل</button>':''}
    </div>
    <div class="pvConnect" aria-hidden="true">
      <svg viewBox="0 0 360 180" fill="none">
        <g stroke="currentColor" stroke-width="2">
          <path d="M296 90H235C184 90 186 41 133 41H64"/><path opacity=".6" d="M296 90H235C184 90 186 139 133 139H64"/>
          <path class="pvPacket" d="M296 90H235C184 90 186 41 133 41H64"/>
          <path class="pvPacket pvStandby" d="M296 90H235C184 90 186 139 133 139H64"/>
        </g>
        ${[[296,90],[64,41],[64,139]].map(([x,y],i)=>`<g transform="translate(${x} ${y})" class="${i===2?'pvAlt':''}"><circle r="31"/><circle r="24"/><path d="M-11-11h22v9h-22zM-11 2h22v9h-22zM4-6h3M4 7h3"/></g>`).join('')}
      </svg><div class="pvDiagramLabels"><span>ورودی ایران</span><span>خروجی و پشتیبان</span></div>
    </div></div>
    <ol class="pvHow"><li><b>۱</b><div><strong>انتخاب سرورها</strong><p>آدرس، کاربر و پورت SSH هر سرور را مشخص کنید.</p></div></li>
    <li><b>۲</b><div><strong>بررسی اتصال</strong><p>اثر انگشت را تطبیق دهید و ظرفیت و پورت‌های آزاد را بررسی کنید.</p></div></li>
    <li><b>۳</b><div><strong>تأیید و نصب</strong><p>پنل دو سمت را نصب می‌کند و نتیجهٔ آزمون مسیر را نشان می‌دهد.</p></div></li></ol></section>`;
}

// Pull host metadata only from authenticated plans. No passwords or trust decisions are reused.
function pvSavedServers(){
  if(!session||demo||!plans.length)return;
  for(const node of $('nodes').querySelectorAll('fieldset')){
    const edge=node.id==='edge', records=new Map();
    for(const plan of plans)for(const [role,site] of Object.entries(plan.topology?.sites||{})){
      if((role==='edge')!==edge||!site?.host||!site.user||!Number.isInteger(site.port))continue;
      records.set(`${site.user}@${site.host}:${site.port}`,site);
    }
    if(!records.size)continue;
    const label=document.createElement('label'),select=document.createElement('select');
    label.className='pvReuse';label.append('انتخاب از طرح‌های قبلی');
    select.dir='ltr';select.add(new Option('ورود دستی',''));select.setAttribute('aria-label','انتخاب سرور ذخیره‌شده برای '+nameOf(node.id));
    const keyOf=()=>['user','host','port'].map(k=>field(node.id,k).value);
    const sync=()=>{const [u,h,p]=keyOf();const v=`${u}@${h}:${p}`;select.value=records.has(v)?v:''};
    for(const key of records.keys())select.add(new Option(key,key));
    select.onchange=()=>{
      const site=records.get(select.value)||{host:'',user:'root',port:22};
      for(const k of ['host','user','port'])field(node.id,k).value=site[k];
      smallMap();
    };
    for(const k of ['host','user','port'])field(node.id,k).addEventListener('input',sync);
    sync(); label.append(select); node.querySelector('.nodeInputs').before(label);
  }
}

function pilotPanel(items){
  if(!session||!['home','links'].includes(page))return '';
  const countries={DE:'آلمان',US:'آمریکا',TR:'ترکیه',FI:'فنلاند'};
  const tiles=items.map(item=>{
    if(item.state!=='observed')return `<article><div><b>${item.name==='de'?'آلمان':'چندکشوری'}</b><small class="uncertain">${item.state==='unverified'?'تأیید نشده':'نمونه در دسترس نیست'}</small></div><small>وضعیت فعلی نامشخص است.</small></article>`;
    return item.routes.map(r=>`<article><div><span class="region">${flag(r.country)}${esc(countries[r.country])}</span><bdi class="${r.fresh?'ok':'uncertain'}">${r.fresh?(r.rtt===null?'سالم':fa(r.rtt)+' ms'):'نیاز به بررسی'}</bdi></div>
      <small>${fa(r.healthy)} از ${fa(r.paths)} مسیر سالم</small>
      <div><small>${fa(r.connections)} اتصال باز</small><small>مجموع ${fa(r.opened)}</small></div></article>`).join('')
  }).join('');
  return `<section class="block" id="legacy"><div class="blockHead"><h2>تونل‌های قبلی</h2><span class="pill">RC.16 · فقط مشاهده</span></div>
  <div class="legacyRows">${tiles||'وضعیت هنوز دریافت نشده است.'}</div>
  <p class="legacyNote">آخرین نمونه از همین سرور · اگر تعداد اتصال صفر باشد، ممکن است برنامه‌ای همچنان به تونل وابسته باشد.</p></section>`
}
function lockScreen(msg=''){
  session='';plans=[];legacyItems=[];pathSearch='';pathFilter='';readFailed=false;
  document.querySelectorAll('dialog[open]').forEach(x=>x.close());
  $('dashboard').replaceChildren();document.body.classList.add('locked');
  $('signin').hidden=false;$('password').value='';$('signAlert').textContent=msg;$('signAlert').hidden=!msg;
}
$('accessKind').textContent=location.protocol==='https:'?'اتصال امن HTTPS':'دسترسی محلی';
$('reveal').onclick=()=>{
  const visible=$('password').type==='text';
  $('password').type=visible?'password':'text';
  $('reveal').setAttribute('aria-pressed',String(!visible));
  $('reveal').textContent=visible?'نمایش':'پنهان';
};
$('account').onsubmit=async e=>{
  e.preventDefault();if($('signGo').disabled)return;
  $('signGo').disabled=true;$('signAlert').hidden=true;$('signGo').textContent='در حال ورود…';
  try {
    const password=$('password').value;$('password').value='';
    const otp=$('pvOtp').value;$('pvOtp').value='';
    const data=await direct('login',{username:$('username').value.trim(),password,otp});
    session=data.session;page='home';await refresh();
    $('signin').hidden=true;document.body.classList.remove('locked');
    $('refresh').focus();
  } catch(err){lockScreen(err.message||'اتصال برقرار نشد.');$('password').focus()}
  finally{$('signGo').disabled=false;$('signGo').textContent='ورود به پنل ←'}
};
$('signOut').onclick=async()=>{
  try{await direct('logout');location.reload()}catch(error){notify(error.message)}
};
$('username').focus();

;// Event codes and numbers only. No raw terminal, request payloads, or remote logs.
(()=>{
  const names={login:'ورود مدیر',logout:'خروج',identify:'دریافت اثر انگشت',preflight:'پیش‌بررسی',apply:'نصب',test:'آزمون مسیر','ha-add':'افزودن عضو','ha-start':'شروع کلاستر','ha-stop':'توقف کلاستر','bot-change':'تغییر از تلگرام','ha-intake':'وضعیت پذیرش ورودی','ha-renew':'تمدید اعتبار ورودی','ha-attach':'ثبت تونل','ha-detach':'جداسازی تونل','ha-bind':'انتخاب مسیر','ha-unbind':'حذف ورودی','ha-reorder':'تغییر اولویت','ha-trial':'آزمون پشتیبان',continuity:'آزمون تداوم محلی','ha-remove':'حذف عضو'};
  const dialog=document.createElement('dialog');
  dialog.id='pvOps';dialog.setAttribute('aria-labelledby','opsTitle');
  dialog.innerHTML=`<div class="dialogHead"><h2 id="opsTitle">سلامت پنل و رویدادها</h2><button class="secondary" id="opsClose">بستن</button></div>
    <p>نسخهٔ رایگان پیوی نتورک · Community</p><div id="pvVitals" role="status"></div>
    <section class="pvTest" id="pvPressure"><h3>فشار روی پنل</h3>
      <p id="pvLimit"></p><p id="pvUsage" role="status"></p>
      <button class="secondary" type="button" id="pvMeasure">سنجش ۵ ثانیه‌ای</button>
    </section>
    <details class="pvTest"><summary>تلگرام و مدیریت دسترسی</summary><p id="pvBotState"></p><p>برای اتصال حساب در پایانهٔ خصوصی از <bdi>sudo pvnetwork bot enable</bdi> استفاده کنید. نقش مشاهده‌گر فقط گزارش می‌بیند. مدیر پس از تأیید در چت خصوصی می‌تواند مسیر، تمدید و سقف مصرف هر ورودی را تغییر دهد. با <bdi>/alerts</bdi> هشدار شخصی را فعال و با <bdi>/doctor</bdi> سلامت مسیرها را بررسی کنید. برای لغو مجوز <bdi>sudo pvnetwork bot disable</bdi> را اجرا کنید.</p><p id="pvWatchState"></p></details>
    <section class="pvTest"><h3>آزمون حفظ اتصال روی دو مسیر محلی</h3>
    <p>دو تونل و یک رلهٔ mTLS موقت روی این میزبان ساخته می‌شوند. هر مسیر یک بار قطع می‌شود. در آزمایش دوم هم از دست رفتن تأیید دریافت را بررسی می‌کنیم. هیچ تونل فعالی تغییر نمی‌کند.</p>
    <button type="button" class="secondary" id="pvContinuity">اجرای آزمون محلی</button><p id="pvVerdict" role="status"></p></section>
    <div class="dialogHead"><h3>آخرین عملیات</h3><button class="secondary" id="opsRefresh">تازه‌سازی</button></div>
    <div id="pvEvents"></div><p>برای پشتیبان‌گیری رمزگذاری‌شده روی سرور، <bdi>sudo pvnetwork backup</bdi> را اجرا کنید.</p>`;
  document.body.append(dialog);
  let run=0,timer;
  const amount=v=>Number(v).toLocaleString('fa-IR',{maximumFractionDigits:1});
  function limits(d){
    const b=d.budget||{};
    const bits=['اوج حافظهٔ فرایند '+amount(d.peak_mib)+' MiB'];
    if(b.cpuLimit!=null)bits.push('سقف پردازنده '+amount(b.cpuLimit)+'٪ از یک هسته');
    if(b.memoryLimit!=null)bits.push('سقف حافظهٔ سرویس '+amount(b.memoryLimit)+' MiB');
    $('pvLimit').textContent=bits.join(' · ');
  }
  $('pvMeasure').onclick=async()=>{
    const id=++run,button=$('pvMeasure'),box=$('pvUsage');
    const active=()=>id===run&&dialog.open&&!!session;
    button.disabled=true;box.textContent='در حال اندازه‌گیری مصرف همین فرایند…';
    function failed(){if(active()){box.textContent='نمونه‌گیری کامل نشد.';button.disabled=false}}
    try{
      const a=await direct('operations');
      if(!active())return;
      timer=setTimeout(async()=>{
        if(!active())return;
        try{
          const b=await direct('operations');
          if(!active())return;
          const dt=b.sample_time-a.sample_time,delta=b.cpu_seconds-a.cpu_seconds;
          if(!(dt>0&&delta>=0))return failed();
          const cap=(b.budget?.throttled-a.budget?.throttled);
          box.textContent='میانگین در '+amount(dt)+' ثانیه · '+amount(delta*100/dt)+'٪ از یک هسته'+
            (Number.isFinite(cap)&&cap>=0?' · '+amount(cap)+' دوره با محدودیت پردازنده':'');
          limits(b);button.disabled=false;
        }catch{failed()}
      },5000);
    }catch{failed()}
  };
  $('opsClose').onclick=()=>dialog.close();
  async function load(){
    $('opsRefresh').disabled=true;
    try{
      const data=await direct('operations');
      if(!dialog.open||!session)return;
      limits(data);
      $('pvBotState').textContent='ربات مدیریت · '+({off:'خاموش',online:'متصل',error:'دریافت پیام ناموفق بود'}[data.bot]||'در انتظار وضعیت');
      $('pvWatchState').textContent='هشدار تلگرام · '+({off:'خاموش',idle:'پیکربندی شده',ok:'آخرین ارسال موفق بود',failed:'آخرین ارسال ناموفق بود'}[data.alerts]||'نامشخص')+' · تنظیم از ترمینال با sudo pvnetwork alerts enable';
      $('pvVitals').innerHTML=[['حافظهٔ فرایند',data.rss_mib,'MiB'],['زمان کل پردازنده',data.cpu_seconds,'s'],['مدت فعالیت',data.uptime,'s'],['دیسک آزاد',data.disk_free_mib,'MiB']].map(([label,n,unit])=>`<div><small>${label}</small><strong dir="ltr">${Number(n)} ${unit}</strong></div>`).join('');
      $('pvEvents').innerHTML=data.events.map(([t,key,status])=>`<div><span>${esc(names[key]||'عملیات')}</span><bdi>${esc(new Date(Number(t)*1000).toLocaleString('fa-IR',{month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'}))}</bdi><strong class="${status===200?'ok':'uncertain'}">${status===200?'موفق':'خطا '+Number(status)}</strong></div>`).join('')||'رویدادی ثبت نشده است.';
    }catch{ $('pvVitals').textContent='اطلاعات وضعیت در دسترس نیست.' }
    finally{$('opsRefresh').disabled=false}
  }
  $('pvContinuity').onclick=async()=>{
    const button=$('pvContinuity'),out=$('pvVerdict');
    button.disabled=true;out.textContent='بررسی رفت‌وبرگشت روی دو مسیر آزمایشی…';
    try{
      const data=await direct('continuity',{confirmed:true});
      if(!dialog.open||!session)return;
      if(!data.verified||data.scope!=='loopback')throw new Error('نتیجهٔ معتبر دریافت نشد.');
      out.textContent=`موفق · ${fa(data.rounds)} رفت‌وبرگشت روی همان اتصال، ${fa(data.eachWay)} بایت در هر جهت. ${fa(data.switches)} بار تغییر مسیر و جلوگیری از ${fa(data.duplicatesSuppressed)} تحویل تکراری. زمان رفت‌وبرگشت پس از قطع هر مسیر به میلی‌ثانیه  ${data.resumeMs.map(n=>Number(n).toLocaleString('fa-IR')).join(' و ')}. تعداد اتصال به مقصد در تمام آزمون اول یک عدد بود. نتیجه فقط مربوط به همین میزبان است.`;
      await load();
    }catch(e){out.textContent=e.message}
    finally{button.disabled=false}
  };
  $('opsRefresh').onclick=load;
  $('opsOpen').onclick=()=>{toggleNav(false);dialog.showModal();load()};
  dialog.onclose=()=>{run++;clearTimeout(timer);$('pvLimit').textContent='';$('pvUsage').textContent='';$('pvMeasure').disabled=false;$('pvVerdict').textContent='';$('pvWatchState').textContent='';$('pvBotState').textContent='';$('pvVitals').replaceChildren();$('pvEvents').replaceChildren()};
})();
