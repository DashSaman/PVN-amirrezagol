'use strict';
// A binding owns only the new loopback socket. It never writes Xray configuration.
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
  const titles={mesh:'دو ورودی ایران و دو رله',frp:'FRP',backhaul:'Backhaul',ssh:'FRP روی SSH',xray:'Xray · VLESS'};
  const transports={frp:['tcp','websocket'],backhaul:['tcp','tcpmux','ws','wsmux'],ssh:['tcp'],xray:['tcp']};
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
    const name=ssh?'frp':choice.value;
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
      frp:'روی شبکهٔ خصوصی یا GRE آماده، آدرس سمت کنترل را وارد کنید. ورودی TCP فقط محلی است.',
      backhaul:'اتصال معکوس روی شبکهٔ خصوصی یا GRE آماده. برای هر مسیر یک پوشهٔ جدا بسازید.',
      xray:'یک جفت مستقل برای مقصد ثابت روی شبکهٔ خصوصی. ارتباط سرویس باید خودش رمزگذاری شود.',
      ssh:'روی میزبان سرویس ابتدا کانال کنترل را با pvnetwork engine ssh و کلید میزبان تأییدشده آماده کنید.'};
    $('pvEngineHint').textContent=info[mode];
    fields.innerHTML=mesh?`<label>کشور خروجی<select id="pvE_country" dir="ltr">${['DE','FI','US','TR','NL','FR','GB','SE','CA','AE'].map(x=>`<option>${x}</option>`).join('')}</select></label>${port('app','پورت برنامهٔ مقصد',26118)}
      ${field('controller','کنترل‌کننده','10.201.0.1')}${field('origin','میزبان سرویس','10.201.0.6')}
      ${field('e1','ورودی ایران ۱','10.201.0.2')}${field('r1','رلهٔ مسیر ۱','10.201.0.4')}
      ${field('e2','ورودی ایران ۲','10.201.0.3')}${field('r2','رلهٔ مسیر ۲','10.201.0.5')}
      ${port('port','پورت انتهای امن',26117)}${port('edge','پورت ورودی‌ها',26119)}${port('relay','پورت رله‌ها',26120)}`:
      `<label>روش انتقال<select id="pvE_transport" dir="ltr">${transports[mode].map(v=>`<option>${v}</option>`).join('')}</select></label>
      ${mode==='ssh'?port('via','پورت محلی SSH',26550):field('host',mode==='xray'?'نشانی سمت سرویس':'نشانی سمت کنترل','127.0.0.1')}
      ${port('entry','ورودی محلی موتور',26201)}${port('control','پورت ارتباط',26301)}${port('port','پورت انتهای امن',26117)}`;
    $('pvEngineNext').textContent=mesh?'هر میزبان فقط فایل خودش را نیاز دارد. دو ورودی و دو رله را با protect hop، مقصد را با protect service و کنترل‌کننده را با protect enroll آماده کنید.':
      'هر سمت را با engine run پس از بررسی فایل اجرایی راه‌اندازی کنید. دو پورت محلی موتور را با protect pair و دو گزینهٔ ‎--forward به یک انتهای امن متصل کنید.';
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
    <p class="pvFine">این پورت فقط روی میزبان پنل است. هیچ پورت قبلی یا قاعدهٔ Xray تغییر نمی‌کند.</p>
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
