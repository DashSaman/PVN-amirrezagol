'use strict';
const $=id=>document.getElementById(id);
const fmt=(v,d=1)=>Number.isFinite(v)?v.toLocaleString('fa-IR',{maximumFractionDigits:d}):'—';
const txt=(tag,value,cls)=>{let el=document.createElement(tag);el.textContent=value;if(cls)el.className=cls;return el};
const names={DE:'آلمان',TR:'ترکیه',FI:'فنلاند',US:'آمریکا'};
const groupID=g=>g.port+'-'+g.id;
const groupName=g=>names[g.id]+(g.port===32112?' · چهار لینک':g.port===32109?' · دو لینک':g.id==='DE'?' · تک‌سرور':'');
const linkName=p=>p.label||'لینک اصلی';
let selected='32112-DE', busy=false, latest=null, signature='';
function metric(name,val,unit){
 let m=txt('div','','metric');m.append(txt('small',name),txt('b',val),txt('em',unit));return m
}
function pair(label,value){let el=txt('div','','details');el.append(txt('span',label),txt('b',value));return el}
function render(){
 let groups=latest.groups;
 const sorted=g=>g.port===32112?0:g.port===32109?1:({DE:2,US:3,FI:4,TR:5})[g.id];
 groups.sort((a,b)=>sorted(a)-sorted(b));
 const key=groups.map(groupID).join(',');
 if(signature!==key){
  signature=key;
  $('tabs').replaceChildren(...groups.map(g=>{const b=txt('button',groupName(g));b.type='button';b.dataset.group=groupID(g);b.onclick=()=>{selected=b.dataset.group;render()};return b}));
 }
 const g=groups.find(g=>groupID(g)===selected);
 $('offline').hidden=!!g;$('live').hidden=!g;
 for(let b of $('tabs').children)b.setAttribute('aria-pressed',String(b.dataset.group===selected));
 $('warn').hidden=!latest.missing.length;
 const labels={32112:'آلمان چهارلینکی',32109:'آلمان دولینکی',32103:'کشورها'};
 $('warn').textContent='داده دریافت نشد از پنل '+latest.missing.map(p=>labels[p]).join('، ')+'. گروه‌های در دسترس را از بالا انتخاب کنید.';
 if(!g)return;
 const active=g.paths.find(p=>p.id===g.active),backup=g.paths.find(p=>p.id===g.backup);
 const healthy=g.paths.filter(p=>p.ok),nodes=new Set(healthy.map(p=>p.node)).size;
 $('transport').textContent=(active?.tcp>0?'رفت‌وبرگشت TCP مسیر فعال '+fmt(active.tcp,2)+' میلی‌ثانیه و جیتر آن '+fmt(active.tcpJitter,2)+' میلی‌ثانیه است. ':'پنل این گروه پینگ TCP جداگانه گزارش نمی‌کند. ')+'برای سنجش افت بستهٔ UDP به آزمون جداگانه نیاز است.';
 $('kicker').textContent=g.port===32103?'گروه ثابت کشور · فقط PVNT':'گروه آزمایشی آلمان · فقط PVNT';
 $('name').textContent=active?names[g.id]+'، سرور '+fmt(Number(active.node.slice(-1)))+' · '+linkName(active):'مسیر فعال با دادهٔ تازه تأیید نشد';
 $('description').textContent=backup?'پشتیبان پیشنهادی روی سرور دیگر، '+linkName(backup)+' است. این پیشنهاد روی کاربران اعمال نمی‌شود.':
    (g.port===32103?'یک سرور در این گروه وجود دارد. بازیابی با اتصال مجدد به همان سرور انجام می‌شود.':'فعلاً پشتیبان سالم و مستقل دیگری تأیید نشده است.');
 $('manage').href='http://127.0.0.1:'+g.port+'/';
 $('cards').replaceChildren(metric('لینک سالم و تازه',fmt(healthy.length)+' از '+fmt(g.paths.length),fmt(nodes)+' سرور مستقل در دسترس'),
 metric('زمان برقراری مسیر فعال',fmt(active?.rtt),'میلی‌ثانیه'),metric('جیتر برقراری',fmt(active?.jitter),'میلی‌ثانیه'),
 metric('اتصال باز',fmt(g.connections),fmt(g.switches)+' تغییر مسیر از زمان اجرا'));
 $('paths').replaceChildren(...g.paths.map(p=>{
  const tr=document.createElement('tr');if(p===active)tr.className='best';
  const id=txt('td','سرور '+fmt(Number(p.node.slice(-1)))+' · '+linkName(p));id.append(txt('bdi',p.id));
  const state=p===active?'فعال':p===backup?'پشتیبان پیشنهادی':p.ok?'سالم':({down:'قطع',recovering:'در حال بازیابی',degraded:'ناپایدار'})[p.state]||'تأیید نشده';
  const badge=txt('td','');badge.append(txt('span',state,p.ok?'tag':'tag warn'));
  const f=p.fail==null?'—':fmt(p.fail*100,2)+'٪';
  tr.append(id,badge,...[fmt(p.rtt),fmt(p.jitter),fmt(p.p95),f,p.age===null?'—':fmt(p.age/1000)+' ثانیه'].map(v=>txt('td',v)));
  return tr;
 }));
 $('advice').textContent=g.port===32112?'لینک‌های یک سرور ممکن است هم‌زمان قطع شوند. برای پشتیبان پیشنهادی فقط دادهٔ تازهٔ سرور دیگر در همین کشور در نظر گرفته می‌شود.':'فقط مسیرهای همین کشور بررسی می‌شوند. تغییر مسیر برای اتصال‌های تازه است. با قطع کامل لینک، یک نشست باز ممکن است نیاز به اتصال مجدد داشته باشد.';
 $('load').replaceChildren(...(g.cpu===null?[txt('p','پنل این گروه مصرف مستقل سرویس را گزارش نمی‌کند.')]:
 [pair('پردازندهٔ سرویس',fmt(g.cpu,2)+'٪'),pair('حافظهٔ مقیم سرویس',g.ram==null?'—':fmt(g.ram/1048576)+' MiB'),pair('پردازندهٔ کل میزبان',g.host==null?'—':fmt(g.host)+'٪')]));
}
async function refresh(){
 if(busy||document.hidden)return;
 busy=true;$('refresh').disabled=true;
 try{
  const res=await fetch('/summary',{signal:AbortSignal.timeout(6000)});
  if(!res.ok)throw Error();
  latest=await res.json();render();
  $('time').textContent='آخرین بررسی '+new Date(latest.at).toLocaleTimeString('fa-IR');
 }catch{
  $('time').textContent='ارتباط با نمای محلی برقرار نیست';$('offline').hidden=false;$('live').hidden=true;$('tabs').replaceChildren();signature='';
 }finally{busy=false;$('refresh').disabled=false}
}
$('refresh').onclick=refresh;
document.addEventListener('visibilitychange',refresh);setInterval(refresh,5000);refresh();
$('lab').addEventListener('toggle',async()=>{
 if(!$('lab').open)return;
 try{
  const data=await (await fetch('/lab.json')).json();
  $('results').replaceChildren(pair('زمان انتخاب فهرست چهار لینک',fmt(data.before.ns)+' ← '+fmt(data.after.ns)+' نانوثانیه'),
   pair('تخصیص حافظه برای ساخت فهرست',fmt(data.before.allocs)+' ← '+fmt(data.after.allocs)),
   pair('تعداد گوروتین برای ۶۴ اتصال بیکار',fmt(data.before.workers)+' ← '+fmt(data.after.workers)),
   txt('p','این اعداد مربوط به آزمون محلی نسخهٔ توسعه هستند. سرعت اینترنت و پینگ مسیر واقعی ایران تا خارج از این آزمون به دست نمی‌آیند.'));
 }catch{$('results').textContent='نتیجهٔ محلی در دسترس نیست.'}
});
