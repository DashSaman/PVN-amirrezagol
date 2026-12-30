'use strict';
let hubState={running:false,waiting:[]}, hubKind='local', hubBusy=false, hubReading=false;
const iranDemo=['تهران','مشهد','شیراز'].map((name,i)=>({name,host:'192.0.2.'+(10+i),healthy:true,rtt:[16,24,31][i],open:[14,0,0][i],bad:0}));
if(demo)hubState={running:true,mode:'local',port:19310,active:0,switches:0,members:iranDemo,events:[],interval:5,hold:30};
const haName=(idx)=>idx==null?'بدون مسیر':demo?iranDemo[idx].name:'ایران '+fa(idx+1);
const haTime=at=>new Date(at*1000).toLocaleTimeString('fa-IR');
function hubOverview(h){
  const valid=h.members.filter(m=>m.healthy).length;
  const dns=h.mode==='dns', dest=dns?h.domain:'127.0.0.1:'+h.port;
  const active=h.active;
  const stat=active==null?'همهٔ مسیرها قطع‌اند':haName(active);
  const dnsPending=dns&&active!=null&&h.published!==h.members[active].host;
  const items=h.members.map((m,i)=>{
    const selected=i===active;
    const label=!m.healthy?'قطع':m.bad?'در حال بررسی':selected?'فعال':'پشتیبان';
    return `<article class="haMember ${selected?'chosen':''} ${m.healthy?'':'offline'}">
      <div class="haTitle">${flag('IR')}<div><b>${haName(i)}</b><small>${i===0?'اولویت اول':'اولویت '+fa(i+1)} · <bdi>${esc(m.host)}</bdi></small></div>${health(label)}</div>
      <div class="haData"><small>پاسخ سلامت <bdi>${Number.isFinite(m.rtt)?m.rtt+' ms':'—'}</bdi></small>
      ${!dns?`<small>اتصال باز <b>${fa(m.open)}</b></small>`:''}
      ${m.rejoin?`<button class="plain" data-resume="${esc(m.rejoin)}">اتصال دوباره</button>`:''}
      ${demo?`<button class="plain" data-fault="${i}">${icon(m.healthy?'bolt':'refresh')}${m.healthy?'قطع آزمایشی':'بازیابی'}</button>`:''}</div>
    </article>`;
  }).join('');
  const endpoint=dns?'دامنهٔ اختصاصی':'ورودی ثابت روی این دستگاه';
  const lines=h.members.map((m,i)=>{
    const y=100*(i+.5)/h.members.length;
    return `<path class="${i===active?'on':m.healthy?'':'off'}" d="M100 50 C52 50 48 ${y} 0 ${y}"/>`;
  }).join('');
  const events=h.events.map(e=>`<div class="haLog"><bdi>${haTime(e.at)}</bdi><span>${haName(e.before)}</span>${icon('arrow')}<b>${haName(e.after)}</b></div>`).join('');
  return `<section class="block haPanel"><div class="blockHead"><h2>${icon('network')} مسیر اتصال‌های جدید</h2><span class="pill">${fa(valid)} از ${fa(h.members.length)} سالم</span><span class="push pill">${demo?'آزمایش تعاملی':dns?'Cloudflare DNS':'SOCKS5 · TCP'}</span></div>
    <div class="haMap">
      <div class="haEntry"><span>${icon(dns?'globe':'link')}</span><small>${endpoint}</small><bdi>${esc(dest)}</bdi>
        <div class="haCurrent"><small>ورودی منتخب</small><strong>${stat}</strong></div>
        ${dns?`<small>آخرین رکورد تأییدشده</small><bdi>${esc(h.published||'—')}</bdi>`:`<button class="plain" data-ha="copy">${icon('copy')}کپی آدرس</button>`}</div>
      <svg class="haLines" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${lines}</svg>
      <div class="haMembers">${items}</div>
    </div>
    <div aria-live="polite" class="haMessage">${icon(active==null?'info':'shield')}<span>${dnsPending?'تغییر مقصد دامنه هنوز تأیید نشده است. رکورد قبلی ممکن است در دسترس کاربران باشد.':active==null?(dns?'هیچ ورودی سالمی نمانده است. آخرین رکورد حفظ می‌شود.':'ورودی سالمی نمانده است. اتصال جدید پذیرفته نمی‌شود.'):`اتصال‌های جدید از ${stat} عبور می‌کنند.${dns?' تغییر برای کاربر به کش DNS بستگی دارد.':''}`}</span></div>
    ${h.error?`<p role="alert" class="haError">${esc(h.error)}</p>`:''}
    <p class="haNote">${demo?'با «قطع آزمایشی» خرابی هر ورودی را امتحان کنید. در پیش‌نمایش، انتظار برای بازیابی حذف شده است.':'پایش هر '+fa(h.interval)+' ثانیه انجام می‌شود. بازگشت به ورودی با اولویت بالاتر پس از '+fa(h.hold)+' ثانیه سلامت پیوسته است.'} نشست روی سرور خراب ممکن است قطع شود.</p></section>
    <section class="block"><div class="blockHead"><h2>تاریخچهٔ جابه‌جایی</h2><span class="pill">${fa(h.switches)} بار</span>
      ${demo?`<button class="plain push" data-ha="reset">${icon('refresh')}از نو</button>`:`<button class="secondary push" data-ha="stop">پایان کار کلاستر</button>`}</div>
      ${events||'<p class="haNote">هنوز جابه‌جایی انجام نشده است.</p>'}
      ${!demo?`<p class="haNote">آخرین بررسی · ${haTime(h.checked)} · کنترل‌کننده باید مستقل از ورودی‌ها بماند. ${dns?'پس از توقف، آخرین رکورد باقی می‌ماند.':'قطع کامل نشست SSH به ثبت مجدد همان ورودی نیاز دارد.'}</p>`:''}</section>`;
}
function ingressPage(){
  if(hubState.running)return hubOverview(hubState);
  const waiting=hubState.waiting||[];
  const eligible=plans.filter(p=>!waiting.some(m=>m.host===p.topology.sites.edge.host));
  return `<section class="block haPanel"><div class="blockHead"><h2>${icon('switch')} انتخاب خودکار ورودی ایران</h2></div>
    <div class="seg haModes"><button data-ha="local" aria-pressed="${hubKind==='local'}">ورودی محلی</button><button data-ha="dns" aria-pressed="${hubKind==='dns'}" ${waiting.length?'disabled':''}>دامنهٔ مستقل</button></div>
    ${hubKind==='local'?`<p>دو تا چهار طرح فعال با سرورهای ایران متفاوت و کشور خروجی یکسان انتخاب کنید. اولین طرح، مسیر اصلی است.</p>
    <div class="haChoices">${waiting.map((m,i)=>`<div class="haTitle">${flag('IR')}<b>${haName(i)}</b><bdi>${esc(m.host)}</bdi><small>${esc(m.country)}</small><button class="plain push" data-unjoin="${i}">آزاد کردن نشست</button></div>`).join('')}</div>
    ${waiting.length<4?eligible.map(p=>`<div class="plan">${icon('server')}<bdi>${esc(p.topology.sites.edge.host)}</bdi><small>${fa(Object.keys(p.topology.sites).length-1)} خروجی · <bdi>127.0.0.1:${Number(p.port)}</bdi></small><button class="secondary" data-resume="${esc(p.id)}">بررسی و افزودن</button></div>`).join(''):''}
    ${waiting.length<4?`<button data-create="single" class="plain">${icon('plus')}ساخت طرح روی یک سرور ایران دیگر</button>`:''}
    <p class="haNote">پس از «بررسی و افزودن»، هویت طرح را تأیید و «افزودن به کلاستر ایران» را انتخاب کنید. نشست‌های منتظر بعد از ۳۰ دقیقه بسته می‌شوند.</p>
    ${waiting.length>=2?`<div class="haMessage"><button class="plain" data-ha="trial">${icon('shield')}آزمون بدون قطعی</button><small id="trialResult" role="status">فقط در یک انتخاب‌گر موقت، ورودی اول از دسترس خارج فرض می‌شود.</small></div>`:''}
    <form id="haForm"><label>پورت محلی SOCKS5 · فقط TCP<input id="haPort" dir="ltr" type="number" value="19310" min="1024" max="65535" required></label>
    <label class="check"><input type="checkbox" required>فقط برنامه‌هایی که به این آدرس محلی وصل شوند از کلاستر استفاده خواهند کرد. میزبان پنل باید خارج از ورودی‌های این کلاستر باشد.</label>
    <button class="primary" ${waiting.length<2?'disabled':''}>${icon('play')}شروع با ${fa(waiting.length)} ورودی</button></form>`:
    `<form id="haForm" autocomplete="off"><p>برای سرویس HTTPS مستقل روی چند سرور ایران. روی هر ورودی، گواهی معتبر برای همین نام و پاسخ <bdi>pvnt-ok</bdi> با کد ۲۰۰ در <bdi>/pvnt-health</bdi> روی پورت ۴۴۳ لازم است.</p>
    <label>زیردامنهٔ اختصاصی جدید<input id="haDomain" required dir="ltr" placeholder="pvnt-ha-test.example.com" maxlength="253"></label>
    <div class="pairFields">${[1,2,3,4].map(i=>`<label>IP عمومی ایران ${fa(i)} ${i>2?'· اختیاری':''}<input class="haIP" inputmode="decimal" dir="ltr" maxlength="15" ${i<=2?'required':''}></label>`).join('')}</div>
    <div class="pairFields"><label>شناسهٔ ناحیهٔ Cloudflare<input id="haZone" dir="ltr" required maxlength="32"></label><label>توکن DNS همان ناحیه<input autocomplete="new-password" id="haToken" type="password" dir="ltr" required maxlength="256"></label></div>
    <p>رکورد A اختصاصی با TTL شصت ثانیه ایجاد می‌شود. پنل فقط رکوردی را به‌روزرسانی می‌کند که خودش ساخته باشد. آخرین رکورد پس از توقف می‌ماند. توکن فقط در حافظهٔ این اجرا استفاده می‌شود.</p>
    <label class="check"><input type="checkbox" required>مالک این سرورها هستم و ایجاد یا به‌روزرسانی رکورد اختصاصی بالا را تأیید می‌کنم.</label>
    <button class="primary">بررسی ورودی‌ها و فعال‌سازی DNS</button></form>`}</section>`;
}
async function refreshHubs(){if(!demo&&session)hubState=await direct('ha-status')}
async function readHubStatus(){
  const view=page;
  const visible=(view==='ingress'&&hubState.running)||(['links','home'].includes(view)&&hubState.inputs?.length);
  if(!visible||$('detail').open||hubReading||hubBusy||demo||!session||document.hidden||$('setup').open)return;
  hubReading=true;
  try{
    const prev=JSON.stringify(hubState);
    const fresh=await direct('ha-status');
    if(!hubBusy&&page===view&&!$('setup').open&&!$('detail').open&&prev===JSON.stringify(hubState)&&prev!==JSON.stringify(fresh)){
      hubState=fresh;render();
    }
  }catch{notify('وضعیت کلاستر به‌روز نشد. پنجرهٔ اجرا را بررسی کنید.')}
  finally{hubReading=false}
}
if(!demo)setInterval(readHubStatus,5000);
async function hubAction(op,data){
  if(hubBusy||demo)return;
  hubBusy=true;
  const buttons=Array.from($('dashboard').querySelectorAll('button'),b=>[b,b.disabled]);
  buttons.forEach(([b])=>b.disabled=true);
  try{
    hubState=await direct(op,data);
    render();
  }catch(e){
    notify(e.message);
    await refreshHubs().catch(()=>{});
    if(page==='ingress'&&hubKind==='local')render();
  }finally{hubBusy=false;buttons.forEach(([b,v])=>b.disabled=v)}
}
$('haConsent').onchange=()=>{$('haAdd').disabled=!$('haConsent').checked};
$('haAdd').onclick=()=>run('در حال بررسی ورودی و کشور خروجی…',async()=>{
  if(!reviewData||demo||!$('haConsent').checked)return;
  hubState=await direct('ha-add',{confirmed:true,confirmation:reviewData.confirmation});
  reviewData=null;ticket='';$('setup').close();page='ingress';hubKind='local';render();
});
$('dashboard').addEventListener('submit',e=>{
  if(e.target.id!=='haForm')return;
  e.preventDefault();
  if(demo)return;
  const body={mode:hubKind,confirmed:true};
  if(hubKind==='dns'){
    body.hosts=Array.from(document.querySelectorAll('.haIP'),el=>asNumber(el.value)).filter(Boolean);
    body.zone=$('haZone').value.trim();body.token=$('haToken').value.trim();$('haToken').value='';
    body.domain=$('haDomain').value.trim();
  }else{
    body.hosts=hubState.waiting.map(m=>m.host);body.port=Number($('haPort').value);
  }
  hubAction('ha-start',body);
});
$('dashboard').addEventListener('click',e=>{
  const btn=e.target.closest('button');
  if(!btn||hubBusy)return;
  const action=btn.dataset.ha;
  if(btn.dataset.fault!==undefined&&demo){
    const idx=Number(btn.dataset.fault),member=iranDemo[idx],before=hubState.active;
    member.healthy=!member.healthy;member.rtt=member.healthy?[16,24,31][idx]:null;
    const first=iranDemo.findIndex(m=>m.healthy);
    hubState.active=first<0?null:first;
    if(before!==hubState.active){
      if(before!=null&&first>=0)hubState.switches++;
      hubState.events.unshift({before,after:hubState.active,at:Date.now()/1000});
      hubState.events.length=Math.min(12,hubState.events.length);
    }
    iranDemo.forEach((m,i)=>m.open=i===first?14:0);
    render();document.querySelector('[data-fault="'+idx+'"]')?.focus({preventScroll:true});
  }else if(action==='reset'&&demo){
    iranDemo.forEach((m,i)=>Object.assign(m,{healthy:true,rtt:[16,24,31][i],open:i?0:14}));
    Object.assign(hubState,{active:0,events:[],switches:0});render();
  }else if(action==='local'||action==='dns'){hubKind=action;render()}
  else if(action==='trial'&&!demo){
    hubBusy=true;btn.disabled=true;
    const label=$('trialResult');label.textContent='در حال بررسی سلامت ورودی‌ها و پذیرش اتصال پشتیبان…';
    direct('ha-trial',{confirmed:true,hosts:hubState.waiting.map(m=>m.host)}).then(r=>{
      label.textContent=r.verified?'پشتیبان اتصال SOCKS5 را پذیرفت. هیچ سرویسی متوقف نشد.':'آزمون تأیید نشد.';
    }).catch(e=>{label.textContent=e.message}).finally(()=>{btn.disabled=false;hubBusy=false});
  }else if(action==='copy'){
    if(!navigator.clipboard){notify('آدرس را از کارت ورودی کپی کنید.');return}
    navigator.clipboard.writeText('127.0.0.1:'+hubState.port).then(()=>notify('آدرس کپی شد.')).catch(()=>notify('آدرس را از کارت ورودی کپی کنید.'));
  }else if(action==='stop'){
    if(confirm('انتخاب خودکار متوقف شود؟ در حالت DNS آخرین رکورد باقی می‌ماند.'))hubAction('ha-stop',{confirmed:true});
  }else if(btn.dataset.unjoin!==undefined)hubAction('ha-remove',{index:Number(btn.dataset.unjoin)});
});

if(demo&&(document.body.hasAttribute('data-iran')||location.hash==='#iran')){
  page='ingress';render();
}
