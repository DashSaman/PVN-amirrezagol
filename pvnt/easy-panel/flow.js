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
  return !t?'خارج از دسترس':(t.mode==='iran-auto'?'کلاستر ایران':labelCountry(t.country)+' · '+choiceTitle(t.mode))+' · '+t.port;
}
function bindingList(){
  if(!session||!flowAvailable())return '';
  const items=hubState.inputs||[];
  const enabled=flowTargets().some(([,x])=>x.fresh);
  return `<section class="block pvBindings"><div class="blockHead"><h2>${icon('link')} ورودی‌های مستقل</h2>
    <button class="primary push" type="button" data-bind-new ${enabled?'':'disabled'}>${icon('plus')}افزودن ورودی</button></div>
    ${items.map(row=>`<div class="pvBinding"><div><small>پورت ورودی · SOCKS5</small><bdi>127.0.0.1:${row.port}</bdi></div>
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
  const choices=(i,keep)=>{
    const cc=row?.country||hubState.targets[keys[0]]?.country;
    const available=targets.filter(([key,t])=>t.fresh&&(!i&&!row||t.country===cc)&&(!keep||key===keys[i]||!keys.includes(key)));
    return `<option value="">${i?'انتخاب پشتیبان':'انتخاب مسیر اصلی'}</option>`+available.map(([key,t])=>`<option value="${esc(key)}" ${key===keys[i]?'selected':''}>${esc(targetName(t))}</option>`).join('');
  };
  modal(row?'انتخاب تونل ورودی '+row.port:'افزودن ورودی مستقل',`<form id="pvInputForm" class="pvEditor">
    <label>پورت محلی جدید · ۲۳۰۰۰ تا ۲۳۹۹۹<input dir="ltr" id="pvListen" inputmode="numeric" required value="${row?.port||port}" ${row?'readonly':''}></label>
    <div id="pvTargets"></div>
    <button id="pvMore" type="button" class="plain">${icon('plus')}افزودن پشتیبان</button>
    <p class="pvFine">فقط SOCKS5 روی خود میزبان پنل. پشتیبان به ترتیب اولویت، پیش از ارسال درخواست کاربر امتحان می‌شود. هیچ پورت قبلی یا قاعدهٔ Xray تغییر نمی‌کند.</p>
    <label class="check"><input id="pvAgree" type="checkbox" required>انتخاب تونل برای اتصال‌های جدید این ورودی را تأیید می‌کنم.</label>
    <p id="pvInputError" role="alert" hidden></p>
    <div class="pvEditorActions"><button type="submit" class="primary">${row?'اعمال انتخاب':'ساخت ورودی'}</button>
    ${row?`<button type="button" class="plain" id="pvRemoveInput" ${row.open?'disabled':''}>حذف همین ورودی</button>`:''}</div></form>`);
  const form=$('pvInputForm'),alert=$('pvInputError');
  function draw(){
    $('pvTargets').innerHTML=keys.map((key,i)=>`<div class="pvTarget"><label>${i?'پشتیبان '+fa(i):'تونل اصلی'}<select data-route-index="${i}" required>${choices(i,true)}</select></label>
      ${i?`<button type="button" class="square" title="انتخاب به عنوان اصلی" aria-label="اصلی کردن پشتیبان ${fa(i)}" data-swap="${i}" ${key?'':'disabled'}>↑</button><button type="button" class="square" aria-label="حذف پشتیبان ${fa(i)}" data-drop="${i}">×</button>`:''}</div>`).join('');
    $('pvMore').hidden=keys.length>=4||!keys[0]||keys.some(k=>!k)||!targets.some(([k,t])=>t.fresh&&!keys.includes(k)&&t.country===hubState.targets[keys[0]]?.country);
    $('pvAgree').checked=false;
  }
  draw();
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
