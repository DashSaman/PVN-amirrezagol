'use strict';
const sides = () => ['edge','gateway',...Array.from({length:count-1},(_,i)=>'gateway'+(i+2))];
let count=1, ticket='', reviewData=null, pending=false, stage='', modeWanted='single';
const sampleHosts=['192.0.2.10','203.0.113.11','203.0.113.14','198.51.100.15','198.51.100.16'];
const hints={
  'best-path':'پنل برای اتصال‌های جدید مسیر سالم با کیفیت بهتر را انتخاب می‌کند.',
  'active-standby':'سرور اول اصلی است. هنگام خرابی، اتصال‌های جدید به پشتیبان می‌روند.',
  'active-active':'اتصال‌های جدید به نسبت وزن‌ها توزیع می‌شوند. وزن برابر یعنی سهم برابر.'
};
const nameOf = side=>side==='edge'?'سرور ایران':count===1?'سرور خارج':'خروجی '+fa(sides().indexOf(side));
const field=(side,key)=>$(side+'_'+key);
const asNumber=value=>String(value).replace(/[۰-۹٠-٩]/g,x=>String(x.charCodeAt(0)&15)).trim();
const modeOf=()=>count===1?'best-path':$('strategy').value;
const getCC=()=>count===1?'XX':$('country').value==='OTHER'?$('customCountry').value.toUpperCase().trim():$('country').value;
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function message(msg='') {
  $('notice').textContent=msg;
  $('notice').hidden=!msg;
  if(msg) $('notice').scrollIntoView({block:'nearest'});
}
function move(id){
  stage=id;
  const keys=['inputs','credentials','review','result'];
  const index=id==='monitor'?3:id==='progress'?2:keys.indexOf(id);
  for(const name of [...keys,'progress','monitor']) $(name).hidden=name!==id;
  $('steps').hidden=id==='login';
  $('sample').hidden=!demo||id!=='inputs';
  $('steps').querySelectorAll('li').forEach((el,i)=>{
    el.classList.toggle('done',i<index);
    el.setAttribute('aria-current',i===index?'step':'false');
    el.querySelector('span').innerHTML=i<index?icon('check'):fa(i+1);
  });
  $('title').textContent=id==='result'?'نتیجهٔ آزمون':id==='monitor'?'پایش مسیرها':modeWanted==='resume'?'بررسی طرح ذخیره‌شده':id==='login'?'ورود به پنل':count>1?'ساخت کلاستر':'ساخت تونل جدید';
  $('subtitle').textContent=demo?'حالت نمایشی است. همهٔ عملیات با اطلاعات ساختگی انجام می‌شوند.':'نصب مستقل روی سرورها با هستهٔ امضاشدهٔ RC.16';
  if(demo) $('privacy').textContent='در پیش‌نمایش، آدرس و رمز واقعی وارد نکنید.';
  if(id!=='monitor')stopPolling();
  $('setup').scrollTop=0;
  $('title').focus({preventScroll:true});
  message();
  smallMap();
}
async function run(label,fn){
  if(pending)return;
  pending=true;
  const group=$(stage);
  const old=Array.from(group.querySelectorAll('button,input,select'),el=>[el,el.disabled]);
  old.forEach(([el])=>el.disabled=true);
  $('busy').hidden=false;
  $('busy').textContent=label;
  $('closeSetup').disabled=true;
  message();
  try{await fn()}catch(err){
    if(!session&&!demo){lockScreen(err.message);return}
    message(err.message||'عملیات انجام نشد. ارتباط پنل را بررسی کنید.');
  }finally{
    old.forEach(([el,disabled])=>el.disabled=disabled);
    $('busy').hidden=true;$('closeSetup').disabled=false;pending=false;
    if(stage==='review')allowInstall();
  }
}
function smallMap(){
  const target=$('smallMap');
  target.replaceChildren();
  for(const side of sides()){
    const item=document.createElement('div');
    item.innerHTML=`${icon(side==='edge'?'server':'globe')}<span>${nameOf(side)}<bdi></bdi></span>`;
    item.querySelector('bdi').textContent=asNumber(field(side,'host')?.value||'')||'—';
    target.append(item);
  }
  $('port').textContent=reviewData?[...new Set(sides().slice(1).map(s=>reviewData.nodes[s].ports.port))].join('، '):'خودکار';
  $('outlet').textContent=reviewData?'127.0.0.1:'+reviewData.nodes.edge.ports.port:'SOCKS5';
}
function getSites(){
  return Object.fromEntries(sides().map(s=>[s,{
    host:asNumber(field(s,'host').value),user:field(s,'user').value.trim(),port:Number(asNumber(field(s,'port').value)),
    weight:Number(field(s,'weight')?.value||1)
  }]));
}
function drawNodes(saved=[]){
  syncChoices();
  $('nodes').replaceChildren();$('advanced').replaceChildren();
  $('policy').hidden=count===1;
  $('addGateway').hidden=count===1||count>=4;
  $('customWrap').hidden=$('country').value!=='OTHER';
  $('strategyHint').textContent=hints[modeOf()];
  document.querySelectorAll('[data-kind]').forEach(x=>x.setAttribute('aria-pressed',String((count>1)===(x.dataset.kind==='pool'))));
  sides().forEach((s,i)=>{
    const node=document.createElement('fieldset');
    node.id=s;
    node.innerHTML=`<legend>${icon(i===0?'server':'globe')}${nameOf(s)}${i===1&&count>1&&modeOf()==='active-standby'?'<small>اصلی</small>':''}</legend>
      <div class="nodeInputs"><label>آدرس IP<input dir="ltr" id="${s}_host" class="host" inputmode="decimal" autocomplete="off" placeholder="${sampleHosts[i]}" maxlength="15"></label>
      <label>نام کاربری SSH<input dir="ltr" class="user" id="${s}_user" value="root" autocomplete="off" maxlength="31"></label>
      ${i&&modeOf()==='active-active'?`<label class="weight">وزن<input dir="ltr" type="number" id="${s}_weight" min="1" max="100" value="1"></label>`:''}
      ${i&&count>2?`<button type="button" class="square" data-delete="${i}" aria-label="حذف ${nameOf(s)}">${icon('trash')}</button>`:''}</div>`;
    $('nodes').append(node);
    const advanced=document.createElement('div');
    advanced.innerHTML=`<label>پورت SSH · ${nameOf(s)}<input type="number" dir="ltr" class="port" min="1" max="65535" id="${s}_port" value="22"></label>`;
    $('advanced').append(advanced);
    for(const k of ['host','user','port','weight']) if(field(s,k)&&saved[i]?.[k]!=null)field(s,k).value=saved[i][k];
  });
  $('title').textContent=count>1?'ساخت کلاستر':'ساخت تونل جدید';
  pvSavedServers();
  smallMap();
}
function startWizard(kind='single',loaded){
  if($('setup').open||pending)return;
  modeWanted=kind;
  $('inputs').reset();$('credentials').reset();HTMLFormElement.prototype.reset.call($('review'));
  $('settings').open=false;
  reviewData=null;ticket='';
  count=loaded?Object.keys(loaded.sites).length-1:kind==='pool'?2:1;
  if(loaded){
    $('strategy').value=loaded.mode;
    $('country').value=loaded.country;
    if(!$('country').value){$('country').value='OTHER';$('customCountry').value=loaded.country}
  } else if(kind==='pool') $('strategy').value=demo?strategy:'best-path';
  drawNodes(loaded?Object.values(loaded.sites).map((obj,i)=>({...obj,weight:loaded.weights[i-1]})):[]);
  $('setup').showModal();move(demo||session?'inputs':'login');
  if(demo){
    fillSample();
    if(kind==='pool'&&strategy==='active-active'){
      field('gateway','weight').value=splitShare;
      field('gateway2','weight').value=100-splitShare;
    }
  }
  
}
function fillSample(){
  if(!demo)return;
  sides().forEach((side,i)=>{field(side,'host').value=sampleHosts[i];field(side,'user').value='root';field(side,'port').value='22'});
  smallMap();
}
$('sample').onclick=fillSample;
$('typeChoice').onclick=e=>{
  const btn=e.target.closest('button');
  if(!btn||btn.getAttribute('aria-pressed')==='true')return;
  const saved=Object.values(getSites());
  count=btn.dataset.kind==='pool'?2:1;
  drawNodes(saved);if(demo&&count>1)fillSample();
};
$('nodes').onclick=e=>{
  const btn=e.target.closest('[data-delete]');
  if(!btn||count<=2)return;
  const saved=Object.values(getSites());saved.splice(Number(btn.dataset.delete),1);
  count--;drawNodes(saved);
};
$('nodes').oninput=smallMap;
$('addGateway').onclick=()=>{
  if(count>=4)return;
  const saved=Object.values(getSites());count++;drawNodes(saved);
  if(demo)field(sides().at(-1),'host').value=sampleHosts[count];
  smallMap();field(sides().at(-1),'host').focus();
};
$('country').onchange=()=>{$('customWrap').hidden=$('country').value!=='OTHER'};
$('strategy').onchange=()=>drawNodes(Object.values(getSites()));
function readSettings(){
  const sites=getSites(),seen=new Set();
  for(const side of sides()){
    const n=sites[side];
    if(!/^(?:\d{1,3}\.){3}\d{1,3}$/.test(n.host)||n.host.split('.').some(v=>Number(v)>255||String(Number(v))!==v)){
      field(side,'host').focus();throw new Error('آدرس IPv4 '+nameOf(side)+' را کامل وارد کنید.');
    }
    if(seen.has(n.host)){field(side,'host').focus();throw new Error('هر سرور باید آدرس جدا داشته باشد.')}
    seen.add(n.host);
    if(!/^[a-zA-Z_][a-zA-Z0-9._-]{0,30}$/.test(n.user))throw new Error('نام کاربری '+nameOf(side)+' را بررسی کنید.');
    if(!Number.isInteger(n.port)||n.port<1||n.port>65535){$('settings').open=true;throw new Error('پورت SSH باید بین ۱ تا ۶۵۵۳۵ باشد.')}
    if(!Number.isInteger(n.weight)||n.weight<1||n.weight>100)throw new Error('وزن باید بین ۱ و ۱۰۰ باشد.');
  }
  if(count>1&&(!/^[A-Z]{2}$/.test(getCC())||['IR','XX','ZZ'].includes(getCC())))throw new Error('کشور خروجی را بررسی کنید.');
  return {...sites,count,mode:modeOf(),country:getCC(),weights:Object.values(sites).slice(1).map(n=>n.weight)};
}
function authScreen(data){
  ticket=data.ticket;
  $('authNodes').replaceChildren();
  $('authHelp').textContent=demo?'هویت سرورها و ورود در این نمونه شبیه‌سازی می‌شوند. به رمز واقعی نیاز ندارید.':'اثر انگشت را از کنسول معتبر هر میزبان بگیرید. در صورت مغایرت، ادامه ندهید. برای این مرحله پنج دقیقه فرصت دارید.';
  for (const [i,side] of sides().entries()){
    const box=document.createElement('fieldset');
    const algo=data.algorithms[side];
    const filename={'ssh-ed25519':'ed25519','ssh-rsa':'rsa','ecdsa-sha2-nistp256':'ecdsa','ecdsa-sha2-nistp384':'ecdsa','ecdsa-sha2-nistp521':'ecdsa'}[algo];
    box.innerHTML=`<legend>${nameOf(side)} · <bdi>${esc(field(side,'host').value)}</bdi></legend>
      ${demo?'<p>هویت نمونه تأیید شد.</p>':`<p>کلید دریافتی · <bdi>${esc(algo)}</bdi></p>
      <code class="fp">${esc(data.fingerprints[side])}</code>
      ${filename?`<details><summary>دستور بررسی در کنسول سرور</summary><code>ssh-keygen -lf /etc/ssh/ssh_host_${filename}_key.pub -E sha256</code></details>`:''}
      <label>اثر انگشت از کنسول معتبر<input id="${side}_fingerprint" type="text" dir="ltr" required placeholder="SHA256:…" spellcheck="false" autocomplete="off" maxlength="128"></label>
      <label>رمز SSH<input id="${side}_password" type="password" dir="ltr" autocomplete="new-password" required maxlength="512"></label>`}`;
    $('authNodes').append(box);
  }
  move('credentials');
}
function mockPlan(){
  return {id:'demo-0001',phase:'new',release:'1.0.0-rc.16',can_apply:true,license:{state:'valid'},
    nodes:Object.fromEntries(sides().map((s,i)=>[s,{host:field(s,'host').value,state:'new',
      ports:{port:i?32780:19200,status:i?32330:32230},bounds:{cpu_percent:50,memory_max_mib:256}}]))};
}
function preview(data){
  reviewData=data;
  move('review');
  const existing=Object.values(data.nodes).every(n=>n.state==='active');
  if(existing)$('title').textContent='بررسی تونل';
  $('reviewTitle').textContent=existing?'سرویس‌ها فعال‌اند':data.phase==='resume'?'طرح قبلی پیدا شد':'همه‌چیز را مرور کنید';
  const labels={active:'فعال',staged:'ناتمام',new:'جدید'};
  const licenses={community:'رایگان · Community',valid:'معتبر',expired:'منقضی',expiring:'نزدیک انقضا',invalid:'نامعتبر',missing:'ثبت نشده'};
  $('preview').innerHTML=`<div class="fields"><span>نسخهٔ پنل</span><strong>${esc(licenses[data.license.state]||'نیازمند بررسی')}</strong><span>نسخهٔ هسته</span><bdi>${esc(data.release)}</bdi>${count>1?`<span>سیاست کلاستر</span><strong>${policies[modeOf()]} · ${esc(getCC())}</strong>`:''}</div>
    ${sides().map(s=>{
      const n=data.nodes[s];
      return `<div class="reviewNode"><b>${nameOf(s)}${s==='edge'?' · محلی':modeOf()==='active-active'?' · وزن '+fa(field(s,'weight').value):''}</b><bdi>${s==='edge'?'127.0.0.1':esc(n.host)}:${Number(n.ports.port)}</bdi><small>${esc(labels[n.state]||n.state)}</small></div>`;
    }).join('')}
    <p>درگاه‌های TCP خارج باید از ایران دردسترس باشند. سرویس‌ها مستقل‌اند و ظرفیت میزبان مشترک است. مسیر کاربران و قوانین فایروال تغییر نمی‌کنند.</p>
    ${count>1&&!existing?'<p>کشور هر خروجی پیش از نصب از طریق Cloudflare بررسی می‌شود. در صورت خرابی فیزیکی، اتصال‌های قبلی ممکن است قطع شوند.</p>':''}
    <details><summary>مشخصات فنی و محدودیت‌ها</summary>${sides().map(s=>{const n=data.nodes[s];return `<p>${nameOf(s)} · <bdi>${esc(n.architecture||'x86_64')} · CPU ${Number(n.bounds.cpu_percent)}% · RAM ≤ ${Number(n.bounds.memory_max_mib)} MiB · status ${Number(n.ports.status)}</bdi></p>`}).join('')}</details>`;
  $('confirm').checked=false;
  $('agreement').hidden=existing||!data.can_apply;
  $('apply').hidden=existing||!data.can_apply;
  $('apply').textContent=demo?'اجرای نمایشی':data.phase==='resume'?'ادامهٔ طرح قبلی':'نصب و ساخت تونل';
  $('test').hidden=!existing;
  $('watch').hidden=!existing||demo;
  $('haOffer').hidden=demo||!existing||page!=='ingress'||(hubState.running&&!hubState.members.some(m=>m.rejoin===data.id));
  $('haAdd').textContent=hubState.running?'اتصال دوباره به کلاستر ایران':'افزودن به کلاستر ایران';
  $('haConsent').checked=false;
  $('pvOffer').hidden=demo||!existing||!hubState?.laneApi||page==='ingress';
  $('pvConsent').checked=false;
  $('pvAttach').disabled=true;
  $('haAdd').disabled=true;
  if(!data.can_apply&&!existing)message('امکان نصب برای این طرح وجود ندارد.');
  allowInstall();
}
function allowInstall(){$('apply').disabled=!reviewData?.can_apply||!$('confirm').checked||pending}
$('confirm').onchange=allowInstall;
function setStep(step){
  const n=step.startsWith('gateway')?1:['verify','gateway','edge','test'].indexOf(step);
  if(n<0)return;
  document.querySelectorAll('#tasks li').forEach((li,i)=>li.className=i<n?'done':i===n?'current':'');
}
function showResult(r) {
  testResult=r;
  if(!demo)recordObservation(r.id,r);
  move('result');
  $('successTitle').textContent=demo?'آزمون نمایشی موفق بود':'آزمون اتصال موفق بود';
  $('successText').textContent=demo?'این نتیجه نمونه است و روی هیچ سروری نصب انجام نشده است.':'آدرس زیر فقط روی خود سرور ایران در دسترس است. برنامهٔ محلی خود را به این خروجی وصل کنید.';
  const paths=r.paths||[];
  $('summary').innerHTML=`<label>خروجی SOCKS5 سرور ایران<input dir="ltr" id="endpoint" readonly value="${esc(r.port)}"></label>
    <button class="plain" id="copyPort">${icon('copy')}کپی آدرس</button>
    <div class="fields"><span>کشور خروجی</span><bdi>${esc(r.country)}</bdi><span>زمان رفت‌وبرگشت</span><bdi>${Number(r.rtt)} ms</bdi><span>جیتر</span><bdi>${Number(r.jitter)} ms</bdi></div>
    ${paths.map((p,i)=>`<div class="reviewNode"><b>خروجی ${fa(i+1)}</b><bdi>RTT ${Number(p.rtt)} ms · Jitter ${Number(p.jitter)} ms</bdi><small>${r.selected===p.id?'منتخب':'سالم'}</small></div>`).join('')}`;
  $('copyPort').onclick=async()=>{
    try{await navigator.clipboard.writeText(r.port);$('copyPort').textContent='کپی شد'}
    catch{$('endpoint').select();message('آدرس انتخاب شد. برای کپی Ctrl+C بزنید.')}
  };
}
async function launch(testOnly){
  if(!testOnly&&(!reviewData?.can_apply||!$('confirm').checked))return;
  const receipt=reviewData;
  move('progress');
  setStep(testOnly?'test':'verify');
  let timer;
  try {
    let result;
    if(demo){
      for(const s of ['verify','gateway','edge','test']){setStep(s);await wait(320)}
      result={id:receipt.id,port:'127.0.0.1:19200',country:count>1?getCC():'DE',rtt:72,jitter:2.1,active:true,selected:'example-1',
        paths:sides().slice(1).map((s,i)=>({id:'example-'+(i+1),rtt:72+i*9,jitter:Number((2.1+i*.3).toFixed(1))}))};
    } else {
      timer=setInterval(async()=>{
        try{const p=await direct('progress');if(stage==='progress'&&p.step)setStep(p.step)}catch{}
      },1200);
      result=await direct(testOnly?'test':'apply',{confirmation:receipt.confirmation,confirmed:!testOnly&&$('confirm').checked});
    }
    showResult(result);
  } catch(e){
    move('inputs');
    throw new Error(e.message+' برای بررسی وضعیت، همین آدرس‌ها را از همین پنل دوباره بررسی کنید.');
  }finally{
    clearInterval(timer);reviewData=null;
    if(!demo&&session)await refresh().catch(()=>notify('فهرست طرح‌ها بازخوانی نشد.'));
  }
}
$('inputs').onsubmit=e=>{
  e.preventDefault();
  run('در حال دریافت کلید سرورها، بدون ارسال رمز…',async()=>{
    const body=readSettings();
    if(demo){
      if(sides().some((s,i)=>body[s].host!==sampleHosts[i]))throw new Error('برای پیش‌نمایش از دکمهٔ اطلاعات نمونه استفاده کنید.');
      authScreen({algorithms:{},fingerprints:{}});
    } else authScreen(await direct('identify',body));
  });
};
$('credentials').onsubmit=e=>{
  e.preventDefault();
  run('در حال بررسی منابع و پورت‌ها…',async()=>{
    if(demo){preview(mockPlan());return}
    const body={ticket};
    for(const s of sides()){
      body[s]={fingerprint:field(s,'fingerprint').value.trim(),password:field(s,'password').value};
      field(s,'password').value='';
    }
    try{preview(await direct('preflight',body))}
    catch(error){move('inputs');throw error}
    finally{ticket='';$('authNodes').replaceChildren()}
  });
};
$('review').onsubmit=e=>{e.preventDefault();run('لطفاً تا پایان عملیات صبر کنید…',()=>launch(false))};
$('test').onclick=()=>run('در حال آزمون…',()=>launch(true));
async function resetPair(){
  ticket='';reviewData=null;$('authNodes').replaceChildren();$('confirm').checked=false;
  stopPolling();
  if(!demo&&session)await direct('reset');
}
$('back').onclick=$('reset').onclick=()=>run('بستن اتصال…',async()=>{await resetPair();move('inputs')});
$('recheck').onclick=()=>move('inputs');
$('another').onclick=()=>{ $('setup').close();startWizard('single') };
$('setup').oncancel=e=>{e.preventDefault();if(!pending)$('closeSetup').click()};
$('closeSetup').onclick=()=>run('بستن اتصال…',async()=>{
  await resetPair();$('setup').close();render();
});
let watcher=null, reading=false;
function stopPolling(){
  clearTimeout(watcher);watcher=null;
}
function delayPoll(){
  stopPolling();
  if(stage==='monitor'&&$('setup').open&&!document.hidden)watcher=setTimeout(pollPaths,10000);
}
async function pollPaths(){
  if(reading||stage!=='monitor'||!reviewData)return;
  stopPolling();
  reading=true;
  $('poll').disabled=true;
  const previous=reviewData;
  try{
    const report=await direct('snapshot',{confirmation:previous.confirmation});
    if(stage!=='monitor'||previous!==reviewData)return;
    const observation=recordObservation(previous.id,report);
    const labels={'healthy':'سالم','down':'قطع','degraded':'ناپایدار','unknown':'نامشخص','probing':'در حال بررسی'};
    const fmt=n=>Number.isFinite(n)?Number(n).toFixed(1)+' ms':'—';
    const rows=report.paths.map((path,i)=>{
      const host=previous.nodes[sides()[i+1]].host;
      const loss=Number.isFinite(path.loss)?fa(path.loss*100)+'٪':'—';
      return `<article class="watchPath"><div><bdi>${esc(host)}</bdi> · ${esc(labels[path.state]||'نامشخص')} ${report.selected===path.id?' · منتخب':''}</div>
        <div class="fields"><span>رفت‌وبرگشت</span><bdi>${fmt(path.rtt)}</bdi><span>جیتر</span><bdi>${fmt(path.jitter)}</bdi><span>خطای پروب</span><span>${loss}</span></div></article>`;
    });
    $('observations').innerHTML=`<small>دریافت در ${new Date().toLocaleTimeString('fa-IR')}</small>${liveStats(observation)}${rows.join('')}`;
    message();
    delayPoll();
  }catch(e){
    $('observations').replaceChildren();
    message('پایش متوقف شد. '+e.message);
  }finally{reading=false;$('poll').disabled=false}
}
$('watch').onclick=()=>{move('monitor');$('observations').textContent='در حال خواندن وضعیت…';pollPaths()};
$('poll').onclick=pollPaths;
$('stopWatch').onclick=()=>$('closeSetup').click();
document.addEventListener('visibilitychange',()=>{if(document.hidden)stopPolling();else delayPoll()});
$('setup').addEventListener('close',stopPolling);

